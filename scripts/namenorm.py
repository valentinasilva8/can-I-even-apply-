"""Employer name normalization shared by the loader (Test 1) and the matcher (Test 2)."""
import re
import unicodedata

# Legal suffixes and filler words that carry no identity. Order does not matter; all are stripped
# as whole tokens from the end of the name, repeatedly.
SUFFIXES = {
    "inc", "incorporated", "corp", "corporation", "co", "company", "llc", "llp", "lp", "ltd",
    "limited", "plc", "pllc", "pc", "pa", "na", "n a", "sa", "ag", "gmbh", "bv", "nv", "srl",
    "the", "holdings", "holding", "group", "usa", "us",
    "intl", "international", "services", "service", "technologies", "technology", "tech",
    "enterprises", "dba", "and",
}
LEADING = {"the"}


def basic_clean(name: str) -> str:
    if not name:
        return ""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    s = s.lower().replace("&", " and ").replace("@", " at ")
    s = re.sub(r"\bd/?b/?a\b.*$", "", s)  # drop "dba ..." tails
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\b([a-z]) (?=[a-z]\b)", r"\1", s)  # "j p morgan" -> "jp morgan"
    return re.sub(r"\s+", " ", s).strip()


def normalize(name: str) -> str:
    """Aggressive key: lowercase, ascii, no punctuation, legal suffixes stripped from the end."""
    toks = basic_clean(name).split()
    while toks and toks[0] in LEADING:
        toks = toks[1:]
    while len(toks) > 1 and toks[-1] in SUFFIXES:
        toks = toks[:-1]
    return " ".join(toks)
