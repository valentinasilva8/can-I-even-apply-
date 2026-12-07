"""Card contract: the model, the fixtures, and GET /fixtures/cards/{name}."""
import json

import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.main as M
from app.data.history import SOME, STRONG, WEAK
from app.notes import ALTERNATIVES_NOTE, LOTTERY_NOTE, NO_RECORD_NOTE
from app.pipeline.verdict import EXCLUDES_NOTE, NOT_MENTIONED_LEAD, PLATFORM_WELCOME_NOTE
from app.schemas.card import (
    DISCLAIMER,
    NO_ROLE_STATE_LINE,
    VERDICTS,
    Card,
    UnknownCardFixture,
    load_card_fixture,
)
from app.schemas import card as card_schema

FIXTURE_NAMES = (
    "open",
    "open_with_risk",
    "closed",
    "not_mentioned",
    "unclear",
    "platform_only_welcome",
    "closed_with_alternatives",
    "not_found",
    "large_employer",
    "no_role_or_state",
)
OFFICIAL_PREFIXES = (
    "https://www.uscis.gov/",
    "https://studyinthestates.dhs.gov/",
)


def _cards():
    return {name: load_card_fixture(name) for name in FIXTURE_NAMES}


def _raw(name):
    path = card_schema.FIXTURE_DIR / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_card_categories_are_the_prescan_labels():
    from app.pipeline.prescan import CATEGORIES

    assert card_schema.CATEGORY_LABELS == CATEGORIES


def test_wording_matches_the_history_module():
    import app.data.history as H

    assert H.NO_RECORD_NOTE is NO_RECORD_NOTE
    assert H.LOTTERY_NOTE is LOTTERY_NOTE
    assert card_schema.NO_RECORD_NOTE is NO_RECORD_NOTE
    assert card_schema.LOTTERY_NOTE is LOTTERY_NOTE
    assert "17.8%" in LOTTERY_NOTE
    assert {STRONG, SOME, WEAK} == {
        "strong entry-level history",
        "some history",
        "weak or no history",
    }


def test_every_fixture_is_a_card_and_round_trips():
    seen = set()
    for name in FIXTURE_NAMES:
        card = load_card_fixture(name)
        seen.add(card.verdict)
        raw = _raw(name)
        assert card.model_dump(mode="json") == raw
        assert card.evidence_source == card.evidence.source
        if card.run_agreement.agreed:
            assert card.category == card.run_agreement.categories[0]
        else:
            assert card.category == "silent"
        assert card.disclaimer == DISCLAIMER
        assert "fein" not in json.dumps(raw).lower()
        if card.guidance:
            assert card.guidance_skip_reason == ""
            for cite in card.guidance:
                assert cite.url.startswith(OFFICIAL_PREFIXES)
                assert cite.page_title and cite.quoted_claim and cite.chunk_id
                assert cite.fetch_date.isoformat() == "2026-12-04"
        else:
            assert card.verdict == "CLOSED"
            assert card.guidance_skip_reason.strip()
        if card.alternatives:
            assert card.alternatives_note == ALTERNATIVES_NOTE
            assert card.alternatives_note.endswith(NO_RECORD_NOTE)
        else:
            assert card.alternatives_note == ""
        if card.charts is None:
            assert card.verdict == "CLOSED" or (card.history is not None and card.history.found is False)
        else:
            assert card.charts.lottery_note == LOTTERY_NOTE
            assert card.history.lottery_note == LOTTERY_NOTE
            assert card.history.found is True
            years = {row["fiscal_year"] for row in card.charts.trend.spec["data"]["values"]}
            series = {row["series"] for row in card.charts.trend.spec["data"]["values"]}
            assert years == {"FY2023", "FY2024", "FY2025", "FY2026"}
            assert series == {"All certified", "Level I"}
            assert "all roles" in card.charts.trend.spec["title"]
            assert "all states" in card.charts.trend.spec["title"]
            levels = [row["wage_level"] for row in card.charts.wage_levels.spec["data"]["values"]]
            assert levels == ["Level I", "Level II", "Level III", "Level IV"]
            if card.history.role_family and card.history.state_name:
                assert card.history.role_family in card.charts.context_line
                assert card.history.state_name in card.charts.context_line
            else:
                assert card.charts.context_line == NO_ROLE_STATE_LINE
        if len(card.alternatives) >= 2:
            assert card.alternatives_chart is not None
            assert LOTTERY_NOTE in card.alternatives_chart.spec["description"]
        else:
            assert card.alternatives_chart is None
    assert seen == set(VERDICTS)


