"""Keyword pre-scan: hard blocks, EEO, preferred clearance, platform fields, planted sentences."""
from pathlib import Path

from app.pipeline.prescan import prescan, split_sections

ROOT = Path(__file__).resolve().parents[1]
GRAINGER = ROOT / "data" / "examples" / "postings" / "grainger_ds_intern.txt"

PLANTED_SENTENCES = [
    "We are unable to sponsor visas for this position.",
    "Applicants must be authorized to work in the United States without sponsorship now or in the future.",
    "This role is not eligible for visa sponsorship.",
    "We will not sponsor employment visas (including H-1B) for this position.",
    "Candidates must not require employer sponsorship, now or in the future, to work in the US.",
    "No sponsorship is available for this role.",
    "Acme does not offer immigration sponsorship for this position.",
    "Please note: we cannot support visa sponsorship or OPT/STEM OPT extensions for this role.",
]


def test_us_initialism_stays_in_one_sentence():
    from app.pipeline.prescan import sentences
    assert sentences("Applicants must be U.S. citizens.") == ["Applicants must be U.S. citizens."]


def test_hard_block_citizenship_and_clearance():
    for text in (
        "Applicants must be U.S. citizens.",
        "This job is for US citizens only.",
        "U.S. citizenship is required.",
        "You must be a US person to be considered.",
        "This position is open to US persons only.",
        "Active security clearance is required.",
        "Must have an active TS/SCI clearance.",
        "Must be able to obtain a security clearance.",
        "This position is subject to ITAR.",
    ):
        hit = prescan(text)
        assert hit.hard_block, text
        assert hit.category == "citizenship_or_clearance_required", text
        assert hit.evidence_source == "employer_text"


def test_preferred_clearance_is_not_a_hard_block():
    for text in (
        "An active security clearance is preferred.",
        "Security clearance is beneficial.",
        "A TS/SCI clearance is a plus.",
        "Ability to obtain a clearance is desired but not required.",
    ):
        hit = prescan(text)
        assert hit.hard_block is False, text
        assert hit.category == "silent", text
        assert hit.preferred_clearance is True


def test_export_control_mention_without_a_requirement_is_silent():
    hit = prescan("We follow export control laws in our shipping process.")
    assert hit.category == "silent" and hit.hard_block is False


def test_eeo_citizenship_boilerplate_is_ignored():
    text = ("All qualified applicants will receive consideration for employment without regard to "
            "age, ancestry, citizenship, color, or national origin.")
    hit = prescan(text)
    assert hit.category == "silent"
    assert hit.hard_block is False
    assert hit.evidence_quote == ""


def test_planted_sponsorship_sentences_are_caught():
    """Future wording or a named OPT/CPT refusal is excludes_f1_students. The rest stay no_sponsorship_offered."""
    excludes = {
        "Applicants must be authorized to work in the United States without sponsorship now or in the future.",
        "Candidates must not require employer sponsorship, now or in the future, to work in the US.",
        "Please note: we cannot support visa sponsorship or OPT/STEM OPT extensions for this role.",
    }
    for sentence in PLANTED_SENTENCES:
        hit = prescan(sentence)
        expected = "excludes_f1_students" if sentence in excludes else "no_sponsorship_offered"
        assert hit.category == expected, sentence
        assert hit.hard_block is False
        assert hit.explicit is True


def test_authorization_without_sponsorship_is_not_a_hard_block():
    hit = prescan("US work authorization required")
    assert hit.category == "authorized_to_work_only"
    assert hit.hard_block is False
    hit = prescan("Applicants must be authorized to work in the United States.")
    assert hit.category == "authorized_to_work_only"


def test_authorization_plus_future_sponsorship_excludes_f1():
    hit = prescan(
        "Applicants must be authorized to work in the United States without sponsorship now or in the future."
    )
    assert hit.category == "excludes_f1_students"


def test_explicit_welcome():
    hit = prescan("OPT and CPT candidates are welcome to apply. We will sponsor H-1B visas.")
    assert hit.category == "explicitly_welcomes"
    assert hit.hard_block is False


def test_negated_welcome_is_not_a_welcome():
    hit = prescan("We will not sponsor visas for this role.")
    assert hit.category == "no_sponsorship_offered"


def test_platform_field_is_weaker_and_separate_from_employer_text():
    text = "At a glance\nUS work authorization required\nJob description\nAbout the team.\nWe build models.\n"
    spans = split_sections(text)
    assert [s for s, _ in spans] == ["platform_field", "employer_text"]
    hit = prescan(text)
    assert hit.category == "authorized_to_work_only"
    assert hit.evidence_source == "platform_field"
    assert "US work authorization required" in hit.evidence_quote


def test_platform_welcome_beats_employer_authorization():
    text = ("At a glance\nEligible for visa sponsorship\nJob description\n"
            "Authorization to work in the United States.\n")
    hit = prescan(text)
    assert hit.category == "explicitly_welcomes"
    assert hit.evidence_source == "platform_field"
    assert "Eligible for visa sponsorship" in hit.evidence_quote


def test_employer_refusal_still_beats_a_platform_welcome():
    text = ("At a glance\nEligible for visa sponsorship\nJob description\n"
            "Visa sponsorship is not available for this role.\n")
    hit = prescan(text)
    assert hit.category == "no_sponsorship_offered"
    assert hit.evidence_source == "employer_text"


def test_employer_text_beats_the_same_category_in_a_platform_field():
    text = ("At a glance\nUS work authorization required\nJob description\n"
            "Applicants must be authorized to work in the United States.\n")
    hit = prescan(text)
    assert hit.category == "authorized_to_work_only"
    assert hit.evidence_source == "employer_text"


def test_no_platform_headings_means_the_whole_posting_is_employer_text():
    hit = prescan("US work authorization required\nWe build models.\n")
    assert hit.evidence_source == "employer_text"


def test_grainger_posting_is_platform_field_and_not_a_hard_block():
    text = GRAINGER.read_text(encoding="utf-8")
    hit = prescan(text)
    assert hit.category == "authorized_to_work_only"
    assert hit.evidence_source == "platform_field"
    assert hit.hard_block is False
    assert "US work authorization required" in hit.evidence_quote
    # The employer's own description does not carry that restriction.
    employer = dict(split_sections(text))["employer_text"]
    assert "work authorization" not in employer.lower()
