"""Check data/examples/real_sentences.csv: allowed values, unique ids, counts per label.

Usage: python scripts/validate_examples.py [path]
Exits 1 and lists every problem when any row is invalid.
"""
import collections
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ROOT / "data" / "examples" / "real_sentences.csv"
COLUMNS = ["id", "company", "role_title", "role_type", "text", "evidence_source", "label", "mandatory",
           "source_url", "notes"]
ALLOWED = {
    "role_type": {"internship", "full_time"},
    "evidence_source": {"employer_text", "platform_field"},
    "label": {
        "citizenship_or_clearance_required",
        "excludes_f1_students",
        "no_sponsorship_offered",
        "authorized_to_work_only",
        "explicitly_welcomes",
        "silent",
    },
    "mandatory": {"yes", "no", "na"},
}


def validate(path):
    """Returns (errors, label_counts). Line numbers in errors count the header as line 1."""
    errors = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            return [f"header must be {','.join(COLUMNS)}, got {','.join(reader.fieldnames or [])}"], {}
        rows = list(reader)
    counts = collections.Counter({label: 0 for label in sorted(ALLOWED["label"])})
    seen = {}
    for line, row in enumerate(rows, start=2):
        rid = (row["id"] or "").strip()
        if not rid:
            errors.append(f"line {line}: id is empty")
        elif rid in seen:
            errors.append(f"line {line}: duplicate id {rid!r} (first on line {seen[rid]})")
        else:
            seen[rid] = line
        if not (row["text"] or "").strip():
            errors.append(f"line {line}: text is empty")
        for col, allowed in ALLOWED.items():
            value = row[col]
            if value not in allowed:
                errors.append(f"line {line}: {col}={value!r} is not one of {'|'.join(sorted(allowed))}")
        label = row["label"]
        mandatory = row["mandatory"]
        if label == "citizenship_or_clearance_required" and mandatory not in ("yes", "no"):
            errors.append(f"line {line}: citizenship_or_clearance_required requires mandatory yes or no, got {mandatory!r}")
        if label in ALLOWED["label"] and label != "citizenship_or_clearance_required" and mandatory != "na":
            errors.append(f"line {line}: {label} requires mandatory na, got {mandatory!r}")
        if label in ALLOWED["label"]:
            counts[label] += 1
    return errors, dict(counts)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    errors, counts = validate(path)
    for e in errors:
        print(e)
    for label, n in counts.items():
        print(f"{label}: {n}")
    print(f"{sum(counts.values())} rows, {len(errors)} problems")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
