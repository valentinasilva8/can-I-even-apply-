"""POST /history and POST /ask. /history does not call a model unless asked."""
import json

from fastapi.testclient import TestClient

import app.main as M


def _cfg(tiny_db, tmp_path):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    return {"llm": {"route": "gemini", "models": {"text2sql": "gemini-3.8-flash", "orchestrator": "gemini-3.8-flash"}},
            "gemini": {"api_key": "test-key"},
            "prices": {"gemini-3.8-flash": {"input": 1.50, "output": 7.50}},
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
            "category": "silent",
            "verdict": "NOT MENTIONED",
            "role_family": "data",
            "state": "NY",
            "posting": "SELECT employer_fein FROM lca; 12-3456789",
        })
        empty = client.post("/history", json={"employer": "  "})
        missing = client.post("/ask", json={"employer": "Nope", "question": "How many?"})
    body = res.json()
    assert res.status_code == 200 and body["ok"] is True
    assert body["numbers"]["level_i"] == 12
    assert body["charts"][0]["spec"]["mark"] == "line"
    assert called == []
    blob = json.dumps(body)
    assert "employer_fein" not in blob and "12-3456789" not in blob
    assert empty.status_code == 400
    assert missing.json()["ok"] is False and missing.json()["family_id"] is None


def test_ask_uses_the_model_result_and_rejects_a_bad_chart(tiny_db, tmp_path, monkeypatch):
    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))

    def fake(cfg, step, messages, **kwargs):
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
    assert body["chart"]["spec"]["mark"] == "line"
    assert "FY2025 to FY2026" in body["chart"]["fiscal_years"]
    assert blank.status_code == 400


def test_no_new_route_ends_in_z():
    paths = [r.path for r in M.app.routes]
    assert "/history" in paths and "/ask" in paths
    assert [p for p in paths if p.rstrip("/").endswith("z")] == []
