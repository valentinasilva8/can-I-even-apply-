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
from app.notes import LOTTERY_NOTE, NO_RECORD_NOTE

TOP_N = 5
_SOC6 = re.compile(r"^\d{2}-\d{4}$")
_STATE = re.compile(r"^[A-Za-z]{2}$")

ALTERNATIVE_VERDICTS = frozenset({"CLOSED", "OPEN WITH RISK", "UNCLEAR"})

NOTE = (
    "These employers filed more entry-level (Level I) H-1Bs for this role family in this state "
    "during the recent fiscal years. A filing history is not a promise they will sponsor this role. "
    + NO_RECORD_NOTE
)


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


def _candidate_sql(n_codes, n_years, exclude_family):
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
  AND l.worksite_state = ?
  AND l.fiscal_year IN ({_marks(n_years)})
  AND l.soc6 IN ({_marks(n_codes)})
  {exclude}
GROUP BY l.family_id, f.family_name
HAVING SUM(l.pw_wage_level = 'I') > ?
   AND COUNT(*) >= ?
ORDER BY level_i DESC, level_i_new_employment DESC, f.family_name ASC
LIMIT ?
"""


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
    if not codes or not _STATE.match(state or ""):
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

    current_hist = company_history(db, family_id, role_soc6=codes, state=state_norm, years=years)
    current_hist["family_name"] = _family_name(db, family_id)
    current_totals = _recent_totals(current_hist, window) if family_id is not None else {
        "filings": 0, "level_i": 0, "level_i_new_employment": 0,
    }
    baseline = current_totals["level_i"]
    params = [state_norm, *window, *codes]
    if family_id is not None:
        params.append(family_id)
    params.extend([baseline, SOME_MIN_FILINGS, int(limit)])
    sql = _candidate_sql(len(codes), len(window), family_id is not None)
    _cols, rows, _truncated = db.query(sql, params, max_rows=max(int(limit), 1))

    label = _role_label(db, codes, state_norm, window, role_family)
    span = _year_span(window)
    employers = []
    for row in rows:
        hist = company_history(db, row[0], role_soc6=codes, state=state_norm, years=years)
        totals = _recent_totals(hist, window)
        if totals["level_i"] <= baseline or totals["filings"] < SOME_MIN_FILINGS:
            continue
        employers.append(_alternative(row[1], totals, label, state_norm, span))
    employers.sort(key=lambda r: (-r["level_i_filings"], -r["new_employment_filings"], r["employer_name"]))
    employers = employers[: int(limit)]

    current = None
    if family_id is not None:
        current = _alternative(current_hist.get("family_name"), current_totals, label, state_norm, span)
    if not employers:
        reason = (
            f"No other employer in {state_norm} has more entry-level filings for this role "
            f"in {span}, with at least {SOME_MIN_FILINGS} H-1B filings in that slice."
        )
        shown = False
        chart = None
    else:
        reason = f"Similar employers in {state_norm} for this role family, {span}."
        shown = True
        title = (
            f"Entry-level (Level I) certified H-1B filings for {label} in {state_norm}, {span}"
        )
        chart = alternatives_chart(employers, title)
    return {
        "shown": shown,
        "reason": reason,
        "note": NOTE,
        "employers": employers,
        "current": current,
        "chart": chart,
        "years": window,
        "state": state_norm,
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
