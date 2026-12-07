"""Deterministic verdict combiner. The last guardrail before a label is shown.

Rules covered here, and in tests:
- a hard-block rule can never produce OPEN
- a rule finding and an LLM finding that disagree produce UNCLEAR (D-068)
- a restriction that comes only from a platform field is never CLOSED (D-069)
- a platform field can open a posting when employer text does not contradict it (D-081)
- work authorization does not contradict a sponsorship badge
- a silent posting, including preferred clearance (D-072), is NOT MENTIONED (D-077)
- history never changes that verdict
- excludes_f1_students is CLOSED (employer text only; a platform field cannot close)
- no_sponsorship_offered is OPEN WITH RISK, with the D-031 situation notes
"""
from dataclasses import dataclass

from app.pipeline.classifier import Classification
from app.pipeline.prescan import Prescan

OPEN = "OPEN"
OPEN_RISK = "OPEN WITH RISK"
CLOSED = "CLOSED"
UNCLEAR = "UNCLEAR"
NOT_MENTIONED = "NOT MENTIONED"
VERDICTS = (OPEN, OPEN_RISK, CLOSED, UNCLEAR, NOT_MENTIONED)

# First sentence on a NOT MENTIONED card. The history sentence is added when the numbers exist.
NOT_MENTIONED_LEAD = "This posting doesn't mention sponsorship, OPT, or CPT."

# Wording from D-031 for OPT and STEM OPT.
SHORT_TERM_NOTE = (
    "You could start on OPT, but they say they will not sponsor, "
    "so the job would likely end when OPT ends."
)
# Wording for the CPT return-offer warning (D-031 names the warning, D-071 accepts this sentence).
RETURN_OFFER_NOTE = (
    "You could do this internship on CPT, but they say they will not sponsor, "
    "so a return offer would be at risk."
)
EXCLUDES_NOTE = "This posting excludes students on F-1 visas (including OPT and CPT)"
NO_SPONSOR_CARD = (
    "You can likely work here on OPT or CPT, but they will not sponsor an H-1B later."
)
PLATFORM_WELCOME_NOTE = "This welcome comes only from the platform's AI summary."


def not_mentioned_context(n, role_family, state, years) -> str:
    """Card sentence for a silent posting. History is context. It is not the verdict (D-077)."""
    return (
        f"{NOT_MENTIONED_LEAD} For context, this company filed {n} entry-level (Level I) H-1Bs "
        f"for {role_family} in {state} in {years}."
    )