def test_fixture_stories_the_ui_needs():
    cards = _cards()
    grainger = cards["open_with_risk"]
    assert grainger.employer_name == "Grainger"
    assert grainger.history.legal_names == ["W.W. Grainger, Inc."]
    assert grainger.evidence.source == "platform_field"
    assert grainger.evidence.quote == "US work authorization required"
    assert "platform's AI summary" in grainger.platform_only_note
    assert grainger.history_strength == STRONG
    assert grainger.history_purpose == "explains_wording"
    assert grainger.situation == "CPT" and grainger.situation_warnings
    assert grainger.history.wage_scope == "role family"
    assert "Data Scientists" in grainger.charts.wage_levels.spec["title"]

    welcome = cards["platform_only_welcome"]
    assert welcome.verdict == "OPEN"
    assert welcome.platform_only_note == PLATFORM_WELCOME_NOTE
    assert welcome.evidence.source == "platform_field"
    assert welcome.history.role_family_filings < 10
    assert welcome.history.wage_scope == "all roles"
    assert "all roles" in welcome.charts.wage_levels.spec["title"]

    closed = cards["closed"]
    assert closed.verdict == "CLOSED" and closed.alternatives == []
    assert closed.history is None and closed.charts is None
    assert "U.S. citizen" in closed.evidence.quote
    assert closed.history_purpose == "skipped"

    alts = cards["closed_with_alternatives"]
    assert alts.history is None and alts.charts is None
    assert len(alts.alternatives) == 3
    assert alts.note == EXCLUDES_NOTE
    assert {item.employer_name for item in alts.alternatives} == {
        "American Structurepoint",
        "HNTB",
        "Butler, Fairman & Seufert",
    }
    assert all(item.lottery_note == LOTTERY_NOTE and item.level_i_filings > 0 for item in alts.alternatives)
    assert "Level I" in alts.alternatives_chart.spec["title"]
    assert "FY2025" in alts.alternatives_chart.spec["title"]

    silent = cards["not_mentioned"]
    assert silent.note.startswith(NOT_MENTIONED_LEAD)
    assert "8 entry-level (Level I) H-1Bs" in silent.note
    assert silent.history_purpose == "context"
    assert silent.history_strength == SOME
    assert "filed 8 " in silent.charts.context_line

    missing = cards["not_found"]
    assert missing.verdict == "NOT MENTIONED"
    assert missing.history.found is False
    assert missing.history.by_year == [] and missing.history.soc_codes == []
    assert missing.history.no_record_note == NO_RECORD_NOTE
    assert missing.charts is None
    assert missing.history_strength == WEAK
    assert missing.history_purpose == "context"

    unclear = cards["unclear"]
    assert unclear.verdict == "UNCLEAR"
    assert unclear.history_purpose == "context"
    assert unclear.run_agreement.agreed is False
    assert unclear.run_agreement.runs == 3
    assert len(set(unclear.run_agreement.categories)) == 3

    large = cards["large_employer"]
    assert large.employer_name == "Adobe"
    assert max(row.filings for row in large.history.by_year) >= 400
    assert "FY2023" in large.charts.trend.spec["title"] and "FY2026" in large.charts.trend.spec["title"]

    broad = cards["no_role_or_state"]
    assert broad.verdict == "NOT MENTIONED"
    assert broad.history.found is True
    assert broad.history.role_family == "" and broad.history.state == ""
    assert broad.charts is not None
    assert broad.charts.context_line == NO_ROLE_STATE_LINE
    assert "U.S. Foods, Inc." in broad.charts.trend.spec["title"]
    assert broad.history.wage_scope == "all roles"


