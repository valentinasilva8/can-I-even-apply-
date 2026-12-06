"""Similar employers for a CLOSED or risky verdict (Feature B).

Same role family (a list of soc6 codes) and same worksite state. "Stronger entry-level
history" means more Level I H-1B filings than the current employer in the recent fiscal
years, using the same recent window and the same Level I definition as history.py.
Numbers are recomputed with company_history. Each row is an Alternative for the card.
The chart is one Level I bar per suggested employer, and only when there are two or more.
"""
import re

from app.charts import alternatives_chart
from app.data.history import (
    RECENT_YEARS,
    SOME_MIN_FILINGS,
    company_history,
    db_years,
)
from app.data.states import neighbors, state_name
from app.notes import ALTERNATIVES_NOTE, LOTTERY_NOTE

TOP_N = 5
_SOC6 = re.compile(r"^\d{2}-\d{4}$")
_STATE = re.compile(r"^[A-Za-z]{2}$")

ALTERNATIVE_VERDICTS = frozenset({"CLOSED", "OPEN WITH RISK", "UNCLEAR"})

NOTE = ALTERNATIVES_NOTE


def _empty(reason, **extra):
    out = {
        "shown": False,
        "reason": reason,
        "note": NOTE,
        "employers": [],
        "current": None,
        "chart": None,
        "years": [],
        "state": extra.get("state"),
        "role_soc6": list(extra.get("role_soc6") or []),
    }
    out.update(extra)
    return out


def recent_years(years):
    years = list(years or [])
    if not years:
        return []
    return list(years[-RECENT_YEARS:])


def _year_span(years):
    years = sorted(years)
    if not years:
        return ""
    if len(years) == 1:
        return f"FY{years[0]}"
    return f"FY{years[0]} to FY{years[-1]}"


def _recent_totals(hist, years):
    block = hist.get("same_role_same_state") or {}
    rows = [r for r in block.get("by_year") or [] if r["fiscal_year"] in set(years)]
    return {
        "filings": int(sum(r["filings"] for r in rows)),
        "level_i": int(sum(r["level_i"] for r in rows)),
        "level_i_new_employment": int(sum(r["level_i_new_employment"] for r in rows)),
    }


def _role_label(db, codes, state, years, role_family):
    given = (role_family or "").strip()
    if given:
        return given
    sql = f"""
SELECT soc_title
FROM lca
WHERE visa_class = 'H-1B'
  AND worksite_state = ?
  AND fiscal_year IN ({_marks(len(years))})
  AND soc6 IN ({_marks(len(codes))})
  AND soc_title IS NOT NULL
  AND TRIM(soc_title) != ''
GROUP BY soc_title
ORDER BY COUNT(*) DESC, soc_title ASC
LIMIT 1
"""
    row = db.one(sql, (state, *years, *codes))
    if row and str(row[0]).strip():
        return str(row[0]).strip()
    return ", ".join(codes)


def _alternative(name, totals, role_family, state, years_label):
    level_i = int(totals["level_i"])
    new_employment = int(totals["level_i_new_employment"])
    employer_name = (name or "").strip() or "Unknown employer"
    return {
        "employer_name": employer_name,
        "role_family": role_family,
        "state": state,
        "level_i_filings": level_i,
        "new_employment_filings": new_employment,
        "years_label": years_label,
        "why": (
            f"{level_i} entry-level (Level I) H-1B filings for {role_family} in {state} "
            f"in {years_label}, {new_employment} of them new employment."
        ),
        "lottery_note": LOTTERY_NOTE if level_i > 0 else "",
    }


def _marks(n):
    return ",".join("?" * n)


def _candidate_sql(n_codes, n_years, n_states, exclude_family):
    """n_states 0 searches every worksite state."""
    state_clause = f"AND l.worksite_state IN ({_marks(n_states)})" if n_states else ""
    exclude = "AND l.family_id != ?" if exclude_family else ""
    return f"""
SELECT l.family_id AS family_id,
       f.family_name AS family_name,
       COUNT(*) AS filings,
       SUM(l.pw_wage_level = 'I') AS level_i,
       SUM(l.pw_wage_level = 'I' AND l.new_employment > 0) AS level_i_new_employment
FROM lca AS l
JOIN families AS f ON f.family_id = l.family_id
WHERE l.visa_class = 'H-1B'
  {state_clause}
  AND l.fiscal_year IN ({_marks(n_years)})
  AND l.soc6 IN ({_marks(n_codes)})
  {exclude}
GROUP BY l.family_id, f.family_name
HAVING SUM(l.pw_wage_level = 'I') > ?
   AND COUNT(*) >= ?
ORDER BY level_i DESC, level_i_new_employment DESC, f.family_name ASC
LIMIT ?
"""


def scope_note(scope, state):
    """The alternatives note. It names the scope that produced the list."""
    if scope == "state":
        name = state_name(state) or state or "this state"
        return f"These are in {name}. {ALTERNATIVES_NOTE}"
    if scope == "neighbors":
        name = state_name(state) or state or "this state"
        lead = f"No similar employers in {name}, so these are in neighboring states."
        body = ALTERNATIVES_NOTE.replace(" in this state ", " in neighboring states ")
        return f"{lead} {body}"
    if state:
        name = state_name(state) or state
        lead = f"No similar employers in {name}, so these are nationwide."
    else:
        lead = "No single worksite state was named, so these are nationwide."
    body = ALTERNATIVES_NOTE.replace(" in this state ", " nationwide ")
    return f"{lead} {body}"


