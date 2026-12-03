"""Checks on the real built DB (data/lca.db). Skipped when it is not present.

Expected counts depend on the build tag stored in the meta table, so the same tests run on the
FY2026-only smoke DB and on the 4-year DB.
"""
import re
import sqlite3

import pytest

from app.data.db import ReadOnlyDB
from app.data.history import company_history
from app.data.matcher import Matcher
from tests.conftest import REAL_DB

pytestmark = pytest.mark.skipif(not REAL_DB.exists(), reason="data/lca.db not built")

# Certified LCAs, one row per case. v1 used latest status (D-020). v2 keeps a case that was ever
# plain Certified (D-051). FY2026 matches feasibility Test 1 under both rules.
EXPECTED_ROWS = {
    "fy2026-v1": {2026: 505_314},
    "fy2023-2026-v1": {2023: 478_418, 2024: 498_272, 2025: 538_803, 2026: 505_314},
    "fy2023-2026-v2": {2023: 500_972, 2024: 514_896, 2025: 552_026, 2026: 505_314},
}
# Feasibility Test 2 names (typed name, regex one of the family's entities must match).
CASES = [
    ("Google", r"^google"), ("amazon", r"^amazon"), ("Microsoft", r"^microsoft"), ("Apple", r"^apple (inc|payments)"),
    ("Meta", r"^meta platforms"), ("Netflix", r"^netflix"), ("nvidia", r"^nvidia"), ("Salesforce", r"^salesforce"),
    ("IBM", r"^ibm"), ("Uber", r"^uber (technologies|freight)"), ("JP Morgan", r"^j\.? ?p\.? ?morgan"),
    ("Goldman Sachs", r"^goldman sachs"), ("Morgan Stanley", r"^morgan stanley"), ("Citi", r"^citi(bank|group|corp)"),
    ("Bank of America", r"^bank of america"), ("Capital One", r"^capital one"), ("Two Sigma", r"^two sigma"),
    ("The New York Times", r"new york times"), ("Spotify", r"^spotify"), ("Disney", r"disney"),
    ("Bloomberg", r"^bloomberg"), ("Warner Bros Discovery", r"^warner ?(bros|media)"), ("Deloitte", r"^deloitte"),
    ("McKinsey", r"^mckinsey"), ("Stripe", r"^stripe"), ("Databricks", r"^databricks"), ("Ramp", r"^ramp business"),
    ("Scale AI", r"^scale ai"), ("Figma", r"^figma"), ("Anthropic", r"^anthropic"),
]
ALIASES = [("BofA", r"^bank of america"), ("JPM", r"^jpmorgan"), ("NYT", r"new york times"), ("EY", r"^ernst"),
           ("Facebook", r"^meta platforms"), ("AWS", r"^amazon"), ("TCS", r"^tata consultancy"),
           ("Grainger", r"grainger"), ("PwC", r"^(pwc|pricewaterhouse)"),
           ("Peloton", r"peloton interactive"), ("Rippling", r"people center|rippling"),
           ("Washington Post", r"wp company|washington post"), ("Conde Nast", r"advance magazine")]


@pytest.fixture(scope="module")
def db():
    return ReadOnlyDB(REAL_DB)


@pytest.fixture(scope="module")
def matcher(db):
    return Matcher(db)


@pytest.fixture(scope="module")
def raw():
    con = sqlite3.connect(f"file:{REAL_DB}?mode=ro", uri=True)
    yield con
    con.close()


def test_counts_per_fiscal_year(db):
    tag = db.meta()["tag"]
    assert tag in EXPECTED_ROWS, f"unknown build tag {tag}; add its expected counts"
    _, rows, _ = db.query("SELECT fiscal_year, COUNT(*) FROM lca GROUP BY fiscal_year ORDER BY 1")
    assert dict(rows) == EXPECTED_ROWS[tag]
    assert int(db.meta()["lca_rows"]) == sum(EXPECTED_ROWS[tag].values())


def test_no_duplicate_case_numbers(raw):
    assert raw.execute("SELECT COUNT(*) - COUNT(DISTINCT case_number) FROM lca").fetchone()[0] == 0


def test_fiscal_year_matches_decision_date(raw):
    bad = raw.execute("""SELECT COUNT(*) FROM lca WHERE fiscal_year !=
        CAST(substr(decision_date, 1, 4) AS INT) + (CAST(substr(decision_date, 6, 2) AS INT) >= 10)""").fetchone()[0]
    assert bad == 0


def test_value_domains(raw):
    levels = {r[0] for r in raw.execute("SELECT DISTINCT pw_wage_level FROM lca")}
    assert levels <= {"I", "II", "III", "IV", None}
    assert raw.execute("SELECT COUNT(*) FROM lca WHERE soc6 IS NOT NULL AND soc6 NOT GLOB "
                       "'[0-9][0-9]-[0-9][0-9][0-9][0-9]'").fetchone()[0] == 0
    assert raw.execute("SELECT COUNT(*) FROM lca WHERE family_id IS NULL AND employer_name_norm != ''").fetchone()[0] == 0
    assert raw.execute("SELECT COUNT(*) FROM lca WHERE visa_class NOT IN "
                       "('H-1B','E-3 Australian','H-1B1 Chile','H-1B1 Singapore')").fetchone()[0] == 0


