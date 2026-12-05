"""Role families for the history card (D-089, PROPOSED).

A role family is a fixed list of soc6 codes. Matching is phrase lookup, not a model call.
The role title is matched when one is available. The posting is used only when there is no title,
and company boilerplate in that posting is ignored.
No match means the wage chart uses all roles and the context line does not name a role.
"""
import re

from app.pipeline.prescan import is_eeo_sentence, sentences

# Longer phrases win. On a tie, the family listed first wins.
ROLE_FAMILIES = (
    {
        "id": "data",
        "label": "data roles",
        "soc6": ("15-2051", "15-2041", "15-2031"),
        "soc_titles": ("Data Scientists", "Statisticians", "Operations Research Analysts"),
        "phrases": (
            "data scientist",
            "data science",
            "machine learning",
            "statistician",
            "operations research",
            "data analyst",
            "business intelligence",
        ),
    },
    {
        "id": "software",
        "label": "software roles",
        "soc6": ("15-1252", "15-1251", "15-1253", "15-1254"),
        "soc_titles": (
            "Software Developers",
            "Computer Programmers",
            "Software Quality Assurance Analysts and Testers",
            "Web Developers",
        ),
        "phrases": (
            "software engineer",
            "software developer",
            "full stack",
            "full-stack",
            "backend engineer",
            "frontend engineer",
            "web developer",
            "programmer",
        ),
    },
    {
        "id": "research",
        "label": "research science roles",
        "soc6": ("15-1221",),
        "soc_titles": ("Computer and Information Research Scientists",),
        "phrases": ("research scientist", "applied scientist"),
    },
    {
        "id": "accountants",
        "label": "accountants and auditors",
        "soc6": ("13-2011",),
        "soc_titles": ("Accountants and Auditors",),
        "phrases": ("accountant", "auditor", "accounting"),
    },
    {
        "id": "financial",
        "label": "financial analysts",
        "soc6": ("13-2051",),
        "soc_titles": ("Financial and Investment Analysts",),
        "phrases": ("financial analyst", "finance analyst", "investment analyst"),
    },
    {
        "id": "management",
        "label": "management analysts",
        "soc6": ("13-1111",),
        "soc_titles": ("Management Analysts",),
        "phrases": ("management analyst", "management consultant"),
    },
    {
        "id": "market",
        "label": "market research analysts",
        "soc6": ("13-1161",),
        "soc_titles": ("Market Research Analysts and Marketing Specialists",),
        "phrases": ("market research", "marketing specialist"),
    },
    {
        "id": "civil",
        "label": "civil engineers",
        "soc6": ("17-2051",),
        "soc_titles": ("Civil Engineers",),
        "phrases": ("civil engineer",),
    },
    {
        "id": "mechanical",
        "label": "mechanical engineers",
        "soc6": ("17-2141",),
        "soc_titles": ("Mechanical Engineers",),
        "phrases": ("mechanical engineer",),
    },
    {
        "id": "electrical",
        "label": "electrical engineers",
        "soc6": ("17-2071",),
        "soc_titles": ("Electrical Engineers",),
        "phrases": ("electrical engineer",),
    },
)

# "About the job" is the role. "About Grainger" is the company.
_KEEP_HEADING = re.compile(r"^about the (job|role|team|position)\b", re.I)
_BOILER_HEADING = re.compile(
    r"^(about\b|who we are|our company|our story|equal (employment )?opportunity|"
    r"eeo\b|benefits|rewards and benefits|compensation)\b",
    re.I,
)


def family_by_id(family_id):
    for fam in ROLE_FAMILIES:
        if fam["id"] == family_id:
            return fam
    return None


def as_dict(fam):
    if fam is None:
        return None
    return {"id": fam["id"], "label": fam["label"], "soc6": list(fam["soc6"])}


def match_role_family(text):
    """Longest matching phrase wins. Returns the family dict or None."""
    hay = (text or "").lower()
    best = None
    best_len = 0
    for fam in ROLE_FAMILIES:
        for phrase in fam["phrases"]:
            if phrase in hay and len(phrase) > best_len:
                best = fam
                best_len = len(phrase)
    return best


def _heading(line):
    text = (line or "").strip()
    if not text or len(text) > 80 or not text.endswith(":"):
        return None
    return text[:-1].strip()


def posting_without_boilerplate(text):
    """Posting text with company sections and equal-opportunity sentences removed."""
    kept = []
    skipping = False
    for line in (text or "").splitlines():
        heading = _heading(line)
        if heading is not None:
            if _KEEP_HEADING.match(heading):
                skipping = False
            elif _BOILER_HEADING.match(heading):
                skipping = True
            else:
                skipping = False
            continue
        if not skipping:
            kept.append(line)
    body = "\n".join(kept)
    return " ".join(sent for sent in sentences(body) if not is_eeo_sentence(sent))


def resolve_role(role_title="", posting="", role_family_id="", role_text=""):
    """Returns (family or None, error). An unknown id is an error and does not guess.

    role_title wins. role_text is the same kind of title when the caller used that name.
    The posting is read only when both are empty, and company boilerplate is not matched.
    """
    if (role_family_id or "").strip():
        fam = family_by_id(role_family_id.strip())
        if fam is None:
            return None, f"unknown role family: {role_family_id.strip()}"
        return fam, ""
    title = (role_title or role_text or "").strip()
    if title:
        return match_role_family(title), ""
    return match_role_family(posting_without_boilerplate(posting)), ""


def glossary_text():
    lines = []
    for fam in ROLE_FAMILIES:
        bits = ", ".join(f"{code} {title}" for code, title in zip(fam["soc6"], fam["soc_titles"]))
        lines.append(f"{fam['label']}: soc6 in ({bits})")
    return "\n".join(lines)
