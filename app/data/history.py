"""Fixed, tested SQL for the company history card (D-008, D-018, D-032, D-049).

Every number counts certified H-1B LCAs (D-018) of one company family. "Filings" are LCAs; "worker
positions" is the sum of TOTAL_WORKER_POSITIONS. Level I is called "entry-level wage tier (Level I)",
never "new grad". A role family is a list of 6-digit SOC codes (soc6).

The SQL below is fixed text. Only values are passed as parameters; the number of "?" for a role
family list is the only thing that varies.
"""
NO_RECORD_NOTE = ("No H-1B record does not mean this employer does not hire international students. "
                  "OPT and CPT hires leave no trace in this data.")
ENTRY_LEVEL_LABEL = "entry-level wage tier (Level I)"
# Shown wherever the card or a chart shows entry-level (Level I) filings (D-041, D-089).
LOTTERY_NOTE = (
    "Entry-level filings do not mean good lottery odds for an entry-level candidate. "
    "The lottery is weighted by wage level, and Level I offers were only 17.8% of FY2027 selections."
)

# History strength thresholds (D-049, PROPOSED). "Recent" means the last RECENT_YEARS fiscal years in the DB.
RECENT_YEARS = 2
STRONG_MIN_LEVEL_I_RECENT = 10
STRONG_MIN_LEVEL_I_NEW_RECENT = 5
SOME_MIN_FILINGS = 3
STRONG, SOME, WEAK = "strong entry-level history", "some history", "weak or no history"

_SELECT = """
SELECT fiscal_year,
       COUNT(*)                                          AS filings,
       COALESCE(SUM(total_worker_positions), 0)          AS worker_positions,
       COALESCE(SUM(pw_wage_level = 'I'), 0)             AS level_i,
       COALESCE(SUM(new_employment > 0), 0)              AS new_employment,
       COALESCE(SUM(pw_wage_level = 'I' AND new_employment > 0), 0) AS level_i_new_employment
FROM lca
WHERE family_id = ? AND visa_class = 'H-1B'"""
_GROUP = "\nGROUP BY fiscal_year ORDER BY fiscal_year"
SQL_ALL = _SELECT + _GROUP
SQL_STATE = _SELECT + " AND worksite_state = ?" + _GROUP


def _sql_role(n_codes, with_state):
    marks = ",".join("?" * n_codes)
    return _SELECT + f" AND soc6 IN ({marks})" + (" AND worksite_state = ?" if with_state else "") + _GROUP


FIELDS = ("filings", "worker_positions", "level_i", "new_employment", "level_i_new_employment")


def _slice(db, sql, params, years):
    _, rows, _ = db.query(sql, params, max_rows=100)
    by_year = {r[0]: dict(zip(FIELDS, r[1:])) for r in rows}
    series = [{"fiscal_year": y, **by_year.get(y, dict.fromkeys(FIELDS, 0))} for y in years]
    totals = {f: sum(s[f] for s in series) for f in FIELDS}
    totals["not_new_employment"] = totals["filings"] - totals["new_employment"]
    return {"totals": totals, "by_year": series}


def db_years(db):
    _, rows, _ = db.query("SELECT DISTINCT fiscal_year FROM lca WHERE fiscal_year IS NOT NULL ORDER BY fiscal_year")
    return [r[0] for r in rows]


def strength(slice_, years):
    """Returns (label, reason). Thresholds are module constants, documented in DECISIONS.md D-049."""
    if slice_ is None:
        return WEAK, "employer not found in the data"
    recent = set(years[-RECENT_YEARS:])
    rec = [s for s in slice_["by_year"] if s["fiscal_year"] in recent]
    l1 = sum(s["level_i"] for s in rec)
    l1_new = sum(s["level_i_new_employment"] for s in rec)
    total = slice_["totals"]["filings"]
    span, all_span = _span(recent), _span(years)
    if l1 >= STRONG_MIN_LEVEL_I_RECENT and l1_new >= STRONG_MIN_LEVEL_I_NEW_RECENT:
        return STRONG, f"{l1} filings at the {ENTRY_LEVEL_LABEL} in {span}, {l1_new} of them for new employment"
    if total >= SOME_MIN_FILINGS:
        return SOME, f"{total} H-1B filings in {all_span}, {l1} at Level I in {span}"
    return WEAK, f"{total} H-1B filings in {all_span}"


def _span(years):
    years = sorted(years)
    return f"FY{years[0]}" + (f" to FY{years[-1]}" if len(years) > 1 else "")


def format_years(years):
    years = [y for y in years if y is not None]
    if not years:
        return "no fiscal years in this database"
    return _span(years)


def recent_year_list(years):
    years = [y for y in years if y is not None]
    return years[-RECENT_YEARS:]


def recent_level_i(slice_, years):
    """Level I filings in the last RECENT_YEARS fiscal years. This is the D-077 context number."""
    if not slice_:
        return 0
    recent = set(recent_year_list(years))
    return sum(s["level_i"] for s in slice_["by_year"] if s["fiscal_year"] in recent)


def company_history(db, family_id, role_soc6=None, state=None, years=None):
    """Fixed history slices for one family. role_soc6: list of soc6 codes (role family) or None."""
    years = years or db_years(db)
    out = {"family_id": family_id, "years": years, "entry_level_label": ENTRY_LEVEL_LABEL,
           "note": NO_RECORD_NOTE, "role_soc6": list(role_soc6 or []), "state": state}
    if family_id is None:
        out.update({"found": False, "all_roles": None, "same_role": None, "same_role_same_state": None,
                    "same_state": None})
        out["strength"], out["strength_reason"] = strength(None, years)
        out["strength_scope"] = "not found"
        return out
    out["found"] = True
    out["all_roles"] = _slice(db, SQL_ALL, (family_id,), years)
    out["same_state"] = _slice(db, SQL_STATE, (family_id, state), years) if state else None
    codes = list(role_soc6 or [])
    out["same_role"] = _slice(db, _sql_role(len(codes), False), (family_id, *codes), years) if codes else None
    out["same_role_same_state"] = (_slice(db, _sql_role(len(codes), True), (family_id, *codes, state), years)
                                   if codes and state else None)
    scope_slice, scope = (out["same_role"], "same role family") if codes else (out["all_roles"], "all roles")
    out["strength"], out["strength_reason"] = strength(scope_slice, years)
    out["strength_scope"] = scope
    return out
