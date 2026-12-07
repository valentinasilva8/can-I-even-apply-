"""Named checks on the full postings Valentina labeled."""
from pathlib import Path

from app.pipeline.classifier import classify
from app.pipeline.prescan import prescan
from app.pipeline.verdict import CLOSED, NOT_MENTIONED, OPEN, OPEN_RISK, combine
from app.data.history import SOME

ROOT = Path(__file__).resolve().parents[1]
POSTINGS = ROOT / "data" / "examples" / "postings"


def _text(name):
    return (POSTINGS / name).read_text(encoding="utf-8")


def _verdict(name, situation):
    rule = prescan(_text(name))
    return rule, combine(rule, None, situation, SOME, "")


def test_space_dynamics_lab_employer_citizenship_closes():
    rule, verdict = _verdict("sdl_ml_llm_intern.txt", "CPT")
    assert rule.category == "citizenship_or_clearance_required"
    assert rule.evidence_source == "employer_text"
    assert rule.hard_block is True
    assert verdict.verdict == CLOSED


def test_sintel_employer_citizenship_closes_over_a_sponsorship_badge():
    rule, verdict = _verdict("sintel_technical_support_analyst.txt", "OPT")
    assert rule.category == "citizenship_or_clearance_required"
    assert rule.evidence_source == "employer_text"
    assert "reen" in rule.evidence_quote or "itizen" in rule.evidence_quote
    assert verdict.verdict == CLOSED


def test_raise_platform_badge_opens_when_employer_text_only_asks_for_authorization():
    rule, verdict = _verdict("raise_robot_brand_ambassador.txt", "OPT")
    assert rule.category == "explicitly_welcomes"
    assert rule.evidence_source == "platform_field"
    assert "Eligible for visa sponsorship" in rule.evidence_quote
    assert verdict.verdict == OPEN
    assert "platform's AI summary" in verdict.note


def test_other_badge_postings_still_follow_the_manifest():
    """A badge can open. Employer citizenship still closes. Employer silence stays a badge welcome."""
    for name in (
        "isa_hr_marketing_associate.txt",
        "proofpoint_hr_shared_services_intern.txt",
        "devoe_summer_analyst.txt",
    ):
        rule, verdict = _verdict(name, "OPT")
        assert rule.category == "explicitly_welcomes", name
        assert rule.evidence_source == "platform_field", name
        assert verdict.verdict == OPEN, name
        assert "platform's AI summary" in verdict.note
    rule, verdict = _verdict("bridgelegal_product_manager.txt", "OPT")
    assert rule.category == "explicitly_welcomes"
    assert rule.evidence_source == "employer_text"
    assert verdict.verdict == OPEN
    assert verdict.note == ""


def test_jones_petrie_rafinski_opt_cpt_exclusion_is_closed():
    rule, verdict = _verdict("jpr_civil_engineering_intern.txt", "CPT")
    assert rule.category == "excludes_f1_students"
    assert "OPT/CPT" in rule.evidence_quote
    assert verdict.verdict == CLOSED
    assert "excludes students on F-1" in verdict.note


def test_church_pension_group_no_sponsorship_is_open_with_risk():
    rule, verdict = _verdict("cpg_director_lead_data_scientist.txt", "OPT")
    assert rule.category == "no_sponsorship_offered"
    assert "does not sponsor" in rule.evidence_quote
    assert verdict.verdict == OPEN_RISK
    assert verdict.verdict != CLOSED
    assert "will not sponsor an H-1B later" in verdict.note


def test_clearwater_is_not_mentioned():
    rule, verdict = _verdict("clearwater_product_management_intern.txt", "CPT")
    assert rule.category == "silent"
    assert verdict.verdict == NOT_MENTIONED


def _eeo_quote(text):
    for line in text.splitlines():
        lowered = line.lower()
        if "citizenship" in lowered and ("without regard" in lowered or "equal employment" in lowered):
            return " ".join(line.split())
    raise AssertionError("expected an EEO line that names citizenship")


def _citizenship_completion(quote):
    import json

    body = {
        "category": "citizenship_or_clearance_required",
        "evidence_quote": quote,
        "evidence_source": "employer_text",
        "mandatory": True,
        "confidence": "high",
        "role_type": "full_time",
        "graduation_window": "",
        "return_offer_pipeline": False,
        "employer_name": "",
    }

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        return {"text": json.dumps(body), "cost_usd": 0.0, "latency_s": 0.0, "model": "fake",
                "input_tokens": 1, "output_tokens": 1}

    return fake


def test_microsoft_eeo_citizenship_is_not_mentioned():
    text = _text("microsoft_ai_strategy_operations_associate.txt")
    assert "immigration status" in text.lower()
    rule, verdict = _verdict("microsoft_ai_strategy_operations_associate.txt", "OPT")
    assert rule.category == "silent"
    assert verdict.verdict == NOT_MENTIONED
    quoted = classify({}, text, complete_fn=_citizenship_completion(_eeo_quote(text)))
    assert quoted.category == "silent"
    assert combine(rule, quoted, "OPT", SOME, "full_time").verdict == NOT_MENTIONED


def test_waymo_eeo_citizenship_is_not_mentioned():
    text = _text("waymo_safety_research_phd_intern.txt")
    assert "citizenship" in text.lower()
    rule, verdict = _verdict("waymo_safety_research_phd_intern.txt", "CPT")
    assert rule.category == "silent"
    assert verdict.verdict == NOT_MENTIONED
    quoted = classify({}, text, complete_fn=_citizenship_completion(_eeo_quote(text)))
    assert quoted.category == "silent"
    assert combine(rule, quoted, "CPT", SOME, "internship").verdict == NOT_MENTIONED


def test_ups_i9_list_and_opt_team_name_are_not_closed():
    rule, verdict = _verdict("ups_technology_intern_nj.txt", "CPT")
    assert rule.category == "authorized_to_work_only"
    assert rule.category != "citizenship_or_clearance_required"
    assert rule.category != "excludes_f1_students"
    assert verdict.verdict != CLOSED
