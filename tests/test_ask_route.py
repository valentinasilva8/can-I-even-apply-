"""POST /ask routes a question to employer SQL, market SQL, guidance, or a refusal."""
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

import app.main as M
from app.data.text2sql import SqlRejected, execute_market, validate_model_sql
from app.pipeline.ask_route import (
    OUT_OF_SCOPE_TEXT, RouteError, choose_route, keyword_route, parse_comparison,
)
from app.rag.ask_rules import answer_rules
from app.rag.retrieve import CorpusIndex, load_index

ROOT = Path(__file__).resolve().parents[1]


def test_phrase_list_picks_the_route():
    assert keyword_route("How many filings each year?") is None
    assert keyword_route("How many?") is None
    assert keyword_route("Which employers have the most filings?") == "market"
    assert keyword_route("What is OPT?") == "rules"
    assert keyword_route("Am I eligible for STEM OPT?") == "rules"
    assert keyword_route("Which employers does USCIS list?") is None
    assert keyword_route(
        "How does Grainger compare with other companies hiring data roles roles in Illinois?"
    ) == "compare"
    assert keyword_route("How does Acme compare with other companies?") == "market"


def test_comparison_question_parses_the_role_and_state():
    parsed = parse_comparison(
        "How does Grainger compare with other companies hiring data roles roles in Illinois?"
    )
    assert parsed == {"role": "data roles", "state": "Illinois"}
    auditors = parse_comparison(
        "How does Acme compare with other companies hiring accountants and auditors roles in New York?"
    )
    assert auditors == {"role": "accountants and auditors", "state": "New York"}
    assert parse_comparison("How does Acme compare with other companies?") is None


def test_comparison_route_does_not_call_the_model(caplog):
    def boom(messages):
        raise AssertionError("model")

    question = "How does Acme compare with other companies hiring data roles roles in New York?"
    with caplog.at_level("INFO", logger="app.pipeline.ask_route"):
        out = choose_route(question, complete_fn=boom)
    assert out["route"] == "compare"
    assert out["method"] == "keyword"
    assert out["usage"]["calls"] == 0
    assert "route=compare" in caplog.text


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


def _one_chunk_index():
    return CorpusIndex(
        [{
            "id": "sits-opt-000",
            "page_id": "sits-opt",
            "url": "https://studyinthestates.dhs.gov/opt",
            "title": "OPT",
            "fetch_date": "2026-12-04",
            "text": "Optional practical training is permission to work in a related job.",
        }],
        np.array([[1.0, 0.0]], dtype=np.float32),
    )


def _embed(texts):
    return {"vectors": [[1.0, 0.0] for _ in texts], "cost_usd": 0.0, "input_tokens": 4, "output_tokens": 0}


def test_rules_answer_quotes_a_chunk_and_does_not_write_sql():
    def complete(messages):
        return {
            "text": json.dumps({
                "claims": [{
                    "text": "Optional practical training is permission to work in a related job.",
                    "chunk_id": "sits-opt-000",
                }],
            }),
            "cost_usd": 0.0,
            "input_tokens": 10,
            "output_tokens": 8,
        }

    out = answer_rules("What is OPT?", _one_chunk_index(), _embed, complete_fn=complete)
    assert out["route"] == "rules"
    assert out["sql"] == ""
    assert out["chart"] is None
    cite = out["citations"][0]
    assert cite["url"].startswith("https://studyinthestates.dhs.gov/")
    assert cite["chunk_id"] == "sits-opt-000"
    assert "permission to work" in out["note"]


def test_rules_answer_rejects_an_uncited_claim_and_says_to_ask_the_dso():
    def complete(messages):
        return {
            "text": json.dumps({
                "claims": [{"text": "A student may work on the first day.", "chunk_id": "not-a-chunk"}],
            }),
            "cost_usd": 0.0,
            "input_tokens": 10,
            "output_tokens": 8,
        }

    out = answer_rules("Can I work tomorrow?", _one_chunk_index(), _embed, complete_fn=complete)
    assert out["citations"] == []
    assert out["note"] == "The official pages I have don't answer this. Ask your DSO."
    assert out["ok"] is False


