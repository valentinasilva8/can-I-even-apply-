"""Harmonization rules for DOL LCA disclosure files (D-020). Pure functions, unit tested.

Build-time only. Nothing in app/ imports this module.
"""
import datetime as dt
import re

# Older header spellings mapped to the FY2026 spelling. One line per future rename.
RENAMES = {"H-1B_DEPENDENT": "H_1B_DEPENDENT"}

# Columns read from every file (by name, never by position). EMPLOYER_FEIN is read only to form
# company families and is never written to the shipped DB (D-019).
READ_COLUMNS = [
    "CASE_NUMBER", "CASE_STATUS", "DECISION_DATE", "VISA_CLASS", "JOB_TITLE", "SOC_CODE", "SOC_TITLE",
    "FULL_TIME_POSITION", "TOTAL_WORKER_POSITIONS", "NEW_EMPLOYMENT", "CHANGE_EMPLOYER",
    "EMPLOYER_NAME", "EMPLOYER_STATE", "EMPLOYER_FEIN", "NAICS_CODE", "WORKSITE_CITY", "WORKSITE_STATE",
    "WAGE_RATE_OF_PAY_FROM", "WAGE_UNIT_OF_PAY", "PW_WAGE_LEVEL",
]
NUMERIC = {"TOTAL_WORKER_POSITIONS", "NEW_EMPLOYMENT", "CHANGE_EMPLOYER", "WAGE_RATE_OF_PAY_FROM"}
ANNUAL = {"Year": 1, "Month": 12, "Bi-Weekly": 26, "Week": 52, "Hour": 2080}
WAGE_LEVELS = {"I", "II", "III", "IV"}
FILE_RE = re.compile(r"LCA_FY(\d{4})_Q([1-4])\.xlsx$")


def harmonize_header(header):
    return [RENAMES.get(str(h).strip(), str(h).strip()) for h in header]


def column_index(header):
    """Map each READ_COLUMNS name to its position, or None when the file lacks it (becomes NULL)."""
    return {c: (header.index(c) if c in header else None) for c in READ_COLUMNS}


def cell(value, col):
    if value is None or value == "":
        return None
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()[:10]
    if col in NUMERIC:
        try:
            return float(str(value).replace(",", "").replace("$", ""))
        except ValueError:
            return None
    s = str(value).strip()
    return s or None


def fiscal_year(decision_date):
    """US federal fiscal year: Oct 1 starts the next FY. '2025-10-01' -> 2026."""
    if not decision_date or len(decision_date) < 7:
        return None
    y, m = int(decision_date[:4]), int(decision_date[5:7])
    return y + 1 if m >= 10 else y


def soc6(soc_code):
    """'15-2051.00' and '15-2051' both -> '15-2051'; malformed codes -> None."""
    if not soc_code:
        return None
    m = re.match(r"^(\d{2}-\d{4})", soc_code.strip())
    return m.group(1) if m else None


def wage_level(raw):
    """Empty and 'N/A' are unknown (None), never Level I."""
    if raw is None:
        return None
    s = str(raw).strip().upper()
    return s if s in WAGE_LEVELS else None


def annual_wage(rate, unit):
    if not rate or unit not in ANNUAL:
        return None
    return round(rate * ANNUAL[unit], 2)


def source_order(file_name):
    """Sort key so a later file is larger: FY2025 Q4 -> 20254."""
    m = FILE_RE.search(file_name)
    if not m:
        raise ValueError(f"not an LCA file name: {file_name}")
    return int(m.group(1)) * 10 + int(m.group(2))


def naics2(code):
    """First two digits of a NAICS code, or None when the code is missing or too short."""
    if code is None:
        return None
    digits = re.sub(r"\D", "", str(code))
    return digits[:2] if len(digits) >= 2 else None
