"""Pull candidate work-authorization sentences out of the feasibility Test 4 postings. No labels.

Usage: python scripts/extract_candidates.py
Reads docs/process/feasibility/results/test4_postings_full.jsonl and test4_postings_full_extended.jsonl
(postings deduplicated by URL) and writes data/examples/candidates_unlabeled.csv with columns
company,role_title,text,source_url.

A sentence is kept when it mentions sponsorship, visas, work authorization, citizenship, clearance,
export control, or equal-opportunity / E-Verify boilerplate (PATTERNS). The same sentence at the same
company is kept once. Posting text is untrusted data: it is copied, never interpreted. Whitespace is
collapsed and dashes U+2014 and U+2013 become " - " (no em dashes in the repo); nothing else changes.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [ROOT / "docs" / "process" / "feasibility" / "results" / "test4_postings_full.jsonl",
           ROOT / "docs" / "process" / "feasibility" / "results" / "test4_postings_full_extended.jsonl"]
OUT = ROOT / "data" / "examples" / "candidates_unlabeled.csv"

PATTERNS = re.compile(r"""
    sponsor | visa\b | h-?1-?b | \bopt\b | \bcpt\b | \bf-?1\b | stem\ opt | green\ card | immigration
  | work(ing)?\ authori[sz]ation | authori[sz]ed\ to\ work | eligib(le|ility)\ to\ work | right\ to\ work
  | legally\ (able|permitted|eligible)\ to\ work | employment\ authori[sz]ation
  | citizen | permanent\ resident | lawful(ly)?\ permanent | u\.?s\.?\ persons? | protected\ individual
  | national\ origin | security\ clearance | \bclearance\b | \bitar\b | export\ (control|administration|regulations?)
  | \bear\b | e-?verify | equal\ (employment\ )?opportunit | affirmative\ action | without\ regard\ to
  | \beeo\b | pay\ transparency | reasonable\ accommodation
""", re.IGNORECASE | re.VERBOSE)
SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\"'])|\n+")


def clean(s):
    s = s.replace("\u2014", " - ").replace("\u2013", " - ").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", s).strip()


def postings():
    seen = set()
    for path in SOURCES:
        for line in path.read_text().splitlines():
            p = json.loads(line)
            if p["url"] in seen:
                continue
            seen.add(p["url"])
            yield p


def main():
    rows, seen, n_post = [], set(), 0
    for p in postings():
        n_post += 1
        for raw in SPLIT.split(p.get("description") or ""):
            text = clean(raw)
            if len(text) < 15 or not PATTERNS.search(text):
                continue
            key = (p["company"], text.lower())
            if key in seen:
                continue
            seen.add(key)
            rows.append({"company": clean(p["company"]), "role_title": clean(p["title"]), "text": text,
                         "source_url": p["url"]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["company", "role_title", "text", "source_url"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} candidate sentences from {n_post} postings -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