@dataclass(frozen=True)
class Verdict:
    verdict: str
    tag: str = ""
    note: str = ""
    reason: str = ""
    evidence_source: str = ""
    history_strength: str = ""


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
    A welcome and an authorization line do not contradict each other (D-081).
    """
    if rule.hard_block and llm_category != "citizenship_or_clearance_required":
        return True
    if rule.category in ("", "silent"):
        return False
    if llm_category in ("", "silent"):
        return True
    if {rule.category, llm_category} == {"explicitly_welcomes", "authorized_to_work_only"}:
        return False
    return rule.category != llm_category


def _welcome_source(rule: Prescan, llm: Classification | None) -> str:
    """Source of the welcome. Employer text wins when both sides welcome."""
    sources = []
    if rule.category == "explicitly_welcomes":
        sources.append(rule.evidence_source)
    if llm is not None and _llm_effective(llm) == "explicitly_welcomes":
        sources.append(llm.evidence_source)
    if "employer_text" in sources:
        return "employer_text"
    if "platform_field" in sources:
        return "platform_field"
    return "none"


def _copy(current: Verdict, **changes) -> Verdict:
    data = {
        "verdict": current.verdict,
        "tag": current.tag,
        "note": current.note,
        "reason": current.reason,
        "evidence_source": current.evidence_source,
        "history_strength": current.history_strength,
    }
    data.update(changes)
    return Verdict(**data)


def _clamp(verdict: Verdict, rule: Prescan) -> Verdict:
    """Hard block never OPEN. Platform-field-only (or unknown source) never CLOSED."""
    if verdict.verdict == CLOSED and verdict.evidence_source != "employer_text":
        return _copy(verdict, verdict=UNCLEAR, reason="platform_field_not_closed")
    if rule.hard_block and verdict.verdict == OPEN:
        return _copy(verdict, verdict=UNCLEAR, reason="hard_block_not_open")
    return verdict


def _from_category(category: str, situation: str, history_strength: str, source: str) -> Verdict:
    strength = history_strength or ""
    if category == "citizenship_or_clearance_required":
        return Verdict(CLOSED, "", "", "hard_block_closed", source)
    if category == "excludes_f1_students":
        return Verdict(CLOSED, "", EXCLUDES_NOTE, "excludes_f1", source)
    if category == "no_sponsorship_offered":
        if situation == "CPT":
            return Verdict(OPEN_RISK, "return-offer warning", f"{NO_SPONSOR_CARD} {RETURN_OFFER_NOTE}",
                           "d031_return_offer", source, strength)
        if situation in ("OPT", "STEM OPT"):
            return Verdict(OPEN_RISK, "short-term only", f"{NO_SPONSOR_CARD} {SHORT_TERM_NOTE}",
                           "d031_short_term", source, strength)
        return Verdict(UNCLEAR, "", "", "situation_missing", source)
    if category == "authorized_to_work_only":
        return Verdict(OPEN_RISK, "", "", "authorized_to_work_only", source, strength)
    if category == "explicitly_welcomes":
        note = PLATFORM_WELCOME_NOTE if source == "platform_field" else ""
        return Verdict(OPEN, "", note, "explicit_welcome", source)
    # Silent, including preferred clearance treated as silent (D-072).
    # Always NOT MENTIONED. History is context on the card and does not change the verdict (D-077).
    return Verdict(NOT_MENTIONED, "", NOT_MENTIONED_LEAD, "not_mentioned", source, strength)


def combine(rule: Prescan, llm: Classification | None, situation: str, history_strength: str,
            role_type: str = "", runs_disagree: bool = False, history_needed: bool = False,
            employer_found: bool = True) -> Verdict:
    """Combine one pre-scan with one classifier output.

    role_type is recorded by the caller. D-071 follows the student's situation, not the role type.
    runs_disagree is the 3-run check (D-033). history_needed plus a missing employer is UNCLEAR
    only when the verdict would have depended on history. A silent posting never does (D-077).
    """
    del role_type
    if llm is not None and llm.parse_error:
        # A failed model call is UNCLEAR, not CLOSED, and still never OPEN (D-075).
        return _clamp(Verdict(UNCLEAR, "", "", "parse_error", rule.evidence_source), rule)
    if runs_disagree:
        return _clamp(Verdict(UNCLEAR, "", "", "runs_disagree", rule.evidence_source), rule)
    if llm is None:
        category = rule.category
        source = _source(rule, None)
        if category != "silent" and history_needed and not employer_found:
            return Verdict(UNCLEAR, "", "", "employer_not_found", source)
        return _clamp(_from_category(category, situation, history_strength, source), rule)
    effective = _llm_effective(llm)
    source = _source(rule, llm)
    if _disagrees(rule, effective):
        return _clamp(Verdict(UNCLEAR, "", "", "rule_llm_disagree", source), rule)
    if {rule.category, effective} == {"explicitly_welcomes", "authorized_to_work_only"}:
        # Authorization does not contradict a sponsorship welcome (D-081).
        category = "explicitly_welcomes"
        source = _welcome_source(rule, llm)
    elif rule.category not in ("", "silent"):
        category = rule.category
    else:
        category = effective or "silent"
    if category != "silent" and history_needed and not employer_found:
        return Verdict(UNCLEAR, "", "", "employer_not_found", source)
    return _clamp(_from_category(category, situation, history_strength, source), rule)
