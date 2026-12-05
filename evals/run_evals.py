"""Eval harness.

  python -m evals.run_evals --dry-run     at most 10 rows: planted.csv plus the Grainger posting
  python -m evals.run_evals --estimate    cost estimate for the full labeled run, no model calls
  python -m evals.run_evals --full        sentence eval, full postings, and planted.csv

Methods: keywords only, LLM only, and LLM plus the rule combiner.
The 3-run consistency check is evals/run_phase3.py. The critic was cut (D-086).
Real and planted rows are scored separately. Sentence rows and full postings are scored separately.
"""
import argparse
import csv
import json
import re
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.config import ConfigError, load_config
from app.data.history import SOME
from app.pipeline.classifier import classify
from app.pipeline.prescan import Prescan, prescan, silent_prescan
from app.pipeline.verdict import combine
from evals.fewshot import SPLIT_PATH, build_split, planted_rows, sentence_rows
from evals.metrics import score
from evals.planted_gold import inserted_only_label, planted_posting_gold

ROOT = Path(__file__).resolve().parents[1]
POSTINGS = ROOT / "data" / "examples" / "postings"
GRAINGER = POSTINGS / "grainger_ds_intern.txt"
RUNS = ROOT / "evals" / "runs"
RESULTS = ROOT / "evals" / "results.md"
DRY_RUN_LIMIT = 10
FULL_BUDGET_USD = 15.0

_EXPLICIT = {
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
    "explicitly_welcomes",
}


def _role_and_situation(title: str):
    if re.search(r"\bintern(ship)?\b", title or "", re.I):
        return "internship", "CPT"
    return "full_time", "OPT"


def grainger_row() -> dict:
    title = "Data Science Intern (Summer 2027)"
    role, situation = _role_and_situation(title)
    return {
        "id": "grainger_ds_intern",
        "origin": "real",
        "level": "posting",
        "id_prefix": "posting",
        "company": "W.W. Grainger, Inc.",
        "title": title,
        "text": GRAINGER.read_text(encoding="utf-8"),
        "gold_label": "authorized_to_work_only",
        "gold_evidence_source": "platform_field",
        "gold_mandatory": "na",
        "label_status": "spec",
        "situation": situation,
        "role_type": role,
        "history_strength": SOME,
    }


def planted_gold_label(sentence: str) -> str:
    """Inserted sentence alone. Posting gold also checks the original text."""
    return inserted_only_label(sentence)


def planted_eval_row(row: dict):
    """Gold is the most restrictive label on the inserted sentence and the original text.

    Controls (planted=no) are not scored. real_sentences.csv is not used.
    """
    if row.get("planted") != "yes":
        return None
    role, situation = _role_and_situation(row["title"])
    gold = planted_posting_gold(row)
    return {
        "id": row["id"],
        "origin": "planted",
        "level": "posting",
        "id_prefix": "planted",
        "company": row["company"],
        "title": row["title"],
        "text": row["description"],
        "gold_label": gold["label"],
        "gold_evidence_source": "employer_text",
        "gold_mandatory": gold["mandatory"],
        "gold_quote": gold["quote"],
        "gold_basis": gold["basis"],
        "label_status": "most_restrictive",
        "situation": situation,
        "role_type": role,
        "history_strength": SOME,
    }


def pool_ids(split: dict | None = None) -> set[str]:
    split = split if split is not None else build_split()
    return set(split["pool_ids"]) | set(split["held_out_sibling_ids"])


def _sentence_text(row: dict) -> str:
    """Place a platform sentence under At a glance so the pre-scan can see the source."""
    if row.get("evidence_source") == "platform_field":
        return f"At a glance\n{row['text']}\n\nJob description\n"
    return row["text"]


def sentence_eval_rows(split: dict) -> list[dict]:
    by_id = {row["id"]: row for row in sentence_rows()}
    chosen = []
    for rid in split["sentence_eval_ids"]:
        row = by_id[rid]
        role = row["role_type"]
        situation = "CPT" if role == "internship" else "OPT"
        prefix = rid[0] if rid[:1] in ("r", "c", "w") else "other"
        chosen.append({
            "id": rid,
            "origin": "real",
            "level": "sentence",
            "id_prefix": prefix,
            "company": row["company"],
            "title": row["role_title"],
            "text": _sentence_text(row),
            "gold_label": row["label"],
            "gold_evidence_source": row["evidence_source"],
            "gold_mandatory": row["mandatory"],
            "label_status": "labeled",
            "situation": situation,
            "role_type": role,
            "history_strength": SOME,
        })
    return chosen


def posting_eval_rows() -> list[dict]:
    chosen = []
    seen = set()
    with (POSTINGS / "MANIFEST.csv").open(newline="", encoding="utf-8") as f:
        manifest = list(csv.DictReader(f))
    for row in manifest:
        source = row["deciding_evidence_source"]
        gold_source = "employer_text" if "employer_text" in source else "platform_field"
        role = row["role_type"] or _role_and_situation(row["role_title"])[0]
        situation = "CPT" if role == "internship" else "OPT"
        chosen.append({
            "id": Path(row["file"]).stem,
            "origin": "real",
            "level": "posting",
            "id_prefix": "posting",
            "company": row["company"],
            "title": row["role_title"],
            "text": (POSTINGS / row["file"]).read_text(encoding="utf-8"),
            "gold_label": row["posting_label"],
            "gold_evidence_source": gold_source,
            "gold_mandatory": row["mandatory"],
            "label_status": "labeled",
            "situation": situation,
            "role_type": role,
            "history_strength": SOME,
        })
        seen.add(row["file"])
    if "grainger_ds_intern.txt" not in seen:
        chosen.append(grainger_row())
    return chosen


