"""Few-shot pool and the sentence split. Drawn only from data/examples/real_sentences.csv.

Full postings are never few-shot examples. docs/process/feasibility/planted.csv stays a separate planted set.
The split is PROPOSED (D-080) until Valentina accepts it.
"""
import csv
import json
import random
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLANTED = ROOT / "docs" / "process" / "feasibility" / "planted.csv"
SENTENCES = ROOT / "data" / "examples" / "real_sentences.csv"
POOL_PATH = ROOT / "evals" / "datasets" / "fewshot_pool.proposed.json"
SETS_PATH = ROOT / "evals" / "datasets" / "fewshot_sets.json"
SPLIT_PATH = ROOT / "evals" / "datasets" / "split.json"

SEED = 43
LABELS = (
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
)
NOTE = (
    "PROPOSED (D-080). About two real sentences per label, seed 43. "
    "Sentences from the same posting stay on the pool side, so a sibling of a few-shot "
    "example is not in the sentence eval set. Full postings are eval only. "
    "docs/process/feasibility/planted.csv is a separate planted set and is not in this pool."
)


def planted_rows(path: Path = PLANTED) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows):
        row["id"] = f"planted-{i:03d}"
        row["row_index"] = i
    return rows


def sentence_rows(path: Path = SENTENCES) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _find(parent, item):
    while parent[item] != item:
        parent[item] = parent[parent[item]]
        item = parent[item]
    return item


def _union(parent, a, b):
    ra, rb = _find(parent, a), _find(parent, b)
    if ra != rb:
        parent[rb] = ra


def posting_groups(rows: list[dict]) -> list[list[dict]]:
    """Same company + role_title, or the same source_url, is one posting."""
    parent = {}

    def add(item):
        parent.setdefault(item, item)

    for row in rows:
        add(row["id"])
        add(("pair", row["company"].strip(), row["role_title"].strip()))
        url = (row.get("source_url") or "").strip()
        if url:
            add(("url", url))
    for row in rows:
        _union(parent, row["id"], ("pair", row["company"].strip(), row["role_title"].strip()))
        url = (row.get("source_url") or "").strip()
        if url:
            _union(parent, row["id"], ("url", url))
    buckets = defaultdict(list)
    for row in rows:
        buckets[_find(parent, row["id"])].append(row)
    return list(buckets.values())


def trap_kind(row: dict) -> str:
    text = row.get("text") or ""
    if "?" in text and re.search(r"\bdo you\b", text, re.I) and re.search(r"\b(f-?1|opt|cpt)\b", text, re.I):
        return "question"
    if re.search(r"\bOPT\s*[\u2013\u2014\-]\s", text):
        return "opt_team"
    if re.search(r"\bf-?1\s+query\b", text, re.I):
        return "f1_query"
    if re.search(r"\bopt-?out\b", text, re.I):
        return "opt_out"
    return ""


def is_trap(row: dict) -> bool:
    return bool(trap_kind(row))


def _prefer_excludes(row: dict) -> str:
    text = row.get("text") or ""
    if re.search(r"\b(opt|cpt)\b", text, re.I):
        return "names_opt_cpt"
    if re.search(r"future", text, re.I):
        return "future"
    return ""


