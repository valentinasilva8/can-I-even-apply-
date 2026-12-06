# Can I Even Apply? Build plan

Phase 0 output, Dec 2, 2026, updated the same day after Valentina's review. This is a plan, not code. Every choice not in the spec has a number in `DECISIONS.md` and is marked here. Pre-check results are in `PRECHECKS.md`.

Phase 1 update (Dec 2, 2026): D-037 accepted with additions (D-043), D-012 closed by D-044, in-image config proposed (D-045), Phase 1 choices D-046 to D-056 (all PROPOSED). Commands to deploy are in `RUNBOOK.md`.

Phase 1 review (Dec 2, 2026): Valentina accepted D-045, D-046, D-050, D-052 to D-056 as written and D-047 to D-049 with conditions (D-057); D-017 is superseded by D-045. Results of her checks and new proposals: D-058 to D-063. D-051 is still open and decides the 4-year DB she uploads once.

What changed after the review: hybrid orchestrator (D-030, replaces D-022), verdict mapping for "no sponsorship" (D-031), history strength note (D-032), varied consistency runs (D-033), RAG retrieval after the classifier (D-034), README claims rule (D-035), evals before Dec 31 (D-036), model choice by evals including flash-lite for the classifier runs (D-039), low vs high effort comparison (D-040), lottery wording (D-041), corpus sources (D-042), smoke deploy in Phase 1 (D-038), and the Vertex route check (D-037, still PROPOSED).

## 1. What the app does

An F-1 student pastes a job posting and picks CPT, OPT, or STEM OPT. The app answers "can I apply?" with one of OPEN, OPEN WITH RISK, CLOSED, UNCLEAR, or NOT MENTIONED, quotes the evidence, shows the employer's H-1B filing history from DOL LCA data (FY2023 to FY2026), explains what it means for the student's situation with cited official guidance, and suggests other employers when the answer is CLOSED or OPEN WITH RISK. When the posting is silent about sponsorship, OPT, and CPT, the verdict is NOT MENTIONED and history is context, not the verdict (D-077). When unsure it says UNCLEAR, never OPEN.

## 2. Architecture

Two separate parts: an **offline build** (run by us, never by the deployed app) and the **request pipeline**.

### Offline build (run once, results shipped with the app)

```
DOL LCA Excel files (FY2023 to FY2026)  --offline/build_db.py-->  data/lca.db (read-only SQLite, about 0.65 GB)
                                          dedup by case number, harmonize headers, certified only,
                                          company families + aliases, drop FEIN after linking (D-019)
Official guidance pages (USCIS, DHS, ICE; Columbia ISSO only if public, D-042)
                                        --offline/fetch_corpus.py-->  data/corpus/*.md + meta.json (URL, fetch date)
                                        --offline/embed_corpus.py-->  data/corpus/chunks.jsonl + embeddings.npy
lca.db  --upload-->  private Cloud Storage bucket  --Cloud Build copies it into the image-->  Cloud Run (D-016)
```

### Request pipeline (one posting)

