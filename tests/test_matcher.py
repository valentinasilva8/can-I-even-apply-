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


def test_not_found_is_never_a_guess(tiny_db):
    m = Matcher(ReadOnlyDB(tiny_db))
    for q in ("Zzqx Nonexistent", "", None):
        r = m.match(q)
        assert r["status"] == "not_found" and r["family_id"] is None
