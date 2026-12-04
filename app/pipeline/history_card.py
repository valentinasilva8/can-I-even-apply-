"""History card numbers and charts from the fixed queries (D-032, D-049, D-077, D-085).

This is the history section of the card. It does not write the guidance paragraph.
app/schemas/card.py is owned by another change; the fields this returns are listed in the PR.
"""
from app.charts import role_state_chart, trend_chart, wage_chart
from app.data.history import (
    ENTRY_LEVEL_LABEL, LOTTERY_NOTE, NO_RECORD_NOTE, company_history, format_years, recent_level_i,
    recent_year_list,
)
from app.data.roles import as_dict
from app.data.trend import wage_breakdown
from app.pipeline.router import show_strength_line
from app.pipeline.verdict import NOT_MENTIONED, not_mentioned_context


def _scope(history):
    if history.get("same_role") is not None:
        return history["same_role"]
    return history.get("all_roles")


def _public_numbers(totals):
    if not totals:
        return None
    keys = ("filings", "worker_positions", "level_i", "new_employment",
            "level_i_new_employment", "not_new_employment")
    return {k: int(totals.get(k) or 0) for k in keys}


def build_charts(history, wage, employer, role, state, years):
    """The three card charts. role_state is omitted when the role or the state is missing."""
    years_label = format_years(years)
    charts = []
    omitted = []
    if history and history.get("found") and history.get("all_roles"):
        charts.append(trend_chart(history["all_roles"]["by_year"], employer, years_label))
    else:
        omitted.append("trend")
    if history and history.get("found") and wage:
        charts.append(wage_chart(
            wage["levels"], wage["unknown"], employer, years_label,
            role_label=role["label"] if role else None,
        ))
    else:
        omitted.append("wage_levels")
    same = history.get("same_role_same_state") if history else None
    if history and history.get("found") and role and state and same:
        recent = recent_year_list(years)
        recent_n = recent_level_i(same, years)
        charts.append(role_state_chart(
            same["by_year"], recent_n, format_years(recent), role["label"], state, employer, years_label,
        ))
    else:
        omitted.append("role_state")
    return charts, omitted


def assemble(history, route, verdict, employer_name, role, state, years, wage=None):
    """One history section. Charts are added only when the route asks for them."""
    ran = bool(history) and not route.get("skip_history")
    found = bool(history and history.get("found"))
    scope = _scope(history) if found else None
    years_label = format_years(years)
    recent = recent_year_list(years)
    recent_label = format_years(recent)
    role_state_sentence = None
    context_sentence = None
    if found and role and state and history.get("same_role_same_state"):
        n = recent_level_i(history["same_role_same_state"], years)
        role_state_sentence = f"{n} entry-level filings for {role['label']} in {state} in {recent_label}."
        if verdict == NOT_MENTIONED:
            context_sentence = not_mentioned_context(n, role["label"], state, recent_label)
        else:
            context_sentence = role_state_sentence
    charts = []
    omitted = list(route.get("charts") or [])
    if route.get("charts") and found:
        charts, omitted = build_charts(history, wage, employer_name, role, state, years)
        # A light route never asks for charts. A full route may still omit role_state.
        wanted = set(route.get("charts") or [])
        charts = [c for c in charts if c["id"] in wanted]
        omitted = [name for name in ("trend", "wage_levels", "role_state") if name in wanted
                   and not any(c["id"] == name for c in charts)]
    elif not route.get("charts"):
        omitted = []
    lottery = None
    if found and scope and "level_i" in (scope.get("totals") or {}):
        lottery = LOTTERY_NOTE
    if any(c.get("lottery_note") for c in charts):
        lottery = LOTTERY_NOTE
    return {
        "history_skipped": not ran,
        "history_skipped_reason": "CLOSED postings skip company history." if route.get("skip_history") else "",
        "found": found,
        "depth": route.get("depth"),
        "strength": history.get("strength") if ran and history else "",
        "strength_reason": history.get("strength_reason") if ran and history else "",
        "strength_scope": history.get("strength_scope") if ran and history else "",
        "show_strength_line": show_strength_line(verdict, ran),
        "numbers": _public_numbers(scope["totals"]) if scope else None,
        "by_year": scope["by_year"] if scope else [],
        "years_label": years_label,
        "entry_level_label": ENTRY_LEVEL_LABEL if ran else "",
        "note": NO_RECORD_NOTE if ran else "",
        "lottery_note": lottery,
        "context_sentence": context_sentence,
        "role_state_sentence": role_state_sentence,
        "role_family": as_dict(role),
        "state": state,
        "charts": charts,
        "charts_omitted": omitted,
    }
