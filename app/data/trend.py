"""Fixed SQL for wage levels and the extra history slices the charts and tools use (D-008, D-085, D-088).

Values are parameters. The only text that changes is the number of placeholders.
"""
WAGE_LEVELS = ("I", "II", "III", "IV")
WAGE_LABELS = {"I": "Level I", "II": "Level II", "III": "Level III", "IV": "Level IV"}


def _marks(n):
    return ",".join("?" * n)


def wage_breakdown(db, family_id, years, role_soc6=None):
    """Counts of certified H-1B LCAs by wage level. Levels I to IV are always present."""
    years = list(years)
    if not years:
        return {"levels": [{"wage_level": level, "label": WAGE_LABELS[level], "filings": 0} for level in WAGE_LEVELS],
                "unknown": 0, "role_filtered": bool(role_soc6)}
    params = [family_id, *years]
    sql = (
        "SELECT pw_wage_level, COUNT(*) AS filings FROM lca "
        "WHERE family_id = ? AND visa_class = 'H-1B' "
        f"AND fiscal_year IN ({_marks(len(years))})"
    )
    if role_soc6:
        sql += f" AND soc6 IN ({_marks(len(role_soc6))})"
        params.extend(role_soc6)
    sql += " GROUP BY pw_wage_level"
    _, rows, _ = db.query(sql, params, max_rows=20)
    counts = {level: n for level, n in rows}
    levels = [{"wage_level": level, "label": WAGE_LABELS[level], "filings": int(counts.get(level) or 0)}
              for level in WAGE_LEVELS]
    unknown = sum(int(n or 0) for level, n in counts.items() if level not in WAGE_LEVELS)
    return {"levels": levels, "unknown": unknown, "role_filtered": bool(role_soc6)}


def level_i_by_state(db, family_id, years, states, role_soc6=None):
    """Entry-level filings in each of `states`. Missing states come back as zero."""
    states = list(states)
    if not states:
        return []
    years = list(years)
    params = [family_id, *years, *states]
    sql = (
        "SELECT worksite_state, COUNT(*) AS filings FROM lca "
        "WHERE family_id = ? AND visa_class = 'H-1B' AND pw_wage_level = 'I' "
        f"AND fiscal_year IN ({_marks(len(years))}) "
        f"AND worksite_state IN ({_marks(len(states))})"
    )
    if role_soc6:
        sql += f" AND soc6 IN ({_marks(len(role_soc6))})"
        params.extend(role_soc6)
    sql += " GROUP BY worksite_state"
    _, rows, _ = db.query(sql, params, max_rows=60)
    found = {state: int(n or 0) for state, n in rows}
    return [{"state": state, "filings": found.get(state, 0)} for state in states]


def slice_count(db, family_id, years, fiscal_year=None, wage_level=None, state=None, role_soc6=None):
    """One fixed count for the extra-slice tool. Every filter is a bound parameter."""
    years = list(years)
    clauses = ["family_id = ?", "visa_class = 'H-1B'"]
    params = [family_id]
    if fiscal_year is not None:
        clauses.append("fiscal_year = ?")
        params.append(fiscal_year)
    else:
        clauses.append(f"fiscal_year IN ({_marks(len(years))})")
        params.extend(years)
    if wage_level is not None:
        clauses.append("pw_wage_level = ?")
        params.append(wage_level)
    if state is not None:
        clauses.append("worksite_state = ?")
        params.append(state)
    if role_soc6:
        clauses.append(f"soc6 IN ({_marks(len(role_soc6))})")
        params.extend(role_soc6)
    sql = ("SELECT COUNT(*) AS filings, COALESCE(SUM(pw_wage_level = 'I'), 0) AS level_i "
           "FROM lca WHERE " + " AND ".join(clauses))
    row = db.one(sql, params)
    return {"filings": int(row[0] or 0), "level_i": int(row[1] or 0)}
