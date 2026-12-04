"""Role families for the history card (D-086, PROPOSED).

A role family is a fixed list of soc6 codes. history.py already accepts that list.
Matching is phrase lookup, not an LLM call, so the card numbers stay on fixed SQL.
No match means the wage chart uses all roles and the role-and-state chart is omitted.
"""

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
)

# Role phrases are read from this many characters when the caller did not pass a role title.
ROLE_TEXT_CHARS = 500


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


def role_source(role_text, posting):
    if (role_text or "").strip():
        return role_text
    return (posting or "")[:ROLE_TEXT_CHARS]


def resolve_role(role_text="", posting="", role_family_id=""):
    """Returns (family or None, error). An unknown id is an error and does not guess."""
    if (role_family_id or "").strip():
        fam = family_by_id(role_family_id.strip())
        if fam is None:
            return None, f"unknown role family: {role_family_id.strip()}"
        return fam, ""
    return match_role_family(role_source(role_text, posting)), ""


def glossary_text():
    lines = []
    for fam in ROLE_FAMILIES:
        bits = ", ".join(f"{code} {title}" for code, title in zip(fam["soc6"], fam["soc_titles"]))
        lines.append(f"{fam['label']}: soc6 in ({bits})")
    return "\n".join(lines)
