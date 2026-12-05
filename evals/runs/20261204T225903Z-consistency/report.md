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
