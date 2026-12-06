"""Vega-Lite specs for the history card and for Text2SQL answers (D-025, D-085, D-090).

Code builds every spec. The follow-up path may only ask for a bar or a line.
Anything else is rejected before it is returned.
"""
from app.data.history import LOTTERY_NOTE
from app.schemas.card import FISCAL_YEARS, build_alternatives_spec

VEGA_SCHEMA = "https://vega.github.io/schema/vega-lite/v5.json"
MARKS = ("bar", "line")
TOP_KEYS = {"$schema", "description", "title", "data", "mark", "encoding"}
CHANNEL_KEYS = {"field", "type", "title", "sort"}
CHANNELS = {"x", "y", "color"}
FIELD_TYPES = {"quantitative", "nominal", "ordinal"}
FORBIDDEN_KEYS = {
    "transform", "layer", "hconcat", "vconcat", "concat", "facet", "repeat", "spec",
    "params", "datasets", "url", "signals", "resolve",
}
LINE_X = {"fiscal_year", "source_quarter"}
# Visible words for column names. The data key stays the column so the spec still validates.
_AXIS_TITLES = {
    "fiscal_year": "Fiscal year",
    "source_quarter": "Quarter",
    "filings": "Filings",
    "n": "Filings",
    "count": "Filings",
    "pw_wage_level": "Wage level",
    "worksite_state": "State",
    "employer_state": "State",
    "employer_name": "Employer",
    "job_title": "Job title",
    "soc_title": "Occupation",
    "annual_wage": "Wage",
}
_WAGE_LABELS = {"I": "Level I", "II": "Level II", "III": "Level III", "IV": "Level IV"}


class ChartRejected(ValueError):
    pass


def _scalars(value):
    return value is None or isinstance(value, (str, int, float, bool))


def _walk_forbidden(node, path=""):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in FORBIDDEN_KEYS:
                raise ChartRejected(f"{path}.{key} is not allowed in a chart spec")
            _walk_forbidden(value, f"{path}.{key}")
    elif isinstance(node, list):
        for i, value in enumerate(node):
            _walk_forbidden(value, f"{path}[{i}]")


def validate_spec(spec):
    """Raise ChartRejected unless spec is a bar or line Vega-Lite chart over inline data."""
    if not isinstance(spec, dict):
        raise ChartRejected("a chart spec must be an object")
    extra = set(spec) - TOP_KEYS
    if extra:
        raise ChartRejected(f"unexpected chart keys: {sorted(extra)}")
    if spec.get("$schema") != VEGA_SCHEMA:
        raise ChartRejected("chart schema must be Vega-Lite v5")
    description = spec.get("description")
    title = spec.get("title")
    if not isinstance(description, str) or "Counts" not in description or "Fiscal years:" not in description:
        raise ChartRejected("the chart description must say what it counts and which fiscal years")
    if not isinstance(title, str) or not title.strip():
        raise ChartRejected("the chart needs a title")
    _walk_forbidden(spec)
    data = spec.get("data")
    if not isinstance(data, dict) or set(data) != {"values"} or not isinstance(data["values"], list):
        raise ChartRejected("chart data must be an inline values list")
    columns = set()
    for row in data["values"]:
        if not isinstance(row, dict) or not row:
            raise ChartRejected("each chart row must be an object")
        if any(not _scalars(v) for v in row.values()):
            raise ChartRejected("chart values must be plain numbers or text")
        columns.update(row)
    mark = spec.get("mark")
    if isinstance(mark, dict):
        if set(mark) != {"type"} or mark.get("type") not in MARKS:
            raise ChartRejected("mark must be bar or line")
        mark_type = mark["type"]
    elif mark not in MARKS:
        raise ChartRejected("mark must be bar or line")
    else:
        mark_type = mark
    encoding = spec.get("encoding")
    if not isinstance(encoding, dict) or "x" not in encoding or "y" not in encoding:
        raise ChartRejected("the chart needs x and y encodings")
    if set(encoding) - CHANNELS:
        raise ChartRejected("only x, y, and color encodings are allowed")
    for name, channel in encoding.items():
        if not isinstance(channel, dict):
            raise ChartRejected(f"{name} encoding must be an object")
        allowed = set(CHANNEL_KEYS)
        if name == "color":
            allowed |= {"scale", "legend"}
        if set(channel) - allowed:
            raise ChartRejected(f"unexpected keys on {name}")
        field = channel.get("field")
        if not isinstance(field, str) or field not in columns:
            raise ChartRejected(f"{name} field is not in the chart data")
        if channel.get("type") not in FIELD_TYPES:
            raise ChartRejected(f"{name} type is not allowed")
        if "sort" in channel and not (isinstance(channel["sort"], list) and all(_scalars(v) for v in channel["sort"])):
            raise ChartRejected("sort must be a list of plain values")
        if name == "color":
            _check_color(channel)
    quant = [name for name in ("x", "y") if encoding[name].get("type") == "quantitative"]
    if len(quant) != 1:
        raise ChartRejected("one axis must be the numeric one")
    number_field = encoding[quant[0]]["field"]
    for row in data["values"]:
        if not isinstance(row.get(number_field), (int, float)) or isinstance(row.get(number_field), bool):
            raise ChartRejected("the numeric axis must be a number")
    if mark_type == "line" and encoding["x"]["field"] not in LINE_X:
        raise ChartRejected("a line chart is only allowed when x is fiscal_year or source_quarter")
    if ("entry-level" in description.lower() or "Level I" in description) and "17.8%" not in description:
        raise ChartRejected("a chart that shows entry-level filings must include the lottery note")
    return spec


