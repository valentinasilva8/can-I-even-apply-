"""Per fiscal year: cases that appear only as "Certified - Withdrawn", and certified totals under three rules (D-051).

Usage: python scripts/check_withdrawn.py [--staging data/build/staging.db]
Needs the local staging DB from offline/build_db.py (all statuses, every quarterly file).
Writes results/d051_withdrawn_check.md and .json.

Rules compared:
  D-020  latest status wins, keep Certified (the shipped Phase 1 DB)
  D-051  the case was plain Certified in at least one file
  third  D-051 plus cases seen only as "Certified - Withdrawn"

Fiscal year of a case: the decision date on its latest plain Certified row. A "Certified - Withdrawn" row
carries the withdrawal date instead, so a case seen only as withdrawn gets the fiscal year of the
received date encoded in its case number (I-200-YYDDD-...). On cases with a Certified row that date
gives the same fiscal year 98.4% of the time and the year before otherwise.
"""
import argparse
import collections
import datetime
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASE_DATE = re.compile(r"^I-\d{3}-(\d{2})(\d{3})-")


def received_fy(case_number):
    m = CASE_DATE.match(case_number or "")
    if not m:
        return None
    d = datetime.date(2000 + int(m[1]), 1, 1) + datetime.timedelta(int(m[2]) - 1)
    return d.year + 1 if d.month >= 10 else d.year


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", default=str(ROOT / "data" / "build" / "staging.db"))
    args = ap.parse_args()
    con = sqlite3.connect(f"file:{args.staging}?mode=ro", uri=True)
    years = sorted(r[0] for r in con.execute("SELECT DISTINCT CAST(substr(source_quarter, 3, 4) AS INTEGER) FROM raw"))
    cert_fy = dict(con.execute("""
        SELECT r.case_number, r.fiscal_year FROM raw r
        JOIN (SELECT case_number, MAX(source_order) mo FROM raw WHERE case_status = 'Certified' GROUP BY case_number) m
          ON r.case_number = m.case_number AND r.source_order = m.mo AND r.case_status = 'Certified'"""))
    latest = dict(con.execute("""
        SELECT r.case_number, r.case_status FROM raw r
        JOIN (SELECT case_number, MAX(source_order) mo FROM raw GROUP BY case_number) m
          ON r.case_number = m.case_number AND r.source_order = m.mo"""))
    t = collections.defaultdict(collections.Counter)
    for cn, ever_c, ever_cw in con.execute("""
            SELECT case_number, MAX(case_status = 'Certified'), MAX(case_status = 'Certified - Withdrawn')
            FROM raw GROUP BY case_number"""):
        if ever_c:
            fy = cert_fy[cn]
            t[fy]["d051"] += 1
            t[fy]["third"] += 1
            t[fy]["d020"] += latest[cn] == "Certified"
        elif ever_cw:
            fy = received_fy(cn)
            t[fy]["only_withdrawn"] += 1
            if fy in years:
                t[fy]["third"] += 1

    rows = []
    for fy in years:
        c = t[fy]
        rows.append({"fiscal_year": fy, "d020": c["d020"], "d051": c["d051"], "third": c["third"],
                     "only_withdrawn": c["only_withdrawn"],
                     "only_withdrawn_share_of_d020": round(c["only_withdrawn"] / c["d020"], 4),
                     "d020_dropped_share_of_d051": round(1 - c["d020"] / c["d051"], 4)})
    before = {fy: t[fy]["only_withdrawn"] for fy in sorted(k for k in t if k is not None and k < years[0])}
    out = {"years": years, "rows": rows, "only_withdrawn_filed_before_window": before}
    (ROOT / "results" / "d051_withdrawn_check.json").write_text(json.dumps(out, indent=2))

    md = ["# D-051 check: cases seen only as Certified - Withdrawn", "",
          "Source: local staging DB (every FY2023 to FY2026 quarterly file, all statuses). "
          "Re-run: `python scripts/check_withdrawn.py`.", "",
          "| FY | D-020 (shipped) | D-051 ever plain Certified | Third: also only-withdrawn | "
          "Only withdrawn | Share of D-020 | D-020 drop vs D-051 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    md += [f"| {r['fiscal_year']} | {r['d020']:,} | {r['d051']:,} | {r['third']:,} | {r['only_withdrawn']:,} | "
           f"{r['only_withdrawn_share_of_d020']:.1%} | {r['d020_dropped_share_of_d051']:.1%} |" for r in rows]
    md += ["", "Cases seen only as withdrawn whose case number says they were filed before FY"
           f"{years[0]} (outside the window, counted under no rule): "
           + ", ".join(f"FY{fy} {n:,}" for fy, n in before.items()) + "."]
    (ROOT / "results" / "d051_withdrawn_check.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
