"""Company family rules (D-047) and alias resolution."""
import pytest

from offline import families as F
from offline.families import Entity


def ents():
    return [
        Entity("deloitte", "Deloitte Services LP", 300, 300, {"11-1111111": 300}),
        Entity("deloitte consulting", "Deloitte Consulting LLP", 900, 900, {"22-2222222": 900}),
        Entity("deloitte tax", "Deloitte Tax LLP", 50, 50, {}),
        Entity("google", "Google LLC", 5000, 5000, {"33-3333333": 5000}),
        Entity("google inc", "Google Inc.", 10, 10, {"33-3333333": 10}),
        Entity("chewy", "Chewy, Inc.", 400, 400, {"44-4444444": 399, "33-3333333": 1}),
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
