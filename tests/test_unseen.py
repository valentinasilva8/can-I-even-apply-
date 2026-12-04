"""The unseen folder does not call a model until postings and a manifest are present."""
from evals.run_unseen import main


MANIFEST = (
    "file,company,role_title,role_type,source_url,posting_label,mandatory,"
    "deciding_evidence_source,notes\n"
    "tiny.txt,Northwind,Analyst,full_time,,no_sponsorship_offered,na,employer_text,\n"
)


def test_empty_folder_does_not_call_the_model(tmp_path, capsys):
    code = main(["--dir", str(tmp_path), "--keywords-only"])
    assert code == 2
    assert "Nothing was called" in capsys.readouterr().out


def test_keywords_only_fixture_reports_verdict_accuracy(tmp_path, capsys):
    (tmp_path / "tiny.txt").write_text(
        "Visa sponsorship is not available for this role.\n", encoding="utf-8"
    )
    (tmp_path / "MANIFEST.csv").write_text(MANIFEST, encoding="utf-8")
    out = tmp_path / "runs"
    results = tmp_path / "unseen_results.md"
    code = main([
        "--dir", str(tmp_path),
        "--keywords-only",
        "--out-root", str(out),
        "--results", str(results),
    ])
    assert code == 0
    text = results.read_text(encoding="utf-8")
    assert "Overall verdict accuracy" in text
    assert "not called (--keywords-only)" in text
    assert "LLM only" in text
    report = next((out).rglob("report.md"))
    assert "Overall verdict accuracy" in report.read_text(encoding="utf-8")
    rows = (report.parent / "rows.jsonl").read_text(encoding="utf-8")
    assert "no_sponsorship_offered" in rows
    assert "Nothing was called" not in capsys.readouterr().out