```
 posting text + situation
        |
 [1] Guardrail: wrap posting as untrusted data, strip markup, cap length
        |
 [2] Rule pre-scan (keywords, EEO boilerplate removed)  ---> hard_block_rule_fired? explicit_keyword?
        |                                                        |
        |                                       [3] Effort policy: low by default. High only reruns the runs that disagreed, on escalation_timeout_seconds, 240s for eval and at most 40s for the app (D-102)
        |
 [4] Parallel fan-out (asyncio.gather)
        |-- classifier run 1 (few-shot set A) --|
        |-- classifier run 2 (few-shot set B) --|-- structured JSON: category, evidence quote, evidence_source,
        |-- classifier run 3 (few-shot set C) --|   mandatory flag, confidence, role type, grad window,
        |                                           return-offer pipeline, employer name      (D-033)
        |-- employer name -> matcher (families + aliases, LLM tie-breaker only if low confidence)
        |
 [5] Consistency check: on a disagreement, rerun those runs at high effort. If that call times out, one more low-effort subset, then UNCLEAR only if they still disagree
        |
 [6] Critic: cut (D-086). Not called. Run 2 reached 196/196 without it.
        |
 [7] Verdict combiner (plain Python, the final guardrail):
        - hard-block rule fired -> never OPEN
        - rule and LLM disagree -> UNCLEAR
        - only restriction is a platform_field and employer text is silent -> not CLOSED
        - employer not found -> UNCLEAR only when the verdict needed that history. A silent posting stays NOT MENTIONED (D-077)
        - status-aware mapping from section 6 (D-077, D-031)
        |
 [8] RAG retrieval (after the classifier, D-034): query = category + situation + role type;
     skipped for CLOSED unless the card needs a source (citizenship or clearance rule)
        |
 [9] Hybrid orchestration (D-030):
        a. Required route, plain code (router.py), always runs:
             CLOSED -> alternatives (B)
             EXPLICIT / explicitly_welcomes -> light history + guidance (A)
             AUTHORIZED TO WORK ONLY or SILENT -> full history + trend (C) + guidance (A) + alternatives (B) if history is weak
        b. Optional tools, LLM orchestrator with tool calling (orchestrator.py), may add calls from a fixed list:
             same role in a nearby state, compare with a company the student names, extra history slice
           It cannot skip or override the required route or the verdict. Every optional call is logged
           with "changed the card: yes/no".
        |
 [10] Fixed SQL history, trend, alternatives (read-only DB, FEIN never readable)
        |
 [11] Card writer (LLM, structured output): "what this means for you" with citations, "ask the recruiter" question,
      history strength note under OPEN WITH RISK (D-032) and under NOT MENTIONED (D-077), lottery wording (D-041)
        |
 Verdict card + footer (effort, tokens, cost, latency, "Not legal advice. Confirm with your DSO.")

 Follow-up questions -> Text2SQL (glossary prompt, SELECT only, row limit, FEIN blocked) -> table, optional LLM-chosen chart (D-025)
```

### Tech stack (D-021)

Python 3.12, FastAPI, Jinja2 server-rendered page with a little vanilla JavaScript, SQLite (stdlib `sqlite3`), LiteLLM, NumPy for vector search, Vega-Lite (vega-embed from a CDN) for charts, pytest. No vector database and no frontend framework, to keep the image small and the code easy to explain.

### LLM route

- Development and evals: Gemini API key, LiteLLM `gemini/` route (D-012, D-039).
- Production: Vertex (Gemini Enterprise Agent Platform), LiteLLM `vertex_ai/` route, `vertex_location: global`, authenticated by the Cloud Run service account `can-i-apply-run` (has `roles/aiplatform.user`), no API key (D-037, D-043, D-044, ACCEPTED).
- Config files hold `llm.route` (`gemini` or `vertex_ai`), model names per step, `vertex_project`, `vertex_location`, the price table (D-014), and the Gemini API key only in the local `config.yaml`. The app reads the first file that exists: `/secrets/config.yaml`, `./config.yaml` (local, gitignored), `./config.prod.yaml` (committed, in the image, no secret). Production uses the in-image `config.prod.yaml`, not a Secret Manager mount (D-045, ACCEPTED; supersedes D-017).

## 3. Folder structure (future repo root)

