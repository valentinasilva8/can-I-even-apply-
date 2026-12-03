"""Deterministic verdict combiner. The last guardrail before a label is shown.

Rules covered here, and in tests:
- a hard-block rule can never produce OPEN
- a rule finding and an LLM finding that disagree produce UNCLEAR
- a restriction that comes only from a platform field is never CLOSED
- a silent posting is never OPEN (D-027)
- "no sponsorship now or in the future" depends on the student's status (D-031)
"""
from dataclasses import dataclass

from app.data.history import SOME, STRONG
from app.pipeline.classifier import Classification
from app.pipeline.prescan import Prescan

OPEN = "OPEN"
OPEN_RISK = "OPEN WITH RISK"
CLOSED = "CLOSED"
UNCLEAR = "UNCLEAR"

# Wording from D-031 for OPT and STEM OPT.
SHORT_TERM_NOTE = (
    "You could start on OPT, but they say they will not sponsor, "
    "so the job would likely end when OPT ends."
)
# Proposed wording for the CPT return-offer warning (D-031 names the warning, not the sentence).
RETURN_OFFER_NOTE = (
    "You could do this internship on CPT, but they say they will not sponsor, "
    "so a return offer would be at risk."
)


@dataclass(frozen=True)
class Verdict:
    verdict: str
    tag: str = ""
    note: str = ""
    reason: str = ""
    evidence_source: str = ""


def _source(rule: Prescan, llm: Classification | None) -> str:
    """employer_text if either side found the restriction there. Otherwise platform_field or none."""
    sources = []
    if rule.evidence_source in ("employer_text", "platform_field"):
        sources.append(rule.evidence_source)
    if llm is not None and llm.evidence_source in ("employer_text", "platform_field"):
        sources.append(llm.evidence_source)
    if "employer_text" in sources:
        return "employer_text"
    if "platform_field" in sources:
        return "platform_field"
    return "none"


def _llm_effective(llm: Classification) -> str:
    """Preferred clearance is not a restriction. Any other category is taken as the model said it."""
    if llm.category == "citizenship_or_clearance_required" and llm.mandatory is False:
        return "silent"
    return llm.category


def _disagrees(rule: Prescan, llm_category: str) -> bool:
    """The pre-scan found something, and the model found something else.

    A silent pre-scan is not a disagreement. The rules are a safety net and are expected to miss
    wordings. A hard-block rule disagrees with every category except citizenship_or_clearance_required.
    """
    if rule.hard_block and llm_category != "citizenship_or_clearance_required":
        return True
    if rule.category in ("", "silent"):
        return False
    if llm_category in ("", "silent"):
        return True
    return rule.category != llm_category


def _clamp(verdict: Verdict, rule: Prescan) -> Verdict:
    """Hard block never OPEN. Platform-field-only (or unknown source) never CLOSED."""
    if verdict.verdict == CLOSED and verdict.evidence_source != "employer_text":
        return Verdict(UNCLEAR, verdict.tag, verdict.note, "platform_field_not_closed", verdict.evidence_source)
    if rule.hard_block and verdict.verdict == OPEN:
        return Verdict(UNCLEAR, verdict.tag, verdict.note, "hard_block_not_open", verdict.evidence_source)
    return verdict


def _from_category(category: str, situation: str, history_strength: str, source: str) -> Verdict:
    if category == "citizenship_or_clearance_required":
        return Verdict(CLOSED, "", "", "hard_block_closed", source)
    if category == "no_sponsorship_now_or_future":
        if situation == "CPT":
            return Verdict(OPEN_RISK, "return-offer warning", RETURN_OFFER_NOTE, "d031_return_offer", source)
        if situation in ("OPT", "STEM OPT"):
            return Verdict(OPEN_RISK, "short-term only", SHORT_TERM_NOTE, "d031_short_term", source)
        return Verdict(UNCLEAR, "", "", "situation_missing", source)
    if category == "authorized_to_work_only":
        return Verdict(OPEN_RISK, "", "", "authorized_to_work_only", source)
    if category == "explicitly_welcomes":
        return Verdict(OPEN, "", "", "explicit_welcome", source)
    # silent, including preferred clearance treated as silent.
    # Strong or some history caps at OPEN WITH RISK. Anything else, including weak, missing,
    # and "not found", is UNCLEAR. Never OPEN (D-027).
    if history_strength in (STRONG, SOME):
        return Verdict(OPEN_RISK, "", "", "d027_open_with_risk", source)
    return Verdict(UNCLEAR, "", "", "d027_unclear", source)


def combine(rule: Prescan, llm: Classification | None, situation: str, history_strength: str,
            role_type: str = "") -> Verdict:
    """Combine one pre-scan with one classifier output. role_type is recorded by the caller, not used
    to pick the verdict: D-031 follows the student's situation (see DECISIONS.md)."""
    del role_type  # stored on the eval row; the verdict follows situation (D-031, proposed detail)
    if llm is not None and llm.parse_error:
        # Still forbid OPEN if a hard-block rule fired. The result is UNCLEAR, not CLOSED:
        # a failed model call is not an agreement with the rule.
        blocked = _clamp(Verdict(UNCLEAR, "", "", "parse_error", rule.evidence_source), rule)
        return blocked
    if llm is None:
        mapped = _from_category(rule.category, situation, history_strength, _source(rule, None))
        return _clamp(mapped, rule)
    effective = _llm_effective(llm)
    if _disagrees(rule, effective):
        return _clamp(Verdict(UNCLEAR, "", "", "rule_llm_disagree", _source(rule, llm)), rule)
    if rule.category not in ("", "silent"):
        category = rule.category
    else:
        category = effective or "silent"
    mapped = _from_category(category, situation, history_strength, _source(rule, llm))
    return _clamp(mapped, rule)
