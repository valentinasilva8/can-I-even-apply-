"""Random sample of multi-name company families for a by-eye check of bad merges (D-047).

Usage: python scripts/family_sample.py [--db data/lca.db] [--n 25] [--seed 42]
Writes results/family_sample.md. Any family flagged there becomes a new entry in
data/family_overrides.yaml (keep_separate or an explicit family).
"""
import argparse
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "data" / "lca.db"))
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(ROOT / "results" / "family_sample.md"))
    args = ap.parse_args()

    con = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    tag = dict(con.execute("SELECT key, value FROM meta")).get("tag", "?")
    fams = con.execute("SELECT family_id, family_name, n_entities, n_filings, n_h1b, how FROM families "
                       "WHERE n_entities > 1 ORDER BY family_id").fetchall()
    sample = sorted(random.Random(args.seed).sample(fams, args.n), key=lambda f: -f[3])

    out = ["# Family sample for review (D-047)", "",
           f"DB `{tag}`. {args.n} families drawn at random from the {len(fams):,} families with more than "
           f"one legal-entity name, using Python `random.Random({args.seed}).sample` over families ordered by "
           f"`family_id`. Re-run: `python scripts/family_sample.py --seed {args.seed}`.", "",
           "Filings are certified LCAs counted once per case, from the latest file in which the case was "
           "plain Certified (D-051). H-1B is the H-1B subset. "
           "`how` says why the names were joined: `fein` (same modal employer ID), `prefix` "
           "(big-filer brand prefix), `fein+prefix` (both), or `override` (data/family_overrides.yaml).", "",
           "To flag a bad merge, note the family number and the names that do not belong.", ""]
    for i, (fid, name, n_ent, n_fil, n_h1b, how) in enumerate(sample, 1):
        out += [f"## {i}. {name} (family {fid}, how: {how})", "",
                f"{n_ent} names, {n_fil:,} filings, {n_h1b:,} H-1B.", "",
                "| Name as filed | Filings | H-1B |", "|---|---:|---:|"]
        for en, f, h in con.execute("SELECT employer_name, n_filings, n_h1b FROM employers WHERE family_id = ? "
                                    "ORDER BY n_filings DESC, employer_name", (fid,)):
            out.append(f"| {en.replace('|', '/')} | {f or 0:,} | {h or 0:,} |")
        out.append("")
    Path(args.out).write_text("\n".join(out))
    print(f"wrote {args.out}: {args.n} of {len(fams)} multi-name families, seed {args.seed}")


if __name__ == "__main__":
    main()
