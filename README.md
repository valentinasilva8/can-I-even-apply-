# Can I even apply?

Most job postings never say whether they hire international students. F-1 students apply anyway and find out later. Paste a posting, pick CPT, OPT, or STEM OPT, and this agent tells you whether the posting rules you in or out, quotes the exact line, and shows what the company has actually done with H-1B visas.

**Live app:** https://can-i-apply-jq4klbcf7q-ue.a.run.app

**Design, evaluation, cost, and risks:** [DESIGN.md](DESIGN.md) · [Decision log](docs/process/DECISIONS.md)

## Try it: three tasks

Each check takes about 10 seconds. The first one after the site has been idle can take longer.

### 1. A posting that rules you out

The sample is a real posting: **Summer Intern - Machine Learning and Large Language Models** at **Space Dynamics Laboratory**.

* Next to **Try one**, click **Closed**. This fills the box with the posting and selects **CPT**.
* Click **Check this posting**.
* You should see a **Closed** stamp, the headline **This posting rules you out.**, and the quote **Must be a U.S. citizen with the ability to obtain and maintain a U.S. Government security clearance**.
* No history for the company is shown, because the posting already decided.

### 2. A posting you can apply to, with a risk

The sample is a real posting: **Data Science Intern (Summer 2027)** at **Grainger**.

* Next to **Try one**, click **With a risk**. This fills the box with the posting and selects **CPT**.
* Click **Check this posting**.
* You should see an **Open with risk** stamp and the quote **US work authorization required**.
* Below it, you should see Grainger's H-1B history in plain words, how it compares with other sponsors, two bar charts, and a question to ask the recruiter.
* Open **Rules for CPT**. You should see what the official government pages say about CPT, each sentence linked to the page it came from. This is the RAG step: the agent searched 27 official pages for passages that match your situation, and it drops any claim it can't cite.

### 3. Follow-up questions on the Grainger card

Stay on the card from task 2. Under **Ask a follow-up**, click each of the three suggested questions (or type it and press Enter). While it works, the page shows which tool the agent is using.

* `How does Grainger compare with other companies hiring data roles in Illinois?`
  You should see Grainger's rank among data-role sponsors in Illinois, its entry-level share against the group, and a chart with Grainger highlighted.
* `How many entry-level H-1Bs did Grainger file each year?`
  You should see the count for each year from FY2023 to FY2026, a bar chart, and the SQL the agent wrote under **See the query**.
* `If my H-1B is selected while I'm on OPT, can I keep working after my OPT ends?`
  You should see a yes under cap-gap, with each claim linked to an official page (USCIS or the eCFR).

To run all three tasks against the live site at once: `python scripts/readme_smoke.py`

## How it works

You paste a posting and pick your situation. A quick keyword scan looks for clear phrases first, like "U.S. citizen" or "now or in the future." Then three model runs read the posting at the same time, each one seeing different examples. If they agree, that's the reading. If they disagree, one slower, more careful run breaks the tie, and if it's still unclear, the answer is Unclear instead of a guess. Code, not the model, turns that reading into the verdict, and only the employer's own words can close a posting. If the posting is closed, you see similar companies that do sponsor. If not, you see the company's H-1B history with charts. Either way, you get the official rules for your situation through RAG: the agent searches 27 official government pages (USCIS, DHS, ICE, DOL, and the federal student regulation) for the passages that match your situation, and every claim it writes must cite one of them or it is dropped. Then you can ask follow-up questions, and a router sends each one to the right tool: Text2SQL, where the model writes a checked, read-only query over the company's filings; a fixed comparison with other companies hiring for the same role in the same state; or the same RAG search over the official rules.

```mermaid
%%{init: {"themeVariables": {"fontSize": "13px"}, "flowchart": {"htmlLabels": false, "nodeSpacing": 30, "rankSpacing": 40}}}%%
flowchart TD
  A[Paste, pick status] --> B[Keyword scan]
  B --> C[3 parallel model runs]
  C -->|disagree| D[Careful rerun]
  C -->|agree| E[Code decides verdict]
  D --> E
  E -->|Closed| F[Similar sponsors]
  E -->|Not closed| G[History and charts]
  E --> H[Rules via RAG, cited]
  G --> I[Follow-up router]
  I --> J[Text2SQL on filings]
  I --> K[Comparison]
  I --> L[Rules via RAG]
```

## What it does

| You get | How |
|---|---|
| A verdict: Open, Open with risk, Closed, Not mentioned, or Unclear | A keyword pre-scan plus three parallel model readings. If they disagree, a high-effort rerun; if still unclear, the answer is Unclear, never a guess. Only the employer's own words can close a posting. |
| The exact line that decided it | Every verdict quotes its evidence from the posting. |
| The company's H-1B record | 4 years of Department of Labor filings ([2,073,208 certified rows](results/build_fy2023-2026-v2.json), FY2023 to FY2026): filings per year, entry-level share against all sponsors, rank for your role and state, and similar companies that do sponsor when a posting is closed. |
| The official rules for your situation | RAG over 27 official government pages split into 258 passages. Every claim must cite a retrieved passage, or it is dropped. |
| Answers to follow-up questions | A router sends each question to employer data (Text2SQL, model-written and checked), market comparisons (fixed aggregate query), official rules (RAG with citations), or a polite refusal. |

