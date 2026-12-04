"""Test 3: Text2SQL with Gemini via LiteLLM.

Usage: python3 test3_text2sql.py
Needs config.yaml with Gemini credentials (see config.yaml.example). Without them it runs the
ground-truth SQL only and reports the LLM part as skipped.
"""
import json
import os
import re
import sqlite3
import sys

import llm as llm_module
from llm import complete, llm_available, load_config
from test3_questions import QUESTIONS

HERE = os.path.dirname(os.path.abspath(__file__))

SCHEMA = """SQLite table `lca`: one row per CERTIFIED H-1B / H-1B1 / E-3 Labor Condition Application,
US fiscal year 2026 (decisions Oct 1, 2025 to Sep 30, 2026).
Columns (all TEXT unless noted):
  case_number, case_status ('Certified'), received_date, decision_date (YYYY-MM-DD),
  visa_class ('H-1B', 'E-3 Australian', 'H-1B1 Chile', 'H-1B1 Singapore'),
  job_title (free text as written by employer), soc_code (e.g. '15-2051.00'), soc_title (e.g. 'Data Scientists'),
  full_time_position ('Y'/'N'), begin_date, end_date, total_worker_positions REAL, new_employment REAL,
  change_employer REAL, employer_name (raw legal name), trade_name_dba, employer_city, employer_state,
  employer_fein, naics_code, secondary_entity_business_name,
  worksite_city, worksite_state (2-letter code), worksite_postal_code,
  wage_rate_of_pay_from REAL, wage_rate_of_pay_to REAL, wage_unit_of_pay ('Year','Hour','Month','Week','Bi-Weekly'),
  prevailing_wage REAL, pw_unit_of_pay, pw_wage_level ('I','II','III','IV' or NULL),
  h_1b_dependent ('Yes','No','N/A'), willful_violator ('Yes','No','N/A'),
  employer_name_norm (normalized employer name used for matching),
  annual_wage REAL (wage_rate_of_pay_from converted to a yearly amount),
  source_quarter ('FY2026_Q1'..'FY2026_Q4', the quarter of the decision).
Each row is one filing (one LCA)."""

SYSTEM = ("You translate questions about an employer's H-1B record into one SQLite SELECT statement. "
          "Return only the SQL, no explanation, no markdown.")


def build_prompt(q):
    return (f"{SCHEMA}\n\nThe employer has already been resolved. Restrict rows with exactly this filter: "
            f"{q['employer_filter']}\n\nQuestion: {q['question']}\nSQL:")


def extract_sql(text):
    text = re.sub(r"^```(?:sql)?|```$", "", text.strip(), flags=re.I | re.M).strip()
    return text.rstrip(";").strip()


def canon(rows):
    out = []
    for r in rows:
        vals = []
        for v in r:
            if isinstance(v, float):
                v = round(v, 0)
                if v == int(v):
                    v = int(v)
            vals.append(v if v is None else str(v))
        out.append(vals)
    return out


def results_match(gold, gen, ordered):
    """Rows must match; a generated row may include extra columns beyond the gold ones."""
    g, p = canon(gold), canon(gen)
    if len(g) != len(p):
        return False

    def row_ok(gr, pr):
        pool = list(pr)
        for v in gr:
            if v not in pool:
                return False
            pool.remove(v)
        return True

    if ordered:
        return all(row_ok(a, b) for a, b in zip(g, p))
    remaining = list(p)
    for a in g:
        hit = next((b for b in remaining if row_ok(a, b)), None)
        if hit is None:
            return False
        remaining.remove(hit)
    return True


def main():
    con = sqlite3.connect(os.path.join(HERE, "lca.db"))
    use_llm = llm_available()
    model = (load_config() or {}).get("llm", {}).get("model") if use_llm else None
    rows, n_match = [], 0
    for q in QUESTIONS:
        gold = con.execute(q["sql"]).fetchall()
        rec = {"id": q["id"], "question": q["question"], "gold_sql": q["sql"], "gold_result": gold[:10]}
        if use_llm:
            try:
                gen_sql = extract_sql(complete(build_prompt(q), system=SYSTEM))
                rec["model_used"] = llm_module.last_model_used
                rec["generated_sql"] = gen_sql
                gen = con.execute(gen_sql).fetchall()
                rec["generated_result"] = gen[:10]
                rec["match"] = results_match(gold, gen, q.get("ordered", False))
            except Exception as e:  # noqa: BLE001
                rec["error"] = repr(e)
                rec["match"] = False
            n_match += rec["match"]
            print(f"Q{q['id']:>2} {'MATCH' if rec['match'] else 'MISS '} [{rec.get('model_used')}] "
                  f"{rec.get('generated_sql', rec.get('error', '')[:200])}", flush=True)
        else:
            print(f"Q{q['id']:>2} gold={gold[:5]}")
        rows.append(rec)
    summary = {"llm_run": use_llm, "model_configured": model,
               "models_used": sorted({r["model_used"] for r in rows if r.get("model_used")}),
               "matches": n_match if use_llm else None,
               "total": len(QUESTIONS), "questions": rows}
    if use_llm:
        verdict = "GO" if n_match >= 12 else ("STOP: use fixed query templates" if n_match < 9 else "BORDERLINE")
        summary["verdict"] = verdict
        print(f"\n{n_match}/15 match -> {verdict}")
    else:
        print("\nLLM part SKIPPED: no Gemini credentials in config.yaml. Fill it in and rerun this command.")
    json.dump(summary, open(os.path.join(HERE, "results", "test3_text2sql.json"), "w"), indent=2, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
