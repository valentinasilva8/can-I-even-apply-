"""The comparison follow-up is a fixed aggregate. The model does not write the SQL."""
import json

from fastapi.testclient import TestClient

import app.main as M
from app.data.baselines import Baselines
from app.data.compare import answer_comparison


def _cfg(tiny_db, tmp_path):
    version = tmp_path / "DB_VERSION"
    version.write_text("object: lca-test.db.gz\nsha256: abc\n")
    return {
        "llm": {"route": "gemini", "models": {
            "text2sql": "gemini-3.8-flash", "orchestrator": "gemini-3.8-flash",
            "router": "gemini-3.5-flash-lite"}},
        "gemini": {"api_key": "test-key"},
        "prices": {
            "gemini-3.8-flash": {"input": 1.50, "output": 7.50},
            "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50},
        },
        "data": {"db_path": str(tiny_db), "db_version_path": str(version)},
        "smoke": {"llm_check_on_startup": False},
    }


def test_ask_comparison_uses_the_baseline_and_does_not_call_the_model(tiny_db, tmp_path, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("model")

    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    monkeypatch.setattr("app.llm.complete", boom)
    question = "How does Acme compare with other companies hiring data roles in New York?"
    with TestClient(M.app) as client:
        res = client.post("/ask", json={"employer": "Acme", "question": question})
    body = res.json()
    assert res.status_code == 200 and body["ok"] is True
    assert body["route"] == "compare"
    assert body["route_method"] == "keyword"
    assert body["note"] == (
        "Acme ranks 1st of 1 company filing for data roles in New York. "
        "It files about 6 H-1Bs a year there, and 100% of its filings were entry-level, "
        "compared with 100% for the group."
    )
    assert "GROUP BY" in body["sql"]
    assert "employer_fein" not in json.dumps(body)
    spec = body["chart"]["spec"]
    assert spec["mark"] == "bar"
    assert spec["title"] == "H-1B filings a year for data roles in New York"
    assert spec["encoding"]["x"]["type"] == "quantitative"
    assert spec["encoding"]["y"]["type"] == "nominal"
    assert spec["encoding"]["y"]["title"] is None
    assert spec["encoding"]["color"]["scale"]["range"] == ["#2F5D5B", "#B9C7C3"]
    assert spec["data"]["values"] == [
        {"employer": "Acme", "filings": 6, "series": "This employer"},
    ]


def test_comparison_adds_the_employer_when_they_are_outside_the_top_10():
    index = {("NY", "15-2051"): []}
    id_by_name = {}
    for i in range(12):
        name = f"Company {i:02d}"
        id_by_name[name] = i + 1
        index[("NY", "15-2051")].append((i + 1, 100 - i, 10))
    baselines = Baselines([2025, 2026], {}, [], 0, 0, id_by_name, index, [2025, 2026])
    question = "How does Company 11 compare with other companies hiring data roles in New York?"
    body = answer_comparison(baselines, "Company 11", question)
    assert body["note"] == (
        "Company 11 ranks 12th of 12 companies filing for data roles in New York. "
        "It files about 45 H-1Bs a year there, and 11% of its filings were entry-level, "
        "compared with 11% for the group."
    )
    values = body["chart"]["spec"]["data"]["values"]
    assert len(values) == 11
    assert values[-1]["employer"] == "Company 11" or any(
        row["employer"] == "Company 11" and row["series"] == "This employer" for row in values
    )
    highlighted = [row for row in values if row["series"] == "This employer"]
    assert highlighted == [{"employer": "Company 11", "filings": 44.5, "series": "This employer"}]
    assert "Company 11" not in [row["employer"] for row in values[:10]] or len(values) == 11
    names = [row["employer"] for row in values]
    assert names.count("Company 11") == 1
    assert "Company 00" in names and "Company 10" not in names
    order = body["chart"]["spec"]["encoding"]["y"]["sort"]
    assert order[0] == "Company 00" and order[-1] == "Company 11"


def test_singular_yearly_filings_and_a_missing_company(tiny_db, tmp_path, monkeypatch):
    monkeypatch.setattr(M, "load_config", lambda: (_cfg(tiny_db, tmp_path), M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as client:
        beta = client.post("/ask", json={
            "employer": "Beta Inc",
            "question": "How does Beta Inc compare with other companies hiring data roles in Texas?",
        }).json()
        missing = client.post("/ask", json={
            "employer": "Acme",
            "question": "How does Acme compare with other companies hiring software roles in New York?",
        }).json()
    assert beta["note"] == (
        "Beta Inc ranks 1st of 1 company filing for data roles in Texas. "
        "It files about 1 H-1B a year there, and 100% of its filings were entry-level, "
        "compared with 100% for the group."
    )
    assert missing["note"] == "No company has certified H-1B filings for software roles in New York."
    assert missing["chart"]["spec"]["data"]["values"] == [
        {"employer": "Acme", "filings": 0, "series": "This employer"},
    ]
