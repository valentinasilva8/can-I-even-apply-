"""Score postings Valentina drops in data/examples/unseen.

This is separate from the Phase 2 eval. It has its own run folder and its own report.
It does not read the few-shot split, and it does not call the model until a manifest
and at least one posting are present.

  python -m evals.run_unseen
  python -m evals.run_unseen --keywords-only

The manifest uses the same columns as data/examples/postings/MANIFEST.csv.
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.config import ConfigError, load_config
from app.data.history import SOME
from evals.metrics import score
from evals.run_evals import (
    _fmt_acc,
    _fmt_prf,
    _fmt_rate,
    _item_prices,
    evaluate,
    gold_verdict_of,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "data" / "examples" / "unseen"
COLUMNS = (
    "file",
    "company",
    "role_title",
    "role_type",
    "source_url",
    "posting_label",
    "mandatory",
    "deciding_evidence_source",
    "notes",
)
RUNS = ROOT / "evals" / "runs" / "unseen"
RESULTS = ROOT / "evals" / "unseen_results.md"


def guard_message(folder: Path) -> str:
    """Empty when the folder is ready. Otherwise the reason to stop, with no model call."""
    folder = Path(folder)
    if not folder.is_dir():
        return f"{folder} does not exist. Nothing was called."
    manifest = folder / "MANIFEST.csv"
    texts = sorted(p.name for p in folder.glob("*.txt"))
    if not manifest.exists() and not texts:
        return (
            f"{folder} has no postings yet. Add .txt files and a MANIFEST.csv with the same "
            "columns as data/examples/postings/MANIFEST.csv. Nothing was called."
        )
    if not manifest.exists():
        return (
            f"Found {len(texts)} text file(s) in {folder} but no MANIFEST.csv. "
            "Add the manifest before running. Nothing was called."
        )
    if not texts:
        return (
            f"{folder / 'MANIFEST.csv'} is present but there are no .txt postings. "
            "Nothing was called."
        )
    return ""


def load_rows(folder: Path) -> list[dict]:
    folder = Path(folder)
    with (folder / "MANIFEST.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in COLUMNS if name not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"MANIFEST.csv is missing columns: {', '.join(missing)}")
        manifest = list(reader)
    if not manifest:
        raise SystemExit("MANIFEST.csv has no rows. Nothing was called.")
    rows = []
    for row in manifest:
        path = folder / row["file"]
        if not path.is_file():
            raise SystemExit(f"Manifest lists {row['file']}, and that file is not in {folder}.")
        role = row["role_type"] or "full_time"
        source = row["deciding_evidence_source"]
        gold_source = "employer_text" if "employer_text" in source else "platform_field"
        item = {
            "id": Path(row["file"]).stem,
            "origin": "unseen",
            "level": "posting",
            "id_prefix": "unseen",
            "company": row["company"],
            "title": row["role_title"],
            "text": path.read_text(encoding="utf-8"),
            "gold_label": row["posting_label"],
            "gold_evidence_source": gold_source,
            "gold_mandatory": row["mandatory"],
            "label_status": "unseen",
            "situation": "CPT" if role == "internship" else "OPT",
            "role_type": role,
            "history_strength": SOME,
        }
        item["gold_verdict"] = gold_verdict_of(item).verdict
        rows.append(item)
    return rows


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


def row_record(result: dict) -> dict:
    """One posting, gold versus each method. No posting text and no API key."""
    llm = result.get("llm") or {}
    keywords = result["keywords"]
    return {
        "id": result["id"],
        "gold_label": result["gold_label"],
        "gold_verdict": result["gold_verdict"],
        "gold_evidence_source": result["gold_evidence_source"],
        "keywords_label": keywords["pred_label"],
        "keywords_verdict": keywords["pred_verdict"],
        "llm_label": llm.get("pred_label"),
        "llm_only_verdict": llm.get("llm_only_verdict"),
        "llm_plus_rules_verdict": llm.get("llm_plus_rules_verdict"),
        "llm_evidence_source": llm.get("pred_evidence_source"),
        "evidence_quote": llm.get("evidence_quote"),
        "cost_usd": llm.get("cost_usd"),
        "latency_s": llm.get("latency_s"),
        "input_tokens": llm.get("input_tokens"),
        "output_tokens": llm.get("output_tokens"),
        "model": llm.get("model"),
        "reasoning_effort": llm.get("reasoning_effort"),
        "parse_error": llm.get("parse_error"),
    }


def render(summary: dict) -> str:
    lines = [
        f"## {summary['run_id']}",
        "",
        f"- When: {summary['when_et']}",
        "- Set: unseen. This is not the Phase 2 eval and it does not use the few-shot split.",
        f"- Rows: {summary['n_rows']}",
        f"- LLM: {summary['llm_status']}",
        "",
    ]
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
        lines.append("| label | precision / recall |")
        lines.append("|---|---|")
        for label, stats in block["per_label"].items():
            lines.append(f"| {label} | {_fmt_prf(stats)} |")
        lines.append("")
        lines.append(
            "Overall verdict accuracy (predicted verdict equals gold verdict, all 5 verdicts): "
            f"{_fmt_acc(block.get('verdict_accuracy'))}"
        )
        lines.append(f"False OPEN: {_fmt_rate(block['false_open'])}")
        lines.append(f"False CLOSED: {_fmt_rate(block['false_closed'])}")
        lines.append(f"UNCLEAR: {_fmt_rate(block['unclear'])}")
        mentioned = block["not_mentioned"]
        lines.append(
            f"NOT MENTIONED: {mentioned['correct']}/{mentioned['gold']} gold rows"
        )
        lines.append("")
    priced = [_item_prices(r["llm"]) for r in summary["results"] if r.get("llm")]
    if priced:
        lats = [p[2] for p in priced]
        decs = [p[0] for p in priced]
        jans = [p[1] for p in priced]
        lines.append(
            f"Latency per item is model time only. Mean {sum(lats) / len(lats):.2f}s, max {max(lats):.2f}s."
        )
        lines.append(
            f"Cost per item, December 2026 price: mean ${sum(decs) / len(decs):.4f}, max ${max(decs):.4f}."
        )
        lines.append(
            f"Cost per item, January 2027 price: mean ${sum(jans) / len(jans):.4f}, max ${max(jans):.4f}."
        )
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Score unseen postings. Does not start on an empty folder.")
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--keywords-only", action="store_true", help="do not call the model")
    parser.add_argument("--out-root", type=Path, default=RUNS)
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    reason = guard_message(args.dir)
    if reason:
        print(reason)
        return 2
    try:
        rows = load_rows(args.dir)
    except SystemExit as exc:
        print(exc.code if isinstance(exc.code, str) else exc)
        return 2
    if args.keywords_only:
        cfg = {
            "llm": {"route": "gemini", "models": {"classifier": "gemini-3.8-flash"}},
            "gemini": {"api_key": "YOUR_GEMINI_API_KEY"},
        }
        raw = evaluate(rows, cfg, complete_fn=None)
        llm_status = "not called (--keywords-only)"
    else:
        try:
            cfg, _path = load_config()
        except ConfigError as exc:
            print(str(exc))
            return 1
        raw = evaluate(rows, cfg, run_index=0)
        llm_status = "called" if raw["llm_called"] else ("not called. " + (raw["llm_skipped_reason"] or ""))
    keywords = [
        _view(r, r["keywords"]["pred_label"], r["keywords"]["pred_verdict"],
              r["keywords"]["pred_evidence_source"])
        for r in raw["results"]
    ]
    methods = {"keywords": score(keywords), "llm_only": None, "llm_plus_rules": None}
    if raw["llm_called"]:
        methods["llm_only"] = score([
            _view(r, r["llm"]["pred_label"], r["llm"]["llm_only_verdict"], r["llm"]["pred_evidence_source"])
            for r in raw["results"] if r.get("llm")
        ])
        methods["llm_plus_rules"] = score([
            _view(r, r["llm"]["pred_label"], r["llm"]["llm_plus_rules_verdict"], r["llm"]["pred_evidence_source"])
            for r in raw["results"] if r.get("llm")
        ])
    now_et = datetime.now(ZoneInfo("America/New_York"))
    stamp = datetime.now(ZoneInfo("UTC")).strftime("%Y%m%dT%H%M%SZ")
    summary = {
        "run_id": f"{stamp}-unseen",
        "when_et": now_et.strftime("%Y-%m-%d %I:%M %p ET"),
        "n_rows": len(raw["results"]),
        "llm_status": llm_status,
        "results": raw["results"],
        "methods": methods,
    }
    text = render(summary)
    out_dir = args.out_root / summary["run_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.md").write_text(text, encoding="utf-8")
    with (out_dir / "rows.jsonl").open("w", encoding="utf-8") as handle:
        for result in summary["results"]:
            handle.write(json.dumps(row_record(result), ensure_ascii=False) + "\n")
    previous = args.results.read_text(encoding="utf-8") if args.results.exists() else "# Unseen postings\n\n"
    if not previous.endswith("\n"):
        previous += "\n"
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.write_text(previous + "\n" + text, encoding="utf-8")
    print(text)
    print(f"wrote {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
