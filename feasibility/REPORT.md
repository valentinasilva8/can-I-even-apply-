# Feasibility Report: "Can I Even Apply?"

Feasibility tests for "Can I Even Apply?" (Columbia IEOR 4570 capstone, Valentina Silva). Run on Nov 30, 2026 (America/New_York). No app was built.

## Final summary

| Test | Result | Key number | Note |
|---|---|---|---|
| 1. Load LCA data | GO | 505,314 certified FY2026 cases; 48 s load; 225 MB SQLite | The 4 quarterly files are not cumulative, so all 4 are needed. dol.gov blocks plain scripts; browser headers work. |
| 2. Name matching | GO | 28 of 30 correct (29 of 30 with the LLM tie-breaker); 0 confident wrong matches | One brand maps to many legal entities, so filings must be summed per company family. |
| 3. Text2SQL | GO | 13 of 15 match (12 if strict) | Ran on the Gemini API route with `gemini-3.5-flash`. The Vertex AI route failed because the Vertex API is not enabled in the key's project. |
| 4. Contradiction candidates | STOP on real data; planted set created | 0 contradictions in 115 postings from the top 60 filers (only 3 public boards); 1 in 640 postings from filers ranked 61 to 400 | The heaviest filers do not use Greenhouse or Lever. Keyword scan caught 32 of 42 planted cases with 0 false alarms. |
| 5. E-Verify | STOP | No bulk download; the dashboard's "Data" download is disabled | Drop from the MVP; link to the official search for STEM OPT users. |

**Overall verdict: viable, with two scope changes.** The core works: the LCA data loads quickly and cheaply, employer names can be matched reliably, and Gemini writes correct SQL for realistic student questions. The changes: (1) contradiction detection should run on the posting the student pastes, not on crawled job boards, because public board feeds barely cover the employers that file the most H-1Bs; (2) E-Verify should be dropped from the MVP.

**Biggest risk.** The headline feature, contradiction detection, has thin real-world signal and depends on reading varied wording. Only 1 real contradiction appeared in 755 real postings (Airbnb: "not eligible for visa or immigration sponsorship, now or in the future"), and a keyword list missed 24% of realistic planted wordings, including the "not eligible for sponsorship" style that Airbnb actually uses. The posting classifier has to be an LLM step with an evaluation set, and the app must present contradiction as a strong but uncommon flag, not the usual outcome. A smaller second risk: undercounting H-1B history when a brand is matched to only one of its legal entities.

**What to build first.**

1. LCA database plus employer matcher with company-family grouping (sum filings across entities, let the student confirm the match). This is the evidence base for every verdict.
2. Posting-text classifier (LLM, with the keyword scan as a fast first pass), tested against `planted.csv` and real examples such as the Airbnb posting.
3. Verdict logic that combines both (OPEN, OPEN WITH RISK, CLOSED, UNCLEAR), with the evidence shown.
4. Text2SQL for follow-up questions, with clear definitions in the prompt and read-only queries.

**Confidence: 0.75.** Tests 1 to 3 are solid. The score is held back by the untested LLM posting classifier and the rarity of real contradiction examples to evaluate it on.

**What the user must do.**

- Revoke the temporary Gemini key now that testing is done. It was only ever stored in the local, gitignored `config.yaml`.
- For the build: either enable the Vertex AI API in the Google Cloud project (and use a service account or an express-mode key), or stay on the Gemini API route, which works with LiteLLM today. Use a paid tier; the free tier's 5 requests per minute is too slow for an interactive app.

**How to rebuild everything** (from this folder): `pip install -r requirements.txt`, then `./download_lca.sh && python3 load_lca.py` (Test 1, creates `raw/` 344 MB and `lca.db` 225 MB, which are not included in the copy because of their size), `python3 test2_matching.py [--llm]`, `python3 test3_text2sql.py` (needs `config.yaml`, copied from `config.yaml.example`), `python3 test4_contradictions.py && python3 test4_contradictions.py --extended && python3 test4_planted.py`.

## Test 1. Load LCA data: GO

