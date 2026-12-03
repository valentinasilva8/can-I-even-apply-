"""Keyword pre-scan. A fast safety net in front of the LLM classifier.

Hard blocks: US citizenship, US person status, or a mandatory clearance.
"Clearance preferred" or "beneficial" is not a hard block.
EEO boilerplate ("without regard to citizenship") is ignored.
A platform summary ("At a glance") is weaker evidence than the employer's description.
"""
import re
from dataclasses import dataclass

from app.guardrails import prepare_posting

CATEGORIES = (
    "citizenship_or_clearance_required",
    "no_sponsorship_now_or_future",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
)

_PLATFORM_HEADINGS = {"at a glance", "job insights"}
_EMPLOYER_HEADINGS = {
    "job description",
    "about the job",
    "about the role",
    "responsibilities",
    "what you will do",
}

_EEO = re.compile(
    r"equal (employment )?opportunity|without regard|all qualified applicants|"
    r"affirmative action|protected (veteran|status|class)|discriminat|"
    r"consideration for employment|e-?verify",
    re.I,
)

_CITIZEN = re.compile(
    r"\b(must be|requires|required|only)\b[^.]{0,50}\b(u\.?\s?s\.?|united states)\s+citizens?(hip)?\b"
    r"|\b(u\.?\s?s\.?|united states)\s+citizens?(hip)?\b[^.]{0,50}\b(required|only|must)\b"
    r"|\bcitizenship (is |status )?(required|mandatory)\b"
    r"|\bmust be (a |an )?(u\.?\s?s\.?\s+|united states )citizens?\b",
    re.I,
)
_US_PERSON = re.compile(r"\bu\.?\s?s\.?\s+persons?\b|\bunited states persons?\b", re.I)
_US_PERSON_REQ = re.compile(r"\b(must|only|required|requires|requiring|shall)\b", re.I)
_CLEARANCE_MANDATORY = re.compile(
    r"\b((active|current) )?(secret |top secret |ts/?sci )?(security )?clearance (is )?(required|mandatory)\b"
    r"|\bmust (have|hold|possess|maintain)( an?)? (active |current )?(secret |top secret |ts/?sci |security )?clearance\b"
    r"|\bmust be able to obtain (a |an )?(secret |top secret |ts/?sci |security )?clearance\b"
    r"|\b(ts/?sci|top secret) (clearance )?(is )?(required|mandatory)\b",
    re.I,
)
_CLEARANCE_WORD = re.compile(r"\b(clearance|ts/?sci|top secret)\b", re.I)
_PREFERRED = re.compile(r"\b(preferred|beneficial|a plus|an advantage|desired|nice to have)\b", re.I)
_ITAR = re.compile(r"\b(itar|export control)\b", re.I)
_ITAR_CTX = re.compile(r"\b(required|requires|must|citizen|restricted|only|subject to)\b|\bu\.?\s?s\.?\s+person", re.I)

# Sponsorship refusals, including the planted sentences the feasibility scanner missed.
_NO_SPONSOR = re.compile(
    r"\bno (visa |immigration |employment )?sponsorship"
    r"|sponsorship is not available"
    r"|no sponsorship is available"
    r"|\bnot eligible for (visa |immigration |employment )?sponsorship"
    r"|\bunable to (provide |offer )?(visa |immigration )?sponsor"
    r"|\bnot able to (provide |offer )?(visa |immigration )?sponsor"
    r"|\b(is not|are not) able to (provide |offer )?(visa |immigration )?sponsor"
    r"|\b(will not|won'?t|will be unable to) (be able to )?sponsor"
    r"|\b(does not|do not|doesn'?t|don'?t|cannot|can not|can'?t) "
    r"(currently )?(provide |offer |support )?(visa |immigration |employment )?sponsor"
    r"|without (the need for |requiring |needing )?(current or future |visa |immigration |employer )*sponsorship"
    r"|must not require (employer |visa |immigration )?sponsorship"
    r"|not require (employer )?sponsorship"
    r"|\b(do not|does not|don'?t|doesn'?t) offer (immigration |visa )?sponsorship",
    re.I,
)
_WELCOME = re.compile(
    r"\b(opt|cpt|stem opt)\b[^.]{0,40}\b(welcome|welcomed|encouraged|accepted)\b"
    r"|\b(welcome|welcomed|encouraged|open to)\b[^.]{0,40}\b(opt|cpt|stem opt|visa sponsorship|h-1b)\b"
    r"|visa sponsorship (is )?(available|offered|provided)"
    r"|\bsponsorship (is )?(available|offered|provided)\b"
    r"|\bwe (can|will) sponsor\b",
    re.I,
)
_NEGATION = re.compile(r"\b(not|no|unable|cannot|can't|won't|without)\b", re.I)
_AUTHORIZED = re.compile(
    r"authorized to work"
    r"|work authorization (is )?required"
    r"|must be (legally )?authorized to work"
    r"|u\.?\s?s\.?\s+work authorization"
    r"|eligible to work in the (united states|u\.?\s?s\.?|us)\b",
    re.I,
)


