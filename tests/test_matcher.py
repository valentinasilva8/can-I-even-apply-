"""Matcher on a tiny DB: aliases, families, "not found" (D-048)."""
from app.data.db import ReadOnlyDB
from app.data.matcher import Matcher


def test_alias_exact_and_family(tiny_db):
    m = Matcher(ReadOnlyDB(tiny_db))
    r = m.match("ACM")
    assert r["status"] == "found" and r["method"] == "alias" and r["family_name"] == "Acme"
    r = m.match("Acme Labs, LLC")
    assert r["status"] == "found" and r["family_id"] == 1 and r["method"] == "exact"
    assert [e["name"] for e in r["entities"]] == ["Acme Corp", "Acme Labs LLC"]


def test_dba_brand_is_a_second_key(tmp_path):
    from tests.conftest import lca_row, make_db
    path = make_db(
        tmp_path / "dba.db",
        [lca_row(case_number="P1", fiscal_year=2026, family_id=1, employer_name="People Center, Inc.",
                 employer_name_norm="people center", soc6="15-2051", worksite_state="CA")],
        [(1, "People Center, Inc.", 1, 1, 1, "single")],
        [("people center", "People Center, Inc. d/b/a Rippling", 1, 1, 1)],
        dba_keys=[("rippling", "Rippling", 1, 1)])
    r = Matcher(ReadOnlyDB(path)).match("Rippling")
    assert r["status"] == "found" and r["family_id"] == 1 and r["method"] == "exact"


def test_not_found_is_never_a_guess(tiny_db):
    m = Matcher(ReadOnlyDB(tiny_db))
    for q in ("Zzqx Nonexistent", "", None):
        r = m.match(q)
        assert r["status"] == "not_found" and r["family_id"] is None
