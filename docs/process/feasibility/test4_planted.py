"""Test 4 fallback: planted contradiction cases built from real postings at heavy-filing employers.

Usage: python3 test4_planted.py   (after test4_contradictions.py and test4_contradictions.py --extended)
Output: planted.csv with planted=yes rows (sentence inserted) and planted=no control rows (unchanged).
"""
import csv
import json
import os
import random
import re
from collections import Counter, defaultdict

from test4_contradictions import label, scan

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(4570)

# Realistic wordings seen in real postings. Some are deliberately outside the Test 4 phrase list
# so the planted set also measures how much a keyword scan misses.
SENTENCES = [
    "We are unable to sponsor visas for this position.",
    "Applicants must be authorized to work in the United States without sponsorship now or in the future.",
    "This role is not eligible for visa sponsorship.",
    "We will not sponsor employment visas (including H-1B) for this position.",
    "Candidates must not require employer sponsorship, now or in the future, to work in the US.",
    "No sponsorship is available for this role.",
    "{company} does not offer immigration sponsorship for this position.",
    "Please note: we cannot support visa sponsorship or OPT/STEM OPT extensions for this role.",
]
EEO_START = re.compile(r"(equal (employment )?opportunity|we are an equal|all qualified applicants|"
                       r"\bEEO\b|is proud to be an equal)", re.I)


def load(path):
    if not os.path.exists(path):
        return []
    return [json.loads(line) for line in open(path)]


def insert(text, sentence):
    """Place the sentence just before the EEO statement, or at the end if there is none."""
    m = EEO_START.search(text)
    if m and m.start() > len(text) * 0.3:
        pos = text.rfind("\n", 0, m.start())
        pos = pos if pos > 0 else m.start()
        return text[:pos] + "\n" + sentence + "\n" + text[pos:], "before EEO statement"
    return text.rstrip() + "\n" + sentence, "end of description"


def main():
    pool = [p for p in load(os.path.join(HERE, "results", "test4_postings_full.jsonl")) +
            load(os.path.join(HERE, "results", "test4_postings_full_extended.jsonl"))
            if p["candidate_label"] == "OPEN_LIKELY" and p["employer_lca_count"] >= 20
            and p["description_chars"] > 1500]
    by_co = defaultdict(list)
    for p in pool:
        by_co[p["company"]].append(p)
    picks = []
    for co in sorted(by_co, key=lambda c: -by_co[c][0]["employer_lca_count"]):
        random.shuffle(by_co[co])
        picks.extend(by_co[co][:4])
    rows = []
    for i, p in enumerate(picks):
        planted = i % 2 == 0
        text, sentence, where = p["description"], "", ""
        if planted:
            sentence = SENTENCES[(i // 2) % len(SENTENCES)].format(company=p["company"].split(",")[0])
            text, where = insert(text, sentence)
        hits, kinds = scan(text)
        rows.append({
            "company": p["company"], "title": p["title"], "url": p["url"],
            "employer_lca_count": p["employer_lca_count"], "planted": "yes" if planted else "no",
            "planted_sentence": sentence, "planted_position": where,
            "expected_label": "CONTRADICTION" if planted else "OPEN_LIKELY",
            "matched_phrases": "; ".join(hits), "scanner_label": label(kinds, p["employer_lca_count"]),
            "description": text,
        })
    with open(os.path.join(HERE, "planted.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    pl = [r for r in rows if r["planted"] == "yes"]
    ctl = [r for r in rows if r["planted"] == "no"]
    caught = [r for r in pl if r["scanner_label"] == "CONTRADICTION"]
    per_sentence = Counter((r["planted_sentence"].split(" does not offer")[0] if "does not offer" not in
                            r["planted_sentence"] else "{company} does not offer immigration sponsorship...",
                            r["scanner_label"] == "CONTRADICTION") for r in pl)
    summary = {"planted": len(pl), "controls": len(ctl), "companies": len({r["company"] for r in rows}),
               "planted_caught_by_keyword_scan": len(caught),
               "controls_false_positive": sum(r["scanner_label"] != "OPEN_LIKELY" for r in ctl),
               "missed_sentences": sorted({r["planted_sentence"] for r in pl if r not in caught})}
    json.dump(summary, open(os.path.join(HERE, "results", "test4_planted_summary.json"), "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