```
can-i-even-apply/
  PLAN.md  DECISIONS.md  PRECHECKS.md  README.md (Phase 7)  DESIGN.md (Valentina only, never touched)
  config.yaml.example  config.yaml (gitignored)  config.prod.yaml (in image, no secret, D-045)
  requirements.txt  requirements-dev.txt  .gitignore  .dockerignore
  Dockerfile  cloudbuild.yaml  RUNBOOK.md (Cloud Shell commands)  submission.json (Phase 7)
  app/
    main.py              FastAPI routes: page, /check, /ask, /health (starts as the Phase 1 smoke app)
    smoke.py             Phase 1: one Vertex chat call and one embedding call at startup, shown on /health (D-046)
    config.py            loads the first config file from a fixed path list; refuses secrets in config.prod.yaml
    llm.py               LiteLLM wrapper from feasibility: structured output, reasoning_effort, usage, cost from own price table, gemini or vertex_ai route
    guardrails.py        untrusted-input wrapping, output schema validation, citation check
    pipeline/
      prescan.py         keyword rules (hard block, explicit), EEO boilerplate filter
      effort.py          dynamic reasoning effort policy
      classifier.py      LLM posting classifier (JSON schema), few-shot set per run index
      consistency.py     3-run fan-out with varied few-shot sets, agreement, pass^3
      critic.py          not built (D-086)
      verdict.py         deterministic verdict combiner (the hard rules, section 6)
      router.py          required route per branch (guardrail)
      orchestrator.py    LLM tool calling over the optional tool list; logs each call and whether it changed the card
      tools.py           tool registry: required and optional tools with JSON schemas
      card.py            card writer (LLM) and card assembly
      telemetry.py       tokens, cost, latency per request; reasoning summaries to logs/
    data/
      db.py              read-only connection, SQLite authorizer, row limits
      namenorm.py        from feasibility
      matcher.py         from feasibility, plus families, aliases, "not found"
      history.py         fixed, tested SQL for the card; history strength label (D-032)
      trend.py           FY2023 to FY2026 series
      alternatives.py    similar employers ranking
      text2sql.py        glossary prompt, SQL validator, executor
    rag/
      retrieve.py        query built from category + situation + role type; cosine search over embeddings.npy; chunks with URL and fetch date
    charts.py            Vega-Lite specs built from query results
    templates/  static/
  data/
    DB_VERSION           object name in Cloud Storage + SHA-256 of the unzipped DB (D-050)
    lca.db               gitignored, copied in by Cloud Build
    aliases.yaml         famous abbreviations (Citi, BofA, JPM, NYT, EY, ...)
    family_overrides.yaml manual family fixes
    examples/            real_sentences.csv (Valentina labels; header only so far), candidates_unlabeled.csv (98 Test 4 sentences, D-063)
      postings/          full postings as .txt (grainger_ds_intern.txt to come from Valentina), sample postings for the 4 buttons
    corpus/              fetched guidance pages, meta.json, chunks.jsonl, embeddings.npy
  offline/               build-time only, never imported by app/
    download_lca.sh  lca_rules.py  build_db.py  families.py  package_db.py  fetch_corpus.py  embed_corpus.py
  evals/
    datasets/            planted.csv (copied from feasibility), real_sentences.csv link, split.json (fixed seed), fewshot_sets.json (A, B, C)
    run_evals.py         paced under the spend limit; writes evals/results.md, keeps every run under evals/runs/<timestamp>/
    metrics.py
  tests/                 pytest: data layer, permissions, prescan, verdict rules, matcher, Text2SQL validator, orchestrator guardrail
  scripts/               Phase 0 helpers (kept for reproducibility); check_embedding_routes.sh (D-043, D-056);
                         validate_examples.py, extract_candidates.py (D-063); review checks: family_sample.py,
                         check_matcher_cutoff.py, history_buckets.py, check_withdrawn.py (D-058 to D-062)
  results/               Phase 0 pre-check outputs; build_<tag>.json build reports; Phase 1 review results
  logs/                  gitignored reasoning and request logs
```

Reused from `feasibility/`: `namenorm.py`, `matcher.py` (upgraded), `load_lca.py` (becomes `offline/build_db.py` with the harmonization plan from `PRECHECKS.md`), `llm.py` (upgraded), `download_lca.sh` (now takes years as arguments), `test3_questions.py` (seed for Text2SQL tests), `planted.csv` (eval data).

## 4. Data layer plan (Phase 1)

Built in Phase 1. Results: FY2026-only DB 505,314 rows (154 MB, 41 MB gzipped); 4-year DB 2,020,807 rows (601 MB, 151 MB gzipped): FY2023 478,418, FY2024 498,272, FY2025 538,803, FY2026 505,314. These are lower than PRECHECKS.md for older years because D-020 drops cases a later file marks "Certified - Withdrawn" (4.5% of FY2023, 0% of FY2026); D-051 proposes counting "ever certified" instead. Families: D-047. Matcher: D-048 (30 of 30 feasibility names plus 9 aliases; 16 of 20 new names, cutoff kept, D-059; aliases and d/b/a keys proposed for the next rebuild, D-060). History and strength thresholds: D-049 (bucket counts in D-061). Tests: 116 pytest tests in `tests/`.

