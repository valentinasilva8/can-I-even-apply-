"""Phase 0 pre-check (a), step 1: compare LCA file headers across fiscal years against FY2026.

Usage: python3 scripts/precheck_lca_headers.py   (after scripts/download_lca.sh)
Writes results/precheck_lca_headers.json.
"""
import json
import os
import re

from python_calamine import CalamineWorkbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "results", "precheck_lca_headers.json")

# Columns the app depends on (spec, Feature C pre-check, plus the matcher and history queries).
KEY = ["EMPLOYER_NAME", "SOC_CODE", "SOC_TITLE", "PW_WAGE_LEVEL", "NEW_EMPLOYMENT",
       "WORKSITE_STATE", "CASE_STATUS", "VISA_CLASS", "DECISION_DATE", "JOB_TITLE",
       "TOTAL_WORKER_POSITIONS", "EMPLOYER_FEIN", "WAGE_RATE_OF_PAY_FROM", "WAGE_UNIT_OF_PAY"]


def main():
    files = sorted(f for f in os.listdir(RAW) if re.match(r"LCA_FY\d{4}_Q\d\.xlsx$", f))
    headers = {}
    for f in files:
        wb = CalamineWorkbook.from_path(os.path.join(RAW, f))
        sheet = wb.get_sheet_by_index(0)
        hdr = [str(h).strip() for h in next(iter(sheet.iter_rows()))]
        headers[f] = {"sheet": wb.sheet_names[0], "n_columns": len(hdr), "total_height": sheet.total_height,
                      "columns": hdr}
        print(f, len(hdr), "cols,", sheet.total_height, "rows incl header", flush=True)

    ref_name = max(f for f in files if "FY2026" in f)
    ref = headers[ref_name]["columns"]
    report = {"reference_file": ref_name, "files": {}}
    for f in files:
        cols = headers[f]["columns"]
        report["files"][f] = {
            "sheet": headers[f]["sheet"],
            "n_columns": headers[f]["n_columns"],
            "data_rows": headers[f]["total_height"] - 1,
            "missing_vs_ref": [c for c in ref if c not in cols],
            "extra_vs_ref": [c for c in cols if c not in ref],
            "key_columns_missing": [c for c in KEY if c not in cols],
            "same_order_as_ref": cols == ref,
        }
    report["headers"] = {f: v["columns"] for f, v in headers.items()}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, "w"), indent=2)
    for f, r in report["files"].items():
        print(f, {k: v for k, v in r.items() if k != "sheet"})


if __name__ == "__main__":
    main()
