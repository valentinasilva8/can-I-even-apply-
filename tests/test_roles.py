"""Role title wins. Company boilerplate does not."""
from app.data.roles import resolve_role


def test_title_wins_over_a_different_role_in_the_posting():
    fam, err = resolve_role(
        role_title="Mechanical Engineer",
        posting="Data science intern. We also hire software engineers.",
    )
    assert err == ""
    assert fam["id"] == "mechanical"
    assert fam["soc6"] == ("17-2141",)


def test_new_titles_match_their_soc_codes():
    expected = {
        "Accountant": "accountants",
        "Financial Analyst": "financial",
        "Management Analyst": "management",
        "Market Research Analyst": "market",
        "Civil Engineer": "civil",
        "Electrical Engineer": "electrical",
    }
    for title, family_id in expected.items():
        fam, err = resolve_role(role_title=title)
        assert err == "" and fam["id"] == family_id


def test_posting_is_used_only_when_there_is_no_title():
    fam, err = resolve_role(posting="We are hiring a civil engineer in Boston.")
    assert err == "" and fam["id"] == "civil"


def test_company_boilerplate_is_not_a_role():
    posting = """Warehouse Associate

About Acme:
Our data scientists and software engineers keep the catalog online.

Equal opportunity employer: we welcome data scientists of every background.
"""
    fam, err = resolve_role(posting=posting)
    assert err == ""
    assert fam is None


def test_about_the_job_is_not_boilerplate():
    posting = """About the job:
You will work as an electrical engineer.
"""
    fam, err = resolve_role(posting=posting)
    assert fam["id"] == "electrical"
