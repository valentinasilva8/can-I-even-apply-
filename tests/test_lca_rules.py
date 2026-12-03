"""Harmonization rules (D-020)."""
import datetime as dt

from offline import lca_rules as R


def test_rename_and_missing_columns():
    hdr = R.harmonize_header(["CASE_NUMBER", " H-1B_DEPENDENT ", "EMPLOYER_NAME"])
    assert hdr == ["CASE_NUMBER", "H_1B_DEPENDENT", "EMPLOYER_NAME"]
    idx = R.column_index(hdr)
    assert idx["CASE_NUMBER"] == 0 and idx["EMPLOYER_NAME"] == 2
    assert idx["EMPLOYER_FEIN"] is None, "FY2023 has no FEIN; it becomes NULL"


def test_header_order_does_not_matter():
    a = R.column_index(R.harmonize_header(["EMPLOYER_NAME", "CASE_NUMBER"]))
    b = R.column_index(R.harmonize_header(["CASE_NUMBER", "EMPLOYER_NAME"]))
    assert a["CASE_NUMBER"] == 1 and b["CASE_NUMBER"] == 0


def test_fiscal_year_from_decision_date():
    assert R.fiscal_year("2025-09-30") == 2025
    assert R.fiscal_year("2025-10-01") == 2026
    assert R.fiscal_year("2022-12-15") == 2023
    assert R.fiscal_year(None) is None


def test_soc6():
    assert R.soc6("15-2051.00") == "15-2051"
    assert R.soc6("15-2051") == "15-2051"
    assert R.soc6("152051") is None
    assert R.soc6(None) is None


def test_wage_level_unknown_is_not_level_one():
    assert R.wage_level("I") == "I" and R.wage_level(" iv ") == "IV"
    assert R.wage_level("N/A") is None and R.wage_level("") is None and R.wage_level(None) is None


def test_cells_and_wages():
    assert R.cell(dt.datetime(2026, 1, 2, 3, 4), "DECISION_DATE") == "2026-01-02"
    assert R.cell("$1,200.50", "WAGE_RATE_OF_PAY_FROM") == 1200.5
    assert R.cell("  ", "EMPLOYER_NAME") is None
    assert R.annual_wage(50.0, "Hour") == 104000.0
    assert R.annual_wage(100000.0, "Year") == 100000.0
    assert R.annual_wage(None, "Year") is None and R.annual_wage(10.0, "Fortnight") is None


def test_naics2():
    assert R.naics2("541512") == "54"
    assert R.naics2("54-1512") == "54"
    assert R.naics2("5") is None
    assert R.naics2(None) is None and R.naics2("") is None


def test_source_order_latest_file_is_larger():
    assert R.source_order("LCA_FY2023_Q2.xlsx") > R.source_order("LCA_FY2023_Q1.xlsx")
    assert R.source_order("LCA_FY2024_Q1.xlsx") > R.source_order("LCA_FY2023_Q4.xlsx")
