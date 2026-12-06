"""The what-this-means table covers every verdict, category, and situation."""
import re
from pathlib import Path

from app.config import ROOT

VERDICTS = ("OPEN", "OPEN WITH RISK", "CLOSED", "NOT MENTIONED", "UNCLEAR")
CATEGORIES = (
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
)
SITUATIONS = ("CPT", "OPT", "STEM OPT")

EXAMPLES = {
    "OPEN WITH RISK|authorized_to_work_only|CPT": (
        "You can likely do this internship on CPT, since CPT is work authorization, "
        "but the posting never says whether they sponsor."
    ),
    "OPEN WITH RISK|no_sponsorship_offered|OPT": (
        "You could start on OPT, but they say they will not sponsor, "
        "so the job would likely end when OPT ends."
    ),
    "NOT MENTIONED|silent|OPT": (
        "This posting does not mention sponsorship, OPT, or CPT, "
        "so it does not say whether you can apply."
    ),
    "CLOSED|excludes_f1_students|CPT": (
        "This posting excludes students on F-1 visas, so it is closed for CPT."
    ),
}


def _table():
    text = (ROOT / "app" / "static" / "means.js").read_text(encoding="utf-8")
    return dict(re.findall(r"'([^']+)': '([^']*)'", text))


def test_every_verdict_category_and_situation_has_one_sentence():
    table = _table()
    expected = {
        f"{verdict}|{category}|{situation}"
        for verdict in VERDICTS
        for category in CATEGORIES
        for situation in SITUATIONS
    }
    assert expected <= set(table)
    assert len(table) == len(expected)
    for key, sentence in table.items():
        assert sentence.endswith(".")
        assert "!" not in sentence
        assert "you should apply" not in sentence.lower()
        assert sentence.strip() == sentence


def test_the_named_examples_are_editable_sentences():
    table = _table()
    for key, sentence in EXAMPLES.items():
        assert table[key] == sentence


def test_means_reads_the_card_category():
    text = (ROOT / "app" / "static" / "means.js").read_text(encoding="utf-8")
    assert "card.category" in text
    assert "function categoryFor" not in text