def select_rows(mode: str, limit: int = DRY_RUN_LIMIT) -> list[dict]:
    """mode 'dry' is at most `limit` rows of planted.csv plus Grainger.

    mode 'full' is the sentence eval set, every full posting, and every planted=yes row.
    Few-shot pool sentences and their posting siblings are not eval rows.
    """
    if mode not in ("dry", "full"):
        raise ValueError(mode)
    held_out = pool_ids()
    planted = []
    for row in planted_rows():
        ev = planted_eval_row(row)
        if ev is None:
            continue
        planted.append(ev)
    if mode == "dry":
        chosen = planted[: limit - 1] + [grainger_row()]
    else:
        split = build_split()
        chosen = sentence_eval_rows(split) + posting_eval_rows() + planted
    overlap = held_out & {r["id"] for r in chosen}
    if overlap:
        raise RuntimeError(f"eval rows overlap the few-shot pool: {sorted(overlap)}")
    return chosen


def gold_verdict_of(row: dict):
    """Verdict of the gold category under the same combiner the predictions use."""
    category = row["gold_label"]
    # Preferred clearance is the citizenship label with mandatory no. The verdict is NOT MENTIONED (D-072, D-077).
    if category == "citizenship_or_clearance_required" and row["gold_mandatory"] in ("no", False):
        category = "silent"
    source = row["gold_evidence_source"] if category != "silent" else ""
    hard = category == "citizenship_or_clearance_required" and row["gold_mandatory"] in (True, "yes")
    rule = Prescan(category, hard and source == "employer_text", "", source,
                   "gold", category in _EXPLICIT, False)
    return combine(rule, None, row["situation"], row["history_strength"], row["role_type"])


def _retryable_llm_error(exc: BaseException) -> bool:
    """Rate limits and brief outages only. An auth failure is not retried."""
    text = f"{type(exc).__name__} {exc}".lower()
    if any(token in text for token in ("401", "403", "unauthenticated", "permission denied", "api key not valid")):
        return False
    return any(token in text for token in (
        "429", "rate limit", "resource exhausted", "503", "unavailable", "timeout", "timed out", "deadline",
        "apiconnectionerror", "server disconnected", "connection reset", "connection aborted", "disconnect",
    ))


def _safe_error(exc: BaseException) -> str:
    text = f"{type(exc).__name__}: {exc}"
    text = re.sub(r"AIza[0-9A-Za-z_\-]+", "[redacted]", text)
    text = re.sub(r"(api[_ ]?key['\"]?\s*[:=]\s*)\S+", r"\1[redacted]", text, flags=re.I)
    return text[:300]


def llm_block_reason(cfg) -> str:
    """Empty string when a call can be attempted. Otherwise a short reason with no secrets."""
    try:
        from app.llm import route_kwargs
        route_kwargs(cfg)
    except ConfigError as exc:
        return str(exc)
    route = (cfg.get("llm") or {}).get("route")
    if route == "vertex_ai":
        try:
            import google.auth
            google.auth.default()
        except Exception as exc:  # no ADC on this machine
            return ("Vertex credentials are not available (" + type(exc).__name__
                    + "). Add a Gemini API key in config.yaml (gitignored) to call the classifier.")
    return ""


def _view(result, pred_label, pred_verdict, pred_source):
    return {
        "id": result["id"],
        "origin": result["origin"],
        "level": result.get("level", ""),
        "id_prefix": result.get("id_prefix", ""),
        "gold_label": result["gold_label"],
        "gold_verdict": result["gold_verdict"],
        "gold_evidence_source": result["gold_evidence_source"],
        "gold_mandatory": result["gold_mandatory"],
        "pred_label": pred_label,
        "pred_verdict": pred_verdict,
        "pred_evidence_source": pred_source,
    }


def score_methods(results: list[dict], llm_ran: bool) -> dict:
    keywords = [
        _view(r, r["keywords"]["pred_label"], r["keywords"]["pred_verdict"],
              r["keywords"]["pred_evidence_source"])
        for r in results
    ]
    out = {"keywords": score(keywords)}
    if not llm_ran:
        out["llm_only"] = None
        out["llm_plus_rules"] = None
        return out
    ran = [r for r in results if r.get("llm")]
    out["llm_only"] = score([
        _view(r, r["llm"]["pred_label"], r["llm"]["llm_only_verdict"], r["llm"]["pred_evidence_source"])
        for r in ran
    ])
    out["llm_plus_rules"] = score([
        _view(r, r["llm"]["pred_label"], r["llm"]["llm_plus_rules_verdict"], r["llm"]["pred_evidence_source"])
        for r in ran
    ])
    return out


def _redact(text: str) -> str:
    text = re.sub(r"AIza[0-9A-Za-z_\-]+", "[redacted]", text or "")
    text = re.sub(r"(api[_ ]?key['\"]?\s*[:=]\s*)\S+", r"\1[redacted]", text, flags=re.I)
    return text


_AUTHORIZED_VERDICTS = ("OPEN", "OPEN WITH RISK")


def _gold_for_mapping(row, authorized_verdict):
    gold = row["gold_verdict"]
    if row["gold_label"] == "authorized_to_work_only" and gold in _AUTHORIZED_VERDICTS:
        return authorized_verdict
    return gold


def _pred_for_mapping(label, verdict, reason, authorized_verdict):
    if (label == "authorized_to_work_only" and reason == "authorized_to_work_only"
            and verdict in _AUTHORIZED_VERDICTS):
        return authorized_verdict
    return verdict


def _method_fields(row, method):
    if method == "keywords":
        block = row["keywords"]
        return (block["pred_label"], block["pred_verdict"], block.get("reason") or "",
                block["pred_evidence_source"])
    llm = row.get("llm") or {}
    if method == "llm_only":
        return (llm.get("pred_label"), llm.get("llm_only_verdict"), llm.get("llm_only_reason") or "",
                llm.get("pred_evidence_source"))
    return (llm.get("pred_label"), llm.get("llm_plus_rules_verdict"), llm.get("llm_plus_rules_reason") or "",
            llm.get("pred_evidence_source"))


