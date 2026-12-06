"""Worksite state parsing and a fixed neighbor list (D-092, PROPOSED).

A chart that names a state is built only when the text names exactly one state.
Two states, or none, means no state filter, so the role-and-state chart is omitted.
"""
import re

# Longer names are applied first so "West Virginia" is not also read as "Virginia".
STATE_NAMES = (
    ("District of Columbia", "DC"),
    ("North Carolina", "NC"),
    ("North Dakota", "ND"),
    ("South Carolina", "SC"),
    ("South Dakota", "SD"),
    ("West Virginia", "WV"),
    ("New Hampshire", "NH"),
    ("New Jersey", "NJ"),
    ("New Mexico", "NM"),
    ("New York", "NY"),
    ("Rhode Island", "RI"),
    ("Alabama", "AL"),
    ("Alaska", "AK"),
    ("Arizona", "AZ"),
    ("Arkansas", "AR"),
    ("California", "CA"),
    ("Colorado", "CO"),
    ("Connecticut", "CT"),
    ("Delaware", "DE"),
    ("Florida", "FL"),
    ("Georgia", "GA"),
    ("Hawaii", "HI"),
    ("Idaho", "ID"),
    ("Illinois", "IL"),
    ("Indiana", "IN"),
    ("Iowa", "IA"),
    ("Kansas", "KS"),
    ("Kentucky", "KY"),
    ("Louisiana", "LA"),
    ("Maine", "ME"),
    ("Maryland", "MD"),
    ("Massachusetts", "MA"),
    ("Michigan", "MI"),
    ("Minnesota", "MN"),
    ("Mississippi", "MS"),
    ("Missouri", "MO"),
    ("Montana", "MT"),
    ("Nebraska", "NE"),
    ("Nevada", "NV"),
    ("Ohio", "OH"),
    ("Oklahoma", "OK"),
    ("Oregon", "OR"),
    ("Pennsylvania", "PA"),
    ("Tennessee", "TN"),
    ("Texas", "TX"),
    ("Utah", "UT"),
    ("Vermont", "VT"),
    ("Virginia", "VA"),
    ("Washington", "WA"),
    ("Wisconsin", "WI"),
    ("Wyoming", "WY"),
)

ABBR = {abbr for _, abbr in STATE_NAMES}

# States that share a border. Alaska and Hawaii have none. DC borders Maryland and Virginia.
NEARBY = {
    "AL": ["FL", "GA", "MS", "TN"],
    "AK": [],
    "AZ": ["CA", "NM", "NV", "UT"],
    "AR": ["LA", "MO", "MS", "OK", "TN", "TX"],
    "CA": ["AZ", "NV", "OR"],
    "CO": ["KS", "NE", "NM", "OK", "UT", "WY"],
    "CT": ["MA", "NY", "RI"],
    "DE": ["MD", "NJ", "PA"],
    "DC": ["MD", "VA"],
    "FL": ["AL", "GA"],
    "GA": ["AL", "FL", "NC", "SC", "TN"],
    "HI": [],
    "ID": ["MT", "NV", "OR", "UT", "WA", "WY"],
    "IL": ["IA", "IN", "KY", "MO", "WI"],
    "IN": ["IL", "KY", "MI", "OH"],
    "IA": ["IL", "MN", "MO", "NE", "SD", "WI"],
    "KS": ["CO", "MO", "NE", "OK"],
    "KY": ["IL", "IN", "MO", "OH", "TN", "VA", "WV"],
    "LA": ["AR", "MS", "TX"],
    "ME": ["NH"],
    "MD": ["DC", "DE", "PA", "VA", "WV"],
    "MA": ["CT", "NH", "NY", "RI", "VT"],
    "MI": ["IN", "OH", "WI"],
    "MN": ["IA", "ND", "SD", "WI"],
    "MS": ["AL", "AR", "LA", "TN"],
    "MO": ["AR", "IA", "IL", "KS", "KY", "NE", "OK", "TN"],
    "MT": ["ID", "ND", "SD", "WY"],
    "NE": ["CO", "IA", "KS", "MO", "SD", "WY"],
    "NV": ["AZ", "CA", "ID", "OR", "UT"],
    "NH": ["MA", "ME", "VT"],
    "NJ": ["DE", "NY", "PA"],
    "NM": ["AZ", "CO", "OK", "TX", "UT"],
    "NY": ["CT", "MA", "NJ", "PA", "VT"],
    "NC": ["GA", "SC", "TN", "VA"],
    "ND": ["MN", "MT", "SD"],
    "OH": ["IN", "KY", "MI", "PA", "WV"],
    "OK": ["AR", "CO", "KS", "MO", "NM", "TX"],
    "OR": ["CA", "ID", "NV", "WA"],
    "PA": ["DE", "MD", "NJ", "NY", "OH", "WV"],
    "RI": ["CT", "MA"],
    "SC": ["GA", "NC"],
    "SD": ["IA", "MN", "MT", "ND", "NE", "WY"],
    "TN": ["AL", "AR", "GA", "KY", "MO", "MS", "NC", "VA"],
    "TX": ["AR", "LA", "NM", "OK"],
    "UT": ["AZ", "CO", "ID", "NM", "NV", "WY"],
    "VT": ["MA", "NH", "NY"],
    "VA": ["DC", "KY", "MD", "NC", "TN", "WV"],
    "WA": ["ID", "OR"],
    "WV": ["KY", "MD", "OH", "PA", "VA"],
    "WI": ["IA", "IL", "MI", "MN"],
    "WY": ["CO", "ID", "MT", "NE", "SD", "UT"],
}

_POSTAL = re.compile(r"(?:,\s*|\s)([A-Z]{2})\b")


def states_named(text):
    """Every state name or postal abbreviation in text."""
    if not text:
        return set()
    found = set()
    masked = text
    for name, abbr in STATE_NAMES:
        pat = re.compile(rf"\b{re.escape(name)}\b", re.I)
        if pat.search(masked):
            found.add(abbr)
            masked = pat.sub(" ", masked)
    for match in _POSTAL.finditer(text):
        abbr = match.group(1)
        if abbr in ABBR:
            found.add(abbr)
    return found


def extract_state(text):
    """The only state named in text, or None when there is not exactly one."""
    found = states_named(text)
    if len(found) == 1:
        return next(iter(found))
    return None


_LOCATIONS_LINE = re.compile(r"(?im)^\s*locations?\s*:\s*(.+)$")


def alternatives_state(text):
    """State for the similar-employer search.

    One state in the whole posting is that state. A posting that names several
    states still uses a Locations line when that line names exactly one state.
    """
    one = extract_state(text)
    if one:
        return one
    found = set()
    for match in _LOCATIONS_LINE.finditer(text or ""):
        found.update(states_named(match.group(1)))
    if len(found) == 1:
        return next(iter(found))
    return None


def canonical_state(value):
    """'ny', 'NY', or 'New York' -> 'NY'. Anything else -> None."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    upper = text.upper()
    if upper in ABBR:
        return upper
    return extract_state(text)


def state_name(value):
    """'IL' or 'Illinois' -> 'Illinois'. Unknown -> ''."""
    abbr = canonical_state(value)
    if not abbr:
        return ""
    for name, code in STATE_NAMES:
        if code == abbr:
            return name
    return ""


def neighbors(state):
    abbr = canonical_state(state)
    if not abbr:
        return []
    return list(NEARBY.get(abbr, []))
