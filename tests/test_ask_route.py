"""POST /ask routes a question to employer SQL, market SQL, guidance, or a refusal."""
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

import app.main as M
from app.data.text2sql import SqlRejected, execute_market, validate_model_sql
from app.pipeline.ask_route import (
    OUT_OF_SCOPE_TEXT, RouteError, choose_route, keyword_route,
)
from app.rag.ask_rules import answer_rules
from app.rag.retrieve import CorpusIndex

ROOT = Path(__file__).resolve().parents[1]


def test_phrase_list_picks_the_route():
    assert keyword_route("How many filings each year?") is None
    assert keyword_route("How many?") is None
    assert keyword_route("Which employers have the most filings?") == "market"
    assert keyword_route("What is OPT?") == "rules"
    assert keyword_route("Am I eligible for STEM OPT?") == "rules"
    assert keyword_route("Which employers does USCIS list?") is None


def test_keyword_match_does_not_call_the_model_and_is_logged(caplog):
    def boom(messages):
        raise AssertionError("model")

    with caplog.at_level("INFO", logger="app.pipeline.ask_route"):
        out = choose_route("Which employers have the most filings?", complete_fn=boom)
    assert out["route"] == "market"
    assert out["method"] == "keyword"
    assert out["usage"]["calls"] == 0
    assert "method=keyword" in caplog.text and "route=market" in caplog.text


def test_unmatched_question_uses_one_structured_call(caplog):
    seen = []

    def fake(messages):
        seen.append(messages)
        assert "employer_sql" in messages[0]["content"]
        assert "<question>" in messages[1]["content"]
        return {"text": json.dumps({"route": "employer_sql"}), "input_tokens": 12, "output_tokens": 3, "cost_usd": 0.0}

    with caplog.at_level("INFO", logger="app.pipeline.ask_route"):
        out = choose_route("How many filings each year?", complete_fn=fake)
    assert seen and out["route"] == "employer" and out["method"] == "structured"
    assert "method=structured" in caplog.text and "model_route=employer_sql" in caplog.text


def test_structured_route_must_be_one_of_the_four_names():
    def fake(messages):
        return {"text": json.dumps({"route": "employer"})}

    with pytest.raises(RouteError):
        choose_route("How many filings?", complete_fn=fake)


def test_router_eval_set_covers_each_route():
    rows = json.loads((ROOT / "evals" / "datasets" / "ask_router.json").read_text())
    counts = {}
    for row in rows:
        counts[row["route"]] = counts.get(row["route"], 0) + 1
    assert counts == {"employer": 10, "market": 10, "rules": 15, "out_of_scope": 5}


def test_market_query_must_be_aggregate():
    validate_model_sql("SELECT COUNT(*) AS n FROM market_lca", table="market_lca")
    validate_model_sql(
        "SELECT worksite_state, COUNT(*) AS n FROM market_lca GROUP BY worksite_state",
        table="market_lca",
    )
    for sql in (
        "SELECT employer_name, job_title, annual_wage FROM market_lca",
        "SELECT employer_name, COUNT(*) OVER () AS n FROM market_lca",
        "SELECT employer_name FROM market_lca LIMIT 10",
    ):
        with pytest.raises(SqlRejected, match="aggregate"):
            validate_model_sql(sql, table="market_lca")
    validate_model_sql("SELECT case_number FROM employer_lca")


def test_market_sql_cannot_read_one_employer_or_fein():
    ok = validate_model_sql("SELECT employer_name, COUNT(*) AS n FROM market_lca GROUP BY employer_name", table="market_lca")
    assert "market_lca" in ok
    for sql in (
        "SELECT * FROM employer_lca",
        "SELECT employer_fein FROM market_lca",
        "SELECT * FROM lca",
    ):
        try:
            validate_model_sql(sql, table="market_lca")
        except SqlRejected:
            continue
        raise AssertionError(sql)


def test_market_query_counts_every_family(tiny_db):
    from app.data.db import ReadOnlyDB

    db = ReadOnlyDB(tiny_db)
    columns, rows, _truncated = execute_market(
        db, "SELECT employer_name, COUNT(*) AS n FROM market_lca GROUP BY employer_name ORDER BY n DESC",
    )
    assert columns == ["employer_name", "n"]
    assert rows[0][0] == "Acme Corp"
    assert rows[0][1] == 12


