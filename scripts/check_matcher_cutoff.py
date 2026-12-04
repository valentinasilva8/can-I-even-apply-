"""Check the matcher's "not found" cutoff (D-048) on 20 company names not used in any earlier test.

Usage: python scripts/check_matcher_cutoff.py [--db data/lca.db]
Writes results/matcher_cutoff_check.md and results/matcher_cutoff_check.json.

Each name has the legal entity it should resolve to (looked up by hand in the DB), or None when the
right answer is "not found" (invented names). A row is correct when the matcher returns that entity's
family, or returns "not found" for an invented name. A miss ("not found" for a real filer) is a safe
failure; a wrong family above the cutoff is the failure the cutoff exists to prevent.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.data.db import ReadOnlyDB  # noqa: E402
from app.data.matcher import NOT_FOUND_BELOW, Matcher  # noqa: E402

CASES = [
    ("Etsy", "small or mid-size company", "etsy"),
    ("Squarespace", "small or mid-size company", "squarespace"),
    ("Zocdoc", "small or mid-size company", "zocdoc"),
    ("Peloton", "small or mid-size company", "peloton interactive"),
    ("Warby Parker", "small or mid-size company", "warby parker"),
    ("Plaid", "startup", "plaid"),
    ("Rippling", "startup", "people center"),
    ("Mercury", "startup", "mercury"),
    ("Anduril", "startup", "anduril industries"),
    ("The Washington Post", "media", "wp"),
    ("Conde Nast", "media", "advance magazine publishers"),
    ("NBCUniversal", "media", "nbcuniversal media"),
    ("Vox Media", "media", "vox media"),
    ("Bain & Company", "consulting", "bain"),
    ("Oliver Wyman", "consulting", "oliver wyman"),
    ("Slalom", "consulting", "slalom"),
    ("Booz Allen Hamilton", "consulting", "booz allen hamilton"),
    ("Brimvale Analytics", "invented", None),
    ("Quorinth Systems", "invented", None),
    ("Tessaly Data Works", "invented", None),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "data" / "lca.db"))
    args = ap.parse_args()
    db = ReadOnlyDB(args.db)
    m = Matcher(db)
    rows = []
    for name, kind, expect_norm in CASES:
        r = m.match(name)
        expect_fid = None
        expect_name = "not found"
        if expect_norm is not None:
            if expect_norm not in m.entities:
                raise SystemExit(f"expected entity {expect_norm!r} not in DB")
            expect_fid, expect_name, _ = m.entities[expect_norm]
        got_fid = r["family_id"] if r["status"] == "found" else None
        if got_fid == expect_fid:
            outcome = "correct"
        elif got_fid is None:
            outcome = "miss (not found)"
        else:
            outcome = "WRONG family"
        rows.append({"name": name, "kind": kind, "expected": expect_name, "status": r["status"],
                     "method": r["method"], "confidence": r["confidence"],
                     "answer": r.get("family_name") or f"(closest: {r.get('closest')})",
                     "outcome": outcome})
    n_ok = sum(r["outcome"] == "correct" for r in rows)
    (ROOT / "results" / "matcher_cutoff_check.json").write_text(json.dumps(rows, indent=2))
    out = ["# Matcher cutoff check on 20 new names (D-048)", "",
           f"Cutoff `NOT_FOUND_BELOW = {NOT_FOUND_BELOW}`. Correct: {n_ok} of {len(rows)}.", "",
           "| Name typed | Kind | Should resolve to | Status | Confidence | Matcher answer | Outcome |",
           "|---|---|---|---|---:|---|---|"]
    out += [f"| {r['name']} | {r['kind']} | {r['expected']} | {r['status']} ({r['method']}) | "
            f"{r['confidence']:.2f} | {r['answer']} | {r['outcome']} |" for r in rows]
    (ROOT / "results" / "matcher_cutoff_check.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
