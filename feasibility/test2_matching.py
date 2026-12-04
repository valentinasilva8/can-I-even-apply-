"""Test 2: match 30 brand names as a student would type them. Usage: python3 test2_matching.py [--llm]"""
import csv
import os
import re
import sys

from matcher import Matcher

HERE = os.path.dirname(os.path.abspath(__file__))

# (typed name, category, regex the matched LCA employer name must satisfy to count as correct).
# The expected entities were fixed from the LCA data before the matcher was run.
CASES = [
    ("Google", "big tech", r"^google"),
    ("amazon", "big tech", r"^amazon"),
    ("Microsoft", "big tech", r"^microsoft"),
    ("Apple", "big tech", r"^apple (inc|payments)"),
    ("Meta", "big tech", r"^meta platforms"),
    ("Netflix", "big tech", r"^netflix"),
    ("nvidia", "big tech", r"^nvidia"),
    ("Salesforce", "big tech", r"^salesforce"),
    ("IBM", "big tech", r"^ibm"),
    ("Uber", "big tech", r"^uber (technologies|freight)"),
    ("JP Morgan", "bank", r"^j\.? ?p\.? ?morgan"),
    ("Goldman Sachs", "bank", r"^goldman sachs"),
    ("Morgan Stanley", "bank", r"^morgan stanley"),
    ("Citi", "bank", r"^citi(bank|group|corp)"),
    ("Bank of America", "bank", r"^bank of america"),
    ("Capital One", "bank", r"^capital one"),
    ("Two Sigma", "finance", r"^two sigma"),
    ("The New York Times", "media", r"new york times"),
    ("Spotify", "media", r"^spotify"),
    ("Disney", "media", r"disney"),
    ("Bloomberg", "media", r"^bloomberg"),
    ("Warner Bros Discovery", "media", r"^warner ?(bros|media)"),
    ("Deloitte", "consulting", r"^deloitte"),
    ("McKinsey", "consulting", r"^mckinsey"),
    ("Stripe", "startup", r"^stripe"),
    ("Databricks", "startup", r"^databricks"),
    ("Ramp", "startup", r"^ramp business"),
    ("Scale AI", "startup", r"^scale ai"),
    ("Figma", "startup", r"^figma"),
    ("Anthropic", "startup", r"^anthropic"),
]
HIGH_CONF = 0.7


def main():
    use_llm = "--llm" in sys.argv
    m = Matcher()
    rows = []
    for typed, cat, pattern in CASES:
        r = m.match(typed, use_llm=use_llm)
        ok = bool(r["match"] and re.search(pattern, r["match"], re.I))
        rows.append({"typed_name": typed, "category": cat, "top_match": r["match"], "filings": r.get("filings"),
                     "confidence": r["confidence"], "correct": "yes" if ok else "no",
                     "runner_up": r.get("runner_up"), "method": r["method"]})
    out = os.path.join(HERE, "results", "test2_matching_llm.csv" if use_llm else "test2_matching.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    n_ok = sum(r["correct"] == "yes" for r in rows)
    wrong = [r for r in rows if r["correct"] == "no"]
    confident_wrong = [r for r in wrong if r["confidence"] >= HIGH_CONF]
    low_conf_right = [r for r in rows if r["correct"] == "yes" and r["confidence"] < HIGH_CONF]
    for r in rows:
        print(f"{r['typed_name']:<24}{str(r['top_match']):<45}{r['confidence']:<6}{r['correct']:<5}{r['runner_up']}")
    print(f"\ncorrect {n_ok}/30, wrong {len(wrong)}, confident wrong (>= {HIGH_CONF}) {len(confident_wrong)}, "
          f"correct but low confidence {len(low_conf_right)}")


if __name__ == "__main__":
    main()
