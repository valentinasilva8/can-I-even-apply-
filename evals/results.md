# Eval results

Each run is appended. Dry runs are not a full eval. Real and planted rows are scored separately. Per-label precision and recall are not collapsed into one accuracy number.

## 20261203T062821Z-dry-run

- When: 2026-12-03 01:28 AM ET
- Kind: dry-run. This is not a full eval.
- Rows: 10 (planted 9, real 1). Limit for a dry run is 10.
- Few-shot run index: 0 (one run; the 3-run consistency check is Phase 3).
- Few-shot pool: evals/datasets/fewshot_pool.proposed.json (PROPOSED, planted sentences only). Eval row ids do not overlap that pool. The inserted sentences do repeat, so wording overlaps until the final split.
- Gold labels on planted rows are proposed_by_construction (the sentence that was inserted). The Grainger row is the spec's real case: authorized_to_work_only, platform_field, and it must not be CLOSED.
- History strength passed to the combiner is "some history" for every row. This run does not query the LCA database.
- Methods: keywords only; LLM only; LLM plus the rule combiner. LLM + critic + 3-run consistency: not run (Phase 3).
- LLM: not called. Vertex credentials are not available (DefaultCredentialsError). Add a Gemini API key in config.yaml (gitignored) to call the classifier.
- Cost (config price table, D-014): $0.0000

### Rows

| id | origin | gold label | gold verdict | keywords label | keywords verdict | llm label | llm + rules verdict |
|---|---|---|---|---|---|---|---|
| planted-016 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-018 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-020 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-022 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-024 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-026 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-028 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-030 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-032 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| grainger_ds_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |

### Keywords only

False OPEN (worst error): 0/10 (0%)
False CLOSED: 0/10 (0%)
UNCLEAR: 0/10 (0%)
Missed hard blocks (mandatory, employer text, verdict not CLOSED): n/a (0 rows)

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | n/a |
| no_sponsorship_now_or_future | P 100% / R 100% (support 9) |
| authorized_to_work_only | P 100% / R 100% (support 1) |
| explicitly_welcomes | n/a |
| silent | n/a |

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 9/9 labels correct (100%)
- platform_field: 1/1 labels correct (100%)

Real and planted, separately:

- planted: 9 rows, false OPEN 0/9 (0%), false CLOSED 0/9 (0%), UNCLEAR 0/9 (0%)
  - no_sponsorship_now_or_future: P 100% / R 100% (support 9)
- real: 1 row, false OPEN 0/1 (0%), false CLOSED 0/1 (0%), UNCLEAR 0/1 (0%)
  - authorized_to_work_only: P 100% / R 100% (support 1)

### LLM only

Not run.

### LLM plus rules

Not run.

pass^3 consistency: not run (Phase 3).

## 20261203T145245Z-dry-run

- When: 2026-12-03 09:52 AM ET
- Kind: dry-run. This is not a full eval.
- Rows: 10 (planted 9, real 1). Limit for a dry run is 10.
- Few-shot run index: 0 (one run; the 3-run consistency check is Phase 3).
- Few-shot pool: evals/datasets/fewshot_pool.proposed.json (PROPOSED, planted sentences only). Eval row ids do not overlap that pool. The inserted sentences do repeat, so wording overlaps until the final split.
- Gold labels on planted rows are proposed_by_construction (the sentence that was inserted). The Grainger row is the spec's real case: authorized_to_work_only, platform_field, and it must not be CLOSED.
- History strength passed to the combiner is "some history" for every row. This run does not query the LCA database.
- Methods: keywords only; LLM only; LLM plus the rule combiner. LLM + critic + 3-run consistency: not run (Phase 3).
- LLM: not called. Vertex credentials are not available (DefaultCredentialsError). Add a Gemini API key in config.yaml (gitignored) to call the classifier.
- Cost (config price table, D-014): $0.0000

### Rows

| id | origin | gold label | gold verdict | keywords label | keywords verdict | llm label | llm + rules verdict |
|---|---|---|---|---|---|---|---|
| planted-016 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-018 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-020 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-022 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-024 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-026 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-028 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-030 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| planted-032 | planted | no_sponsorship_now_or_future | OPEN WITH RISK | no_sponsorship_now_or_future | OPEN WITH RISK |  |  |
| grainger_ds_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |

### Keywords only

False OPEN (worst error): 0/10 (0%)
False CLOSED: 0/10 (0%)
UNCLEAR: 0/10 (0%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 0/0 gold rows
Missed hard blocks (mandatory, employer text, verdict not CLOSED): n/a (0 rows)

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | n/a |
| no_sponsorship_now_or_future | P 100% / R 100% (support 9) |
| authorized_to_work_only | P 100% / R 100% (support 1) |
| explicitly_welcomes | n/a |
| silent | n/a |

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 9/9 labels correct (100%)
- platform_field: 1/1 labels correct (100%)

Real and planted, separately:

- planted: 9 rows, false OPEN 0/9 (0%), false CLOSED 0/9 (0%), UNCLEAR 0/9 (0%)
  - no_sponsorship_now_or_future: P 100% / R 100% (support 9)
- real: 1 row, false OPEN 0/1 (0%), false CLOSED 0/1 (0%), UNCLEAR 0/1 (0%)
  - authorized_to_work_only: P 100% / R 100% (support 1)

### LLM only

Not run.

### LLM plus rules

Not run.

pass^3 consistency: not run (Phase 3).