def rescore_authorized(results, method, authorized_verdict):
    """Rescore saved rows under one authorized_to_work_only verdict. Does not call the model."""
    views = []
    for row in results:
        if method != "keywords" and not row.get("llm"):
            continue
        label, verdict, reason, source = _method_fields(row, method)
        views.append({
            "id": row["id"],
            "origin": row["origin"],
            "level": row.get("level", ""),
            "id_prefix": row.get("id_prefix", ""),
            "gold_label": row["gold_label"],
            "gold_verdict": _gold_for_mapping(row, authorized_verdict),
            "gold_evidence_source": row["gold_evidence_source"],
            "gold_mandatory": row["gold_mandatory"],
            "pred_label": label,
            "pred_verdict": _pred_for_mapping(label, verdict, reason, authorized_verdict),
            "pred_evidence_source": source,
        })
    return score(views)


def evaluate(rows, cfg, run_index=0, complete_fn=None, budget_usd=8.0, cache_path=None):
    """Run the harness on these rows. complete_fn=None uses LiteLLM unless credentials are missing.

    When cache_path is set, every raw model response is appended there so verdicts can be
    re-scored without another API call. The file never contains the API key.
    """
    reason = "" if complete_fn is not None else llm_block_reason(cfg)
    do_llm = complete_fn is not None or reason == ""
    if do_llm and complete_fn is None:
        from app.llm import complete
        base = complete
    else:
        base = complete_fn
    held = {"id": "", "attempt": 0, "reasoning": ""}

    def caching_fn(call_cfg, step, messages, reasoning_effort="", response_schema=None):
        held["attempt"] += 1
        result = base(call_cfg, step, messages, reasoning_effort=reasoning_effort,
                      response_schema=response_schema)
        reasoning = _redact(result.get("reasoning_content") or "")
        if reasoning:
            held["reasoning"] = reasoning
        if cache_path is not None:
            record = {
                "id": held["id"],
                "attempt": held["attempt"],
                "text": _redact(result.get("text") or ""),
                "reasoning_content": reasoning,
                "model": result.get("model") or "",
                "latency_s": result.get("latency_s"),
                "cost_usd": result.get("cost_usd"),
                "input_tokens": result.get("input_tokens"),
                "output_tokens": result.get("output_tokens"),
                "reasoning_effort": reasoning_effort,
            }
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            with cache_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return result

    fn = caching_fn if do_llm else None
    results = []
    spent = 0.0
    stopped = ""
    for row in rows:
        held["id"] = row["id"]
        held["attempt"] = 0
        held["reasoning"] = ""
        rule = prescan(row["text"])
        kw = combine(rule, None, row["situation"], row["history_strength"], row["role_type"])
        gold = gold_verdict_of(row)
        item = {
            "id": row["id"],
            "origin": row["origin"],
            "level": row.get("level", ""),
            "id_prefix": row.get("id_prefix", ""),
            "company": row["company"],
            "title": row["title"],
            "label_status": row["label_status"],
            "gold_label": row["gold_label"],
            "gold_evidence_source": row["gold_evidence_source"],
            "gold_mandatory": row["gold_mandatory"],
            "gold_verdict": gold.verdict,
            "situation": row["situation"],
            "role_type": row["role_type"],
            "history_strength": row["history_strength"],
            "keywords": {
                "pred_label": rule.category,
                "pred_verdict": kw.verdict,
                "pred_evidence_source": rule.evidence_source or "none",
                "evidence_quote": rule.evidence_quote,
                "matched_rule": rule.matched_rule,
                "hard_block": rule.hard_block,
                "reason": kw.reason,
                "tag": kw.tag,
            },
            "llm": None,
        }
        if do_llm and not stopped:
            if spent >= budget_usd:
                stopped = "per-run budget reached"
            else:
                clf = None
                for attempt in range(6):
                    try:
                        clf = classify(cfg, row["text"], run_index=run_index, rule=rule, complete_fn=fn)
                        break
                    except Exception as exc:
                        if attempt < 5 and _retryable_llm_error(exc):
                            time.sleep(min(60, 2 ** (attempt + 1)))
                            continue
                        stopped = _safe_error(exc)
                        item["llm_error"] = stopped
                        break
                if clf is None:
                    results.append(item)
                    continue
                only = combine(silent_prescan(), clf, row["situation"], row["history_strength"], row["role_type"])
                both = combine(rule, clf, row["situation"], row["history_strength"], row["role_type"])
                item["llm"] = {
                    "run_index": clf.run_index,
                    "parse_error": clf.parse_error,
                    "quote_in_posting": clf.quote_in_posting,
                    "pred_label": None if clf.parse_error else clf.category,
                    "evidence_quote": clf.evidence_quote,
                    "pred_evidence_source": clf.evidence_source,
                    "mandatory": clf.mandatory,
                    "confidence": clf.confidence,
                    "role_type": clf.role_type,
                    "employer_name": clf.employer_name,
                    "reasoning_effort": clf.reasoning_effort,
                    "model": clf.model,
                    "cost_usd": clf.cost_usd,
                    "latency_s": round(clf.latency_s, 3),
                    "input_tokens": clf.input_tokens,
                    "output_tokens": clf.output_tokens,
                    "llm_only_verdict": only.verdict,
                    "llm_only_reason": only.reason,
                    "llm_plus_rules_verdict": both.verdict,
                    "llm_plus_rules_reason": both.reason,
                    "tag": both.tag,
                    "reasoning_excerpt": (held["reasoning"] or "")[:500],
                }
                spent += clf.cost_usd or 0
        results.append(item)
    methods = score_methods(results, llm_ran=any(r.get("llm") for r in results))
    return {
        "results": results,
        "methods": methods,
        "llm_called": any(r.get("llm") for r in results),
        "llm_skipped_reason": "" if any(r.get("llm") for r in results) else (reason or stopped),
        "llm_stopped": stopped,
        "cost_usd": round(spent, 6),
        "run_index": run_index,
    }


