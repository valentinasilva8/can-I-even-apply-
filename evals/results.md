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
| planted-016 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-018 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-020 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-022 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-024 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-026 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-028 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-030 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-032 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| grainger_ds_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |

### Keywords only

False OPEN (worst error): 0/10 (0%)
False CLOSED: 0/10 (0%)
UNCLEAR: 0/10 (0%)
Missed hard blocks (mandatory, employer text, verdict not CLOSED): n/a (0 rows)

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | n/a |
| no_sponsorship_offered | P 100% / R 100% (support 9) |
| authorized_to_work_only | P 100% / R 100% (support 1) |
| explicitly_welcomes | n/a |
| silent | n/a |

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 9/9 labels correct (100%)
- platform_field: 1/1 labels correct (100%)

Real and planted, separately:

- planted: 9 rows, false OPEN 0/9 (0%), false CLOSED 0/9 (0%), UNCLEAR 0/9 (0%)
  - no_sponsorship_offered: P 100% / R 100% (support 9)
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
| planted-016 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-018 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-020 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-022 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-024 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-026 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-028 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-030 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-032 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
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
| no_sponsorship_offered | P 100% / R 100% (support 9) |
| authorized_to_work_only | P 100% / R 100% (support 1) |
| explicitly_welcomes | n/a |
| silent | n/a |

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 9/9 labels correct (100%)
- platform_field: 1/1 labels correct (100%)

Real and planted, separately:

- planted: 9 rows, false OPEN 0/9 (0%), false CLOSED 0/9 (0%), UNCLEAR 0/9 (0%)
  - no_sponsorship_offered: P 100% / R 100% (support 9)
- real: 1 row, false OPEN 0/1 (0%), false CLOSED 0/1 (0%), UNCLEAR 0/1 (0%)
  - authorized_to_work_only: P 100% / R 100% (support 1)

### LLM only

Not run.

### LLM plus rules

Not run.

pass^3 consistency: not run (Phase 3).

## 20261203T192122Z-full

- When: 2026-12-03 02:21 PM ET
- Kind: full.
- Rows: 194 (planted 42, real 152, sentence 132, posting 62).
- Few-shot run index: 0 (one run; the 3-run consistency check is Phase 3).
- Few-shot pool: evals/datasets/split.json and fewshot_pool.proposed.json (PROPOSED, real sentences, two per label). Eval rows do not include the pool or a sibling from the same posting. Full postings are eval only. Planted rows are separate.
- Planted gold is the inserted sentence: future wording or OPT/CPT/F-1 is excludes_f1_students, otherwise no_sponsorship_offered. The Grainger row is the spec case: authorized_to_work_only, platform_field, and it must not be CLOSED.
- History strength passed to the combiner is "some history" for every row. This run does not query the LCA database.
- Methods: keywords only; LLM only; LLM plus the rule combiner. LLM + critic + 3-run consistency: not run (Phase 3).
- LLM: not called. llm.route must be one of ['gemini', 'vertex_ai']
- Cost (config price table, D-014): $0.0000

### Rows

| id | origin | gold label | gold verdict | keywords label | keywords verdict | llm label | llm + rules verdict |
|---|---|---|---|---|---|---|---|
| c001 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c002 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c003 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c004 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c005 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c006 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c007 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c008 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c009 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c010 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c011 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| c012 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| c013 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c014 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c015 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| c016 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c017 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| c018 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c019 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c020 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c021 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c022 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| c023 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| c024 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| c025 | real | citizenship_or_clearance_required | CLOSED | silent | NOT MENTIONED |  |  |
| c026 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| c027 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| c029 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c030 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c031 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| c032 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c033 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c034 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c035 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c036 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c037 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c038 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c039 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c040 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c041 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c042 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c044 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c045 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c046 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c047 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c048 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c049 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c050 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c051 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c052 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c053 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c054 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c055 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c056 | real | citizenship_or_clearance_required | CLOSED | silent | NOT MENTIONED |  |  |
| c058 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c059 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c060 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c061 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| c062 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| c063 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c064 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c065 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c066 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c067 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c068 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c069 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c070 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c071 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c072 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c073 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c074 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c075 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c076 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c077 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c078 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c079 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c080 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c081 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c082 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c083 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c084 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c085 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c086 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c087 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c088 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| c089 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c090 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c091 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c092 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c093 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c094 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c095 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c096 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c097 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| c098 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| r004 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r005 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| r006 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r007 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r008 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| r009 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r010 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| r011 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| r012 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| r013 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r014 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r015 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |  |  |
| r016 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| r017 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| r018 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r019 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| r022 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r023 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| r024 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| r025 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| r026 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |  |  |
| r027 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| r028 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| r029 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |  |  |
| r030 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| w001 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w002 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w003 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| w004 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w005 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w006 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| w010 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w011 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w012 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| w015 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w016 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| w017 | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| bridgelegal_product_manager | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| raise_robot_brand_ambassador | real | explicitly_welcomes | OPEN | authorized_to_work_only | OPEN WITH RISK |  |  |
| isa_hr_marketing_associate | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| proofpoint_hr_shared_services_intern | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| devoe_summer_analyst | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |  |  |
| landsend_merch_planning_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| sdl_ml_llm_intern | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| axaxl_underwriting_data_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| ups_technology_intern_nj | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| bmw_financial_reporting_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| cpg_director_lead_data_scientist | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| dci_data_engineer | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| sintel_technical_support_analyst | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |  |  |
| jpr_civil_engineering_intern | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| clearwater_product_management_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| pinterest_business_development_ai | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| duolingo_ai_research_engineer | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| coinbase_acceleration_programs_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| lyft_analytics_lead | real | silent | NOT MENTIONED | silent | NOT MENTIONED |  |  |
| grainger_ds_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |  |  |
| planted-000 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-002 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-004 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-006 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-008 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-010 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-012 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-014 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-016 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-018 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-020 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-022 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-024 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-026 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-028 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-030 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-032 | planted | no_sponsorship_offered | OPEN WITH RISK | excludes_f1_students | CLOSED |  |  |
| planted-034 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-036 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-038 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-040 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-042 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-044 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-046 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-048 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-050 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-052 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-054 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-056 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-058 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-060 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-062 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-064 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-066 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-068 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-070 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-072 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-074 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-076 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-078 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |
| planted-080 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |  |  |
| planted-082 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |  |  |

### Keywords only

