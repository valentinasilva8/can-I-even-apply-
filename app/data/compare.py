"""A fixed comparison of one employer with the other companies in a role and state.

The router picks this. No model writes the SQL. The numbers come from the same
startup aggregate the takeaway uses for rank: filings and Level I counts grouped
by employer, limited to the role family's SOC codes and one state.
"""
import math

from app.charts import comparison_chart
from app.data.history import format_years
from app.data.roles import ROLE_FAMILIES
from app.data.states import canonical_state, state_name
from app.pipeline.ask_route import parse_comparison

_TOP = 10

_SQL = """SELECT families.family_name, COUNT(*) AS filings,
       SUM(pw_wage_level = 'I') AS entry_level
FROM lca
JOIN families ON families.family_id = lca.family_id
WHERE lca.visa_class = 'H-1B'
  AND lca.worksite_state = '{state}'
  AND lca.soc6 IN ({codes})
GROUP BY families.family_id, families.family_name"""


def _family(label):
    key = " ".join((label or "").lower().split())
    for fam in ROLE_FAMILIES:
        if fam["label"].lower() == key:
            return fam
    return None


def _ordinal(n):
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _per_year(total, years):
    """Yearly rate for the bars. The sentence rounds this to a whole number."""
    n = years or 1
    rate = total / n
    if abs(rate - round(rate)) < 1e-9:
        return int(round(rate))
    return round(rate, 1)


def _percent(part, whole):
    if not whole:
        return 0
    return int(round(100 * part / whole))


def _rate_phrase(rate):
    """Nearest whole number, half up, so 44.5 is about 45."""
    rounded = int(math.floor(float(rate) + 0.5))
    unit = "H-1B" if rounded == 1 else "H-1Bs"
    return f"about {rounded} {unit} a year"


def _sql(state, soc_codes):
    codes = ", ".join(f"'{code}'" for code in soc_codes)
    return _SQL.format(state=state, codes=codes)


def _shown(rows, family_id, name):
    """Top 10, plus the asked-about employer when they are outside that list."""
    named = [row for row in rows if row.get("name")]
    shown = []
    for row in named[:_TOP]:
        item = dict(row)
        item["highlight"] = family_id is not None and item["family_id"] == family_id
        shown.append(item)
    outside = family_id is None or not any(item["highlight"] for item in shown)
    if outside and name:
        found = next((row for row in named if family_id is not None and row["family_id"] == family_id), None)
        extra = dict(found) if found else {
            "family_id": family_id, "name": name, "filings": 0, "level_i": 0,
        }
        extra["name"] = extra["name"] or name
        extra["highlight"] = True
        shown.append(extra)
    return shown


def _note(name, role_label, state_label, rank, ranked_of, mine, group_filings, group_level, years):
    if ranked_of <= 0 and (mine is None or mine["filings"] <= 0):
        return f"No company has certified H-1B filings for {role_label} in {state_label}."
    if mine is None or mine["filings"] <= 0:
        companies = "company" if ranked_of == 1 else "companies"
        return (
            f"{name} has no H-1B filings for {role_label} in {state_label}, "
            f"so it isn't ranked among the {ranked_of} {companies} that filed there."
        )
    companies = "company" if ranked_of == 1 else "companies"
    own = _percent(mine["level_i"], mine["filings"])
    group = _percent(group_level, group_filings)
    rate = _rate_phrase(_per_year(mine["filings"], years))
    return (
        f"{name} ranks {_ordinal(rank)} of {ranked_of} {companies} filing for {role_label} in {state_label}. "
        f"It files {rate} there, and {own}% of its filings were entry-level, "
        f"compared with {group}% for the group."
    )


def answer_comparison(baselines, employer, question) -> dict:
    """Plain-words rank, yearly filings, and entry-level share. No model call."""
    parsed = parse_comparison(question)
    name = " ".join((employer or "").split())
    if not parsed or baselines is None:
        return {
            "ok": False,
            "error": "I need a role and a state to compare companies.",
            "rows": [], "columns": [], "chart": None, "sql": "",
        }
    fam = _family(parsed["role"])
    state = canonical_state(parsed["state"])
    if fam is None or not state:
        missing = "role" if fam is None else "state"
        return {
            "ok": False,
            "error": f"I don't have that {missing} in the filings I can compare.",
            "rows": [], "columns": [], "chart": None, "sql": "",
        }
    role_label = fam["label"]
    state_label = state_name(state) or state
    codes = list(fam["soc6"])
    totals = baselines.role_totals(state, codes)
    family_id = baselines.id_by_name.get(name)
    rank, ranked_of = baselines._rank(name, state, codes)
    mine = next((row for row in totals if family_id is not None and row["family_id"] == family_id), None)
    group_filings = sum(row["filings"] for row in totals)
    group_level = sum(row["level_i"] for row in totals)
    years = len(baselines.all_years) or len(baselines.recent_years) or 1
    note = _note(
        name or "This employer", role_label, state_label,
        rank, ranked_of or 0, mine, group_filings, group_level, years,
    )
    shown = _shown(totals, family_id, name)
    for row in shown:
        row["per_year"] = _per_year(row["filings"], years)
    chart = comparison_chart(shown, name or "this employer", role_label, state_label, format_years(baselines.all_years))
    rows = [[row["name"], row["per_year"], row["level_i"], row["filings"]] for row in shown]
    return {
        "ok": True,
        "note": note,
        "sql": _sql(state, codes),
        "columns": ["employer", "filings_a_year", "entry_level", "filings"],
        "rows": rows,
        "chart": chart,
        "family_name": name,
        "question": question,
    }