def build_split(rows: list[dict] | None = None, seed: int = SEED) -> dict:
    """12 few-shot sentences, two per label. Siblings of those postings are held out of the eval."""
    rows = rows if rows is not None else sentence_rows()
    groups = posting_groups(rows)
    by_id = {row["id"]: row for row in rows}
    pool_ids: list[str] = []
    pool_side: set[str] = set()
    need = {label: 2 for label in LABELS}

    def take(group, preferred_ids):
        ids = [row["id"] for row in group]
        if any(i in pool_side for i in ids):
            return
        for row in group:
            pool_side.add(row["id"])
        ordered = sorted(group, key=lambda row: (0 if row["id"] in preferred_ids else 1, row["id"]))
        for row in ordered:
            if need.get(row["label"], 0) <= 0:
                continue
            pool_ids.append(row["id"])
            need[row["label"]] -= 1

    future = next(
        g for g in groups
        if any(r["label"] == "excludes_f1_students" and _prefer_excludes(r) == "future" for r in g)
    )
    named = next(
        g for g in groups
        if any(r["label"] == "excludes_f1_students" and _prefer_excludes(r) == "names_opt_cpt" for r in g)
    )
    take(future, {r["id"] for r in future if _prefer_excludes(r) == "future"})
    take(named, {r["id"] for r in named if _prefer_excludes(r) == "names_opt_cpt"})
    # Two different trap shapes, not two copies of the same shape.
    used_kinds = set()
    for kind in ("question", "opt_team", "f1_query", "opt_out"):
        if need["silent"] <= 0:
            break
        group = next((
            g for g in groups
            if any(r["label"] == "silent" and trap_kind(r) == kind and r["id"] not in pool_side for r in g)
        ), None)
        if group is None or kind in used_kinds:
            continue
        used_kinds.add(kind)
        take(group, {r["id"] for r in group if trap_kind(r) == kind})

    rng = random.Random(seed)
    order = list(groups)
    rng.shuffle(order)
    for label in LABELS:
        candidates = [g for g in order if any(r["label"] == label and r["id"] not in pool_side for r in g)]
        for group in candidates:
            if need[label] <= 0:
                break
            preferred = {r["id"] for r in group if r["label"] == label}
            take(group, preferred)

    if any(n > 0 for n in need.values()):
        raise RuntimeError(f"split could not fill two examples per label: {need}")
    if len(pool_ids) != 12:
        raise RuntimeError(f"expected 12 pool sentences, got {len(pool_ids)}")

    sibling_ids = sorted(pool_side - set(pool_ids))
    eval_ids = sorted(i for i in by_id if i not in pool_side)
    return {
        "status": "PROPOSED",
        "decision": "D-080",
        "seed": seed,
        "source": "data/examples/real_sentences.csv",
        "note": NOTE,
        "pool_ids": pool_ids,
        "held_out_sibling_ids": sibling_ids,
        "sentence_eval_ids": eval_ids,
        "full_postings": "every file in data/examples/postings is eval only, never few-shot",
        "planted": "docs/process/feasibility/planted.csv is scored separately and is not in this pool",
        "per_label": {label: [i for i in pool_ids if by_id[i]["label"] == label] for label in LABELS},
    }


def _example(row: dict) -> dict:
    return {
        "id": row["id"],
        "company": row["company"],
        "title": row["role_title"],
        "role_type": row["role_type"],
        "category": row["label"],
        "evidence_quote": row["text"],
        "evidence_source": row["evidence_source"],
        "mandatory": row["mandatory"] == "yes",
        "text": row["text"],
        "label_source": "Valentina's label in data/examples/real_sentences.csv",
        "trap": is_trap(row),
    }


def build_pool(rows: list[dict] | None = None, split: dict | None = None) -> dict:
    rows = rows if rows is not None else sentence_rows()
    split = split if split is not None else build_split(rows)
    by_id = {row["id"]: row for row in rows}
    examples = [_example(by_id[i]) for i in split["pool_ids"]]
    return {
        "status": "PROPOSED",
        "decision": "D-080",
        "waiting_on": "Valentina accepting the split. The sentences are her labels.",
        "source": "data/examples/real_sentences.csv",
        "drawn_from": "about 2 sentences per label, seed 43, grouped so one posting stays on one side",
        "not_drawn_from": ["data/examples/postings/", "docs/process/feasibility/planted.csv"],
        "note": NOTE,
        "examples": examples,
    }


SUBSET_SIZE = 8
SUBSET_SEED = 43
SUBSET_NOTE = (
    "PROPOSED (D-087). Each run uses 8 of the 12 pool sentences, not the same 12 reordered. "
    "Seed 43. Every run keeps the first pool sentence of every label, plus both sentences "
    "for two labels. Those extra labels rotate, so each label is doubled in exactly one run."
)


