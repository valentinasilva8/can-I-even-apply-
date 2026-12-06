"""Phase 3 evals. Each run stops before it starts if its estimate is over $5.

  python -m evals.run_phase3 --estimate
  python -m evals.run_phase3 --consistency
  python -m evals.run_phase3 --effort low
  python -m evals.run_phase3 --effort high
  python -m evals.run_phase3 --model gemini-4-hydrogen
  python -m evals.run_phase3 --model gemini-3.5-flash-lite

gemini-3.8-flash is not called again for the model table. That row is run 0 of
the consistency run (dynamic effort, the same 8-sentence subset the other models use).

Estimates use run 2 token counts and the config price table (January rates). That
number is higher than the December 2026 promo for 3.8 Flash. A run also stops if
the table cost reaches $5 while it is going.

Effort rule, fixed before looking at the new numbers: keep D-024 unless the all-low
run is within 1 percentage point of all-high on verdict accuracy and does not add
a missed hard block or a false OPEN. Then the proposed policy is always low.

Model rule, already in D-039: use flash-lite for the classifier runs if its macro
F1 is within 3 points of the better of 3.8 Flash and hydrogen, and it adds no
missed hard block and no false OPEN. Switch the main model to hydrogen only if
its verdict accuracy is at least 1 point higher than 3.8 Flash and it adds no
missed hard block and no false OPEN. Otherwise keep 3.8 Flash. The outcome is
logged as PROPOSED.
"""
import argparse
import copy
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.config import ConfigError, load_config
from app.pipeline.classifier import classify
from app.pipeline.consistency import fanout_with_escalation, majority_raw, runs_disagree
from app.pipeline.prescan import prescan, silent_prescan
from app.pipeline.verdict import combine
from evals.fewshot import build_split
from evals.metrics import score
from evals.run_evals import (
    RESULTS,
    RUNS,
    _fmt_acc,
    _fmt_prf,
    _fmt_rate,
    _retryable_llm_error,
    _safe_error,
    _view,
    gold_verdict_of,
    score_methods,
    select_rows,
    sentence_eval_rows,
)

SPEND_CAP = 5.0
RUN2 = RUNS / "20261203T234029Z-full" / "rows.jsonl"
LOW_RUN = RUNS / "20261205T003126Z-effort-low" / "rows.jsonl"
DEC_FLASH = (0.75, 3.75)


def over_cap(usd: float, cap: float = SPEND_CAP) -> bool:
    return usd > cap


def billing_blocked(text: str) -> bool:
    """True when the API refused the call because the account cannot pay."""
    lowered = (text or "").lower()
    return "paymentrequired" in lowered or "prepayment credits" in lowered or " 402" in f" {lowered}"


def _prices(cfg, model: str) -> tuple[float, float]:
    table = (cfg.get("prices") or {}).get(model)
    if not table:
        raise SystemExit(f"No price for {model} in config. Not running.")
    return float(table["input"]), float(table["output"])


def _load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def token_cost(rows: list[dict], price_in: float, price_out: float, effort: str) -> float:
    """One pass at this effort, scaled from run 2 tokens. effort is dynamic, low, or high."""
    low_out, high_out = [], []
    tin = actual_out = 0
    for row in rows:
        llm = row["llm"]
        tin += llm.get("input_tokens") or 0
        out = llm.get("output_tokens") or 0
        actual_out += out
        (high_out if llm.get("reasoning_effort") == "high" else low_out).append(out)
    n = len(rows)
    if effort == "low":
        tout = (sum(low_out) / len(low_out)) * n
    elif effort == "high":
        tout = (sum(high_out) / len(high_out)) * n
    else:
        tout = actual_out
    return tin / 1_000_000 * price_in + tout / 1_000_000 * price_out


def sentence_rows() -> list[dict]:
    return sentence_eval_rows(build_split())


