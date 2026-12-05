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
