"""Keyword pre-scan. A fast safety net in front of the LLM classifier.

Hard blocks: US citizenship, US person status, or a mandatory clearance.
"Clearance preferred" or "beneficial" is not a hard block.
A sentence that names F-1, OPT, or CPT as excluded, or that rules out future
sponsorship, is excludes_f1_students. A refusal with neither of those is
no_sponsorship_offered.
EEO boilerplate ("without regard to citizenship") is ignored.
A platform summary ("At a glance") is weaker evidence than the employer's description.
"""
import re
from dataclasses import dataclass

from app.guardrails import prepare_posting

CATEGORIES = (
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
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
    r"|\bmust be (a |an )?(u\.?\s?s\.?\s+|united states )citizens?\b"
    r"|\bcitizenship or (a )?green card\b"
    r"|\bgreen card required\b",
    re.I,
)
_US_PERSON = re.compile(r"\bu\.?\s?s\.?\s+persons?\b|\bunited states persons?\b", re.I)
_US_PERSON_REQ = re.compile(r"\b(must|only|required|requires|requiring|shall)\b", re.I)
_CLEARANCE_MANDATORY = re.compile(
    r"\b((active|current) )?(secret |top secret |ts/?sci )?(security )?clearance (is )?(required|mandatory)\b"
    r"|\bmust (have|hold|possess|maintain)( an?)? (active |current )?(secret |top secret |ts/?sci |security )?clearance\b"
    r"|\bmust be able to obtain (a |an )?(secret |top secret |ts/?sci |security )?clearance\b"
    r"|\b(ts/?sci|top secret) (clearance )?(is )?(required|mandatory)\b"
    r"|\brequired:\s*(an? )?(active |current )?(secret |top secret |ts/?sci )?(security )?clearance\b"
    r"|\bsecurity clearance:\s*\w+\s*\(required\)"
    r"|\b(eligibility (and willingness )?to obtain|ability and willingness to obtain) "
    r"(a |an )?(u\.?s\.? |us )?security clearance\b",
    re.I,
)
_CLEARANCE_WORD = re.compile(r"\b(clearance|ts/?sci|top secret)\b", re.I)
_PREFERRED = re.compile(
    r"\b(preferred|beneficial|a plus|an advantage|desired|nice to have|not required)\b",
    re.I,
)
_ITAR = re.compile(r"\b(itar|export control)\b", re.I)
_ITAR_CTX = re.compile(r"\b(required|requires|must|citizen|restricted|only|subject to)\b|\bu\.?\s?s\.?\s+person", re.I)

