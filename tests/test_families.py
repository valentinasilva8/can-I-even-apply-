"""Company family rules (D-047) and alias resolution."""
from pathlib import Path

import pytest

from app.data.namenorm import dba_parts, normalize
from offline import families as F
from offline.families import Entity


def ents():
    return [
        Entity("deloitte", "Deloitte Services LP", 300, 300, {"11-1111111": 300}, naics2="54"),
        Entity("deloitte consulting", "Deloitte Consulting LLP", 900, 900, {"22-2222222": 900}, naics2="54"),
        Entity("deloitte tax", "Deloitte Tax LLP", 50, 50, {}, naics2="54"),
        Entity("google", "Google LLC", 5000, 5000, {"12-3456789": 5000}),
        Entity("google inc", "Google Inc.", 10, 10, {"12-3456789": 10}),
        Entity("chewy", "Chewy, Inc.", 400, 400, {"98-7654321": 399, "12-3456789": 1}),
        Entity("american express", "American Express Co", 500, 500, {}),
        Entity("american airlines", "American Airlines", 400, 400, {}),
        Entity("american", "American Inc", 200, 200, {}),
        Entity("tesla", "Tesla, Inc.", 800, 800, {}),
        Entity("tesla dentistry", "Tesla Dentistry LLC", 5, 5, {}),
        Entity("citibank", "Citibank, N.A.", 900, 900, {}),
        Entity("citigroup global markets", "Citigroup Global Markets", 100, 100, {}),
        Entity("citi diamonds", "Citi Diamonds", 2, 2, {}),
        Entity("tiny", "Tiny LLC", 1, 1, {"000000000": 1}),
        Entity("tiny two", "Tiny Two LLC", 1, 1, {"000000000": 1}),
    ]


OVERRIDES = {
    "families": [{"name": "Citi", "prefixes": ["citigroup"], "members": ["Citibank, N.A."]}],
    "keep_separate": ["tesla dentistry"],
}


@pytest.fixture
def result():
    return F.build_families(ents(), OVERRIDES)


def same(r, a, b):
    return r.family_of[a] == r.family_of[b]


def test_big_filer_prefix_links_brand_entities(result):
    assert same(result, "deloitte", "deloitte consulting")
    assert same(result, "deloitte", "deloitte tax")


def test_fein_links_variants_but_only_through_the_main_fein(result):
    assert same(result, "google", "google inc")
    assert not same(result, "google", "chewy"), "one stray FEIN row must not merge companies"


def test_generic_single_word_heads_do_not_merge(result):
    assert not same(result, "american express", "american airlines")
    assert not same(result, "american", "american express")


def test_keep_separate_and_overrides(result):
    assert not same(result, "tesla", "tesla dentistry")
    assert same(result, "citibank", "citigroup global markets")
    assert not same(result, "citibank", "citi diamonds")
    fam = next(f for f in result.families if f["family_id"] == result.family_of["citibank"])
    assert fam["family_name"] == "Citi" and fam["how"] == "override"


def test_placeholder_fein_ignored(result):
    assert F.clean_fein("00-0000000") is None and F.clean_fein("12-3456789") == "123456789"
    assert not same(result, "tiny", "tiny two")


def test_family_ids_are_stable_and_sorted_by_size(result):
    again = F.build_families(ents(), OVERRIDES)
    assert again.family_of == result.family_of
    sizes = [f["n_filings"] for f in result.families]
    assert sizes == sorted(sizes, reverse=True)


def test_aliases_resolve_to_override_name_or_employer(result):
    rows = F.resolve_aliases({"aliases": {"citi": "Citi", "Big G": "Google LLC"}}, result)
    got = {a: fid for a, _, fid in rows}
    assert got["citi"] == result.family_of["citibank"]
    assert got["big g"] == result.family_of["google"]


def test_unknown_alias_target_fails_the_build(result):
    with pytest.raises(ValueError, match="not found"):
        F.resolve_aliases({"aliases": {"xyz": "No Such Company"}}, result)


def test_prefix_requires_the_same_naics2():
    same = F.build_families([
        Entity("acme", "Acme", 200, 200, {}, naics2="54"),
        Entity("acme labs", "Acme Labs", 10, 10, {}, naics2="54"),
    ], {"families": [], "keep_separate": []})
    assert same.family_of["acme"] == same.family_of["acme labs"]
    different = F.build_families([
        Entity("acme", "Acme", 200, 200, {}, naics2="54"),
        Entity("acme labs", "Acme Labs", 10, 10, {}, naics2="62"),
    ], {"families": [], "keep_separate": []})
    assert different.family_of["acme"] != different.family_of["acme labs"]
    missing = F.build_families([
        Entity("acme", "Acme", 200, 200, {}, naics2="54"),
        Entity("acme labs", "Acme Labs", 10, 10, {}, naics2=None),
    ], {"families": [], "keep_separate": []})
    assert missing.family_of["acme"] != missing.family_of["acme labs"]


def test_display_name_is_the_latest_year_member():
    """The smaller member wins the display name when it has more filings in the latest year."""
    result = F.build_families([
        Entity("oldco", "OLDCO INC", 500, 500, {}, naics2="54", filings_latest=1),
        Entity("oldco services", "Oldco Services LLC", 20, 20, {}, naics2="54", filings_latest=40),
    ], {"families": [], "keep_separate": []})
    fam = next(f for f in result.families if f["family_id"] == result.family_of["oldco"])
    assert fam["family_name"] == "Oldco Services LLC"


def test_dba_brand_does_not_change_the_legal_name_key():
    assert normalize("People Center, Inc. d/b/a Rippling") == "people center"
    assert dba_parts("People Center, Inc. d/b/a Rippling") == ("rippling", "Rippling")
    assert normalize("DBA Media LLC") == ""
    assert dba_parts("DBA Media LLC")[0] == "media"
    assert dba_parts("d/b/a Rinker Materials")[0] == "rinker materials"
    assert dba_parts("Acme Corp") == ("", "")


def test_sea_grant_stays_out_of_indiana_university_on_the_next_rebuild():
    """Family 166. The shipped DB is not rebuilt; the override is waiting for the next build (D-067)."""
    cfg = F.load_yaml(Path(__file__).resolve().parent.parent / "data" / "family_overrides.yaml")
    alone = {normalize(n) for n in cfg["keep_separate"]}
    assert "south carolina sea grant consortium" in alone


def test_explicit_members_group_names_that_stay_out_of_automatic_links():
    result = F.build_families([
        Entity("vumc", "VUMC", 10, 10, {}),
        Entity("vumc typo", "VUMC Typo", 1, 1, {}),
    ], {"families": [{"name": "VUMC", "members": ["VUMC", "VUMC Typo"]}],
        "keep_separate": ["vumc", "vumc typo"]})
    assert result.family_of["vumc"] == result.family_of["vumc typo"]
    fam = next(f for f in result.families if f["family_id"] == result.family_of["vumc"])
    assert fam["family_name"] == "VUMC"
