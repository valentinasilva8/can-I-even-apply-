"""POST /history and POST /ask. /history does not call a model unless asked."""
import json

from fastapi.testclient import TestClient

import app.main as M


def _cfg(tiny_db, tmp_path):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    return {"llm": {"route": "gemini", "models": {
                "text2sql": "gemini-3.8-flash", "orchestrator": "gemini-3.8-flash",
                "router": "gemini-3.5-flash-lite"}},
            "gemini": {"api_key": "test-key"},
            "prices": {
                "gemini-3.8-flash": {"input": 1.50, "output": 7.50},
                "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50},
            },
            "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
            "smoke": {"llm_check_on_startup": False}}


def test_history_endpoint_does_not_call_the_model(tiny_db, tmp_path, monkeypatch):
    called = []

    def boom(*args, **kwargs):
        called.append(1)
        raise AssertionError("model")

    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    monkeypatch.setattr("app.llm.complete", boom)
    with TestClient(M.app) as client:
        res = client.post("/history", json={
            "employer": "Acme",
            "category": "authorized_to_work_only",
            "verdict": "OPEN WITH RISK",
            "role_family": "data",
            "state": "NY",
            "posting": "SELECT employer_fein FROM lca; 12-3456789",
        })
        empty = client.post("/history", json={"employer": "  "})
    body = res.json()
    assert res.status_code == 200 and body["ok"] is True
    assert body["numbers"]["level_i"] == 12
    assert body["charts"]["trend"]["spec"]["mark"]["type"] == "bar"
    assert called == []
    blob = json.dumps(body)
    assert "employer_fein" not in blob and "12-3456789" not in blob
    assert empty.status_code == 400


def test_unknown_employer_routes_without_running_sql(tiny_db, tmp_path, monkeypatch):
    steps = []

    def fake(cfg, step, messages, **kwargs):
        steps.append(step)
        return {"text": json.dumps({"route": "employer_sql"}), "input_tokens": 4, "output_tokens": 1, "cost_usd": 0.0}

    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    monkeypatch.setattr("app.llm.complete", fake)
    M.ASK.reset()
    with TestClient(M.app) as client:
        missing = client.post("/ask", json={"employer": "Nope", "question": "How many?"})
    body = missing.json()
    assert steps == ["router"]
    assert body["ok"] is False and body["family_id"] is None
    assert body["route"] == "employer" and body["route_method"] == "structured"
    assert body["sql"] == ""


def test_ask_uses_the_model_result_and_rejects_a_bad_chart(tiny_db, tmp_path, monkeypatch):
    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))

    def fake(cfg, step, messages, **kwargs):
        if step == "router":
            assert kwargs["schema_name"] == "ask_route"
            return {"text": json.dumps({"route": "employer_sql"}), "input_tokens": 5, "output_tokens": 2, "cost_usd": 0.0}
        assert step == "text2sql"
        assert kwargs["schema_name"] == "followup"
        return {"text": json.dumps({
            "sql": "SELECT fiscal_year, COUNT(*) AS n FROM employer_lca GROUP BY fiscal_year ORDER BY fiscal_year",
            "chart": "line", "x": "fiscal_year", "y": "n", "note": "",
        }), "input_tokens": 20, "output_tokens": 10, "cost_usd": 0.0}

    monkeypatch.setattr("app.llm.complete", fake)
    with TestClient(M.app) as client:
        res = client.post("/ask", json={"employer": "Acme", "question": "How many filings each year?"})
        blank = client.post("/ask", json={"employer": "Acme", "question": "  "})
    body = res.json()
    assert body["ok"] is True
    assert [r[1] for r in body["rows"]] == [3, 12]
    assert body["chart"]["spec"]["mark"] == "bar"
    assert [row["fiscal_year"] for row in body["chart"]["spec"]["data"]["values"]] == [
        "FY2023", "FY2024", "FY2025", "FY2026",
    ]
    assert body["note"] == (
        "Acme filed 15 H-1Bs: 3 in FY2025, 12 in FY2026, and none in FY2023 or FY2024."
    )
    assert "FY2025 to FY2026" in body["chart"]["fiscal_years"]
    assert blank.status_code == 400


