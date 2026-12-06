"""Similar employers: same role family and state, stronger Level I history."""
import json

from app.config import ROOT
from app.data.alternatives import ALTERNATIVE_VERDICTS, alternatives_for_verdict, scope_note, similar_employers
from app.data.db import ReadOnlyDB
from app.data.states import alternatives_state, extract_state
from app.notes import ALTERNATIVES_NOTE, LOTTERY_NOTE, NO_RECORD_NOTE
from app.pipeline.verdict import CLOSED, NOT_MENTIONED, OPEN, OPEN_RISK, UNCLEAR
from tests.conftest import lca_row, make_db


def _row(case, fid, name, year, soc, state, level, new=1, visa="H-1B"):
    return lca_row(
        case_number=case, fiscal_year=year, family_id=fid, employer_name=name,
        employer_name_norm=name.lower(), soc6=soc, worksite_state=state,
        pw_wage_level=level, new_employment=new, visa_class=visa,
    )


def build(tmp_path):
    rows = []
    for i in range(4):
        rows.append(_row(f"C-{i}", 1, "Current Co", 2026, "15-2051", "NY", "I"))
    for i in range(12):
        rows.append(_row(f"S-{i}", 2, "Stronger Co", 2026, "15-2051", "NY", "I"))
    for i in range(8):
        rows.append(_row(f"M-{i}", 3, "Middle Co", 2026, "15-2051", "NY", "I"))
    rows.append(_row("M-II", 3, "Middle Co", 2026, "15-2051", "NY", "II", new=0))
    for i in range(2):
        rows.append(_row(f"T-{i}", 4, "Tiny Co", 2026, "15-2051", "NY", "I"))
    for i in range(20):
        rows.append(_row(f"X-{i}", 5, "Texas Co", 2026, "15-2051", "TX", "I"))
    for i in range(20):
        rows.append(_row(f"O-{i}", 6, "Other Role", 2026, "15-1252", "NY", "I"))
    for i in range(30):
        rows.append(_row(f"OLD-{i}", 7, "Old Co", 2024, "15-2051", "NY", "I"))
    for i in range(20):
        rows.append(_row(f"E-{i}", 8, "E3 Co", 2026, "15-2051", "NY", "I", visa="E-3 Australian"))
    families = [
        (1, "Current Co", 1, 4, 4, "single"),
        (2, "Stronger Co", 1, 12, 12, "single"),
        (3, "Middle Co", 1, 9, 9, "single"),
        (4, "Tiny Co", 1, 2, 2, "single"),
        (5, "Texas Co", 1, 20, 20, "single"),
        (6, "Other Role", 1, 20, 20, "single"),
        (7, "Old Co", 1, 30, 30, "single"),
        (8, "E3 Co", 1, 20, 0, "single"),
    ]
    employers = [(name.lower(), name, fid, n, n) for fid, name, _e, n, _h, _how in families]
    return make_db(tmp_path / "alt.db", rows, families, employers, with_fein=True)


