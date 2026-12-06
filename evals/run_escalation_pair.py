"""Re-run w003 and w012 through the disagreement escalation.

Stops before any call when the estimate is over $5. The estimate uses the token
counts from the consistency run on these two sentences, plus one high-effort call
and one fallback low-effort call per sentence, on the January price table.
"""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.config import load_config
from app.pipeline.consistency import fanout_with_escalation, majority_raw, runs_disagree
from app.pipeline.prescan import prescan
from app.pipeline.verdict import combine
from evals.run_evals import gold_verdict_of, select_rows
from evals.run_phase3 import SPEND_CAP, over_cap

ROOT = Path(__file__).resolve().parents[1]
PRIOR = ROOT / "evals" / "runs" / "20261204T225903Z-consistency" / "rows.jsonl"
IDS = ("w003", "w012")
# High effort on these rows did not return before. Budget the output as if it
# were eight times the largest low call, which is well above the measured low calls.
HIGH_OUTPUT_MULTIPLE = 8


def _prices(cfg):
    table = cfg["prices"]["gemini-3.8-flash"]
    return float(table["input"]), float(table["output"])


def estimate_usd(cfg) -> float:
    pin, pout = _prices(cfg)
    by_id = {}
    for line in PRIOR.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("id") in IDS and row.get("runs"):
            by_id[row["id"]] = row["runs"]
    missing = [i for i in IDS if i not in by_id]
    if missing:
        raise SystemExit(f"no prior tokens for {missing}")
    total = 0.0
    for runs in by_id.values():
        low = sum((r["input_tokens"] / 1e6) * pin + (r["output_tokens"] / 1e6) * pout for r in runs)
        biggest = max(runs, key=lambda r: r["input_tokens"] + r["output_tokens"])
        high = (biggest["input_tokens"] / 1e6) * pin + (biggest["output_tokens"] * HIGH_OUTPUT_MULTIPLE / 1e6) * pout
        fallback = low / len(runs)
        total += low + high + fallback
    return total


def _rows():
    wanted = set(IDS)
    found = [row for row in select_rows("full") if row["id"] in wanted]
    if {row["id"] for row in found} != wanted:
        raise SystemExit(f"expected {IDS}, found {[row['id'] for row in found]}")
    order = {name: i for i, name in enumerate(IDS)}
    return sorted(found, key=lambda row: order[row["id"]])


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg, _path = load_config()
    est = estimate_usd(cfg)
    print(f"Estimate for w003 and w012 escalation: ${est:.2f} on the config price table (cap ${SPEND_CAP:.0f}).")
    if over_cap(est):
        print("Not running.")
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = ROOT / "evals" / "runs" / f"{stamp}-escalation-w003-w012"
    out_dir.mkdir(parents=True)
    spent = 0.0
    reports = []
    for row in _rows():
        if over_cap(spent):
            print(f"stopped at ${spent:.2f}")
            return 2
        rule = prescan(row["text"])
        clfs, rerun, escalation = fanout_with_escalation(cfg, row["text"], rule, path="eval")
        disagree = runs_disagree(clfs)
        pred = majority_raw(clfs)
        picked = next((c for c in clfs if c.category == pred and not c.parse_error), clfs[0])
        verdict = combine(
            rule, picked, row["situation"], row["history_strength"], row["role_type"],
            runs_disagree=disagree,
        )
        cost = sum(c.cost_usd or 0 for c in clfs)
        spent += cost
        item = {
            "id": row["id"],
            "gold_label": row["gold_label"],
            "gold_verdict": gold_verdict_of(row).verdict,
            "verdict": verdict.verdict,
            "reason": verdict.reason,
            "categories": [c.category if not c.parse_error else "" for c in clfs],
            "efforts": [c.reasoning_effort for c in clfs],
            "disagree": disagree,
            "rerun_indexes": rerun,
            "escalation_fired": escalation["fired"],
            "escalation_latency_s": escalation["latency_s"],
            "resolved": escalation["resolved"],
            "timed_out": escalation["timed_out"],
            "fallback_used": escalation["fallback_used"],
            "fallback_ids": escalation["fallback_ids"],
            "cost_usd": round(cost, 6),
            "call_latency_s": [round(c.latency_s, 3) for c in clfs],
        }
        reports.append(item)
        print(
            f"{row['id']} verdict={item['verdict']} fired={item['escalation_fired']} "
            f"latency_s={item['escalation_latency_s']} resolved={item['resolved']} "
            f"timed_out={item['timed_out']} fallback={item['fallback_used']} spent=${spent:.4f}",
            flush=True,
        )
        if over_cap(spent):
            (out_dir / "results.json").write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
            print(f"stopped at ${spent:.2f}")
            return 2
    (out_dir / "results.json").write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# Escalation re-run {out_dir.name}",
        "",
        f"Estimate ${est:.4f}. Table spend ${spent:.4f}. Cap ${SPEND_CAP:.0f}.",
        "",
        "| id | gold | verdict | escalation fired | escalation latency | disagreement resolved | timed out | fallback |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in reports:
        lines.append(
            f"| {item['id']} | {item['gold_label']} / {item['gold_verdict']} | {item['verdict']} | "
            f"{item['escalation_fired']} | {item['escalation_latency_s']}s | {item['resolved']} | "
            f"{item['timed_out']} | {item['fallback_used']} |"
        )
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