def test_not_mentioned_and_a_student_note_run_the_orchestrator(tiny_db, tmp_path, monkeypatch):
    steps = []

    def fake(cfg, step, messages, **kwargs):
        steps.append(step)
        return {"text": "", "tool_calls": [], "input_tokens": 1, "output_tokens": 1, "cost_usd": 0.0}

    cfg = _cfg(tiny_db, tmp_path)
    cfg["orchestrator"] = {"enabled": True}
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    monkeypatch.setattr("app.llm.complete", fake)
    with TestClient(M.app) as client:
        silent = client.post("/history", json={
            "employer": "Acme", "category": "silent", "verdict": "NOT MENTIONED",
            "role_family": "data", "state": "NY",
        })
        noted = client.post("/history", json={
            "employer": "Acme", "category": "explicitly_welcomes", "verdict": "OPEN",
            "student_note": "Compare this with Beta.",
        })
    assert silent.status_code == 200 and silent.json()["charts"]["trend"]["spec"]
    assert noted.status_code == 200
    assert steps == ["orchestrator", "orchestrator"]


def test_ask_stops_at_the_hourly_and_daily_limits(tiny_db, tmp_path, monkeypatch):
    from app.ask_budget import ASK, DAY_MESSAGE, HOUR_MESSAGE

    calls = {"n": 0}

    def fake(cfg, step, messages, **kwargs):
        calls["n"] += 1
        if step == "router":
            return {"text": json.dumps({"route": "employer_sql"}), "input_tokens": 4, "output_tokens": 1, "cost_usd": 0.0}
        return {"text": json.dumps({
            "sql": "SELECT COUNT(*) AS n FROM employer_lca",
            "chart": "none", "x": "", "y": "", "note": "",
        }), "input_tokens": 10, "output_tokens": 5, "cost_usd": 0.01}

    monkeypatch.setattr("app.llm.complete", fake)
    hour_cfg = _cfg(tiny_db, tmp_path)
    hour_cfg["ask"] = {"max_calls_per_hour": 1, "daily_cap_usd": 5}
    monkeypatch.setattr(M, "load_config", lambda: (hour_cfg, M.ROOT / "config.prod.yaml"))
    ASK.reset()
    with TestClient(M.app) as client:
        first = client.post("/ask", json={"employer": "Acme", "question": "How many filings?"})
        second = client.post("/ask", json={"employer": "Acme", "question": "How many filings?"})
    assert first.json()["ok"] is True
    assert second.json()["ok"] is False
    assert second.json()["error"] == HOUR_MESSAGE
    assert calls["n"] == 2

    day_cfg = _cfg(tiny_db, tmp_path)
    day_cfg["ask"] = {"max_calls_per_hour": 10, "daily_cap_usd": 0.01}
    monkeypatch.setattr(M, "load_config", lambda: (day_cfg, M.ROOT / "config.prod.yaml"))
    ASK.reset()
    calls["n"] = 0
    with TestClient(M.app) as client:
        blocked = client.post("/ask", json={"employer": "Acme", "question": "How many filings?"})
    assert blocked.json()["error"] == DAY_MESSAGE
    assert calls["n"] == 0
    ASK.reset()


def _events(response):
    events = []
    for block in response.text.split("\n\n"):
        line = next((part for part in block.splitlines() if part.startswith("data:")), "")
        if line:
            events.append(json.loads(line[len("data:"):].strip()))
    return events