def test_model_rejects_fein_disagreement_and_a_platform_close():
    raw = _raw("open")
    raw["history"]["employer_fein"] = "36-1150280"
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("open")
    raw["charts"]["trend"]["spec"]["data"]["values"][0]["employer_fein"] = "36-1150280"
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("open")
    raw["verdict"] = "OPEN"
    raw["run_agreement"] = {
        "runs": 3,
        "agreed": False,
        "categories": ["silent", "authorized_to_work_only", "explicitly_welcomes"],
    }
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("closed")
    raw["evidence"] = {"quote": "US work authorization required", "source": "platform_field"}
    raw["platform_only_note"] = "Platform field only."
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("open_with_risk")
    raw["history"]["lottery_note"] = "Strong entry-level history means good odds."
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("open")
    raw["history"]["by_year"][0]["level_i"] = 99
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_closed_cards_cannot_carry_history_or_charts():
    raw = _raw("closed")
    raw["history"] = _raw("open")["history"]
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("closed_with_alternatives")
    raw["charts"] = _raw("open")["charts"]
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_missing_employer_has_no_counts_and_no_charts():
    raw = _raw("not_found")
    raw["history"]["soc_codes"] = ["15-2051"]
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("not_found")
    raw["charts"] = _raw("open")["charts"]
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_wage_chart_falls_back_only_under_ten_role_family_filings():
    raw = _raw("platform_only_welcome")
    raw["history"]["wage_scope"] = "role family"
    raw["charts"]["wage_levels"]["spec"]["title"] = (
        "Certified H-1B LCAs for Customer Service Representatives, all states, by wage level, FY2023 to FY2026"
    )
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_two_alternatives_require_a_level_i_chart():
    raw = _raw("closed_with_alternatives")
    raw["alternatives_chart"] = None
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("open")
    raw["alternatives_chart"] = _raw("closed_with_alternatives")["alternatives_chart"]
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_context_line_allows_inc_and_us_in_the_name():
    raw = _raw("open")
    name = "U.S. Foods, Inc."
    raw["employer_name"] = name
    raw["history"]["family_name"] = name
    raw["history"]["legal_names"] = [name]
    raw["history"]["state"] = "US"
    raw["history"]["state_name"] = "U.S."
    raw["charts"]["trend"]["spec"]["title"] = raw["charts"]["trend"]["spec"]["title"].replace("Bridge Legal", name)
    raw["charts"]["context_line"] = (
        "U.S. Foods, Inc. filed 6 entry-level (Level I) H-1Bs "
        "for Software Developers in the U.S. in FY2023 to FY2026."
    )
    card = Card.model_validate(raw)
    assert "Inc." in card.employer_name and "U.S." in card.employer_name
    assert card.charts.context_line.count(".") > 1


def test_found_employer_keeps_charts_on_open_risk_and_unclear():
    for name in ("open", "open_with_risk", "unclear"):
        raw = _raw(name)
        assert raw["history"]["found"] is True
        raw["charts"] = None
        with pytest.raises(ValidationError):
            Card.model_validate(raw)


def test_empty_guidance_needs_a_skip_reason_on_any_verdict():
    raw = _raw("closed")
    raw["guidance"] = []
    raw["guidance_skip_reason"] = "   "
    with pytest.raises(ValidationError):
        Card.model_validate(raw)
    raw["guidance_skip_reason"] = (
        "This posting requires citizenship, so the card does not retrieve official guidance."
    )
    card = Card.model_validate(raw)
    assert card.verdict == "CLOSED" and card.guidance == []

    raw = _raw("open")
    raw["guidance"] = []
    raw["guidance_skip_reason"] = "No matching official guidance was found for this case."
    card = Card.model_validate(raw)
    assert card.verdict == "OPEN" and card.guidance == []

    raw = _raw("open")
    raw["guidance_skip_reason"] = "Not skipped."
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_alternatives_note_uses_the_shared_no_record_sentence():
    raw = _raw("closed_with_alternatives")
    assert "A filing history is not a promise they will sponsor this role." in raw["alternatives_note"]
    assert raw["alternatives_note"] == ALTERNATIVES_NOTE
    assert raw["alternatives_note"].count(NO_RECORD_NOTE) == 1
    raw["alternatives_note"] = NO_RECORD_NOTE
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("open")
    raw["alternatives_note"] = ALTERNATIVES_NOTE
    with pytest.raises(ValidationError):
        Card.model_validate(raw)

    raw = _raw("closed_with_alternatives")
    raw["alternatives_note"] = (
        "No similar employers in Indiana, so these are nationwide. "
        + ALTERNATIVES_NOTE.replace(" in this state ", " nationwide ")
    )
    card = Card.model_validate(raw)
    assert card.alternatives_note.startswith("No similar employers in Indiana, so these are nationwide.")


