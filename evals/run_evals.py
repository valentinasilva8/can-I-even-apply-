"""Eval harness.

  python -m evals.run_evals --dry-run     at most 10 rows: planted.csv plus the Grainger posting
  python -m evals.run_evals --full        held-out planted rows plus Grainger (not run in Phase 2)

Reads feasibility/planted.csv in place. Does not read data/examples/real_sentences.csv.
Does not write under data/examples/postings/. The Grainger file is read only.

Methods this phase: keywords only, LLM only, and LLM plus the rule combiner.
LLM + critic + 3-run consistency is Phase 3 and is reported as not run.
Real and planted rows are scored separately.
"""
import argparse
import json
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.config import ConfigError, load_config
from app.data.history import SOME
from app.pipeline.classifier import classify
from app.pipeline.prescan import Prescan, prescan, silent_prescan
from app.pipeline.verdict import combine
from evals.fewshot import PLANTED, build_pool, planted_rows
from evals.metrics import score

ROOT = Path(__file__).resolve().parents[1]
GRAINGER = ROOT / "data" / "examples" / "postings" / "grainger_ds_intern.txt"
RUNS = ROOT / "evals" / "runs"
RESULTS = ROOT / "evals" / "results.md"
DRY_RUN_LIMIT = 10

_EXPLICIT = {
    "citizenship_or_clearance_required",
    "no_sponsorship_now_or_future",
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


def planted_eval_row(row: dict):
    """Gold for a planted=yes row is the inserted sentence. Controls are not scored."""
    if row.get("planted") != "yes":
        return None
    role, situation = _role_and_situation(row["title"])
    return {
        "id": row["id"],
        "origin": "planted",
        "company": row["company"],
        "title": row["title"],
        "text": row["description"],
        "gold_label": "no_sponsorship_now_or_future",
        "gold_evidence_source": "employer_text",
        "gold_mandatory": True,
        "label_status": "proposed_by_construction",
        "situation": situation,
        "role_type": role,
        "history_strength": SOME,
    }


def pool_ids(pool: dict | None = None) -> set[str]:
    pool = pool if pool is not None else build_pool()
    return {ex["id"] for ex in pool["examples"]}


def select_rows(mode: str, limit: int = DRY_RUN_LIMIT) -> list[dict]:
    """mode 'dry' is at most `limit` rows. mode 'full' is every held-out planted=yes row plus Grainger.

    Rows in the proposed few-shot pool are never eval rows.
    """
    if mode not in ("dry", "full"):
        raise ValueError(mode)
    held_out = pool_ids()
    chosen = []
    for row in planted_rows(PLANTED):
        if row["id"] in held_out:
            continue
        ev = planted_eval_row(row)
        if ev is None:
            continue
        chosen.append(ev)
        if mode == "dry" and len(chosen) >= limit - 1:
            break
    chosen.append(grainger_row())
    if mode == "dry" and len(chosen) > limit:
        chosen = chosen[:limit]
    overlap = held_out & {r["id"] for r in chosen}
    if overlap:
        raise RuntimeError(f"eval rows overlap the few-shot pool: {sorted(overlap)}")
    return chosen


def gold_verdict_of(row: dict):
    """Verdict of the gold category under the same combiner the predictions use."""
    category = row["gold_label"]
    source = row["gold_evidence_source"] if category != "silent" else ""
    hard = category == "citizenship_or_clearance_required" and row["gold_mandatory"] in (True, "yes")
    rule = Prescan(category, hard and source == "employer_text", "", source,
                   "gold", category in _EXPLICIT, False)
    return combine(rule, None, row["situation"], row["history_strength"], row["role_type"])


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


def evaluate(rows, cfg, run_index=0, complete_fn=None, budget_usd=8.0):
    """Run the harness on these rows. complete_fn=None uses LiteLLM unless credentials are missing."""
    reason = "" if complete_fn is not None else llm_block_reason(cfg)
    do_llm = complete_fn is not None or reason == ""
    fn = complete_fn
    results = []
    spent = 0.0
    stopped = ""
    for row in rows:
        rule = prescan(row["text"])
        kw = combine(rule, None, row["situation"], row["history_strength"], row["role_type"])
        gold = gold_verdict_of(row)
        item = {
            "id": row["id"],
            "origin": row["origin"],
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
                try:
                    clf = classify(cfg, row["text"], run_index=run_index, rule=rule, complete_fn=fn)
                except Exception as exc:
                    stopped = _safe_error(exc)
                    item["llm_error"] = stopped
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
        f"- Rows: {summary['n_rows']} (planted {summary['n_planted']}, real {summary['n_real']}). Limit for a dry run is {DRY_RUN_LIMIT}.",
        f"- Few-shot run index: {summary['run_index']} (one run; the 3-run consistency check is Phase 3).",
        "- Few-shot pool: evals/datasets/fewshot_pool.proposed.json (PROPOSED, planted sentences only). Eval row ids do not overlap that pool. The inserted sentences do repeat, so wording overlaps until the final split.",
        "- Gold labels on planted rows are proposed_by_construction (the sentence that was inserted). The Grainger row is the spec's real case: authorized_to_work_only, platform_field, and it must not be CLOSED.",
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
        lines.append(f"False OPEN (worst error): {_fmt_rate(block['false_open'])}")
        lines.append(f"False CLOSED: {_fmt_rate(block['false_closed'])}")
        lines.append(f"UNCLEAR: {_fmt_rate(block['unclear'])}")
        mentioned = block["not_mentioned"]
        lines.append(
            "NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): "
            f"{mentioned['correct']}/{mentioned['gold']} gold rows"
        )
        lines.append(f"Missed hard blocks (mandatory, employer text, verdict not CLOSED): {_fmt_rate(block['missed_hard_blocks'])}")
        lines.append("")
        lines.append("| label | precision / recall |")
        lines.append("|---|---|")
        for label, stats in block["per_label"].items():
            lines.append(f"| {label} | {_fmt_prf(stats)} |")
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
                f"- {origin}: {n} {noun}, false OPEN {_fmt_rate(stats['false_open'])}, "
                f"false CLOSED {_fmt_rate(stats['false_closed'])}, UNCLEAR {_fmt_rate(stats['unclear'])}"
            )
            for label, label_stats in stats["per_label"].items():
                if label_stats["support"] or label_stats["fp"]:
                    lines.append(f"  - {label}: {_fmt_prf(label_stats)}")
        lines.append("")
    lines.append("pass^3 consistency: not run (Phase 3).")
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
    raw = evaluate(rows, cfg, run_index=run_index, complete_fn=complete_fn, budget_usd=budget)
    now_et = datetime.now(ZoneInfo("America/New_York"))
    stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-{mode}"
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
        "run_index": run_index,
        "llm_status": llm_status,
        "cost_usd": raw["cost_usd"],
        "config_path": config_path,
        "results": raw["results"],
        "methods": raw["methods"],
    }
    summary["markdown"] = render_markdown(summary)
    # JSON summary omits nothing important but drops the duplicated markdown.
    summary_json = {k: v for k, v in summary.items() if k not in ("markdown", "results")}
    summary_json["row_ids"] = [r["id"] for r in raw["results"]]
    out_dir = out_root / run_id
    write_run({"summary_json": summary_json, "results": raw["results"], "markdown": summary["markdown"]},
              out_dir, results_path)
    summary["out_dir"] = str(out_dir)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run posting-classifier evals.")
    parser.add_argument("--dry-run", action="store_true", help="at most 10 rows, planted.csv and Grainger only")
    parser.add_argument("--full", action="store_true", help="all held-out planted rows plus Grainger")
    parser.add_argument("--run-index", type=int, default=0, help="few-shot set index, 0, 1, or 2")
    parser.add_argument("--out-root", type=Path, default=RUNS)
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    if args.dry_run == args.full:
        parser.error("pass exactly one of --dry-run or --full")
    try:
        cfg, path = load_config()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 1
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
