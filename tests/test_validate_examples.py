"""scripts/validate_examples.py: allowed values, duplicate ids, label counts."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate_examples", ROOT / "scripts" / "validate_examples.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)

HEADER = "id,company,role_title,role_type,text,evidence_source,label,mandatory,source_url,notes\n"


def write(tmp_path, body):
    p = tmp_path / "rows.csv"
    p.write_text(HEADER + body)
    return p


def test_committed_file_is_valid():
    errors, counts = V.validate(V.DEFAULT)
    assert errors == []
    assert set(counts) == V.ALLOWED["label"]


def test_valid_rows_are_counted(tmp_path):
    p = write(tmp_path,
              'r1,Acme,Data Intern,internship,"Must be a U.S. citizen.",employer_text,'
              'citizenship_or_clearance_required,yes,https://example.com/1,\n'
              'r2,Acme,Analyst,full_time,We are an equal opportunity employer.,employer_text,silent,na,,\n')
    errors, counts = V.validate(p)
    assert errors == []
    assert counts["citizenship_or_clearance_required"] == 1 and counts["silent"] == 1
    assert counts["explicitly_welcomes"] == 0


def test_bad_values_and_duplicate_ids_are_reported(tmp_path):
    p = write(tmp_path,
              'r1,Acme,Intern,part_time,text,employer_text,silent,na,,\n'
              'r1,Acme,Intern,internship,text,linkedin,closed,maybe,,\n')
    errors, _ = V.validate(p)
    joined = "\n".join(errors)
    assert "role_type='part_time'" in joined
    assert "duplicate id 'r1'" in joined
    assert "evidence_source='linkedin'" in joined
    assert "label='closed'" in joined
    assert "mandatory='maybe'" in joined


def test_mixed_note_is_allowed(tmp_path):
    """notes is free text. The mixed-sentence convention must not fail the checker."""
    p = write(tmp_path,
              'r1,Northwind,Analyst,full_time,"US citizenship is required, and CPT students are also welcome.",'
              'employer_text,citizenship_or_clearance_required,yes,https://example.com/1,mixed: also welcomes CPT\n')
    errors, counts = V.validate(p)
    assert errors == []
    assert counts["citizenship_or_clearance_required"] == 1


def test_mandatory_is_only_for_citizenship(tmp_path):
    bad = write(tmp_path,
                'r1,Acme,Analyst,full_time,Visa sponsorship is not available.,employer_text,'
                'no_sponsorship_offered,yes,,\n')
    errors, _ = V.validate(bad)
    assert any("requires mandatory na" in e for e in errors)
    good = write(tmp_path,
                 'r1,Acme,Analyst,full_time,Must be a U.S. citizen.,employer_text,'
                 'citizenship_or_clearance_required,no,,\n')
    errors, counts = V.validate(good)
    assert errors == []
    assert counts["citizenship_or_clearance_required"] == 1
    assert "excludes_f1_students" in counts


def test_wrong_header_is_rejected(tmp_path):
    p = tmp_path / "rows.csv"
    p.write_text("id,text,label\nr1,hello,silent\n")
    errors, _ = V.validate(p)
    assert len(errors) == 1 and errors[0].startswith("header must be")