def test_rules_answer_quotes_a_chunk_and_does_not_write_sql():
    index = CorpusIndex(
        [{
            "id": "sits-opt-000",
            "page_id": "sits-opt",
            "url": "https://studyinthestates.dhs.gov/opt",
            "title": "OPT",
            "text": "Optional practical training is permission to work in a related job.",
        }],
        np.array([[1.0, 0.0]], dtype=np.float32),
    )

    def embed(texts):
        return {"vectors": [[1.0, 0.0]], "cost_usd": 0.0, "input_tokens": 4, "output_tokens": 0}

    out = answer_rules("What is OPT?", index, embed)
    assert out["route"] == "rules"
    assert out["sql"] == ""
    assert out["chart"] is None
    assert out["citations"][0]["url"].startswith("https://studyinthestates.dhs.gov/")
    assert "permission to work" in out["note"]


def test_ask_sends_a_market_question_to_market_sql(tiny_db, tmp_path, monkeypatch):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    cfg = {
        "llm": {"route": "gemini", "models": {"text2sql": "gemini-3.8-flash"}},
        "prices": {"gemini-3.8-flash": {"input": 1.5, "output": 7.5}},
        "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
        "smoke": {"llm_check_on_startup": False},
        "ask": {"max_calls_per_hour": 10, "daily_cap_usd": 5},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))

    def fake(cfg, step, messages, **kwargs):
        assert step == "text2sql"
        assert "market_lca" in messages[0]["content"]
        assert "employer_lca" not in messages[0]["content"]
        return {"text": json.dumps({
            "sql": "SELECT employer_name, COUNT(*) AS n FROM market_lca GROUP BY employer_name ORDER BY n DESC",
            "chart": "bar", "x": "employer_name", "y": "n", "note": "Across employers.",
        }), "input_tokens": 10, "output_tokens": 5, "cost_usd": 0.0}

    monkeypatch.setattr("app.llm.complete", fake)
    with TestClient(M.app) as client:
        res = client.post("/ask", json={"employer": "Nope", "question": "Which employers have the most filings?"})
    body = res.json()
    assert body["ok"] is True
    assert body["route"] == "market"
    assert body["route_method"] == "keyword"
    assert body["rows"][0][0] == "Acme Corp"
    assert "family_id" not in body


def test_out_of_scope_refuses_without_sql_or_retrieval(tiny_db, tmp_path, monkeypatch):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    cfg = {
        "llm": {"route": "gemini", "models": {"text2sql": "gemini-3.8-flash", "router": "gemini-3.5-flash-lite"}},
        "prices": {
            "gemini-3.8-flash": {"input": 1.5, "output": 7.5},
            "gemini-3.5-flash-lite": {"input": 0.3, "output": 2.5},
        },
        "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
        "smoke": {"llm_check_on_startup": False},
        "ask": {"max_calls_per_hour": 10, "daily_cap_usd": 5},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    M.ASK.reset()
    steps = []

    def fake(cfg, step, messages, **kwargs):
        steps.append(step)
        assert step == "router"
        assert kwargs["schema_name"] == "ask_route"
        return {"text": json.dumps({"route": "out_of_scope"}), "input_tokens": 8, "output_tokens": 2, "cost_usd": 0.0}

    def retrieve(*args, **kwargs):
        raise AssertionError("retrieval")

    monkeypatch.setattr("app.llm.complete", fake)
    monkeypatch.setattr("app.main.answer_rules", retrieve)
    monkeypatch.setattr("app.main.answer_market", retrieve)
    monkeypatch.setattr("app.main.answer_question", retrieve)
    with TestClient(M.app) as client:
        res = client.post("/ask", json={"employer": "Acme", "question": "What is the weather in Boston?"})
    body = res.json()
    assert steps == ["router"]
    assert body["ok"] is False
    assert body["route"] == "out_of_scope"
    assert body["route_method"] == "structured"
    assert body["error"] == OUT_OF_SCOPE_TEXT
    assert body["note"] == OUT_OF_SCOPE_TEXT
    assert body["sql"] == ""
    assert body["rows"] == []
    assert body["chart"] is None
