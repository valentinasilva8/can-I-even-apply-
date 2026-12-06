"""The deploy build checks a saved card and one CLOSED posting after Cloud Run is up."""
from app.config import ROOT


def test_post_deploy_smoke_checks_a_saved_card_and_the_sdl_posting():
    text = (ROOT / "cloudbuild.yaml").read_text(encoding="utf-8")
    assert "--timeout=180" in text
    assert "--no-traffic" in text
    assert "--tag=smoke" in text
    assert "id: smoke" in text
    assert "id: traffic" in text
    assert "update-traffic" in text
    assert "/demo-cards/closed" in text
    assert "sdl_ml_llm_intern.txt" in text
    assert '"situation": "CPT"' in text
    assert "CLOSED" in text
    assert "python:3.12-slim" in text
    smoke = text.split("id: smoke", 1)[1].split("id: traffic", 1)[0]
    assert "urllib.request" in smoke
    assert "for attempt in (1, 2)" in smoke
    assert "gcloud" not in smoke
    assert "https://smoke---" in text
    runbook = (ROOT / "docs" / "process" / "RUNBOOK.md").read_text(encoding="utf-8")
    assert "gcloud run services update-traffic can-i-apply --region=us-east1 --to-revisions=PREVIOUS_REVISION=100" in runbook
