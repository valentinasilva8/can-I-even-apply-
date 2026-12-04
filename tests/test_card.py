"""Card contract: the model, the fixtures, and GET /fixtures/cards/{name}."""
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.main as M
from app.data.history import NO_RECORD_NOTE, SOME, STRONG, WEAK
from app.pipeline.verdict import EXCLUDES_NOTE, NOT_MENTIONED_LEAD, PLATFORM_WELCOME_NOTE
from app.schemas.card import (
    DISCLAIMER,
    LOTTERY_NOTE,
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


def test_wording_matches_the_history_module():
    assert card_schema.NO_RECORD_NOTE == NO_RECORD_NOTE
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
        assert card.disclaimer == DISCLAIMER
        assert "fein" not in json.dumps(raw).lower()
        assert card.charts.lottery_note == LOTTERY_NOTE
        assert card.history.lottery_note == LOTTERY_NOTE
        assert card.history.no_record_note == NO_RECORD_NOTE
        years = {row["fiscal_year"] for row in card.charts.trend.spec["data"]["values"]}
        series = {row["series"] for row in card.charts.trend.spec["data"]["values"]}
        assert years == {"FY2023", "FY2024", "FY2025", "FY2026"}
        assert series == {"All certified", "Level I"}
        levels = [row["wage_level"] for row in card.charts.wage_levels.spec["data"]["values"]]
        assert levels == ["Level I", "Level II", "Level III", "Level IV"]
        assert card.history.role_family in card.charts.context_line
        assert card.history.state_name in card.charts.context_line
        assert card.guidance
        for cite in card.guidance:
            assert cite.url.startswith(OFFICIAL_PREFIXES)
            assert cite.page_title and cite.quoted_claim
            assert cite.fetch_date.isoformat() == "2026-12-04"
    assert seen == set(VERDICTS)


def test_fixture_stories_the_ui_needs():
    cards = _cards()
    grainger = cards["open_with_risk"]
    assert grainger.employer_name == "Grainger"
    assert grainger.history.legal_names == ["W.W. Grainger, Inc."]
    assert grainger.evidence.source == "platform_field"
    assert grainger.evidence.quote == "US work authorization required"
    assert "Handshake summary" in grainger.platform_only_note
    assert grainger.history_strength == STRONG
    assert grainger.situation == "CPT" and grainger.situation_warnings

    welcome = cards["platform_only_welcome"]
    assert welcome.verdict == "OPEN"
    assert welcome.platform_only_note == PLATFORM_WELCOME_NOTE
    assert welcome.evidence.source == "platform_field"

    closed = cards["closed"]
    assert closed.verdict == "CLOSED" and closed.alternatives == []
    assert "U.S. citizen" in closed.evidence.quote
    assert closed.history_purpose == "skipped"

    alts = cards["closed_with_alternatives"]
    assert len(alts.alternatives) == 3
    assert alts.note == EXCLUDES_NOTE
    assert {item.employer_name for item in alts.alternatives} == {
        "American Structurepoint",
        "HNTB",
        "Butler, Fairman & Seufert",
    }
    assert all(item.lottery_note == LOTTERY_NOTE and item.level_i_filings > 0 for item in alts.alternatives)

    silent = cards["not_mentioned"]
    assert silent.note.startswith(NOT_MENTIONED_LEAD)
    assert "8 entry-level (Level I) H-1Bs" in silent.note
    assert silent.history_purpose == "context"
    assert silent.history_strength == SOME

    unclear = cards["unclear"]
    assert unclear.verdict == "UNCLEAR"
    assert unclear.run_agreement.agreed is False
    assert unclear.run_agreement.runs == 3
    assert len(set(unclear.run_agreement.categories)) == 3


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


def test_unknown_fixture_name_is_rejected():
    with pytest.raises(UnknownCardFixture):
        load_card_fixture("not_a_card")
    with pytest.raises(UnknownCardFixture):
        load_card_fixture("../config")
    with pytest.raises(UnknownCardFixture):
        load_card_fixture("open.json")


def _client(tiny_db, tmp_path, monkeypatch):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    cfg = {
        "llm": {"route": "vertex_ai", "models": {}},
        "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
        "smoke": {"llm_check_on_startup": False},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    return TestClient(M.app)


def test_fixture_endpoint_returns_the_card_without_the_database(tiny_db, tmp_path, monkeypatch):
    class Boom:
        def meta(self):
            raise AssertionError("db used")

        def one(self, *args, **kwargs):
            raise AssertionError("db used")

        def query(self, *args, **kwargs):
            raise AssertionError("db used")

    with _client(tiny_db, tmp_path, monkeypatch) as client:
        M.STATE["db"] = Boom()
        response = client.get("/fixtures/cards/open_with_risk")
        missing = client.get("/fixtures/cards/not_a_card")
        slipped = client.get("/fixtures/cards/open.json")
    assert response.status_code == 200
    body = response.json()
    assert body["verdict"] == "OPEN WITH RISK"
    assert body["employer_name"] == "Grainger"
    assert "fein" not in json.dumps(body).lower()
    assert Card.model_validate(body).charts.trend.spec["$schema"].endswith("vega-lite/v5.json")
    assert missing.status_code == 404
    assert slipped.status_code == 404


def test_fixture_route_does_not_end_in_z():
    paths = [route.path for route in M.app.routes]
    assert "/fixtures/cards/{name}" in paths
    assert [path for path in paths if path.rstrip("/").endswith("z")] == []
