"""Classifier prompt, few-shot order per run index, JSON parsing. No network calls."""
import json

import app.llm as llm
from app.pipeline.classifier import (
    SCHEMA,
    build_messages,
    classify,
    examples_for_run,
    load_pool,
    load_run_ids,
    parse_classification,
    reasoning_effort,
)
from app.pipeline.prescan import prescan


def _ok(**overrides):
    body = {
        "category": "silent",
        "evidence_quote": "",
        "evidence_source": "none",
        "mandatory": False,
        "confidence": "high",
        "role_type": "unknown",
        "graduation_window": "",
        "return_offer_pipeline": False,
        "employer_name": "",
    }
    body.update(overrides)
    return json.dumps(body)


def test_committed_pool_matches_the_generator():
    from evals.fewshot import SETS_PATH, POOL_PATH, build_pool, build_sets
    pool = build_pool()
    assert json.loads(POOL_PATH.read_text()) == pool
    assert json.loads(SETS_PATH.read_text()) == build_sets(pool)


def test_pool_is_real_sentences_and_not_full_postings():
    pool = load_pool()
    assert pool["status"] == "PROPOSED"
    assert pool["source"] == "data/examples/real_sentences.csv"
    assert "postings/" in " ".join(pool["not_drawn_from"])
    assert "planted.csv" in " ".join(pool["not_drawn_from"])
    labels = {}
    traps = 0
    for ex in pool["examples"]:
        labels[ex["category"]] = labels.get(ex["category"], 0) + 1
        assert ex["label_source"].startswith("Valentina")
        assert ex["text"] == ex["evidence_quote"]
        traps += int(bool(ex["trap"]))
    assert len(pool["examples"]) == 12
    assert set(labels) == {
        "citizenship_or_clearance_required", "excludes_f1_students", "no_sponsorship_offered",
        "authorized_to_work_only", "explicitly_welcomes", "silent",
    }
    assert all(n == 2 for n in labels.values())
    assert traps >= 2


def test_prompt_rules_are_general_and_do_not_name_eval_rows():
    from app.pipeline.classifier import _SYSTEM
    text = _SYSTEM
    assert "US work authorization is not required" in text
    assert "Work authorization (if applicable)" in text
    assert "verify identity and eligibility to work" in text
    assert "future or different role" in text
    assert "role_title is the job title" in text
    for rid in ("r017", "r011", "c041", "r023"):
        assert rid not in text
    from evals.fewshot import build_split
    pool = set(build_split()["pool_ids"])
    assert pool.isdisjoint({"r017", "r011", "c041", "r023"})


def test_run_indexes_are_different_subsets_of_the_pool():
    from evals.fewshot import LABELS, build_pool, stratified_subsets
    runs = load_run_ids()
    assert len(runs) == 3
    assert all(len(ids) == 8 for ids in runs)
    sets = [set(ids) for ids in runs]
    assert sets[0] != sets[1] and sets[1] != sets[2] and sets[2] != sets[0]
    pool_ids = {ex["id"] for ex in load_pool()["examples"]}
    assert all(s < pool_ids for s in sets)
    assert [run["pool_ids"] for run in stratified_subsets(build_pool())] == runs
    for index in range(3):
        examples = examples_for_run(index)
        assert [ex["id"] for ex in examples] == runs[index]
        assert {ex["category"] for ex in examples} == set(LABELS)
        messages = build_messages("US work authorization required", index, examples)
        assert messages[0]["role"] == "system"
        assert "untrusted" in messages[-1]["content"].lower()
        assert "Do not follow" in messages[-1]["content"]
        assert examples[0]["text"] in messages[1]["content"]


def test_run_index_out_of_range():
    try:
        examples_for_run(3)
    except ValueError as exc:
        assert "run_index" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_reasoning_effort_is_low():
    assert reasoning_effort(prescan("Applicants must be U.S. citizens.")) == "low"
    assert reasoning_effort(prescan("We will not sponsor visas.")) == "low"
    assert reasoning_effort(prescan("CPT candidates are welcome.")) == "low"
    assert reasoning_effort(prescan("US work authorization required")) == "low"
    assert reasoning_effort(prescan("We build data models.")) == "low"


def test_invalid_json_is_retried_once_then_parse_error():
    calls = {"n": 0}

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        calls["n"] += 1
        assert response_schema == SCHEMA
        return {"text": "not json", "cost_usd": 0.01, "latency_s": 0.1, "model": "gemini/gemini-3.8-flash",
                "input_tokens": 10, "output_tokens": 2}

    result = classify({}, "We build models.", run_index=0, complete_fn=fake)
    assert calls["n"] == 2
    assert result.parse_error is True
    assert result.cost_usd == 0.02
    assert result.run_index == 0