# Sponsorship refusals that do not mention the future or name F-1, OPT, or CPT.
_NO_SPONSOR = re.compile(
    r"\bno (visa |immigration |employment |h-1b )?sponsorship"
    r"|sponsorship is not available"
    r"|no sponsorship is available"
    r"|\bnot eligible for (?:(?:visa |immigration |employment |h-1b )+)sponsorship"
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
# Future sponsorship, or a refusal that names F-1, OPT, or CPT. These close the posting.
# "in the future" and "for the duration" only count in a sentence that is about sponsorship
# or work authorization. A salary "in the future" or "duration of the internship" does not.
_FUTURE_OR_DURATION = re.compile(
    r"future\s+(?:\w+\s+){0,6}(?:h-1b|f-1|sponsorship|visa)"
    r"|\bfuture h-1b\b"
    r"|support future\s+(?:\w+\s+){0,6}(?:h-1b|f-1|sponsorship|visa)"
    r"|will not be considered"
    r"|stem extension",
    re.I,
)
_FUTURE_IN_SENTENCE = re.compile(r"\bin the future\b", re.I)
_DURATION = re.compile(r"for the duration of", re.I)
_SPONSOR_TOPIC = re.compile(r"sponsor|visa|h-1b|work authorization|immigration", re.I)
_EXCLUSION_CTX = re.compile(
    r"\b(unable|not able|cannot|can't|won'?t|will not|does not|do not|not eligible|"
    r"not offer|not require|without|no sponsorship|not support|support of)\b",
    re.I,
)
_WELCOME = re.compile(
    r"\b(opt|cpt|stem opt)\b[^.]{0,40}\b(welcome|welcomed|encouraged|accepted)\b"
    r"|\b(welcome|welcomed|encouraged|open to)\b[^.]{0,60}\b(opt|cpt|stem opt|visa sponsorship|h-1b)\b"
    r"|visa sponsorship (is )?(available|offered|provided)"
    r"|\bsponsorship (is )?(available|offered|provided)\b"
    r"|\b(eligible for|open to) (visa |immigration |employment )?sponsorship\b"
    r"|\bf-?1 students are eligible\b"
    r"|\beligible\b[^.]{0,50}\b(cpt|opt)\b"
    r"|\bwe (can|will) sponsor\b"
    r"|work authorization (is )?not required",
    re.I,
)
_NEGATION = re.compile(r"\b(not|no|unable|cannot|can't|won't|without)\b", re.I)
_AUTHORIZED = re.compile(
    r"authorized to work"
    r"|authorization to work"
    r"|work authorization (is )?required"
    r"|must be (legally )?authorized to work"
    r"|u\.?\s?s\.?\s+work authorization"
    r"|eligible to work in the (united states|u\.?\s?s\.?|us)\b",
    re.I,
)
_I9 = re.compile(r"authorized to work", re.I)
_CITIZEN_WORD = re.compile(r"\bcitizen", re.I)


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


def is_eeo_sentence(sent: str) -> bool:
    """Equal-opportunity boilerplate. Naming citizenship or immigration status does not change that."""
    return bool(_EEO.search(sent or ""))


def _is_eeo(sent: str) -> bool:
    return is_eeo_sentence(sent)


def _names_f1_opt_cpt(sent: str) -> bool:
    """True when the sentence names the visa statuses, not a lookalike such as opt-out or F1 Query."""
    cleaned = re.sub(r"\bopt-?out\b", " ", sent, flags=re.I)
    cleaned = re.sub(r"\bf-?1\s+query\b", " ", cleaned, flags=re.I)
    cleaned = re.sub(r"\bOPT\s*[\u2013\u2014\-]\s*[A-Za-z][A-Za-z /&]*", " ", cleaned)
    return bool(re.search(r"\bf-?1\b|\bopt\b|\bcpt\b", cleaned, re.I))


def _is_question_trap(sent: str) -> bool:
    """A screening question is not a policy. "Do you currently have temporary work authorization (such as F-1, OPT, CPT...)?" stays silent."""
    return "?" in sent and bool(re.search(r"\bdo you\b", sent, re.I)) and _names_f1_opt_cpt(sent)


def _is_i9_list(sent: str) -> bool:
    """An I-9 list that includes citizens and people authorized to work is not a citizenship block."""
    return bool(_I9.search(sent) and _CITIZEN_WORD.search(sent))


def label_sentence(sent: str) -> tuple[str, str]:
    """LABELING.md label for one sentence. mandatory is yes, no, or na.

    Preferred clearance is citizenship_or_clearance_required with mandatory no.
    Equal-opportunity boilerplate and a screening question are silent.
    """
    if not (sent or "").strip() or is_eeo_sentence(sent) or _is_question_trap(sent):
        return ("silent", "na")
    hit = _classify_sentence(sent)
    if hit:
        category, hard, _rule = hit
        if category == "citizenship_or_clearance_required":
            return (category, "yes" if hard else "no")
        return (category, "na")
    if _CLEARANCE_WORD.search(sent) and _PREFERRED.search(sent):
        return ("citizenship_or_clearance_required", "no")
    return ("silent", "na")


def _classify_sentence(sent: str):
    """Return (category, hard_block, rule) or None. Preferred clearance returns None."""
    if _is_question_trap(sent):
        return None
    if _is_i9_list(sent):
        return ("authorized_to_work_only", False, "i9_list")
    if _CITIZEN.search(sent) or (_US_PERSON.search(sent) and _US_PERSON_REQ.search(sent)):
        return ("citizenship_or_clearance_required", True, "citizenship_or_us_person")
    if _CLEARANCE_WORD.search(sent) and _PREFERRED.search(sent):
        return None
    if _CLEARANCE_MANDATORY.search(sent) or (
        _CLEARANCE_WORD.search(sent) and re.search(r"\brequired\b", sent, re.I)
    ):
        return ("citizenship_or_clearance_required", True, "clearance_required")
    if _ITAR.search(sent) and _ITAR_CTX.search(sent):
        return ("citizenship_or_clearance_required", True, "itar_or_export_control")
    # "not required" is a welcome, not a negation of one.
    if re.search(r"work authorization (is )?not required", sent, re.I):
        return ("explicitly_welcomes", False, "explicit_welcome")
    if _WELCOME.search(sent) and not _NEGATION.search(sent):
        return ("explicitly_welcomes", False, "explicit_welcome")
    future = bool(_FUTURE_OR_DURATION.search(sent))
    if _FUTURE_IN_SENTENCE.search(sent) and _SPONSOR_TOPIC.search(sent):
        future = True
    if _DURATION.search(sent) and _SPONSOR_TOPIC.search(sent):
        future = True
    if future or (_names_f1_opt_cpt(sent) and _EXCLUSION_CTX.search(sent)):
        return ("excludes_f1_students", False, "excludes_f1")
    if _NO_SPONSOR.search(sent):
        return ("no_sponsorship_offered", False, "no_sponsorship")
    if _AUTHORIZED.search(sent):
        return ("authorized_to_work_only", False, "authorized_to_work")
    return None


# Lower rank wins. A restriction that contradicts a welcome beats the welcome.
# Work authorization does not contradict a sponsorship badge, so a welcome,
# including a platform badge, beats authorized_to_work_only (D-081).
# Only employer text can close (D-069).
_RANK = {
    ("citizenship_or_clearance_required", "employer_text"): 0,
    ("citizenship_or_clearance_required", "platform_field"): 1,
    ("excludes_f1_students", "employer_text"): 2,
    ("excludes_f1_students", "platform_field"): 3,
    ("no_sponsorship_offered", "employer_text"): 4,
    ("no_sponsorship_offered", "platform_field"): 5,
    ("explicitly_welcomes", "employer_text"): 6,
    ("explicitly_welcomes", "platform_field"): 7,
    ("authorized_to_work_only", "employer_text"): 8,
    ("authorized_to_work_only", "platform_field"): 9,
}
_EXPLICIT = {
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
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