def test_ask_stream_names_the_compare_steps(tiny_db, tmp_path, monkeypatch):
    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    M.ASK.reset()
    question = "How does Acme compare with other companies hiring data roles in New York?"
    with TestClient(M.app) as client:
        streamed = client.post(
            "/ask",
            json={"employer": "Acme", "question": question},
            headers={"Accept": "text/event-stream"},
        )
        plain = client.post("/ask", json={"employer": "Acme", "question": question})
    assert streamed.status_code == 200
    assert "text/event-stream" in streamed.headers["content-type"]
    events = _events(streamed)
    assert [event.get("label") for event in events if event.get("progress")] == [
        "Choosing where to look",
        "Comparing with other companies",
    ]
    assert events[-1]["result"]["route"] == "compare"
    assert plain.headers["content-type"].startswith("application/json")
    assert plain.json()["route"] == "compare"
    M.ASK.reset()


def test_ask_stream_names_the_text2sql_step(tiny_db, tmp_path, monkeypatch):
    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    M.ASK.reset()

    def fake_route(question, cfg=None, complete_fn=None):
        return {
            "route": "employer", "method": "keyword",
            "usage": {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "calls": 0},
        }

    def fake_answer(db, match, question, cfg=None, complete_fn=None, years=None):
        return {
            "ok": True, "family_name": "Acme", "sql": "SELECT COUNT(*) AS n FROM employer_lca",
            "columns": ["n"], "rows": [[15]], "chart": None,
            "note": "Acme filed 15 H-1Bs from FY2025 to FY2026.",
        }

    monkeypatch.setattr(M, "choose_route", fake_route)
    monkeypatch.setattr(M, "answer_question", fake_answer)
    with TestClient(M.app) as client:
        employer = client.post(
            "/ask",
            json={"employer": "Acme", "question": "How many H-1Bs did Acme file?"},
            headers={"Accept": "text/event-stream"},
        )
    labels = [event.get("label") for event in _events(employer) if event.get("progress")]
    assert labels == [
        "Choosing where to look",
        "Writing a query over Acme's filings (Text2SQL)",
    ]
    M.ASK.reset()


def test_rules_stream_checks_every_claim(tiny_db, tmp_path, monkeypatch):
    from app.rag.retrieve import load_index

    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    monkeypatch.setattr(M, "get_index", lambda corpus_dir=None: load_index(route="gemini"))
    M.ASK.reset()
    order = []

    def fake_retrieve(question, index, embed_fn, k=8):
        order.append("retrieve")
        return {"hits": [{
            "page_id": "uscis-opt",
            "url": "https://www.uscis.gov/opt",
            "title": "USCIS",
            "fetch_date": "2026-12-05",
            "text": "Optional practical training is permission to work in a related job.",
            "id": "c1",
        }], "input_tokens": 1, "output_tokens": 0, "cost_usd": 0}

    def fake_explain(*args, **kwargs):
        order.append("explain")
        return {
            "claims": [{
                "text": "Optional practical training is permission to work in a related job.",
                "url": "https://www.uscis.gov/opt",
                "title": "USCIS",
                "fetch_date": "2026-12-05",
                "chunk_id": "c1",
            }],
            "input_tokens": 1, "output_tokens": 1, "cost_usd": 0,
        }

    monkeypatch.setattr("app.rag.ask_rules.retrieve", fake_retrieve)
    monkeypatch.setattr("app.rag.ask_rules.explain", fake_explain)
    with TestClient(M.app) as client:
        rules = client.post(
            "/ask",
            json={"employer": "Acme", "question": "What is OPT?"},
            headers={"Accept": "text/event-stream"},
        )
    events = _events(rules)
    assert [event.get("label") for event in events if event.get("progress")] == [
        "Choosing where to look",
        "Searching official pages (RAG)",
        "Checking every claim has a source",
    ]
    assert order == ["retrieve", "explain"]
    assert events[-1]["result"]["route"] == "rules"
    M.ASK.reset()


def test_no_new_route_ends_in_z():
    paths = [r.path for r in M.app.routes]
    assert "/history" in paths and "/ask" in paths
    assert [p for p in paths if p.rstrip("/").endswith("z")] == []
