"""History numbers and charts in the card-contract shape (D-085, D-088).

Charts are the employer-wide trend and the wage-level bars. The role family and state
are a sentence, not a third chart. app/notes.py owns the lottery and no-record sentences.
"""
from app.data.history import ENTRY_LEVEL_LABEL, format_years, recent_level_i, recent_year_list
from app.data.roles import as_dict
from app.data.states import state_name
from app.data.trend import wage_breakdown
from app.notes import LOTTERY_NOTE, NO_RECORD_NOTE
from app.pipeline.router import show_strength_line
from app.schemas.card import (
    FISCAL_YEARS, WAGE_ROLE_FAMILY_MIN, ChartSpecs, HistoryNumbers,
    build_trend_spec, build_wage_spec, chart_context_line, trend_title, wage_title,
)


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


def _pad_years(by_year):
    have = {int(row["fiscal_year"]): row for row in by_year or []}
    out = []
    for year in FISCAL_YEARS:
        row = have.get(year) or {}
        out.append({
            "fiscal_year": year,
            "filings": int(row.get("filings") or 0),
            "level_i": int(row.get("level_i") or 0),
            "new_employment": int(row.get("new_employment") or 0),
            "level_i_new_employment": int(row.get("level_i_new_employment") or 0),
            "worker_positions": int(row.get("worker_positions") or 0),
        })
    return out


def legal_names(db, family_id, fallback):
    """Distinct employer names on the family. The card requires at least one."""
    names = []
    if family_id is not None:
        _, rows, _ = db.query(
            "SELECT employer_name FROM employers WHERE family_id = ? ORDER BY employer_name",
            (family_id,), max_rows=100,
        )
        for row in rows:
            name = (row[0] or "").strip()
            if name and name not in names:
                names.append(name)
    if not names and (fallback or "").strip():
        names.append(fallback.strip())
    return names


def _wage_choice(db, family_id, years, role, history):
    """Role family nationally when that family has at least 10 filings. Otherwise all roles."""
    role_filings = 0
    if role and history.get("same_role"):
        role_filings = int(history["same_role"]["totals"]["filings"])
    if role and role_filings >= WAGE_ROLE_FAMILY_MIN:
        wage = wage_breakdown(db, family_id, years, list(role["soc6"]))
        return wage, "role family", role_filings
    wage = wage_breakdown(db, family_id, years, None)
    return wage, "all roles", role_filings


def _history_model(history, employer_name, role, state, years, db, family_id, wage_scope, role_filings, wage):
    found = bool(history and history.get("found"))
    if not found:
        return HistoryNumbers.model_validate({
            "family_name": employer_name or "Unknown employer",
            "legal_names": [],
            "found": False,
            "no_record_note": NO_RECORD_NOTE,
            "lottery_note": "",
        })
    by_year = _pad_years((history.get("all_roles") or {}).get("by_year"))
    full_state = state_name(state) if state else ""
    has_role = role is not None
    has_state = bool(state and full_state)
    recent = recent_year_list(years)
    level_i_state = None
    if has_role and has_state and history.get("same_role_same_state"):
        level_i_state = recent_level_i(history["same_role_same_state"], years)
    return HistoryNumbers.model_validate({
        "family_name": employer_name,
        "legal_names": legal_names(db, family_id, employer_name),
        "found": True,
        "role_family": role["label"] if has_role else "",
        "soc_codes": list(role["soc6"]) if has_role else [],
        "state": state if has_state else "",
        "state_name": full_state if has_state else "",
        "by_year": by_year,
        "wage_levels": [{"level": row["wage_level"], "filings": int(row["filings"])} for row in wage["levels"]],
        "wage_scope": wage_scope,
        "role_family_filings": role_filings if has_role else 0,
        "role_family_state_level_i": level_i_state,
        "no_record_note": NO_RECORD_NOTE,
        "lottery_note": LOTTERY_NOTE,
    })


def _chart_model(history_model, years):
    if not history_model.found:
        return None
    recent_label = format_years(recent_year_list(years))
    context = chart_context_line(
        history_model.family_name,
        history_model.role_family_state_level_i,
        history_model.role_family,
        history_model.state_name,
        recent_label,
    )
    trend = build_trend_spec(history_model.by_year, trend_title(history_model.family_name))
    wage = build_wage_spec(
        history_model.wage_levels,
        wage_title(history_model.family_name, history_model.role_family, history_model.wage_scope),
    )
    return ChartSpecs.model_validate({
        "trend": {"spec": trend},
        "wage_levels": {"spec": wage},
        "context_line": context,
        "lottery_note": LOTTERY_NOTE,
    })


def assemble(history, route, verdict, employer_name, role, state, years, db, family_id=None):
    """One history section. Charts are present only when the employer was found and the route asks."""
    ran = bool(history) and not route.get("skip_history")
    found = bool(history and history.get("found"))
    scope = _scope(history) if found else None
    history_model = None
    charts_model = None
    if ran and found and route.get("charts"):
        wage, wage_scope, role_filings = _wage_choice(db, family_id, years, role, history)
        history_model = _history_model(
            history, employer_name, role, state, years, db, family_id, wage_scope, role_filings, wage,
        )
        charts_model = _chart_model(history_model, years)
    elif ran:
        history_model = _history_model(
            history, employer_name, role, state, years, db, family_id, None, 0, None,
        )
    recent = recent_year_list(years)
    recent_label = format_years(recent)
    context_sentence = None
    if history_model is not None and history_model.found:
        context_sentence = charts_model.context_line if charts_model is not None else None
    elif found and role and state and history.get("same_role_same_state"):
        n = recent_level_i(history["same_role_same_state"], years)
        context_sentence = f"{n} entry-level filings for {role['label']} in {state_name(state) or state} in {recent_label}."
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
        "years_label": format_years(years),
        "entry_level_label": ENTRY_LEVEL_LABEL if ran else "",
        "note": NO_RECORD_NOTE if ran else "",
        "lottery_note": LOTTERY_NOTE if history_model is not None and history_model.found else None,
        "context_sentence": context_sentence,
        "role_family": as_dict(role),
        "state": state,
        "history": history_model.model_dump(mode="json") if history_model is not None else None,
        "charts": charts_model.model_dump(mode="json") if charts_model is not None else None,
    }