- Load FY2023 to FY2026, all statuses, map headers by name, apply the rename map, dedup by case number keeping the latest file, keep Certified only, derive `fiscal_year` from the decision date, add `soc6` (D-020). Details and numbers in `PRECHECKS.md` section (a).
- Card numbers use H-1B rows only (D-018). Certified-Withdrawn stays excluded as in feasibility (D-028). Slim 21-column set (D-029).
- Company families: group legal entities by FEIN (FY2024 onward) and brand words, plus `aliases.yaml` and `family_overrides.yaml`. The student sees the matched family and its entities and can confirm.
- FEIN is used only at build time to form families, then dropped from the shipped DB (D-019). The runtime authorizer still denies any column named `employer_fein`, so the rule holds even if a later build forgets to drop it.
- Read-only at runtime (D-023): open with `file:...?mode=ro&immutable=1`, `PRAGMA query_only=ON`, and a `sqlite3` authorizer that allows only SELECT and READ on whitelisted tables and columns. Text2SQL also gets a statement validator (single SELECT, no PRAGMA or ATTACH) and a forced `LIMIT`.
- Fixed history queries, each with a pytest against known numbers: total H-1B filings for relevant roles, Level I filings ("entry-level wage tier"), new employment vs continuing, same `soc6` and same state, by fiscal year.
- History strength label (D-032): "strong entry-level history", "some history", "weak or no history", from fixed thresholds on the history query results. Thresholds written in `history.py` with tests, and documented in the README.

## 5. Where each class concept lives

Honest column: "Real" means the concept changes an output or a measured result. "At risk" means it could end up decorative unless we do the extra step listed. The README claims only concepts that are clearly real after Phase 5, target 9 or 10 (D-035); this full table stays here.

| Concept | Where | How it is used | Honest assessment |
|---|---|---|---|
| Structured output | `app/pipeline/classifier.py`, `card.py`, `app/llm.py` | JSON schema via LiteLLM `response_format`; invalid JSON is retried once, then the verdict becomes UNCLEAR | Real. The verdict combiner reads these fields directly. |
| Guardrails | `app/guardrails.py`, `app/pipeline/prescan.py`, `app/pipeline/verdict.py`, `app/pipeline/router.py`, `app/data/db.py` | Posting wrapped as untrusted data; rule veto (hard block never OPEN); rule vs LLM disagreement becomes UNCLEAR; platform-field-only restriction cannot be CLOSED; required route cannot be skipped by the orchestrator; citations must point to retrieved chunks; SQL guard | Real. Tested by unit tests and by the eval metric "false OPEN rate". |
| Dynamic reasoning effort | `app/pipeline/classifier.py`, `app/pipeline/consistency.py` | Low is the default. High runs only when the three subset runs disagree: those disagreeing runs are called again at high effort. Eval uses llm.escalation_timeout_seconds.eval (240 seconds). The app uses llm.escalation_timeout_seconds.app and never waits past 40 seconds. If that call times out, including on the app path, one more low-effort run uses a different 8-of-12 subset. The verdict is UNCLEAR only if they still disagree. The log records that the escalation ran, its latency, and whether it resolved the disagreement | Real. All-low matched run 2 at 196/196. High effort is limited to the rows the subsets do not agree on. |
| Inspecting reasoning tokens | `app/pipeline/telemetry.py`, `evals/run_evals.py` | Store `reasoning_content` (Gemini thought summaries) and reasoning token counts per call; eval report shows tokens by effort level and the summaries for every wrong or inconsistent case | At risk. Gemini returns summaries, not raw thoughts. Claimed in the README only if at least one prompt change is documented as driven by thought summaries (D-035). On the card it is only a token count. |
| Offline eval suite | `evals/run_evals.py`, `evals/metrics.py`, `evals/results.md` | Fixed-seed split, real vs planted reported separately, per-label precision and recall, missed hard blocks, false OPEN rate, UNCLEAR rate, pass^3, cost, latency; methods and models compared | Real. Built in Phase 2 before the classifier is final. |
| pass^k | `app/pipeline/consistency.py`, `evals/run_phase3.py` | 3 runs per posting, each with a different 8-of-12 subset of the few-shot pool, stratified by label, seed 43 (D-087). The three calls run in parallel at low effort. If they disagree, the disagreeing runs are called again at high effort. Eval waits up to 240 seconds. The app waits at most 40 seconds. If that call times out, one more low-effort run uses a different subset. The verdict is UNCLEAR only if they still disagree. The eval reports the disagreement rate | Real if the runs disagree sometimes. If they almost never disagree, the report says so. |
| Generator/critic | not built | Cut (D-086). Run 2 reached 196/196 without it, so it could not show a measurable gain, and it adds a model call and latency to every check. | Cut. |
| Parallel fan-out | `app/pipeline/consistency.py`, `app/main.py` | `asyncio.gather` over 3 classifier runs and employer matching; later, the required tools run in parallel too | Real. Latency with and without fan-out goes in the eval report. |
| Orchestrator agent (tool calling) | `app/pipeline/router.py`, `orchestrator.py`, `tools.py` | Hybrid (D-030): code runs the required route; the LLM may add optional tools; each optional call logged with whether it changed the card | Real only if optional tools sometimes change the card. Evals report that rate honestly; if it is near zero, the README does not claim it. |
| Text2SQL | `app/data/text2sql.py` | Follow-up questions only, glossary in the prompt, validated SELECT, row limit, FEIN blocked | Real. Reuses feasibility Test 3 questions as tests. |
| Named entity matching | `app/data/matcher.py`, employer name field in `classifier.py` | LLM extracts the employer name from the posting; matcher maps it to a company family with aliases and an LLM tie-breaker; "not found" gives UNCLEAR history | Real. Feasibility Test 2 set (30 names) becomes a regression test. |
| Permissions on data access | `app/data/db.py`, `tests/test_permissions.py` | Read-only immutable connection, `query_only`, SQLite authorizer with table and column whitelist, FEIN denied, row limit | Real. Tests try INSERT, DROP, PRAGMA, ATTACH and `SELECT employer_fein` and must fail. |
| Generating charts | `app/charts.py`, optional chart field in `text2sql.py` | Trend and alternatives charts built in code from fixed SQL; Text2SQL answers may include a chart spec chosen by the LLM from a small whitelist (bar or line), validated before rendering (D-025) | Real through the LLM-chosen chart in Text2SQL answers. The code-built charts alone would not count. |
| Semantic RAG | `offline/fetch_corpus.py`, `offline/embed_corpus.py`, `app/rag/retrieve.py`, `card.py` | Retrieval after the classifier with a query built from category, situation, and role type (D-034); card cites URL and fetch date; citation check in guardrails | Real if the corpus is too big to paste every time. Rough guess 15 to 30 pages and 100k to 300k tokens; Phase 5 reports the real size. |

