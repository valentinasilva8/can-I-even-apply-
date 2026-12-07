"""POST /check. One posting in, one Card out.

Order: prepare the posting, wrap it for the model, pre-scan, three low-effort
classifier runs, a high-effort rerun only when they disagree, one more low-effort
subset if that rerun times out, combiner, employer match, router, history and
charts, guidance, alternatives, orchestrator, footer.

The posting and the student note are untrusted. The classifier wraps the posting.
The orchestrator wraps the note. Neither string is sent raw.
"""
import logging
import time

from app.data.alternatives import similar_employers
from app.data.history import WEAK, company_history, db_years
from app.data.roles import resolve_role
from app.data.states import alternatives_state, extract_state
from app.guardrails import prepare_posting
from app.config import ConfigError
from app.llm import ModelNoResponse, estimate_cost, estimate_tokens
from app.notes import ALTERNATIVES_NOTE
from app.pipeline.classifier import build_messages
from app.pipeline.consistency import (
    CLASSIFIER_CALL_TIMEOUT,
    app_escalation_timeout_seconds,
    effective_category,
    fanout_with_escalation,
    runs_disagree,
)
from app.pipeline.history_card import assemble
from app.pipeline.orchestrator import (
    _record_orchestrator,
    _summary,
    choose_with_llm,
    orchestrator_should_run,
)
from app.pipeline.prescan import CATEGORIES, prescan
from app.pipeline.router import plan_route, with_weak_alternatives
from app.pipeline.tools import apply_optional
from app.pipeline.verdict import (
    CLOSED,
    NOT_MENTIONED,
    OPEN,
    OPEN_RISK,
    PLATFORM_WELCOME_NOTE,
    RETURN_OFFER_NOTE,
    _disagrees,
    combine,
    not_mentioned_context,
)
from app.rag.after_classifier import run_after_classifier
from app.rag.retrieve import get_index
from app.schemas.card import DISCLAIMER, Card

log = logging.getLogger(__name__)

CLASSIFIER_OUTPUT_TOKENS = 400
# The classifier section stops at 55s. This leaves the rest of POST /check inside 60s.
CHECK_DEADLINE_S = 58.0
GUIDANCE_INPUT_TOKENS = 4000
GUIDANCE_OUTPUT_TOKENS = 800
EMBED_INPUT_TOKENS = 200
GUIDANCE_SKIP_REASON = "This posting is closed, so official guidance is not retrieved."
GUIDANCE_SKIP_SUMMARY = "This posting is closed for an F-1 student."
NO_GUIDANCE_REASON = "No matching official guidance was found for this case."
_VEGA = "https://vega.github.io/schema/vega-lite/v5.json"
PLATFORM_OTHER_NOTE = "This line is a job-board field, not the employer's own description."
ASK_RECRUITER = {
    CLOSED: "This posting is closed for F-1 students. Confirm that with your DSO before you spend time on an application.",
    OPEN: "Does the sponsorship in this posting cover your timeline?",
    OPEN_RISK: "Will you sponsor an H-1B after this role?",
    NOT_MENTIONED: "Do you hire students on {situation}, and will you sponsor an H-1B later?",
    "UNCLEAR": "Is this role open to students on {situation}, and will you sponsor an H-1B?",
}
PLATFORM_ASK = "Can you confirm the Handshake sponsorship badge? It is not in the job description."


class CheckFailed(RuntimeError):
    """The pipeline could not build a card. The message is safe to show."""


def estimate_check_usd(cfg, posting: str):
    """Price-table estimate for one check. None when a step has no price.

    Counts three low classifier runs, one extra classifier run, guidance, one
    embedding, and one orchestrator call. No model is called.
    """
    prepared = prepare_posting(posting)
    text = "\n".join(message["content"] for message in build_messages(prepared, 0))
    one_in = estimate_tokens(text)
    parts = (
        ("classifier", 4, one_in, CLASSIFIER_OUTPUT_TOKENS),
        ("guidance", 1, GUIDANCE_INPUT_TOKENS, GUIDANCE_OUTPUT_TOKENS),
        ("embedding", 1, EMBED_INPUT_TOKENS, 0),
        ("orchestrator", 1, 4000, 800),
    )
    total = 0.0
    for step, n_calls, inn, out in parts:
        try:
            each = estimate_cost(cfg, step, inn, out)
        except ConfigError:
            return None
        if each is None:
            return None
        total += each * n_calls
    return total


