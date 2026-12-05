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
