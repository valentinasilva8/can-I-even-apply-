"""Fixed history queries and the history strength label (D-008, D-018, D-032, D-049)."""
from app.data import history as H
from app.data.db import ReadOnlyDB


def test_all_roles_counts_h1b_only(tiny_db):
    h = H.company_history(ReadOnlyDB(tiny_db), 1, years=[2025, 2026])
    t = h["all_roles"]["totals"]
    assert t == {"filings": 15, "worker_positions": 27, "level_i": 12, "new_employment": 12,
                 "level_i_new_employment": 12, "not_new_employment": 3}
    assert [s["filings"] for s in h["all_roles"]["by_year"]] == [3, 12]


def test_role_and_state_slices(tiny_db):
    h = H.company_history(ReadOnlyDB(tiny_db), 1, role_soc6=["15-2051"], state="NY", years=[2025, 2026])
    assert h["same_role"]["totals"]["filings"] == 12
    assert h["same_role_same_state"]["totals"]["filings"] == 12
    assert h["same_state"]["totals"]["filings"] == 12
    h = H.company_history(ReadOnlyDB(tiny_db), 1, role_soc6=["15-2051", "15-1252"], state="CA", years=[2025, 2026])
    assert h["same_role"]["totals"]["filings"] == 15
    assert h["same_role_same_state"]["totals"]["filings"] == 3
    assert h["same_role_same_state"]["totals"]["level_i"] == 0


def test_years_without_filings_are_zero(tiny_db):
    h = H.company_history(ReadOnlyDB(tiny_db), 2, years=[2024, 2025, 2026])
    assert [s["filings"] for s in h["all_roles"]["by_year"]] == [0, 0, 2]


def test_strength_labels(tiny_db):
    db = ReadOnlyDB(tiny_db)
    assert H.company_history(db, 1, years=[2025, 2026])["strength"] == H.STRONG
    assert H.company_history(db, 1, role_soc6=["15-1252"], years=[2025, 2026])["strength"] == H.SOME
    assert H.company_history(db, 2, years=[2025, 2026])["strength"] == H.WEAK
    nf = H.company_history(db, None, years=[2025, 2026])
    assert nf["strength"] == H.WEAK and nf["found"] is False and nf["strength_scope"] == "not found"


def test_strength_thresholds_at_the_edges():
    def slice_(l1, l1_new, total, year=2026):
        return {"by_year": [{"fiscal_year": year, "level_i": l1, "level_i_new_employment": l1_new}],
                "totals": {"filings": total}}
    yrs = [2023, 2024, 2025, 2026]
    assert H.strength(slice_(10, 5, 10), yrs)[0] == H.STRONG
    assert H.strength(slice_(9, 9, 50), yrs)[0] == H.SOME
    assert H.strength(slice_(10, 4, 50), yrs)[0] == H.SOME
    assert H.strength(slice_(50, 50, 50, year=2024), yrs)[0] == H.SOME, "old Level I filings are not recent"
    assert H.strength(slice_(0, 0, 3), yrs)[0] == H.SOME
    assert H.strength(slice_(0, 0, 2), yrs)[0] == H.WEAK


def test_wording_constants():
    assert "OPT and CPT" in H.NO_RECORD_NOTE and "does not mean" in H.NO_RECORD_NOTE
    assert H.ENTRY_LEVEL_LABEL == "entry-level wage tier (Level I)"
    assert "new grad" not in H.NO_RECORD_NOTE.lower()


def test_sql_is_fixed_text():
    for sql in (H.SQL_ALL, H.SQL_STATE, H._sql_role(3, True)):
        assert "visa_class = 'H-1B'" in sql and sql.lstrip().upper().startswith("SELECT")
        assert "employer_fein" not in sql