def _top_state(db, family_id, codes, window, states):
    state_clause = ""
    params = [family_id]
    if states:
        state_clause = f"AND worksite_state IN ({_marks(len(states))})"
        params.extend(states)
    params.extend(window)
    params.extend(codes)
    sql = f"""
SELECT worksite_state
FROM lca
WHERE family_id = ?
  AND visa_class = 'H-1B'
  {state_clause}
  AND fiscal_year IN ({_marks(len(window))})
  AND soc6 IN ({_marks(len(codes))})
GROUP BY worksite_state
ORDER BY SUM(pw_wage_level = 'I') DESC, worksite_state ASC
LIMIT 1
"""
    row = db.one(sql, params)
    return row[0] if row else (states[0] if states else "")


def _search(db, codes, states, window, family_id, baseline, limit):
    """states is a list, or None for every state. Returns employer dicts."""
    params = []
    if states:
        params.extend(states)
    params.extend(window)
    params.extend(codes)
    if family_id is not None:
        params.append(family_id)
    params.extend([baseline, SOME_MIN_FILINGS, int(limit)])
    sql = _candidate_sql(len(codes), len(window), len(states or []), family_id is not None)
    _cols, rows, _truncated = db.query(sql, params, max_rows=max(int(limit), 1))
    return rows


def _family_name(db, family_id):
    if family_id is None:
        return None
    row = db.one("SELECT family_name FROM families WHERE family_id = ?", (family_id,))
    return row[0] if row else None


def similar_employers(
    db, family_id=None, role_soc6=None, state=None, years=None, role_family=None, limit=TOP_N,
):
    """Employers in the same role family and state with a stronger Level I record."""
    codes = [c for c in (role_soc6 or []) if c]
    state_norm = (state or "").strip().upper()
    if not codes:
        return _empty(
            "A role family is needed to find similar employers.",
            state=state_norm or None,
            role_soc6=codes,
        )
    if state_norm and not _STATE.match(state_norm):
        return _empty(
            "A role family and a two-letter state are needed to find similar employers.",
            state=state_norm or None,
            role_soc6=codes,
        )
    bad = [c for c in codes if not _SOC6.match(c)]
    if bad:
        return _empty("A role family code was not a 6-digit SOC code.", state=state_norm, role_soc6=codes)
    years = list(years) if years is not None else db_years(db)
    window = recent_years(years)
    if not window:
        return _empty("The database has no fiscal years.", state=state_norm, role_soc6=codes, years=window)

    home = state_norm if _STATE.match(state_norm) else ""
    current_hist = company_history(db, family_id, role_soc6=codes, state=home or None, years=years)
    current_hist["family_name"] = _family_name(db, family_id)
    current_totals = _recent_totals(current_hist, window) if family_id is not None else {
        "filings": 0, "level_i": 0, "level_i_new_employment": 0,
    }
    baseline = current_totals["level_i"]
    given_role = (role_family or "").strip()
    if given_role:
        label = given_role
    elif home:
        label = _role_label(db, codes, home, window, "")
    else:
        label = ", ".join(codes)
    span = _year_span(window)

    scopes = []
    if home:
        scopes.append(("state", [home]))
        near = [code for code in neighbors(home) if code != home]
        if near:
            scopes.append(("neighbors", near))
    scopes.append(("nationwide", None))

    employers = []
    scope = "nationwide" if not home else "state"
    for scope, states in scopes:
        rows = _search(db, codes, states, window, family_id, baseline, limit)
        built = []
        for row in rows:
            top = _top_state(db, row[0], codes, window, states)
            if not top:
                continue
            if states and len(states) == 1:
                hist = company_history(db, row[0], role_soc6=codes, state=states[0], years=years)
                totals = _recent_totals(hist, window)
            else:
                totals = {
                    "filings": int(row[2]),
                    "level_i": int(row[3]),
                    "level_i_new_employment": int(row[4]),
                }
            if totals["level_i"] <= baseline or totals["filings"] < SOME_MIN_FILINGS:
                continue
            built.append(_alternative(row[1], totals, label, top, span))
        if built:
            employers = built
            break
        employers = []

    employers.sort(key=lambda r: (-r["level_i_filings"], -r["new_employment_filings"], r["employer_name"]))
    employers = employers[: int(limit)]

    current = None
    if family_id is not None and home:
        current = _alternative(current_hist.get("family_name"), current_totals, label, home, span)
    if not employers:
        where = home or "any state"
        reason = (
            f"No other employer in {where} has more entry-level filings for this role "
            f"in {span}, with at least {SOME_MIN_FILINGS} H-1B filings in that slice."
        )
        shown = False
        chart = None
        note = NOTE
        scope = "nationwide" if not home else scope
    else:
        where = {"state": home, "neighbors": "neighboring states", "nationwide": "all states"}[scope]
        reason = f"Similar employers in {where} for this role family, {span}."
        shown = True
        title = f"Entry-level (Level I) certified H-1B filings for {label} in {where}, {span}"
        chart = alternatives_chart(employers, title)
        note = scope_note(scope, home or None)
    return {
        "shown": shown,
        "reason": reason,
        "note": note,
        "scope": scope if shown or not employers else scope,
        "employers": employers,
        "current": current,
        "chart": chart,
        "years": window,
        "state": home or None,
        "role_soc6": codes,
    }


def alternatives_for_verdict(db, verdict, **kwargs):
    """Feature B runs for CLOSED, OPEN WITH RISK, and UNCLEAR. Other verdicts skip it."""
    if verdict not in ALTERNATIVE_VERDICTS:
        return _empty(
            "Alternatives are shown for CLOSED, OPEN WITH RISK, and UNCLEAR.",
            state=(kwargs.get("state") or "").upper() or None,
            role_soc6=list(kwargs.get("role_soc6") or []),
        )
    return similar_employers(db, **kwargs)