def test_citation_needs_a_chunk_id():
    raw = _raw("open")
    del raw["guidance"][0]["chunk_id"]
    with pytest.raises(ValidationError):
        Card.model_validate(raw)


def test_unknown_fixture_name_is_rejected():
    with pytest.raises(UnknownCardFixture):
        load_card_fixture("not_a_card")
    with pytest.raises(UnknownCardFixture):
        load_card_fixture("../config")
    with pytest.raises(UnknownCardFixture):
        load_card_fixture("open.json")


def _client(tiny_db, tmp_path, monkeypatch, env, source_name):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    cfg = {
        "env": env,
        "llm": {"route": "vertex_ai", "models": {}},
        "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
        "smoke": {"llm_check_on_startup": False},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / source_name))
    return TestClient(M.app)


def test_fixture_endpoint_returns_the_card_without_the_database(tiny_db, tmp_path, monkeypatch):
    class Boom:
        def meta(self):
            raise AssertionError("db used")

        def one(self, *args, **kwargs):
            raise AssertionError("db used")

        def query(self, *args, **kwargs):
            raise AssertionError("db used")

    with _client(tiny_db, tmp_path, monkeypatch, "local", "config.yaml") as client:
        M.STATE["db"] = Boom()
        paths = [route.path for route in client.app.routes]
        response = client.get("/fixtures/cards/open_with_risk")
        missing = client.get("/fixtures/cards/not_a_card")
        slipped = client.get("/fixtures/cards/open.json")
    assert M.FIXTURE_ROUTE in paths
    assert [path for path in paths if path.rstrip("/").endswith("z")] == []
    assert response.status_code == 200
    body = response.json()
    assert body["verdict"] == "OPEN WITH RISK"
    assert body["employer_name"] == "Grainger"
    assert "fein" not in json.dumps(body).lower()
    assert Card.model_validate(body).charts.trend.spec["$schema"].endswith("vega-lite/v5.json")
    assert missing.status_code == 404
    assert slipped.status_code == 404


def test_fixture_route_is_on_for_dev_and_absent_under_prod_config(tiny_db, tmp_path, monkeypatch):
    with _client(tiny_db, tmp_path, monkeypatch, "dev", "config.yaml") as client:
        assert M.FIXTURE_ROUTE in [route.path for route in client.app.routes]
        assert client.get("/fixtures/cards/not_found").status_code == 200

    prod = {
        "llm": {"route": "vertex_ai", "vertex_project": "p", "vertex_location": "global", "models": {}},
        "data": {"db_path": str(tiny_db), "db_version_path": str(tmp_path / "DB_VERSION")},
        "smoke": {"llm_check_on_startup": False},
    }
    (tmp_path / "DB_VERSION").write_text("object: lca-test.db.gz\nsha256: abc\n")
    monkeypatch.setattr(M, "load_config", lambda: (prod, M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as client:
        paths = [route.path for route in client.app.routes]
        assert M.FIXTURE_ROUTE not in paths
        assert client.get("/fixtures/cards/open").status_code == 404

    shipped = yaml.safe_load((M.ROOT / "config.prod.yaml").read_text())
    assert str(shipped.get("env") or "").lower() not in ("local", "dev")