def _check_color(channel):
    """A comparison bar may color one employer. No other scale is allowed."""
    if "legend" in channel and channel["legend"] is not None:
        raise ChartRejected("the color legend is not shown")
    if "scale" not in channel:
        return
    scale = channel["scale"]
    if not isinstance(scale, dict) or set(scale) - {"domain", "range"}:
        raise ChartRejected("the color scale may only set domain and range")
    if scale.get("range") != ["#2F5D5B", "#B9C7C3"]:
        raise ChartRejected("the color scale is limited to the two chart colors")
    domain = scale.get("domain")
    if not isinstance(domain, list) or not domain or any(not isinstance(item, str) for item in domain):
        raise ChartRejected("the color domain must be a list of labels")


def _description(what, employer, years_label, extra=""):
    text = f"Counts {what} for {employer}. Fiscal years: {years_label}."
    if extra:
        text += " " + extra
    return text


def _employer(name):
    return " ".join((name or "this employer").split()) or "this employer"


def _spec(description, title, values, mark, x_field, x_title, x_type, y_field, y_title, color_field=None, sort=None):
    encoding = {
        "x": {"field": x_field, "type": x_type, "title": x_title},
        "y": {"field": y_field, "type": "quantitative", "title": y_title},
    }
    if sort is not None:
        encoding["x"]["sort"] = list(sort)
    if color_field:
        encoding["color"] = {"field": color_field, "type": "nominal", "title": "What is counted"}
    spec = {
        "$schema": VEGA_SCHEMA,
        "description": description,
        "title": title,
        "data": {"values": values},
        "mark": mark,
        "encoding": encoding,
    }
    return validate_spec(spec)


def _chart(chart_id, counts, years_label, spec, lottery=False, sentence=None):
    return {
        "id": chart_id,
        "counts": counts,
        "fiscal_years": years_label,
        "lottery_note": LOTTERY_NOTE if lottery else None,
        "sentence": sentence,
        "spec": spec,
    }


def trend_chart(by_year, employer, years_label):
    """All certified H-1B LCAs by fiscal year, with Level I as its own series."""
    values = []
    labels = []
    for row in by_year:
        label = f"FY{row['fiscal_year']}"
        labels.append(label)
        values.append({"fiscal_year": label, "series": "Certified H-1B LCAs", "filings": int(row["filings"])})
        values.append({
            "fiscal_year": label,
            "series": "Entry-level wage tier (Level I)",
            "filings": int(row["level_i"]),
        })
    what = "certified H-1B LCAs (one row is one filing), with the entry-level wage tier (Level I) shown separately"
    description = _description(what, _employer(employer), years_label, LOTTERY_NOTE)
    spec = _spec(
        description,
        f"Certified H-1B LCAs by fiscal year, {years_label}",
        values, "line", "fiscal_year", "Fiscal year", "ordinal", "filings", "Certified H-1B LCAs",
        color_field="series", sort=labels,
    )
    return _chart(
        "trend",
        "certified H-1B LCAs, with the entry-level wage tier (Level I) shown separately",
        years_label, spec, lottery=True,
    )


