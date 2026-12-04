"""Offline build of the shipped LCA database (Phase 1). Never run by the deployed app.

Usage:
  bash offline/download_lca.sh 2023 2024 2025 2026        # once, into raw/
  python3 offline/build_db.py --years 2026 --tag fy2026-v1
  python3 offline/build_db.py --years 2023 2024 2025 2026 --tag fy2023-2026-v2
  python3 offline/package_db.py data/build/lca-fy2023-2026-v2.db

Two stages:
  1. stage: every row of every file (all statuses) goes into data/build/staging.db with derived columns.
     A file already staged is skipped, so later builds for other year sets are fast.
  2. build: one row per case number, from the latest file in which the case was plain Certified (D-051),
     form company families (FEIN is used here and then dropped), resolve aliases and d/b/a keys,
     write data/build/lca-<tag>.db and results/build_<tag>.json.
Rules: D-020 (harmonization, except the latest-status part, which D-051 replaces), D-018 (all visa
classes stored), D-019 (no FEIN shipped), D-029 (slim columns), D-060 (aliases and d/b/a keys).
"""
import argparse
import datetime as dt
import json
import os
import sqlite3
import sys
import time
from collections import defaultdict

from python_calamine import CalamineWorkbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.data.namenorm import dba_parts, normalize  # noqa: E402
from offline import families as fam  # noqa: E402
from offline import lca_rules as R  # noqa: E402

RAW = os.path.join(ROOT, "raw")
BUILD = os.path.join(ROOT, "data", "build")
STAGING = os.path.join(BUILD, "staging.db")

STAGE_COLS = [
    "case_number", "case_status", "decision_date", "fiscal_year", "visa_class", "job_title", "soc_code", "soc6",
    "soc_title", "full_time_position", "total_worker_positions", "new_employment", "change_employer",
    "employer_name", "employer_name_norm", "employer_state", "employer_fein", "naics_code", "worksite_city",
    "worksite_state", "annual_wage", "wage_unit_of_pay", "pw_wage_level", "source_quarter", "source_order",
]

# Shipped columns (D-029 slim set plus soc6 and family_id). employer_fein is deliberately absent.
SHIP_COLS = [
    ("case_number", "TEXT"), ("decision_date", "TEXT"), ("fiscal_year", "INTEGER"), ("source_quarter", "TEXT"),
    ("visa_class", "TEXT"), ("job_title", "TEXT"), ("soc_code", "TEXT"), ("soc6", "TEXT"), ("soc_title", "TEXT"),
    ("full_time_position", "TEXT"), ("total_worker_positions", "INTEGER"), ("new_employment", "INTEGER"),
    ("change_employer", "INTEGER"), ("employer_name", "TEXT"), ("employer_name_norm", "TEXT"),
    ("family_id", "INTEGER"), ("employer_state", "TEXT"), ("worksite_city", "TEXT"), ("worksite_state", "TEXT"),
    ("annual_wage", "REAL"), ("wage_unit_of_pay", "TEXT"), ("pw_wage_level", "TEXT"), ("naics_code", "TEXT"),
]
INTEGER_COLS = {"total_worker_positions", "new_employment", "change_employer"}


def stage_row(rec, fy_label, q, order):
    """One harmonized source row (dict keyed by READ_COLUMNS) -> staging tuple in STAGE_COLS order."""
    as_int = {c: (int(rec[c.upper()]) if rec[c.upper()] is not None else None) for c in INTEGER_COLS}
    return (
        rec["CASE_NUMBER"], rec["CASE_STATUS"], rec["DECISION_DATE"], R.fiscal_year(rec["DECISION_DATE"]),
        rec["VISA_CLASS"], rec["JOB_TITLE"], rec["SOC_CODE"], R.soc6(rec["SOC_CODE"]), rec["SOC_TITLE"],
        rec["FULL_TIME_POSITION"], as_int["total_worker_positions"], as_int["new_employment"],
        as_int["change_employer"], rec["EMPLOYER_NAME"], normalize(rec["EMPLOYER_NAME"]), rec["EMPLOYER_STATE"],
        rec["EMPLOYER_FEIN"], rec["NAICS_CODE"], rec["WORKSITE_CITY"], rec["WORKSITE_STATE"],
        R.annual_wage(rec["WAGE_RATE_OF_PAY_FROM"], rec["WAGE_UNIT_OF_PAY"]), rec["WAGE_UNIT_OF_PAY"],
        R.wage_level(rec["PW_WAGE_LEVEL"]), f"FY{fy_label}_Q{q}", order,
    )


