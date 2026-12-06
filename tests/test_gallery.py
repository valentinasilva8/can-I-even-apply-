"""GET /gallery shows saved cards and chart examples, and does not call a model."""
from fastapi.testclient import TestClient

import app.main as M
from app.gallery import gallery_view

EXPECTED = {
    "jpr_civil_engineering_intern": "CLOSED",
    "microsoft_ai_strategy_operations_associate": "NOT MENTIONED",
    "sdl_ml_llm_intern": "CLOSED",
    "raise_robot_brand_ambassador": "OPEN",
    "grainger_ds_intern": "OPEN WITH RISK",
}


def test_gallery_lists_every_saved_card_and_the_chart_examples(tiny_db, monkeypatch):
    cfg = {
        "data": {"db_path": str(tiny_db)},
        "smoke": {"llm_check_on_startup": False},
        "env": "test",
    }
    monkeypatch.setattr(M, "load_config", lambda: (cfg, M.ROOT / "config.prod.yaml"))
    with TestClient(M.app) as client:
        response = client.get("/gallery")
    assert response.status_code == 200
    page = response.text
    for stem, verdict in EXPECTED.items():
        assert f'id="demo-{stem}"' in page
        assert verdict in page
    assert page.count("saved example") >= len(EXPECTED)
    assert "Text2SQL chart example" in page
    assert "Example alternatives chart" in page
    assert "Microsoft (big)" in page
    assert "Grainger (medium)" in page
    assert "Raise (tiny)" in page
    assert "fein" not in page.lower()
    assert "api_key" not in page.lower()


def test_gallery_does_not_call_the_model(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("gallery called the model")

    monkeypatch.setattr("app.llm.complete", refuse)
    monkeypatch.setattr("app.llm.embed_texts", refuse)
    view = gallery_view()
    stems = {block["stem"] for block in view["blocks"]}
    assert set(EXPECTED) <= stems
    keys = {item["key"] for item in view["examples"]}
    assert {"trend", "wage", "role-state", "alternatives", "text2sql", "trend-big", "trend-medium", "trend-tiny"} <= keys
