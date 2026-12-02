"""Test 1: load certified FY2026 LCA cases into SQLite (lca.db).

Usage: ./download_lca.sh && python3 load_lca.py
The four quarterly files are NOT cumulative (each holds one quarter of decisions), so all four are loaded.
"""
import datetime as dt
import json
import os
import sqlite3
import time

from python_calamine import CalamineWorkbook

from namenorm import normalize

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
DB = os.path.join(HERE, "lca.db")
FILES = [f"LCA_FY2026_Q{q}.xlsx" for q in (1, 2, 3, 4)]

KEEP = [
    "CASE_NUMBER", "CASE_STATUS", "RECEIVED_DATE", "DECISION_DATE", "VISA_CLASS",
    "JOB_TITLE", "SOC_CODE", "SOC_TITLE", "FULL_TIME_POSITION", "BEGIN_DATE", "END_DATE",
    "TOTAL_WORKER_POSITIONS", "NEW_EMPLOYMENT", "CHANGE_EMPLOYER",
    "EMPLOYER_NAME", "TRADE_NAME_DBA", "EMPLOYER_CITY", "EMPLOYER_STATE", "EMPLOYER_FEIN", "NAICS_CODE",
    "SECONDARY_ENTITY_BUSINESS_NAME",
    "WORKSITE_CITY", "WORKSITE_STATE", "WORKSITE_POSTAL_CODE",
    "WAGE_RATE_OF_PAY_FROM", "WAGE_RATE_OF_PAY_TO", "WAGE_UNIT_OF_PAY",
    "PREVAILING_WAGE", "PW_UNIT_OF_PAY", "PW_WAGE_LEVEL",
    "H_1B_DEPENDENT", "WILLFUL_VIOLATOR",
]
NUMERIC = {"TOTAL_WORKER_POSITIONS", "NEW_EMPLOYMENT", "CHANGE_EMPLOYER",
           "WAGE_RATE_OF_PAY_FROM", "WAGE_RATE_OF_PAY_TO", "PREVAILING_WAGE"}
ANNUAL = {"Year": 1, "Month": 12, "Bi-Weekly": 26, "Week": 52, "Hour": 2080}


def cell(v, col):
    if v is None or v == "":
        return None
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()[:10]
    if col in NUMERIC:
        try:
            return float(str(v).replace(",", "").replace("$", ""))
        except ValueError:
            return None
    return str(v).strip()


def main():
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    cols = [c.lower() for c in KEEP] + ["employer_name_norm", "annual_wage", "source_quarter"]
    con.execute(f"CREATE TABLE lca ({', '.join(cols)})")
    t0 = time.time()
    stats = {"files": {}, "status_counts": {}}
    total = 0
    for f in FILES:
        t = time.time()
        rows = CalamineWorkbook.from_path(os.path.join(RAW, f)).get_sheet_by_index(0).to_python()
        hdr = rows[0]
        idx = [hdr.index(c) for c in KEEP]
        st_i = hdr.index("CASE_STATUS")
        out = []
        for r in rows[1:]:
            stats["status_counts"][r[st_i]] = stats["status_counts"].get(r[st_i], 0) + 1
            if r[st_i] != "Certified":
                continue
            vals = [cell(r[i], c) for i, c in zip(idx, KEEP)]
            rec = dict(zip(KEEP, vals))
            w, unit = rec["WAGE_RATE_OF_PAY_FROM"], rec["WAGE_UNIT_OF_PAY"]
            annual = round(w * ANNUAL[unit], 2) if w and unit in ANNUAL else None
            out.append(vals + [normalize(rec["EMPLOYER_NAME"]), annual, f[4:13]])
        con.executemany(f"INSERT INTO lca VALUES ({','.join('?' * len(cols))})", out)
        con.commit()
        stats["files"][f] = {"rows_in_file": len(rows) - 1, "certified_loaded": len(out),
                             "seconds": round(time.time() - t, 1)}
        total += len(out)
        print(f, stats["files"][f], flush=True)
    for c in ["employer_name_norm", "employer_name", "soc_code", "employer_fein", "worksite_state"]:
        con.execute(f"CREATE INDEX idx_{c} ON lca({c})")
    con.execute("""CREATE TABLE employers AS
        SELECT employer_name_norm, employer_name, COUNT(*) AS n_filings
        FROM lca GROUP BY employer_name_norm, employer_name""")
    con.execute("CREATE INDEX idx_emp_norm ON employers(employer_name_norm)")
    con.commit()
    con.execute("VACUUM")
    con.close()
    stats.update({
        "certified_rows": total,
        "load_seconds": round(time.time() - t0, 1),
        "db_bytes": os.path.getsize(DB),
        "raw_bytes": sum(os.path.getsize(os.path.join(RAW, f)) for f in FILES),
        "columns": cols,
    })
    json.dump(stats, open(os.path.join(HERE, "results", "test1_stats.json"), "w"), indent=2)
    print(json.dumps({k: v for k, v in stats.items() if k != "columns"}, indent=2))


if __name__ == "__main__":
    main()