def test_rules_answer_sends_the_top_eight_chunks_to_the_explainer():
    chunks = []
    for i in range(9):
        chunks.append({
            "id": f"sits-opt-{i:03d}",
            "page_id": "sits-opt",
            "url": "https://studyinthestates.dhs.gov/opt",
            "title": "OPT",
            "fetch_date": "2026-12-04",
            "text": f"Rule number {i} about optional practical training and the school official.",
        })
    index = CorpusIndex(chunks, np.ones((9, 2), dtype=np.float32))
    seen = {}

    def complete(messages):
        seen["user"] = messages[-1]["content"]
        return {
            "text": json.dumps({"claims": [{"text": "A DSO records the training.", "chunk_id": "sits-opt-000"}]}),
            "cost_usd": 0.0,
            "input_tokens": 1,
            "output_tokens": 1,
        }

    answer_rules("What is OPT?", index, _embed, complete_fn=complete)
    assert seen["user"].count("[chunk_id:") == 8
    assert "sits-opt-008" not in seen["user"]


def test_rules_answer_keeps_a_second_page_inside_the_eight():
    chunks = []
    vectors = []
    for i in range(8):
        chunks.append({
            "id": f"sits-cpt-{i:03d}",
            "page_id": "sits-cpt",
            "url": "https://studyinthestates.dhs.gov/cpt",
            "title": "CPT",
            "fetch_date": "2026-12-04",
            "text": f"Curricular practical training rule {i} for a full academic year.",
        })
        vectors.append([1.0, 0.0])
    chunks.append({
        "id": "cfr-214-2-f-048",
        "page_id": "cfr-214-2-f",
        "url": "https://www.ecfr.gov/current/title-8/section-214.2",
        "title": "8 CFR 214.2(f)",
        "fetch_date": "2026-12-05",
        "text": "Practical training may be authorized after one full academic year.",
    })
    vectors.append([0.9, 0.1])
    index = CorpusIndex(chunks, np.array(vectors, dtype=np.float32))
    seen = {}

    def complete(messages):
        seen["user"] = messages[-1]["content"]
        return {
            "text": json.dumps({"claims": [{"text": "Training follows one full academic year.", "chunk_id": "cfr-214-2-f-048"}]}),
            "cost_usd": 0.0,
            "input_tokens": 1,
            "output_tokens": 1,
        }

    def embed(texts):
        return {"vectors": [[1.0, 0.0] for _ in texts], "cost_usd": 0.0, "input_tokens": 1, "output_tokens": 0}

    out = answer_rules("Can I do CPT in my first year?", index, embed, complete_fn=complete)
    assert "cfr-214-2-f-048" in seen["user"]
    assert seen["user"].count("[chunk_id:") == 8
    assert out["citations"][0]["chunk_id"] == "cfr-214-2-f-048"


def test_rules_explainer_timeout_retries_once_then_returns_503(tiny_db, tmp_path, monkeypatch, caplog):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    cfg = {
        "llm": {
            "route": "gemini",
            "models": {
                "guidance": "gemini-3.8-flash",
                "embedding": "gemini-embedding-2",
                "text2sql": "gemini-3.8-flash",
                "router": "gemini-3.5-flash-lite",
            },
        },
        "prices": {
            "gemini-3.8-flash": {"input": 1.5, "output": 7.5},
            "gemini-3.5-flash-lite": {"input": 0.3, "output": 2.5},
            "gemini-embedding-2": {"input": 0.2, "output": 0.0},
        },
        "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
        "smoke": {"llm_check_on_startup": False},
        "ask": {"max_calls_per_hour": 10, "daily_cap_usd": 5},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    monkeypatch.setattr(M, "get_index", lambda corpus_dir=None: load_index(route="gemini"))
    calls = []

    def fake_complete(cfg, step, messages, **kwargs):
        calls.append(step)
        raise TimeoutError("Read timed out")

    def fake_embed(cfg, texts, step="embedding", timeout_seconds=None):
        return {
            "vectors": [[0.01] * 3072 for _ in texts],
            "input_tokens": 4,
            "output_tokens": 0,
            "cost_usd": 0.0,
        }

    monkeypatch.setattr("app.llm.complete", fake_complete)
    monkeypatch.setattr("app.llm.embed_texts", fake_embed)
    with caplog.at_level("WARNING"):
        with TestClient(M.app) as client:
            res = client.post("/ask", json={"employer": "", "question": "What is OPT?"})
    assert res.status_code == 503
    assert res.status_code != 500
    assert res.json()["error"] == "The model did not respond. Try again."
    assert "Traceback" not in res.text
    assert "Read timed out" not in res.text
    assert calls == ["guidance", "guidance"]
    assert "step=guidance" in caplog.text
    assert "elapsed_s=" in caplog.text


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
