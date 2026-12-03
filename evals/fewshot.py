"""Proposed few-shot pool, drawn only from feasibility/planted.csv.

The pool is for review. It is not the final split. Valentina's labels on real sentences
are not in yet, and this module does not read data/examples/real_sentences.csv or add
anything under data/examples/postings/.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANTED = ROOT / "feasibility" / "planted.csv"
POOL_PATH = ROOT / "evals" / "datasets" / "fewshot_pool.proposed.json"
SETS_PATH = ROOT / "evals" / "datasets" / "fewshot_sets.json"

NOTE = (
    "PROPOSED. Not the final split. Each example is one inserted sentence from "
    "feasibility/planted.csv (planted=yes), one row per sentence template. "
    "The label is the sentence we inserted, not a label from Valentina. "
    "Other planted rows repeat these sentences, so a dry run on planted.csv overlaps in wording. "
    "The final non-overlapping split waits for Valentina's labels. "
    "Nothing here is drawn from data/examples/real_sentences.csv or data/examples/postings/."
)


def planted_rows(path: Path = PLANTED) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows):
        row["id"] = f"planted-{i:03d}"
        row["row_index"] = i
    return rows


def template_key(sentence: str) -> str:
    text = (sentence or "").strip()
    return re.sub(
        r"^.* does not offer immigration sponsorship",
        "{company} does not offer immigration sponsorship",
        text,
    )


def _role_type(title: str) -> str:
    if re.search(r"\bintern(ship)?\b", title or "", re.I):
        return "internship"
    return "full_time"


def build_pool(rows: list[dict] | None = None) -> dict:
    """First planted=yes row for each inserted sentence template, in file order."""
    rows = rows if rows is not None else planted_rows()
    seen = set()
    examples = []
    for row in rows:
        if row.get("planted") != "yes":
            continue
        key = template_key(row["planted_sentence"])
        if key in seen:
            continue
        seen.add(key)
        examples.append({
            "id": row["id"],
            "row_index": row["row_index"],
            "url": row["url"],
            "company": row["company"],
            "title": row["title"],
            "role_type": _role_type(row["title"]),
            "category": "no_sponsorship_now_or_future",
            "evidence_quote": row["planted_sentence"],
            "evidence_source": "employer_text",
            "mandatory": True,
            "text": row["planted_sentence"],
            "label_source": "inserted sentence in feasibility/planted.csv, not a human label",
            "template": key,
        })
    return {
        "status": "PROPOSED",
        "waiting_on": "Valentina's labels. This is not the final few-shot split.",
        "source": "feasibility/planted.csv",
        "drawn_from": "planted=yes rows only, the first row of each inserted sentence template",
        "not_drawn_from": ["data/examples/real_sentences.csv", "data/examples/postings/"],
        "note": NOTE,
        "examples": examples,
    }


def build_sets(pool: dict) -> dict:
    """Three fixed orders of the same pool (D-033). Run 0 file order, run 1 reversed, run 2 rotated by 3."""
    ids = [ex["id"] for ex in pool["examples"]]
    if len(ids) < 3:
        raise ValueError("the proposed pool needs at least 3 examples so the three run orders can differ")
    orders = [
        (0, "file order", ids),
        (1, "reversed", list(reversed(ids))),
        (2, "rotated by 3", ids[3:] + ids[:3]),
    ]
    return {
        "status": "PROPOSED",
        "note": NOTE,
        "pool_file": "evals/datasets/fewshot_pool.proposed.json",
        "runs": [
            {"run_index": index, "order": name, "pool_ids": order}
            for index, name, order in orders
        ],
    }


def write_proposed(pool_path: Path = POOL_PATH, sets_path: Path = SETS_PATH) -> dict:
    pool = build_pool()
    sets = build_sets(pool)
    pool_path.parent.mkdir(parents=True, exist_ok=True)
    pool_path.write_text(json.dumps(pool, indent=2, ensure_ascii=False) + "\n")
    sets_path.write_text(json.dumps(sets, indent=2, ensure_ascii=False) + "\n")
    return {"pool": pool, "sets": sets}