def stage(years):
    os.makedirs(BUILD, exist_ok=True)
    con = sqlite3.connect(STAGING)
    con.execute(f"CREATE TABLE IF NOT EXISTS raw ({', '.join(STAGE_COLS)})")
    con.execute("CREATE TABLE IF NOT EXISTS staged_files (file TEXT PRIMARY KEY, rows INTEGER, "
                "absent_columns TEXT, renamed TEXT, seconds REAL)")
    done = {r[0] for r in con.execute("SELECT file FROM staged_files")}
    for fy in years:
        for q in (1, 2, 3, 4):
            f = f"LCA_FY{fy}_Q{q}.xlsx"
            if f in done:
                continue
            path = os.path.join(RAW, f)
            if not os.path.exists(path):
                raise SystemExit(f"missing {path}; run offline/download_lca.sh {fy}")
            t = time.time()
            it = CalamineWorkbook.from_path(path).get_sheet_by_index(0).iter_rows()
            original = [str(h).strip() for h in next(it)]
            header = R.harmonize_header(original)
            idx = R.column_index(header)
            order = R.source_order(f)
            batch, n = [], 0
            for r in it:
                rec = {c: (R.cell(r[i], c) if i is not None else None) for c, i in idx.items()}
                if not rec["CASE_NUMBER"]:
                    continue
                batch.append(stage_row(rec, fy, q, order))
                n += 1
                if len(batch) >= 50_000:
                    con.executemany(f"INSERT INTO raw VALUES ({','.join('?' * len(STAGE_COLS))})", batch)
                    batch = []
            con.executemany(f"INSERT INTO raw VALUES ({','.join('?' * len(STAGE_COLS))})", batch)
            renamed = [h for h in original if h in R.RENAMES]
            absent = [c for c, i in idx.items() if i is None]
            con.execute("INSERT INTO staged_files VALUES (?,?,?,?,?)",
                        (f, n, json.dumps(absent), json.dumps(renamed), round(time.time() - t, 1)))
            con.commit()
            print(f"staged {f}: {n} rows, absent {absent}, renamed {renamed}, {time.time() - t:.0f}s", flush=True)
    con.execute("CREATE INDEX IF NOT EXISTS idx_raw_case ON raw(case_number, source_order)")
    con.commit()
    con.close()