def sentence_low_estimate(cfg, model: str) -> float:
    """One low-effort pass over the sentence eval, from the measured all-low tokens."""
    if not LOW_RUN.is_file():
        raise SystemExit(f"Missing {LOW_RUN}. Cannot estimate the sentence run.")
    ids = {row["id"] for row in sentence_rows()}
    use = [row for row in _load_jsonl(LOW_RUN) if row["id"] in ids and row.get("llm")]
    if len(use) != len(ids):
        raise SystemExit(f"All-low run has {len(use)} of {len(ids)} sentence rows. Not estimating.")
    tin = sum((row["llm"].get("input_tokens") or 0) for row in use)
    tout = sum((row["llm"].get("output_tokens") or 0) for row in use)
    price_in, price_out = _prices(cfg, model)
    return round(tin / 1_000_000 * price_in + tout / 1_000_000 * price_out, 2)


def estimates(cfg) -> dict:
    """USD on the config price table. Does not call the model."""
    if not RUN2.is_file():
        raise SystemExit(f"Missing {RUN2}. Cannot estimate without run 2 tokens.")
    rows = _load_jsonl(RUN2)
    flash = token_cost(rows, *_prices(cfg, "gemini-3.8-flash"), "dynamic")
    return {
        "consistency": round(flash * 3, 2),
        "effort-low": round(token_cost(rows, *_prices(cfg, "gemini-3.8-flash"), "low"), 2),
        "effort-high": round(token_cost(rows, *_prices(cfg, "gemini-3.8-flash"), "high"), 2),
        "model-gemini-3.8-flash": round(flash, 2),
        "model-gemini-4-hydrogen": round(token_cost(rows, *_prices(cfg, "gemini-4-hydrogen"), "dynamic"), 2),
        "model-gemini-3.5-flash-lite": round(
            token_cost(rows, *_prices(cfg, "gemini-3.5-flash-lite"), "dynamic"), 2),
    }


def _print_estimates(est: dict) -> int:
    blocked = [name for name, usd in est.items() if over_cap(usd)]
    for name, usd in est.items():
        print(f"{'STOP' if over_cap(usd) else 'ok'}  {name}: ${usd:.2f} (cap ${SPEND_CAP:.0f})")
    if blocked:
        print("Not running: " + ", ".join(blocked))
        return 2
    return 0


def _with_model(cfg, model: str):
    copied = copy.deepcopy(cfg)
    llm = copied.setdefault("llm", {})
    llm.setdefault("models", {})["classifier"] = model
    # Run 2's slowest call was 54s, so the 60s default cuts off a slow thought.
    llm["timeout_seconds"] = max(int(llm.get("timeout_seconds") or 60), 120)
    return copied


def _keyword_block(row, rule):
    kw = combine(rule, None, row["situation"], row["history_strength"], row["role_type"])
    return {
        "pred_label": rule.category,
        "pred_verdict": kw.verdict,
        "pred_evidence_source": rule.evidence_source or "none",
        "reason": kw.reason,
    }


def _base_item(row, rule):
    return {
        "id": row["id"],
        "origin": row["origin"],
        "level": row.get("level", ""),
        "id_prefix": row.get("id_prefix", ""),
        "gold_label": row["gold_label"],
        "gold_evidence_source": row["gold_evidence_source"],
        "gold_mandatory": row["gold_mandatory"],
        "gold_verdict": gold_verdict_of(row).verdict,
        "situation": row["situation"],
        "role_type": row["role_type"],
        "history_strength": row["history_strength"],
        "keywords": _keyword_block(row, rule),
    }


def _llm_block(clf, only, both) -> dict:
    return {
        "run_index": clf.run_index,
        "parse_error": clf.parse_error,
        "pred_label": None if clf.parse_error else clf.category,
        "evidence_quote": clf.evidence_quote,
        "pred_evidence_source": clf.evidence_source,
        "mandatory": clf.mandatory,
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
    }


def _call_with_retries(fn):
    last = None
    for attempt in range(4):
        try:
            return fn()
        except Exception as exc:
            last = exc
            if attempt < 3 and _retryable_llm_error(exc):
                time.sleep(min(30, 2 ** (attempt + 1)))
                continue
            raise
    raise last


