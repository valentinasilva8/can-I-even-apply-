"""Choose how POST /ask answers a follow-up.

employer: SQL limited to the matched employer.
market: SQL over every certified H-1B filing.
rules: official guidance, no SQL.
"""

_MARKET = (
    "which employer",
    "which employers",
    "which company",
    "which companies",
    "other employer",
    "other employers",
    "other company",
    "other companies",
    "across employer",
    "in the market",
    "nationwide",
    "top employer",
    "top employers",
    "most filings",
    "every employer",
    "all employers",
)

_RULES = (
    "what is cpt",
    "what is opt",
    "what is stem",
    "curricular practical",
    "optional practical",
    "stem opt",
    "sevis",
    "form i-20",
    "form i-983",
    "dso",
    "uscis",
    "how long can i",
    "am i eligible",
    "eligibility",
)


def choose_route(question: str) -> str:
    """employer, market, or rules. Filing questions about one employer stay on employer."""
    text = " ".join((question or "").lower().split())
    if any(phrase in text for phrase in _MARKET):
        return "market"
    if any(phrase in text for phrase in _RULES):
        return "rules"
    return "employer"