def build(years, tag):
    out_path = os.path.join(BUILD, f"lca-{tag}.db")
    if os.path.exists(out_path):
        os.remove(out_path)
    orders = [y * 10 + q for y in years for q in (1, 2, 3, 4)]
    con = sqlite3.connect(out_path)
    con.execute(f"ATTACH DATABASE '{STAGING}' AS s")
    report = {"tag": tag, "years": years, "built_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    report["staged_files"] = [dict(zip(("file", "rows", "absent_columns", "renamed"), r)) for r in con.execute(
        "SELECT file, rows, absent_columns, renamed FROM s.staged_files ORDER BY file")
        if R.source_order(r[0]) in orders]
    inlist = ",".join(map(str, orders))
    report["rows_all_statuses"] = con.execute(f"SELECT COUNT(*) FROM s.raw WHERE source_order IN ({inlist})").fetchone()[0]

    # Diagnostic only: what "latest status wins" (D-020) would have kept. The shipped rows use D-051.
    con.execute(f"""CREATE TEMP TABLE latest AS
        SELECT case_number, case_status FROM (
          SELECT r.case_number, r.case_status,
                 ROW_NUMBER() OVER (PARTITION BY case_number ORDER BY source_order DESC, rowid DESC) AS rn
          FROM s.raw r WHERE source_order IN ({inlist}))
        WHERE rn = 1""")
    report["distinct_cases_all_statuses"] = con.execute("SELECT COUNT(*) FROM temp.latest").fetchone()[0]
    report["latest_status_counts"] = dict(con.execute(
        "SELECT case_status, COUNT(*) FROM temp.latest GROUP BY case_status").fetchall())

    # D-051: one row per case, from the latest file in which it was plain Certified. A later
    # "Certified - Withdrawn" does not drop it. Ties inside one file keep the later row.
    con.execute(f"""CREATE TEMP TABLE cert AS
        SELECT * FROM (
          SELECT r.*, ROW_NUMBER() OVER (
                   PARTITION BY case_number ORDER BY source_order DESC, rowid DESC) AS rn
          FROM s.raw r
          WHERE source_order IN ({inlist}) AND case_status = 'Certified')
        WHERE rn = 1""")
    # Count against the indexed staging table. Scanning temp.cert once per case is far too slow.
    report["certified_somewhere_but_latest_not_certified"] = con.execute(f"""
        SELECT COUNT(*) FROM temp.latest l WHERE l.case_status != 'Certified' AND EXISTS (
          SELECT 1 FROM s.raw r WHERE r.case_number = l.case_number AND r.case_status = 'Certified'
          AND r.source_order IN ({inlist}))""").fetchone()[0]
    con.execute("DROP TABLE temp.latest")
    con.execute("CREATE INDEX idx_cert_norm ON cert(employer_name_norm)")
    # A name that is only a d/b/a phrase normalizes to empty and would ship with no family (D-060).
    report["dba_only_names_assigned"] = _assign_dba_only_norms(con)

    # Company families. FEIN is read here only.
    latest_year = con.execute("SELECT MAX(fiscal_year) FROM temp.cert").fetchone()[0]
    report["name_latest_fiscal_year"] = latest_year
    ents = con.execute("""
        SELECT employer_name_norm, COUNT(*), SUM(visa_class = 'H-1B'), SUM(fiscal_year = ?)
        FROM temp.cert WHERE employer_name_norm != '' GROUP BY employer_name_norm""", (latest_year,)).fetchall()
    display = {}
    for norm, raw_name, n in con.execute("""
            SELECT employer_name_norm, employer_name, COUNT(*) AS n FROM temp.cert
            WHERE employer_name_norm != '' GROUP BY employer_name_norm, employer_name
            ORDER BY employer_name_norm, n DESC, employer_name"""):
        display.setdefault(norm, raw_name)
    feins = {}
    for norm, fein, n in con.execute("""SELECT employer_name_norm, employer_fein, COUNT(*) FROM temp.cert
                                        WHERE employer_fein IS NOT NULL AND employer_name_norm != ''
                                        GROUP BY employer_name_norm, employer_fein"""):
        feins.setdefault(norm, {})[fein] = n
    naics_counts = defaultdict(lambda: defaultdict(int))
    for norm, code, n in con.execute("""
            SELECT employer_name_norm, naics_code, COUNT(*) FROM temp.cert
            WHERE employer_name_norm != '' AND naics_code IS NOT NULL AND naics_code != ''
            GROUP BY 1, 2"""):
        n2 = R.naics2(code)
        if n2:
            naics_counts[norm][n2] += n
    dba_by_brand = {}
    for raw_name, norm, h1b in con.execute("""
            SELECT employer_name, employer_name_norm, SUM(visa_class = 'H-1B') FROM temp.cert
            WHERE employer_name_norm != '' GROUP BY employer_name, employer_name_norm"""):
        brand, brand_text = dba_parts(raw_name)
        if not brand or brand == norm:
            continue
        slot = dba_by_brand.setdefault(brand, {"display": brand_text, "sources": defaultdict(int)})
        slot["sources"][norm] += h1b or 0
    entities = [fam.Entity(norm, display[norm], n, h1b or 0, feins.get(norm, {}),
                           _modal_naics(naics_counts.get(norm)), latest or 0)
                for norm, n, h1b, latest in ents]
    del feins
    overrides = fam.load_yaml(os.path.join(ROOT, "data", "family_overrides.yaml"))
    aliases_cfg = fam.load_yaml(os.path.join(ROOT, "data", "aliases.yaml"))
    result = fam.build_families(entities, overrides)
    alias_rows = fam.resolve_aliases(aliases_cfg, result)
    dba_rows, dba_collisions = _dba_key_rows(dba_by_brand, result, alias_rows)
    report["families"] = result.stats
    report["aliases"] = len(alias_rows)
    report["dba_keys"] = len(dba_rows)
    report["dba_key_family_collisions"] = dba_collisions

    con.execute(f"CREATE TABLE lca ({', '.join(f'{c} {t}' for c, t in SHIP_COLS)})")
    con.execute("CREATE TEMP TABLE fam_map (employer_name_norm TEXT PRIMARY KEY, family_id INTEGER)")
    con.executemany("INSERT INTO temp.fam_map VALUES (?,?)", result.family_of.items())
    cols = [c for c, _ in SHIP_COLS]
    select = ", ".join("f.family_id" if c == "family_id" else f"c.{c}" for c in cols)
    con.execute(f"""INSERT INTO lca ({', '.join(cols)})
        SELECT {select} FROM temp.cert c LEFT JOIN temp.fam_map f USING (employer_name_norm)
        ORDER BY c.fiscal_year, c.case_number""")
    con.execute("DROP TABLE temp.cert")

    con.execute("""CREATE TABLE families (family_id INTEGER PRIMARY KEY, family_name TEXT NOT NULL,
                   n_entities INTEGER, n_filings INTEGER, n_h1b INTEGER, how TEXT)""")
    con.executemany("INSERT INTO families VALUES (?,?,?,?,?,?)", result.family_rows())
    con.execute("""CREATE TABLE employers (employer_name_norm TEXT PRIMARY KEY, employer_name TEXT,
                   family_id INTEGER, n_filings INTEGER, n_h1b INTEGER)""")
    con.executemany("INSERT INTO employers VALUES (?,?,?,?,?)",
                    [(e.norm, e.display, result.family_of[e.norm], e.filings, e.h1b)
                     for e in sorted(entities, key=lambda e: e.norm)])
    con.execute("CREATE TABLE aliases (alias_norm TEXT PRIMARY KEY, alias_text TEXT, family_id INTEGER)")
    con.executemany("INSERT INTO aliases VALUES (?,?,?)", alias_rows)
    # Second matcher key for the brand after d/b/a or dba (D-060). Not an employer row, so family
    # member lists stay the legal names. A real employer norm or an explicit alias wins instead.
    con.execute("""CREATE TABLE dba_keys (dba_norm TEXT PRIMARY KEY, dba_text TEXT,
                   family_id INTEGER, n_h1b INTEGER)""")
    con.executemany("INSERT INTO dba_keys VALUES (?,?,?,?)", dba_rows)

    by_year = con.execute("""SELECT fiscal_year, COUNT(*), SUM(pw_wage_level = 'I'), SUM(new_employment > 0),
                             SUM(visa_class = 'H-1B') FROM lca GROUP BY fiscal_year ORDER BY fiscal_year""").fetchall()
    report["by_fiscal_year"] = [dict(zip(("fiscal_year", "certified", "level_I", "new_employment_gt0", "h1b"), r))
                                for r in by_year]
    report["lca_rows"] = sum(r[1] for r in by_year)
    report["duplicate_case_numbers"] = con.execute(
        "SELECT COUNT(*) - COUNT(DISTINCT case_number) FROM lca").fetchone()[0]
    report["rows_without_family"] = con.execute("SELECT COUNT(*) FROM lca WHERE family_id IS NULL").fetchone()[0]

    con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    meta = {"tag": tag, "years": json.dumps(years), "lca_rows": str(report["lca_rows"]),
            "built_at_utc": report["built_at_utc"], "sqlite_version": sqlite3.sqlite_version,
            "latest_fiscal_year": str(max(r[0] for r in by_year if r[0]))}
    con.executemany("INSERT INTO meta VALUES (?,?)", sorted(meta.items()))

    for name, expr in [("idx_lca_family_fy", "lca(family_id, fiscal_year)"),
                       ("idx_lca_soc6_state_fy", "lca(soc6, worksite_state, fiscal_year)"),
                       ("idx_lca_norm", "lca(employer_name_norm)"),
                       ("idx_lca_fy", "lca(fiscal_year)"),
                       ("idx_emp_family", "employers(family_id)")]:
        con.execute(f"CREATE INDEX {name} ON {expr}")
    con.commit()
    con.execute("DETACH DATABASE s")
    con.execute("PRAGMA journal_mode=DELETE")
    con.execute("VACUUM")
    con.execute("ANALYZE")
    con.commit()
    cols_shipped = [r[1] for r in con.execute("PRAGMA table_info(lca)")]
    assert "employer_fein" not in cols_shipped, "FEIN must never be shipped (D-019)"
    con.close()
    report["db_file"] = os.path.relpath(out_path, ROOT)
    report["db_bytes"] = os.path.getsize(out_path)
    report["top_families"] = result.top_families(60)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", f"build_{tag}.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k not in ("top_families", "staged_files")}, indent=2))
    return out_path