def _append(path: Path, item: dict):
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def _gap(cfg) -> float:
    return float(((cfg.get("eval") or {}).get("min_seconds_between_calls")) or 0)


def run_consistency(rows, cfg, out_dir: Path, done_ids: set[str]):
    """Three parallel subsets per row. Run 0 is also the single-run llm block."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "rows.jsonl"
    spent = _spent(path, "consistency")
    for row in rows:
        if row["id"] in done_ids:
            continue
        if over_cap(spent):
            return f"stopped at ${spent:.2f}, cap ${SPEND_CAP:.0f}"
        rule = prescan(row["text"])
        item = _base_item(row, rule)
        try:
            clfs, rerun, escalation = _call_with_retries(
                lambda rule=rule, text=row["text"]: fanout_with_escalation(
                    cfg, text, rule, path="eval",
                )
            )
        except Exception as exc:
            item["llm_error"] = _safe_error(exc)
            _append(path, item)
            print(f"{item['id']} error {item['llm_error']}", flush=True)
            if billing_blocked(item["llm_error"]):
                return "stopped: Gemini API returned 402, prepayment credits are depleted"
            continue
        clf0 = clfs[0]
        only = combine(silent_prescan(), clf0, row["situation"], row["history_strength"], row["role_type"])
        both = combine(rule, clf0, row["situation"], row["history_strength"], row["role_type"])
        disagree = runs_disagree(clfs)
        pred_label = majority_raw(clfs)
        picked = next((c for c in clfs if c.category == pred_label and not c.parse_error), clf0)
        cons = combine(
            rule, picked, row["situation"], row["history_strength"], row["role_type"],
            runs_disagree=disagree,
        )
        item["llm"] = _llm_block(clf0, only, both)
        item["runs"] = [
            {"run_index": c.run_index, "category": c.category, "mandatory": c.mandatory,
             "parse_error": c.parse_error, "evidence_source": c.evidence_source,
             "cost_usd": c.cost_usd, "latency_s": round(c.latency_s, 3),
             "input_tokens": c.input_tokens, "output_tokens": c.output_tokens,
             "reasoning_effort": c.reasoning_effort, "model": c.model}
            for c in clfs
        ]
        item["consistency"] = {
            "disagree": disagree,
            "rerun_indexes": rerun,
            "escalation": escalation,
            "categories": [c.category if not c.parse_error else "" for c in clfs],
            "pred_label": pred_label,
            "pred_evidence_source": picked.evidence_source,
            "llm_plus_rules_verdict": cons.verdict,
            "reason": cons.reason,
            "cost_usd": sum(c.cost_usd or 0 for c in clfs),
            "latency_s": round(max(c.latency_s for c in clfs), 3),
            "input_tokens": sum(c.input_tokens for c in clfs),
            "output_tokens": sum(c.output_tokens for c in clfs),
        }
        spent += item["consistency"]["cost_usd"]
        _append(path, item)
        done_ids.add(row["id"])
        print(f"{item['id']} disagree={disagree} spent=${spent:.3f}", flush=True)
        gap = _gap(cfg)
        if gap:
            time.sleep(gap)
    return ""


def run_single(rows, cfg, out_dir: Path, done_ids: set[str], effort_override: str | None):
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "rows.jsonl"
    spent = _spent(path, "llm")
    for row in rows:
        if row["id"] in done_ids:
            continue
        if over_cap(spent):
            return f"stopped at ${spent:.2f}, cap ${SPEND_CAP:.0f}"
        rule = prescan(row["text"])
        item = _base_item(row, rule)

        def call(rule=rule, text=row["text"]):
            return classify(cfg, text, run_index=0, rule=rule, effort_override=effort_override)

        try:
            clf = _call_with_retries(call)
        except Exception as exc:
            item["llm_error"] = _safe_error(exc)
            _append(path, item)
            print(f"{item['id']} error {item['llm_error']}", flush=True)
            if billing_blocked(item["llm_error"]):
                return "stopped: Gemini API returned 402, prepayment credits are depleted"
            continue
        only = combine(silent_prescan(), clf, row["situation"], row["history_strength"], row["role_type"])
        both = combine(rule, clf, row["situation"], row["history_strength"], row["role_type"])
        item["llm"] = _llm_block(clf, only, both)
        spent += clf.cost_usd or 0
        _append(path, item)
        done_ids.add(row["id"])
        print(f"{item['id']} {clf.category} spent=${spent:.3f}", flush=True)
    return ""


def _spent(path: Path, block: str) -> float:
    total = 0.0
    for row in _load_jsonl(path):
        if block == "consistency":
            total += (row.get("consistency") or {}).get("cost_usd") or 0
        else:
            total += (row.get("llm") or {}).get("cost_usd") or 0
    return total


def _views(results, which: str):
    views = []
    for row in results:
        if not row.get("llm"):
            continue
        if which == "consistency":
            block = row.get("consistency") or {}
            label = block.get("pred_label")
            verdict = block.get("llm_plus_rules_verdict")
            source = block.get("pred_evidence_source")
        elif which == "llm_only":
            llm = row["llm"]
            label, verdict, source = llm.get("pred_label"), llm.get("llm_only_verdict"), llm.get("pred_evidence_source")
        else:
            llm = row["llm"]
            label, verdict, source = llm.get("pred_label"), llm.get("llm_plus_rules_verdict"), llm.get("pred_evidence_source")
        views.append(_view(row, label, verdict, source))
    return views


def _with_label_accuracy(block, views):
    copied = dict(block)
    n = len(views)
    correct = sum(v.get("pred_label") == v.get("gold_label") for v in views)
    copied["label_accuracy"] = {"correct": correct, "denominator": n, "rate": (correct / n) if n else None}
    return copied


def macro_f1(per_label: dict) -> float | None:
    scores = []
    for stats in per_label.values():
        if stats["support"] == 0 and stats["tp"] == 0 and stats["fp"] == 0:
            continue
        precision, recall = stats["precision"], stats["recall"]
        if precision is None or recall is None or precision + recall == 0:
            scores.append(0.0)
        else:
            scores.append(2 * precision * recall / (precision + recall))
    if not scores:
        return None
    return sum(scores) / len(scores)


def _snapshot(block) -> str:
    if not block:
        return "n/a | n/a | n/a | n/a | n/a | n/a"
    missed = block["missed_hard_blocks"]
    return (
        f"{_fmt_acc(block.get('verdict_accuracy'))} | {_fmt_acc(block.get('label_accuracy'))} | "
        f"{_fmt_rate(block['false_open'])} | {_fmt_rate(block['false_closed'])} | "
        f"{_fmt_rate(block['unclear'])} | {missed['count']}/{missed['denominator']}"
    )


def _mean(values) -> float:
    return sum(values) / len(values) if values else 0.0


def _december(results, block_name: str) -> float:
    total = 0.0
    for row in results:
        block = row.get(block_name) or {}
        tin = block.get("input_tokens") or 0
        tout = block.get("output_tokens") or 0
        total += tin / 1_000_000 * DEC_FLASH[0] + tout / 1_000_000 * DEC_FLASH[1]
    return total


def render_report(summary: dict, results: list[dict]) -> str:
    run2 = _load_jsonl(RUN2)
    run2_views = _views(run2, "llm_plus_rules")
    base = _with_label_accuracy(score_methods(run2, llm_ran=True)["llm_plus_rules"], run2_views)
    single_views = _views(results, "llm_plus_rules")
    single = _with_label_accuracy(score(single_views), single_views)
    lines = [
        f"## {summary['run_id']}",
        "",
        f"- When: {summary['when_et']}",
        f"- Phase 3: {summary['phase3']}. Model {summary['model']}. Effort {summary['effort']}.",
        f"- Rows with a model result: {summary['n_complete']} of {summary['n_rows']}. LLM: {summary['llm_status']}",
        f"- Table cost: ${summary['cost_usd']:.4f}. Cap ${SPEND_CAP:.0f}.",
        "",
        "Run 2 is `20261203T234029Z-full` (one call, the same 12 examples reordered, dynamic effort, "
        "gemini-3.8-flash, no critic). This run uses an 8-of-12 subset. The system prompt text is unchanged.",
        "",
        "| | verdict accuracy | label accuracy | false OPEN | false CLOSED | UNCLEAR | missed hard blocks |",
        "|---|---|---|---|---|---|---|",
        "| Run 2, LLM plus rules | " + _snapshot(base) + " |",
        "| This run, one call (run 0, LLM plus rules) | " + _snapshot(single) + " |",
    ]
    if summary.get("sentence_set"):
        ids = {row["id"] for row in results}
        same = [row for row in run2 if row["id"] in ids and row.get("llm")]
        same_views = _views(same, "llm_plus_rules")
        same_score = _with_label_accuracy(score(same_views), same_views)
        lines.append("| Run 2 on these same sentences | " + _snapshot(same_score) + " |")
        lines.append("")
        lines.append(
            f"These are the {summary['n_rows']} held-out sentences, one call, run index 0, low effort. "
            f"Run 2 on the same sentences averaged {_mean([row['llm'].get('latency_s') or 0 for row in same]):.2f}s."
        )
    if summary["phase3"] == "consistency":
        cons_views = _views(results, "consistency")
        cons = _with_label_accuracy(score(cons_views), cons_views)
        lines.append("| This run, 3 parallel subsets, disagreement is UNCLEAR | " + _snapshot(cons) + " |")
        d = summary["disagreement"]
        lines += [
            "",
            f"Disagreement rate: {d['disagree']}/{d['rows']} ({d['rate']:.0%}). "
            f"When the runs agreed, the run-0 label was wrong on {d['errors_when_agree']} rows. "
            f"When they disagreed, the run-0 label was wrong on {d['errors_when_disagree']} rows.",
            f"Parallel latency is the slowest of the 3 calls. Mean {summary['mean_latency_s']:.2f}s.",
        ]
    else:
        lines += ["", f"Mean model time {summary['mean_latency_s']:.2f}s."]
    lines.append(f"Macro F1 (one call, LLM plus rules, labels with support): {_fmt_f1(summary.get('macro_f1'))}.")
    if summary.get("december_cost_usd") is not None:
        lines.append(f"December 2026 3.8 Flash promo cost: ${summary['december_cost_usd']:.4f}.")
    lines += ["", "| label | this run, one call, LLM plus rules |", "|---|---|"]
    for label, stats in single["per_label"].items():
        lines.append(f"| {label} | {_fmt_prf(stats)} |")
    lines.append("")
    return "\n".join(lines)


def _fmt_f1(value) -> str:
    if value is None:
        return "n/a"
    return f"{value:.3f}"


def finish(out_dir: Path, kind: str, model: str, effort: str, stopped: str, results_path: Path,
           n_expected: int | None = None, sentence_set: bool = False) -> int:
    results = _load_jsonl(out_dir / "rows.jsonl")
    complete = [row for row in results if row.get("llm")]
    block_name = "consistency" if kind == "consistency" else "llm"
    spent = _spent(out_dir / "rows.jsonl", block_name)
    lats = [(row.get(block_name) or {}).get("latency_s") or 0 for row in complete]
    disagree = None
    if kind == "consistency":
        bad = [row for row in complete if (row.get("consistency") or {}).get("disagree")]
        def wrong(row):
            return (row.get("llm") or {}).get("pred_label") != row.get("gold_label")
        n = len(complete)
        disagree = {
            "rows": n,
            "disagree": len(bad),
            "rate": (len(bad) / n) if n else None,
            "errors_when_disagree": sum(wrong(row) for row in bad),
            "errors_when_agree": sum(
                wrong(row) for row in complete if not (row.get("consistency") or {}).get("disagree")
            ),
        }
    single = score(_views(complete, "llm_plus_rules"))
    now_et = datetime.now(ZoneInfo("America/New_York"))
    expected = n_expected if n_expected is not None else len(select_rows("full"))
    if stopped:
        status = "stopped: " + stopped
    elif complete and len(complete) == expected:
        status = "called"
    else:
        status = "incomplete"
    summary = {
        "run_id": out_dir.name,
        "phase3": kind,
        "model": model,
        "effort": effort,
        "when_et": now_et.strftime("%Y-%m-%d %I:%M %p ET"),
        "n_rows": expected,
        "sentence_set": sentence_set,
        "n_complete": len(complete),
        "llm_status": status,
        "cost_usd": round(spent, 6),
        "december_cost_usd": round(_december(complete, block_name), 6) if "3.8-flash" in model else None,
        "mean_latency_s": round(_mean(lats), 3),
        "macro_f1": macro_f1(single["per_label"]) if complete else None,
        "verdict_accuracy": (single.get("verdict_accuracy") or {}).get("rate") if complete else None,
        "false_open": single.get("false_open") if complete else None,
        "missed_hard_blocks": single.get("missed_hard_blocks") if complete else None,
        "disagreement": disagree,
    }
    text = render_report(summary, complete) if complete else f"## {out_dir.name}\n\nNo model results.\n"
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(text, encoding="utf-8")
    if status == "called":
        previous = results_path.read_text(encoding="utf-8") if results_path.exists() else "# Eval results\n\n"
        if not previous.endswith("\n"):
            previous += "\n"
        results_path.write_text(previous + "\n" + text, encoding="utf-8")
    print(text)
    print(f"wrote {out_dir}")
    return 0 if status == "called" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Phase 3 evals. Stops before a run estimated over $5.")
    parser.add_argument("--estimate", action="store_true")
    parser.add_argument("--consistency", action="store_true")
    parser.add_argument("--effort", choices=("low", "high"))
    parser.add_argument("--model", choices=("gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.5-flash-lite"))
    parser.add_argument("--sentences", action="store_true", help="132 held-out sentences, low effort, one call")
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--out-root", type=Path, default=RUNS)
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    chosen = sum((args.estimate, args.consistency, bool(args.effort), bool(args.model)))
    if args.sentences and not args.model:
        parser.error("--sentences runs with --model")
    if chosen != 1 and not args.resume:
        parser.error("pass exactly one of --estimate, --consistency, --effort, or --model")
    try:
        cfg, _path = load_config()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    est = estimates(cfg)
    if args.estimate or (not args.resume and chosen == 0):
        return _print_estimates(est)
    if args.consistency:
        key, kind, model, effort = "consistency", "consistency", "gemini-3.8-flash", "dynamic"
        override = None
    elif args.effort:
        key, kind, model, effort = f"effort-{args.effort}", "effort", "gemini-3.8-flash", args.effort
        override = args.effort
    else:
        if args.model == "gemini-3.8-flash":
            print("gemini-3.8-flash is run 0 of --consistency. Not calling it again.")
            return 0
        key, kind, model, effort = f"model-{args.model}", "model", args.model, "dynamic"
        override = None
        if args.sentences:
            key = f"sentences-low-{args.model}"
            effort = "low"
            override = "low"
            est[key] = sentence_low_estimate(cfg, args.model)
    print(f"Estimate for {key}: ${est[key]:.2f} on the config price table (cap ${SPEND_CAP:.0f}).")
    if over_cap(est[key]):
        print(f"Estimate exceeds ${SPEND_CAP:.0f}. Not running.")
        return 2
    if args.resume:
        out_dir = Path(args.resume)
    else:
        stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")
        out_dir = args.out_root / f"{stamp}-{key}"
    rows = sentence_rows() if args.sentences else select_rows("full")
    done = {row["id"] for row in _load_jsonl(out_dir / "rows.jsonl") if row.get("llm")}
    call_cfg = _with_model(cfg, model)
    try:
        if kind == "consistency":
            stopped = run_consistency(rows, call_cfg, out_dir, done)
        else:
            stopped = run_single(rows, call_cfg, out_dir, done, override)
    except Exception:
        traceback.print_exc()
        return 1
    return finish(
        out_dir, kind, model, effort, stopped, args.results,
        n_expected=len(rows), sentence_set=args.sentences,
    )


if __name__ == "__main__":
    sys.exit(main())