def _fmt_rate(block):
    if not block or block.get("rate") is None:
        return "n/a (0 rows)"
    return f"{block['count']}/{block['denominator']} ({block['rate']:.0%})"


def _fmt_acc(block):
    if not block or block.get("rate") is None:
        return "n/a (0 rows)"
    return f"{block['correct']}/{block['denominator']} ({block['rate']:.0%})"


# December 2026 promo and the January 2027 rate (D-014). The config table is January.
_DEC_PRICES = (0.75, 3.75)
_JAN_PRICES = (1.50, 7.50)


def _item_prices(llm: dict) -> tuple[float, float, float]:
    inp = llm.get("input_tokens") or 0
    out = llm.get("output_tokens") or 0
    dec = inp / 1_000_000 * _DEC_PRICES[0] + out / 1_000_000 * _DEC_PRICES[1]
    jan = inp / 1_000_000 * _JAN_PRICES[0] + out / 1_000_000 * _JAN_PRICES[1]
    return dec, jan, llm.get("latency_s") or 0


def _fmt_prf(block):
    if block["support"] == 0 and block["tp"] == 0 and block["fp"] == 0:
        return "n/a"
    prec = "n/a" if block["precision"] is None else f"{block['precision']:.0%}"
    rec = "n/a" if block["recall"] is None else f"{block['recall']:.0%}"
    return f"P {prec} / R {rec} (support {block['support']})"