def _modal_naics(counts):
    if not counts:
        return None
    return max(counts, key=lambda k: (counts[k], k))


def _assign_dba_only_norms(con):
    """Give a family key to names whose whole text is a d/b/a phrase (normalize() is empty)."""
    rows = con.execute("""SELECT DISTINCT employer_name FROM temp.cert
                          WHERE employer_name_norm IS NULL OR employer_name_norm = ''""").fetchall()
    updates = []
    for (name,) in rows:
        brand, _text = dba_parts(name)
        if brand:
            updates.append((brand, name))
    con.executemany("""UPDATE temp.cert SET employer_name_norm = ?
                       WHERE employer_name = ? AND (employer_name_norm IS NULL OR employer_name_norm = '')""",
                    updates)
    return len(updates)


def _dba_key_rows(dba_by_brand, result, alias_rows):
    """One matcher key per d/b/a brand. Shared by several families: the family with more H-1B filings."""
    taken = set(result.family_of) | {a for a, _, _ in alias_rows}
    rows, collisions = [], 0
    for brand, info in sorted(dba_by_brand.items()):
        if brand in taken:
            continue
        by_fid = defaultdict(int)
        for source, h1b in info["sources"].items():
            fid = result.family_of.get(source)
            if fid is not None:
                by_fid[fid] += h1b
        if not by_fid:
            continue
        if len(by_fid) > 1:
            collisions += 1
        fid = max(by_fid, key=lambda f: (by_fid[f], -f))
        rows.append((brand, info["display"], fid, by_fid[fid]))
    return rows, collisions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, nargs="+", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--skip-stage", action="store_true")
    a = ap.parse_args()
    t = time.time()
    if not a.skip_stage:
        stage(a.years)
    build(sorted(a.years), a.tag)
    print(f"done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