def _family_has(matcher, r, pattern):
    names = [e["name"] for e in matcher.family_entities(r["family_id"])] + [r["family_name"]]
    return any(re.search(pattern, n, re.I) for n in names)


@pytest.mark.parametrize("typed,pattern", CASES + ALIASES)
def test_matcher_regression(matcher, typed, pattern):
    r = matcher.match(typed)
    assert r["status"] == "found", r
    assert _family_has(matcher, r, pattern), (typed, r["family_name"], r.get("entities"))


@pytest.mark.parametrize("typed", ["Zzqx Nonexistent Corp", "Qwrtplk Analytics"])
def test_matcher_not_found(matcher, typed):
    assert matcher.match(typed)["status"] == "not_found"


@pytest.mark.parametrize("typed,soc,state", [("Grainger", ["15-2051"], "IL"), ("Deloitte", ["15-1252"], "NY"),
                                             ("Palantir", None, None), ("Airbnb", ["15-1252"], "CA")])
def test_history_matches_independent_count(db, matcher, raw, typed, soc, state):
    """The fixed SQL in history.py must agree with a plain Python count over the raw rows."""
    fid = matcher.match(typed)["family_id"]
    h = company_history(db, fid, soc, state)
    rows = raw.execute("SELECT soc6, worksite_state, pw_wage_level, new_employment, total_worker_positions "
                       "FROM lca WHERE family_id = ? AND visa_class = 'H-1B'", (fid,)).fetchall()

    def count(pred):
        sel = [r for r in rows if pred(r)]
        return {"filings": len(sel), "worker_positions": sum(r[4] or 0 for r in sel),
                "level_i": sum(r[2] == "I" for r in sel), "new_employment": sum((r[3] or 0) > 0 for r in sel)}

    def pick(t):
        return {k: t[k] for k in ("filings", "worker_positions", "level_i", "new_employment")}

    assert pick(h["all_roles"]["totals"]) == count(lambda r: True)
    if soc:
        assert pick(h["same_role"]["totals"]) == count(lambda r: r[0] in soc)
        assert pick(h["same_role_same_state"]["totals"]) == count(lambda r: r[0] in soc and r[1] == state)


def test_new_aliases_land_on_the_named_employer(matcher, raw):
    """D-060 aliases must hit the brand, not a look-alike whose name normalizes to the alias."""
    if raw.execute("SELECT value FROM meta WHERE key='tag'").fetchone()[0] != "fy2023-2026-v2":
        pytest.skip("these aliases are in the v2 build")
    expect = {"Peloton": "peloton interactive", "Rippling": "people center",
              "Washington Post": "wp company", "Conde Nast": "advance magazine"}
    for typed, needle in expect.items():
        r = matcher.match(typed)
        assert r["status"] == "found" and r["method"] == "alias", r
        assert needle in r["family_name"].lower(), (typed, r["family_name"])


def test_review_splits_stay_apart(raw):
    """Kingston, Vanderbilt University Medical Center, and Moelis Asset Management stay separate."""
    if raw.execute("SELECT value FROM meta WHERE key='tag'").fetchone()[0] != "fy2023-2026-v2":
        pytest.skip("splits are part of the v2 build")

    def fid(norm):
        row = raw.execute("SELECT family_id FROM employers WHERE employer_name_norm = ?", (norm,)).fetchone()
        assert row is not None and row[0] is not None, norm
        return row[0]

    # "KINGSTON TECHNOLOGIES INC" normalizes to "kingston" (technologies is stripped).
    kingston = fid("kingston")
    for other in ("kingston infrastructure partners", "kingston alliance", "kingston petroleum", "kingston brass"):
        assert fid(other) != kingston, other
    assert fid("vanderbilt university") != fid("vanderbilt university medical center")
    assert fid("vanderbilt university of medical center") == fid("vanderbilt university medical center")
    assert fid("moelis") != fid("moelis asset management")


def test_grainger_golden_numbers(db, matcher):
    """Grainger is a sample button (authorized_to_work_only). Pinned numbers per build tag."""
    golden = {"fy2023-2026-v1": {"filings": 343, "level_i": 9, "new_employment": 62},
              "fy2026-v1": {"filings": 86, "level_i": 0, "new_employment": 19},
              "fy2023-2026-v2": {"filings": 368, "level_i": 10, "new_employment": 67}}
    r = matcher.match("Grainger")
    assert r["family_name"] == "Grainger"
    t = company_history(db, r["family_id"])["all_roles"]["totals"]
    assert {k: t[k] for k in golden[db.meta()["tag"]]} == golden[db.meta()["tag"]]
