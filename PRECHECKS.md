# Phase 0 pre-checks

Run on Wednesday, Dec 2, 2026 (America/New_York). All web sources were read live on that date. No API key was used. Helper scripts are in `scripts/`, raw outputs in `results/`.

| Check | Result | One-line answer |
|---|---|---|
| (a) LCA columns FY2023 to FY2025 vs FY2026 | GO, with 3 fixes | All key columns exist in all 16 files. FY2023 has no `EMPLOYER_FEIN`, FY2025 Q1 spells `H-1B_DEPENDENT` with a hyphen, and the FY2023 Q2 file is cumulative (repeats all of Q1). A deduplicated 4-year DB is about 2.07M rows and 0.65 to 1.0 GB. |
| (b) H-1B $100,000 payment | Not collected today; never applied to an approved F-1 to H-1B change of status | Extended to Sep 21, 2027 by proclamation, but two federal courts set aside the agency policies that collect it. A separate proposed $103,265 fee would hit cap-subject petitions (including F-1 students) if finalized. |
| (c) Gemini model and cost | `gemini/gemini-3.8-flash` on the Gemini API paid tier through LiteLLM | About $0.03 to $0.09 per posting at December 2026 prices, $0.07 to $0.18 from Jan 1, 2027 (price doubles). Thinking tokens dominate and are not yet measured. |
| (d) Shipping the DB to Cloud Run | Bake into the image, but fetch it from Cloud Storage during the Cloud Build step | Image size does not use instance memory; downloading at startup would. The DB is too big for GitHub (100 MiB hard limit). |
| (e) config.yaml from Secret Manager | Works as a file mount | `--update-secrets=/secrets/config.yaml=SECRET:VERSION`, service account needs Secret Accessor, mount in an empty directory. |
| (f) Vertex route (added after Valentina's review) | Yes from the docs: dev and evals on the Gemini API key, production on Vertex `global` with the Cloud Run service account (D-037, PROPOSED) | All four models are on Vertex `global`, `us`, `eu` at the same prices as the Gemini API on `global` (10% more on `us`/`eu`). LiteLLM's `vertex_ai/` route maps `reasoning_effort` and returns thought summaries the same way. Not tested live: no GCP credentials here. |

---

## (a) LCA columns, renames, harmonization, DB size

### What was done

1. Read the live DOL OFLC performance page (https://www.dol.gov/agencies/eta/foreign-labor/performance) with browser-like headers. It lists all 12 FY2023 to FY2025 quarterly files plus FY2026. Older years live under a different path than FY2026:
   - FY2023 to FY2025: `https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/LCA_Disclosure_Data_FY{YYYY}_Q{N}.xlsx`
   - FY2026: `https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q{N}.xlsx`
2. Downloaded all 16 files (FY2023 to FY2026) plus the four record layout PDFs with `scripts/download_lca.sh`. Every request returned HTTP 200 in under 3 seconds. Total 1.53 GB of Excel.
3. Compared headers to FY2026 Q4 (`scripts/precheck_lca_headers.py`, output `results/precheck_lca_headers.json`).
4. Profiled values of key columns in every file and trial-loaded all certified rows into SQLite (`scripts/precheck_lca_trial_load.py`, output `results/precheck_lca_values.json`).
5. Built a deduplicated, slimmer DB to measure the realistic size (`scripts/precheck_lca_slim.py`, output `results/precheck_lca_slim.json`).

### Header differences vs FY2026 (98 columns)

| Files | Columns | Missing vs FY2026 | Spelled differently | Order |
|---|---|---|---|---|
| FY2023 Q1 to Q4 | 96 | `EMPLOYER_FEIN`, `LAWFIRM_BUSINESS_FEIN` | none | different |
| FY2024 Q1 to Q4 | 97 | `LAWFIRM_BUSINESS_FEIN` | none | different |
| FY2025 Q1 | 97 | `LAWFIRM_BUSINESS_FEIN` | `H-1B_DEPENDENT` (hyphen) instead of `H_1B_DEPENDENT` | different |
| FY2025 Q2 to FY2026 Q4 | 98 | none | none | same |

All key columns named in the spec are present in every file with the same name: `EMPLOYER_NAME`, `SOC_CODE`, `SOC_TITLE`, `PW_WAGE_LEVEL`, `NEW_EMPLOYMENT`, `WORKSITE_STATE`, `CASE_STATUS`, plus `VISA_CLASS`, `DECISION_DATE`, `JOB_TITLE`, `TOTAL_WORKER_POSITIONS`, `WAGE_RATE_OF_PAY_FROM`, `WAGE_UNIT_OF_PAY`. The only key column missing anywhere is `EMPLOYER_FEIN` in FY2023.

### Value domains (same in every year)

- `CASE_STATUS`: Certified, Certified - Withdrawn, Withdrawn, Denied.
- `PW_WAGE_LEVEL`: I, II, III, IV, plus empty (5% to 11% of rows per file) and "N/A" (under 1%). Empty and N/A are not Level I.
- `VISA_CLASS`: H-1B, E-3 Australian, H-1B1 Chile, H-1B1 Singapore. H-1B is about 97.5% of certified rows.
- `WAGE_UNIT_OF_PAY`: Year, Hour, Month, Week, Bi-Weekly (the feasibility annualization table covers all five).
- `NEW_EMPLOYMENT`: numeric in every file.
- `WORKSITE_STATE`: two-letter codes (one empty row in FY2023 Q3).
- `SOC_CODE`: about 99% look like `15-2051.00`; about 1% drop the suffix (`15-2051`); a handful (under 10 per file) are malformed.
- `DECISION_DATE`: each file covers its own quarter, except FY2023 Q2 (see below).

### Two surprises

1. **The FY2023 Q2 file is cumulative.** It holds decisions from Oct 1, 2022 to Mar 31, 2023, so every one of the 98,735 FY2023 Q1 cases appears again in it. Every other quarterly file holds only its own quarter (matching the feasibility finding for FY2026). Loading all files naively counts 87,287 certified FY2023 cases twice and inflates FY2023 by about 17%. That would make every company's trend look like it fell after 2023.
2. **The same case number can appear in a later fiscal year's file.** Across all statuses there are 51,677 such repeats outside the FY2023 Q1/Q2 overlap (for example, a case certified in FY2025 that shows up again in FY2026 with a new status such as Certified - Withdrawn). Among certified-only rows only 10 cross-year repeats remain, so the effect on certified counts is small, but the rule must be explicit.

### Harmonization plan (for Phase 1)

1. Map headers by name, never by position (column order changes between years).
2. Rename map: `H-1B_DEPENDENT` to `H_1B_DEPENDENT`. Keep the map in one place so a future rename is a one-line change.
3. Missing columns become NULL: `EMPLOYER_FEIN` for FY2023. Company-family linking by FEIN can then only use FY2024 onward; FY2023 rows join a family through the normalized name of an entity that was linked in later years.
4. Load every status first, then deduplicate by `CASE_NUMBER`, keeping the row from the latest file (latest status wins), then keep `Certified` only. This removes the FY2023 Q1/Q2 double count and respects later withdrawals.
5. Derive `fiscal_year` from `DECISION_DATE` (Oct 1 starts the next FY). In the trial this matched the file label in 100% of deduplicated rows, so either works, but the date is the safer source.
6. Add `soc6` = first 7 characters of `SOC_CODE` (for example `15-2051`) for role-family matching, so codes with and without the `.00` suffix group together.
7. Treat empty and "N/A" `PW_WAGE_LEVEL` as unknown, not as Level I. The card should say "entry-level wage tier (Level I)".
8. Add a Phase 1 test that fails if any fiscal year has duplicate case numbers or if a quarter's decision dates fall outside its quarter (after dedup).

### Counts after deduplication (certified only)

| Fiscal year | Certified LCAs | Level I | New employment > 0 | H-1B only |
|---|---|---|---|---|
| FY2023 | 500,972 | 78,505 | 175,409 | 488,388 |
| FY2024 | 514,896 | 90,590 | 184,185 | 502,374 |
| FY2025 | 552,026 | 104,036 | 183,641 | 539,434 |
| FY2026 | 505,314 | 83,009 | 155,462 | 492,941 |
| Total | 2,073,208 | | | |

FY2026 matches the feasibility load exactly (505,314). Distinct normalized employer names across 4 years: 127,068 (60,770 in FY2026 alone).

### Expected size of the 4-year DB

| Variant | Size | Notes |
|---|---|---|
| Same 32 columns as feasibility, no dedup, with feasibility indexes | 1.04 GB (1,039,138,816 bytes) | Not recommended (double counts FY2023 Q1). 772 MB before indexes. Load took 212 s. |
| Deduplicated, 21 columns the features need, 4 indexes plus `employers` table | 655 MB (655,368,192 bytes) | Recommended target. 499 MB before indexes. FEIN and other unused columns dropped. |
| Same, gzip level 1 | 172 MB | Only relevant for storage or transfer, not for running. |

The slim column list is in `scripts/precheck_lca_slim.py`. Phase 1 can trim more (for example, a separate small `employers` and `families` table), but around 0.6 to 0.7 GB is a realistic plan.

---

## (b) H-1B $100,000 payment: current status and F-1 to H-1B change of status

**Short answer for the product (as of Dec 2, 2026):**

- The payment requirement still exists on paper (extended to Sep 21, 2027) but is **not being collected**, because federal courts set aside the agency policies that implement it. DHS says it will collect again if the orders are lifted. Appeals are pending, so this can change quickly.
- **An F-1 (OPT or STEM OPT) student whose H-1B change of status is approved inside the US was never subject to the payment**, even under USCIS's own guidance. It applied when the change of status was denied or the person left the US before a decision, and to consular processing for people outside the US.
- **Watch item that matters more for students:** DHS has proposed a separate **$103,265 fee on every cap-subject H-1B petition** (including the US master's cap). Unlike the proclamation, this would apply to the usual F-1 to H-1B cap petition from a private employer. It is only proposed; no final rule as of the sources below.

### Timeline with sources

| Date | Event | Source (read Dec 2, 2026) |
|---|---|---|
| Sep 19, 2025 | Proclamation 10973, "Restriction on Entry of Certain Nonimmigrant Workers": $100,000 payment for new H-1B petitions filed after 12:01 a.m. EDT Sep 21, 2025. | USCIS H-1B FAQ, https://www.uscis.gov/newsroom/alerts/h-1b-faq (last updated 07/28/2026) |
| Oct 2025 onward | USCIS guidance: payment applies to petitions for beneficiaries outside the US without a valid H-1B visa; does **not** apply to "a petition ... requesting an amendment, change of status, or extension of stay for an alien inside the United States where the alien is granted such amendment, change, or extension." Applies if the change of status is denied or the person departs before adjudication. | USCIS, H-1B Specialty Occupations, https://www.uscis.gov/working-in-the-united-states/h-1b-specialty-occupations (last reviewed 09/21/2026) |
| Jun 8, 2026 | D. Mass. vacates the USCIS guidance implementing the payment (State of California v. Mullin, 1:25-cv-13829). | Alert on both USCIS pages above; also USCIS Fee Schedule page, https://www.uscis.gov/g-1055 |
| Jul 24, 2026 | First Circuit denies the government's motion to stay. DHS "will comply with the court's order while DHS considers next steps. If this order is later lifted, DHS still plans to collect the payment." | Same USCIS alert |
| Aug 25, 2026 | DHS proposed rule: $103,265 fee for all H-1B cap-subject petitions, including the advanced degree exemption; cap-exempt employers (universities, nonprofit research) not covered. Comments closed Sep 24, 2026. | Federal Register 2026-17324, 91 FR 54817, https://www.federalregister.gov/documents/2026/08/25/2026-17324/fee-for-certain-h-1b-petitions |
| Sep 18, 2026 | Proclamation 11069 extends the restriction for 12 months, to 12:00 a.m. EDT Sep 21, 2027. | White House, https://www.whitehouse.gov/presidential-actions/2026/09/restriction-on-entry-of-certain-nonimmigrant-workers-faad/ ; Federal Register 2026-19554, https://www.federalregister.gov/documents/2026/09/23/2026-19554/restriction-on-entry-of-certain-nonimmigrant-workers |
| Sep 30, 2026 | N.D. Cal. (Global Nurse Force v. Trump, 4:25-cv-08454-HSG) vacates and remands the USCIS and State Department policies implementing the payment under both proclamations and bars implementation until notice-and-comment rulemaking and a Regulatory Flexibility Act analysis are done. The proclamations themselves are not enjoined. | Court order PDF, https://iptp-production.s3.amazonaws.com/media/documents/2026.09.30_Preliminary_Injunction_-_Global_Nurse_Force_v._Trump.pdf ; Civil Rights Litigation Clearinghouse, https://clearinghouse.net/case/47032/ |
| Oct 9 to Nov 16, 2026 | Government appeals (9th Cir. No. 26-6667). Opening brief Nov 6; answering brief due Dec 18, 2026; expedited, calendared for March 2027 argument in San Francisco. | CourtListener docket (updated Dec 2, 2026), https://www.courtlistener.com/docket/74966923/global-nurse-force-et-al-v-trump-et-al/ |
| Oct 20, 2026 | University tracker: "$100,000 H-1B Fee: Not Currently Required ... Status: Currently Blocked"; $103,265 fee "Status: Proposed". | Yale OISS, https://oiss.yale.edu/immigration/immigration-changes |
| Nov 20 to Nov 30, 2026 | Secondary trackers confirm: no payment collected today; change of status approved in the US not charged; $103,265 still proposed, no final rule. | https://www.trackmyopt.com/blog/h1b-100k-fee-f1-opt-students (Nov 20); https://amendsignal.com/changes/department-of-homeland-security-proposes-a-103-265-fee-on-every-h-1b-cap-subject-petition/ (checked Nov 30); OIRA record https://www.reginfo.gov/public/do/eoDetails?rrid=1505911 |

Related context from the Sep 18, 2026 proclamation text: a weighted H-1B lottery is now in place and "job offers with wages corresponding to the lowest wage level accounted for only 17.8 percent" of FY2027 selections. This matters for our "entry-level wage tier (Level I)" signal: a Level I filing history shows an employer files at that level, but Level I petitions now have lower lottery odds. The guidance feature should say this plainly.

### What this means for the build

- Feature A must state the fee status with a fetch date and link, and must not say the fee "applies" or "does not exist". Suggested plain wording: "A $100,000 H-1B payment was announced in 2025, but courts have blocked it and it is not being collected right now. Even when it was enforced, it did not apply to students who change from F-1 to H-1B inside the US. A separate $103,265 fee for cap-subject H-1B petitions has been proposed but is not final. Rules are changing; check with your DSO."
- Re-check all of the above in Phase 5 before freezing the RAG corpus, and again just before submission. Both the 9th Circuit appeal (March 2027) and a final $103,265 rule could change the answer.
- The corpus should include snapshots of the USCIS H-1B Specialty Occupations page and the H-1B FAQ (both carry the court alert), with fetch dates.

---

## (c) Gemini model, tier, and cost per posting

### Recommendation

- **Route:** Gemini Developer API (Google AI Studio key) through LiteLLM, model string `gemini/gemini-3.8-flash`, key in `config.yaml`. This is the route that worked in feasibility Test 3.
- **Tier:** paid Tier 1 (link a billing account). The free tier allowed about 5 requests per minute in feasibility and its prompts are "used to improve our products"; the paid tier is not.
- **Fallback model:** `gemini/gemini-3.6-flash` (same price, also supports `minimal` thinking).
- **Compare in Phase 2:** `gemini/gemini-4-hydrogen` (released Nov 12, 2026, same price as 3.8 Flash from Jan 2027, thinking levels low to xhigh). Pick by eval results, not by name.
- **Embeddings for RAG:** `gemini/gemini-embedding-2` ($0.20 per 1M input tokens).

Note: `gemini-3.5-flash`, which answered all feasibility Text2SQL questions, is no longer offered in AI Studio; its endpoint now routes to `gemini-3.6-flash`. `gemini-2.5-flash` routes to `gemini-3.5-flash-lite` since Dec 1, 2026. Source: https://ai.google.dev/gemini-api/docs/deprecations

### Prices used (paid tier, standard, USD per 1M tokens; output includes thinking tokens)

Source: https://ai.google.dev/gemini-api/docs/pricing (read Dec 2, 2026)

| Model | Input | Output | Notes |
|---|---|---|---|
| gemini-3.8-flash | $0.75 through Dec 31, 2026; $1.50 from Jan 1, 2027 | $3.75; $7.50 from Jan 1, 2027 | Thinking levels low, medium, high (no minimal). Default medium. |
| gemini-3.6-flash | same as 3.8 Flash | same | minimal, low, medium, high |
| gemini-4-hydrogen | $1.50 | $7.50 | low to xhigh, default high; free tier available |
| gemini-3.5-flash-lite | $0.30 | $2.50 | cheapest current text model |
| gemini-4-neon | $3.00 | $15.00 | paid only |
| gemini-embedding-2 | $0.20 (text) | n/a | |

LiteLLM support checked in its live cost map (https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json) and docs (https://docs.litellm.ai/docs/providers/gemini): `gemini/gemini-3.8-flash`, `gemini/gemini-3.6-flash`, `gemini/gemini-4-hydrogen` and `gemini/gemini-embedding-2` are present with reasoning and response-schema support. LiteLLM maps `reasoning_effort` to Gemini `thinking_level` (for 3.8 Flash, "minimal" is sent as "low") and returns thought summaries in `reasoning_content`, with `usage.completion_tokens_details.reasoning_tokens`. Latest LiteLLM on PyPI: 1.112.0.

**Important for the cost footer:** LiteLLM's cost map lists 3.8 Flash at the December promo price ($0.75 / $3.75). After Jan 1, 2027 its `completion_cost()` would under-report by half. The app should compute cost from its own price table in `config.yaml`.

### Estimate per posting (`scripts/estimate_cost.py`)

Assumptions (to be replaced with measured numbers in Phases 2 and 3): posting 1,500 tokens; classifier prompt with label definitions and few-shot examples 2,000 tokens; 3 classifier runs, 1 critic, 1 RAG answer (6 chunks of about 400 tokens), orchestrator or card writer about 2 turns; visible output 250 to 450 tokens per call; thinking tokens per call 400 (low), 3,000 (high), 8,000 (pessimistic high). These thinking numbers are guesses; no key was available to measure them.

| Effort | Tokens in / out (incl. thinking) | 3.8 Flash, Dec 2026 | 3.8 Flash or 4 Hydrogen, 2027 | 3.5 Flash-Lite |
|---|---|---|---|---|
| low (clear cases) | 22,000 / 4,300 | $0.033 | $0.065 | $0.017 |
| high (silent, ambiguous) | 22,000 / 19,900 | $0.091 | $0.182 | $0.056 |
| high, pessimistic | 22,000 / 49,900 | $0.204 | $0.407 | $0.131 |

Other costs: one Text2SQL follow-up question about $0.01 (2027 price); embedding the whole guidance corpus once about $0.06.

### Budget risks to plan for

- **Eval runs, not the app, will drive spend.** About 150 eval rows times 5 calls (LLM-only plus the full method) at high effort is roughly $15 to $30 per full eval run at 2027 prices, half that in December. Running the expensive eval comparisons before Dec 31 saves money.
- **Tier 1 spend limit:** $10 per rolling 10 minutes and a $250 billing tier cap (https://ai.google.dev/gemini-api/docs/rate-limits). A fast eval run can hit the 10-minute cap; the eval runner needs pacing and retry on 429. Tier 1 requests-per-minute limits are only shown inside AI Studio, so they could not be checked from here.
- Vertex AI (now "Gemini Enterprise Agent Platform") was not re-priced here; the pricing page says its prices may differ. Staying on the Gemini API keeps setup simple. (Update: priced in section (f); same prices on the `global` endpoint.)

---

## (d) Shipping the database to Cloud Run

### Facts from current docs (read Dec 2, 2026)

- "There is no direct limit on container image size" (https://cloud.google.com/run/quotas).
- "The size of the deployed container image does not affect memory that is available for the instance" (https://cloud.google.com/run/docs/configuring/services/memory-limits).
- The container file system "is an in-memory file system, so writing to it uses the instance's memory" (https://cloud.google.com/run/docs/container-contract). So downloading a 0.65 GB DB to local disk at startup costs at least 0.65 GB of RAM per instance.
- Container startup timeout is 4 minutes; images are pulled with "container image streaming" (https://cloud.google.com/run/quotas, https://cloud.google.com/run/docs/tips/general).
- Cloud Storage volume mounts (Cloud Storage FUSE) work on the second-generation environment and can be read-only, but FUSE "is not a fully POSIX-compliant file system" and has no file locking; its file cache lives in an in-memory volume that counts against memory (https://cloud.google.com/run/docs/configuring/services/cloud-storage-volume-mounts). SQLite's random page reads over FUSE would be slow without that cache.
- GitHub warns above 50 MiB and blocks files over 100 MiB; it recommends a file sharing service rather than Git for large databases (https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).
- Continuous deployment from GitHub uses a Cloud Build trigger running `cloudbuild.yaml` (https://cloud.google.com/run/docs/continuous-deployment, https://cloud.google.com/build/docs/deploying-builds/deploy-cloud-run).

### Options compared

| Option | Startup | Memory | Fits "GitHub continuous deployment" | Verdict |
|---|---|---|---|---|
| Commit DB to the repo, `COPY` into image | fast | not counted | No: 0.65 GB is over GitHub's 100 MiB limit (Git LFS possible but awkward with Cloud Build) | No |
| Download from Cloud Storage at startup into `/tmp` | slower cold start (0.65 GB per instance) | counts fully against RAM | Yes | No |
| Mount bucket with Cloud Storage FUSE, open SQLite read-only | fast start, slow first queries | file cache counts against RAM | Yes | Possible, riskier |
| **Bake into the image, but copy the DB from Cloud Storage in a Cloud Build step before `docker build`** | fast | not counted | Yes | **Recommended** |

### Recommended setup (Phase 7)

1. Offline, run the Phase 1 loader once on a laptop or this VM to build `lca.db`. Upload it to a private bucket with a version in the name, for example `gs://<bucket>/lca-v1.db`. Commit only `data/DB_VERSION` (file name plus SHA-256) to the repo.
2. `cloudbuild.yaml` step 1: `gcloud storage cp gs://<bucket>/$(DB file) data/lca.db` and check the SHA-256. Step 2: `docker build` (the Dockerfile copies `data/lca.db`). Steps 3 and 4: push and `gcloud run deploy`.
3. The Cloud Build service account needs read access to the bucket plus the Cloud Run deploy roles listed in the Cloud Build doc.
4. The app opens the DB read-only from inside the image. Nothing is downloaded at runtime, which also satisfies the "never download from dol.gov at runtime" rule.
5. Expected image: about 0.65 GB DB plus about 0.3 GB Python base and libraries, so roughly 1 GB. Start with 1 vCPU and 1 GiB memory and adjust from Cloud Monitoring.

---

## (e) Secret Manager file mount for config.yaml

Source: https://cloud.google.com/run/docs/configuring/services/secrets (read Dec 2, 2026)

- Store the whole `config.yaml` as one secret, for example `can-i-apply-config`.
- Mount it as a file: `gcloud run deploy SERVICE --image IMAGE_URL --update-secrets=/secrets/config.yaml=can-i-apply-config:latest`. The path is "the mount path of the volume and filename of the secret".
- The service account running the container needs `roles/secretmanager.secretAccessor`. The deployer needs Cloud Run Admin and Service Account User.
- With a volume mount, "Cloud Run always fetches the secret value from the Secret Manager to use the value with the latest version" when the file is read, and does no check at startup. So the app should read the file once at startup and fail with a clear error if it is missing.
- Limits: cannot mount at `/dev`, `/proc`, `/sys`; mounting over an existing directory hides its contents, so use a dedicated empty directory such as `/secrets`; regional secrets are not supported; on the second-generation environment the mounted file is owned by root (if the container runs as a non-root user, check that the file is readable during Phase 7).
- This keeps keys out of environment variables, as the spec requires. Locally the app reads `./config.yaml` (gitignored); on Cloud Run it reads `/secrets/config.yaml`. The app picks the first path that exists from a fixed list in code, so no environment variable is needed.

---

## (f) Vertex route check for project valentinas-project-ieor4570

Done on Dec 2, 2026 from official docs and LiteLLM source only. No GCP credentials were available, so nothing here was called live. Vertex AI is now called Gemini Enterprise Agent Platform; the API host (`aiplatform.googleapis.com`) and model IDs are unchanged.

### Availability (official model pages)

| Model | On Vertex | Standard pay-as-you-go endpoints | Thinking levels | Source |
|---|---|---|---|---|
| `gemini-3.8-flash` | GA | `global`, `us`, `eu` | LOW, MEDIUM (default), HIGH; MINIMAL returns an error | https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-flash |
| `gemini-4-hydrogen` | GA | `global`, `us`, `eu` | LOW, MEDIUM, HIGH (default), XHIGH; MINIMAL or `thinking_budget` returns HTTP 400 | https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/4-hydrogen |
| `gemini-3.5-flash-lite` | GA | `global`, `us`, `eu` | MINIMAL (default), LOW, MEDIUM, HIGH | https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-5-flash-lite |
| `gemini-embedding-2` | Pay-as-you-go supported (pricing page still labels it Preview) | `global`, `us`, `eu`; uses the `:embedContent` method, not `:predict` | n/a | https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/embedding-2 and .../models/embeddings/get-multimodal-embeddings |

Important: single regions such as `us-central1` are not listed for pay-as-you-go on these models (only for Provisioned Throughput or ML processing on some). Use `global`. The `us` multi-region uses a different host, `aiplatform.us.rep.googleapis.com` (https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/locations). All four models support structured output, function calling, and thinking per their model pages; the three chat models also support the Chat Completions API.

### Prices (Standard PayGo, per 1M tokens, https://cloud.google.com/model-garden/pricing)

| Model | `global` input / output | `us`, `eu` input / output |
|---|---|---|
| `gemini-3.8-flash` through Dec 31, 2026 | $0.75 / $3.75 | $0.825 / $4.125 |
| `gemini-3.8-flash` from Jan 1, 2027 | $1.50 / $7.50 | $1.65 / $8.25 |
| `gemini-4-hydrogen` | $1.50 / $7.50 | $1.65 / $8.25 |
| `gemini-3.5-flash-lite` | $0.30 / $2.50 | $0.33 / $2.75 |
| `gemini-embedding-2` (text) | $0.20 input, batch $0.10 | not listed separately |

On `global` these match the Gemini API prices in section (c), so D-014's price table works for both routes. Output price includes reasoning tokens on both.

### Rate limits

Vertex Standard PayGo uses organization-level usage tiers by 30-day spend, not the Gemini API's $10 per 10 minutes cap. Flash, Flash-Lite, and Hydrogen models: Tier 1 ($10 to $250 spend) is 2,000,000 tokens per minute of prioritized throughput per model, on the `global` endpoint (https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/standard-paygo). Traffic above the threshold still runs on shared capacity but can get 429 errors. The page does not say what applies below $10 of spend; a new project may see more 429s at first.

### LiteLLM `vertex_ai/` route (docs and source read Dec 2, 2026)

- `reasoning_effort` to thinking level: the `gemini/` and `vertex_ai/` routes share one config class (`litellm/llms/vertex_ai/gemini/vertex_and_google_ai_studio_gemini.py`). `_map_reasoning_effort_to_thinking_level` maps low, medium, high, and xhigh (and minimal where the model supports it) to `thinkingLevel` and sets `includeThoughts`, so thought summaries come back in `reasoning_content` on both routes. The LiteLLM Vertex docs show `vertex_ai/gemini-3.8-flash` with `reasoning_effort="low"` returning `reasoning_content` (https://docs.litellm.ai/docs/providers/vertex).
- Global endpoint: `vertex_location: "global"` maps to `https://aiplatform.googleapis.com` (`get_vertex_base_url` in `litellm/llms/vertex_ai/common_utils.py`). A location with no hyphen (`us`, `eu`) maps to `aiplatform.{geo}.rep.googleapis.com`, matching Google's multi-region hosts.
- Auth: with no credentials file, LiteLLM calls `google.auth.default()`, which on Cloud Run uses the attached service account through the metadata server. No key and no secret value is needed. The LiteLLM docs' Cloud Run section says the same. `google-auth` must be in `requirements.txt`.
- Cost map: LiteLLM's model map has `vertex_ai/gemini-3.8-flash`, `vertex_ai/gemini-4-hydrogen`, `vertex_ai/gemini-3.5-flash-lite`, and `vertex_ai/gemini-embedding-2`, all with reasoning and response-schema support. 3.8 Flash still shows the December promo price, so D-014 (own price table) still applies. `vertex_ai/gemini-embedding-2` is flagged `uses_embed_content: true`, so LiteLLM calls `:embedContent` as Google requires.
- Not verifiable without a live call: that every field matches byte for byte between routes. The smoke eval slice in D-037 covers this.

### Recommendation (D-037, PROPOSED)

Yes: develop and run evals on the Gemini API key, deploy production on Vertex `global` with the Cloud Run service account.

- For: production holds no API key at all (the config secret holds only settings); same model IDs and same prices on `global`; same LiteLLM thinking code; Projects 1 and 2 already used Vertex in this project; Vertex limits are per-minute tokens, not the $10 per 10 minutes cap.
- Against: evals and production run on different endpoints, so re-run a small eval slice on Vertex before submission; billing goes to the GCP project instead of the Gemini API account; a single region like `us-central1` will not work, and `us` costs 10% more; availability is from docs and must be confirmed with the commands below.
- If production stays on the Gemini API instead, D-017 stands as is with the key in the mounted `config.yaml`.

### Commands for Valentina to confirm availability (run on your laptop)

```bash
# 1. Pick the project and check the Vertex AI API
gcloud config set project valentinas-project-ieor4570
gcloud services list --enabled --filter="config.name=aiplatform.googleapis.com"

# 2. Enable it if the list above is empty
gcloud services enable aiplatform.googleapis.com

# 3. Local credentials for testing (also lets LiteLLM's vertex_ai route work on your laptop)
gcloud auth application-default login
gcloud auth application-default set-quota-project valentinas-project-ieor4570

# 4. Test each chat model on the global endpoint, with thinking on and summaries requested
PROJECT=valentinas-project-ieor4570
for MODEL in gemini-3.8-flash gemini-4-hydrogen gemini-3.5-flash-lite; do
  echo "== $MODEL"
  curl -s -X POST \
    -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    -H "Content-Type: application/json" \
    "https://aiplatform.googleapis.com/v1/projects/$PROJECT/locations/global/publishers/google/models/$MODEL:generateContent" \
    -d '{"contents":[{"role":"user","parts":[{"text":"Reply with the word OK."}]}],
         "generationConfig":{"thinkingConfig":{"thinkingLevel":"LOW","includeThoughts":true}}}' \
    | head -c 600; echo
done

# 5. Test the embedding model (embedContent, not predict)
curl -s -X POST \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  "https://aiplatform.googleapis.com/v1/projects/$PROJECT/locations/global/publishers/google/models/gemini-embedding-2:embedContent" \
  -d '{"content":{"parts":[{"text":"OPT STEM extension"}]},"outputDimensionality":8}' \
  | head -c 400; echo

# 6. Later, when the Cloud Run runtime service account exists (PLAN.md section 8)
gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:can-i-apply-run@$PROJECT.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
```

What success looks like: each chat model returns a `candidates` list with a text part "OK" and a part marked `"thought": true` (the summary), plus `usageMetadata` with `thoughtsTokenCount`. The embedding call returns `embedding.values` with 8 numbers. A 404 means the model is not available to the project at that location; a 403 means the API is not enabled or your account lacks `roles/aiplatform.user`.

---

## Files

- `scripts/download_lca.sh`: offline download of any fiscal years with browser headers.
- `scripts/precheck_lca_headers.py`: header comparison. Output `results/precheck_lca_headers.json`.
- `scripts/precheck_lca_trial_load.py`: value profiles and trial load. Output `results/precheck_lca_values.json`.
- `scripts/precheck_lca_slim.py`: dedup plus slim DB size. Output `results/precheck_lca_slim.json`.
- `scripts/estimate_cost.py`: cost table above.
- `scripts/namenorm.py`: copy of the feasibility name normalizer, used by the trial load.
