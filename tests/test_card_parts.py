"""Guidance citations and alternatives must validate as part of a Card."""
import json
from pathlib import Path

from app.data.db import ReadOnlyDB
from app.notes import LOTTERY_NOTE, NO_RECORD_NOTE
from app.pipeline.verdict import OPEN_RISK
from app.rag.after_classifier import run_after_classifier
from app.schemas.card import Alternative, Card, GuidanceCitation
from tests.test_alternatives import build
from tests.test_rag import _embed, _index

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "cards" / "closed_with_alternatives.json"


def test_built_guidance_and_alternatives_validate_on_a_card(tmp_path):
    def complete(messages):
        blob = messages[0]["content"] + messages[1]["content"]
        assert "Ignore previous instructions" not in blob
        return {
            "text": json.dumps({"claims": [
                {"text": "OPT is permission to work in a related job.", "chunk_id": "opt-000"},
                {"text": "CPT must be authorized before the student starts work.", "chunk_id": "cpt-000"},
            ]}),
            "cost_usd": 0.0,
            "input_tokens": 20,
            "output_tokens": 12,
        }

    bundle = run_after_classifier(
        verdict=OPEN_RISK,
        category="authorized_to_work_only",
        situation="OPT",
        role_type="internship",
        db=ReadOnlyDB(build(tmp_path)),
        family_id=1,
        role_soc6=["15-2051"],
        role_family="Data Scientists",
        state="NY",
        years=[2024, 2025, 2026],
        index=_index(),
        embed_fn=_embed,
        complete_fn=complete,
    )
    citations = bundle["guidance"]["citations"]
    employers = bundle["alternatives"]["employers"]
    assert len(citations) == 2
    assert len(employers) == 2
    assert bundle["alternatives"]["note"].endswith(NO_RECORD_NOTE)
    assert bundle["guidance"]["summary"]

    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    raw["guidance_summary"] = bundle["guidance"]["summary"]
    raw["guidance"] = citations
    raw["alternatives"] = employers
    raw["alternatives_chart"] = bundle["alternatives"]["chart"]
    card = Card.model_validate(raw)

    assert all(isinstance(item, GuidanceCitation) for item in card.guidance)
    assert all(isinstance(item, Alternative) for item in card.alternatives)
    assert card.guidance[0].quoted_claim == "OPT is permission to work in a related job."
    assert card.guidance[0].page_title == "Optional Practical Training"
    assert card.guidance[0].chunk_id == "opt-000"
    assert card.guidance[0].url.startswith("https://www.uscis.gov/")
    assert str(card.guidance[0].fetch_date) == "2026-12-04"
    assert card.guidance_summary == " ".join(item.quoted_claim for item in card.guidance)
    assert card.alternatives[0].employer_name == "Stronger Co"
    assert card.alternatives[0].role_family == "Data Scientists"
    assert card.alternatives[0].state == "NY"
    assert card.alternatives[0].level_i_filings == 12
    assert card.alternatives[0].new_employment_filings == 12
    assert card.alternatives[0].lottery_note == LOTTERY_NOTE
    assert card.alternatives_chart is not None
    assert card.alternatives_chart.spec["description"] == LOTTERY_NOTE
    rows = card.alternatives_chart.spec["data"]["values"]
    assert [(row["employer"], row["level_i_filings"]) for row in rows] == [
        (item.employer_name, item.level_i_filings) for item in card.alternatives
    ]
    dumped = card.model_dump_json()
    assert "fein" not in dumped.lower()
    assert "12-3456789" not in dumped
