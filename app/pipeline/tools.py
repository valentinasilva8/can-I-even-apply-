"""Optional tools. Each one runs fixed SQL. None of them writes a query from the model (D-091)."""
from app.data.history import LOTTERY_NOTE, WEAK, company_history, format_years
from app.data.states import canonical_state, neighbors
from app.data.trend import WAGE_LEVELS, level_i_by_state, slice_count

OPTIONAL = ("nearby_state", "compare_company", "extra_slice")
# These read this employer's history, so they stay off when the route skipped history.
HISTORY_TOOLS = {"nearby_state", "extra_slice"}


def _no(name, arguments, reason):
    return {"name": name, "arguments": arguments, "status": "rejected", "changed_the_card": "no",
            "reason": reason, "block": None}


def run_nearby(db, family_id, years, state, role_soc6):
    near = neighbors(state)
    if not near:
        return {"rows": [], "reason": "no neighboring state"}
    rows = level_i_by_state(db, family_id, years, near, role_soc6)
    return {"rows": rows, "state": canonical_state(state), "neighbors": near,
            "lottery_note": LOTTERY_NOTE, "fiscal_years": format_years(years)}


def run_compare(db, matcher, employer_name, years):
    found = matcher.match(employer_name or "")
    if found.get("status") != "found":
        return {"status": "not_found", "family_name": None}
    history = company_history(db, found["family_id"], years=years)
    totals = history["all_roles"]["totals"]
    return {
        "status": "found",
        "family_id": found["family_id"],
        "family_name": found["family_name"],
        "strength": history["strength"],
        "filings": totals["filings"],
        "level_i": totals["level_i"],
        "fiscal_years": format_years(years),
        "lottery_note": LOTTERY_NOTE,
        "note": "Comparison only. It does not change the verdict.",
    }


def run_extra(db, family_id, years, fiscal_year=None, wage_level=None, state=None, role_soc6=None):
    if fiscal_year is None and wage_level is None and state is None:
        raise ValueError("extra_slice needs a fiscal year, a wage level, or a state")
    if fiscal_year is not None and fiscal_year not in years:
        raise ValueError("fiscal_year is not in this database")
    if wage_level is not None and wage_level not in WAGE_LEVELS:
        raise ValueError("wage_level must be I, II, III, or IV")
    if state is not None and canonical_state(state) is None:
        raise ValueError("state is not a US state")
    state = canonical_state(state) if state else None
    counts = slice_count(db, family_id, years, fiscal_year=fiscal_year, wage_level=wage_level,
                         state=state, role_soc6=role_soc6)
    return {**counts, "fiscal_year": fiscal_year, "wage_level": wage_level, "state": state,
            "fiscal_years": format_years([fiscal_year] if fiscal_year else years),
            "lottery_note": LOTTERY_NOTE}


def _coerce_year(value):
    if value is None or value == "":
        return None
    try:
        year = int(value)
    except (TypeError, ValueError):
        raise ValueError("fiscal_year must be an integer") from None
    return year


def apply_optional(db, matcher, call, context):
    """Run one optional call, or reject it. `context` is the card so far, not the posting."""
    name = (call or {}).get("name") or ""
    arguments = (call or {}).get("arguments") or {}
    if not isinstance(arguments, dict):
        arguments = {}
    if name not in OPTIONAL:
        return _no(name or "unknown", arguments, "not an optional tool")
    if context.get("history_skipped") and name in HISTORY_TOOLS:
        return _no(name, arguments, "history is skipped for this verdict")
    if name in (context.get("route_required") or []):
        return _no(name, arguments, "that tool is already on the required route")
    family_id = context.get("family_id")
    years = context.get("years") or []
    role_soc6 = context.get("role_soc6") or None
    try:
        if name == "nearby_state":
            if not family_id:
                return _no(name, arguments, "employer not found")
            block = run_nearby(db, family_id, years, context.get("state"), role_soc6)
            changed = any(row["filings"] for row in block.get("rows") or [])
            return {"name": name, "arguments": {}, "status": "ok" if changed else "empty",
                    "changed_the_card": "yes" if changed else "no", "block": block if changed else None,
                    "lottery_note": LOTTERY_NOTE if changed else None}
        if name == "compare_company":
            other = " ".join(str(arguments.get("employer_name") or "").split())[:200]
            if not other:
                return _no(name, arguments, "employer_name is required")
            if family_id and context.get("family_name") and other.lower() == str(context.get("family_name")).lower():
                return _no(name, {"employer_name": other}, "that is the same employer")
            block = run_compare(db, matcher, other, years)
            changed = block.get("status") == "found" and block.get("family_id") != family_id
            return {"name": name, "arguments": {"employer_name": other},
                    "status": "ok" if changed else block.get("status", "empty"),
                    "changed_the_card": "yes" if changed else "no",
                    "block": block if changed else None,
                    "lottery_note": LOTTERY_NOTE if changed else None}
        if not family_id:
            return _no(name, arguments, "employer not found")
        wage = arguments.get("wage_level") or None
        if isinstance(wage, str):
            wage = wage.strip().upper() or None
        block = run_extra(
            db, family_id, years,
            fiscal_year=_coerce_year(arguments.get("fiscal_year")),
            wage_level=wage,
            state=arguments.get("state") or None,
            role_soc6=role_soc6,
        )
        kept = {}
        if block.get("fiscal_year") is not None:
            kept["fiscal_year"] = block["fiscal_year"]
        if block.get("wage_level"):
            kept["wage_level"] = block["wage_level"]
        if block.get("state"):
            kept["state"] = block["state"]
        return {"name": name, "arguments": kept, "status": "ok", "changed_the_card": "yes",
                "block": block, "lottery_note": block.get("lottery_note")}
    except ValueError as exc:
        return _no(name, arguments, str(exc))


def deferred_record(name):
    if name == "guidance":
        detail = "Feature A (guidance) is Phase 5. The route keeps this tool and this phase does not call it."
    elif name == "alternatives":
        detail = "Feature B (alternatives) is Phase 5. The route keeps this tool and this phase does not call it."
    else:
        return None
    return {"name": name, "required": True, "status": "deferred", "phase": 5,
            "changed_the_card": "no", "detail": detail}


# Re-export so callers can tell a weak history apart from a missing one without importing history.
WEAK_LABEL = WEAK