## 6. Verdict rules (to be tested in Phase 2)

| Classifier category (majority of 3) | Situation | Default verdict | Tag or note on the card | History used |
|---|---|---|---|---|
| citizenship_or_clearance_required (mandatory yes) | any | CLOSED | none | skipped, alternatives shown |
| citizenship_or_clearance_required (mandatory no, preferred) | any | NOT MENTIONED (D-072, D-077) | history as context | shown as context. It does not change the verdict |
| excludes_f1_students | any | CLOSED, only from employer_text. A platform-only hit cannot close (D-069) | "This posting excludes students on F-1 visas (including OPT and CPT)", quoting the sentence | skipped |
| no_sponsorship_offered (no future wording and no F-1, OPT, or CPT) | CPT | OPEN WITH RISK | "You can likely work here on OPT or CPT, but they will not sponsor an H-1B later." Plus the CPT return-offer warning (D-031) | light |
| no_sponsorship_offered | OPT or STEM OPT | OPEN WITH RISK | the same card sentence, plus "short-term only": "You could start on OPT, but they say they will not sponsor, so the job would likely end when OPT ends." | light |
| authorized_to_work_only | any | OPEN WITH RISK (D-011, D-082) | none | full, decides the wording |
| explicitly_welcomes | any | OPEN. A platform badge can open the posting when the employer text does not contradict it (D-081). Authorization to work in the United States does not contradict a sponsorship badge. Only employer text can close (D-069). | When the welcome is only a platform field: "This welcome comes only from the Handshake badge." | light |
| silent, including preferred clearance (D-072) | any history, including weak, missing, or not found | NOT MENTIONED (D-077). Never OPEN, and not UNCLEAR just because history is weak | "This posting doesn't mention sponsorship, OPT, or CPT." Then, as context: "For context, this company filed N entry-level (Level I) H-1Bs for [role family] in [state] in FY2025 to FY2026." Plus the history strength line. | shown as context. It does not change the verdict |

Under every OPEN WITH RISK verdict, and under NOT MENTIONED, the card shows one history strength line: "strong entry-level history", "some history", or "weak or no history" (D-032, D-077). Wherever the card mentions entry-level filings, it also says that entry-level filings do not mean good lottery odds for an entry-level candidate, because the lottery is weighted by wage level and Level I offers were only 17.8% of FY2027 selections (D-041).

UNCLEAR is only for real uncertainty: rule vs LLM disagreement (D-068), a parse failure (D-075), inconsistent runs (D-033), a platform-only restriction that cannot close (D-069), a missing situation, or an employer not found where history was needed to choose the verdict. Weak or missing history alone is not UNCLEAR.

Then the overrides in step [7] of the pipeline apply.

