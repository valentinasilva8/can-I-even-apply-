"""Startup baselines: percentile, Level I share, and role-family rank. No model call."""
from fastapi.testclient import TestClient

import app.main as M


def test_tiny_database_baselines(tiny_db, monkeypatch):
    cfg = {
        "data": {"db_path": str(tiny_db)},
        "smoke": {"llm_check_on_startup": False},
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as client:
        acme = client.get("/baselines", params={"family": "Acme", "state": "NY", "soc": "15-2051"}).json()
        beta = client.get("/baselines", params={"family": "Beta Inc"}).json()
        missing = client.get("/baselines", params={"family": "Raise"}).json()
        empty_slice = client.get(
            "/baselines", params={"family": "Acme", "state": "NY", "soc": "15-1252"},
        ).json()
    assert acme["known"] is True
    assert acme["recent_years"] == [2025, 2026]
    assert acme["two_year_filings"] == 15
    assert acme["sponsors"] == 2
    assert acme["below"] == 1
    assert acme["level_i"] == 14
    assert acme["filings"] == 17
    assert acme["rank"] == 1
    assert acme["ranked_of"] == 1
    assert beta["two_year_filings"] == 2 and beta["below"] == 0
    assert missing["known"] is False and missing["below"] is None
    assert missing["filings"] == 17
    assert empty_slice["rank"] is None and empty_slice["ranked_of"] is None
