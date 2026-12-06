"""The deploy build checks a saved card and one CLOSED posting after Cloud Run is up."""
from app.config import ROOT


def test_post_deploy_smoke_checks_a_saved_card_and_the_sdl_posting():
    text = (ROOT / "cloudbuild.yaml").read_text(encoding="utf-8")
    assert "id: smoke" in text
    assert "/demo-cards/closed" in text
    assert "sdl_ml_llm_intern.txt" in text
    assert '"situation": "CPT"' in text
    assert "CLOSED" in text
