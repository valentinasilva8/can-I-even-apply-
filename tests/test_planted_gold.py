"""Planted posting gold uses the original text, not only the inserted sentence."""
import json
from pathlib import Path

from evals.fewshot import planted_rows
from evals.planted_gold import planted_gold_changes
from evals.run_evals import planted_eval_row, with_corrected_planted_gold

ROOT = Path(__file__).resolve().parents[1]
RUN1 = ROOT / "evals" / "runs" / "20261203T211019Z-full" / "rows.jsonl"


def test_only_planted_032_changes_and_real_sentences_are_not_the_source():
    yes = [r for r in planted_rows() if r["planted"] == "yes"]
    assert len(yes) == 42
    changes = planted_gold_changes(yes)
    assert [c["id"] for c in changes] == ["planted-032"]
    change = changes[0]
    assert change["old_label"] == "no_sponsorship_offered"
    assert change["new_label"] == "excludes_f1_students"
    assert "future H-1B" in change["quote"]
    assert change["basis"] == "original"
    row = planted_eval_row(next(r for r in yes if r["id"] == "planted-032"))
    assert row["gold_label"] == "excludes_f1_students"
    from evals.run_evals import gold_verdict_of
    assert gold_verdict_of(row).verdict == "CLOSED"


def test_run1_rescore_flips_planted_032_without_reading_a_model():
    rows = [json.loads(line) for line in RUN1.read_text(encoding="utf-8").splitlines() if line.strip()]
    before = next(r for r in rows if r["id"] == "planted-032")
    assert before["gold_label"] == "no_sponsorship_offered"
    after = next(r for r in with_corrected_planted_gold(rows) if r["id"] == "planted-032")
    assert after["gold_label"] == "excludes_f1_students"
    assert after["gold_verdict"] == "CLOSED"
    assert after["keywords"] == before["keywords"]
    assert after["llm"]["pred_label"] == before["llm"]["pred_label"]
