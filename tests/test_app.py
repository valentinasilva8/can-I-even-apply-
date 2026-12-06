"""Smoke app /health (D-038, D-043, D-046, D-064)."""
import pytest
from fastapi.testclient import TestClient

import app.main as M
from app import smoke


def _fresh_smoke():
    smoke.reset_state()


def test_health_reports_db_and_no_config_values(tiny_db, tmp_path, monkeypatch):
    _fresh_smoke()
    version = tmp_path / "DB_VERSION"
    version.write_text("# c\nobject: lca-test.db.gz\nsha256: abc\n")
    cfg = {"llm": {"route": "vertex_ai", "vertex_project": "p-secret-looking", "models": {}},
           "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
           "smoke": {"llm_check_on_startup": False}}
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as c:
        body = c.get("/health").json()
    assert body["ok"] is True and body["lca_rows"] == 18 and body["db_version"] == "lca-test.db.gz"
    assert body["config_source"] == "in-image" and body["config_loaded"] is True
    assert body["corpus"]["route"] == "vertex_ai"
    assert body["corpus"]["file"] == "embeddings.vertex.npy"
    assert body["corpus"]["route_matches"] is True
    assert "llm_check" not in body and "chat_ok" not in str(body)
    assert "p-secret-looking" not in str(body)


def test_no_route_ends_in_z():
    """Cloud Run's front end answers paths ending in "z" (/healthz, /readyz) itself with a 404 (D-064)."""
    paths = [r.path for r in M.app.routes]
    assert "/health" in paths
    assert [p for p in paths if p.rstrip("/").endswith("z")] == []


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
    assert calls[0]["timeout"] == smoke.SMOKE_TIMEOUT_SECONDS
    assert calls[1]["timeout"] == smoke.SMOKE_TIMEOUT_SECONDS
    assert "api_key" not in calls[0]


def _startup_cfg(tiny_db, tmp_path):
    version = tmp_path / "DB_VERSION"
    version.write_text("# c\nobject: lca-test.db.gz\nsha256: abc\n")
    return {"llm": {"route": "vertex_ai", "vertex_project": "p", "vertex_location": "global",
                    "models": {"chat": "gemini-3.8-flash", "embedding": "gemini-embedding-2"}},
            "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
            "smoke": {"llm_check_on_startup": True}}


class _Ok:
    def __init__(self):
        self.choices = [type("C", (), {"message": type("M", (), {"content": "OK"})()})()]
        self.data = [{"embedding": [0.1] * 8}]


def test_startup_checks_finish_before_health_and_health_does_not_call_again(tiny_db, tmp_path, monkeypatch):
    """The two calls run in the lifespan, before /health, and /health only reads the cache."""
    import litellm

    _fresh_smoke()
    calls = []
    monkeypatch.setattr(litellm, "completion", lambda **kw: calls.append(kw) or _Ok())
    monkeypatch.setattr(litellm, "embedding", lambda **kw: calls.append(kw) or _Ok())
    monkeypatch.setattr(M, "load_config", lambda: (_startup_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as c:
        after_startup = len(calls)
        body = c.get("/health").json()
        again = c.get("/health").json()
        after_health = len(calls)
    assert after_startup == 2 and after_health == 2
    assert {kw["timeout"] for kw in calls} == {15}
    assert body["ok"] is True and body["corpus"]["route_matches"] is True
    assert "llm_check" not in body and "chat_ok" not in body
    assert "llm_check" not in again and "chat_ok" not in again


def test_app_refuses_to_start_when_the_embedding_route_differs(tiny_db, tmp_path, monkeypatch):
    from app.rag.retrieve import CorpusError, assert_corpus_matches_route

    monkeypatch.setattr(M, "assert_corpus_matches_route", assert_corpus_matches_route)
    (tmp_path / "DB_VERSION").write_text("object: lca-test.db.gz\nsha256: abc\n")
    (tmp_path / "embeddings.vertex.npy").write_bytes(b"not-vertex-vectors")
    (tmp_path / "VERTEX_EMBEDDINGS_VERSION").write_text("route: gemini\n")
    cfg = {
        "llm": {"route": "vertex_ai", "models": {}},
        "data": {
            "db_path": str(tiny_db),
            "db_version_path": str(tmp_path / "DB_VERSION"),
            "corpus_dir": str(tmp_path),
        },
        "smoke": {"llm_check_on_startup": False},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    with pytest.raises(CorpusError, match="query route is vertex_ai"):
        with TestClient(M.app):
            pass


def test_startup_survives_llm_errors(tiny_db, tmp_path, monkeypatch):
    """A failed or broken smoke check must not stop the app, and /health still skips the API."""
    import litellm

    _fresh_smoke()
    calls = []

    def boom(**kw):
        calls.append(kw)
        raise TimeoutError("slow")

    monkeypatch.setattr(litellm, "completion", boom)
    monkeypatch.setattr(litellm, "embedding", boom)
    monkeypatch.setattr(M, "load_config", lambda: (_startup_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as c:
        body = c.get("/health").json()
        c.get("/health")
    assert body["ok"] is True and body["lca_rows"] == 18
    assert body["corpus"]["route_matches"] is True
    assert "llm_check" not in body and "chat_ok" not in body
    assert len(calls) == 2

    _fresh_smoke()

    def broken(cfg, timeout=15):
        raise RuntimeError("setup")

    monkeypatch.setattr(smoke, "run_llm_checks", broken)
    with TestClient(M.app) as c:
        body = c.get("/health").json()
    assert body["ok"] is True and "llm_check" not in body and "chat_ok" not in body
    assert len(calls) == 2