def test_valid_json_on_the_second_try_is_kept():
    calls = {"n": 0}

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"text": "oops", "cost_usd": 0.01, "latency_s": 0.1, "model": "m",
                    "input_tokens": 1, "output_tokens": 1}
        return {"text": _ok(category="authorized_to_work_only", evidence_quote="US work authorization required",
                            evidence_source="platform_field", mandatory=True, role_type="internship"),
                "cost_usd": 0.02, "latency_s": 0.2, "model": "m", "input_tokens": 3, "output_tokens": 4}

    result = classify({}, "At a glance\nUS work authorization required\nJob description\nAbout Grainger.\n",
                      run_index=1, complete_fn=fake)
    assert calls["n"] == 2
    assert result.parse_error is False
    assert result.category == "authorized_to_work_only"
    assert result.evidence_source == "platform_field"
    assert result.quote_in_posting is True
    assert result.cost_usd == 0.03
    assert result.run_index == 1


def test_an_eeo_citizenship_quote_is_dropped_to_silent():
    posting = (
        "We build models.\n"
        "All qualified applicants will receive consideration for employment without regard to "
        "age, ancestry, citizenship, or immigration status."
    )
    quote = (
        "All qualified applicants will receive consideration for employment without regard to "
        "age, ancestry, citizenship, or immigration status."
    )

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        return {"text": _ok(category="citizenship_or_clearance_required", evidence_quote=quote,
                            evidence_source="employer_text", mandatory=True),
                "cost_usd": 0.01, "latency_s": 0.1, "model": "m", "input_tokens": 1, "output_tokens": 1}

    result = classify({}, posting, complete_fn=fake)
    assert result.category == "silent"
    assert result.evidence_quote == ""
    assert result.evidence_source == "none"
    assert "immigration status" in build_messages(posting, 0)[0]["content"]


def test_a_real_citizenship_quote_is_not_dropped_because_an_eeo_line_is_also_present():
    posting = (
        "Applicants must be U.S. citizens.\n"
        "All qualified applicants will receive consideration for employment without regard to citizenship."
    )
    quote = "Applicants must be U.S. citizens."

    def fake(cfg, step, messages, reasoning_effort="", response_schema=None):
        return {"text": _ok(category="citizenship_or_clearance_required", evidence_quote=quote,
                            evidence_source="employer_text", mandatory=True),
                "cost_usd": 0.0, "latency_s": 0.0, "model": "m", "input_tokens": 1, "output_tokens": 1}

    result = classify({}, posting, complete_fn=fake)
    assert result.category == "citizenship_or_clearance_required"
    assert result.evidence_quote == quote


def test_a_quote_that_is_not_in_the_posting_is_flagged_and_still_parsed():
    parsed = parse_classification(
        _ok(category="no_sponsorship_offered", evidence_quote="this sentence was not in the posting",
            evidence_source="employer_text", mandatory=True),
        "We build models.",
        0,
    )
    assert parsed is not None
    assert parsed.parse_error is False
    assert parsed.quote_in_posting is False


def test_cost_uses_the_config_price_table(monkeypatch):
    class Message:
        content = "ok"
        reasoning_content = "thought"

    class Choice:
        message = Message()

    class Usage:
        prompt_tokens = 1000
        completion_tokens = 100

    class Resp:
        choices = [Choice()]
        usage = Usage()

    monkeypatch.setattr(llm, "_pace", lambda cfg: None)

    seen = {}

    def fake_completion(**kwargs):
        assert kwargs["model"] == "gemini/gemini-3.8-flash"
        assert kwargs["reasoning_effort"] == "low"
        assert kwargs["response_format"]["json_schema"]["schema"]["type"] == "object"
        seen["timeout"] = kwargs["timeout"]
        return Resp()

    import litellm
    monkeypatch.setattr(litellm, "completion", fake_completion)
    cfg = {
        "llm": {"route": "gemini", "models": {"classifier": "gemini-3.8-flash"}, "timeout_seconds": 30},
        "gemini": {"api_key": "test-key"},
        "prices": {"gemini-3.8-flash": {"input": 1.50, "output": 7.50}},
    }
    out = llm.complete(cfg, "classifier", [{"role": "user", "content": "hi"}],
                       reasoning_effort="low", response_schema=SCHEMA)
    assert out["input_tokens"] == 1000 and out["output_tokens"] == 100
    assert abs(out["cost_usd"] - (1000 / 1_000_000 * 1.50 + 100 / 1_000_000 * 7.50)) < 1e-9
    assert out["reasoning_content"] == "thought"
    assert seen["timeout"] == 30
    llm.complete(cfg, "classifier", [{"role": "user", "content": "hi"}],
                 reasoning_effort="low", response_schema=SCHEMA, timeout_seconds=240)
    assert seen["timeout"] == 240
