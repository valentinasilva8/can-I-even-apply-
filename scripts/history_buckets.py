"""Count (family, role) combinations per history strength bucket on the shipped DB (D-049, D-061).

Usage: python scripts/history_buckets.py [--db data/lca.db]
Writes results/history_buckets.md. Same rules as app/data/history.py::strength, applied in one query.
Role families are defined in Phase 2, so roles are counted at two levels: exact 6-digit SOC and
SOC minor group (first two digits after the dash), plus all roles per family.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.data import history as H  # noqa: E402

LEVELS = [("Exact 6-digit SOC", "soc6"), ("SOC minor group", "substr(soc6, 1, 5)"), ("All roles", "'all'")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "data" / "lca.db"))
    args = ap.parse_args()
    con = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    years = [r[0] for r in con.execute("SELECT DISTINCT fiscal_year FROM lca WHERE fiscal_year IS NOT NULL "
                                       "ORDER BY fiscal_year")]
    recent = years[-H.RECENT_YEARS:]
    marks = ",".join("?" * len(recent))
    total_h1b = con.execute("SELECT COUNT(*) FROM lca WHERE visa_class = 'H-1B'").fetchone()[0]
    md = ["# History strength buckets (D-049)", "",
          f"DB years {years}; recent = {recent}. Strong: at least {H.STRONG_MIN_LEVEL_I_RECENT} Level I filings "
          f"in recent years and at least {H.STRONG_MIN_LEVEL_I_NEW_RECENT} of them new employment. Some: at "
          f"least {H.SOME_MIN_FILINGS} H-1B filings in all years. Weak: the rest. Only combinations with at "
          f"least one H-1B filing are counted. Re-run: `python scripts/history_buckets.py`.", "",
          "| Role level | Bucket | Combinations | Share | H-1B filings | Share of filings |",
          "|---|---|---:|---:|---:|---:|"]
    for label, key in LEVELS:
        rows = con.execute(f"""
            SELECT CASE WHEN l1 >= ? AND l1n >= ? THEN 'strong' WHEN tot >= ? THEN 'some' ELSE 'weak' END AS b,
                   COUNT(*), SUM(tot)
            FROM (SELECT family_id, {key} AS k, COUNT(*) AS tot,
                         SUM(pw_wage_level = 'I' AND fiscal_year IN ({marks})) AS l1,
                         SUM(pw_wage_level = 'I' AND new_employment > 0 AND fiscal_year IN ({marks})) AS l1n
                  FROM lca WHERE visa_class = 'H-1B' GROUP BY family_id, k)
            GROUP BY b""", (H.STRONG_MIN_LEVEL_I_RECENT, H.STRONG_MIN_LEVEL_I_NEW_RECENT, H.SOME_MIN_FILINGS,
                            *recent, *recent)).fetchall()
        got = {b: (n, f) for b, n, f in rows}
        n_all = sum(n for n, _ in got.values())
        for b in ("strong", "some", "weak"):
            n, f = got.get(b, (0, 0))
            md.append(f"| {label} | {b} | {n:,} | {n / n_all:.1%} | {f:,} | {f / total_h1b:.1%} |")
    (ROOT / "results" / "history_buckets.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
