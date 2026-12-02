"""Phase 0 pre-check (a), step 3: measure a deduplicated, slimmer multi-year DB built from trial.db.

Dedup rule tested here: one row per case_number, keeping the row from the latest source file.
Usage: python3 scripts/precheck_lca_slim.py   (needs trial.db from precheck_lca_trial_load.py --keep)
"""
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "trial.db")
DST = os.path.join(ROOT, "slim.db")

# Columns the planned features use (history card, trend, alternatives, Text2SQL, matcher).
SLIM = ["case_number", "decision_date", "fiscal_year", "source_quarter", "visa_class", "job_title",
        "soc_code", "soc_title", "full_time_position", "total_worker_positions", "new_employment",
        "change_employer", "employer_name", "employer_name_norm", "employer_state", "worksite_city",
        "worksite_state", "annual_wage", "wage_unit_of_pay", "pw_wage_level", "naics_code"]


def size(path):
    return os.path.getsize(path)


def main():
    if os.path.exists(DST):
        os.remove(DST)
    con = sqlite3.connect(DST)
    con.execute(f"ATTACH DATABASE '{SRC}' AS t")
    out = {"rows_before": con.execute("SELECT COUNT(*) FROM t.lca").fetchone()[0]}
    con.execute(f"""CREATE TABLE lca AS
        SELECT {', '.join(SLIM)} FROM (
          SELECT *, ROW_NUMBER() OVER (PARTITION BY case_number ORDER BY source_quarter DESC) AS rn
          FROM t.lca) WHERE rn = 1""")
    con.commit()
    con.execute("DETACH DATABASE t")
    out["rows_after_dedup"] = con.execute("SELECT COUNT(*) FROM lca").fetchone()[0]
    out["by_fiscal_year_after_dedup"] = con.execute(
        "SELECT fiscal_year, COUNT(*), SUM(pw_wage_level='I'), SUM(new_employment>0), SUM(visa_class='H-1B') "
        "FROM lca GROUP BY fiscal_year").fetchall()
    out["fy_from_file_vs_decision_date_mismatch"] = con.execute(
        "SELECT COUNT(*) FROM lca WHERE fiscal_year != 'FY' || (CAST(substr(decision_date,1,4) AS INT) + "
        "(CAST(substr(decision_date,6,2) AS INT) >= 10))").fetchone()[0]
    con.execute("VACUUM")
    out["bytes_slim_no_index"] = size(DST)
    for c in ["employer_name_norm", "soc_code", "worksite_state", "fiscal_year"]:
        con.execute(f"CREATE INDEX idx_{c} ON lca({c})")
    con.execute("""CREATE TABLE employers AS SELECT employer_name_norm, employer_name, COUNT(*) AS n_filings
                   FROM lca GROUP BY employer_name_norm, employer_name""")
    con.execute("CREATE INDEX idx_emp_norm ON employers(employer_name_norm)")
    con.commit()
    con.execute("VACUUM")
    out["bytes_slim_with_indexes"] = size(DST)
    con.close()
    os.system(f"gzip -k -f -1 {DST}")
    out["bytes_slim_gzip1"] = size(DST + ".gz")
    os.remove(DST + ".gz")
    print(json.dumps(out, indent=2))
    json.dump(out, open(os.path.join(ROOT, "results", "precheck_lca_slim.json"), "w"), indent=2)


if __name__ == "__main__":
    main()
