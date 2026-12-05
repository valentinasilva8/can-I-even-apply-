"""3-run fan-out. No network calls."""
import json
import threading
import time

from app.pipeline.classifier import Classification, classify
from app.pipeline.consistency import fanout, fanout_with_escalation, indexes_to_rerun, majority_raw, runs_disagree
from app.pipeline.prescan import prescan
from evals.run_phase3 import SPEND_CAP, over_cap


def _clf(category, mandatory=False, parse_error=False):
    return Classification(
        category=category, mandatory=mandatory, evidence_source="employer_text",
        parse_error=parse_error, confidence="high",
    )


def _ok_body():
    return json.dumps({
        "category": "silent", "evidence_quote": "", "evidence_source": "none",
        "mandatory": False, "confidence": "high", "role_type": "unknown",
        "graduation_window": "", "return_offer_pipeline": False, "employer_name": "",
    })


def test_disagreement_follows_the_effective_category():
    assert runs_disagree([_clf("silent"), _clf("silent"), _clf("silent")]) is False
    assert runs_disagree([_clf("silent"), _clf("explicitly_welcomes"), _clf("silent")]) is True
    # Preferred clearance is silent, so it agrees with a silent run (D-072).
    preferred = [
        _clf("citizenship_or_clearance_required", mandatory=False),
        _clf("silent"),
        _clf("silent"),
    ]
    assert runs_disagree(preferred) is False
    assert majority_raw(preferred) == "silent"
    assert runs_disagree([_clf("silent"), _clf("silent", parse_error=True), _clf("silent")]) is True
    tie = [_clf("silent"), _clf("explicitly_welcomes"), _clf("authorized_to_work_only")]
    assert majority_raw(tie) == ""


def test_fanout_runs_three_indexes_together():
    state = {"n": 0, "max": 0}
    lock = threading.Lock()

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        with lock:
            state["n"] += 1
            state["max"] = max(state["max"], state["n"])
        time.sleep(0.2)
        with lock:
            state["n"] -= 1
        return {"text": _ok_body(), "cost_usd": 0.0, "latency_s": 0.2, "model": "m",
                "input_tokens": 1, "output_tokens": 1}

    results = fanout({}, "We build models.", prescan("We build models."), complete_fn=fake)
    assert [item.run_index for item in results] == [0, 1, 2]
    assert state["max"] >= 2
    assert runs_disagree(results) is False


def test_effort_override_is_what_the_call_sends():
    seen = {}

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        seen["effort"] = reasoning_effort
        return {"text": _ok_body(), "cost_usd": 0, "latency_s": 0, "model": "m",
                "input_tokens": 1, "output_tokens": 1}

    classify({}, "We build models.", complete_fn=fake, effort_override="low")
    assert seen["effort"] == "low"
    classify({}, "We build models.", complete_fn=fake)
    assert seen["effort"] == "low"


def test_only_the_outlier_is_rerun_at_high_effort():
    agreed = [_clf("silent"), _clf("silent"), _clf("silent")]
    assert indexes_to_rerun(agreed) == []
    split = [_clf("no_sponsorship_offered"), _clf("silent"), _clf("no_sponsorship_offered")]
    assert indexes_to_rerun(split) == [1]
    tie = [_clf("silent"), _clf("explicitly_welcomes"), _clf("authorized_to_work_only")]
    assert indexes_to_rerun(tie) == [0, 1, 2]

    efforts = []

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        efforts.append(reasoning_effort)
        text = " ".join(m.get("content", "") for m in messages)
        # Run 1 is the only subset that includes this sentence. It disagrees at low effort.
        outlier = "not eligible for employment visa sponsorship" in text
        if reasoning_effort == "high":
            category = "no_sponsorship_offered"
        elif outlier:
            category = "silent"
        else:
            category = "no_sponsorship_offered"
        body = json.loads(_ok_body())
        body["category"] = category
        return {"text": json.dumps(body), "cost_usd": 0.0, "latency_s": 0.01, "model": "m",
                "input_tokens": 1, "output_tokens": 1}

    clfs, rerun = fanout_with_escalation(
        {}, "Visa sponsorship is not available.", prescan("Visa sponsorship is not available."),
        complete_fn=fake,
    )
    assert rerun == [1]
    assert efforts.count("high") == 1
    assert runs_disagree(clfs) is False


def test_billing_error_is_not_a_timeout():
    from evals.run_phase3 import billing_blocked
    assert billing_blocked("PaymentRequiredError: prepayment credits are depleted") is True
    assert billing_blocked("Timeout: read timed out") is False


def test_spend_cap_is_five_dollars():
    assert SPEND_CAP == 5.0
    assert over_cap(5.01) is True
    assert over_cap(5.0) is False
    assert over_cap(4.37) is False
