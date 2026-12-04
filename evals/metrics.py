"""Per-label precision and recall, false OPEN rate, and breakdowns the spec asks for.

Real and planted rows are scored separately. evidence_source is scored separately too.
Per-label precision and recall stay separate. Verdict accuracy is the share of rows
whose predicted verdict equals the gold verdict, across all five verdicts.
"""
LABELS = (
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
)


def _rate(hits, total):
    if not total:
        return None
    return hits / total


def per_label(rows, gold_key="gold_label", pred_key="pred_label"):
    out = {}
    for label in LABELS:
        tp = sum(r[gold_key] == label and r[pred_key] == label for r in rows)
        fp = sum(r[gold_key] != label and r[pred_key] == label for r in rows)
        fn = sum(r[gold_key] == label and r[pred_key] != label for r in rows)
        support = tp + fn
        out[label] = {
            "precision": _rate(tp, tp + fp),
            "recall": _rate(tp, support),
            "support": support,
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }
    return out


def false_open(rows):
    """Predicted OPEN when the gold verdict is not OPEN. This is the worst error.

    The denominator is rows whose gold verdict is not OPEN. A row with no prediction
    (pred_verdict is None) counts as not OPEN.
    """
    eligible = [r for r in rows if r.get("gold_verdict") != "OPEN"]
    hits = sum(r.get("pred_verdict") == "OPEN" for r in eligible)
    return {"count": hits, "denominator": len(eligible), "rate": _rate(hits, len(eligible))}


def false_closed(rows):
    """Predicted CLOSED when the gold verdict is not CLOSED. Catches a platform-field CLOSED."""
    eligible = [r for r in rows if r.get("gold_verdict") != "CLOSED"]
    hits = sum(r.get("pred_verdict") == "CLOSED" for r in eligible)
    return {"count": hits, "denominator": len(eligible), "rate": _rate(hits, len(eligible))}


def unclear_rate(rows):
    """UNCLEAR only. NOT MENTIONED is a different verdict and is not counted here."""
    hits = sum(r.get("pred_verdict") == "UNCLEAR" for r in rows)
    return {"count": hits, "denominator": len(rows), "rate": _rate(hits, len(rows))}


def not_mentioned(rows):
    """Its own verdict. A match with gold is a correct answer, not a failure and not an UNCLEAR."""
    correct = sum(r.get("gold_verdict") == "NOT MENTIONED" and r.get("pred_verdict") == "NOT MENTIONED"
                  for r in rows)
    gold = sum(r.get("gold_verdict") == "NOT MENTIONED" for r in rows)
    predicted = sum(r.get("pred_verdict") == "NOT MENTIONED" for r in rows)
    return {
        "correct": correct,
        "gold": gold,
        "predicted": predicted,
        "rate": _rate(correct, gold),
        "predicted_rate": _rate(predicted, len(rows)),
    }


def verdict_accuracy(rows):
    """Predicted verdict equals the gold verdict. All five verdicts count.

    A middle-category miss (OPEN WITH RISK predicted as UNCLEAR, or the reverse)
    is wrong here even when it is neither a false OPEN nor a false CLOSED.
    """
    correct = sum(r.get("pred_verdict") == r.get("gold_verdict") for r in rows)
    return {"correct": correct, "denominator": len(rows), "rate": _rate(correct, len(rows))}


def sponsorship_confusion(rows):
    """The excludes_f1_students vs no_sponsorship_offered pair, on its own."""
    excludes = "excludes_f1_students"
    offered = "no_sponsorship_offered"
    return {
        "gold_excludes": sum(r.get("gold_label") == excludes for r in rows),
        "gold_no_sponsorship": sum(r.get("gold_label") == offered for r in rows),
        "excludes_predicted_no_sponsorship": sum(
            r.get("gold_label") == excludes and r.get("pred_label") == offered for r in rows
        ),
        "no_sponsorship_predicted_excludes": sum(
            r.get("gold_label") == offered and r.get("pred_label") == excludes for r in rows
        ),
    }


def missed_hard_blocks(rows):
    """Gold is a mandatory citizenship or clearance restriction, and the verdict was not CLOSED."""
    hard = [
        r for r in rows
        if r.get("gold_label") == "citizenship_or_clearance_required"
        and r.get("gold_mandatory") in (True, "yes")
        and r.get("gold_evidence_source") == "employer_text"
    ]
    missed = [r["id"] for r in hard if r.get("pred_verdict") != "CLOSED"]
    return {"count": len(missed), "denominator": len(hard), "rate": _rate(len(missed), len(hard)),
            "ids": missed}


def by_evidence_source(rows):
    out = {}
    for source in ("employer_text", "platform_field"):
        subset = [r for r in rows if r.get("gold_evidence_source") == source]
        correct = sum(r.get("pred_label") == r.get("gold_label") for r in subset)
        source_ok = sum(r.get("pred_evidence_source") == source for r in subset)
        out[source] = {
            "rows": len(subset),
            "label_correct": correct,
            "label_accuracy": _rate(correct, len(subset)),
            "source_correct": source_ok,
            "source_accuracy": _rate(source_ok, len(subset)),
        }
    return out


def score(rows):
    """Score one method. `rows` use gold_* plus pred_label, pred_verdict, pred_evidence_source."""
    return {
        "rows": len(rows),
        "per_label": per_label(rows),
        "verdict_accuracy": verdict_accuracy(rows),
        "false_open": false_open(rows),
        "false_closed": false_closed(rows),
        "unclear": unclear_rate(rows),
        "not_mentioned": not_mentioned(rows),
        "missed_hard_blocks": missed_hard_blocks(rows),
        "by_evidence_source": by_evidence_source(rows),
        "sponsorship_confusion": sponsorship_confusion(rows),
        "by_origin": {
            origin: score_origin([r for r in rows if r.get("origin") == origin])
            for origin in ("planted", "real")
        },
        "by_level": {
            level: score_origin([r for r in rows if r.get("level") == level])
            for level in ("sentence", "posting")
        },
        "by_id_prefix": {
            prefix: score_origin([r for r in rows if r.get("id_prefix") == prefix])
            for prefix in ("r", "c", "w")
        },
    }


def score_origin(rows):
    """Same metrics for one origin, without nesting by_origin again."""
    return {
        "rows": len(rows),
        "per_label": per_label(rows),
        "verdict_accuracy": verdict_accuracy(rows),
        "false_open": false_open(rows),
        "false_closed": false_closed(rows),
        "unclear": unclear_rate(rows),
        "not_mentioned": not_mentioned(rows),
        "missed_hard_blocks": missed_hard_blocks(rows),
        "by_evidence_source": by_evidence_source(rows),
    }
