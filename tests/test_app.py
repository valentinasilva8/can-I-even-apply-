"""Smoke app /healthz (D-038, D-043, D-046)."""
from fastapi.testclient import TestClient

import app.main as M
from app import smoke


def test_healthz_reports_db_and_no_config_values(tiny_db, tmp_path, monkeypatch):
    version = tmp_path / "DB_VERSION"
    version.write_text("# c\nobject: lca-test.db.gz\nsha256: abc\n")
    cfg = {"llm": {"route": "vertex_ai", "vertex_project": "p-secret-looking", "models": {}},
           "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
           "smoke": {"llm_check_on_startup": False}}
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as c:
        body = c.get("/healthz").json()
    assert body["ok"] is True and body["lca_rows"] == 18 and body["db_version"] == "lca-test.db.gz"
    assert body["config_source"] == "in-image" and body["config_loaded"] is True
    assert "p-secret-looking" not in str(body)


def test_llm_checks_report_failure_without_crashing(monkeypatch):
    import litellm

    def boom(**kw):
        raise RuntimeError("no credentials")

    monkeypatch.setattr(litellm, "completion", boom)
    monkeypatch.setattr(litellm, "embedding", boom)
    cfg = {"llm": {"route": "vertex_ai", "vertex_project": "p", "models": {"chat": "c", "embedding": "e"}}}
    out = smoke.run_llm_checks(cfg)
    assert out["chat"]["ok"] is False and out["chat"]["error"] == "RuntimeError"
    assert out["embedding"]["ok"] is False


def test_llm_checks_success_path(monkeypatch):
    import litellm

    class R:
        def __init__(self, **kw):
            self.choices = [type("C", (), {"message": type("M", (), {"content": "OK"})()})()]
            self.data = [{"embedding": [0.1] * 8}]
    calls = []
    monkeypatch.setattr(litellm, "completion", lambda **kw: calls.append(kw) or R())
    monkeypatch.setattr(litellm, "embedding", lambda **kw: calls.append(kw) or R())
    cfg = {"llm": {"route": "vertex_ai", "vertex_project": "p", "vertex_location": "global",
                   "models": {"chat": "gemini-3.8-flash", "embedding": "gemini-embedding-2"}}}
    out = smoke.run_llm_checks(cfg)
    assert out["chat"]["ok"] and out["chat"]["replied_ok"] and out["embedding"]["dimensions"] == 8
    assert calls[0]["model"] == "vertex_ai/gemini-3.8-flash" and calls[0]["vertex_location"] == "global"
    assert "api_key" not in calls[0]