## 7. Evaluation plan (Phase 2 and 3)

- Data: `planted.csv` (84 rows, marked planted), `data/examples/real_sentences.csv` (your 40 to 60 real sentences), the real Airbnb posting, the Palantir "clearance preferred" cases, and the Grainger posting (authorized_to_work_only, evidence_source = platform_field, must not be CLOSED).
- Split with a fixed seed into few-shot pool and eval set, never overlapping; saved to `evals/datasets/split.json` so it never changes silently. The three few-shot sets for the consistency runs (D-033) are drawn only from the few-shot pool and saved to `evals/datasets/fewshot_sets.json`.
- Methods: keywords only, LLM only, LLM plus rules, and the 3-run consistency check (disagreement is UNCLEAR). The critic was cut (D-086).
- Metrics as in the spec, plus accuracy by evidence_source and cost and latency per posting. Every run saved under `evals/runs/<timestamp>/`; `evals/results.md` shows the history.
- Phase 2 model comparison (D-039): `gemini-3.8-flash` vs `gemini-4-hydrogen` on the same eval rows, plus `gemini-3.5-flash-lite` for the classifier runs only. "Close" is defined before the run: flash-lite is used for the classifier runs if its macro F1 is within 3 points of the main model and it adds no missed hard block and no false OPEN. Valentina can change the threshold before the run.
- Phase 3 comparisons: low vs high effort on the same rows with accuracy, cost, and latency (D-040); dynamic policy (D-024); consistency disagreement rate and whether disagreement predicts errors (D-033); optional orchestrator tool-call rate and how often it changed the card (D-030).
- Timing (D-036): every expensive comparison runs before Dec 31, 2026, while 3.8 Flash is $0.75 / $3.75 per 1M tokens. From Jan 1, 2027 it is $1.50 / $7.50.
- Budget: about $8 to $15 per full eval run in December 2026 (double from 2027). The runner paces calls to stay under the Gemini API Tier 1 spend limit of $10 per 10 minutes and stops at a per-run budget set in `config.yaml`.
- Embedding route check (D-043 item 3): `bash scripts/check_embedding_routes.sh` in Cloud Shell before Phase 5. If any of the 3 cosine values is below 0.999, the corpus is embedded through Vertex.
- Smoke slice before submission (D-043 item 4, Phase 7): 20 eval rows with at least one row per label (citizenship_or_clearance_required, no_sponsorship_offered, authorized_to_work_only, explicitly_welcomes, silent) plus the Grainger posting, run on the `gemini/` and `vertex_ai/` routes with the same prompts and models. Pass = at least 19 of 20 rows get the same label on both routes, and total Vertex cost is within 10% of the Gemini API run. Rows are drawn from the eval set (never the few-shot pool) with a fixed seed and saved in `evals/datasets/smoke_slice.json`.

## 8. Phases

| Phase | Deliverable | Tests shown at the end |
|---|---|---|
| 0 | PLAN.md, DECISIONS.md, PRECHECKS.md | pre-check results |
| 1 | Smoke deploy (D-038), then 4-year DB, families, aliases, read-only access, FEIN blocked, fixed history queries, history strength label; smoke deploy re-run with the full DB | live `/health` count matches local count; pytest for dedup counts, permissions, matcher (30 names), history numbers |
| 2 | Rule pre-scan, classifier, eval harness, first eval run, model comparison (D-039) | `evals/results.md` run 1 and model table |
| 3 | Consistency with different 8-of-12 subsets in parallel, no critic (D-086); low vs high effort; model comparison of gemini-3.8-flash, gemini-4-hydrogen, and gemini-3.5-flash-lite (D-039), all before Dec 31 | Phase 3 runs in `evals/results.md`, next to run 2 |
| 4 | Router, hybrid orchestrator, history card, trend chart, Text2SQL follow-ups | pytest (orchestrator cannot skip the required route), Text2SQL test set |
| 5 | Guidance RAG after the classifier with citations (re-check fee status and the 17.8% figure first), alternatives with chart | retrieval spot checks, citation check |
| 6 | One-page UI with 4 sample buttons | manual walkthrough video |
| 7 | Production deploy with continuous deployment (route per D-037), submission.json, README draft with honest concept claims (D-035) | live URL check |

### Phase 1 smoke deploy (D-038; built in Phase 1, see RUNBOOK.md for the commands)