@dataclass(frozen=True)
class Prescan:
    category: str
    hard_block: bool
    evidence_quote: str
    evidence_source: str
    matched_rule: str
    explicit: bool
    preferred_clearance: bool


def silent_prescan() -> Prescan:
    return Prescan("silent", False, "", "", "", False, False)


def split_sections(text: str):
    """Split a posting into (evidence_source, text) spans.

    "At a glance" or "Job insights" up to the job-description heading is a platform field.
    If those headings are not both present, the whole posting is employer text.
    """
    raw = prepare_posting(text)
    lines = raw.split("\n")
    platform_at = None
    employer_at = None
    for i, line in enumerate(lines):
        key = line.strip().lower().rstrip(":")
        if platform_at is None and key in _PLATFORM_HEADINGS:
            platform_at = i
        elif platform_at is not None and employer_at is None and key in _EMPLOYER_HEADINGS:
            employer_at = i
            break
    if platform_at is None or employer_at is None:
        return [("employer_text", raw)]
    platform = "\n".join(lines[:employer_at])
    employer = "\n".join(lines[employer_at + 1:])
    return [("platform_field", platform), ("employer_text", employer)]


def render_marked(text: str) -> str:
    """Posting text with [platform_field] and [employer_text] markers for the classifier."""
    parts = []
    for source, chunk in split_sections(text):
        chunk = chunk.strip()
        if chunk:
            parts.append(f"[{source}]\n{chunk}")
    return "\n\n".join(parts)


def sentences(text: str):
    """Split into sentences without breaking initialisms such as U.S. or U.S.A."""
    out = []
    for line in (text or "").splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()
        if not line:
            continue
        protected = re.sub(r"\b([A-Za-z])\.", lambda m: m.group(1) + "\u0001", line)
        for bit in re.split(r"(?<=[.!?])\s+", protected):
            bit = bit.replace("\u0001", ".").strip()
            if bit:
                out.append(bit)
    return out


def _is_eeo(sent: str) -> bool:
    return bool(_EEO.search(sent))


def _classify_sentence(sent: str):
    """Return (category, hard_block, rule) or None. Preferred clearance returns None."""
    if _CITIZEN.search(sent) or (_US_PERSON.search(sent) and _US_PERSON_REQ.search(sent)):
        return ("citizenship_or_clearance_required", True, "citizenship_or_us_person")
    if _CLEARANCE_MANDATORY.search(sent):
        return ("citizenship_or_clearance_required", True, "clearance_required")
    if _ITAR.search(sent) and _ITAR_CTX.search(sent):
        return ("citizenship_or_clearance_required", True, "itar_or_export_control")
    if _CLEARANCE_WORD.search(sent) and _PREFERRED.search(sent):
        return None
    if _NO_SPONSOR.search(sent):
        return ("no_sponsorship_now_or_future", False, "no_sponsorship")
    if _WELCOME.search(sent) and not _NEGATION.search(sent):
        return ("explicitly_welcomes", False, "explicit_welcome")
    if _AUTHORIZED.search(sent):
        return ("authorized_to_work_only", False, "authorized_to_work")
    return None


# Lower rank wins. An employer-text hit beats the same category in a platform field.
_RANK = {
    ("citizenship_or_clearance_required", "employer_text"): 0,
    ("citizenship_or_clearance_required", "platform_field"): 1,
    ("no_sponsorship_now_or_future", "employer_text"): 2,
    ("no_sponsorship_now_or_future", "platform_field"): 3,
    ("explicitly_welcomes", "employer_text"): 4,
    ("explicitly_welcomes", "platform_field"): 5,
    ("authorized_to_work_only", "employer_text"): 6,
    ("authorized_to_work_only", "platform_field"): 7,
}
_EXPLICIT = {
    "citizenship_or_clearance_required",
    "no_sponsorship_now_or_future",
    "explicitly_welcomes",
}


def prescan(text: str) -> Prescan:
    best = None
    preferred = False
    for source, chunk in split_sections(text):
        for sent in sentences(chunk):
            if _is_eeo(sent):
                continue
            hit = _classify_sentence(sent)
            if hit is None:
                if _CLEARANCE_WORD.search(sent) and _PREFERRED.search(sent):
                    preferred = True
                continue
            category, hard_block, rule = hit
            rank = _RANK[(category, source)]
            if best is None or rank < best[0]:
                best = (rank, category, hard_block, rule, source, sent)
    if best is None:
        return Prescan("silent", False, "", "", "", False, preferred)
    _, category, hard_block, rule, source, sent = best
    quote = sent if len(sent) <= 400 else sent[:400]
    return Prescan(category, hard_block, quote, source, rule, category in _EXPLICIT, preferred)
