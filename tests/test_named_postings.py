"""Named checks on the full postings Valentina labeled."""
from pathlib import Path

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


def test_raise_employer_authorization_beats_a_platform_welcome():
    rule, verdict = _verdict("raise_robot_brand_ambassador.txt", "OPT")
    assert rule.category == "authorized_to_work_only"
    assert rule.evidence_source == "employer_text"
    assert rule.category != "explicitly_welcomes"
    assert verdict.verdict == OPEN_RISK
    assert verdict.verdict != OPEN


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


def test_ups_i9_list_and_opt_team_name_are_not_closed():
    rule, verdict = _verdict("ups_technology_intern_nj.txt", "CPT")
    assert rule.category == "authorized_to_work_only"
    assert rule.category != "citizenship_or_clearance_required"
    assert rule.category != "excludes_f1_students"
    assert verdict.verdict != CLOSED
