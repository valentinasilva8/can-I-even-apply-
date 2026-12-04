"""Vega-Lite specs built from query results (D-025).

The alternatives chart is built here, in code, from the history numbers. The page
that draws it is Phase 6. This module does not fetch anything.
"""

LEVEL_I = "Entry-level wage tier (Level I)"
LEVEL_I_NEW = "Level I and new employment"


def alternatives_chart(rows, years_label: str) -> dict | None:
    """Grouped bar chart comparing this employer with similar employers.

    rows: dicts with family_name, level_i, level_i_new_employment, is_current.
    Returns None when there is nothing to compare.
    """
    if not rows:
        return None
    values = []
    for row in rows:
        name = row["family_name"] or "Unknown employer"
        if row.get("is_current"):
            name = f"{name} (this employer)"
        values.append({"employer": name, "measure": LEVEL_I, "filings": int(row["level_i"])})
        values.append({
            "employer": name,
            "measure": LEVEL_I_NEW,
            "filings": int(row["level_i_new_employment"]),
        })
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "description": (
            f"Entry-level H-1B filings for the same role family and state, {years_label}. "
            "Level I is the entry-level wage tier, not a count of new graduates."
        ),
        "data": {"values": values},
        "mark": "bar",
        "encoding": {
            "x": {"field": "employer", "type": "nominal", "title": "Employer"},
            "y": {"field": "filings", "type": "quantitative", "title": f"Filings, {years_label}"},
            "color": {"field": "measure", "type": "nominal", "title": "Measure"},
            "xOffset": {"field": "measure"},
        },
    }