def stratified_subsets(pool: dict, n_runs: int = 3, size: int = SUBSET_SIZE,
                       seed: int = SUBSET_SEED) -> list[dict]:
    """Three different 8-of-12 subsets, stratified by label.

    The pool has two sentences per label. A subset of 8 keeps one sentence from every
    label and a second sentence from two labels. The extra labels are a rotation of a
    seed-43 shuffle, so the three subsets differ and every label is doubled once.
    """
    by_label: dict[str, list[str]] = {}
    for ex in pool["examples"]:
        by_label.setdefault(ex["category"], []).append(ex["id"])
    missing = [label for label in LABELS if len(by_label.get(label, [])) != 2]
    if missing:
        raise ValueError(f"stratified subsets need two pool sentences per label, got a gap at {missing}")
    if size != len(LABELS) + 2 or len(LABELS) != n_runs * 2:
        raise ValueError("this rotation assumes 6 labels, 3 runs, and 8 sentences")
    label_order = list(LABELS)
    random.Random(seed).shuffle(label_order)
    pool_order = [ex["id"] for ex in pool["examples"]]
    runs = []
    for index in range(n_runs):
        extras = [label_order[index], label_order[index + n_runs]]
        chosen = {by_label[label][0] for label in LABELS}
        for label in extras:
            chosen.add(by_label[label][1])
        ordered = [i for i in pool_order if i in chosen]
        if len(ordered) != size:
            raise ValueError(f"run {index} has {len(ordered)} sentences, expected {size}")
        runs.append({
            "run_index": index,
            "order": "stratified subset, extras: " + ", ".join(extras),
            "extra_labels": extras,
            "pool_ids": ordered,
        })
    signatures = {tuple(sorted(run["pool_ids"])) for run in runs}
    if len(signatures) != n_runs:
        raise ValueError("the three subsets are not different")
    return runs


def fallback_examples(pool: dict | None = None) -> list[dict]:
    """One 8-of-12 subset that is not any of the three consistency subsets.

    Same shape as those runs: the first pool sentence of every label, plus the second
    sentence of two labels. The extra pair is the first seed-43 combination that the
    three runs did not use. Used when a high-effort rerun times out.
    """
    pool = pool if pool is not None else json.loads(POOL_PATH.read_text(encoding="utf-8"))
    runs = stratified_subsets(pool)
    used = {frozenset(run["extra_labels"]) for run in runs}
    by_label: dict[str, list[str]] = {}
    for ex in pool["examples"]:
        by_label.setdefault(ex["category"], []).append(ex["id"])
    label_order = list(LABELS)
    random.Random(SUBSET_SEED).shuffle(label_order)
    pool_order = [ex["id"] for ex in pool["examples"]]
    by_id = {ex["id"]: ex for ex in pool["examples"]}
    for left, right in _pairs(label_order):
        pair = frozenset((left, right))
        if pair in used:
            continue
        chosen = {by_label[label][0] for label in LABELS}
        chosen.add(by_label[left][1])
        chosen.add(by_label[right][1])
        ordered = [i for i in pool_order if i in chosen]
        if len(ordered) != SUBSET_SIZE:
            continue
        signature = tuple(ordered)
        if any(signature == tuple(run["pool_ids"]) for run in runs):
            continue
        return [by_id[i] for i in ordered]
    raise ValueError("no 8-of-12 subset is left outside the three consistency runs")


def _pairs(labels: list[str]):
    for i, left in enumerate(labels):
        for right in labels[i + 1:]:
            yield left, right


def build_sets(pool: dict) -> dict:
    """Three different subsets of the pool (D-087). Not three orders of the same 12."""
    return {
        "status": "PROPOSED",
        "decision": "D-087",
        "seed": SUBSET_SEED,
        "subset_size": SUBSET_SIZE,
        "note": SUBSET_NOTE,
        "pool_file": "evals/datasets/fewshot_pool.proposed.json",
        "runs": stratified_subsets(pool),
    }


def write_split(split_path: Path = SPLIT_PATH, pool_path: Path = POOL_PATH, sets_path: Path = SETS_PATH) -> dict:
    rows = sentence_rows()
    split = build_split(rows)
    pool = build_pool(rows, split)
    sets = build_sets(pool)
    split_path.parent.mkdir(parents=True, exist_ok=True)
    split_path.write_text(json.dumps(split, indent=2, ensure_ascii=False) + "\n")
    pool_path.write_text(json.dumps(pool, indent=2, ensure_ascii=False) + "\n")
    sets_path.write_text(json.dumps(sets, indent=2, ensure_ascii=False) + "\n")
    return {"split": split, "pool": pool, "sets": sets}
