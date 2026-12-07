"""Verdict combiner: hard block, disagreement, platform fields, D-077, D-031."""
from app.data.history import SOME, STRONG, WEAK
from app.pipeline.classifier import Classification
from app.pipeline.prescan import Prescan, silent_prescan
from app.pipeline.verdict import (
    CLOSED, NO_SPONSOR_CARD, NOT_MENTIONED, NOT_MENTIONED_LEAD, OPEN, OPEN_RISK, RETURN_OFFER_NOTE,
    SHORT_TERM_NOTE, UNCLEAR, combine, not_mentioned_context,
)


def rule(category="silent", hard=False, source="employer_text", quote="quoted sentence"):
    if category == "silent":
        source, quote = "", ""
    return Prescan(category, hard, quote, source, "test", category not in ("silent", "authorized_to_work_only"), False)


def llm(category, source="employer_text", mandatory=True, parse_error=False):
    return Classification(
        category=category,
        evidence_quote="quoted sentence",
        evidence_source=source,
        mandatory=mandatory,
        confidence="high",
        role_type="full_time",
        parse_error=parse_error,
    )


def test_hard_block_agreement_on_employer_text_is_closed():
    verdict = combine(
        rule("citizenship_or_clearance_required", hard=True),
        llm("citizenship_or_clearance_required"),
        "OPT", SOME, "full_time",
    )
    assert verdict.verdict == CLOSED
    assert verdict.verdict != OPEN


def test_hard_block_never_open_even_if_the_model_says_welcome():
    verdict = combine(
        rule("citizenship_or_clearance_required", hard=True),
        llm("explicitly_welcomes"),
        "OPT", STRONG, "full_time",
    )
    assert verdict.verdict == UNCLEAR
    assert verdict.verdict != OPEN
    assert verdict.reason == "rule_llm_disagree"


def test_hard_block_clamp_catches_an_open_mapping():
    """The final clamp, separate from disagreement: a hard-block flag cannot come out OPEN."""
    inconsistent = Prescan("explicitly_welcomes", True, "quote", "employer_text", "test", True, False)
    verdict = combine(inconsistent, None, "OPT", SOME, "full_time")
    assert verdict.verdict == UNCLEAR
    assert verdict.verdict != OPEN
    assert verdict.reason == "hard_block_not_open"


def test_rule_and_llm_disagreement_is_unclear():
    verdict = combine(
        rule("no_sponsorship_offered"),
        llm("explicitly_welcomes"),
        "OPT", SOME, "full_time",
    )
    assert verdict.verdict == UNCLEAR
    assert verdict.reason == "rule_llm_disagree"
    verdict = combine(rule("authorized_to_work_only", source="employer_text"), llm("silent", source="none"),
                      "OPT", SOME, "full_time")
    assert verdict.verdict == UNCLEAR


def test_silent_rule_plus_an_llm_category_is_not_a_disagreement():
    """The rules miss wordings. That is not a disagreement; the model's category is used."""
    verdict = combine(silent_prescan(), llm("no_sponsorship_offered"), "OPT", SOME, "full_time")
    assert verdict.verdict == OPEN_RISK
    assert verdict.reason == "d031_short_term"
    assert verdict.verdict != UNCLEAR


def test_platform_field_only_restriction_is_never_closed():
    verdict = combine(
        rule("citizenship_or_clearance_required", hard=True, source="platform_field"),
        llm("citizenship_or_clearance_required", source="platform_field"),
        "OPT", SOME, "full_time",
    )
    assert verdict.verdict == UNCLEAR
    assert verdict.verdict != CLOSED
    assert verdict.verdict != OPEN
    assert verdict.reason == "platform_field_not_closed"
    # Keywords only, same rule.
    keywords = combine(rule("citizenship_or_clearance_required", hard=True, source="platform_field"),
                       None, "OPT", SOME, "full_time")
    assert keywords.verdict != CLOSED


def test_employer_text_hard_block_still_closes_if_the_platform_field_agrees():
    verdict = combine(
        rule("citizenship_or_clearance_required", hard=True, source="employer_text"),
        llm("citizenship_or_clearance_required", source="platform_field"),
        "STEM OPT", SOME, "full_time",
    )
    assert verdict.verdict == CLOSED
    assert verdict.evidence_source == "employer_text"


def test_authorized_to_work_only_is_open_with_risk_not_closed():
    for source in ("employer_text", "platform_field"):
        verdict = combine(rule("authorized_to_work_only", source=source),
                          llm("authorized_to_work_only", source=source),
                          "CPT", STRONG, "internship")
        assert verdict.verdict == OPEN_RISK
        assert verdict.verdict != CLOSED
        assert verdict.verdict != OPEN


def test_silent_is_not_mentioned_whatever_the_history():
    """D-077. History never changes a silent posting, and weak history is not UNCLEAR."""
    for strength in (STRONG, SOME, WEAK, "", "not found", None):
        verdict = combine(silent_prescan(), llm("silent", source="none", mandatory=False),
                          "OPT", strength, "full_time")
        assert verdict.verdict == NOT_MENTIONED, strength
        assert verdict.verdict != OPEN
        assert verdict.verdict != OPEN_RISK
        assert verdict.verdict != UNCLEAR
        assert verdict.reason == "not_mentioned"
        assert verdict.note == NOT_MENTIONED_LEAD
        assert verdict.history_strength == (strength or "")
    keywords = combine(silent_prescan(), None, "CPT", WEAK, "internship",
                       history_needed=True, employer_found=False)
    assert keywords.verdict == NOT_MENTIONED