As built: the health endpoint is `/health`, not `/healthz`, because Cloud Run reserves paths ending in "z" (D-064); it also reports the Vertex chat and embedding checks (D-043, D-046); config comes from the in-image `config.prod.yaml`, not Secret Manager (D-045, ACCEPTED); the DB object is gzipped (D-050); Cloud Build runs through the existing `deploy-main` trigger as `can-i-apply-build` with `options.logging: CLOUD_LOGGING_ONLY` (D-053). The original plan follows.

Goal: prove the real deploy path while the app is tiny.

What gets built in Phase 1:
- `app/main.py` as a hello-world FastAPI app with `GET /health` that opens `data/lca.db` with `mode=ro&immutable=1` and returns `{"ok": true, "lca_rows": <count>, "db_version": "<file name>", "config_loaded": true}`. It reads `/secrets/config.yaml` to prove the mount but never returns any config value.
- `Dockerfile` (Python 3.12 slim, copies `app/` and `data/lca.db`, runs uvicorn on `$PORT`).
- `cloudbuild.yaml` with the real steps:
  1. `gcloud storage cp gs://<BUCKET>/<db file from data/DB_VERSION> data/lca.db`, then check the SHA-256 against `data/DB_VERSION`.
  2. `docker build` and push to Artifact Registry.
  3. `gcloud run deploy` with `--service-account=<runtime SA>`, `--update-secrets=/secrets/config.yaml=can-i-apply-config:latest`, enough memory for the app (not for the DB, D-016), and public access.
- First run with a small DB (FY2026 only) so the path is tested early; re-run with the full 4-year DB at the end of Phase 1.

What Valentina must set up in `valentinas-project-ieor4570` before the smoke deploy (pick one region for everything, for example `us-east1`):
- APIs: `gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com storage.googleapis.com aiplatform.googleapis.com`
- Artifact Registry Docker repo: `gcloud artifacts repositories create can-i-apply --repository-format=docker --location=us-east1`
- Private Cloud Storage bucket for the DB: `gcloud storage buckets create gs://<BUCKET> --location=us-east1 --uniform-bucket-level-access --public-access-prevention`
- Runtime service account: `gcloud iam service-accounts create can-i-apply-run`. Roles: `roles/secretmanager.secretAccessor` on the config secret, and `roles/aiplatform.user` on the project if D-037 is accepted.
- Build service account: `gcloud iam service-accounts create can-i-apply-build`. Roles: `roles/run.admin`, `roles/artifactregistry.writer`, `roles/logging.logWriter` on the project; `roles/storage.objectViewer` on the bucket; `roles/iam.serviceAccountUser` on the runtime service account.
- Secret Manager secret holding the whole `config.yaml`: `gcloud secrets create can-i-apply-config --data-file=config.yaml`
- GitHub repo for the project, connected to Cloud Build, and a trigger on push to `main` that uses `cloudbuild.yaml` and the build service account.
- Check that the project allows public Cloud Run services (`allUsers` as invoker). A university organization policy can block this; if so, graders could not open the URL.

## 9. Open questions for Valentina

Resolved in the review:
1. Orchestrator: hybrid (D-030).
2. Charts: LLM-chosen chart in Text2SQL answers (D-025 accepted).
3. Verdict mapping: D-079 for excludes_f1_students (CLOSED) and no_sponsorship_offered (OPEN WITH RISK; D-031 notes kept; future wording superseded), D-077 for silent (NOT MENTIONED; supersedes D-027 and D-070), D-032 history note.
5. H-1B-only card numbers: yes (D-018).
6. Columbia ISSO: public DHS, USCIS, and ICE pages if ISSO needs a login (D-042).

Resolved after Phase 0: 7. D-037 accepted with additions (D-043). 8. D-012 closed by D-044. 9. D-045 accepted.

Still open:
4. Billing for the paid Gemini API tier, and confirm the old feasibility key is revoked. The GCP project is `valentinas-project-ieor4570`.
10. D-051: count "ever certified" cases to remove the withdrawal bias in older years? Decide before uploading the 4-year DB (D-062 has the numbers).
11. Phase 1 review proposals D-058 to D-063 (family sample method, keep the 0.6 cutoff, new aliases and d/b/a keys at the next rebuild, bucket counting, no third D-051 option, eval data prep).
12. Bad merges to flag in `results/family_sample.md` (Kingston looks wrong, D-058).
13. The Grainger posting text for `data/examples/postings/grainger_ds_intern.txt`.
