"""Phase 0 pre-check (a), step 2: profile key column values per file and trial-load all years into SQLite.

This is a throwaway measurement, not the Phase 1 loader. It answers: do the key columns mean the same
thing in every year, and how big is the multi-year database?

Usage: python3 scripts/precheck_lca_trial_load.py
Writes results/precheck_lca_values.json and trial.db (deleted unless --keep).
"""
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import time

from python_calamine import CalamineWorkbook

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from namenorm import normalize  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
DB = os.path.join(ROOT, "trial.db")
OUT = os.path.join(ROOT, "results", "precheck_lca_values.json")

# Older header spellings mapped to the FY2026 spelling.
RENAMES = {"H-1B_DEPENDENT": "H_1B_DEPENDENT"}

# Same column set as the feasibility loader (docs/process/feasibility/load_lca.py).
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
# Low-cardinality columns: record every distinct value.
ENUM_COLS = ["CASE_STATUS", "VISA_CLASS", "PW_WAGE_LEVEL", "WAGE_UNIT_OF_PAY", "FULL_TIME_POSITION",
             "H_1B_DEPENDENT", "WILLFUL_VIOLATOR"]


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


def soc_shape(s):
    if s is None:
        return "null"
    if re.fullmatch(r"\d{2}-\d{4}\.\d{2}", s):
        return "NN-NNNN.NN"
    if re.fullmatch(r"\d{2}-\d{4}", s):
        return "NN-NNNN"
    return "other"


def main():
    keep_db = "--keep" in sys.argv
    files = sorted(f for f in os.listdir(RAW) if re.match(r"LCA_FY\d{4}_Q\d\.xlsx$", f))
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    cols = [c.lower() for c in KEEP] + ["employer_name_norm", "annual_wage", "fiscal_year", "source_quarter"]
    con.execute(f"CREATE TABLE lca ({', '.join(cols)})")
    prof = {}
    seen_cases = {}
    cross_file_dupes = collections.Counter()
    t0 = time.time()
    for f in files:
        t = time.time()
        fy, q = f[4:10], f[11:13]
        sheet = CalamineWorkbook.from_path(os.path.join(RAW, f)).get_sheet_by_index(0)
        it = sheet.iter_rows()
        hdr = [RENAMES.get(str(h).strip(), str(h).strip()) for h in next(it)]
        idx = {c: (hdr.index(c) if c in hdr else None) for c in KEEP}
        p = {"enums": {c: collections.Counter() for c in ENUM_COLS},
             "nulls": collections.Counter(), "soc_shape": collections.Counter(),
             "new_employment_types": collections.Counter(), "worksite_state_len": collections.Counter(),
             "decision_min": None, "decision_max": None, "rows": 0, "certified": 0,
             "certified_level_I": 0, "certified_new_employment_gt0": 0, "absent_columns": [c for c, i in idx.items() if i is None]}
        out = []
        for r in it:
            p["rows"] += 1
            vals = [cell(r[idx[c]], c) if idx[c] is not None else None for c in KEEP]
            rec = dict(zip(KEEP, vals))
            for c in ENUM_COLS:
                p["enums"][c][str(rec[c])] += 1
            for c in ("EMPLOYER_NAME", "SOC_CODE", "PW_WAGE_LEVEL", "NEW_EMPLOYMENT", "WORKSITE_STATE",
                      "CASE_STATUS", "DECISION_DATE", "EMPLOYER_FEIN"):
                if rec[c] is None:
                    p["nulls"][c] += 1
            raw_ne = r[idx["NEW_EMPLOYMENT"]]
            p["new_employment_types"][type(raw_ne).__name__] += 1
            p["soc_shape"][soc_shape(rec["SOC_CODE"])] += 1
            p["worksite_state_len"][len(rec["WORKSITE_STATE"] or "")] += 1
            d = rec["DECISION_DATE"]
            if d:
                p["decision_min"] = min(p["decision_min"] or d, d)
                p["decision_max"] = max(p["decision_max"] or d, d)
            cn = rec["CASE_NUMBER"]
            if cn in seen_cases:
                cross_file_dupes[f"{seen_cases[cn]} -> {f}"] += 1
            else:
                seen_cases[cn] = f
            if rec["CASE_STATUS"] != "Certified":
                continue
            p["certified"] += 1
            p["certified_level_I"] += rec["PW_WAGE_LEVEL"] == "I"
            p["certified_new_employment_gt0"] += (rec["NEW_EMPLOYMENT"] or 0) > 0
            w, unit = rec["WAGE_RATE_OF_PAY_FROM"], rec["WAGE_UNIT_OF_PAY"]
            annual = round(w * ANNUAL[unit], 2) if w and unit in ANNUAL else None
            out.append(vals + [normalize(rec["EMPLOYER_NAME"]), annual, fy, f"{fy}_{q}"])
        con.executemany(f"INSERT INTO lca VALUES ({','.join('?' * len(cols))})", out)
        con.commit()
        p["seconds"] = round(time.time() - t, 1)
        prof[f] = p
        print(f, p["rows"], "rows,", p["certified"], "certified,", p["seconds"], "s", flush=True)

    size_noidx = None
    con.execute("VACUUM")
    size_noidx = os.path.getsize(DB)
    for c in ["employer_name_norm", "employer_name", "soc_code", "employer_fein", "worksite_state", "fiscal_year"]:
        con.execute(f"CREATE INDEX idx_{c} ON lca({c})")
    con.execute("""CREATE TABLE employers AS
        SELECT employer_name_norm, employer_name, COUNT(*) AS n_filings
        FROM lca GROUP BY employer_name_norm, employer_name""")
    con.execute("CREATE INDEX idx_emp_norm ON employers(employer_name_norm)")
    con.commit()
    con.execute("VACUUM")
    by_year = con.execute("SELECT fiscal_year, COUNT(*), SUM(pw_wage_level='I'), SUM(new_employment>0) "
                          "FROM lca GROUP BY fiscal_year").fetchall()
    n_emp = con.execute("SELECT COUNT(DISTINCT employer_name_norm) FROM lca").fetchone()[0]
    con.close()
    summary = {
        "files": len(files),
        "certified_rows_total": sum(p["certified"] for p in prof.values()),
        "rows_total": sum(p["rows"] for p in prof.values()),
        "by_fiscal_year": [{"fy": y, "certified": n, "level_I": l1, "new_employment_gt0": ne} for y, n, l1, ne in by_year],
        "distinct_employer_norm": n_emp,
        "db_bytes_no_indexes": size_noidx,
        "db_bytes_with_indexes": os.path.getsize(DB),
        "load_seconds": round(time.time() - t0, 1),
        "raw_bytes": sum(os.path.getsize(os.path.join(RAW, f)) for f in files),
        "cross_file_duplicate_case_numbers": dict(cross_file_dupes),
        "renames_applied": RENAMES,
    }
    for p in prof.values():
        for k in ("enums", "nulls", "soc_shape", "new_employment_types", "worksite_state_len"):
            p[k] = {c: dict(v) for c, v in p[k].items()} if k == "enums" else dict(p[k])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"summary": summary, "per_file": prof}, open(OUT, "w"), indent=2, default=str)
    print(json.dumps(summary, indent=2))
    if not keep_db:
        os.remove(DB)


if __name__ == "__main__":
    main()
