"""End-to-end build on a synthetic staging DB: ever-certified dedup, FEIN dropped (D-051, D-019)."""
import json
import sqlite3

import pytest

from app.data.namenorm import normalize
from offline import build_db as B


def stage_rows():
    def row(case, status, date, order, name="Acme Corp", fein="12-3456789", level="I", visa="H-1B"):
        fy = int(date[:4]) + (int(date[5:7]) >= 10)
        q = order % 10
        return {"case_number": case, "case_status": status, "decision_date": date, "fiscal_year": fy,
                "visa_class": visa, "employer_name": name, "employer_name_norm": normalize(name),
                "employer_fein": fein, "pw_wage_level": level, "soc_code": "15-2051.00", "soc6": "15-2051",
                "worksite_state": "NY", "new_employment": 1, "total_worker_positions": 1,
                "source_quarter": f"FY{order // 10}_Q{q}", "source_order": order}
    return [
        # FY2023 Q2 file repeats Q1 (cumulative): counted once.
        row("C1", "Certified", "2022-11-01", 20231), row("C1", "Certified", "2022-11-01", 20232),
        # Certified, later withdrawn: the Certified row is kept (D-051).
        row("C2", "Certified", "2023-05-01", 20233), row("C2", "Certified - Withdrawn", "2024-01-10", 20242),
        # Denied then certified later: kept.
        row("C3", "Denied", "2024-02-01", 20242), row("C3", "Certified", "2024-06-01", 20243),
        row("C4", "Withdrawn", "2025-01-01", 20252),
        row("C5", "Certified", "2025-03-01", 20252, visa="E-3 Australian"),
        row("C6", "Certified", "2026-01-15", 20262, name="Beta Corp", fein=None, level=None),
        # d/b/a brand is a second key; the legal name stays the family key (D-060).
        row("C7", "Certified", "2025-06-01", 20253, name="Gamma LLC d/b/a Gamma Brand", fein="98-7654321"),
        # The whole name is a d/b/a phrase, so it still gets a family.
        row("C8", "Certified", "2025-06-02", 20253, name="DBA Media LLC", fein="11-1111111"),
    ]


@pytest.fixture
def built(tmp_path, monkeypatch):
    staging = tmp_path / "staging.db"
    con = sqlite3.connect(staging)
    con.execute(f"CREATE TABLE raw ({', '.join(B.STAGE_COLS)})")
    con.execute("CREATE TABLE staged_files (file TEXT PRIMARY KEY, rows INTEGER, absent_columns TEXT, "
                "renamed TEXT, seconds REAL)")
    for r in stage_rows():
        con.execute(f"INSERT INTO raw VALUES ({','.join('?' * len(B.STAGE_COLS))})",
                    [r.get(c) for c in B.STAGE_COLS])
    for y in (2023, 2024, 2025, 2026):
        for q in (1, 2, 3, 4):
            con.execute("INSERT INTO staged_files VALUES (?,?,?,?,?)", (f"LCA_FY{y}_Q{q}.xlsx", 0, "[]", "[]", 0))
    con.commit()
    con.close()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "family_overrides.yaml").write_text("families: []\nkeep_separate: []\n")
    (tmp_path / "data" / "aliases.yaml").write_text("aliases:\n  acme co: Acme Corp\n")
    monkeypatch.setattr(B, "STAGING", str(staging))
    monkeypatch.setattr(B, "BUILD", str(tmp_path))
    monkeypatch.setattr(B, "ROOT", str(tmp_path))
    path = B.build([2023, 2024, 2025, 2026], "t")
    return sqlite3.connect(path), json.loads((tmp_path / "results" / "build_t.json").read_text())


def test_dedup_and_certified_only(built):
    con, report = built
    cases = sorted(r[0] for r in con.execute("SELECT case_number FROM lca"))
    assert cases == ["C1", "C2", "C3", "C5", "C6", "C7", "C8"]
    assert report["duplicate_case_numbers"] == 0
    assert report["certified_somewhere_but_latest_not_certified"] == 1
    assert report["rows_all_statuses"] == 11 and report["distinct_cases_all_statuses"] == 8


def test_latest_row_is_kept(built):
    con, _ = built
    assert con.execute("SELECT source_quarter, fiscal_year FROM lca WHERE case_number='C1'").fetchone() == ("FY2023_Q2", 2023)
    assert con.execute("SELECT source_quarter, fiscal_year FROM lca WHERE case_number='C2'").fetchone() == ("FY2023_Q3", 2023)
    assert con.execute("SELECT fiscal_year FROM lca WHERE case_number='C3'").fetchone() == (2024,)


def test_all_visa_classes_stored(built):
    con, _ = built
    assert con.execute("SELECT visa_class FROM lca WHERE case_number='C5'").fetchone() == ("E-3 Australian",)


def test_no_fein_anywhere_and_tables_present(built):
    con, _ = built
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"lca", "employers", "families", "aliases", "meta"} <= tables
    for t in tables:
        assert not any("fein" in r[1] for r in con.execute(f"PRAGMA table_info({t})"))


def test_families_and_aliases_written(built):
    con, _ = built
    assert con.execute("SELECT COUNT(*) FROM lca WHERE family_id IS NULL").fetchone()[0] == 0
    fid = con.execute("SELECT family_id FROM employers WHERE employer_name_norm='acme'").fetchone()[0]
    assert con.execute("SELECT family_id FROM aliases WHERE alias_norm='acme'").fetchone() == (fid,)
    assert dict(con.execute("SELECT key, value FROM meta"))["lca_rows"] == "7"


def test_dba_keys_and_dba_only_names(built):
    con, report = built
    assert con.execute("SELECT employer_name_norm FROM lca WHERE case_number='C7'").fetchone() == ("gamma",)
    gamma = con.execute("SELECT family_id FROM employers WHERE employer_name_norm='gamma'").fetchone()[0]
    assert con.execute("SELECT family_id, dba_text FROM dba_keys WHERE dba_norm='gamma brand'").fetchone() == (gamma, "Gamma Brand")
    media = con.execute("SELECT employer_name_norm, family_id FROM lca WHERE case_number='C8'").fetchone()
    assert media[0] == "media" and media[1] is not None
    assert report["dba_only_names_assigned"] == 1
    assert report["dba_keys"] == 1
