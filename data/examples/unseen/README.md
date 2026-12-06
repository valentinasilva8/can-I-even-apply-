# Unseen postings

Drop 15 to 20 new postings here when you want a test that was not part of the Phase 2 set. This folder is separate from `data/examples/postings/` and from `evals/results.md`.

Each posting is one `.txt` file. `MANIFEST.csv` uses the same columns as `data/examples/postings/MANIFEST.csv`:

`file,company,role_title,role_type,source_url,posting_label,mandatory,deciding_evidence_source,notes`

`posting_label` is one of the six labels. `mandatory` is `yes` or `no` on a citizenship or clearance label, and `na` otherwise. `role_type` is `internship` or `full_time`.

From the repo root:

```
python -m evals.run_unseen
```

That runs keywords only, LLM only, and LLM plus rules. The report is `evals/unseen_results.md`. Each run also writes `evals/runs/unseen/<timestamp>-unseen/report.md` and `rows.jsonl` (gold versus each method, no posting text). The metrics match the Phase 2 report, including overall verdict accuracy.

If this folder has no `.txt` files and no manifest, the command stops and does not call the model. A manifest with no postings, or postings with no manifest, also stops.

To check the wiring without a model call:

```
python -m evals.run_unseen --keywords-only
```