**Source.** The DOL OFLC performance page (https://www.dol.gov/agencies/eta/foreign-labor/performance) lists FY2026 LCA disclosure files for Q1, Q2, Q3 and Q4. FY2026 runs Oct 1, 2025 to Sep 30, 2026, so it is the most recent full fiscal year. The links were read from the live page, then each file was downloaded and checked (all return HTTP 200 with a real Excel file):

- https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q1.xlsx
- https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q2.xlsx
- https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q3.xlsx
- https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q4.xlsx

**Two surprises worth knowing.**

1. The page says disclosure files are "cumulative for the fiscal year", but the LCA files are not. The Q4 file only has decisions from Jul 1 to Sep 30, 2026. A full year needs all four files. The loaded table covers decision dates 2025-10-01 to 2026-09-30, with no duplicate case numbers.
2. dol.gov is behind Akamai. A plain `curl` gets HTTP 403. It works when the request sends a normal set of browser headers (see `download_lca.sh`). A production refresh job needs the same headers, and this could break if DOL tightens bot rules. Keep a cached copy.

**Numbers.**

| Measure | Value |
|---|---|
| Download size (4 files) | 344 MB (58 + 78 + 117 + 77 MB) |
| Download time | about 4 seconds |
| Rows in files (all statuses) | 553,859 |
| Status breakdown | Certified 505,314; Certified-Withdrawn 36,430; Withdrawn 9,148; Denied 2,967 |
| Rows loaded (Certified only) | 505,314 |
| Load time (parse Excel, insert, index, vacuum) | 48 seconds (repeat runs 47 to 49 s) |
| SQLite file size | 225 MB (235,601,920 bytes) |
| Distinct employer names | 66,862 raw, 60,770 after normalization |

**Columns kept** (table `lca`): case_number, case_status, received_date, decision_date, visa_class, job_title, soc_code, soc_title, full_time_position, begin_date, end_date, total_worker_positions, new_employment, change_employer, employer_name, trade_name_dba, employer_city, employer_state, employer_fein, naics_code, secondary_entity_business_name, worksite_city, worksite_state, worksite_postal_code, wage_rate_of_pay_from, wage_rate_of_pay_to, wage_unit_of_pay, prevailing_wage, pw_unit_of_pay, pw_wage_level, h_1b_dependent, willful_violator.

Added columns: `employer_name_norm` (normalized name for matching), `annual_wage` (wage converted to yearly using Year=1, Month=12, Bi-Weekly=26, Week=52, Hour=2080), `source_quarter`. A helper table `employers` (normalized name, raw name, filing count) supports the name matcher. Indexes on normalized name, raw name, SOC code, FEIN and worksite state.

Note: FEIN is present in this release even though the page says FEINs may be withheld as PII. It is useful for linking legal entities, but should not be shown to users.

**Choice to flag.** "Certified-Withdrawn" (36,430 rows) means DOL certified the LCA and the employer later withdrew it. These still show the employer was willing to sponsor. They were excluded to follow the "certified only" rule, but adding them is a one-line change if the product wants a broader signal.

**Verdict: GO.** Loads in under 1 minute (limit 15) and the database is 225 MB (limit 500 MB). No subset needed.

**Rebuild:** `./download_lca.sh && python3 load_lca.py` (needs `pip install -r requirements.txt`).

## Test 2. Name matching: GO

**Matcher** (`matcher.py`, shared normalizer in `namenorm.py`):

1. Normalize: lowercase, strip accents and punctuation, "&" to "and", join split initials ("J.P." to "jp"), drop a leading "The", strip legal and filler suffixes from the end (Inc, LLC, Corp, N.A., Holdings, Services, Technologies, USA, and so on).
2. Score each candidate: exact normalized match 100, the typed words are the first words of the employer name 88 to 92, same letters with spaces removed 98, typed text is a prefix of the employer name 80, otherwise 0.9 times a fuzzy token ratio. Add a small popularity bonus, 4 x log10(1 + filings), because students mostly look up large employers.
3. Confidence = similarity x a margin factor. The margin is the score gap to the best candidate from a different company (different first 6 letters), so close calls between unrelated companies get low confidence.
4. Optional Gemini tie-breaker (via LiteLLM) when confidence is under 0.6: the model picks from the top 6 candidates or says "none". Run with `python3 test2_matching.py --llm` (results in `results/test2_matching_llm.csv`). It was run after the key arrived (Gemini API route, `gemini-3.5-flash`; see Test 3); its effect is described after the table.

The "correct" entity for each name was fixed from the LCA data before the matcher ran (any legal entity of the same company counts, for example Amazon Web Services for "amazon").

| Typed name | Category | Top match | Filings (merged key) | Confidence | Correct |
|---|---|---|---|---|---|
| Google | big tech | Google LLC | 9016 | 1.0 | yes |
| amazon | big tech | Amazon.com Services LLC | 17579 | 0.91 | yes |
| Microsoft | big tech | Microsoft Corporation | 6135 | 1.0 | yes |
| Apple | big tech | Apple Inc. | 6488 | 1.0 | yes |
| Meta | big tech | Meta Platforms, Inc | 6167 | 0.91 | yes |
| Netflix | big tech | Netflix, Inc. | 405 | 1.0 | yes |
| nvidia | big tech | NVIDIA Corporation | 2999 | 1.0 | yes |
| Salesforce | big tech | Salesforce, Inc. | 2073 | 1.0 | yes |
| IBM | big tech | IBM Corporation | 1074 | 1.0 | yes |
| Uber | big tech | Uber Technologies, Inc. | 834 | 1.0 | yes |
| JP Morgan | bank | JPMorgan Chase & Co. | 3337 | 0.8 | yes |
| Goldman Sachs | bank | GOLDMAN SACHS & CO. LLC | 1932 | 1.0 | yes |
| Morgan Stanley | bank | Morgan Stanley Services Group Inc. | 1009 | 1.0 | yes |
| Citi | bank | Citi Cellular LLC | 2 | 0.46 | **no** |
| Bank of America | bank | BANK OF AMERICA N.A. | 563 | 1.0 | yes |
| Capital One | bank | Capital One Services, LLC | 1129 | 1.0 | yes |
| Two Sigma | finance | Two Sigma Investments, LP | 136 | 0.91 | yes |
| The New York Times | media | The New York Times Company | 28 | 1.0 | yes |
| Spotify | media | SPOTIFY USA, INC. | 93 | 1.0 | yes |
| Disney | media | DISNEY WORLDWIDE SERVICES, INC. | 6 | 0.91 | yes |
| Bloomberg | media | Bloomberg L.P. | 427 | 1.0 | yes |
| Warner Bros Discovery | media | Discovery Energy, LLC | 19 | 0.56 | **no** |
| Deloitte | consulting | Deloitte Services LP | 133 | 1.0 | yes |
| McKinsey | consulting | McKinsey & Company, Inc. United States | 523 | 0.88 | yes |
| Stripe | startup | Stripe, LLC | 324 | 1.0 | yes |
| Databricks | startup | Databricks, Inc. | 636 | 1.0 | yes |
| Ramp | startup | Ramp Business Corporation | 60 | 0.91 | yes |
| Scale AI | startup | Scale AI, Inc. | 95 | 1.0 | yes |
| Figma | startup | Figma, Inc. | 81 | 1.0 | yes |
| Anthropic | startup | Anthropic, PBC | 270 | 0.91 | yes |

**Result: 28 of 30 correct. Both wrong matches have low confidence (0.46 and 0.56). No confident wrong matches.** Lookalikes were handled correctly: Ramp vs LiveRamp, Uber vs Neuberger Berman, Scale AI vs Upscale AI, Spotify vs Shopify, Figma vs SIGMA.

**The two misses.**

- "Citi": many tiny companies are literally named "Citi ..." (Citi Cellular, Citi Diamonds), so they tie with Citibank. Citibank, N.A. (1,426 filings) is third in the candidate list, so the LLM tie-breaker should fix this. A short alias list for famous abbreviations (Citi, BofA, JPM, NYT, EY) also fixes it.
- "Warner Bros Discovery": the company barely appears in FY2026 LCAs under that name (Warner Bros. Entertainment has 1 filing, WarnerMedia Services 72). No Warner entity reached the candidate list, so the right answer is "not found" and the app should show UNCLEAR, not a wrong employer.

**With the LLM tie-breaker: 29 of 30.** It was called only for the two low-confidence names. For "Citi" Gemini chose Citibank, N.A. (correct). For "Warner Bros Discovery" it answered "none", so the app would say "not found" instead of naming a wrong employer. Both are the desired behavior.

**Lesson for the build.** One brand maps to many legal entities (Deloitte has 5 or more; the top match was Deloitte Services LP with 133 filings, while Deloitte Consulting LLP has 3,782). The app should match a brand to a company family (all entities sharing the brand words, confirmed by the user or by FEIN) and sum filings across the family, rather than reporting one legal entity. Otherwise the H-1B count shown to the student can be far too low.

**Verdict: GO** (28 of 30 correct without the LLM and 29 of 30 with it, at least 25 required; wrong matches are low confidence).

**Rerun:** `python3 test2_matching.py` (add `--llm` for the tie-breaker). Output: `results/test2_matching.csv`.

## Test 3. Text2SQL: GO

**Result: 13 of 15 generated queries return the same answer as the hand-written ground truth (GO needs 12).** Both misses trace back to how the ground truth was written, not to a model error (details below).

**Credentials and route.** No Gemini or Vertex credentials existed on the test machine at first. The user then supplied a temporary key, which was stored only in the local, gitignored `config.yaml` (never in environment variables, this report, logs, CSVs or the store copy). Routes tried, in order:

| Route | Result |
|---|---|
| Vertex AI through LiteLLM (`vertex_ai/...` with the key) | Failed. This LiteLLM version (1.111.1) ignores an API key on the Vertex route and looks for Google default credentials, which do not exist here. |
| Vertex AI express mode called directly (REST, `aiplatform.googleapis.com` with the key) | Failed with HTTP 403: the Vertex AI API (shown as "Agent Platform API") is not enabled in the Google Cloud project that owns the key. |
| **Gemini API (Google AI Studio) through LiteLLM (`gemini/...`)** | **Worked.** This is the route used for all results below. |

Model notes: `gemini-2.5-flash` is no longer offered to new users. `gemini-3.8-flash` was configured first, but the key is on the free tier (5 requests per minute per model) and every call to 3.8 hit that limit, so **all 15 answers came from `gemini-3.5-flash`**, the configured fallback (same provider; no other provider was used). Newer Gemini models also reject a `temperature` setting, so the helper drops it. Calls are spaced 13 seconds apart with backoff on 429 and 503 errors. The full run took about 20 minutes, almost all of it waiting on rate limits.

**Method.** The prompt holds the table schema with column meanings and allowed values, the employer filter already resolved by the name matcher (Test 2), and the question. The returned SQL is run against `lca.db` and compared with the ground truth: numbers rounded to whole units, row order checked only for "top N" questions, extra columns allowed. Ground-truth SQL is in `test3_questions.py`; generated SQL and results are in `results/test3_text2sql.json`.

| # | Question | Ground truth | Gemini's answer | Match |
|---|---|---|---|---|
| 1 | How many H-1B LCAs did Google get certified this year? | 8879 | 8879 | yes |
| 2 | How many New York Times filings are classified under the Data Scientists occupation? | 3 | 3 | yes |
| 3 | What are the 5 job titles Meta files the most LCAs for? | Software Engineer, 2869; Research Scientist, 654; Data Engineer, 281; Data Scientist, 267; Production Engineer, 207 | Software Engineer, 2869; Research Scientist, 654; Data Engineer, 281; Data Scientist, 267; Production Engineer, 207 | yes |
| 4 | What is the average yearly salary on Amazon's LCAs for Data Scientist titles? | 166267 | 166267 | yes |
| 5 | Which 5 states have the most Goldman Sachs H-1B worksites? | TX, 831; NY, 776; UT, 513; NJ, 42; CA, 36 | TX, 831; NY, 776; UT, 513; NJ, 42; CA, 36 | yes |
| 6 | How many LCAs did JPMorgan file under the Data Scientists occupation code? | 433 | 249 | **no** |
| 7 | Does Spotify sponsor analyst roles? How many analyst filings are there? | 1 | 1 | yes |
| 8 | What is the lowest yearly salary Capital One listed for any analyst title? | 66706 | 66706 | yes |
| 9 | How many machine learning jobs did Uber file for, and what is the average yearly wage? | 28, 228057 | 28, 228057 | yes |
| 10 | Which prevailing wage levels does Two Sigma use, and how often? | I, 61; II, 40; IV, 24; III, 12 | I, 61; II, 40; IV, 24; III, 12 | yes |
| 11 | Which 3 cities does Databricks file the most LCAs for? | San Francisco, 171; Mountain View, 139; Bellevue, 139 | San Francisco, 171; Mountain View, 139; Bellevue, 139 | yes |
| 12 | How many Citibank LCAs are for jobs in New York state? | 235 | 235 | yes |
| 13 | Is Anthropic marked as H-1B dependent or as a willful violator? | No, No; N/A, N/A | No, No; N/A, N/A | yes |
| 14 | How many different job titles has Nvidia filed under the Data Scientists occupation code? | 13 | 7 | **no** |
| 15 | How many LCAs did Microsoft get certified in each quarter of the fiscal year? | FY2026_Q1, 1359; FY2026_Q2, 1532; FY2026_Q3, 2268; FY2026_Q4, 976 | FY2026_Q1, 1359; FY2026_Q2, 1532; FY2026_Q3, 2268; FY2026_Q4, 976 | yes |

**The two misses (Q6 and Q14).** The ground truth used `soc_code LIKE '15-2051%'`, which also includes 15-2051.01 "Business Intelligence Analysts" (184 extra rows at JPMorgan, 11 at Nvidia). Gemini read "Data Scientists occupation" literally and used SOC title "Data Scientists" (code 15-2051.00). Its reading is arguably the better one. The lesson for the build is that the schema prompt must define terms like "data roles" explicitly, because the model will pick one reasonable reading and the user will not see which.

**One lucky match (Q9).** Gemini answered "how many machine learning jobs" with `SUM(total_worker_positions)` instead of counting filings. Here both equal 28, so it scored as a match, but the two can differ. Counting this as a miss still gives 12 of 15, which is still GO.

**What went right.** It added `visa_class = 'H-1B'` when the question said H-1B (Q1, Q5), used `annual_wage` for salary questions (Q4, Q8, Q9), handled the tie in Q11, and used `source_quarter` correctly (Q15).

**Verdict: GO** (13 of 15; at least 12 even when strict about Q9). For production: (1) enable the Vertex AI API in the Google Cloud project, or keep the Gemini API route, which LiteLLM supports cleanly; (2) use a paid tier, since the free tier's 5 requests per minute is far too low for an interactive app; (3) define ambiguous terms (data roles, filings vs worker positions) in the prompt; (4) only allow read-only SELECT statements against the LCA table.

**Rerun:** `python3 test3_text2sql.py` (needs a filled-in `config.yaml`; see `config.yaml.example`).

## Test 4. Contradiction candidates: STOP on real data (planted set created)

**Endpoints verified first.** `boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true` and `api.lever.co/v0/postings/{slug}?mode=json` both work without a key: real boards (Stripe, Databricks on Greenhouse; Palantir on Lever) return HTTP 200 with full description text, and unknown slugs return a clean 404.

**Method** (`test4_contradictions.py`).

1. Relevant filings: SOC 15-2051 (Data Scientists), 15-2041 (Statisticians), 15-2031 (Operations Research Analysts), 13-1161 (Market Research Analysts), or a job title containing data scien, analyst, analytics, statistic, machine learning, ML, or data engineer.
2. Legal entities were grouped into company families (so the two Capital One entities count as one company), then the top 60 families by relevant filings were taken.
3. For each company, a fixed set of slug guesses was tried on both APIs. **Short slugs often belong to someone else**, so every hit was verified: the Greenhouse board name, or most Lever posting texts, must contain the employer's full normalized name. This rejected false hits such as `linkedinjobs` (Talon.One), `insight` (a different Insight), `us` (itel), `capital` on Lever (a cleaning company), and `archer` (not Archer Daniels Midland).
4. Postings kept: US or remote locations, with titles about data, analytics, analyst, ML, AI, scientist, statistics, intern or co-op.
5. Phrase scan for the listed phrases plus close variants (do not / cannot sponsor, not able to sponsor, "sponsorship ... now or in the future"). EEO boilerplate such as "without regard to ... citizenship status" is ignored; in the top-60 sample all 25 raw "citizenship" mentions were this boilerplate.
6. Labels. CLOSED is applied first when citizenship, clearance, ITAR or export control phrases appear, because those are hard legal blocks for an F-1 student even at a heavy filer. Then CONTRADICTION (sponsorship restriction at an employer with 20 or more relevant filings), OPEN_LIKELY (no phrases, employer has filings), else UNCLEAR. With the opposite order the counts below would not change, because no posting had both kinds of phrase.

**Results, top 60 employers (as specified).**

| Measure | Value |
|---|---|
| Employers checked | 60 |
| Verified Greenhouse boards | 3: Microsoft (`microsoftcorporation`, which is only the Microsoft AI sub-board), DoorDash (`doordashusa`), Pinterest (`pinterest`) |
| Verified Lever feeds | 0 |
| Employers with neither | 57 (Amazon, EY, Cognizant, Citibank, Meta, Google, Apple, Deloitte, JPMorgan, Walmart, Goldman Sachs, Tata, Capital One, and the rest; full list in `results/test4_summary.json`) |
| Relevant postings pulled (full text) | 115 (Pinterest 50, DoorDash 46, Microsoft AI 19) |
| CONTRADICTION / CLOSED / OPEN_LIKELY / UNCLEAR | 0 / 0 / 115 / 0 |

All 115 are in `postings.csv` (columns company, title, url, matched_phrases, employer_lca_count, candidate_label, plus source, location, evidence_snippet, description_chars). Full description text is in `results/test4_postings_full.jsonl`.

**Why so few boards.** The heaviest H-1B filers are big tech, banks, Big Four firms and IT outsourcing firms. They run their own career sites or Workday, iCIMS, Taleo or SuccessFactors, which have no simple public JSON feed like Greenhouse or Lever.

**Extra check, employers ranked 61 to 400** (`python3 test4_contradictions.py --extended`, kept separate in `results/test4_extended_postings.csv` so it does not mix with the specified sample). This tested whether real contradictions exist at mid-size filers, which use Greenhouse and Lever far more.

| Measure | Value |
|---|---|
| Employers checked | 340 |
| Verified boards | 21 Greenhouse, 4 Lever (Airbnb, Stripe, Databricks, Waymo, Roblox, Coinbase, Lyft, Reddit, Palantir, Spotify, and others). 4 of these were still lookalikes (Healthcare.com instead of HCSC, Polychain Genesis, Kingston, a Keystone referrals board) but they contributed 0 postings. |
| Relevant postings pulled | 640 |
| CONTRADICTION / CLOSED / OPEN_LIKELY / UNCLEAR | 1 / 25 / 614 / 0 |

- The one real contradiction candidate: Airbnb, "Software Engineering Intern (BS/MS)": "This role is not eligible for visa or immigration sponsorship, now or in the future." Airbnb has 20 or more relevant FY2026 filings. This is exactly the case the product is built for.
- CLOSED: 23 Palantir postings (mostly US Government and defense roles requiring a security clearance) and 2 Databricks public-sector roles. A few of these say clearance is "preferred" or "beneficial but not required", so a keyword label of CLOSED is too strong there. The LLM step needs to read whether the requirement is mandatory.

**Planted cases** (`test4_planted.py`, saved to `planted.csv`). Because real contradictions are rare, a test set was built from real postings at 21 heavy-filing employers (20 or more relevant filings each, up to 4 postings per company): 42 postings had one realistic no-sponsorship sentence inserted (column `planted` = yes, placed just before the EEO statement), and 42 were left unchanged as controls (`planted` = no). Eight different wordings were used, some on purpose outside the phrase list.

| Measure | Value |
|---|---|
| Planted / controls | 42 / 42 |
| Planted caught by the keyword scan | 32 of 42 (76%) |
| False alarms on controls | 0 of 42 |
| Wordings the scan missed | "This role is not eligible for visa sponsorship." and "Please note: we cannot support visa sponsorship or OPT/STEM OPT extensions for this role." |

The missed wordings matter. The real Airbnb posting uses "not eligible for ... sponsorship" and was only caught because it also says "now or in the future". **Keyword scanning alone is not enough; the build should use the LLM to classify sponsorship language, with keywords as a fast first pass and as a regression check.** `planted.csv` (with `expected_label`) is ready to serve as that evaluation set.

**Verdict: STOP on real data, as defined** (0 contradiction candidates in the top-60 sample against the 8 required; 115 labeled postings against the 40 required). The planted set was created as instructed. The feature itself is still viable: real contradictions do exist (the Airbnb case), but they are rare, so the product should treat contradiction as a high-value flag rather than a common outcome, and should not depend on public job board feeds to find them.

**Rerun:** `python3 test4_contradictions.py && python3 test4_contradictions.py --extended && python3 test4_planted.py` (about 4 minutes; live postings change daily, so counts will drift).

## Test 5. E-Verify: STOP

**What exists.** The USCIS "E-Verify Employer Search" page (https://www.e-verify.gov/e-verify-employer-search) embeds a Tableau dashboard served from `bigdataanalyticspub-sb.uscis.dhs.gov`. It shows a map plus a searchable table: employer name, DBA, account status (open or terminated), E-Verify+ opt-in, enrollment and termination dates, workforce size, and hiring-site states. Plain scripted requests to e-verify.gov get HTTP 403, so the page was read with a normal browser. No data was pulled.

**Bulk export or download?** No.

- The page and the E-Verify Data page (https://www.e-verify.gov/about-e-verify/e-verify-data) have no download link, CSV, Excel file or API.
- The dashboard's Download menu offers Image, Vector Image, Crosstab, PDF and PowerPoint. **"Data" is disabled.** Crosstab only exports the table as currently filtered on screen (by default, employers enrolled this year: 96,639 rows). It is a dashboard convenience feature, not a published dataset, and using it to rebuild the full list (by switching to "last 30 years" or looping over filters) would amount to scraping. That was not attempted.

**How current?** The dashboard itself is current: rows show a "Last Updated Date" of 11/29/2026 (the day before this test) and the dashboard says "Data refreshes every day at midnight." But the same page also says "USCIS is migrating the employer search tool... The data in this tool was last updated on March 31, 2024." The two statements conflict. The dashboard rows suggest the 2024 note is out of date, but it shows the source is not stable or well documented. Screenshot: `results/test5_everify_dashboard.png`.

**Data quality limits, even if a file existed.** USCIS notes that employers enroll under whatever name they choose (legal name, trade name or abbreviation), that a DBA only shows if the employer supplied it, and that enrollment of one hiring site does not mean every site is enrolled. Name matching would be harder than for LCA data, and there is no FEIN to link on.

**Verdict: STOP.** There is no downloadable dataset; it is an interactive web tool only.

**Recommendation: drop E-Verify from the MVP.** Reasons:

1. No bulk file or API, and building one from the dashboard would mean scraping a government tool.
2. It only matters for one of the three cases. E-Verify enrollment is a legal requirement for STEM OPT employers, not for CPT or regular OPT.
3. The LCA data already answers the main question (does this employer sponsor for similar roles?), and an employer with many H-1B filings is very likely enrolled.
4. Matching is unreliable (self-chosen names, partial site enrollment, no FEIN).

Cheap substitute for the MVP: when a student selects STEM OPT, show an UNCLEAR note for that one check and a link to the official search tool, so they can confirm the employer in a few seconds. Revisit later if USCIS publishes a dataset or API after its migration.