def wage_chart(levels, unknown, employer, years_label, role_label=None):
    """Level I to IV. Filtered to the role family when one matched."""
    values = [{"wage_level": row["label"], "filings": int(row["filings"])} for row in levels]
    if role_label:
        scope = f"Filtered to {role_label}."
        counts = f"certified H-1B LCAs by wage level, filtered to {role_label}"
    else:
        scope = "All roles at this employer. No role family matched."
        counts = "certified H-1B LCAs by wage level, all roles"
    extra = scope
    if unknown:
        extra += f" {unknown} filings have no Level I to IV wage level and are not bars in this chart."
    extra += " " + LOTTERY_NOTE
    description = _description(counts, _employer(employer), years_label, extra)
    title = f"Wage levels for {role_label}, {years_label}" if role_label else f"Wage levels, all roles, {years_label}"
    spec = _spec(
        description, title, values, "bar",
        "wage_level", "Wage level", "ordinal", "filings", "Certified H-1B LCAs",
        sort=["Level I", "Level II", "Level III", "Level IV"],
    )
    return _chart("wage_levels", counts, years_label, spec, lottery=True)


def role_state_chart(by_year, recent_n, recent_label, role_label, state, employer, years_label):
    """Level I filings for one role family in one state. Omitted by the caller when either is missing."""
    sentence = f"{recent_n} entry-level filings for {role_label} in {state} in {recent_label}."
    values = [{"fiscal_year": f"FY{row['fiscal_year']}", "filings": int(row["level_i"])} for row in by_year]
    labels = [row["fiscal_year"] for row in values]
    what = (f"certified H-1B LCAs at the entry-level wage tier (Level I) for {role_label} in {state}")
    extra = (f"The sentence number is Level I filings in {recent_label}. "
             f"Bars show each fiscal year. {LOTTERY_NOTE}")
    description = _description(what, _employer(employer), years_label, extra)
    spec = _spec(
        description, sentence, values, "bar",
        "fiscal_year", "Fiscal year", "ordinal", "filings", "Entry-level (Level I) filings",
        sort=labels,
    )
    return _chart(
        "role_state",
        f"entry-level (Level I) certified H-1B LCAs for {role_label} in {state}",
        years_label, spec, lottery=True, sentence=sentence,
    )


def _axis_title(name):
    key = (name or "").strip()
    if key in _AXIS_TITLES:
        return _AXIS_TITLES[key]
    words = key.replace("_", " ").strip()
    if not words:
        return "Result"
    return words[0].upper() + words[1:]


def _year_number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip().upper()
    if text.startswith("FY"):
        text = text[2:]
    if text.isdigit():
        return int(text)
    return None


def _fill_fiscal_years(values, x_field, y_field):
    """One bar for every year in the database, with 0 where the query returned no row."""
    totals = {}
    for row in values:
        year = _year_number(row.get(x_field))
        if year is None:
            continue
        totals[year] = totals.get(year, 0) + row[y_field]
    years = list(FISCAL_YEARS)
    for year in sorted(totals):
        if year not in years:
            years.append(year)
    return [{x_field: f"FY{year}", y_field: totals.get(year, 0)} for year in years]


