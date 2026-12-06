"""Time 10 aggregate market questions on a database, and reject one non-aggregate query.

  python -m evals.run_market_timing /path/to/lca-fy2023-2026-v2.db

Writes evals/runs/ask-router/market_timing.json. Does not call a model.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from app.data.db import ReadOnlyDB
from app.data.text2sql import SqlRejected, execute_market

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evals" / "runs" / "ask-router" / "market_timing.json"

QUERIES = (
    ("top employers",
     "SELECT employer_name, COUNT(*) AS n FROM market_lca GROUP BY employer_name ORDER BY n DESC LIMIT 10"),
    ("filings by year",
     "SELECT fiscal_year, COUNT(*) AS n FROM market_lca GROUP BY fiscal_year ORDER BY fiscal_year"),
    ("filings by state",
     "SELECT worksite_state, COUNT(*) AS n FROM market_lca GROUP BY worksite_state ORDER BY n DESC"),
    ("wage by level",
     "SELECT pw_wage_level, AVG(annual_wage) AS avg_wage, COUNT(*) AS n FROM market_lca GROUP BY pw_wage_level"),
    ("top soc titles",
     "SELECT soc_title, COUNT(*) AS n FROM market_lca GROUP BY soc_title ORDER BY n DESC LIMIT 10"),
    ("california by year",
     "SELECT fiscal_year, COUNT(*) AS n FROM market_lca WHERE worksite_state = 'CA' GROUP BY fiscal_year ORDER BY fiscal_year"),
    ("new employment by year",
     "SELECT fiscal_year, SUM(new_employment) AS new_jobs, COUNT(*) AS n FROM market_lca GROUP BY fiscal_year ORDER BY fiscal_year"),
    ("top employers in new york",
     "SELECT employer_name, COUNT(*) AS n FROM market_lca WHERE worksite_state = 'NY' GROUP BY employer_name ORDER BY n DESC LIMIT 10"),
    ("entry level by year",
     "SELECT fiscal_year, COUNT(*) AS n FROM market_lca WHERE pw_wage_level = 'I' GROUP BY fiscal_year ORDER BY fiscal_year"),
    ("full-time wage by state",
     "SELECT worksite_state, AVG(annual_wage) AS avg_wage, COUNT(*) AS n FROM market_lca WHERE full_time_position = 'Y' GROUP BY worksite_state ORDER BY n DESC"),
)

NON_AGGREGATE = "SELECT employer_name, job_title, annual_wage FROM market_lca LIMIT 10"


def main(db_path: str):
    db = ReadOnlyDB(db_path)
    started = time.perf_counter()
    try:
        execute_market(db, NON_AGGREGATE)
    except SqlRejected as exc:
        rejected = {"sql": NON_AGGREGATE, "rejected": True, "error": str(exc),
                    "seconds": round(time.perf_counter() - started, 6)}
    else:
        rejected = {"sql": NON_AGGREGATE, "rejected": False, "seconds": round(time.perf_counter() - started, 6)}
    rows = []
    for name, sql in QUERIES:
        t0 = time.perf_counter()
        columns, result, truncated = execute_market(db, sql)
        elapsed = round(time.perf_counter() - t0, 3)
        rows.append({
            "name": name,
            "seconds": elapsed,
            "n_rows": len(result),
            "columns": columns,
            "truncated": truncated,
            "first": list(result[0]) if result else None,
        })
        print(f"{name}: {elapsed:.3f}s rows={len(result)}")
    report = {
        "ran_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "db": str(db_path),
        "non_aggregate": rejected,
        "queries": rows,
        "total_seconds": round(sum(item["seconds"] for item in rows), 3),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"non_aggregate_rejected": rejected["rejected"], "total_seconds": report["total_seconds"]}, indent=2))
    if not rejected["rejected"]:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1])
