"""Posting-level gold for a planted row.

The inserted sentence is not the whole posting. Gold is the most restrictive
label across that sentence and any original sentence that matches LABELING.md.
real_sentences.csv is not read and is not changed.
"""
import re

from app.pipeline.prescan import label_sentence, sentences

# LABELING.md: required citizenship or clearance, then excludes F-1, then no
# sponsorship, then work authorization only, then an explicit welcome, then
# preferred clearance, then silent.
_ORDER = (
    ("citizenship_or_clearance_required", "yes"),
    ("excludes_f1_students", "na"),
    ("no_sponsorship_offered", "na"),
    ("authorized_to_work_only", "na"),
    ("explicitly_welcomes", "na"),
    ("citizenship_or_clearance_required", "no"),
    ("silent", "na"),
)


def inserted_only_label(sentence: str) -> str:
    """The old gold: the inserted sentence alone, before original text was checked."""
    text = sentence or ""
    if re.search(r"\bin the future\b", text, re.I) or re.search(r"\b(opt|cpt|f-?1)\b", text, re.I):
        return "excludes_f1_students"
    return "no_sponsorship_offered"


def _key(label: str, mandatory: str) -> tuple[str, str]:
    if label == "citizenship_or_clearance_required":
        return (label, "yes" if mandatory == "yes" else "no")
    return (label, "na")


def _rank(label: str, mandatory: str) -> int:
    return _ORDER.index(_key(label, mandatory))


def original_text(description: str, planted_sentence: str) -> str:
    text = description or ""
    sentence = (planted_sentence or "").strip()
    if sentence and sentence in text:
        return text.replace(sentence, " ", 1)
    return text


def planted_posting_gold(row: dict) -> dict:
    """Most restrictive label on the inserted sentence and the original text."""
    inserted = row.get("planted_sentence") or ""
    label, mandatory = label_sentence(inserted)
    if label == "silent":
        label = inserted_only_label(inserted)
        mandatory = "na"
    best = {
        "label": label,
        "mandatory": mandatory,
        "quote": inserted,
        "basis": "inserted",
    }
    for sent in sentences(original_text(row.get("description") or "", inserted)):
        sent_label, sent_mandatory = label_sentence(sent)
        if sent_label == "silent":
            continue
        if _rank(sent_label, sent_mandatory) < _rank(best["label"], best["mandatory"]):
            best = {
                "label": sent_label,
                "mandatory": sent_mandatory,
                "quote": sent if len(sent) <= 400 else sent[:400],
                "basis": "original",
            }
    return best


def planted_gold_changes(rows) -> list[dict]:
    """Rows whose posting-level gold differs from the inserted sentence alone."""
    changes = []
    for row in rows:
        if row.get("planted") != "yes":
            continue
        old = inserted_only_label(row.get("planted_sentence") or "")
        gold = planted_posting_gold(row)
        if gold["label"] == old and gold["mandatory"] == "na":
            continue
        changes.append({
            "id": row.get("id", ""),
            "company": row.get("company", ""),
            "old_label": old,
            "new_label": gold["label"],
            "new_mandatory": gold["mandatory"],
            "basis": gold["basis"],
            "quote": gold["quote"],
        })
    return changes