def followup_chart(choice, columns, rows, employer, years_label, mentions_entry_level=False):
    """Build a bar or line spec from a whitelist choice. Reject every other mark."""
    if not isinstance(choice, dict):
        raise ChartRejected("chart choice must be an object")
    chart = choice.get("chart") or "none"
    if chart == "none":
        return None
    if chart not in MARKS:
        raise ChartRejected(f"chart {chart!r} is outside the whitelist (bar, line, or none)")
    x = choice.get("x") or ""
    y = choice.get("y") or ""
    if x not in columns or y not in columns:
        raise ChartRejected("x and y must be columns in the result")
    if x == "employer_fein" or y == "employer_fein":
        raise ChartRejected("that column is not available")
    x_field = "fiscal_year" if x == "fiscal_year" else x
    values = []
    for row in rows:
        rec = dict(zip(columns, row))
        y_value = rec[y]
        if isinstance(y_value, bool) or not isinstance(y_value, (int, float)):
            raise ChartRejected("the y column must be numeric to chart it")
        x_value = rec[x]
        if not _scalars(x_value):
            raise ChartRejected("the x column must be plain text or a number")
        if x == "pw_wage_level":
            x_value = _WAGE_LABELS.get(str(x_value).strip().upper(), x_value)
        values.append({x_field: x_value, y: y_value})
    if x == "fiscal_year":
        values = _fill_fiscal_years(values, x_field, y)
    # Four points or fewer read more clearly as bars, including a full FY2023–FY2026 axis.
    if len(values) <= 4:
        chart = "bar"
    elif chart == "line" and x not in LINE_X:
        raise ChartRejected("a line chart is only allowed when x is fiscal_year or source_quarter")
    sort = [row[x_field] for row in values] if x == "fiscal_year" else None
    x_title = _axis_title(x_field)
    y_title = _axis_title(y)
    if mentions_entry_level:
        y_title = "Entry-level filings"
    extra = LOTTERY_NOTE if mentions_entry_level else ""
    what = y_title.lower()
    if mentions_entry_level:
        what += " (this result is about the entry-level wage tier, Level I)"
    description = _description(what, _employer(employer), years_label, extra)
    if mentions_entry_level and x == "fiscal_year":
        title = "Entry-level filings by fiscal year"
    elif mentions_entry_level:
        title = f"{y_title} by {x_title}"
    else:
        title = f"{y_title} by {x_title}, {years_label}"
    spec = _spec(description, title, values, chart, x_field, x_title, "ordinal", y, y_title, sort=sort)
    return _chart("followup", what, years_label, spec, lottery=mentions_entry_level)


THIS_EMPLOYER = "This employer"
OTHER_COMPANIES = "Other companies"


def comparison_chart(rows, employer, role_label, state_label, years_label):
    """Horizontal bars. The asked-about employer is Deep teal. The rest are Mist.

    rows: name, per_year, highlight. Highest filings go at the top.
    """
    values = [
        {
            "employer": row["name"],
            "filings": row["per_year"],
            "series": THIS_EMPLOYER if row.get("highlight") else OTHER_COMPANIES,
        }
        for row in rows
        if row.get("name")
    ]
    if not values:
        return None
    # This Vega build draws the first sort value at the top, so the largest filer goes first.
    order = [
        row["name"] for row in sorted(rows, key=lambda row: (-row["per_year"], (row.get("name") or "").lower()))
        if row.get("name")
    ]
    what = f"certified H-1B filings per year for {role_label} in {state_label}"
    title = f"H-1B filings a year for {role_label} in {state_label}"
    description = _description(what, _employer(employer), years_label)
    spec = {
        "$schema": VEGA_SCHEMA,
        "description": description,
        "title": title,
        "data": {"values": values},
        "mark": "bar",
        "encoding": {
            "x": {"field": "filings", "type": "quantitative", "title": "Filings a year"},
            "y": {"field": "employer", "type": "nominal", "title": "Employer", "sort": order},
            "color": {
                "field": "series",
                "type": "nominal",
                "scale": {
                    "domain": [THIS_EMPLOYER, OTHER_COMPANIES],
                    "range": ["#2F5D5B", "#B9C7C3"],
                },
                "legend": None,
            },
        },
    }
    return _chart("compare", what, years_label, validate_spec(spec))


def alternatives_chart(employers, title: str) -> dict | None:
    """One Level I bar per suggested employer.

    employers: dicts with employer_name and level_i_filings, already in chart order.
    Returns {"spec": ...} for Card.alternatives_chart, or None when fewer than two
    employers are listed. The card shows a chart only in that case.
    """
    if len(employers) < 2:
        return None
    return {"spec": build_alternatives_spec(employers, title)}

