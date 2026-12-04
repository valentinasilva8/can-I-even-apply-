"""Harness wiring: dry-run selection, keyword scoring, and a fake LLM write path. No network."""
import json
from pathlib import Path

from app.data.history import SOME
from evals.fewshot import planted_rows
from evals.run_evals import GRAINGER, evaluate, pool_ids, rescore_authorized, run, select_rows

ROOT = Path(__file__).resolve().parents[1]
REAL_SENTENCES = ROOT / "data" / "examples" / "real_sentences.csv"


def _cfg():
    return {"llm": {"route": "gemini", "models": {"classifier": "gemini-3.8-flash"}},
            "gemini": {"api_key": "YOUR_GEMINI_API_KEY"},
            "eval": {"per_run_budget_usd": 8}}


def _fake_complete(cfg, step, messages, reasoning_effort="", response_schema=None):
    text = messages[-1]["content"]
    if "US work authorization required" in text:
        body = {
            "category": "authorized_to_work_only",
            "evidence_quote": "US work authorization required",
            "evidence_source": "platform_field",
            "mandatory": True,
            "confidence": "high",
            "role_type": "internship",
            "graduation_window": "December 2027 and June 2028",
            "return_offer_pipeline": True,
            "employer_name": "Grainger",
        }
    else:
        body = {
            "category": "no_sponsorship_offered",
            "evidence_quote": "",
            "evidence_source": "employer_text",
            "mandatory": True,
            "confidence": "medium",
            "role_type": "full_time",
            "graduation_window": "",
            "return_offer_pipeline": False,
            "employer_name": "",
        }
    return {"text": json.dumps(body), "cost_usd": 0.002, "latency_s": 0.01, "model": "fake",
            "input_tokens": 20, "output_tokens": 10}


def test_dry_run_selection_is_capped_and_disjoint_from_the_pool():
    rows = select_rows("dry")
    assert len(rows) <= 10
    assert len(rows) == 10
    assert rows[-1]["id"] == "grainger_ds_intern"
    assert rows[-1]["origin"] == "real"
    assert rows[-1]["gold_label"] == "authorized_to_work_only"
    assert rows[-1]["gold_evidence_source"] == "platform_field"
    assert rows[-1]["history_strength"] == SOME
    ids = {r["id"] for r in rows}
    assert pool_ids().isdisjoint(ids)
    assert sum(r["origin"] == "planted" for r in rows) == 9
    assert all(r["label_status"] == "most_restrictive" for r in rows if r["origin"] == "planted")
    full = select_rows("full")
    from evals.fewshot import build_split
    split = build_split()
    planted_yes = [r for r in planted_rows() if r["planted"] == "yes"]
    from evals.run_evals import posting_eval_rows
    assert len(full) == len(split["sentence_eval_ids"]) + len(posting_eval_rows()) + len(planted_yes)
    assert pool_ids().isdisjoint({r["id"] for r in full})
    assert sum(r["level"] == "sentence" for r in full) == len(split["sentence_eval_ids"])


def test_keyword_dry_run_on_the_ten_rows():
    raw = evaluate(select_rows("dry"), _cfg(), complete_fn=None)
    assert raw["llm_called"] is False
    assert "api_key" in raw["llm_skipped_reason"]
    assert len(raw["results"]) == 10
    for item in raw["results"]:
        assert item["keywords"]["pred_verdict"] != "OPEN"
        if item["origin"] == "planted":
            assert item["keywords"]["pred_label"] == item["gold_label"]
            assert item["gold_label"] in ("no_sponsorship_offered", "excludes_f1_students")
            if item["gold_label"] == "excludes_f1_students":
                assert item["gold_verdict"] == "CLOSED"
            else:
                assert item["gold_verdict"] == "OPEN WITH RISK"
        else:
            assert item["keywords"]["pred_label"] == "authorized_to_work_only"
            assert item["keywords"]["pred_evidence_source"] == "platform_field"
            assert item["keywords"]["pred_verdict"] != "CLOSED"
            assert item["gold_verdict"] != "CLOSED"
    keywords = raw["methods"]["keywords"]
    assert keywords["false_open"]["count"] == 0
    assert keywords["false_closed"]["count"] == 0
    assert keywords["by_origin"]["real"]["rows"] == 1
    assert keywords["by_origin"]["planted"]["rows"] == 9
    assert keywords["by_evidence_source"]["platform_field"]["label_correct"] == 1
    assert raw["methods"]["llm_only"] is None


def test_fake_llm_dry_run_writes_results_and_keeps_files_untouched(tmp_path):
    grainger_before = GRAINGER.read_bytes()
    real_before = REAL_SENTENCES.read_bytes()
    summary = run("dry-run", _cfg(), "test-config", tmp_path, tmp_path / "results.md",
                  complete_fn=_fake_complete, run_index=0)
    assert GRAINGER.read_bytes() == grainger_before
    assert REAL_SENTENCES.read_bytes() == real_before
    assert summary["n_rows"] == 10
    assert summary["n_real"] == 1 and summary["n_planted"] == 9
    assert summary["cost_usd"] == 0.02
    text = (tmp_path / "results.md").read_text()
    assert "False OPEN" in text
    assert "Real and planted" in text
    assert "not a full eval" in text
    assert "pass^3" in text
    grainger = next(r for r in summary["results"] if r["id"] == "grainger_ds_intern")
    assert grainger["llm"]["pred_label"] == "authorized_to_work_only"
    assert grainger["llm"]["pred_evidence_source"] == "platform_field"
    assert grainger["llm"]["llm_plus_rules_verdict"] != "CLOSED"
    assert grainger["llm"]["llm_only_verdict"] != "CLOSED"
    saved = json.loads((tmp_path / summary["run_id"] / "summary.json").read_text())
    assert saved["row_ids"][-1] == "grainger_ds_intern"
    assert pool_ids().isdisjoint(saved["row_ids"])
    cache = (tmp_path / summary["run_id"] / "llm_responses.jsonl").read_text()
    assert len(cache.splitlines()) == 10
    assert "api_key" not in cache
    assert "AIza" not in cache


def test_a_dropped_connection_is_retried_and_auth_is_not():
    from evals.run_evals import _retryable_llm_error
    assert _retryable_llm_error(RuntimeError(
        "APIConnectionError: litellm.APIConnectionError: GeminiException - Server disconnected without sending a response."
    ))
    assert not _retryable_llm_error(RuntimeError("401 unauthenticated"))


def test_rescore_keeps_labels_and_only_flips_the_authorized_verdict():
    row = {
        "id": "x",
        "origin": "real",
        "level": "sentence",
        "id_prefix": "r",
        "gold_label": "silent",
        "gold_verdict": "NOT MENTIONED",
        "gold_evidence_source": "employer_text",
        "gold_mandatory": "na",
        "keywords": {
            "pred_label": "authorized_to_work_only",
            "pred_verdict": "OPEN WITH RISK",
            "pred_evidence_source": "employer_text",
            "reason": "authorized_to_work_only",
        },
        "llm": None,
    }
    current = rescore_authorized([row], "keywords", "OPEN WITH RISK")
    opened = rescore_authorized([row], "keywords", "OPEN")
    assert current["per_label"] == opened["per_label"]
    assert current["false_open"]["count"] == 0
    assert opened["false_open"]["count"] == 1
    assert current["false_closed"] == opened["false_closed"]