def render_markdown(summary: dict) -> str:
    when = summary["when_et"]
    lines = [
        f"## {summary['run_id']}",
        "",
        f"- When: {when}",
        f"- Kind: {summary['kind']}. This is not a full eval." if summary["kind"] == "dry-run"
        else f"- Kind: {summary['kind']}.",
        f"- Rows: {summary['n_rows']} (planted {summary['n_planted']}, real {summary['n_real']}"
        + (f", sentence {summary.get('n_sentence', 0)}, posting {summary.get('n_posting', 0)}").rstrip()
        + ").",
        f"- Few-shot run index: {summary['run_index']} (one run; the 3-run consistency check is Phase 3).",
        "- Few-shot pool: evals/datasets/split.json and fewshot_pool.proposed.json (PROPOSED, real sentences, two per label). Eval rows do not include the pool or a sibling from the same posting. Full postings are eval only. Planted rows are separate.",
        "- Planted gold is the most restrictive label across the inserted sentence and any original sentence that matches LABELING.md. The Grainger row is the spec case: authorized_to_work_only, platform_field, and it must not be CLOSED.",
        "- History strength passed to the combiner is \"some history\" for every row. This run does not query the LCA database.",
        "- Methods: keywords only; LLM only; LLM plus the rule combiner. LLM + critic + 3-run consistency: not run (Phase 3).",
        f"- LLM: {summary['llm_status']}",
        f"- Cost (config price table, D-014): ${summary['cost_usd']:.4f}",
        "",
    ]
    lines.append("### Rows")
    lines.append("")
    lines.append("| id | origin | gold label | gold verdict | keywords label | keywords verdict | llm label | llm + rules verdict |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for row in summary["results"]:
        llm = row.get("llm") or {}
        lines.append("| {id} | {origin} | {gold} | {gv} | {kl} | {kv} | {ll} | {lv} |".format(
            id=row["id"],
            origin=row["origin"],
            gold=row["gold_label"],
            gv=row["gold_verdict"],
            kl=row["keywords"]["pred_label"],
            kv=row["keywords"]["pred_verdict"],
            ll=llm.get("pred_label", "") if llm else "",
            lv=llm.get("llm_plus_rules_verdict", "") if llm else "",
        ))
    lines.append("")
    for name, title in (
        ("keywords", "Keywords only"),
        ("llm_only", "LLM only"),
        ("llm_plus_rules", "LLM plus rules"),
    ):
        lines.append(f"### {title}")
        lines.append("")
        block = summary["methods"].get(name)
        if not block:
            lines.append("Not run.")
            lines.append("")
            continue
        lines.append(
            "Label metrics (these do not change if authorized_to_work_only maps to OPEN "
            "instead of OPEN WITH RISK):"
        )
        lines.append("")
        lines.append("| label | precision / recall |")
        lines.append("|---|---|")
        for label, stats in block["per_label"].items():
            lines.append(f"| {label} | {_fmt_prf(stats)} |")
        lines.append("")
        lines.append("Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK, D-082):")
        lines.append("")
        lines.append(
            "Overall verdict accuracy (predicted verdict equals gold verdict, all 5 verdicts): "
            f"{_fmt_acc(block.get('verdict_accuracy'))}"
        )
        lines.append(f"False OPEN (worst error): {_fmt_rate(block['false_open'])}")
        lines.append(f"False CLOSED: {_fmt_rate(block['false_closed'])}")
        lines.append(f"UNCLEAR: {_fmt_rate(block['unclear'])}")
        mentioned = block["not_mentioned"]
        pred_rate = mentioned.get("predicted_rate")
        pred_txt = "n/a" if pred_rate is None else f"{pred_rate:.0%}"
        lines.append(
            "NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): "
            f"{mentioned['correct']}/{mentioned['gold']} gold rows, predicted {mentioned['predicted']}/{block['rows']} ({pred_txt})"
        )
        pair = block.get("sponsorship_confusion") or {}
        if pair:
            lines.append(
                "excludes_f1_students vs no_sponsorship_offered: "
                f"excludes predicted as no_sponsorship {pair['excludes_predicted_no_sponsorship']}/{pair['gold_excludes']}, "
                f"no_sponsorship predicted as excludes {pair['no_sponsorship_predicted_excludes']}/{pair['gold_no_sponsorship']}"
            )
        lines.append(f"Missed hard blocks (mandatory, employer text, verdict not CLOSED): {_fmt_rate(block['missed_hard_blocks'])}")
        lines.append("")
        lines.append("By evidence_source (label accuracy on rows whose gold source is that value):")
        lines.append("")
        for source, stats in block["by_evidence_source"].items():
            acc = "n/a" if stats["label_accuracy"] is None else f"{stats['label_accuracy']:.0%}"
            lines.append(f"- {source}: {stats['label_correct']}/{stats['rows']} labels correct ({acc})")
        lines.append("")
        lines.append("Real and planted, separately:")
        lines.append("")
        for origin, stats in block["by_origin"].items():
            n = stats["rows"]
            noun = "row" if n == 1 else "rows"
            lines.append(
                f"- {origin}: {n} {noun}, verdict accuracy {_fmt_acc(stats.get('verdict_accuracy'))}, "
                f"false OPEN {_fmt_rate(stats['false_open'])}, "
                f"false CLOSED {_fmt_rate(stats['false_closed'])}, UNCLEAR {_fmt_rate(stats['unclear'])}"
            )
            for label, label_stats in stats["per_label"].items():
                if label_stats["support"] or label_stats["fp"]:
                    lines.append(f"  - {label}: {_fmt_prf(label_stats)}")
        lines.append("")
        if block.get("by_level"):
            lines.append("Sentence-level and full postings:")
            lines.append("")
            for level, stats in block["by_level"].items():
                lines.append(
                    f"- {level}: {stats['rows']} rows, verdict accuracy {_fmt_acc(stats.get('verdict_accuracy'))}, "
                    f"false OPEN {_fmt_rate(stats['false_open'])}, "
                    f"false CLOSED {_fmt_rate(stats['false_closed'])}, UNCLEAR {_fmt_rate(stats['unclear'])}"
                )
            lines.append("")
        if block.get("by_id_prefix"):
            lines.append("By sentence id prefix (r / c / w):")
            lines.append("")
            for prefix, stats in block["by_id_prefix"].items():
                if not stats["rows"]:
                    continue
                lines.append(
                    f"- {prefix}: {stats['rows']} rows, verdict accuracy {_fmt_acc(stats.get('verdict_accuracy'))}, "
                    f"false OPEN {_fmt_rate(stats['false_open'])}, false CLOSED {_fmt_rate(stats['false_closed'])}"
                )
                for label, label_stats in stats["per_label"].items():
                    if label_stats["support"] or label_stats["fp"]:
                        lines.append(f"  - {label}: {_fmt_prf(label_stats)}")
            lines.append("")
    lines.extend(_mapping_lines(summary))
    lines.append("### Full posting misses")
    lines.append("")
    lines.extend(_posting_miss_lines(summary, "keywords"))
    if summary.get("llm_called"):
        lines.append("")
        lines.extend(_posting_miss_lines(summary, "llm_only"))
        lines.append("")
        lines.extend(_posting_miss_lines(summary, "llm_plus_rules"))
    lines.append("")
    priced = [_item_prices(r["llm"]) for r in summary["results"] if r.get("llm")]
    if priced:
        decs = [p[0] for p in priced]
        jans = [p[1] for p in priced]
        lats = [p[2] for p in priced]
        lines.append(
            "Latency per item is model time only. The gap between calls is not included "
            f"(the timer in app/llm.py starts after pacing). Mean {sum(lats) / len(lats):.2f}s, "
            f"max {max(lats):.2f}s."
        )
        lines.append(
            "Cost per item at the December 2026 price ($0.75 / $3.75 per 1M): "
            f"mean ${sum(decs) / len(decs):.4f}, max ${max(decs):.4f}."
        )
        lines.append(
            "Cost per item at the January 2027 price ($1.50 / $7.50 per 1M): "
            f"mean ${sum(jans) / len(jans):.4f}, max ${max(jans):.4f}."
        )
        lines.append("")
    if summary.get("llm_called"):
        lines.extend(_row_note_lines(summary["results"], "llm_plus_rules"))
        lines.append("")
    lines.append("pass^3 consistency: not run (Phase 3).")
    lines.append("")
    return "\n".join(lines)


def _quote_for(row, method) -> str:
    if method == "keywords":
        return (row.get("keywords") or {}).get("evidence_quote") or ""
    return ((row.get("llm") or {}).get("evidence_quote") or "")


def _row_note_lines(results, method):
    """UNCLEAR predictions and gold NOT MENTIONED rows the method missed."""
    lines = ["### UNCLEAR rows and NOT MENTIONED misses", ""]
    unclear = []
    missed = []
    for row in results:
        if method != "keywords" and not row.get("llm"):
            continue
        _label, verdict, reason, _source = _method_fields(row, method)
        quote = _quote_for(row, method).replace("\n", " ")[:220]
        if verdict == "UNCLEAR":
            unclear.append(f"- {row['id']}: {reason or 'no reason'}. Quote: {quote}")
        if row.get("gold_verdict") == "NOT MENTIONED" and verdict != "NOT MENTIONED":
            missed.append(
                f"- {row['id']}: predicted {verdict} ({reason or 'no reason'}). Quote: {quote}"
            )
    lines.append(f"UNCLEAR ({method}): {len(unclear)}")
    lines.extend(unclear or ["- none"])
    lines.append("")
    lines.append(f"NOT MENTIONED misses ({method}): {len(missed)}")
    lines.extend(missed or ["- none"])
    return lines


def _mapping_lines(summary):
    lines = [
        "### authorized_to_work_only verdict mapping",
        "",
        "This run kept the accepted mapping: authorized_to_work_only is OPEN WITH RISK "
        "(D-011, D-082; app/pipeline/verdict.py). "
        "Label precision and recall are the same either way. The table rescores the saved verdicts "
        "and does not call the model. A row flips only when its category is authorized_to_work_only "
        "and the combiner reason is authorized_to_work_only. Verdict accuracy counts every verdict, "
        "so a middle-category miss is visible here.",
        "",
        "| method | mapping | verdict accuracy | false OPEN | false CLOSED | UNCLEAR | NOT MENTIONED |",
        "|---|---|---|---|---|---|---|",
    ]
    names = {
        "keywords": "Keywords only",
        "llm_only": "LLM only",
        "llm_plus_rules": "LLM plus rules",
    }
    for method, title in names.items():
        if not summary["methods"].get(method):
            continue
        for mapping, label in (("OPEN WITH RISK", "OPEN WITH RISK (current)"), ("OPEN", "OPEN")):
            block = rescore_authorized(summary["results"], method, mapping)
            mentioned = block["not_mentioned"]
            lines.append(
                f"| {title} | {label} | {_fmt_acc(block.get('verdict_accuracy'))} | "
                f"{_fmt_rate(block['false_open'])} | "
                f"{_fmt_rate(block['false_closed'])} | {_fmt_rate(block['unclear'])} | "
                f"{mentioned['correct']}/{mentioned['gold']} |"
            )
    lines.append("")
    return lines


def _posting_miss_lines(summary, method):
    titles = {
        "keywords": "Keywords",
        "llm_only": "LLM only",
        "llm_plus_rules": "LLM plus rules",
    }
    lines = [f"{titles[method]}:"]
    misses = []
    for row in summary["results"]:
        if row.get("level") != "posting" or row["origin"] != "real":
            continue
        if method == "keywords":
            pred_label = row["keywords"]["pred_label"]
            pred_verdict = row["keywords"]["pred_verdict"]
            reason = row["keywords"].get("reason") or ""
            quote = row["keywords"].get("evidence_quote") or ""
            reasoning = reason
        else:
            llm = row.get("llm") or {}
            if not llm:
                continue
            pred_label = llm.get("pred_label")
            if method == "llm_only":
                pred_verdict = llm.get("llm_only_verdict")
                reason = llm.get("llm_only_reason") or ""
            else:
                pred_verdict = llm.get("llm_plus_rules_verdict")
                reason = llm.get("llm_plus_rules_reason") or ""
            quote = llm.get("evidence_quote") or ""
            reasoning = (llm.get("reasoning_excerpt") or reason).replace("\n", " ")
        if pred_label != row["gold_label"] or pred_verdict != row["gold_verdict"]:
            misses.append((row, pred_label, pred_verdict, reason, quote, reasoning))
    if not misses:
        lines.append("Matched the manifest label and the gold verdict on every real full posting.")
        return lines
    for row, pred_label, pred_verdict, reason, quote, reasoning in misses:
        lines.append(
            f"- {row['id']}: gold {row['gold_label']} / {row['gold_verdict']}; "
            f"predicted {pred_label} / {pred_verdict} ({reason}). "
            f"Quote: {quote[:240]}. Reasoning: {reasoning[:300]}"
        )
    return lines


def estimate_cost(rows, cfg) -> dict:
    """Conservative USD estimate from the config price table. Does not call the model.

    Input tokens are characters / 4, including one built prompt so the few-shot overhead is real.
    Output tokens assume 800 for a low-effort call and 8000 for a high-effort call, which leaves
    room for reasoning tokens. The January 2027 rates in config.yaml are used on purpose.
    """
    from app.pipeline.classifier import build_messages, reasoning_effort as effort_for

    prices = (cfg.get("prices") or {}).get("gemini-3.8-flash") or {"input": 1.50, "output": 7.50}
    sample = build_messages(rows[0]["text"] if rows else "sample", 0)
    overhead_chars = sum(len(m.get("content") or "") for m in sample) - len(rows[0]["text"] if rows else "sample")
    in_tokens = 0
    out_tokens = 0
    high = 0
    for row in rows:
        rule = prescan(row["text"])
        in_tokens += max(1, (overhead_chars + len(row["text"])) // 4)
        if effort_for(rule) == "high":
            out_tokens += 8000
            high += 1
        else:
            out_tokens += 800
    usd = in_tokens / 1_000_000 * float(prices["input"]) + out_tokens / 1_000_000 * float(prices["output"])
    return {
        "rows": len(rows),
        "high_effort_rows": high,
        "input_tokens": in_tokens,
        "output_tokens": out_tokens,
        "usd": round(usd, 2),
        "input_price": float(prices["input"]),
        "output_price": float(prices["output"]),
    }


BASELINE_RUN = "20261203T211019Z-full"


def with_corrected_planted_gold(results: list[dict]) -> list[dict]:
    """Replace planted gold with the current posting-level gold. Does not call the model."""
    current = {r["id"]: r for r in select_rows("full") if r["origin"] == "planted"}
    out = []
    for row in results:
        copied = json.loads(json.dumps(row))
        gold = current.get(copied["id"])
        if gold is None:
            out.append(copied)
            continue
        copied["gold_label"] = gold["gold_label"]
        copied["gold_mandatory"] = gold["gold_mandatory"]
        copied["gold_evidence_source"] = gold["gold_evidence_source"]
        copied["gold_verdict"] = gold_verdict_of(copied).verdict
        out.append(copied)
    return out


def _method_snapshot(block):
    if not block:
        return "not run"
    mentioned = block["not_mentioned"]
    return (
        f"{_fmt_acc(block.get('verdict_accuracy'))} | {_fmt_rate(block['false_open'])} | "
        f"{_fmt_rate(block['false_closed'])} | {_fmt_rate(block['unclear'])} | "
        f"{mentioned['correct']}/{mentioned['gold']}"
    )


def _price_lines(title, results):
    priced = [_item_prices(r["llm"]) for r in results if r.get("llm")]
    if not priced:
        return [f"{title}: no model calls."]
    decs = [p[0] for p in priced]
    jans = [p[1] for p in priced]
    lats = [p[2] for p in priced]
    return [
        f"{title}: model time mean {sum(lats) / len(lats):.2f}s, max {max(lats):.2f}s "
        "(pacing excluded).",
        f"{title}: December 2026 price mean ${sum(decs) / len(decs):.4f}, max ${max(decs):.4f}.",
        f"{title}: January 2027 price mean ${sum(jans) / len(jans):.4f}, max ${max(jans):.4f}.",
    ]


def side_by_side_markdown(run2_results: list[dict], run2_id: str) -> str:
    path = RUNS / BASELINE_RUN / "rows.jsonl"
    if not path.exists():
        return ""
    run1 = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    corrected = with_corrected_planted_gold(run1)
    recorded = score_methods(run1, llm_ran=any(r.get("llm") for r in run1))
    fair = score_methods(corrected, llm_ran=any(r.get("llm") for r in corrected))
    second = score_methods(run2_results, llm_ran=any(r.get("llm") for r in run2_results))
    lines = [
        "### Run 1 vs run 2",
        "",
        f"Run 1 is `{BASELINE_RUN}`. Run 2 is `{run2_id}`.",
        "The fair columns rescore run 1 against the corrected planted gold. "
        "Those predictions are the saved ones. No model was called for that column.",
        "Prompt rules for a future-role clearance, a statement that US work authorization is not required, "
        "and the federal I-9 line and bare headings were added after run 1. "
        "Run 2 is not a clean held-out result (D-083).",
        "",
        "| method | run | verdict accuracy | false OPEN | false CLOSED | UNCLEAR | NOT MENTIONED |",
        "|---|---|---|---|---|---|---|",
    ]
    names = (
        ("keywords", "Keywords only"),
        ("llm_only", "LLM only"),
        ("llm_plus_rules", "LLM plus rules"),
    )
    sets = (
        ("Run 1 as recorded", recorded),
        ("Run 1 corrected gold", fair),
        ("Run 2", second),
    )
    for key, title in names:
        for label, methods in sets:
            block = methods.get(key)
            if not block:
                continue
            lines.append(f"| {title} | {label} | {_method_snapshot(block)} |")
    lines.append("")
    fair_labels = (fair.get("llm_plus_rules") or {}).get("per_label") or {}
    second_labels = (second.get("llm_plus_rules") or {}).get("per_label") or {}
    if fair_labels and second_labels:
        lines.append("LLM plus rules, label precision / recall. Run 1 uses the corrected planted gold.")
        lines.append("")
        lines.append("| label | run 1 corrected | run 2 |")
        lines.append("|---|---|---|")
        for label in fair_labels:
            lines.append(f"| {label} | {_fmt_prf(fair_labels[label])} | {_fmt_prf(second_labels[label])} |")
        lines.append("")
    lines.append("### UNCLEAR and NOT MENTIONED misses, LLM plus rules")
    lines.append("")
    lines.append("Run 1 corrected gold:")
    lines.extend(_row_note_lines(corrected, "llm_plus_rules")[2:])
    lines.append("")
    lines.append("Run 2:")
    lines.extend(_row_note_lines(run2_results, "llm_plus_rules")[2:])
    lines.append("")
    lines.extend(_price_lines("Run 1", run1))
    lines.extend(_price_lines("Run 2", run2_results))
    lines.append("")
    return "\n".join(lines)


def write_run(payload, out_dir: Path, results_path: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(payload["summary_json"], indent=2) + "\n")
    with (out_dir / "rows.jsonl").open("w", encoding="utf-8") as f:
        for row in payload["results"]:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    section = payload["markdown"]
    if results_path.exists():
        previous = results_path.read_text(encoding="utf-8")
        if not previous.endswith("\n"):
            previous += "\n"
        results_path.write_text(previous + "\n" + section, encoding="utf-8")
    else:
        header = (
            "# Eval results\n\n"
            "Each run is appended. Dry runs are not a full eval. "
            "Real and planted rows are scored separately. "
            "Per-label precision and recall are not collapsed into one accuracy number.\n\n"
        )
        results_path.write_text(header + section, encoding="utf-8")


def run(mode: str, cfg, config_path: str, out_root: Path, results_path: Path, complete_fn=None,
        run_index: int = 0):
    rows = select_rows("dry" if mode == "dry-run" else "full")
    budget = float((cfg.get("eval") or {}).get("per_run_budget_usd", 8))
    if mode == "full":
        budget = max(budget, FULL_BUDGET_USD)
    now_et = datetime.now(ZoneInfo("America/New_York"))
    stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-{mode}"
    out_dir = out_root / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = evaluate(rows, cfg, run_index=run_index, complete_fn=complete_fn, budget_usd=budget,
                   cache_path=out_dir / "llm_responses.jsonl")
    if raw["llm_called"] and raw["llm_stopped"]:
        llm_status = f"stopped: {raw['llm_stopped']}"
    elif raw["llm_called"]:
        llm_status = "called"
    else:
        llm_status = "not called. " + (raw["llm_skipped_reason"] or "no reason recorded")
    summary = {
        "run_id": run_id,
        "kind": mode,
        "when_et": now_et.strftime("%Y-%m-%d %I:%M %p ET"),
        "n_rows": len(raw["results"]),
        "n_planted": sum(r["origin"] == "planted" for r in raw["results"]),
        "n_real": sum(r["origin"] == "real" for r in raw["results"]),
        "n_sentence": sum(r.get("level") == "sentence" for r in raw["results"]),
        "n_posting": sum(r.get("level") == "posting" for r in raw["results"]),
        "run_index": run_index,
        "llm_status": llm_status,
        "llm_called": raw["llm_called"],
        "cost_usd": raw["cost_usd"],
        "config_path": config_path,
        "results": raw["results"],
        "methods": raw["methods"],
    }
    summary["markdown"] = render_markdown(summary)
    if mode == "full":
        summary["markdown"] += "\n" + side_by_side_markdown(raw["results"], summary["run_id"])
    # JSON summary omits nothing important but drops the duplicated markdown.
    summary_json = {k: v for k, v in summary.items() if k not in ("markdown", "results")}
    summary_json["row_ids"] = [r["id"] for r in raw["results"]]
    summary_json["llm_cache"] = "llm_responses.jsonl"
    write_run({"summary_json": summary_json, "results": raw["results"], "markdown": summary["markdown"]},
              out_dir, results_path)
    summary["out_dir"] = str(out_dir)
    return summary


def resume_run(run_dir: Path, cfg, results_path: Path, budget_usd: float = 4.0):
    """Finish a full run that stopped before every row had a model call.

    Rows that already have a saved model result are kept. The remaining rows are called
    and appended to the same response cache. No completed row is sent again.
    """
    run_dir = Path(run_dir)
    saved = [json.loads(line) for line in (run_dir / "rows.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {row["id"]: row for row in saved}
    selected = select_rows("full")
    todo = [row for row in selected if not (by_id.get(row["id"]) or {}).get("llm")]
    if not todo:
        print(f"{run_dir.name} already has a model result for every row.")
        return 0
    print(f"Resuming {run_dir.name}: {len(todo)} rows still need a model call. Completed rows are not sent again.")
    raw = evaluate(todo, cfg, run_index=0, budget_usd=budget_usd, cache_path=run_dir / "llm_responses.jsonl")
    fresh = {row["id"]: row for row in raw["results"]}
    merged = []
    for row in selected:
        old = by_id.get(row["id"])
        if old and old.get("llm"):
            merged.append(old)
            continue
        got = fresh.get(row["id"])
        merged.append(got if got is not None else old)
    methods = score_methods(merged, llm_ran=any(r.get("llm") for r in merged))
    spent = round(sum((r.get("llm") or {}).get("cost_usd") or 0 for r in merged), 6)
    now_et = datetime.now(ZoneInfo("America/New_York"))
    if raw["llm_stopped"]:
        llm_status = f"stopped: {raw['llm_stopped']}"
    elif all(r.get("llm") for r in merged):
        llm_status = "called"
    else:
        llm_status = "incomplete"
    summary = {
        "run_id": run_dir.name,
        "kind": "full",
        "when_et": now_et.strftime("%Y-%m-%d %I:%M %p ET"),
        "n_rows": len(merged),
        "n_planted": sum(r["origin"] == "planted" for r in merged),
        "n_real": sum(r["origin"] == "real" for r in merged),
        "n_sentence": sum(r.get("level") == "sentence" for r in merged),
        "n_posting": sum(r.get("level") == "posting" for r in merged),
        "run_index": 0,
        "llm_status": llm_status,
        "llm_called": any(r.get("llm") for r in merged),
        "cost_usd": spent,
        "config_path": "config.yaml",
        "results": merged,
        "methods": methods,
    }
    summary["markdown"] = render_markdown(summary) + "\n" + side_by_side_markdown(merged, summary["run_id"])
    summary_json = {k: v for k, v in summary.items() if k not in ("markdown", "results")}
    summary_json["row_ids"] = [r["id"] for r in merged]
    summary_json["llm_cache"] = "llm_responses.jsonl"
    summary_json["resumed"] = True
    (run_dir / "summary.json").write_text(json.dumps(summary_json, indent=2) + "\n")
    with (run_dir / "rows.jsonl").open("w", encoding="utf-8") as handle:
        for row in merged:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    _replace_run_section(results_path, run_dir.name, summary["markdown"])
    print(summary["markdown"])
    print(f"wrote {run_dir}")
    if not all(r.get("llm") for r in merged):
        print(f"Still incomplete: {llm_status}")
        return 1
    return 0


def _replace_run_section(results_path: Path, run_id: str, section: str):
    marker = f"## {run_id}"
    text = results_path.read_text(encoding="utf-8") if results_path.exists() else ""
    start = text.find(marker)
    if start == -1:
        if text and not text.endswith("\n"):
            text += "\n"
        results_path.write_text(text + "\n" + section, encoding="utf-8")
        return
    nxt = text.find("\n## ", start + 1)
    if nxt == -1:
        text = text[:start] + section
    else:
        text = text[:start] + section + text[nxt:]
    if not text.endswith("\n"):
        text += "\n"
    results_path.write_text(text, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run posting-classifier evals.")
    parser.add_argument("--dry-run", action="store_true", help="at most 10 rows, planted.csv and Grainger only")
    parser.add_argument("--full", action="store_true", help="sentence eval, full postings, and planted.csv")
    parser.add_argument("--estimate", action="store_true", help="print a cost estimate and do not call the model")
    parser.add_argument("--resume", type=Path, help="finish a full run directory without repeating completed calls")
    parser.add_argument("--run-index", type=int, default=0, help="few-shot set index, 0, 1, or 2")
    parser.add_argument("--out-root", type=Path, default=RUNS)
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    if sum((args.dry_run, args.full, args.estimate, bool(args.resume))) != 1:
        parser.error("pass exactly one of --dry-run, --estimate, --full, or --resume")
    try:
        cfg, path = load_config()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.resume:
        return resume_run(args.resume, cfg, args.results)
    if args.estimate or args.full:
        est = estimate_cost(select_rows("full"), cfg)
        print(
            f"Cost estimate: ${est['usd']:.2f} for {est['rows']} rows "
            f"({est['high_effort_rows']} high effort) at "
            f"${est['input_price']}/1M input and ${est['output_price']}/1M output. "
            f"Assumed output tokens {est['output_tokens']}."
        )
        if est["usd"] > FULL_BUDGET_USD:
            print(f"Estimate exceeds ${FULL_BUDGET_USD:.0f}. Not running.")
            return 2
        if args.estimate:
            return 0
    mode = "dry-run" if args.dry_run else "full"
    try:
        summary = run(mode, cfg, str(path), args.out_root, args.results, run_index=args.run_index)
    except Exception:
        traceback.print_exc()
        return 1
    print(summary["markdown"])
    print(f"wrote {summary['out_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