def _pick(clfs):
    clfs = [clf for clf in clfs if not clf.timed_out]
    if not clfs:
        return None
    cats = [effective_category(c) for c in clfs]
    counts = {}
    for cat in cats:
        if cat:
            counts[cat] = counts.get(cat, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    if ranked and (len(ranked) == 1 or ranked[0][1] > ranked[1][1]):
        want = ranked[0][0]
        for clf in clfs:
            if effective_category(clf) == want:
                return clf
    for clf in clfs:
        if not clf.parse_error:
            return clf
    return clfs[0]


def _category(rule, picked, disagree):
    if disagree or picked is None or picked.parse_error:
        return rule.category or "silent"
    effective = effective_category(picked)
    if _disagrees(rule, effective):
        return rule.category or effective or "silent"
    if {rule.category, effective} == {"explicitly_welcomes", "authorized_to_work_only"}:
        return "explicitly_welcomes"
    if rule.category not in ("", "silent"):
        return rule.category
    return effective or "silent"


def _employer_query(clfs):
    for clf in clfs:
        name = (clf.employer_name or "").strip()
        if name:
            return name
    return ""


def _strength_line(strength, reason):
    if not strength:
        return ""
    reason = (reason or "").strip()
    if not reason:
        return f"History strength: {strength}."
    reason = reason[0].upper() + reason[1:]
    if not reason.endswith("."):
        reason += "."
    return f"History strength: {strength}. {reason}"


def _ask_recruiter(verdict, situation, platform_welcome):
    if platform_welcome:
        return PLATFORM_ASK
    template = ASK_RECRUITER.get(verdict, ASK_RECRUITER["UNCLEAR"])
    return template.format(situation=situation)


def _bar(title, values, x_field, y_field):
    """A small bar chart. None when there is nothing to draw."""
    if not values:
        return None
    return {
        "$schema": _VEGA,
        "title": title[:120],
        "description": title[:200],
        "width": 280,
        "height": 120,
        "mark": {"type": "bar"},
        "data": {"values": values},
        "encoding": {
            "x": {"field": x_field, "type": "nominal"},
            "y": {"field": y_field, "type": "quantitative"},
        },
    }


def _short(text):
    text = " ".join((text or "").split())
    if len(text) <= 280:
        return text
    return text[:277].rstrip() + "..."


def _context_item(result):
    """One more_context row, or None when the tool did not change what the student sees."""
    block = result.get("block")
    name = result.get("name") or ""
    if not isinstance(block, dict) or name not in ("nearby_state", "compare_company", "extra_slice"):
        return None
    if name == "nearby_state":
        rows = [row for row in block.get("rows") or [] if row.get("filings")]
        if not rows:
            return None
        bits = [f"{row['state']} {int(row['filings'])}" for row in rows]
        text = "Nearby states, entry-level filings: " + ", ".join(bits) + "."
        chart = _bar(
            "Entry-level filings in nearby states",
            [{"state": row["state"], "filings": int(row["filings"])} for row in rows],
            "state", "filings",
        )
    elif name == "compare_company":
        if block.get("status") != "found":
            return None
        family = block.get("family_name") or "That employer"
        filings = int(block.get("filings") or 0)
        level_i = int(block.get("level_i") or 0)
        years = block.get("fiscal_years") or "these years"
        strength = block.get("strength") or "not rated"
        text = (
            f"{family} has {filings} certified H-1B filings in {years}, "
            f"{level_i} at Level I. History strength: {strength}."
        )
        chart = _bar(
            f"{family} filings",
            [
                {"measure": "All certified", "filings": filings},
                {"measure": "Level I", "filings": level_i},
            ],
            "measure", "filings",
        )
    else:
        filings = int(block.get("filings") or 0)
        level_i = int(block.get("level_i") or 0)
        bits = []
        if block.get("fiscal_year"):
            bits.append(f"FY{block['fiscal_year']}")
        if block.get("wage_level"):
            bits.append(f"Level {block['wage_level']}")
        if block.get("state"):
            bits.append(str(block["state"]))
        where = ", ".join(bits) if bits else "this slice"
        text = f"Extra slice ({where}): {filings} filings, {level_i} at Level I."
        chart = _bar(
            f"Extra slice, {where}"[:120],
            [
                {"measure": "All certified", "filings": filings},
                {"measure": "Level I", "filings": level_i},
            ],
            "measure", "filings",
        )
    item = {"text": _short(text), "tool": name}
    if chart:
        item["chart"] = {"spec": chart}
    return item


def _add_usage(total, source):
    if not source:
        return
    total["input_tokens"] += int(source.get("input_tokens") or 0)
    total["output_tokens"] += int(source.get("output_tokens") or 0)
    cost = source.get("cost_usd")
    if cost:
        total["cost_usd"] += float(cost)


def _step(on_progress, name, **fields):
    """Tell the page which real stage is starting. No-op when the caller did not ask."""
    if on_progress is None:
        return
    event = {"progress": name}
    for key, value in fields.items():
        if value:
            event[key] = value
    on_progress(event)


def _agreement_meta(clfs, disagree):
    """What the three readings actually did. Empty when no reading came back."""
    count = len(clfs or [])
    if not count:
        return ""
    if disagree:
        return "the readings differ"
    return f"{count} of {count} agree"


def check_posting(db, matcher, cfg, posting, situation, student_note="", *,
                  embed_fn=None, chooser=None, on_progress=None):
    """Run one check and return a Card. Raises CheckFailed when the card cannot be built.

    on_progress, when set, is called with reading, asking, filings, and rules as those
    stages start. filings and rules are skipped when the verdict is CLOSED, because
    those stages do not run.
    """
    started = time.perf_counter()
    prepared = prepare_posting(posting)
    if not prepared.strip():
        raise CheckFailed("Paste a job posting.")
    if situation not in ("CPT", "OPT", "STEM OPT"):
        raise CheckFailed("Pick CPT, OPT, or STEM OPT.")
    note = (student_note or "").strip()
    _step(on_progress, "reading")
    rule = prescan(prepared)
    app_timeout = app_escalation_timeout_seconds(cfg)
    _step(on_progress, "asking")
    clfs, _rerun, escalation = fanout_with_escalation(
        cfg, prepared, rule, timeout_seconds=app_timeout,
        low_timeout=CLASSIFIER_CALL_TIMEOUT,
    )
    if clfs and all(clf.timed_out for clf in clfs):
        raise ModelNoResponse()
    disagree = runs_disagree(clfs)
    _step(on_progress, "asking", meta=_agreement_meta(clfs, disagree))
    picked = _pick(clfs)
    category = _category(rule, picked, disagree)
    query = _employer_query(clfs)
    _step(on_progress, "matching")
    match = matcher.match(query) if query else {"status": "not_found", "family_id": None, "family_name": None}
    found = match.get("status") == "found"
    matched = (match.get("family_name") or "").strip() if found else ""
    if not matched:
        matched = query or "the employer"
    _step(on_progress, "matching", label=f"Matching {matched} to its filings")
    role_type = picked.role_type if picked and not picked.parse_error else "unknown"
    verdict = combine(
        rule, None if picked is None or picked.parse_error else picked, situation, "",
        role_type, runs_disagree=disagree,
        history_needed=(category == "authorized_to_work_only"),
        employer_found=found,
    )
    route = plan_route(category, verdict.verdict, mandatory=bool(picked and picked.mandatory))
    role, _role_error = resolve_role(role_title=(picked.role_title if picked else "") or "", posting=prepared)
    state = extract_state(prepared)
    years = db_years(db)
    history = None
    if verdict.verdict != CLOSED and found:
        _step(on_progress, "filings")
        soc = list(role["soc6"]) if role else None
        history = company_history(db, match.get("family_id"), soc, state, years=years)
        route = with_weak_alternatives(route, history.get("strength"), WEAK)
    elif verdict.verdict != CLOSED:
        _step(on_progress, "filings")
        history = company_history(db, None, None, state, years=years)
    employer_name = (match.get("family_name") or "").strip() if found else ""
    if not employer_name:
        employer_name = query or "Unknown employer"
    assembled = assemble(
        history, route, verdict.verdict, employer_name, role, state, years, db,
        family_id=match.get("family_id"),
    )
    strength = assembled.get("strength") or ""
    if verdict.verdict == CLOSED:
        strength = ""

    usage = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
    for clf in clfs:
        usage["input_tokens"] += int(clf.input_tokens or 0)
        usage["output_tokens"] += int(clf.output_tokens or 0)
        if clf.cost_usd:
            usage["cost_usd"] += float(clf.cost_usd)

    citations = []
    summary = ""
    skip_reason = ""
    if verdict.verdict == CLOSED:
        citations = []
        summary = GUIDANCE_SKIP_SUMMARY
        skip_reason = GUIDANCE_SKIP_REASON
    else:
        _step(on_progress, "rules")

        def _seconds_left():
            return CHECK_DEADLINE_S - (time.perf_counter() - started)

        if embed_fn is None:
            from app.llm import embed_texts

            def embed_fn(texts, _cfg=cfg):
                left = _seconds_left()
                return embed_texts(_cfg, texts, timeout_seconds=max(1.0, min(20.0, left)))

        try:
            index = get_index()
            bundle = run_after_classifier(
                verdict=verdict.verdict,
                category=category,
                situation=situation,
                role_type=role_type,
                db=None,
                cfg=cfg,
                index=index,
                embed_fn=embed_fn,
                explain_guidance=True,
                guidance_timeout=_seconds_left,
            )
        except Exception as exc:
            log.info("check guidance_skipped %s", type(exc).__name__)
            citations = []
            summary = NO_GUIDANCE_REASON
            skip_reason = NO_GUIDANCE_REASON
        else:
            guidance = bundle["guidance"]
            _add_usage(usage, guidance)
            citations = list(guidance.get("citations") or [])
            summary = (guidance.get("summary") or "").strip()
            if not citations or not summary:
                citations = []
                summary = NO_GUIDANCE_REASON
                skip_reason = NO_GUIDANCE_REASON

    alternatives = []
    alternatives_chart = None
    alternatives_note = ""
    if verdict.verdict == CLOSED or strength == WEAK:
        found_alts = similar_employers(
            db,
            family_id=match.get("family_id") if found else None,
            role_soc6=list(role["soc6"]) if role else None,
            state=alternatives_state(prepared),
            years=years,
            role_family=role["label"] if role else "",
        )
        alternatives = list(found_alts.get("employers") or [])
        if alternatives:
            alternatives_note = found_alts.get("note") or ALTERNATIVES_NOTE
            alternatives_chart = found_alts.get("chart")

    optional = []
    more_context = []
    ran_orchestrator = orchestrator_should_run(verdict.verdict, note, cfg)
    if ran_orchestrator:
        summary_for_model = _summary(route, verdict.verdict, category, match, role, state, history)
        calls = []
        try:
            if chooser is not None:
                calls, extra = chooser(summary_for_model, note)
            else:
                left = CHECK_DEADLINE_S - (time.perf_counter() - started)
                if left < 8:
                    raise TimeoutError("check deadline")
                calls, extra = choose_with_llm(
                    cfg, summary_for_model, note, timeout_seconds=min(20.0, left),
                )
            _add_usage(usage, extra)
        except Exception as exc:
            log.info("check orchestrator_skipped %s", type(exc).__name__)
            calls = []
        context = {
            "history_skipped": route["skip_history"],
            "route_required": list(route["required"]),
            "family_id": match.get("family_id"),
            "family_name": match.get("family_name"),
            "years": years,
            "state": state,
            "role_soc6": list(role["soc6"]) if role else None,
        }
        more_context = []
        for call in calls or []:
            result = apply_optional(db, matcher, call, context)
            item = _context_item(result)
            if item:
                more_context.append(item)
                result = {**result, "changed_the_card": "yes"}
            else:
                result = {**result, "changed_the_card": "no"}
            optional.append(result)
        _record_orchestrator(optional)

    source = verdict.evidence_source if verdict.evidence_source in ("employer_text", "platform_field", "none") else "none"
    quote = ""
    if source != "none":
        if picked and picked.evidence_source == source and (picked.evidence_quote or "").strip() and picked.quote_in_posting:
            quote = picked.evidence_quote.strip()
        elif (rule.evidence_quote or "").strip():
            quote = rule.evidence_quote.strip()
        if not quote:
            source = "none"
    platform_welcome = source == "platform_field" and verdict.note == PLATFORM_WELCOME_NOTE
    card_note = "" if platform_welcome else verdict.note
    if source == "platform_field":
        platform_note = PLATFORM_WELCOME_NOTE if platform_welcome else PLATFORM_OTHER_NOTE
    else:
        platform_note = ""
    history_model = assembled.get("history")
    charts_model = assembled.get("charts")
    if verdict.verdict == NOT_MENTIONED and history_model and history_model.get("found"):
        role_label = (history_model.get("role_family") or "").strip()
        state_name = (history_model.get("state_name") or "").strip()
        count = history_model.get("role_family_state_level_i")
        if role_label and state_name and count is not None:
            from app.data.history import format_years, recent_year_list
            card_note = not_mentioned_context(
                count, role_label, state_name, format_years(recent_year_list(years)),
            )
    warnings = []
    if verdict.tag == "return-offer warning":
        warnings.append({"text": RETURN_OFFER_NOTE})
    role_title = ((picked.role_title if picked else "") or "").strip() or "Role"
    effort = "high" if escalation.get("fired") else "low"
    timed_out_runs = [clf.run_index for clf in clfs if clf.timed_out]
    live = [clf for clf in clfs if not clf.timed_out]
    if timed_out_runs and not disagree and live:
        fill = effective_category(live[0]) or "parse_error"
        categories = [
            fill if clf.timed_out else (effective_category(clf) or "parse_error")
            for clf in clfs
        ]
    else:
        categories = [
            "timeout" if clf.timed_out else (effective_category(clf) or "parse_error")
            for clf in clfs
        ]
    meta = {
        "timed_out_runs": timed_out_runs,
        "runs_completed": len(live),
    }
    latency_ms = int((time.perf_counter() - started) * 1000)
    payload = {
        "verdict": verdict.verdict,
        "note": card_note,
        "evidence": {"quote": quote, "source": source},
        "category": category if category in CATEGORIES else "silent",
        "evidence_source": source,
        "platform_only_note": platform_note,
        "situation": situation,
        "situation_warnings": warnings,
        "role_title": role_title,
        "employer_name": employer_name,
        "history_purpose": (
            "skipped" if verdict.verdict == CLOSED
            else "explains_wording" if verdict.verdict in (OPEN, OPEN_RISK)
            else "context"
        ),
        "history_strength": strength,
        "history_strength_line": _strength_line(strength, (history or {}).get("strength_reason") if history else ""),
        "history": history_model,
        "charts": charts_model,
        "alternatives": alternatives,
        "alternatives_chart": alternatives_chart,
        "alternatives_note": alternatives_note,
        "guidance_summary": summary,
        "guidance": citations,
        "guidance_skip_reason": skip_reason,
        "more_context": more_context,
        "ask_recruiter": _ask_recruiter(verdict.verdict, situation, platform_welcome),
        "reasoning_effort": effort,
        "run_agreement": {"runs": 3, "agreed": not disagree, "categories": categories},
        "meta": meta,
        "cost_usd": round(usage["cost_usd"], 6),
        "latency_ms": latency_ms,
        "input_tokens": usage["input_tokens"],
        "output_tokens": usage["output_tokens"],
        "disclaimer": DISCLAIMER,
    }
    try:
        card = Card.model_validate(payload)
    except Exception as exc:
        raise CheckFailed("This check could not be completed.") from exc
    changed_card = bool(card.more_context)
    tools = ["classifier"]
    if escalation.get("fired"):
        tools.append("escalation")
    if escalation.get("fallback_used"):
        tools.append("fallback_subset")
    if verdict.verdict == CLOSED:
        tools.append("history_skipped")
        tools.append("guidance_skipped")
    else:
        tools.append("history")
        if card.charts is not None:
            tools.extend(["trend", "wage_levels"])
        tools.append("guidance" if card.guidance else "guidance_skipped")
    if card.alternatives:
        tools.append("alternatives")
    if ran_orchestrator:
        tools.append("orchestrator")
    log.info(
        "check tools=%s orchestrator_calls=%s changed_card=%s effort=%s cost_usd=%.6f latency_ms=%s",
        ",".join(tools),
        ",".join(item.get("name") or "" for item in optional),
        "true" if changed_card else "false",
        effort,
        card.cost_usd,
        card.latency_ms,
    )
    return card