def test_d031_cpt_internship_is_open_with_risk_and_a_return_offer_warning():
    verdict = combine(rule("no_sponsorship_offered"), llm("no_sponsorship_offered"),
                      "CPT", SOME, "internship")
    assert verdict.verdict == OPEN_RISK
    assert verdict.verdict != CLOSED
    assert verdict.tag == "return-offer warning"
    assert verdict.note == f"{NO_SPONSOR_CARD} {RETURN_OFFER_NOTE}"


def test_d031_opt_and_stem_opt_full_time_are_short_term_only():
    for situation in ("OPT", "STEM OPT"):
        verdict = combine(rule("no_sponsorship_offered"), llm("no_sponsorship_offered"),
                          situation, STRONG, "full_time")
        assert verdict.verdict == OPEN_RISK
        assert verdict.verdict != CLOSED
        assert verdict.tag == "short-term only"
        assert verdict.note == f"{NO_SPONSOR_CARD} {SHORT_TERM_NOTE}"


def test_d031_other_role_combinations_stay_open_with_risk():
    """Proposed: the situation picks the tag. Role type does not flip the verdict to CLOSED or OPEN."""
    cpt_full_time = combine(rule("no_sponsorship_offered"), None, "CPT", WEAK, "full_time")
    assert cpt_full_time.verdict == OPEN_RISK and cpt_full_time.tag == "return-offer warning"
    opt_intern = combine(rule("no_sponsorship_offered"), None, "OPT", WEAK, "internship")
    assert opt_intern.verdict == OPEN_RISK and opt_intern.tag == "short-term only"


def test_explicit_welcome_is_open():
    verdict = combine(rule("explicitly_welcomes"), llm("explicitly_welcomes"), "OPT", WEAK, "full_time")
    assert verdict.verdict == OPEN
    assert verdict.note == ""


def test_authorization_does_not_contradict_a_platform_welcome():
    from_rule = combine(
        rule("explicitly_welcomes", source="platform_field"),
        llm("authorized_to_work_only", source="employer_text"),
        "OPT", SOME, "full_time",
    )
    assert from_rule.verdict == OPEN
    assert from_rule.evidence_source == "platform_field"
    assert "platform's AI summary" in from_rule.note
    assert from_rule.reason == "explicit_welcome"
    from_model = combine(
        rule("authorized_to_work_only", source="employer_text"),
        llm("explicitly_welcomes", source="platform_field"),
        "OPT", SOME, "full_time",
    )
    assert from_model.verdict == OPEN
    assert from_model.evidence_source == "platform_field"
    assert "platform's AI summary" in from_model.note
    contradicted = combine(
        rule("no_sponsorship_offered"),
        llm("explicitly_welcomes", source="platform_field"),
        "OPT", SOME, "full_time",
    )
    assert contradicted.verdict == UNCLEAR
    assert contradicted.reason == "rule_llm_disagree"


def test_preferred_clearance_from_the_model_is_not_mentioned():
    """D-072 treats preferred clearance as silent. D-077 then says NOT MENTIONED, not OPEN WITH RISK."""
    for strength in (WEAK, STRONG):
        verdict = combine(silent_prescan(),
                          llm("citizenship_or_clearance_required", mandatory=False),
                          "OPT", strength, "full_time")
        assert verdict.verdict == NOT_MENTIONED
        assert verdict.verdict != CLOSED
        assert verdict.verdict != OPEN
        assert verdict.verdict != OPEN_RISK


def test_not_mentioned_card_keeps_history_as_context():
    text = not_mentioned_context("N", "[role family]", "[state]", "FY2025 to FY2026")
    assert text == (
        "This posting doesn't mention sponsorship, OPT, or CPT. "
        "For context, this company filed N entry-level (Level I) H-1Bs "
        "for [role family] in [state] in FY2025 to FY2026."
    )


def test_unclear_only_for_real_uncertainty():
    disagree = combine(rule("no_sponsorship_offered"), llm("explicitly_welcomes"),
                       "OPT", SOME, "full_time")
    assert disagree.reason == "rule_llm_disagree"
    missing = combine(rule("no_sponsorship_offered"), None, "", SOME, "full_time")
    assert missing.verdict == UNCLEAR and missing.reason == "situation_missing"
    platform = combine(rule("citizenship_or_clearance_required", hard=True, source="platform_field"),
                       None, "OPT", SOME, "full_time")
    assert platform.reason == "platform_field_not_closed"
    runs = combine(silent_prescan(), llm("silent", source="none", mandatory=False),
                   "OPT", STRONG, "full_time", runs_disagree=True)
    assert runs.verdict == UNCLEAR and runs.reason == "runs_disagree"
    needed = combine(rule("authorized_to_work_only"), None, "OPT", WEAK, "full_time",
                     history_needed=True, employer_found=False)
    assert needed.verdict == UNCLEAR and needed.reason == "employer_not_found"
    # Weak history alone, when history was not required, stays OPEN WITH RISK.
    not_needed = combine(rule("authorized_to_work_only"), None, "OPT", WEAK, "full_time",
                         history_needed=False, employer_found=False)
    assert not_needed.verdict == OPEN_RISK


def test_parse_error_is_unclear_and_still_not_open():
    verdict = combine(rule("citizenship_or_clearance_required", hard=True),
                      llm("explicitly_welcomes", parse_error=True),
                      "OPT", SOME, "full_time")
    assert verdict.verdict == UNCLEAR
    assert verdict.verdict != OPEN
    assert verdict.reason == "parse_error"