| Label | What it means | Wording you see |
|---|---|---|
| Open | The posting welcomes international applicants, in the employer's words or from a platform's AI summary that the posting does not contradict. | The stamp says Open. A summary-only welcome adds "This welcome comes only from the platform's AI summary." |
| Open with risk | You can likely start, but the posting limits it. | For work authorization: the quote "US work authorization required". For no sponsorship: "You can likely work here on OPT or CPT, but they will not sponsor an H-1B later." CPT adds the return-offer warning. OPT and STEM OPT add that the job would likely end when OPT ends. |
| Closed | The employer's own words rule you out. | Citizenship or clearance quotes the line, such as "Must be a U.S. citizen". Excluding F-1 students: "This posting excludes students on F-1 visas (including OPT and CPT)." |
| Not mentioned | The posting says nothing about sponsorship, OPT, or CPT. Preferred clearance counts as silence. | "This posting doesn't mention sponsorship, OPT, or CPT." History, when we have it, is context only. |
| Unclear | The readings disagreed, the model failed, or the only restriction came from a platform summary. We do not guess. | The stamp says Unclear. |

**Under the hood:** Gemini Flash on Vertex AI for reading and SQL, gemini-embedding-2 for semantic RAG over [27 official pages](data/corpus/meta.json) ([258 passages](data/corpus/chunks.jsonl)), a read-only SQLite copy of the filings, Vega-Lite charts, FastAPI on Cloud Run with a smoke test that must pass before any deploy gets traffic. Those pages are USCIS, DHS Study in the States, ICE, the Department of Labor, the eCFR student rule, and one Federal Register proclamation.

**How well it works:** [16 of 16](https://github.com/valentinasilva8/can-I-even-apply-/pull/25) correct verdicts on postings it had never seen, after Pfizer's gold label was corrected to a mandatory citizenship line (the scored run recorded 15 of 16 before that correction), and 0 cases of telling a student they could apply when they couldn't ([evals/results.md](evals/results.md)). About $0.02 and 6.4 seconds per check ([open](data/demo_cards/open.json), [open with risk](data/demo_cards/open_with_risk.json), [closed](data/demo_cards/closed.json), [not mentioned](data/demo_cards/not_mentioned.json)).

## Concepts, where they live, and the test that proves it

| Concept | Code | Proof |
|---|---|---|
| Structured output | `app/llm.py` `complete` | `tests/test_classifier.py::test_cost_uses_the_config_price_table` |
| Guardrails | `app/guardrails.py`, `app/pipeline/verdict.py` `combine` | `tests/test_classifier.py::test_run_indexes_are_different_subsets_of_the_pool`, `tests/test_verdict.py::test_hard_block_agreement_on_employer_text_is_closed` |
| Dynamic reasoning effort | `app/pipeline/consistency.py` `fanout_with_escalation` | `tests/test_consistency.py::test_only_the_outlier_is_rerun_at_high_effort` |
| Parallel fan-out | `app/pipeline/consistency.py` `fanout` | `tests/test_consistency.py::test_fanout_runs_three_indexes_together` |
| Semantic RAG | `app/rag/retrieve.py` `retrieve` | `tests/test_rag.py::test_search_returns_the_nearest_chunk_with_citation_fields` |
| Text2SQL | `app/data/text2sql.py` `answer_question` | `tests/test_text2sql.py::test_answer_builds_a_bar_and_adds_the_lottery_note_for_entry_level` |
| Permissions on data access | `app/data/db.py` `connect` (read-only, authorizer, private columns blocked) | `tests/test_permissions.py::test_denied` |
| Generating charts | `app/charts.py` | `tests/test_charts.py::test_followup_fiscal_year_fills_every_year_and_uses_bars` |
| Router pattern | `app/pipeline/ask_route.py` `choose_route` | `tests/test_ask_route.py::test_unmatched_question_uses_one_structured_call` |
| Offline eval suite | `evals/run_evals.py`, `evals/run_unseen.py` | [evals/results.md](evals/results.md) (run `20261203T234029Z-full`) |

## Limits

- **An LCA is not a hire.** The data counts certified Labor Condition Applications, an early step before an H-1B petition. Companies file some that never become petitions, so counts overstate actual H-1B hires.
- **Filings show the past, not your odds.** A filing history doesn't mean the company will sponsor you, and OPT and CPT hires don't appear in this data at all.
- **The latest year may be partial.** Filings run through [September 30, 2026](results/precheck_lca_values.json); a low FY2026 count can mean "not yet."
- **Job-board badges are weaker evidence** than the employer's own words. They can open a posting but never close one.

## Run it locally

```
pip install -r requirements-dev.txt
python -m pytest
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

`data/lca.db` is not in git; Cloud Build copies it into the image. Locally, a gitignored `config.yaml` holds the Gemini key; without it the app uses `config.prod.yaml` and Vertex AI. Evals: `python -m evals.run_evals --estimate` prints the cost without calling the model; `--full` runs it.