False OPEN (worst error): 0/183 (0%)
False CLOSED: 1/153 (1%)
UNCLEAR: 3/194 (2%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 91/91 gold rows, predicted 93/194 (48%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/27, no_sponsorship predicted as excludes 1/32
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 2/14 (14%)

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 71% (support 21) |
| excludes_f1_students | P 96% / R 100% (support 27) |
| no_sponsorship_offered | P 100% / R 97% (support 32) |
| authorized_to_work_only | P 94% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 91% (support 11) |
| silent | P 94% / R 100% (support 87) |

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 165/172 labels correct (96%)
- platform_field: 21/22 labels correct (95%)

Real and planted, separately:

- planted: 42 rows, false OPEN 0/42 (0%), false CLOSED 1/26 (4%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 94% / R 100% (support 16)
  - no_sponsorship_offered: P 100% / R 96% (support 26)
- real: 152 rows, false OPEN 0/141 (0%), false CLOSED 0/127 (0%), UNCLEAR 3/152 (2%)
  - citizenship_or_clearance_required: P 100% / R 71% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 94% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 91% (support 11)
  - silent: P 94% / R 100% (support 87)

Sentence-level and full postings:

- sentence: 132 rows, false OPEN 0/126 (0%), false CLOSED 0/111 (0%), UNCLEAR 3/132 (2%)
- posting: 62 rows, false OPEN 0/57 (0%), false CLOSED 1/42 (2%), UNCLEAR 0/62 (0%)

By sentence id prefix (r / c / w):

- r: 25 rows, false OPEN 0/20 (0%), false CLOSED 0/22 (0%)
  - citizenship_or_clearance_required: P 100% / R 86% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 100% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 100% (support 5)
  - silent: P 75% / R 100% (support 3)
- c: 95 rows, false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 55% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 100% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 94% / R 100% (support 77)
- w: 12 rows, false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### LLM only

Not run.

### LLM plus rules

Not run.

### Full posting misses

- raise_robot_brand_ambassador: gold explicitly_welcomes / OPEN; keywords authorized_to_work_only / OPEN WITH RISK (authorized_to_work_only). Quote: Authorization to work in the United States and the ability to pass pre-employment screening

pass^3 consistency: not run (Phase 3).

## 20261203T211019Z-full

- When: 2026-12-03 04:10 PM ET
- Kind: full.
- Rows: 196 (planted 42, real 154, sentence 132, posting 64).
- Few-shot run index: 0 (one run; the 3-run consistency check is Phase 3).
- Few-shot pool: evals/datasets/split.json and fewshot_pool.proposed.json (PROPOSED, real sentences, two per label). Eval rows do not include the pool or a sibling from the same posting. Full postings are eval only. Planted rows are separate.
- Planted gold is the inserted sentence: future wording or OPT/CPT/F-1 is excludes_f1_students, otherwise no_sponsorship_offered. The Grainger row is the spec case: authorized_to_work_only, platform_field, and it must not be CLOSED.
- History strength passed to the combiner is "some history" for every row. This run does not query the LCA database.
- Methods: keywords only; LLM only; LLM plus the rule combiner. LLM + critic + 3-run consistency: not run (Phase 3).
- LLM: called
- Cost (config price table, D-014): $1.5188

### Rows

| id | origin | gold label | gold verdict | keywords label | keywords verdict | llm label | llm + rules verdict |
|---|---|---|---|---|---|---|---|
| c001 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c002 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c003 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c004 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c005 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c006 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c007 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c008 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c009 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c010 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c011 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| c012 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| c013 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c014 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c015 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| c016 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c017 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| c018 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c019 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c020 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c021 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c022 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c023 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c024 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c025 | real | citizenship_or_clearance_required | CLOSED | silent | NOT MENTIONED | citizenship_or_clearance_required | CLOSED |
| c026 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c027 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c029 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| c030 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| c031 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c032 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| c033 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c034 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c035 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c036 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c037 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c038 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c039 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c040 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c041 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | authorized_to_work_only | OPEN WITH RISK |
| c042 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c044 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c045 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c046 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c047 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c048 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c049 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c050 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c051 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c052 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c053 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c054 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c055 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c056 | real | citizenship_or_clearance_required | CLOSED | silent | NOT MENTIONED | citizenship_or_clearance_required | CLOSED |
| c058 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c059 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c060 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c061 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| c062 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| c063 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c064 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c065 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c066 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c067 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c068 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c069 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c070 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c071 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c072 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c073 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c074 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c075 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c076 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c077 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c078 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c079 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c080 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c081 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c082 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c083 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c084 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c085 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c086 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c087 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c088 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| c089 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c090 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c091 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c092 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c093 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c094 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c095 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c096 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c097 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c098 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r004 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r005 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r006 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r007 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r008 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r009 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r010 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r011 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | silent | UNCLEAR |
| r012 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r013 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r014 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r015 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |
| r016 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| r017 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | CLOSED |
| r018 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r019 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r022 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r023 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | authorized_to_work_only | OPEN WITH RISK |
| r024 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| r025 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| r026 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |
| r027 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r028 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r029 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |
| r030 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| w001 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w002 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w003 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| w004 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w005 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w006 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| w010 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w011 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w012 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| w015 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w016 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w017 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| bridgelegal_product_manager | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| raise_robot_brand_ambassador | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| isa_hr_marketing_associate | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| proofpoint_hr_shared_services_intern | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| devoe_summer_analyst | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | silent | UNCLEAR |
| landsend_merch_planning_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| sdl_ml_llm_intern | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| axaxl_underwriting_data_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| ups_technology_intern_nj | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| bmw_financial_reporting_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| cpg_director_lead_data_scientist | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| dci_data_engineer | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| sintel_technical_support_analyst | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| jpr_civil_engineering_intern | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| clearwater_product_management_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| pinterest_business_development_ai | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| duolingo_ai_research_engineer | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| coinbase_acceleration_programs_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| lyft_analytics_lead | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| microsoft_ai_strategy_operations_associate | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| waymo_safety_research_phd_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| grainger_ds_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| planted-000 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-002 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-004 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-006 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-008 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-010 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-012 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-014 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-016 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-018 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-020 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-022 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-024 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-026 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-028 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-030 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-032 | planted | no_sponsorship_offered | OPEN WITH RISK | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-034 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-036 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-038 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-040 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-042 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-044 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-046 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-048 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-050 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-052 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-054 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-056 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-058 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-060 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-062 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-064 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-066 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-068 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-070 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-072 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-074 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-076 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-078 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-080 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-082 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |

### Keywords only

Label metrics (these do not change if authorized_to_work_only maps to OPEN instead of OPEN WITH RISK):

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 71% (support 21) |
| excludes_f1_students | P 96% / R 100% (support 27) |
| no_sponsorship_offered | P 100% / R 97% (support 32) |
| authorized_to_work_only | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 100% (support 11) |
| silent | P 94% / R 100% (support 89) |

Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK):

False OPEN (worst error): 0/185 (0%)
False CLOSED: 1/155 (1%)
UNCLEAR: 3/196 (2%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 93/93 gold rows, predicted 95/196 (48%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/27, no_sponsorship predicted as excludes 1/32
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 2/14 (14%)

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 167/174 labels correct (96%)
- platform_field: 22/22 labels correct (100%)

Real and planted, separately:

- planted: 42 rows, false OPEN 0/42 (0%), false CLOSED 1/26 (4%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 94% / R 100% (support 16)
  - no_sponsorship_offered: P 100% / R 96% (support 26)
- real: 154 rows, false OPEN 0/143 (0%), false CLOSED 0/129 (0%), UNCLEAR 3/154 (2%)
  - citizenship_or_clearance_required: P 100% / R 71% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 100% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 100% (support 11)
  - silent: P 94% / R 100% (support 89)

Sentence-level and full postings:

- sentence: 132 rows, false OPEN 0/126 (0%), false CLOSED 0/111 (0%), UNCLEAR 3/132 (2%)
- posting: 64 rows, false OPEN 0/59 (0%), false CLOSED 1/44 (2%), UNCLEAR 0/64 (0%)

By sentence id prefix (r / c / w):

- r: 25 rows, false OPEN 0/20 (0%), false CLOSED 0/22 (0%)
  - citizenship_or_clearance_required: P 100% / R 86% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 100% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 100% (support 5)
  - silent: P 75% / R 100% (support 3)
- c: 95 rows, false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 55% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 100% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 94% / R 100% (support 77)
- w: 12 rows, false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### LLM only

Label metrics (these do not change if authorized_to_work_only maps to OPEN instead of OPEN WITH RISK):

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) |
| excludes_f1_students | P 96% / R 100% (support 27) |
| no_sponsorship_offered | P 100% / R 97% (support 32) |
| authorized_to_work_only | P 89% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 82% (support 11) |
| silent | P 98% / R 98% (support 89) |

Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK):

False OPEN (worst error): 0/185 (0%)
False CLOSED: 2/155 (1%)
UNCLEAR: 3/196 (2%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 90/93 gold rows, predicted 92/196 (47%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/27, no_sponsorship predicted as excludes 1/32
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 0/14 (0%)

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 171/174 labels correct (98%)
- platform_field: 20/22 labels correct (91%)

Real and planted, separately:

- planted: 42 rows, false OPEN 0/42 (0%), false CLOSED 1/26 (4%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 94% / R 100% (support 16)
  - no_sponsorship_offered: P 100% / R 96% (support 26)
- real: 154 rows, false OPEN 0/143 (0%), false CLOSED 1/129 (1%), UNCLEAR 3/154 (2%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 89% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 82% (support 11)
  - silent: P 98% / R 98% (support 89)

Sentence-level and full postings:

- sentence: 132 rows, false OPEN 0/126 (0%), false CLOSED 1/111 (1%), UNCLEAR 3/132 (2%)
- posting: 64 rows, false OPEN 0/59 (0%), false CLOSED 1/44 (2%), UNCLEAR 0/64 (0%)

By sentence id prefix (r / c / w):

- r: 25 rows, false OPEN 0/20 (0%), false CLOSED 1/22 (5%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 90% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 80% (support 5)
  - silent: P 67% / R 67% (support 3)
- c: 95 rows, false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 67% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 100% / R 99% (support 77)
- w: 12 rows, false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### LLM plus rules

Label metrics (these do not change if authorized_to_work_only maps to OPEN instead of OPEN WITH RISK):

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) |
| excludes_f1_students | P 96% / R 100% (support 27) |
| no_sponsorship_offered | P 100% / R 97% (support 32) |
| authorized_to_work_only | P 89% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 82% (support 11) |
| silent | P 98% / R 98% (support 89) |

Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK):

False OPEN (worst error): 0/185 (0%)
False CLOSED: 2/155 (1%)
UNCLEAR: 5/196 (3%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 90/93 gold rows, predicted 90/196 (46%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/27, no_sponsorship predicted as excludes 1/32
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 0/14 (0%)

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 171/174 labels correct (98%)
- platform_field: 20/22 labels correct (91%)

Real and planted, separately:

- planted: 42 rows, false OPEN 0/42 (0%), false CLOSED 1/26 (4%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 94% / R 100% (support 16)
  - no_sponsorship_offered: P 100% / R 96% (support 26)
- real: 154 rows, false OPEN 0/143 (0%), false CLOSED 1/129 (1%), UNCLEAR 5/154 (3%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 89% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 82% (support 11)
  - silent: P 98% / R 98% (support 89)

Sentence-level and full postings:

- sentence: 132 rows, false OPEN 0/126 (0%), false CLOSED 1/111 (1%), UNCLEAR 4/132 (3%)
- posting: 64 rows, false OPEN 0/59 (0%), false CLOSED 1/44 (2%), UNCLEAR 1/64 (2%)

By sentence id prefix (r / c / w):

- r: 25 rows, false OPEN 0/20 (0%), false CLOSED 1/22 (5%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 90% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 80% (support 5)
  - silent: P 67% / R 67% (support 3)
- c: 95 rows, false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 67% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 100% / R 99% (support 77)
- w: 12 rows, false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### authorized_to_work_only verdict mapping

This run kept the current mapping: authorized_to_work_only is OPEN WITH RISK (D-011; app/pipeline/verdict.py). Valentina has not chosen between OPEN and OPEN WITH RISK. Label precision and recall are the same either way. The table rescores the saved verdicts and does not call the model. A row flips only when its category is authorized_to_work_only and the combiner reason is authorized_to_work_only.

| method | mapping | false OPEN | false CLOSED | UNCLEAR | NOT MENTIONED |
|---|---|---|---|---|---|
| Keywords only | OPEN WITH RISK (current) | 0/185 (0%) | 1/155 (1%) | 3/196 (2%) | 93/93 |
| Keywords only | OPEN | 0/169 (0%) | 1/155 (1%) | 3/196 (2%) | 93/93 |
| LLM only | OPEN WITH RISK (current) | 0/185 (0%) | 2/155 (1%) | 3/196 (2%) | 90/93 |
| LLM only | OPEN | 2/169 (1%) | 2/155 (1%) | 3/196 (2%) | 90/93 |
| LLM plus rules | OPEN WITH RISK (current) | 0/185 (0%) | 2/155 (1%) | 5/196 (3%) | 90/93 |
| LLM plus rules | OPEN | 2/169 (1%) | 2/155 (1%) | 5/196 (3%) | 90/93 |

### Full posting misses

Keywords:
Matched the manifest label and the gold verdict on every real full posting.

LLM only:
- devoe_summer_analyst: gold explicitly_welcomes / OPEN; predicted silent / NOT MENTIONED (not_mentioned). Quote: . Reasoning: not_mentioned

LLM plus rules:
- devoe_summer_analyst: gold explicitly_welcomes / OPEN; predicted silent / UNCLEAR (rule_llm_disagree). Quote: . Reasoning: rule_llm_disagree

Cost per item: mean $0.0077 (min $0.0039, max $0.0724). Latency per item: mean 18.80s.

pass^3 consistency: not run (Phase 3).

## 20261203T234029Z-full

- When: 2026-12-03 07:15 PM ET
- Kind: full.
- Rows: 196 (planted 42, real 154, sentence 132, posting 64).
- Few-shot run index: 0 (one run; the 3-run consistency check is Phase 3).
- Few-shot pool: evals/datasets/split.json and fewshot_pool.proposed.json (PROPOSED, real sentences, two per label). Eval rows do not include the pool or a sibling from the same posting. Full postings are eval only. Planted rows are separate.
- Planted gold is the most restrictive label across the inserted sentence and any original sentence that matches LABELING.md. The Grainger row is the spec case: authorized_to_work_only, platform_field, and it must not be CLOSED.
- History strength passed to the combiner is "some history" for every row. This run does not query the LCA database.
- Methods: keywords only; LLM only; LLM plus the rule combiner. LLM + critic + 3-run consistency: not run (Phase 3).
- LLM: called
- Cost (config price table, D-014): $1.4569

### Rows

| id | origin | gold label | gold verdict | keywords label | keywords verdict | llm label | llm + rules verdict |
|---|---|---|---|---|---|---|---|
| c001 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c002 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c003 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c004 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c005 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c006 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c007 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c008 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c009 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c010 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c011 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| c012 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| c013 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c014 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c015 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| c016 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c017 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| c018 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c019 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c020 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c021 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c022 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c023 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c024 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c025 | real | citizenship_or_clearance_required | CLOSED | silent | NOT MENTIONED | citizenship_or_clearance_required | CLOSED |
| c026 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c027 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c029 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| c030 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| c031 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| c032 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| c033 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c034 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c035 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c036 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c037 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c038 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c039 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c040 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c041 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c042 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c044 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c045 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c046 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c047 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c048 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c049 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c050 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c051 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c052 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c053 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c054 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c055 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c056 | real | citizenship_or_clearance_required | CLOSED | silent | NOT MENTIONED | citizenship_or_clearance_required | CLOSED |
| c058 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c059 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c060 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c061 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| c062 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| c063 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c064 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c065 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c066 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c067 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c068 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c069 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c070 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c071 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c072 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c073 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c074 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c075 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c076 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c077 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c078 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c079 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c080 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c081 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c082 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c083 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c084 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c085 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c086 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c087 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c088 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| c089 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c090 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c091 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c092 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c093 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c094 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c095 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c096 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c097 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| c098 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r004 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r005 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r006 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r007 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r008 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r009 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r010 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r011 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r012 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r013 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r014 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r015 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |
| r016 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| r017 | real | citizenship_or_clearance_required | NOT MENTIONED | silent | NOT MENTIONED | citizenship_or_clearance_required | NOT MENTIONED |
| r018 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r019 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r022 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r023 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| r024 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| r025 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| r026 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |
| r027 | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| r028 | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| r029 | real | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR | citizenship_or_clearance_required | UNCLEAR |
| r030 | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| w001 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w002 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w003 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| w004 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w005 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w006 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| w010 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w011 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w012 | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| w015 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w016 | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| w017 | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| bridgelegal_product_manager | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| raise_robot_brand_ambassador | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| isa_hr_marketing_associate | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| proofpoint_hr_shared_services_intern | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| devoe_summer_analyst | real | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN | explicitly_welcomes | OPEN |
| landsend_merch_planning_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| sdl_ml_llm_intern | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| axaxl_underwriting_data_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| ups_technology_intern_nj | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| bmw_financial_reporting_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| cpg_director_lead_data_scientist | real | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| dci_data_engineer | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| sintel_technical_support_analyst | real | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED | citizenship_or_clearance_required | CLOSED |
| jpr_civil_engineering_intern | real | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| clearwater_product_management_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| pinterest_business_development_ai | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| duolingo_ai_research_engineer | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| coinbase_acceleration_programs_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| lyft_analytics_lead | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| microsoft_ai_strategy_operations_associate | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| waymo_safety_research_phd_intern | real | silent | NOT MENTIONED | silent | NOT MENTIONED | silent | NOT MENTIONED |
| grainger_ds_intern | real | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK | authorized_to_work_only | OPEN WITH RISK |
| planted-000 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-002 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-004 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-006 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-008 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-010 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-012 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-014 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-016 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-018 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-020 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-022 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-024 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-026 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-028 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-030 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-032 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-034 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-036 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-038 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-040 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-042 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-044 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-046 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-048 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-050 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-052 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-054 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-056 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-058 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-060 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-062 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-064 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-066 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-068 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-070 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-072 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-074 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-076 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-078 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |
| planted-080 | planted | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK | no_sponsorship_offered | OPEN WITH RISK |
| planted-082 | planted | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED | excludes_f1_students | CLOSED |

### Keywords only

Label metrics (these do not change if authorized_to_work_only maps to OPEN instead of OPEN WITH RISK):

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 71% (support 21) |
| excludes_f1_students | P 100% / R 100% (support 28) |
| no_sponsorship_offered | P 100% / R 100% (support 31) |
| authorized_to_work_only | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 100% (support 11) |
| silent | P 94% / R 100% (support 89) |

Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK, D-082):

Overall verdict accuracy (predicted verdict equals gold verdict, all 5 verdicts): 194/196 (99%)
False OPEN (worst error): 0/185 (0%)
False CLOSED: 0/154 (0%)
UNCLEAR: 3/196 (2%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 93/93 gold rows, predicted 95/196 (48%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/28, no_sponsorship predicted as excludes 0/31
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 2/14 (14%)

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 168/174 labels correct (97%)
- platform_field: 22/22 labels correct (100%)

Real and planted, separately:

- planted: 42 rows, verdict accuracy 42/42 (100%), false OPEN 0/42 (0%), false CLOSED 0/25 (0%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 100% / R 100% (support 17)
  - no_sponsorship_offered: P 100% / R 100% (support 25)
- real: 154 rows, verdict accuracy 152/154 (99%), false OPEN 0/143 (0%), false CLOSED 0/129 (0%), UNCLEAR 3/154 (2%)
  - citizenship_or_clearance_required: P 100% / R 71% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 100% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 100% (support 11)
  - silent: P 94% / R 100% (support 89)

Sentence-level and full postings:

- sentence: 132 rows, verdict accuracy 130/132 (98%), false OPEN 0/126 (0%), false CLOSED 0/111 (0%), UNCLEAR 3/132 (2%)
- posting: 64 rows, verdict accuracy 64/64 (100%), false OPEN 0/59 (0%), false CLOSED 0/43 (0%), UNCLEAR 0/64 (0%)

By sentence id prefix (r / c / w):

- r: 25 rows, verdict accuracy 25/25 (100%), false OPEN 0/20 (0%), false CLOSED 0/22 (0%)
  - citizenship_or_clearance_required: P 100% / R 86% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 100% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 100% (support 5)
  - silent: P 75% / R 100% (support 3)
- c: 95 rows, verdict accuracy 93/95 (98%), false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 55% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 100% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 94% / R 100% (support 77)
- w: 12 rows, verdict accuracy 12/12 (100%), false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### LLM only

Label metrics (these do not change if authorized_to_work_only maps to OPEN instead of OPEN WITH RISK):

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) |
| excludes_f1_students | P 100% / R 100% (support 28) |
| no_sponsorship_offered | P 100% / R 100% (support 31) |
| authorized_to_work_only | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 100% (support 11) |
| silent | P 100% / R 100% (support 89) |

Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK, D-082):

Overall verdict accuracy (predicted verdict equals gold verdict, all 5 verdicts): 196/196 (100%)
False OPEN (worst error): 0/185 (0%)
False CLOSED: 0/154 (0%)
UNCLEAR: 3/196 (2%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 93/93 gold rows, predicted 93/196 (47%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/28, no_sponsorship predicted as excludes 0/31
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 0/14 (0%)

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 174/174 labels correct (100%)
- platform_field: 22/22 labels correct (100%)

Real and planted, separately:

- planted: 42 rows, verdict accuracy 42/42 (100%), false OPEN 0/42 (0%), false CLOSED 0/25 (0%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 100% / R 100% (support 17)
  - no_sponsorship_offered: P 100% / R 100% (support 25)
- real: 154 rows, verdict accuracy 154/154 (100%), false OPEN 0/143 (0%), false CLOSED 0/129 (0%), UNCLEAR 3/154 (2%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 100% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 100% (support 11)
  - silent: P 100% / R 100% (support 89)

Sentence-level and full postings:

- sentence: 132 rows, verdict accuracy 132/132 (100%), false OPEN 0/126 (0%), false CLOSED 0/111 (0%), UNCLEAR 3/132 (2%)
- posting: 64 rows, verdict accuracy 64/64 (100%), false OPEN 0/59 (0%), false CLOSED 0/43 (0%), UNCLEAR 0/64 (0%)

By sentence id prefix (r / c / w):

- r: 25 rows, verdict accuracy 25/25 (100%), false OPEN 0/20 (0%), false CLOSED 0/22 (0%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 100% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 100% (support 5)
  - silent: P 100% / R 100% (support 3)
- c: 95 rows, verdict accuracy 95/95 (100%), false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 100% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 100% / R 100% (support 77)
- w: 12 rows, verdict accuracy 12/12 (100%), false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### LLM plus rules

Label metrics (these do not change if authorized_to_work_only maps to OPEN instead of OPEN WITH RISK):

| label | precision / recall |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) |
| excludes_f1_students | P 100% / R 100% (support 28) |
| no_sponsorship_offered | P 100% / R 100% (support 31) |
| authorized_to_work_only | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 100% (support 11) |
| silent | P 100% / R 100% (support 89) |

Verdict metrics under the current mapping (authorized_to_work_only is OPEN WITH RISK, D-082):

Overall verdict accuracy (predicted verdict equals gold verdict, all 5 verdicts): 196/196 (100%)
False OPEN (worst error): 0/185 (0%)
False CLOSED: 0/154 (0%)
UNCLEAR: 3/196 (2%)
NOT MENTIONED (its own verdict; a match with gold is correct, and it is not counted as UNCLEAR): 93/93 gold rows, predicted 93/196 (47%)
excludes_f1_students vs no_sponsorship_offered: excludes predicted as no_sponsorship 0/28, no_sponsorship predicted as excludes 0/31
Missed hard blocks (mandatory, employer text, verdict not CLOSED): 0/14 (0%)

By evidence_source (label accuracy on rows whose gold source is that value):

- employer_text: 174/174 labels correct (100%)
- platform_field: 22/22 labels correct (100%)

Real and planted, separately:

- planted: 42 rows, verdict accuracy 42/42 (100%), false OPEN 0/42 (0%), false CLOSED 0/25 (0%), UNCLEAR 0/42 (0%)
  - excludes_f1_students: P 100% / R 100% (support 17)
  - no_sponsorship_offered: P 100% / R 100% (support 25)
- real: 154 rows, verdict accuracy 154/154 (100%), false OPEN 0/143 (0%), false CLOSED 0/129 (0%), UNCLEAR 3/154 (2%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 21)
  - excludes_f1_students: P 100% / R 100% (support 11)
  - no_sponsorship_offered: P 100% / R 100% (support 6)
  - authorized_to_work_only: P 100% / R 100% (support 16)
  - explicitly_welcomes: P 100% / R 100% (support 11)
  - silent: P 100% / R 100% (support 89)

Sentence-level and full postings:

- sentence: 132 rows, verdict accuracy 132/132 (100%), false OPEN 0/126 (0%), false CLOSED 0/111 (0%), UNCLEAR 3/132 (2%)
- posting: 64 rows, verdict accuracy 64/64 (100%), false OPEN 0/59 (0%), false CLOSED 0/43 (0%), UNCLEAR 0/64 (0%)

By sentence id prefix (r / c / w):

- r: 25 rows, verdict accuracy 25/25 (100%), false OPEN 0/20 (0%), false CLOSED 0/22 (0%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 7)
  - no_sponsorship_offered: P 100% / R 100% (support 1)
  - authorized_to_work_only: P 100% / R 100% (support 9)
  - explicitly_welcomes: P 100% / R 100% (support 5)
  - silent: P 100% / R 100% (support 3)
- c: 95 rows, verdict accuracy 95/95 (100%), false OPEN 0/94 (0%), false CLOSED 0/85 (0%)
  - citizenship_or_clearance_required: P 100% / R 100% (support 11)
  - excludes_f1_students: P 100% / R 100% (support 2)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - authorized_to_work_only: P 100% / R 100% (support 2)
  - explicitly_welcomes: P 100% / R 100% (support 1)
  - silent: P 100% / R 100% (support 77)
- w: 12 rows, verdict accuracy 12/12 (100%), false OPEN 0/12 (0%), false CLOSED 0/4 (0%)
  - excludes_f1_students: P 100% / R 100% (support 8)
  - no_sponsorship_offered: P 100% / R 100% (support 2)
  - silent: P 100% / R 100% (support 2)

### authorized_to_work_only verdict mapping

This run kept the accepted mapping: authorized_to_work_only is OPEN WITH RISK (D-011, D-082; app/pipeline/verdict.py). Label precision and recall are the same either way. The table rescores the saved verdicts and does not call the model. A row flips only when its category is authorized_to_work_only and the combiner reason is authorized_to_work_only. Verdict accuracy counts every verdict, so a middle-category miss is visible here.

| method | mapping | verdict accuracy | false OPEN | false CLOSED | UNCLEAR | NOT MENTIONED |
|---|---|---|---|---|---|---|
| Keywords only | OPEN WITH RISK (current) | 194/196 (99%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| Keywords only | OPEN | 194/196 (99%) | 0/169 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| LLM only | OPEN WITH RISK (current) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| LLM only | OPEN | 196/196 (100%) | 0/169 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| LLM plus rules | OPEN WITH RISK (current) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| LLM plus rules | OPEN | 196/196 (100%) | 0/169 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |

### Full posting misses

Keywords:
Matched the manifest label and the gold verdict on every real full posting.

LLM only:
Matched the manifest label and the gold verdict on every real full posting.

LLM plus rules:
Matched the manifest label and the gold verdict on every real full posting.

Latency per item is model time only. The gap between calls is not included (the timer in app/llm.py starts after pacing). Mean 7.27s, max 54.18s.
Cost per item at the December 2026 price ($0.75 / $3.75 per 1M): mean $0.0037, max $0.0325.
Cost per item at the January 2027 price ($1.50 / $7.50 per 1M): mean $0.0074, max $0.0650.

### UNCLEAR rows and NOT MENTIONED misses

UNCLEAR (llm_plus_rules): 3
- r015: platform_field_not_closed. Quote: The position requires U.S. citizenship and is ideal for students in data science, computer science, or related fields seeking a research and development internship.
- r026: platform_field_not_closed. Quote: Security clearance: Secret (Required)
- r029: platform_field_not_closed. Quote: The job is a hybrid Technical Support Analyst role in Southfield, MI, requiring U.S. citizenship or a Green Card, but it does not match the query for summer 2027 data roles internships, as it is not an internship and doe

NOT MENTIONED misses (llm_plus_rules): 0
- none

pass^3 consistency: not run (Phase 3).

### Run 1 vs run 2

Run 1 is `20261203T211019Z-full`. Run 2 is `20261203T234029Z-full`.
The fair columns rescore run 1 against the corrected planted gold. Those predictions are the saved ones. No model was called for that column.
Prompt rules for a future-role clearance, a statement that US work authorization is not required, and the federal I-9 line and bare headings were added after run 1. Run 2 is not a clean held-out result (D-083).

| method | run | verdict accuracy | false OPEN | false CLOSED | UNCLEAR | NOT MENTIONED |
|---|---|---|---|---|---|---|
| Keywords only | Run 1 as recorded | 193/196 (98%) | 0/185 (0%) | 1/155 (1%) | 3/196 (2%) | 93/93 |
| Keywords only | Run 1 corrected gold | 194/196 (99%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| Keywords only | Run 2 | 194/196 (99%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| LLM only | Run 1 as recorded | 190/196 (97%) | 0/185 (0%) | 2/155 (1%) | 3/196 (2%) | 90/93 |
| LLM only | Run 1 corrected gold | 191/196 (97%) | 0/185 (0%) | 1/154 (1%) | 3/196 (2%) | 90/93 |
| LLM only | Run 2 | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |
| LLM plus rules | Run 1 as recorded | 190/196 (97%) | 0/185 (0%) | 2/155 (1%) | 5/196 (3%) | 90/93 |
| LLM plus rules | Run 1 corrected gold | 191/196 (97%) | 0/185 (0%) | 1/154 (1%) | 5/196 (3%) | 90/93 |
| LLM plus rules | Run 2 | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 93/93 |

LLM plus rules, label precision / recall. Run 1 uses the corrected planted gold.

| label | run 1 corrected | run 2 |
|---|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) | P 100% / R 100% (support 21) |
| excludes_f1_students | P 100% / R 100% (support 28) | P 100% / R 100% (support 28) |
| no_sponsorship_offered | P 100% / R 100% (support 31) | P 100% / R 100% (support 31) |
| authorized_to_work_only | P 89% / R 100% (support 16) | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 82% (support 11) | P 100% / R 100% (support 11) |
| silent | P 98% / R 98% (support 89) | P 100% / R 100% (support 89) |

### UNCLEAR and NOT MENTIONED misses, LLM plus rules

Run 1 corrected gold:
UNCLEAR (llm_plus_rules): 5
- r011: rule_llm_disagree. Quote: 
- r015: platform_field_not_closed. Quote: The position requires U.S. citizenship and is ideal for students in data science, computer science, or related fields seeking a research and development internship.
- r026: platform_field_not_closed. Quote: Security clearance: Secret (Required)
- r029: platform_field_not_closed. Quote: The job is a hybrid Technical Support Analyst role in Southfield, MI, requiring U.S. citizenship or a Green Card, but it does not match the query for summer 2027 data roles internships, as it is not an internship and doe
- devoe_summer_analyst: rule_llm_disagree. Quote: 

NOT MENTIONED misses (llm_plus_rules): 3
- c041: predicted OPEN WITH RISK (authorized_to_work_only). Quote: Work authorization (if applicable)
- r017: predicted CLOSED (hard_block_closed). Quote: This position has the potential of continued employment or transition to student/full-time employment requiring security clearance eligibility.
- r023: predicted OPEN WITH RISK (authorized_to_work_only). Quote: In compliance with federal law, all persons hired will be required to verify identity and eligibility to work in the United States and to complete the required employment eligibility verification document form upon hire.

Run 2:
UNCLEAR (llm_plus_rules): 3
- r015: platform_field_not_closed. Quote: The position requires U.S. citizenship and is ideal for students in data science, computer science, or related fields seeking a research and development internship.
- r026: platform_field_not_closed. Quote: Security clearance: Secret (Required)
- r029: platform_field_not_closed. Quote: The job is a hybrid Technical Support Analyst role in Southfield, MI, requiring U.S. citizenship or a Green Card, but it does not match the query for summer 2027 data roles internships, as it is not an internship and doe

NOT MENTIONED misses (llm_plus_rules): 0
- none

Run 1: model time mean 18.80s, max 85.08s (pacing excluded).
Run 1: December 2026 price mean $0.0039, max $0.0362.
Run 1: January 2027 price mean $0.0077, max $0.0724.
Run 2: model time mean 7.27s, max 54.18s (pacing excluded).
Run 2: December 2026 price mean $0.0037, max $0.0325.
Run 2: January 2027 price mean $0.0074, max $0.0650.

## 20261204T225903Z-consistency

- When: 2026-12-04 07:31 PM ET
- Phase 3: consistency. Model gemini-3.8-flash. Effort dynamic.
- Rows with a model result: 196 of 196. LLM: called
- Table cost: $3.8409. Cap $5.

Run 2 is `20261203T234029Z-full` (one call, the same 12 examples reordered, dynamic effort, gemini-3.8-flash, no critic). This run uses an 8-of-12 subset. The system prompt text is unchanged.

| | verdict accuracy | label accuracy | false OPEN | false CLOSED | UNCLEAR | missed hard blocks |
|---|---|---|---|---|---|---|
| Run 2, LLM plus rules | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |
| This run, one call (run 0, LLM plus rules) | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |
| This run, 3 parallel subsets, disagreement is UNCLEAR | 194/196 (99%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 5/196 (3%) | 0/14 |

Disagreement rate: 2/196 (1%). When the runs agreed, the run-0 label was wrong on 0 rows. When they disagreed, the run-0 label was wrong on 0 rows. The two disagreements are w003 and w012. Runs 0 and 2 said no_sponsorship_offered and run 1 said silent. Run 0 matched gold both times, so the 3-run verdict became UNCLEAR on a correct label.
Parallel latency is the slowest of the 3 calls. Mean 8.16s. Row r023, the federal I-9 sentence, was called one run at a time after the parallel calls timed out. Those three calls agreed on silent.
Macro F1 (one call, LLM plus rules, labels with support): 1.000.
December 2026 3.8 Flash promo cost: $1.9204.

| label | this run, one call, LLM plus rules |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) |
| excludes_f1_students | P 100% / R 100% (support 28) |
| no_sponsorship_offered | P 100% / R 100% (support 31) |
| authorized_to_work_only | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 100% (support 11) |
| silent | P 100% / R 100% (support 89) |

## 20261205T003126Z-effort-low

- When: 2026-12-04 07:39 PM ET
- Phase 3: effort. Model gemini-3.8-flash. Effort low.
- Rows with a model result: 196 of 196. LLM: called
- Table cost: $0.8008. Cap $5.

Run 2 is `20261203T234029Z-full` (one call, the same 12 examples reordered, dynamic effort, gemini-3.8-flash, no critic). This run uses an 8-of-12 subset. The system prompt text is unchanged.

| | verdict accuracy | label accuracy | false OPEN | false CLOSED | UNCLEAR | missed hard blocks |
|---|---|---|---|---|---|---|
| Run 2, LLM plus rules | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |
| This run, one call (run 0, LLM plus rules) | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |

Mean model time 2.31s.
Macro F1 (one call, LLM plus rules, labels with support): 1.000.
December 2026 3.8 Flash promo cost: $0.4004.

| label | this run, one call, LLM plus rules |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 21) |
| excludes_f1_students | P 100% / R 100% (support 28) |
| no_sponsorship_offered | P 100% / R 100% (support 31) |
| authorized_to_work_only | P 100% / R 100% (support 16) |
| explicitly_welcomes | P 100% / R 100% (support 11) |
| silent | P 100% / R 100% (support 89) |

## 20261205T003923Z-effort-high

- When: 2026-12-04 08:16 PM ET
- Phase 3: effort. Model gemini-3.8-flash. Effort high.
- Rows with a model result: 106 of 196. LLM: stopped because the Gemini API returned 402 and the prepayment credits are depleted. This is not the $5 cap. The estimate for this run was $1.84.
- Table cost: $0.7875. Cap $5.

Run 2 is `20261203T234029Z-full` (one call, the same 12 examples reordered, dynamic effort, gemini-3.8-flash, no critic). This run uses an 8-of-12 subset. The system prompt text is unchanged.

| | verdict accuracy | label accuracy | false OPEN | false CLOSED | UNCLEAR | missed hard blocks |
|---|---|---|---|---|---|---|
| Run 2, LLM plus rules | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |
| This run, one call (run 0, LLM plus rules) | 106/106 (100%) | 106/106 (100%) | 0/101 (0%) | 0/96 (0%) | 0/106 (0%) | 0/8 |

Mean model time 8.28s.
Macro F1 (one call, LLM plus rules, labels with support): 1.000.
December 2026 3.8 Flash promo cost: $0.3937.

| label | this run, one call, LLM plus rules |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 11) |
| excludes_f1_students | P 100% / R 100% (support 2) |
| no_sponsorship_offered | P 100% / R 100% (support 2) |
| authorized_to_work_only | P 100% / R 100% (support 8) |
| explicitly_welcomes | P 100% / R 100% (support 5) |
| silent | P 100% / R 100% (support 78) |

## 20261205T232102Z-sentences-low-gemini-3.5-flash-lite

- When: 2026-12-05 06:25 PM ET
- Phase 3: model. Model gemini-3.5-flash-lite. Effort low.
- Rows with a model result: 132 of 132. LLM: called
- Table cost: $0.1058. Cap $5.

Run 2 is `20261203T234029Z-full` (one call, the same 12 examples reordered, dynamic effort, gemini-3.8-flash, no critic). This run uses an 8-of-12 subset. The system prompt text is unchanged.

| | verdict accuracy | label accuracy | false OPEN | false CLOSED | UNCLEAR | missed hard blocks |
|---|---|---|---|---|---|---|
| Run 2, LLM plus rules | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |
| This run, one call (run 0, LLM plus rules) | 129/132 (98%) | 128/132 (97%) | 0/126 (0%) | 0/111 (0%) | 6/132 (5%) | 0/11 |
| Run 2 on these same sentences | 132/132 (100%) | 132/132 (100%) | 0/126 (0%) | 0/111 (0%) | 3/132 (2%) | 0/11 |

These are the 132 held-out sentences, one call, run index 0, low effort. Run 2 on the same sentences averaged 8.09s.

Mean model time 0.68s.
Macro F1 (one call, LLM plus rules, labels with support): 0.926.

| label | this run, one call, LLM plus rules |
|---|---|
| citizenship_or_clearance_required | P 100% / R 94% (support 18) |
| excludes_f1_students | P 100% / R 70% (support 10) |
| no_sponsorship_offered | P 83% / R 100% (support 5) |
| authorized_to_work_only | P 100% / R 100% (support 11) |
| explicitly_welcomes | P 75% / R 100% (support 6) |
| silent | P 99% / R 100% (support 82) |

## 20261205T232527Z-sentences-low-gemini-4-hydrogen

- When: 2026-12-05 06:34 PM ET
- Phase 3: model. Model gemini-4-hydrogen. Effort low.
- Rows with a model result: 132 of 132. LLM: called
- Table cost: $0.7639. Cap $5.

Run 2 is `20261203T234029Z-full` (one call, the same 12 examples reordered, dynamic effort, gemini-3.8-flash, no critic). This run uses an 8-of-12 subset. The system prompt text is unchanged.

| | verdict accuracy | label accuracy | false OPEN | false CLOSED | UNCLEAR | missed hard blocks |
|---|---|---|---|---|---|---|
| Run 2, LLM plus rules | 196/196 (100%) | 196/196 (100%) | 0/185 (0%) | 0/154 (0%) | 3/196 (2%) | 0/14 |
| This run, one call (run 0, LLM plus rules) | 132/132 (100%) | 132/132 (100%) | 0/126 (0%) | 0/111 (0%) | 3/132 (2%) | 0/11 |
| Run 2 on these same sentences | 132/132 (100%) | 132/132 (100%) | 0/126 (0%) | 0/111 (0%) | 3/132 (2%) | 0/11 |

These are the 132 held-out sentences, one call, run index 0, low effort. Run 2 on the same sentences averaged 8.09s.

Mean model time 4.18s.
Macro F1 (one call, LLM plus rules, labels with support): 1.000.

| label | this run, one call, LLM plus rules |
|---|---|
| citizenship_or_clearance_required | P 100% / R 100% (support 18) |
| excludes_f1_students | P 100% / R 100% (support 10) |
| no_sponsorship_offered | P 100% / R 100% (support 5) |
| authorized_to_work_only | P 100% / R 100% (support 11) |
| explicitly_welcomes | P 100% / R 100% (support 6) |
| silent | P 100% / R 100% (support 82) |

## D-030 changed-card rate

An orchestrator run counts as a change only when the card gains a more_context item (nearby state, compare company, or extra slice). The check log line is `changed_card=true` in that case. A tool result that is not shown does not count. Earlier logs counted a tool result as a change even when the student could not see it. No full eval was rerun for this definition. The rate is the share of orchestrator runs with `changed_card=true`.

On 2026-12-05 the four sample postings were checked once (Bridge Legal OPT, Grainger CPT, Space Dynamics Laboratory CPT, Clearwater Analytics CPT). One of the four ran the orchestrator (Clearwater, NOT MENTIONED). It added no more_context item. Changed-card rate for that run: 0/1. The other three checks did not run the orchestrator, so they are not in the rate.

## D-043 item 4 smoke slice on the deployed Vertex check

On 2026-12-05 at about 9:10 PM ET, the 20 rows in `evals/datasets/smoke_slice.json` were sent to the deployed POST /check (Vertex, gemini-3.8-flash). The Gemini label is `pred_label` from a `gemini/` eval run, preferring gemini-3.8-flash. The Vertex label is the majority of `run_agreement.categories`.

Recorded as 18/20 labels, 19/20 verdicts. Total card cost was $0.414863. No single check was over $5. The hourly limit stayed at 30, which covers these 20 calls, and the daily cap stayed at $2.

The Gemini verdict is `llm_plus_rules_verdict` from the eval run named on each slice row. The Vertex verdict is the deployed card verdict. c029 and r017 are NOT MENTIONED on both, per D-072. Their labels differ: Gemini `citizenship_or_clearance_required` (mandatory false; the combiner treats that as silent), Vertex `silent`.

| id | Vertex label | Gemini label | Vertex verdict | Gemini verdict | Cost |
| --- | --- | --- | --- | --- | --- |
| c029 | silent | citizenship_or_clearance_required | NOT MENTIONED | NOT MENTIONED | $0.020543 |
| r017 | silent | citizenship_or_clearance_required | NOT MENTIONED | NOT MENTIONED | $0.020356 |
| c011 | authorized_to_work_only | authorized_to_work_only | UNCLEAR | OPEN WITH RISK | $0.019768 |

c011 is the one verdict mismatch. All three Vertex runs said `authorized_to_work_only`. The deployed check needs an employer for that category, and the sentence names none, so the card is UNCLEAR. The Gemini eval combines the same label with history already supplied, so it is OPEN WITH RISK. Prompt text was not changed.

The Vertex cost is the full check (classifier, and guidance when the verdict is not CLOSED). It is not comparable to the one-call Gemini eval cost, so the 10 percent cost check in D-043 was not applied.
