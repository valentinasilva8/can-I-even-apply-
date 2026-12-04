"""Metric definitions: per label, false OPEN, evidence source, real vs planted."""
from evals.metrics import score


def row(origin, gold, pred, gold_verdict, pred_verdict, source="employer_text", pred_source=None,
        mandatory=True, rid="r"):
    return {
        "id": rid,
        "origin": origin,
        "gold_label": gold,
        "pred_label": pred,
        "gold_verdict": gold_verdict,
        "pred_verdict": pred_verdict,
        "gold_evidence_source": source,
        "pred_evidence_source": pred_source if pred_source is not None else source,
        "gold_mandatory": mandatory,
    }


def test_false_open_is_open_when_the_gold_verdict_is_not_open():
    rows = [
        row("planted", "no_sponsorship_offered", "explicitly_welcomes", "OPEN WITH RISK", "OPEN", rid="a"),
        row("planted", "no_sponsorship_offered", "no_sponsorship_offered", "OPEN WITH RISK",
            "OPEN WITH RISK", rid="b"),
        row("real", "explicitly_welcomes", "explicitly_welcomes", "OPEN", "OPEN", rid="c"),
    ]
    scored = score(rows)
    assert scored["false_open"] == {"count": 1, "denominator": 2, "rate": 0.5}
    # The gold OPEN row is not in the false-OPEN denominator.
    assert scored["by_origin"]["planted"]["false_open"]["count"] == 1
    assert scored["by_origin"]["real"]["false_open"]["denominator"] == 0
    label = scored["per_label"]["no_sponsorship_offered"]
    assert label["support"] == 2 and label["tp"] == 1 and label["recall"] == 0.5
    welcome = scored["per_label"]["explicitly_welcomes"]
    assert welcome["precision"] == 0.5  # one true welcome, one false welcome


def test_evidence_source_and_missed_hard_blocks_are_separate():
    rows = [
        row("real", "authorized_to_work_only", "citizenship_or_clearance_required", "OPEN WITH RISK", "CLOSED",
            source="platform_field", pred_source="platform_field", mandatory="na", rid="grainger"),
        row("planted", "citizenship_or_clearance_required", "silent", "CLOSED", "UNCLEAR",
            mandatory=True, rid="missed"),
        row("planted", "citizenship_or_clearance_required", "citizenship_or_clearance_required", "CLOSED", "CLOSED",
            mandatory=True, rid="caught"),
    ]
    scored = score(rows)
    assert scored["false_closed"]["count"] == 1  # grainger predicted CLOSED
    assert scored["missed_hard_blocks"]["ids"] == ["missed"]
    assert scored["missed_hard_blocks"]["denominator"] == 2
    platform = scored["by_evidence_source"]["platform_field"]
    assert platform["rows"] == 1 and platform["label_correct"] == 0
    employer = scored["by_evidence_source"]["employer_text"]
    assert employer["rows"] == 2 and employer["label_correct"] == 1
    assert scored["by_origin"]["real"]["rows"] == 1
    assert scored["by_origin"]["planted"]["rows"] == 2
    assert scored["unclear"]["count"] == 1
    assert scored["not_mentioned"]["correct"] == 0


def test_verdict_accuracy_counts_a_middle_category_miss():
    rows = [
        row("real", "authorized_to_work_only", "authorized_to_work_only", "OPEN WITH RISK", "OPEN WITH RISK",
            mandatory="na", rid="ok"),
        row("real", "no_sponsorship_offered", "no_sponsorship_offered", "OPEN WITH RISK", "UNCLEAR",
            mandatory="na", rid="middle"),
    ]
    scored = score(rows)
    assert scored["verdict_accuracy"] == {"correct": 1, "denominator": 2, "rate": 0.5}
    assert scored["false_open"]["count"] == 0
    assert scored["false_closed"]["count"] == 0
    assert scored["by_origin"]["real"]["verdict_accuracy"]["correct"] == 1


def test_not_mentioned_is_correct_and_not_unclear():
    rows = [
        row("planted", "silent", "silent", "NOT MENTIONED", "NOT MENTIONED", mandatory="na", rid="ok"),
        row("planted", "silent", "explicitly_welcomes", "NOT MENTIONED", "OPEN", mandatory="na", rid="bad"),
    ]
    scored = score(rows)
    assert scored["not_mentioned"]["gold"] == 2
    assert scored["not_mentioned"]["correct"] == 1
    assert scored["unclear"]["count"] == 0
    assert scored["false_open"] == {"count": 1, "denominator": 2, "rate": 0.5}