def test_ranks_stronger_level_i_in_the_same_role_and_state(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    result = similar_employers(
        db, family_id=1, role_soc6=["15-2051"], state="ny", years=[2024, 2025, 2026],
    )
    assert result["shown"] is True
    assert result["scope"] == "state"
    assert result["years"] == [2025, 2026]
    assert result["state"] == "NY"
    assert result["note"].startswith("These are in New York. ")
    assert ALTERNATIVES_NOTE in result["note"]
    assert result["note"].endswith(NO_RECORD_NOTE)
    names = [row["employer_name"] for row in result["employers"]]
    assert names == ["Stronger Co", "Middle Co"]
    assert result["employers"][0]["level_i_filings"] == 12
    assert result["employers"][0]["new_employment_filings"] == 12
    assert result["employers"][0]["lottery_note"] == LOTTERY_NOTE
    assert result["employers"][1]["level_i_filings"] == 8
    assert result["employers"][1]["new_employment_filings"] == 8
    assert result["current"]["employer_name"] == "Current Co"
    assert result["current"]["level_i_filings"] == 4
    assert result["current"]["lottery_note"] == LOTTERY_NOTE
    chart_rows = result["chart"]["spec"]["data"]["values"]
    assert [row["employer"] for row in chart_rows] == ["Stronger Co", "Middle Co"]
    assert [row["level_i_filings"] for row in chart_rows] == [12, 8]
    assert result["chart"]["spec"]["description"] == LOTTERY_NOTE
    assert "Level I" in result["chart"]["spec"]["title"] and "FY2025" in result["chart"]["spec"]["title"]
    blob = json.dumps(result)
    assert "employer_fein" not in blob
    assert "12-3456789" not in blob


def test_unknown_employer_still_lists_stronger_filers(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    result = similar_employers(db, family_id=None, role_soc6=["15-2051"], state="NY", years=[2026])
    assert result["current"] is None
    assert result["employers"][0]["employer_name"] == "Stronger Co"
    assert "Tiny Co" not in [row["employer_name"] for row in result["employers"]]


def test_no_stronger_employer_in_state_widens_nationwide(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    result = similar_employers(db, family_id=2, role_soc6=["15-2051"], state="NY", years=[2026])
    assert result["shown"] is True
    assert result["scope"] == "nationwide"
    assert [row["employer_name"] for row in result["employers"]] == ["Texas Co"]
    assert result["employers"][0]["state"] == "TX"
    assert result["note"].startswith("No similar employers in New York, so these are nationwide.")
    assert "nationwide" in result["note"]
    assert result["current"]["employer_name"] == "Stronger Co"
    assert result["current"]["level_i_filings"] == 12


def test_neighbor_scope_stops_before_nationwide(tmp_path):
    rows = []
    for i in range(4):
        rows.append(_row(f"C-{i}", 1, "Current Co", 2026, "15-2051", "NY", "I"))
    for i in range(10):
        rows.append(_row(f"N-{i}", 2, "Neighbor Co", 2026, "15-2051", "NJ", "I"))
    for i in range(20):
        rows.append(_row(f"T-{i}", 3, "Texas Co", 2026, "15-2051", "TX", "I"))
    families = [
        (1, "Current Co", 1, 4, 4, "single"),
        (2, "Neighbor Co", 1, 10, 10, "single"),
        (3, "Texas Co", 1, 20, 20, "single"),
    ]
    employers = [(name.lower(), name, fid, n, n) for fid, name, _e, n, _h, _how in families]
    db = ReadOnlyDB(make_db(tmp_path / "near.db", rows, families, employers))
    result = similar_employers(db, family_id=1, role_soc6=["15-2051"], state="NY", years=[2026])
    assert result["scope"] == "neighbors"
    assert [row["employer_name"] for row in result["employers"]] == ["Neighbor Co"]
    assert result["note"].startswith("No similar employers in New York, so these are in neighboring states.")
    assert "Texas Co" not in result["note"]


def test_missing_role_or_bad_code_does_not_query(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    missing = similar_employers(db, family_id=1, role_soc6=[], state="NY")
    assert missing["shown"] is False and missing["employers"] == []
    bad = similar_employers(db, family_id=1, role_soc6=["15-2051'; DROP TABLE lca;"], state="NY")
    assert bad["shown"] is False


def test_verdicts_that_get_alternatives(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    kwargs = {"family_id": 1, "role_soc6": ["15-2051"], "state": "NY", "years": [2026]}
    assert ALTERNATIVE_VERDICTS == {CLOSED, OPEN_RISK, UNCLEAR}
    for verdict in (CLOSED, OPEN_RISK, UNCLEAR):
        result = alternatives_for_verdict(db, verdict, **kwargs)
        assert result["shown"] is True
        assert result["employers"][0]["employer_name"] == "Stronger Co"
    for verdict in (OPEN, NOT_MENTIONED):
        result = alternatives_for_verdict(db, verdict, **kwargs)
        assert result["shown"] is False
        assert result["employers"] == []


def test_weak_current_employer_label(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    result = similar_employers(db, family_id=4, role_soc6=["15-2051"], state="NY", years=[2026])
    assert result["current"]["employer_name"] == "Tiny Co"
    assert result["current"]["level_i_filings"] == 2


def test_one_alternative_has_no_chart(tmp_path):
    db = ReadOnlyDB(build(tmp_path))
    result = similar_employers(db, family_id=3, role_soc6=["15-2051"], state="NY", years=[2026])
    assert result["scope"] == "state"
    assert [row["employer_name"] for row in result["employers"]] == ["Stronger Co"]
    assert result["chart"] is None


def test_locations_line_picks_indiana_when_the_posting_names_several_states():
    text = (ROOT / "data/examples/postings/jpr_civil_engineering_intern.txt").read_text(encoding="utf-8")
    assert extract_state(text) is None
    assert alternatives_state(text) == "IN"
    note = scope_note("nationwide", "IN")
    assert note.startswith("No similar employers in Indiana, so these are nationwide.")
