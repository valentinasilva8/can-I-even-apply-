# Decision log

Append only. Never delete or rewrite old entries; a changed decision gets a new entry that says which one it supersedes. Status is one of PROPOSED, ACCEPTED, REJECTED, SUPERSEDED. Only Valentina can move an entry to ACCEPTED.

D-001 to D-011 were made by Valentina before Phase 0. D-012 was hers but left PROPOSED until Phase 0 checked it. D-013 onward were suggested during Phase 0 and wait for approval.

### D-001: Build the job-eligibility checker, not the document translator
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: The capstone is "Can I Even Apply?", a job-eligibility checker for international students, instead of a document translator for immigrant families.
- Options considered: job-eligibility checker for F-1 students; document translator for immigrant families.
- Why: Easier for graders to test, a personal story, and a natural fit for Text2SQL over public DOL data.
- Evidence: feasibility/REPORT.md (Tests 1 to 3 GO).
- Tradeoff or risk: The translator idea is dropped entirely.

### D-002: Web page is the main interface; no Chrome extension
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: The product is a single web page. The Chrome extension idea is dropped.
- Options considered: web page; Chrome extension reading LinkedIn pages.
- Why: Graders will not install an extension, and LinkedIn's page structure is brittle and discourages scraping.
- Evidence: none yet.
- Tradeoff or risk: Students must copy and paste the posting instead of one click.

### D-003: Drop E-Verify from the MVP
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: No E-Verify data in the MVP. For STEM OPT, show a link to the official E-Verify employer search instead.
- Options considered: scrape the dashboard; manual lookups; link out.
- Why: There is no bulk download, only an interactive dashboard with "Data" download disabled.
- Evidence: feasibility/REPORT.md, Test 5.
- Tradeoff or risk: STEM OPT users must check E-Verify enrollment themselves.

### D-004: No crawling of job boards for contradiction examples
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Do not crawl Greenhouse or Lever boards to find contradiction examples.
- Options considered: crawl public boards; use planted examples plus real sentences collected by hand.
- Why: The heaviest H-1B filers do not use Greenhouse or Lever (3 of the top 60 had verified boards, 0 contradictions in 115 postings).
- Evidence: feasibility/REPORT.md, Test 4.
- Tradeoff or risk: Real contradiction examples stay rare; evals rely partly on planted data.

### D-005: Headline is "does this company sponsor people like me?"
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Replace "contradiction detection" as the headline with a sponsorship-history signal based on entry-level wage tier (Level I), new employment, role family (SOC), and state.
- Options considered: contradiction detection as headline; sponsorship history for similar roles as headline.
- Why: A no-sponsorship line at a heavy filer is often a role-specific policy, not a contradiction (the Airbnb example was an intern role).
- Evidence: feasibility/REPORT.md, Test 4 (Airbnb case).
- Tradeoff or risk: Less dramatic headline, but more often useful.

### D-006: LLM classifier first, keyword rules as a safety net
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: The LLM classifier is the main method. Keyword rules run first as a safety net: a hard-block rule means the verdict can never be OPEN, and rule vs LLM disagreement becomes UNCLEAR.
- Options considered: keywords only; LLM only; LLM with keyword safety net.
- Why: Keywords missed 24% of realistic wordings in the planted test.
- Evidence: feasibility/REPORT.md, Test 4 planted cases (32 of 42 caught).
- Tradeoff or risk: LLM cost and latency on every posting.

### D-007: No "agent that rewrites another agent"
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Do not build an agent that rewrites another agent's prompt or code.
- Options considered: include it for the class concept; skip it.
- Why: It did not fit the user story naturally.
- Evidence: none yet.
- Tradeoff or risk: One fewer class concept covered.

### D-008: Fixed SQL for the card, Text2SQL only for follow-ups
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: The card's core numbers come from fixed, tested SQL. Text2SQL is used only for free-form follow-up questions.
- Options considered: Text2SQL everywhere; fixed SQL everywhere; split.
- Why: The main card must be reliable. Feasibility Text2SQL scored 13 of 15, good but not perfect.
- Evidence: feasibility/REPORT.md, Test 3.
- Tradeoff or risk: Fixed queries need code changes to add new card numbers.

### D-009: Company families plus an alias list for name matching
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Match a brand to a company family (all its legal entities) and sum filings across the family, with an alias list for famous abbreviations.
- Options considered: single best legal entity; company families with aliases.
- Why: One brand has many legal entities (Deloitte Services LP had 133 filings vs 3,782 for Deloitte Consulting LLP). "Citi" failed without an alias.
- Evidence: feasibility/REPORT.md, Test 2.
- Tradeoff or risk: Family grouping can over-merge unrelated companies with similar names; the student confirms the match.

### D-010: Features A to D in, four other ideas out
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Build Feature A (guidance RAG with citations), B (alternatives), C (multi-year trend), D (consistency check, critic, dynamic effort). Skip batch triage, salary floor check, crowd-sourced OPT reports, and Spanish or Portuguese output.
- Options considered: the eight features listed.
- Why: The four kept features map to class concepts and to the student's real questions.
- Evidence: none yet.
- Tradeoff or risk: No multilingual output.

### D-011: Four-branch decision flow plus evidence_source
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Use four branches (hard block, explicit, authorized to work only, silent) and record evidence_source (employer_text or platform_field) for every evidence sentence.
- Options considered: three categories without evidence_source; four branches with evidence_source.
- Why: The real Grainger posting showed "US work authorization required" only in a platform summary field while the employer text was silent. That should be OPEN WITH RISK, not CLOSED.
- Evidence: data/examples/grainger_ds_intern.txt (to be added).
- Tradeoff or risk: The classifier must also tell where the sentence came from, which is harder when the student pastes everything as one block.

### D-012: Gemini API through LiteLLM, paid tier for the deployed app
- Date: 2026-12-02
- Status: SUPERSEDED
- Status change: 2026-12-02, PROPOSED to SUPERSEDED. Closed by D-044 after Valentina accepted D-037.
- Decision: Use the Gemini API route through LiteLLM for testing, with a paid tier for the deployed app. Final route to be confirmed in Phase 0.
- Options considered: Gemini API (AI Studio key); Vertex AI.
- Why: The Gemini API route worked in feasibility; the free tier was limited to 5 requests per minute.
- Evidence: feasibility/REPORT.md, Test 3.
- Tradeoff or risk: Paid tier costs money. See D-013 for the Phase 0 check.

### D-013: Model gemini-3.8-flash on the Gemini API paid Tier 1
- Date: 2026-12-02
- Status: SUPERSEDED
- Status change: 2026-12-02, PROPOSED to SUPERSEDED. Accepted with changes by Valentina; replaced by D-039.
- Decision: Use `gemini/gemini-3.8-flash` through LiteLLM on the Gemini Developer API paid Tier 1, with `gemini/gemini-3.6-flash` as fallback. Evaluate `gemini/gemini-4-hydrogen` against it in Phase 2 and switch only if evals say so. If accepted, D-012 can become ACCEPTED.
- Options considered: gemini-3.8-flash; gemini-3.6-flash; gemini-4-hydrogen; gemini-3.5-flash-lite (cheapest); gemini-4-neon (strongest, 2x price); Vertex AI route.
- Why: Same route that worked in feasibility, supports structured output and thinking levels low, medium, high through LiteLLM's `reasoning_effort`, and returns thought summaries. `gemini-3.5-flash` (used in feasibility) now routes to 3.6 Flash.
- Evidence: PRECHECKS.md section (c).
- Tradeoff or risk: 3.8 Flash price doubles on Jan 1, 2027 ($1.50 / $7.50 per 1M tokens). Estimated $0.07 to $0.18 per posting from 2027; thinking tokens are not yet measured. Tier 1 has a $10 per 10 minutes spend limit that eval runs can hit.

### D-014: Compute cost from our own price table
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: The cost footer and eval reports compute cost from a price table in `config.yaml`, using token counts from LiteLLM, instead of LiteLLM's built-in cost map.
- Options considered: `litellm.completion_cost()`; own price table.
- Why: LiteLLM's cost map has the December 2026 promo price for 3.8 Flash and would under-report by half after Jan 1, 2027.
- Evidence: PRECHECKS.md section (c).
- Tradeoff or risk: We must update the table when Google changes prices.

### D-015: Embeddings with gemini-embedding-2 and NumPy, no vector database
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Embed the guidance corpus offline with `gemini/gemini-embedding-2`, store vectors in `data/corpus/embeddings.npy`, and search with cosine similarity in NumPy.
- Options considered: NumPy file; Chroma or FAISS; Vertex AI Vector Search.
- Why: The corpus is small (tens of pages). A vector database adds setup and image size for no gain.
- Evidence: PRECHECKS.md section (c) for price ($0.20 per 1M tokens, about $0.06 one time).
- Tradeoff or risk: Queries need one embedding call per request (tiny cost). If the corpus grows a lot, a real index may be needed.

### D-016: Bake the DB into the image, copied from Cloud Storage during Cloud Build
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Keep `lca.db` in a private Cloud Storage bucket with a versioned name. The Cloud Build trigger copies it into the build context and the Dockerfile copies it into the image. The repo stores only `data/DB_VERSION` (file name and SHA-256).
- Options considered: commit DB to GitHub; download from Cloud Storage at startup; Cloud Storage FUSE volume mount; bake in via Cloud Build copy.
- Why: Image size does not use instance memory, but files written at startup do (in-memory file system). The DB (about 0.65 GB) is over GitHub's 100 MiB file limit. FUSE is not fully POSIX and slow for SQLite random reads.
- Evidence: PRECHECKS.md section (d).
- Tradeoff or risk: About a 1 GB image; builds need bucket access; a new DB requires uploading and bumping DB_VERSION.

### D-017: config.yaml mounted at /secrets/config.yaml
- Date: 2026-12-02
- Status: SUPERSEDED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Status change: 2026-12-02, ACCEPTED to SUPERSEDED. Replaced by D-045 (in-image config.prod.yaml), which Valentina accepted.
- Decision: Store the whole `config.yaml` as one Secret Manager secret and mount it at `/secrets/config.yaml`. The app reads the first file that exists from a fixed list in code: `/secrets/config.yaml`, then `./config.yaml`. No environment variables.
- Options considered: env vars (ruled out by spec); one secret per key; whole file as one secret.
- Why: Matches the spec and keeps local and cloud config identical in shape.
- Evidence: PRECHECKS.md section (e).
- Tradeoff or risk: The file is read at startup; rotating the key needs a new revision or restart. Root owns the mounted file on the second-generation environment, so check readability if the container runs as non-root.

### D-018: Card numbers count H-1B rows only
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Store all certified LCA visa classes, but the fixed history, trend, and alternatives queries filter `visa_class = 'H-1B'`.
- Options considered: all LCA visa classes; H-1B only.
- Why: E-3 (Australians) and H-1B1 (Chile, Singapore) are not the path for most F-1 students; including them would overstate sponsorship.
- Evidence: PRECHECKS.md section (a): H-1B is about 97.5% of certified rows.
- Tradeoff or risk: A Singaporean or Chilean student would miss H-1B1 history. Text2SQL can still answer about all classes.

### D-019: FEIN used at build time only, dropped from the shipped DB
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Use `employer_fein` only while building company families, then drop it from the shipped DB. The runtime authorizer still denies any column named `employer_fein`.
- Options considered: keep FEIN and block it with the authorizer; drop it after linking; both.
- Why: Defense in depth: data that is not shipped cannot leak. Saves space too.
- Evidence: PRECHECKS.md section (a) (FEIN missing for FY2023 anyway).
- Tradeoff or risk: Families cannot be rebuilt from the shipped DB alone; the offline build must keep the raw data.

### D-020: LCA harmonization rules
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Map headers by name; rename `H-1B_DEPENDENT` to `H_1B_DEPENDENT`; missing columns become NULL; load all statuses, dedup by case number keeping the latest file, then keep Certified; derive fiscal year from decision date; add `soc6`; treat empty and "N/A" wage level as unknown.
- Options considered: load each file as is (feasibility approach); dedup within a fiscal year only; dedup across all files with latest status winning.
- Why: The FY2023 Q2 file is cumulative and repeats all of Q1, which double counts 87,287 certified cases (17% of FY2023) and would fake a falling trend. Later files can carry a newer status for an older case.
- Evidence: PRECHECKS.md section (a); results/precheck_lca_values.json; results/precheck_lca_slim.json.
- Tradeoff or risk: "Latest status wins" drops a case certified in one year and withdrawn later; this is consistent with D-028 but could undercount willingness to sponsor.

### D-021: Tech stack
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Python 3.12, FastAPI, Jinja2 server-rendered page with a little vanilla JavaScript, stdlib sqlite3, LiteLLM, NumPy, Vega-Lite via vega-embed, pytest.
- Options considered: Streamlit; Gradio; FastAPI with a React frontend; FastAPI with server-rendered HTML.
- Why: One small image, full control over the mobile layout and footer, easy to test, and nothing a grader must install.
- Evidence: none yet.
- Tradeoff or risk: More HTML and CSS to write by hand than with Streamlit.

### D-022: Routing in plain code, LLM writes the card
- Date: 2026-12-02
- Status: SUPERSEDED
- Status change: 2026-12-02, PROPOSED to SUPERSEDED. Replaced by D-030 (hybrid orchestrator).
- Decision: The branch-to-tools routing from the spec is plain Python (`router.py`). The LLM's role is the card writer, which turns tool results into the student-facing explanation and the "ask the recruiter" question.
- Options considered: LLM tool-calling orchestrator that re-derives the same routes; plain-code router plus LLM card writer; LLM orchestrator that only chooses optional extra tools, with the code route as a guardrail.
- Why: The spec's routing is fully deterministic. An LLM that repeats an if/else would be decorative and adds cost and a failure point.
- Evidence: PLAN.md section 5.
- Tradeoff or risk: If the class rubric expects an LLM orchestrator, this covers it less directly. Needs Valentina's decision.

### D-023: How the database is kept read-only
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Open SQLite with `mode=ro&immutable=1`, set `PRAGMA query_only=ON`, install a `sqlite3` authorizer that allows only SELECT and READ on whitelisted tables and columns, and for Text2SQL also validate a single SELECT and force a row LIMIT.
- Options considered: file permissions only; read-only URI only; layered checks.
- Why: Each layer is simple and testable; together they cover writes, PRAGMA, ATTACH, and FEIN.
- Evidence: none yet (tests in Phase 1).
- Tradeoff or risk: The authorizer whitelist must be updated when a table is added.

### D-024: Dynamic reasoning effort policy
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina; Phase 3 comparison added in D-040.
- Decision: Use `reasoning_effort="low"` for the classifier and critic when the rule pre-scan finds a hard block or an explicit welcome or rejection phrase; otherwise `"high"`. Show the level on the card.
- Options considered: always high; always low; decide after a cheap first LLM pass; decide from the rule pre-scan.
- Why: The pre-scan is free and already runs first. Clear cases do not need deep thinking; silent and ambiguous ones do.
- Evidence: none yet (Phase 3 compares low vs high on the eval set).
- Tradeoff or risk: A misleading keyword hit could send a tricky posting to low effort; the 3-run check and critic still apply.

### D-025: Charts with Vega-Lite; LLM-chosen chart only in Text2SQL answers
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Trend and alternatives charts are Vega-Lite specs built in code from fixed SQL. Text2SQL answers may include a chart spec chosen by the LLM from a whitelist (bar or line over the result columns), validated before rendering.
- Options considered: code-built charts only; LLM-generated charts everywhere; code-built plus LLM chart for follow-ups.
- Why: The card must be reliable (D-008), but code-built charts alone would make "generating charts" a decorative class concept.
- Evidence: PLAN.md section 5.
- Tradeoff or risk: More validation code; a poor chart choice in a follow-up is possible. Needs Valentina's decision.

### D-026: How the app talks about the H-1B fees
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina; lottery wording added in D-041.
- Decision: The guidance card says the $100,000 payment is blocked by courts and not being collected, that it never applied to an approved F-1 to H-1B change of status inside the US, and that a separate $103,265 cap-subject fee is proposed but not final, each with source and fetch date. Re-check before freezing the RAG corpus in Phase 5 and before submission.
- Options considered: omit fees; describe the 2025 proclamation only; describe current status with dates.
- Why: Status as of 2026-12-02 from USCIS, the White House, the Federal Register, and court dockets.
- Evidence: PRECHECKS.md section (b).
- Tradeoff or risk: The 9th Circuit appeal (argument March 2027) or a final $103,265 rule could change the answer after submission.

### D-027: A silent posting is never OPEN on history alone
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: For silent postings, the best possible verdict is OPEN WITH RISK, even with strong entry-level H-1B history; weak or no history gives UNCLEAR.
- Options considered: allow OPEN for silent postings with strong history; cap at OPEN WITH RISK.
- Why: The spec says "when unsure, say UNCLEAR, never OPEN", and LCA history shows past sponsorship, not this role's policy.
- Evidence: none yet.
- Tradeoff or risk: Some truly open roles will show as OPEN WITH RISK. Needs Valentina's decision (PLAN.md open question 3).

### D-028: Keep excluding Certified-Withdrawn filings
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Count only `Certified` LCAs, as in feasibility.
- Options considered: Certified only; Certified plus Certified-Withdrawn.
- Why: Keeps "certified" meaning simple and matches feasibility numbers.
- Evidence: feasibility/REPORT.md, Test 1 (36,430 Certified-Withdrawn rows in FY2026 alone).
- Tradeoff or risk: Certified-Withdrawn still shows willingness to sponsor; excluding it slightly undercounts.

### D-029: Slim column set for the shipped DB
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Ship about 21 columns (those used by the card, trend, alternatives, matcher, and Text2SQL) with 4 indexes and an `employers` table, targeting about 0.65 GB for FY2023 to FY2026.
- Options considered: all 32 feasibility columns (about 1.0 GB); slim set (about 0.65 GB); pre-aggregated tables only (smallest, but breaks Text2SQL).
- Why: Smaller image and faster builds with no feature loss.
- Evidence: PRECHECKS.md section (a); scripts/precheck_lca_slim.py.
- Tradeoff or risk: Text2SQL cannot answer about dropped columns (for example, employer city, H-1B dependent flag). Easy to add back.

### D-030: Hybrid orchestrator (code route as guardrail, LLM adds optional tools)
- Date: 2026-12-02
- Status: ACCEPTED
- Supersedes: D-022
- Decision: A plain-code router (`app/pipeline/router.py`) always runs the required tool route for each branch. After that, an LLM orchestrator with tool calling (`app/pipeline/orchestrator.py`) may call OPTIONAL extra tools from a fixed list, for example the same role in a nearby state, a comparison with a company the student names, or an extra history slice. It cannot skip or override the required route or the verdict combiner. Every optional tool call is logged with whether it changed the card, and evals report that rate honestly.
- Options considered: plain-code router plus LLM card writer (D-022); LLM tool-calling orchestrator that re-derives the routes; hybrid with the code route as guardrail.
- Why: Keeps the required route reliable and testable while giving the orchestrator a real job instead of repeating an if/else.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Extra LLM call and latency per request. If optional tools rarely change the card, evals must say so.

### D-031: Verdict for no_sponsorship_now_or_future depends on the student's status
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: For a posting that says no sponsorship now or in the future: a CPT internship gets OPEN WITH RISK with a return-offer warning. An OPT or STEM OPT full-time role gets OPEN WITH RISK with a "short-term only" tag and this meaning: "You could start on OPT, but they say they will not sponsor, so the job would likely end when OPT ends."
- Options considered: always CLOSED; always OPEN WITH RISK; depends on status and role type.
- Why: The student can legally start on CPT or OPT, so CLOSED would be wrong, but the long-term path is blocked and the card must say so plainly.
- Evidence: Valentina's Phase 0 review, 2026-12-02 (answers PLAN.md open question 3).
- Tradeoff or risk: Students may read OPEN WITH RISK as hopeful; the tag and warning text must be prominent.

### D-032: History strength note under every OPEN WITH RISK verdict
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Under every OPEN WITH RISK verdict, show one line on history strength: "strong entry-level history", "some history", or "weak or no history". Thresholds are set in code from the LCA history tool and tested.
- Options considered: show the note only for silent postings; show it under every OPEN WITH RISK.
- Why: The same verdict covers very different situations; one line tells the student which one they are in.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Thresholds are a judgment call; they must be documented and kept stable for evals.

### D-033: Varied consistency runs
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Each of the 3 classifier runs uses a different few-shot set or example order, fixed per run index and drawn only from the few-shot pool (never from eval rows). Phase 3 reports how often runs disagree and whether disagreement predicts errors. If runs almost never disagree, the report says so and we consider 1 run plus the critic.
- Options considered: 3 identical runs; 3 runs with different few-shot sets or order; 1 run plus critic.
- Why: Identical prompts at fixed sampling settings tend to agree, which would make the consistency check decorative.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Three prompt variants to maintain; a weak variant could add noise instead of signal.

### D-034: RAG retrieval runs after the classifier
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Guidance retrieval runs after the classifier. The query includes the category, the student's situation, and the role type. Skip retrieval for CLOSED unless the card needs a source (for example a citizenship or clearance rule).
- Options considered: retrieve in parallel with the classifier using the raw posting; retrieve after the classifier with a built query.
- Why: A query built from the category and situation finds the relevant guidance; the raw posting does not. Skipping CLOSED saves a call.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Adds one embedding call to the critical path (about 0.2 to 0.5 seconds).

### D-035: README claims only concepts that are clearly real
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: After Phase 5, the README claims only the class concepts that are clearly real in the app (target 9 or 10). "Inspecting reasoning tokens" is claimed only if at least one prompt change is documented as driven by thought summaries. PLAN.md keeps the full honest table.
- Options considered: claim every concept in the spec list; claim only real ones.
- Why: Honesty with graders; a weak claim hurts more than a missing one.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: A shorter concept list in the README.

### D-036: Run expensive eval comparisons before Dec 31, 2026
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Run all expensive eval comparisons (model, effort, consistency, critic ablations) before Dec 31, 2026, when 3.8 Flash prices double. The eval runner paces requests to stay under the Gemini API Tier 1 spend limit ($10 per 10 minutes).
- Options considered: run evals whenever ready; front-load the expensive comparisons.
- Why: Same work at half price, and pacing avoids 429 errors mid-run.
- Evidence: PRECHECKS.md section (c).
- Tradeoff or risk: Puts time pressure on Phases 2 and 3.

### D-037: Develop and eval on the Gemini API key, run production on Vertex (Agent Platform)
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina with the additions in D-043.
- Decision: Develop and run evals on the Gemini API key (`gemini/` route). Deploy production on Vertex (now called Gemini Enterprise Agent Platform) through LiteLLM's `vertex_ai/` route with `vertex_location: global`, project `valentinas-project-ieor4570`, authenticated by the Cloud Run service account (no API key, no secret value). Before submission, re-run a small smoke slice of the eval set on the Vertex route and compare. If accepted, D-012 can be closed by a new entry.
- Options considered: Gemini API key everywhere; Vertex everywhere; Gemini API for dev and evals, Vertex for production.
- Why: All four models are on the Vertex `global` endpoint at the same prices as the Gemini API; LiteLLM's `vertex_ai/` route uses the same reasoning_effort to thinking-level code and returns thought summaries; production then holds no API key at all; the eval runner keeps the simple key-based route.
- Evidence: PRECHECKS.md section (f).
- Tradeoff or risk: Evals and production run on different endpoints (same model IDs, so a small risk only; covered by the smoke slice). The models are pay-as-you-go only on `global`, `us`, and `eu`; a single region such as `us-central1` will not work, and `us`/`eu` cost 10% more. Vertex billing goes to the GCP project instead of the Gemini API Tier 1 account. Availability is from docs only; Valentina must confirm with the commands in PRECHECKS.md section (f). D-017 still holds: config.yaml is still mounted from Secret Manager, it just does not need an API key in production.

### D-038: Smoke-test deploy at the start of Phase 1
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Early in Phase 1, deploy a hello-world FastAPI app that opens the baked-in DB read-only and returns one count, through the real `cloudbuild.yaml` with the Cloud Storage copy step and the real Secret Manager mount. Re-run it with the full DB at the end of Phase 1. Planned in PLAN.md section 8; not built in Phase 0.
- Options considered: deploy at the end; smoke deploy early.
- Why: Finds IAM, bucket, trigger, and secret problems while the app is tiny.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Valentina must set up GCP pieces before Phase 1 work can finish (list in PLAN.md section 8).

### D-039: Model choice decided by Phase 2 evals, with flash-lite tested for the classifier runs
- Date: 2026-12-02
- Status: ACCEPTED
- Supersedes: D-013
- Decision: Use `gemini-3.8-flash` for now. Phase 2 evals decide between `gemini-3.8-flash` and `gemini-4-hydrogen`. Also test `gemini-3.5-flash-lite` for the 3 classifier runs; if its accuracy is close, use it there to cut cost and keep the stronger model for the critic and card. Fallback stays `gemini-3.6-flash`.
- Options considered: as in D-013.
- Why: Valentina accepted D-013 with these changes in her Phase 0 review.
- Evidence: PRECHECKS.md section (c); 3.5 Flash-Lite is $0.30 / $2.50 per 1M tokens, defaults to minimal thinking, and is pitched for classification.
- Tradeoff or risk: "Close" must be defined before the run (PLAN.md section 7). Mixing models makes cost and latency reports slightly more complex. 3.5 Flash-Lite accepts `minimal`, unlike 3.8 Flash, so the effort settings differ per model.

### D-040: Phase 3 compares low vs high reasoning effort on the same eval rows
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Phase 3 runs the classifier at low and at high effort on the same eval rows and reports accuracy, cost, and latency for each, plus the dynamic policy from D-024. Adds to D-024; does not replace it.
- Options considered: report the dynamic policy only; compare all three.
- Why: Valentina's change on accepting D-024.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Doubles classifier eval cost for that run; must happen before Dec 31 (D-036).

### D-041: Card explains that entry-level filings do not mean good lottery odds
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Feature A (the guidance card) says plainly that an employer filing entry-level H-1Bs does not mean good lottery odds for an entry-level candidate, because the lottery is now weighted by wage level: Level I offers were only 17.8% of FY2027 selections. Adds to D-026; does not replace it.
- Options considered: fee wording only (D-026); fee wording plus the lottery point.
- Why: Valentina's change on accepting D-026. Without it, "strong entry-level history" can read as "good odds".
- Evidence: Proclamation 11069 of September 18, 2026, 91 FR 60497 (Federal Register, September 23, 2026): "those corresponding with the lowest wage level accounted for only 17.8 percent." The weighted selection rule is 90 FR 60864 (December 29, 2025).
- Tradeoff or risk: The figure comes from a proclamation, not a USCIS statistics page; re-check before freezing the corpus in Phase 5.

### D-042: Guidance corpus uses public DHS, USCIS, and ICE pages if Columbia ISSO needs a login
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: If Columbia ISSO pages require a login, the RAG corpus uses only public DHS, USCIS, and ICE (Study in the States) pages. Public ISSO pages may be used if they need no login.
- Options considered: include ISSO pages behind login; public government pages only.
- Why: Answers PLAN.md open question 6. The corpus must be fetched offline without credentials, and the app never downloads from government sites at runtime.
- Evidence: Valentina's Phase 0 review, 2026-12-02.
- Tradeoff or risk: Loses Columbia-specific advice (for example ISSO processing times).

### D-043: Additions to D-037 (Vertex in production)
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Valentina accepted D-037 with five additions:
  1. The Cloud Run runtime service account `can-i-apply-run@valentinas-project-ieor4570.iam.gserviceaccount.com` has `roles/aiplatform.user` on the project. Done by Valentina on 2026-12-02 (condition None).
  2. The Phase 1 smoke-test app also makes one tiny Vertex chat call (`gemini-3.8-flash`, `vertex_location: global`) and one `gemini-embedding-2` call, and `/healthz` shows whether both succeeded.
  3. Embedding check: embed the same 3 test sentences through the `gemini/` route and the `vertex_ai/` route and report the cosine similarity of each pair. If any pair is below 0.999, the corpus is embedded through Vertex instead (so stored vectors and query vectors come from the same route). This runs as one command in Cloud Shell: Vertex through Application Default Credentials, the Gemini key from the gitignored `config.yaml`.
  4. Smoke slice before submission (Phase 7): 20 eval rows with at least one row per label plus the Grainger posting, run on both routes. Pass = at least 19 of 20 rows get the same label on both routes, and total cost on Vertex is within 10% of the Gemini API run.
  5. Check whether `config.yaml` holds any secret in production. Answer: no. On Vertex with the service account it holds only the route, model names, project ID, location, price table, and file paths; none of these is a credential. See D-045 for the proposal that follows from this.
- Options considered: as in D-037.
- Why: Valentina's review of D-037, 2026-12-02.
- Evidence: PRECHECKS.md section (f). Smoke app and embedding check script in the Phase 1 pull request.
- Tradeoff or risk: The smoke slice is small; 19 of 20 can pass by luck on a weak route. It is a sanity check, not a full eval.

### D-044: LLM route: Gemini API key for dev and evals, Vertex global with the service account for production
- Date: 2026-12-02
- Status: ACCEPTED
- Supersedes: D-012
- Decision: Development and eval runs use the Gemini API key through LiteLLM's `gemini/` route (paid Tier 1). The deployed app uses LiteLLM's `vertex_ai/` route with `vertex_location: global` in project `valentinas-project-ieor4570`, authenticated by the Cloud Run runtime service account, with no API key.
- Options considered: Gemini API key everywhere; Vertex everywhere; split as above.
- Why: Closes D-012 now that D-037 is accepted.
- Evidence: D-037, D-043, PRECHECKS.md sections (c) and (f).
- Tradeoff or risk: Two routes to keep equivalent; covered by the embedding check and the smoke slice in D-043.

### D-045: Ship a non-secret production config file inside the image instead of a Secret Manager mount
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Because the production config holds no secret (D-043 item 5), ship it as a committed file, `config.prod.yaml`, copied into the image. The app reads the first file that exists from a fixed list in code: `/secrets/config.yaml`, `./config.yaml`, `./config.prod.yaml`. The image never contains `config.yaml` (it is gitignored and excluded by `.dockerignore`), so on Cloud Run the in-image `config.prod.yaml` is used. The dev and eval Gemini key stays only in the local, gitignored `config.yaml`. The app refuses to start if the in-image file contains any field that looks like a credential, and a pytest checks the same. If accepted, this supersedes D-017; if not, the smoke deploy switches back to the Secret Manager mount with one changed line in `cloudbuild.yaml`.
- Options considered: keep the Secret Manager mount for a config with no secret (D-017); in-image config file; environment variables (ruled out by the spec).
- Why: Still a file, no environment variables. Removes one secret, one IAM grant (Secret Accessor), and a deploy flag. Config changes are reviewed in Git like code, and every revision has the exact config it was built with.
- Evidence: D-043 item 5.
- Tradeoff or risk: Changing a setting needs a rebuild instead of a new secret version. If a secret is ever needed in production again, it must go back to Secret Manager (D-017), never into `config.prod.yaml`. The project ID becomes visible in the repo; it is an identifier, not a credential.

### D-046: Smoke LLM checks run once at startup, not on every /healthz request
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: The app makes the one Vertex chat call and the one embedding call from D-043 once, in a background thread at startup, and `/healthz` shows the cached result (`llm_check.status`, `chat_ok`, `embedding_ok`, latency, error class name). A failed LLM check does not make `/healthz` fail; `ok` covers the DB and config only. Turned on by `smoke.llm_check_on_startup` in `config.prod.yaml`, off in the local example.
- Options considered: call the LLM on every `/healthz` request; call once at startup and cache; separate admin endpoint.
- Why: `/healthz` is public. Calling a paid API on every hit would let anyone run up cost, and a slow model call should not mark the container unhealthy.
- Evidence: `app/smoke.py`, `app/main.py`, `tests/test_app.py`. Local container run without credentials: both checks report `APIConnectionError` and the app stays up.
- Tradeoff or risk: The result reflects the moment the instance started. Each new instance makes two tiny calls (well under one cent).

### D-047: Company family rules
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina with a review sample; see D-057.
- Decision: Families are built offline (`offline/families.py`) in three steps. (1) FEIN: names are linked only when their most used FEIN is the same (a FEIN that is the main FEIN of more than 10 names is ignored as bad data). (2) Big filer prefix: a name whose words start with the full normalized name of an employer with at least 100 certified H-1B filings joins that employer ("deloitte consulting" joins "deloitte"). A one-word head must be at least 4 letters, not on a list of generic words (american, global, data, meta, ...), and shared as a first word by at most 20 names. (3) Manual fixes in `data/family_overrides.yaml`: 18 named brands (Amazon, Citi, JPMorgan Chase, Bank of America, Disney, Warner Bros. Discovery, PwC, Grainger, ...) and a `keep_separate` list for look-alikes and bad links (Apple Tree Dental, Tesla Dentistry, Waymo, The Citadel, Tata Technologies, ...). The family name is the override name or the biggest member's name.
- Options considered: FEIN only; any shared FEIN (first try); first-word grouping for every name; LLM grouping; the three steps above.
- Why: Any-shared-FEIN linking merged Chewy into Siemens and a law firm into Tech Mahindra because of a single stray row. First-word grouping merged "American Express" with "American Airlines". The chosen rules are conservative and every manual fix is visible in one reviewed file.
- Evidence: `results/build_fy2023-2026-v1.json` (`families`, `top_families`), `tests/test_families.py`. 4-year DB: 125,096 employer names in 119,904 families, 3,867 with more than one name.
- Tradeoff or risk: Real acquisitions with a different FEIN and no shared name (Xilinx and AMD, Cruise and GM, Kaleidoscope and Infosys) stay separate unless added to the overrides. Small unrelated names can still slip into a big family through a prefix; the student sees the member list and can confirm.

### D-048: Matcher returns a family, aliases first, "not found" below 0.6 confidence
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina with a test on 20 new names; see D-057.
- Decision: `app/data/matcher.py` checks `data/aliases.yaml` first (41 aliases such as Citi, BofA, JPM, NYT, EY, AWS, Facebook, TCS, Grainger), then scores legal entities as in feasibility but uses the family's H-1B filings as the popularity prior and reports the family with its top 8 entities. The runner-up is the best candidate from another family. Confidence below 0.6 returns `status: not_found` (history becomes UNCLEAR), with the closest name for display only. The LLM tie-breaker is left for Phase 4.
- Options considered: keep feasibility's best-entity answer; threshold 0.5 or 0.7; always call the LLM tie-breaker.
- Why: Feasibility's two wrong answers had confidence 0.46 and 0.56, and every right answer was at 0.74 or more, so 0.6 separates them. Aliases fix abbreviations no fuzzy score can.
- Evidence: `tests/test_real_db.py::test_matcher_regression`: 30 of 30 feasibility names plus 9 aliases match the right family on both the FY2026 and 4-year DBs; two invented names return `not_found`.
- Tradeoff or risk: A real but tiny employer typed with a typo may come back "not found". Aliases must be maintained by hand.

### D-049: History queries and history strength thresholds
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina for now; thresholds change only in Phase 2 with a new entry; see D-057.
- Decision: `app/data/history.py` uses fixed SQL over certified H-1B rows of one family and returns, per fiscal year and in total: filings (LCAs), worker positions, Level I filings, new employment filings (`new_employment > 0`), and Level I new employment filings, for four slices: all roles, same role family (a list of `soc6` codes), same state, same role family and state. History strength (D-032): "strong entry-level history" if, in the last 2 fiscal years in the DB, there are at least 10 Level I filings and at least 5 of them are new employment; else "some history" if there are at least 3 H-1B filings in all years; else "weak or no history" (also when the employer is not found). The scope is the role family when one is given, otherwise all roles. The card wording "No H-1B record does not mean ..." is a constant in the same file.
- Options considered: one total; filings only; thresholds on all years; thresholds on share of Level I.
- Why: Recent Level I new-employment filings are the closest signal to "they sponsored someone like me lately". Counts are easier to explain than shares.
- Evidence: `tests/test_history.py` (edges of every threshold), `tests/test_real_db.py::test_history_matches_independent_count` (fixed SQL equals a plain Python count for Grainger, Deloitte, Palantir, Airbnb). Example on the 4-year DB: Google data scientists (15-2051) in total get "some history" (5 Level I filings in FY2025 to FY2026), Deloitte software developers (15-1252) "strong".
- Tradeoff or risk: The thresholds are judgment calls; Phase 2 evals may suggest changes. On the FY2026-only DB "recent" is one year, so labels differ from the 4-year DB.

### D-050: DB file names and gzip in Cloud Storage
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: The bucket holds gzipped DBs with a version in the name: `lca-fy2026-v1.db.gz` (smoke, 41 MB, 154 MB unzipped) and `lca-fy2023-2026-v1.db.gz` (151 MB, 601 MB unzipped). `data/DB_VERSION` has the object name and the SHA-256 of the unzipped DB. `cloudbuild.yaml` copies the object, unzips it to `data/lca.db`, and fails unless the SHA-256 matches. `offline/package_db.py` writes both files; gzip has no timestamp, so the same DB always gives the same object.
- Options considered: upload the raw `.db` (D-016 as written); gzip.
- Why: 4 times smaller to upload and to copy in every build. The check is on the file that ships, not on the archive.
- Evidence: `offline/package_db.py`, `data/DB_VERSION`, `cloudbuild.yaml`; local simulation of the copy, unzip, and check step passed.
- Tradeoff or risk: One more step (gunzip, about 5 seconds) in each build.

### D-051: Count a case as certified if it was ever certified (alternative to part of D-020)
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: Not applied. The Phase 1 DB follows D-020 ("latest status wins"). This entry proposes changing that one rule: keep one row per case number, taken from the latest file in which the case was Certified, even if a later file marks it "Certified - Withdrawn". If accepted, it supersedes the "latest status wins" part of D-020 and the DB is rebuilt (one command, under a minute).
- Options considered: latest status wins (D-020, current); ever certified, counted once.
- Why: Under D-020 every dropped case is one that a later file marks "Certified - Withdrawn", and older years have had more time to be withdrawn. Dropped share by fiscal year: FY2023 4.5% (22,554), FY2024 3.2% (16,624), FY2025 2.4% (13,223), FY2026 0%. This tilts every Feature C trend upward, which is the kind of fake trend D-020 was meant to prevent. Ever-certified counts match PRECHECKS.md exactly (500,972 / 514,896 / 552,026 / 505,314).
- Evidence: staging DB query in the Phase 1 report; `results/build_fy2023-2026-v1.json` (`certified_somewhere_but_latest_not_certified`: 52,401).
- Tradeoff or risk: Includes LCAs the employer later withdrew. D-028 (exclude rows whose status is Certified-Withdrawn) would then apply only to cases never seen as plain Certified.

### D-052: Shipped DB schema
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Table `lca` has 23 columns: the D-029 slim set with `fiscal_year` as an integer (2026, not "FY2026"), plus `soc6` and `family_id`. Extra tables: `families` (id, name, entity count, filings, H-1B filings, how it was formed), `employers` (normalized name, display name, family, filings), `aliases`, and `meta` (build tag, years, row count, build time, SQLite version). Indexes: (family_id, fiscal_year), (soc6, worksite_state, fiscal_year), employer_name_norm, fiscal_year. No FEIN column anywhere; the build asserts this.
- Options considered: as D-029; add pre-aggregated tables now.
- Why: Everything Phases 1 to 5 need, with the family join done once at build time.
- Evidence: `offline/build_db.py`, `tests/test_build_dedup.py`, `tests/test_permissions.py::test_real_db_has_no_fein_column`.
- Tradeoff or risk: Changing the families means a rebuild and a new DB version.

### D-053: Cloud Run and Cloud Build settings for the smoke deploy
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Service `can-i-apply` in `us-east1`; image `us-east1-docker.pkg.dev/valentinas-project-ieor4570/can-i-apply/app:<BUILD_ID>` (plus `latest`); runtime service account `can-i-apply-run`; second-generation environment, 1 vCPU, 1 GiB, at most 3 instances, public. The container runs as a non-root user with the app files read-only and one uvicorn worker. `cloudbuild.yaml` sets `options.logging: CLOUD_LOGGING_ONLY` (required because the trigger runs as the user-managed build service account). Manual runs use the existing trigger: `gcloud builds triggers run deploy-main --branch=<branch>` (or `--sha=<commit>`), so no source upload and no extra bucket permission is needed.
- Options considered: `gcloud builds submit` from Cloud Shell (needs the build service account to read the Cloud Build source bucket); trigger run.
- Why: Uses exactly the setup Valentina already made; names as given, nothing renamed.
- Evidence: `cloudbuild.yaml`, `Dockerfile`; local Docker build and run passed (image 1.15 GB with the FY2026 DB).
- Tradeoff or risk: `max-instances=3` caps cost but could queue requests under a grader rush; easy to raise. A university organization policy could block public access (`allUsers`); the deploy step would then warn.

### D-054: Pinned dependency versions
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Runtime: fastapi 0.165.0, uvicorn 0.55.0, PyYAML 6.0.3, rapidfuzz 3.14.7, litellm 1.112.1, google-auth 2.63.2. Build and tests: python-calamine 0.10.0, pytest 9.2.0. Base image `python:3.12-slim`.
- Options considered: unpinned; pinned.
- Why: Repeatable builds; LiteLLM changes often. PyYAML must be at least 6.0.3 for LiteLLM 1.112.1.
- Evidence: `requirements.txt`, `requirements-dev.txt`.
- Tradeoff or risk: Pins need occasional manual updates.

### D-055: Details of the read-only access layer
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: Adds to D-023. The authorizer denies (raises an error, rather than silently returning NULL) any read of `employer_fein`, any table not on the whitelist (including `sqlite_master`), transactions, and functions such as `load_extension`. `SELECT *` on a table that has a FEIN column therefore fails. Every query helper caps rows at `data.max_rows` (1000) and a caller cannot raise it. One read-only connection per thread.
- Options considered: SQLITE_IGNORE for FEIN (returns NULL); DENY.
- Why: A loud error is easier to catch in tests and logs than a silent NULL.
- Evidence: `app/data/db.py`, `tests/test_permissions.py` (19 denied statements, file bytes unchanged after attempted writes).
- Tradeoff or risk: Text2SQL (Phase 4) must avoid `SELECT *` only if a FEIN column ever comes back; today it cannot.

### D-056: How the embedding route check compares vectors
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
- Decision: `scripts/check_embedding_routes.py` sends the same 3 sentences with default settings (no dimension or task type override) to `gemini/gemini-embedding-2` and `vertex_ai/gemini-embedding-2` and computes the cosine of each pair. A dimension mismatch counts as a fail. Output goes to the screen and `results/embedding_route_check.json`.
- Options considered: compare only dimensions; compare cosine at default settings; also test reduced dimensions.
- Why: Implements D-043 item 3 with the settings Phase 5 will use unless changed.
- Evidence: `scripts/check_embedding_routes.py`. Not run here (no Gemini key or GCP credentials).
- Tradeoff or risk: If Phase 5 changes the dimension or task type, re-run the check with those settings.

### D-057: Valentina's Phase 1 review conditions
- Date: 2026-12-02
- Status: ACCEPTED
- Decision: Recorded as Valentina stated them in her Phase 1 review. (1) D-047 accepted, with `results/family_sample.md`: a random sample of 25 families with more than one name (fixed seed, stated), each with member names and filing counts, so she can check for bad merges by eye. Anything she flags later becomes a new entry in `data/family_overrides.yaml`. (2) D-048 accepted, with a test of the 0.6 cutoff on 20 new company names never used in any earlier test (small companies, startups, media, consulting, and 3 invented names), reporting accuracy and confidence for each; if 0.6 fails on the new set, a new cutoff is proposed as PROPOSED. (3) D-049 accepted for now, with a report of how many (family, role family) combinations fall in each history strength bucket on the 4-year DB; thresholds change only in Phase 2 with a new logged entry. (4) D-051 stays PROPOSED until she decides, before she uploads the 4-year DB (she uploads once), so the store DB files are not regenerated until then. (5) Eval data prep without labels: `data/examples/real_sentences.csv` (header only), `data/examples/postings/` for full postings, `scripts/validate_examples.py` with a test, and unlabeled candidate sentences from the feasibility Test 4 postings in `data/examples/candidates_unlabeled.csv`, including EEO boilerplate.
- Options considered: as stated by Valentina.
- Why: Her review of Phase 1.
- Evidence: D-047, D-048, D-049, D-051; results in D-058 to D-063.
- Tradeoff or risk: none beyond the entries it references.

### D-058: Family sample method, and what it shows
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: `scripts/family_sample.py` draws 25 of the 3,868 families with more than one name in the `families` table of the 4-year DB with `random.Random(42).sample` over families ordered by `family_id`, lists them by filings, and shows every member name with its filings and H-1B filings in `results/family_sample.md`. No override was added: flags come from Valentina. One likely bad merge in the sample, for her to confirm: family 1133 "KINGSTON TECHNOLOGIES INC" (joined by the big-filer prefix rule) also holds Kingston Infrastructure Partners, Kingston Alliance, Kingston Petroleum and Kingston Brass (7 filings in total). Two debatable ones: Vanderbilt University with Vanderbilt University Medical Center (separate employers since 2016), and Moelis & Company with Moelis Asset Management (1 filing).
- Options considered: seed 42; a different seed; sample weighted by filings (would show mostly big families already covered by overrides).
- Why: A uniform sample shows what the rules do to ordinary families, not just the famous ones.
- Evidence: `results/family_sample.md`, `scripts/family_sample.py`.
- Tradeoff or risk: 25 of 3,868 can miss rare bad merges. D-047 reported 3,867 such families from the build report; the `families` table count is 3,868 (one family is counted differently by the build report; no effect on matching).

### D-059: Keep the 0.6 "not found" cutoff after the 20-name test
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: Keep `NOT_FOUND_BELOW = 0.6`. On 20 new names (`scripts/check_matcher_cutoff.py`, `results/matcher_cutoff_check.md`) the matcher is right on 16 of 20. All 3 invented names return "not found" (confidence 0.33 to 0.44). 3 real filers return "not found" because their legal name differs from the brand (Rippling files as People Center, Inc.; The Washington Post as WP Company LLC; Conde Nast as Advance Magazine Publishers Inc.); confidence 0.36 to 0.50. One answer is wrong above the cutoff: "Peloton" gives Peloton Group, LLC (17 H-1B filings) at 0.72 instead of Peloton Interactive, Inc. (258), because "Peloton Group" normalizes to exactly "peloton". Across these 20 names and the 30 earlier regression names, every correct answer has confidence 0.74 or more and every "not found" is 0.50 or less.
- Options considered: keep 0.6; raise to 0.73 (turns the Peloton error into "not found" but sits 0.01 under NBCUniversal's correct 0.74, so it is fitted to one example); raise to 0.75 (also drops NBCUniversal).
- Why: The cutoff does its job, separating names with no real match from names with one. The Peloton error is a ranking problem (an exact match on a tiny filer beats a prefix match on a much bigger one) that no cutoff fixes cleanly; D-060 fixes the misses and the Peloton case directly.
- Evidence: `results/matcher_cutoff_check.md` and `.json`.
- Tradeoff or risk: Other small filers whose name normalizes to a famous brand can still win over the famous company; the student sees the matched legal name on the card.

### D-060: Four new aliases and d/b/a names as extra matcher keys, applied at the next DB rebuild
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: At the next rebuild (the one that follows the D-051 decision, so the 4-year DB is uploaded once), add aliases `peloton` to Peloton Interactive, `rippling` to People Center, `washington post` to WP Company, and `conde nast` to Advance Magazine Publishers; and index the brand after "d/b/a" or "dba" in a legal name as a second matcher key for the same family (342 names, 11,502 H-1B filings, for example "Fidelity Investments" and "Rippling"). The same change gives the 4 shipped rows whose whole name is a d/b/a phrase ("DBA Media LLC", "d/b/a Rinker Materials") a family; today they have none and cannot be found. Not applied now, because aliases live inside the DB.
- Options considered: aliases only; aliases plus d/b/a keys; change the normalizer itself (would change every family key and needs a full regression run).
- Why: Fixes all four errors in D-059 and a class of similar misses without touching the cutoff.
- Evidence: D-059; query on the `employers` table.
- Tradeoff or risk: A d/b/a brand shared by unrelated filers would need a keep_separate entry; the regression tests would catch known names.

### D-061: How history strength buckets were counted for D-049
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: Role families are not defined until Phase 2, so buckets were counted at two role levels plus all roles, over certified H-1B rows of the 4-year DB with the D-049 rules ("recent" = FY2025 and FY2026). Each count is (family, role) combinations with at least one H-1B filing, followed by the H-1B filings they hold. Exact 6-digit SOC: strong 1,715 (499,322 filings), some 81,571 (1,221,999), weak 197,155 (251,343); 280,441 combinations. SOC minor group (first two digits after the dash, for example 15-12 computer occupations): strong 2,088 (661,410), some 59,334 (1,142,406), weak 132,302 (168,848); 193,724 combinations. All roles (one per family): strong 2,191 (906,801), some 43,318 (979,739), weak 66,099 (86,124); 111,608 families. Families with no H-1B filing at all are "weak or no history" and are not in these counts.
- Options considered: exact SOC only; SOC minor group only; both plus all roles.
- Why: The Phase 2 role families will sit between these two levels, so the two bracket the real answer.
- Evidence: `scripts/history_buckets.py`, `results/history_buckets.md` (also shares). The all-roles count includes one group for the 4 rows with no family (D-060).
- Tradeoff or risk: Only 0.6% to 2% of combinations are "strong", but they hold 25% to 46% of all H-1B filings; most combinations are "weak" because most employers file one or two LCAs.

### D-062: D-051 check result: no third option proposed
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: D-051 stays PROPOSED for Valentina. Cases that appear only as "Certified - Withdrawn" (never plain Certified) were counted per fiscal year (`scripts/check_withdrawn.py`, `results/d051_withdrawn_check.md`): FY2023 7,354 (1.5% of D-020 certified cases), FY2024 9,534 (1.9%), FY2025 9,714 (1.8%), FY2026 12,179 (2.4%). The share rises toward recent years, not with age, so per Valentina's condition no third option is proposed. For comparison only, totals counting every case DOL ever certified (D-051 plus these) would be 508,326 / 524,430 / 561,740 / 517,493. Another 42,366 such cases were filed before FY2023 (FY2020 4,503, FY2021 12,681, FY2022 25,182) and count under no rule.
- Options considered: D-020 (shipped); D-051; every case ever certified.
- Why: A withdrawn-only row carries the withdrawal date, not the certification date, so those cases are dated by the received date in the case number (I-200-YYDDD-...). On cases with a Certified row that date gives the same fiscal year 98.4% of the time and the year before otherwise. The D-051 per-year numbers (dated by the Certified row) are confirmed: D-020 drops 4.5%, 3.2%, 2.4%, 0% of D-051's counts.
- Evidence: `results/d051_withdrawn_check.md` and `.json`.
- Tradeoff or risk: The withdrawn-only fiscal year is an estimate for about 1.6% of those cases.

### D-063: Eval data prep details
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: `scripts/validate_examples.py` checks the exact header, the allowed values Valentina listed, unique ids, and also that `id` and `text` are not empty; it prints counts per label (0 for labels with no rows) and exits 1 on any problem. `tests/test_validate_examples.py` covers good rows, every bad-value case, duplicate ids, and a wrong header. `scripts/extract_candidates.py` reads both Test 4 posting files (755 postings after removing duplicate URLs), splits each description into sentences, keeps a sentence when it mentions sponsorship, visas, OPT/CPT, work authorization, citizenship, permanent residence, clearance, export control, or EEO, E-Verify, affirmative action, pay transparency or accommodation boilerplate, and keeps the same sentence once per company. Text is copied as is except collapsed whitespace and em or en dashes written as " - " (repo rule). Keyword false positives (for example "executive sponsorship", "citizen developers") are kept as realistic distractors for labeling. `data/examples/postings/` holds a `.gitkeep` until full postings arrive; `grainger_ds_intern.txt` does not exist anywhere in the repo, the feasibility files, or the Project store, so it could not be moved and is not invented.
- Options considered: keep every repeat of boilerplate; one per company; one overall.
- Why: One per company keeps each company's own wording without 600 copies of the same EEO line.
- Evidence: `data/examples/candidates_unlabeled.csv` (98 sentences, 19 companies, 58 postings).
- Tradeoff or risk: A narrow keyword list can miss unusual phrasing; the posting text stays in the feasibility files for a later pass.

### D-064: No app path ends in "z" (Cloud Run reserved paths); the health endpoint is /health
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: The smoke health endpoint is `GET /health`, replacing `/healthz` wherever earlier entries name it (D-038, D-043, D-046). No route in the app may end in "z" (for example `/healthz`, `/readyz`, `/livez`); `tests/test_app.py::test_no_route_ends_in_z` fails the build if one is added. The smoke deploy uses commit `08a251036cc6037a428b70ebb49fb62945d49c29` on branch `cursor/smoke-fy2026-342e` (`69b2e03` plus the rename, `data/DB_VERSION` still `lca-fy2026-v1.db.gz`); the Phase 1 branch has the same rename.
- Options considered: `/health`; `/status`; keep `/healthz` (not reachable on Cloud Run).
- Why: Valentina's first smoke deploy built and deployed, but `GET /healthz` returned Google's 404 page: Cloud Run's front end answers paths ending in "z" itself, so the request never reaches the container.
- Evidence: her deploy at the `can-i-apply` service URL; local container run of the smoke commit: `/health` returns 505,314 rows and `config_source: in-image`, `/healthz` returns the app's own 404.
- Tradeoff or risk: Earlier entries still say `/healthz`; this entry is the correction (append only).

### D-065: v2 4-year database
- Date: 2026-12-02
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: The 4-year DB to upload is `lca-fy2023-2026-v2` (2,073,208 certified rows: FY2023 500,972, FY2024 514,896, FY2025 552,026, FY2026 505,314). A case is kept once, from the latest file in which it was plain Certified (D-051). Aliases `peloton`, `rippling`, `washington post`, and `conde nast` are added, and the brand after d/b/a or dba is a second matcher key (D-060). Automatic prefix merges require the same modal 2-digit NAICS code; a missing code does not merge. A family with no override name is shown as the member with the most certified filings in FY2026. Kingston Infrastructure Partners, Kingston Alliance, Kingston Petroleum, and Kingston Brass stay out of Kingston Technologies. Vanderbilt University Medical Center, including the "of Medical Center" spelling, stays out of Vanderbilt University. Moelis Asset Management stays out of Moelis. People Center stays out of the People Tech Group family so the rippling alias resolves to People Center, Inc. d/b/a Rippling. History strength buckets were regenerated with the D-061 method.
- Options considered: ship the v1 file (latest status wins); rebuild once as v2 with these rules.
- Why: The 4-year file is uploaded once. D-051 removes the withdrawal bias in older years (52,401 cases). The alias, NAICS, split, and display-name rules are the family fixes for that same rebuild.
- Evidence: `results/build_fy2023-2026-v2.json` (52,401 cases whose latest status is not Certified; 610 prefix links; 490 prefix pairs skipped for NAICS; 45 aliases; 575 d/b/a keys; 9 brands shared by more than one family, given to the family with more H-1B filings; 2 d/b/a-only names covering the 4 rows D-060 named; `rows_without_family` 0). `results/history_buckets.md`. `results/family_sample_seed43.md` (seed 43; seed 42 kept). `data/DB_VERSION`. 130 pytest tests passed. Family 166 is named Indiana University Indianapolis because that member has 137 FY2026 filings, against 89 for Indiana University, which has more filings across all years.
- Tradeoff or risk: D-060 estimated 342 d/b/a names on the v1 DB. v2 indexes every normalized brand after d/b/a or dba that is not already an employer name or an explicit alias, which is 575 keys. People Tech Group still absorbs other names that start with "people" inside NAICS 54, because its normalized name is the single word "people". Seed 43, not applied as overrides: family 166 also holds South Carolina Sea Grant Consortium (1 filing); family 34112 MAS HVAC also holds Gradian, LLC (1 filing); family 32577 Camp IHC also holds Penn Camps Inc. (2 filings). Daydream with Dahlia Labs (family 40805) is debatable.


### D-066: Smoke LLM checks run in the startup lifespan, before the app serves
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Supersedes: the background-thread part of D-046
- Decision: The one chat call and the one embedding call run inline in the FastAPI lifespan, before the app accepts requests. Each call has a 15 second timeout. Any error is caught and stored; startup still finishes and `/health` stays ok. `/health` only reads that cached result and never calls a paid API. The rest of D-046 stands: one pair of calls per instance, turned on by `smoke.llm_check_on_startup`, and a failed check does not make `/health` fail.
- Options considered: keep the background thread and turn on always-on CPU; run the calls during startup before serving; call them on the first `/health` request.
- Why: Cloud Run throttles CPU outside a request, so the background thread froze after the first response and `/health` showed `llm_check.status` of `running` for hours. Startup still has CPU, and it ends before serving, so the calls finish or time out while the instance is coming up.
- Evidence: `app/smoke.py`, `app/main.py`, `tests/test_app.py`.
- Tradeoff or risk: A cold start waits for both calls, up to about 30 seconds. The cached result is still from the moment the instance started.

### D-067: Seed 43 family review, applied on the next rebuild
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: South Carolina Sea Grant Consortium is on the `keep_separate` list so it leaves the Indiana University family (family 166 in the seed 43 sample). The shipped v2 DB is not rebuilt for this; the split is batched into the next rebuild. Families 34112 (MAS HVAC with Gradian), 32577 (Camp IHC with Penn Camps), and 40805 (Daydream with Dahlia Labs) stay as they are.
- Options considered: rebuild v2 now; record the Sea Grant split for the next rebuild and leave the other three families unchanged.
- Why: Valentina's review of the seed 43 sample on 2026-12-03. She asked for the Sea Grant split and to keep the other three.
- Evidence: `results/family_sample_seed43.md`; `data/family_overrides.yaml`; `tests/test_families.py`.
- Tradeoff or risk: Until the next rebuild, family 166 in the shipped DB still includes South Carolina Sea Grant Consortium (1 filing).

### D-068: When a rule and the LLM disagree
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: The combiner returns UNCLEAR when the pre-scan category is not silent and differs from the LLM category, including when the LLM says silent. A hard-block rule disagrees with every LLM category except citizenship_or_clearance_required. A silent pre-scan plus an LLM category is not a disagreement. The rules are a safety net and are expected to miss wordings, so the LLM category is used. If a hard-block rule fired, the verdict is forced off OPEN even when the mapping would have been OPEN.
- Options considered: treat every difference, including a silent rule against an LLM hit, as UNCLEAR; treat only hard-block conflicts as UNCLEAR; treat a silent rule plus an LLM hit as not a conflict.
- Why: The spec says disagreement becomes UNCLEAR, and keywords missed wordings in feasibility, so a rule miss must not wipe out a real LLM finding.
- Evidence: tests/test_verdict.py.
- Tradeoff or risk: A wrong LLM category on a posting the rules missed can still become OPEN or OPEN WITH RISK. The false OPEN rate measures that.

### D-069: Only employer text can close a posting
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: If the verdict would be CLOSED and the evidence source is not employer_text, the verdict becomes UNCLEAR. If either the pre-scan or the LLM found the restriction in employer text, the source is employer_text. A posting is split into a platform field only when it has an "At a glance" or "Job insights" heading and a later "Job description", "About the job", "About the role", "Responsibilities", or "What you will do" heading. Otherwise the whole posting is employer text.
- Options considered: let a platform-only citizenship line stay CLOSED; let an unknown source stay CLOSED; treat every short line as a platform field.
- Why: The spec says a restriction that comes only from a platform field is not CLOSED. An unknown source is treated the same way, so a missing source cannot close the posting.
- Evidence: tests/test_verdict.py; tests/test_prescan.py (the Grainger posting).
- Tradeoff or risk: A real citizenship line under an unrecognized heading is treated as employer text and can CLOSE. A platform badge with no heading is also treated as employer text.

### D-070: Silent posting with some history
- Date: 2026-12-03
- Status: REJECTED
- Status change: 2026-12-03, PROPOSED to REJECTED. Superseded by D-077. Valentina rejected this on 2026-12-03.
- Decision: For a silent posting, strong entry-level history and some history both map to OPEN WITH RISK. Weak or no history, a missing history label, and "not found" map to UNCLEAR. The verdict is never OPEN. This covers the middle bucket from D-032, which D-027 did not name.
- Options considered: some history is UNCLEAR; some history is OPEN WITH RISK.
- Why: D-027 forbids OPEN and reserves UNCLEAR for weak or no history. Some history is evidence, just not strong evidence, so OPEN WITH RISK matches the cap D-027 already sets for strong history.
- Evidence: tests/test_verdict.py. The dry run passes "some history" for every row and does not query the LCA database.
- Tradeoff or risk: A silent posting at an employer with only a few filings shows OPEN WITH RISK instead of UNCLEAR.

### D-071: No-sponsorship tag follows the student's situation
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: no_sponsorship_now_or_future is OPEN WITH RISK, never CLOSED (D-031). CPT uses the tag "return-offer warning" and this note: "You could do this internship on CPT, but they say they will not sponsor, so a return offer would be at risk." OPT and STEM OPT use the tag "short-term only" and the sentence in D-031. Role type does not change the verdict. CPT full-time still gets the return-offer warning, and an OPT or STEM OPT internship still gets the short-term note. A missing situation is UNCLEAR.
- Options considered: follow only the two cases named in D-031 and return UNCLEAR for the others; use one note for every situation.
- Why: D-031 says the student can legally start on CPT or OPT, so CLOSED is wrong. The two named cases keep their tags. The other combinations are the same situation with a different role type.
- Evidence: tests/test_verdict.py. D-031.
- Tradeoff or risk: The CPT sentence is proposed wording. An OPT internship gets the OPT sentence, which says the job would likely end when OPT ends.

### D-072: Preferred clearance is not a restriction
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: If the model says citizenship_or_clearance_required and mandatory is false, the combiner treats that output as silent. If a hard-block rule also fired, the two disagree and the verdict is UNCLEAR, which is not OPEN. The pre-scan does not emit a hard block for "preferred", "beneficial", "a plus", "desired", or "nice to have".
- Options considered: give preferred clearance its own category; always return UNCLEAR for preferred clearance.
- Why: The spec says clearance preferred or beneficial is not mandatory.
- Evidence: tests/test_prescan.py; tests/test_verdict.py.
- Tradeoff or risk: A posting that only prefers clearance, and is otherwise silent, follows the silent history rules, so strong history becomes OPEN WITH RISK.

### D-073: Proposed few-shot pool, not the final split
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED as temporary. Approved by Valentina. The final few-shot pool and split come from her labeled real_sentences.csv.
- Decision: evals/datasets/fewshot_pool.proposed.json holds 8 examples, the first planted=yes row of each inserted sentence in feasibility/planted.csv. Each label is no_sponsorship_now_or_future by construction, marked PROPOSED, and is not a label from Valentina. evals/datasets/fewshot_sets.json fixes three orders of those same ids: file order for run 0, reversed for run 1, rotated by 3 for run 2 (D-033). Eval rows never use those ids. The final split waits for Valentina's labels. Examples are not drawn from data/examples/real_sentences.csv or data/examples/postings/.
- Options considered: freeze a split of all 84 planted rows now; ship no pool file until labels exist; use the full posting text as the example.
- Why: D-033 needs a fixed order per run index, and the only text this phase is allowed to label by construction is planted.csv. The 8 sentences also appear in other planted rows, so a planted dry run overlaps in wording. The pool file says so.
- Evidence: evals/datasets/fewshot_pool.proposed.json; evals/datasets/fewshot_sets.json; tests/test_classifier.py.
- Tradeoff or risk: The pool has only one category until real labels arrive, so the three runs differ in order, not in category coverage. Wording overlap would overstate a planted-only score.

### D-074: How Phase 2 scores a posting
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED as temporary. Approved by Valentina. The final few-shot pool and split come from her labeled real_sentences.csv.
- Decision: The harness reads feasibility/planted.csv in place. Planted=yes gold is the inserted sentence (no_sponsorship_now_or_future, employer_text), with status proposed_by_construction. Planted=no controls are not scored. The Grainger posting is the spec row (authorized_to_work_only, platform_field). Situation is CPT when the title says intern, otherwise OPT. History strength for this posting-only eval is "some history". The LCA database is not queried. Methods are keywords only (combiner with no LLM), LLM only (combiner with an empty pre-scan), and LLM plus rules. Per-label precision and recall use the predicted category. False OPEN and false CLOSED use the combiner verdict. False CLOSED is an extra metric so a platform-field CLOSED shows up. Real and planted are scored separately, and so is evidence_source. The runner does nothing unless --dry-run or --full is passed. --full is implemented and was not run. A dry run is at most 10 rows.
- Options considered: score the old CONTRADICTION and OPEN_LIKELY labels; score controls as silent; query history for each employer during the posting eval.
- Why: The old labels are not the five categories. Controls were picked because a keyword scan missed them, and many still contain words such as citizenship inside EEO lines, so calling them silent would be a guess.
- Evidence: evals/results.md; evals/runs/20261203T062821Z-dry-run/; tests/test_eval_harness.py; tests/test_metrics.py.
- Tradeoff or risk: Gold verdicts depend on the proposed situation and history defaults. The keyword dry run uses categories the rules were written to catch. It is not a measure of the LLM.

### D-075: Bad model output and one run in this phase
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: If the classifier JSON does not match the schema, it is retried once. If it still fails, parse_error is set and the combiner returns UNCLEAR, including when a hard-block rule fired. That result is never OPEN. A quote that is not in the posting is flagged and does not by itself change the verdict. Confidence is stored and is not a threshold. Effort follows D-024: low when the pre-scan found a hard block, a rejection, or a welcome, otherwise high. Phase 2 calls one run index (default 0). The 3-run check and the critic are Phase 3 and were not run.
- Options considered: a bad quote becomes UNCLEAR; a parse failure still CLOSES when the rule found a hard block; confidence below medium becomes UNCLEAR.
- Why: The plan says invalid JSON is retried once, then the verdict is UNCLEAR. Closing on a parse failure would hide the failure. A quote check that flips the verdict needs eval evidence first.
- Evidence: tests/test_classifier.py; tests/test_verdict.py.
- Tradeoff or risk: A real hard block can show as UNCLEAR when the model returns junk. The keyword method still reports the rule verdict separately in the eval output.

### D-076: Pre-scan phrase list
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Approved by Valentina.
- Decision: The pre-scan flags, in order, mandatory citizenship or US person status, mandatory clearance (including "must be able to obtain a clearance"), and ITAR or export control only when the same sentence also says required, must, citizen, restricted, only, or "subject to". Then no-sponsorship, including the planted sentence shapes, then an explicit welcome that is not negated, then work-authorization language. EEO sentences are skipped before matching. A single letter before a period, as in U.S., is not treated as the end of a sentence.
- Options considered: reuse the feasibility phrase list unchanged; treat every ITAR or export-control mention as a hard block; treat "must be able to obtain a clearance" as preferred.
- Why: The feasibility scanner missed 10 of 42 planted rows, all of them two templates: "not eligible for visa sponsorship" and "cannot support visa sponsorship" (feasibility/results/test4_planted_summary.json). A bare export-control mention is common and should not close a posting.
- Evidence: tests/test_prescan.py; feasibility/results/test4_planted_summary.json. The keyword dry run labeled all 9 held-out planted rows no_sponsorship_now_or_future and did not CLOSE the Grainger row.
- Tradeoff or risk: "Must be able to obtain a clearance" will hard-block a posting that only wants the student to be eligible. A citizenship line in a sentence that also matches the EEO filter would be skipped.


### D-077: Silent postings are NOT MENTIONED
- Date: 2026-12-03
- Status: ACCEPTED
- Supersedes: D-027 and D-070
- Decision: Add a fifth verdict, NOT MENTIONED. Use it only when the posting is silent about sponsorship, OPT, and CPT, including preferred-clearance postings treated as silent under D-072. A silent posting is always NOT MENTIONED, whatever the company's history. History never changes this verdict. The card shows history as context, for example: "This posting doesn't mention sponsorship, OPT, or CPT. For context, this company filed N entry-level (Level I) H-1Bs for [role family] in [state] in FY2025 to FY2026." Keep the history strength line (D-032) under NOT MENTIONED. UNCLEAR stays only for real uncertainty: rule vs LLM disagreement (D-068), parse failure (D-075), inconsistent runs (D-033), a platform-only restriction that cannot close (D-069), a missing situation, or an employer not found where history was needed to choose the verdict. Weak or missing history alone does not cause UNCLEAR.
- Options considered: keep D-027 (OPEN WITH RISK when history is strong, UNCLEAR when it is weak); use NOT MENTIONED only when history is weak.
- Why: Valentina gave this directly on 2026-12-03. A silent posting is not a guess, so UNCLEAR and OPEN WITH RISK were the wrong labels. History is context for the student, not the verdict.
- Evidence: Valentina's Phase 2 review, 2026-12-03.
- Tradeoff or risk: The card has to show the history line clearly, or a student may read NOT MENTIONED as "no information" and miss a strong H-1B record.

### D-078: Labeling guide for real_sentences.csv
- Date: 2026-12-03
- Status: PROPOSED
- Decision: `data/examples/LABELING.md` is the guide for labeling `real_sentences.csv`. It uses the five label names the checker already allows. A copy is in the Project store at `docs/capstone/LABELING.md`. The id is D-078 because the store log already has D-068 through D-077 from the Phase 2 branch.
- Options considered: leave the rules only in the build spec; write a short guide next to the CSV.
- Why: The sentences still need hand labels, and the spec, the plan, and the checker use the same five names with a few wording differences the guide has to settle.
- Evidence: `data/examples/LABELING.md`; `scripts/validate_examples.py`; `tests/test_validate_examples.py`.
- Tradeoff or risk: The checker does not enforce `mandatory` by label, or the `mixed:` note. A row can pass the script and still break the guide. Two wording conflicts, with the guide's choice in parentheses: the build spec calls `citizenship_or_clearance_required` mandatory only (the file still uses that label when clearance is preferred, with `mandatory` `no`); `authorized_to_work_only` is defined as no mention of sponsorship, OPT, or CPT, while `explicitly_welcomes` is a mention of those (a sentence with both keeps the more restrictive label and a `mixed:` note). The sentence label stays `silent`. D-077's NOT MENTIONED is a verdict for a whole posting, and PLAN.md section 6 still maps `silent` to the older D-027 verdicts.

### D-079: Six sentence labels, and future wording closes the posting
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Valentina accepted this on 2026-12-03. The planted-gold sentence in this decision is superseded by D-084.
- Supersedes: D-031 for wording about the future. D-031 still supplies the CPT return-offer warning and the OPT short-term warning for no_sponsorship_offered.
- Decision: The label set is citizenship_or_clearance_required, excludes_f1_students, no_sponsorship_offered, authorized_to_work_only, explicitly_welcomes, and silent. excludes_f1_students is CLOSED. Use it when the sentence names F-1, OPT, or CPT as excluded or not supported, rules out sponsorship in the future however it is worded, or screens out candidates who need sponsorship, including hedged wording. The card says "This posting excludes students on F-1 visas (including OPT and CPT)" and quotes the sentence. A platform-only hit still cannot close (D-069). no_sponsorship_now_or_future is renamed no_sponsorship_offered and is OPEN WITH RISK, only when the sentence says sponsorship is not offered with no future wording and no F-1, OPT, or CPT. The card says the student can likely work here on OPT or CPT, but the employer will not sponsor an H-1B later, and it keeps the D-031 warnings. mandatory is yes or no only on citizenship_or_clearance_required, and na on every other label. The pre-scan keeps opt-out, F1 Query, OPT as a team name, and a screening question silent. "in the future" counts only in a sentence that is about sponsorship or work authorization. Planted gold follows the same boundary on the inserted sentence. A silent posting is still NOT MENTIONED (D-077). History is context only. UNCLEAR is only for real uncertainty.
- Options considered: keep one no-sponsorship label and let the future wording stay OPEN WITH RISK; treat every "in the future" as an exclusion even in a salary line.
- Why: Valentina's labeled file uses these six names. Every F-1 student on OPT will need sponsorship later, so future wording is a close, not a risk.
- Evidence: data/examples/real_sentences.csv; data/examples/LABELING.md; tests/test_named_postings.py; tests/test_prescan.py.
- Tradeoff or risk: Keyword rules miss some clearance sentences that do not say "required" next to the word clearance, and they treat preferred clearance as silent. Those rows stay her citizenship label. The Raise manifest label is explicitly_welcomes while the employer text only asks for authorization; the rule follows the employer text and does not change her label.

### D-080: Final few-shot split from the labeled sentences
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Valentina accepted this on 2026-12-03.
- Supersedes: the temporary pool in D-073 and the scoring setup in D-074.
- Decision: evals/datasets/split.json holds the split, seed 43. The few-shot pool is 12 sentences from real_sentences.csv, two per label. It includes two traps (the F-1/OPT/CPT screening question and "OPT - Operations Technology") and, for excludes_f1_students, one "now or in the future" sentence and one that names OPT/CPT. Sentences from the same posting (same company and role title, or the same source URL) stay on the same side. Siblings of a pool sentence are held out of the sentence eval. Every other real sentence is the sentence eval set. Every full posting is eval only. feasibility/planted.csv stays a separate planted set and is reported separately. Three run orders of the same 12 ids are in evals/datasets/fewshot_sets.json (D-033).
- Options considered: keep the planted eight-sentence pool; put sibling sentences in the eval set; draw few-shot examples from full postings.
- Why: Her labels are in, so the pool no longer has to be invented from planted sentences. A sibling in the eval would leak the posting.
- Evidence: evals/datasets/split.json; evals/datasets/fewshot_pool.proposed.json; tests/test_classifier.py.
- Tradeoff or risk: Holding out siblings shrinks the sentence eval by those rows. The pool still has only two sentences per label, so rare wordings are learned from two examples.

### D-081: A platform badge can open a posting when employer text does not contradict it
- Date: 2026-12-03
- Status: ACCEPTED
- Status change: 2026-12-03, PROPOSED to ACCEPTED. Valentina accepted this on 2026-12-03.
- Supersedes: the Raise sentence in the D-079 tradeoff. Extends D-069.
- Decision: A platform field can open a posting when the employer text does not contradict it. Only employer text can close a posting (D-069). "Authorization to work in the United States" does not contradict a sponsorship badge. The pre-scan ranks a welcome, including a platform badge, ahead of authorized_to_work_only. An employer citizenship or clearance line, an F-1 exclusion, or a no-sponsorship sentence still outranks the badge. When the rule and the model disagree only by welcome versus authorization, the combiner treats them as compatible and uses the welcome. When that welcome comes only from a platform field, the card says "This welcome comes only from the Handshake badge." The Raise posting is explicitly_welcomes and OPEN. Proofpoint, ISA, and DeVoe follow the same rule. An equal-opportunity line that names citizenship or immigration status stays silent on the pre-scan and on the model path: if the model's evidence quote is only an EEO sentence, that finding is dropped (LABELING.md, c002, c044).
- Options considered: keep employer authorization ahead of a platform welcome; treat the badge and the authorization line as a disagreement and return UNCLEAR.
- Why: Valentina confirmed the Raise manifest label on 2026-12-03. Authorization is what an F-1 student on OPT already has, so it does not cancel a sponsorship badge.
- Evidence: data/examples/postings/raise_robot_brand_ambassador.txt; tests/test_named_postings.py; tests/test_prescan.py; tests/test_verdict.py; tests/test_classifier.py.
- Tradeoff or risk: A badge that is wrong, paired with employer text that only asks for authorization, will show OPEN. A no-sponsorship sentence in the employer text still outranks the badge.

### D-082: authorized_to_work_only stays OPEN WITH RISK
- Date: 2026-12-03
- Status: ACCEPTED
- Decision: authorized_to_work_only stays OPEN WITH RISK. This confirms D-011 and the mapping in app/pipeline/verdict.py and PLAN.md section 6. It is not changed to OPEN. Every report also includes overall verdict accuracy: the share of rows whose predicted verdict equals the gold verdict, across all five verdicts (OPEN, OPEN WITH RISK, CLOSED, UNCLEAR, NOT MENTIONED). Per-label precision and recall stay. False OPEN and false CLOSED stay. Verdict accuracy is there so a miss between the middle categories is visible.
- Options considered: map authorized_to_work_only to OPEN; keep reporting only false OPEN and false CLOSED.
- Why: Valentina chose OPEN WITH RISK on 2026-12-03. A row that should be OPEN WITH RISK and comes back UNCLEAR is neither a false OPEN nor a false CLOSED, so the older rates hide it.
- Evidence: app/pipeline/verdict.py; evals/metrics.py; PLAN.md section 6.
- Tradeoff or risk: Verdict accuracy treats every mismatch the same. It does not replace false OPEN, which is still the worst error.

### D-083: Prompt rules added after run 1
- Date: 2026-12-03
- Status: ACCEPTED
- Decision: Prompt rules 4a-4c were added after run 1 errors. Run 2 is not a clean held-out result. The rules are general and are not few-shot examples. No eval row was added to the few-shot pool. (a) A clearance or citizenship requirement that applies only to a future or different role is mandatory no for this posting. (b) A statement that US work authorization is not required is explicitly_welcomes. (c) The standard federal I-9 line ("all persons hired will be required to verify identity and eligibility to work...") and a bare heading or fragment such as "Work authorization (if applicable)" are silent. The combiner is unchanged: when the rule and the model disagree, the verdict is UNCLEAR.
- Options considered: add the missed eval rows to the few-shot pool; change the combiner so a rule overrides the model.
- Why: Valentina asked for general rules after run 1, and asked that the result be marked as not a clean held-out test.
- Evidence: app/pipeline/classifier.py; data/examples/LABELING.md; evals/runs/20261203T211019Z-full.
- Tradeoff or risk: Run 2 can look better because the prompt was edited to cover errors from run 1. Do not read it as an untouched test of the run 1 prompt.

### D-084: Planted posting gold uses the whole posting
- Date: 2026-12-03
- Status: ACCEPTED
- Supersedes: the planted-gold sentence in D-079, which used only the inserted sentence.
- Decision: For a planted posting, gold is the most restrictive label across the inserted sentence and any original sentence that matches LABELING.md. Most restrictive first: required citizenship or clearance, then excludes_f1_students, then no_sponsorship_offered, then authorized_to_work_only, then explicitly_welcomes, then preferred clearance, then silent. real_sentences.csv is not changed. In the current 42 planted rows, only planted-032 changes: the inserted sentence is no_sponsorship_offered, and the original Roblox text already says the company may not "support future H-1B sponsorship," which is excludes_f1_students, the same boundary as c061.
- Options considered: keep gold equal to the inserted sentence and score the original restriction as a false CLOSED.
- Why: Valentina said the planted-032 gold was wrong. The original text was already an exclusion.
- Evidence: feasibility/planted.csv; evals/planted_gold.py; data/examples/LABELING.md.
- Tradeoff or risk: A keyword false hit in the original text would change gold. The 42-row check found one change, and the quote is the future H-1B sentence.

### D-085: The UI card is one pydantic model, served from fixtures
- Date: 2026-12-04
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Updated: 2026-12-04, after review of the card-contract pull request. Still PROPOSED.
- Updated: 2026-12-04, after a second review. Still PROPOSED. Shared note constants and an optional role-family and state line.
- Decision: `app/schemas/card.py` defines `Card`, the one object the page renders. It carries the verdict, evidence quote and source, platform-only note, situation warnings, history strength line, optional history numbers, optional Vega-Lite charts, alternatives, an alternatives comparison chart when there are 2 or more, guidance citations (URL, page title, fetch date, quoted claim, and chunk_id), reasoning effort, 3-run agreement, and cost and latency. A disagreement across the 3 runs must be UNCLEAR. History purpose is `explains_wording`, `context`, or `skipped`. OPEN uses `explains_wording`. NOT MENTIONED and UNCLEAR use `context`. CLOSED uses `skipped`, and history and charts must be null. A CLOSED card shows alternatives instead. When the employer is not found, history.found is false, with no counts, no SOC codes, and no charts, and the no-record note is shown. Charts are required on every non-CLOSED card when the employer is found, including OPEN, OPEN WITH RISK, and UNCLEAR. The trend is the employer overall (all roles, all states, FY2023 to FY2026, Level I as its own series). When a role family and a single state are known, context_line gives that Level I count. When either is missing, the line says the charts cover all roles and all states. The wage chart is the role family nationally, and falls back to all roles when that family has fewer than 10 filings. The title says which scope it is and names the fiscal years. `LOTTERY_NOTE` and `NO_RECORD_NOTE` live in `app/notes.py`. The card and `app/data/history.py` both import them. The model rejects any field whose name contains "fein". `GET /fixtures/cards/{name}` returns a JSON fixture and does not call a model or the database. It is registered only when config `env` is `local` or `dev` and the file is not the in-image config. Cloud Run, which loads config.prod.yaml, does not expose the route.
- Options considered: a loose dict per section; one model with nested parts; always mount the fixture route.
- Why: UI work starts from a fixed payload. Nested parts keep quotes, charts, and citations checkable. The fixture route is a local aid, not part of the deployed app.
- Evidence: tests/test_card.py; tests/fixtures/cards/.
- Tradeoff or risk: The fixture counts are examples for layout, including one large employer with hundreds of filings a year. They are not live query results. chunk_id is a label the Phase 5 citation check will match to a retrieved chunk. A local config that omits `env: local` or `env: dev` will not serve the fixtures.

### D-088: Every non-CLOSED verdict with a found employer gets history and charts
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Decision: The router is plain code and the orchestrator cannot drop it (D-030). A CLOSED verdict skips history and charts. The required tool is alternatives, named here and deferred to Phase 5. Every other verdict asks for history, the trend, and the wage chart. explicitly_welcomes, no_sponsorship_offered, and UNCLEAR are not a separate no-chart route. When the employer is not found, history.found is false, there are no counts and no charts, and the no-record note is shown (D-085). The trend is the employer overall, all roles and all states, FY2023 to FY2026, with Level I as its own series. The wage chart is the role family nationally when that family has at least 10 filings, and all roles otherwise. The title says which scope it is and names the fiscal years. When a role family and one state are known, the context line gives the Level I count for the last two fiscal years (D-077). When either is missing, the line says the charts cover all roles and all states. The lottery note is the shared sentence in D-092. Preferred clearance (mandatory false, verdict not CLOSED) is still treated as silent. Weak history adds alternatives on the route except for a welcome, a no-sponsorship line, and UNCLEAR. Guidance stays on the route except for UNCLEAR, and both guidance and alternatives are still deferred to Phase 5.
- Options considered: keep a light route with numbers and no charts for a welcome, a no-sponsorship line, and UNCLEAR; let the model choose which charts to draw.
- Why: D-085 requires the trend and the wage chart on every non-CLOSED card when the employer is found, including OPEN, OPEN WITH RISK, and UNCLEAR. The main numbers stay on fixed SQL (D-008).
- Evidence: app/pipeline/router.py; app/pipeline/history_card.py; app/schemas/card.py; tests/test_router.py; tests/test_charts.py. The Grainger posting on the local v2 database validates as the history and charts of a Card.
- Tradeoff or risk: A welcome posting now draws the same charts as a silent posting. The charts can be large for a heavy filer. Guidance and alternatives are named and are not built in this phase.

### D-089: Role families, matched on the title, not on company boilerplate
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Decision: Role families are matched by phrase, with no model call. data: soc6 15-2051 Data Scientists, 15-2041 Statisticians, 15-2031 Operations Research Analysts. software: 15-1252 Software Developers, 15-1251 Computer Programmers, 15-1253 Software Quality Assurance Analysts and Testers, 15-1254 Web Developers. research: 15-1221 Computer and Information Research Scientists. accountants and auditors: 13-2011. financial analysts: 13-2051. management analysts: 13-1111. market research analysts: 13-1161. civil engineers: 17-2051. mechanical engineers: 17-2141. electrical engineers: 17-2071. The longest matching phrase wins. On a tie, the family listed first wins. The classifier returns role_title. That title is matched when it is present. role_text is the same kind of title when the caller used that name. The posting is read only when there is no title. Sections headed About the company, benefits, compensation, or a similar company line are skipped, and equal-opportunity sentences are skipped. "About the job" is kept. An explicit role_family id wins. An unknown id is an error and does not guess. History still runs on all roles. No match means the wage chart is all roles and the context line does not name a role or a state count.
- Options considered: ask the model to pick a SOC code; scan the whole posting even when a title is present; treat "About the job" as company boilerplate.
- Why: The card numbers stay on fixed SQL (D-008). A phrase in an About-the-company paragraph is not the role being hired.
- Evidence: app/data/roles.py; app/pipeline/classifier.py; tests/test_roles.py.
- Tradeoff or risk: "programmer" and "accounting" can match a sentence that is not the job. A title the phrase list does not know falls through to all roles even when the posting describes the work.

### D-090: Text2SQL reads one CTE and may only ask for a bar or a line
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Decision: POST /ask is the follow-up path. The model writes one SQLite SELECT against employer_lca. The module prepends a CTE that selects an explicit column list (no employer_fein) from lca where family_id is the matched family and visa_class is H-1B, then runs the model SQL. There is no outer LIMIT. The row cap is ReadOnlyDB.query, so a truncated result stays visible. The validator blanks comments and single-quoted strings, requires one statement that starts with SELECT, forbids write and schema keywords (including WITH, INTO, and sqlite_master), and rejects any other table name on a word boundary so employer_lca does not count as a read of lca. A query that mentions employer_fein is rejected. The model returns JSON with sql, chart, x, y, and note. chart is bar, line, or none. The Vega-Lite spec is built in code and validated before it is returned. A mark outside that whitelist keeps the rows and sets chart_error. An empty sql means the model declined. One call, no retry, reasoning_effort low. The question is untrusted, wrapped in a question tag, and capped at 1000 characters. "This year" means the latest fiscal year in the database. h_1b_dependent and willful_violator are not columns (D-029). A line is allowed only when x is fiscal_year or source_quarter. An entry-level mention in the question or the SQL adds the lottery note from app/notes.py (D-092). The call is refused when the estimate is over $5 or the instance limits in D-093 are already used.
- Options considered: let the model return a Vega-Lite spec; wrap the model SQL in SELECT * FROM (...) LIMIT N, which hid truncation; retry once on bad SQL.
- Why: Fixed SQL already covers the card (D-008). A model-written spec could add transforms, layers, or a URL. One call keeps the follow-up inside the budget (D-093).
- Evidence: app/data/text2sql.py; app/charts.py; tests/test_text2sql.py; tests/test_history_api.py.
- Tradeoff or risk: A bad SELECT is an error with no second try. The student sees the note and can ask again. The model can still write a SELECT that is valid and answers the wrong question.

### D-091: Optional tools cannot drop the required route
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Decision: After the required route has run, the model may add only nearby_state, compare_company, or extra_slice. All three run fixed SQL. The model cannot remove a required tool, skip history when the route ran it, turn history on when the route skipped it, or change the verdict. nearby_state and extra_slice are rejected when history was skipped. compare_company is allowed on a CLOSED posting and looks up a different employer. nearby_state changes the card only when some neighboring state has filings greater than zero. The orchestrator runs when the student writes a follow-up note, and on every NOT MENTIONED card. Other verdicts stay on fixed SQL unless the caller sets run_orchestrator. Each orchestrator run on this instance is counted. The log records the share of runs that made a tool call and the share that changed the card, for the D-035 honesty check. Guidance and alternatives stay on the required list with status deferred, phase 5. The LLM tie-breaker in D-048 is not wired. The 0.6 cutoff still decides not_found.
- Options considered: let the model pick any tool, including dropping history; call the orchestrator on every verdict; add the D-048 tie-breaker in this phase.
- Why: D-030 says the route is code. NOT MENTIONED is the card where a comparison is most useful, and a typed note is a request. The rates have to be real counts if a README mentions them (D-035).
- Evidence: app/pipeline/orchestrator.py; app/pipeline/tools.py; tests/test_orchestrator.py; tests/test_history_api.py.
- Tradeoff or risk: A NOT MENTIONED card pays for one model call even when the student did not ask a question. A note that asks to ignore the verdict is ignored. Phase 5 still has to build guidance and alternatives.

### D-092: Lottery note text, one state, and the neighbor list
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Decision: LOTTERY_NOTE and NO_RECORD_NOTE live in app/notes.py. History and the card import them. They are not copied. The lottery sentence is: "Entry-level filings do not mean good lottery odds for an entry-level candidate. The H-1B lottery is weighted by wage level, and Level I offers were only 17.8% of FY2027 selections." It is on the history block and on the charts whenever a found employer is shown, because those charts include Level I (D-041, D-085). A state is used only when the text names exactly one US state, or the caller passed one. Full names are matched first, longer names first, so West Virginia is not also Virginia. Postal codes count only as two uppercase letters after a comma or a space, so the words "or" and "in" do not match. An explicit state wins over the posting. Neighbors are a fixed list of shared borders. Arizona does not list Colorado, because a corner is not a border. Alaska and Hawaii have no neighbors.
- Options considered: keep a second copy of the sentence in the history module; count the Arizona-Colorado corner as a border; accept any two-letter word as a state.
- Why: D-085 owns the sentence. Two copies would drift. A two-state posting should not pick one of them.
- Evidence: app/notes.py; app/data/history.py; app/data/states.py; tests/test_card.py; tests/test_charts.py.
- Tradeoff or risk: "Lake Forest, IL or Chicago, IL" is one state and is used. A lowercase "ny" inside a sentence is not read as a postal code unless the caller passed the state. The neighbor list can be wrong for a state whose border was mis-copied. The tests lock Arizona and Colorado.

### D-093: /ask has an instance budget, and a call over $5 is refused
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Decision: POST /ask calls the model once, after two checks. The price-table estimate uses 8000 input tokens and 2000 output tokens. A missing price refuses the call and does not invoke the model. If that estimate is over $5, the call is refused. config ask.max_calls_per_hour and ask.daily_cap_usd are per process, not shared across Cloud Run instances. The shipped values are 30 calls an hour and $2 a day. Going over either limit returns a short error and does not call the model. The day is a UTC date. A missing ask key adds no extra limit. The orchestrator is priced as 4000 input tokens and 800 output tokens and uses the same $5 check. It runs only in the cases in D-091. An over-budget orchestrator leaves the required card in place and sets orchestrator_error. At the config price for gemini-3.8-flash ($1.50 per million input tokens and $7.50 per million output tokens), one text2sql call is about $0.027 and 15 calls are about $0.41.
- Options considered: one shared counter for every instance; refuse the call with the raw exception; count a refused call against the hour.
- Why: The required route is fixed SQL (D-008, D-030). A follow-up has to stay cheap, and one noisy client should not spend the whole day's budget on a single instance.
- Evidence: app/ask_budget.py; app/llm.py; app/main.py; config.yaml.example; tests/test_history_api.py; tests/test_text2sql.py.
- Tradeoff or risk: The estimate can be higher than the real bill, so a cheap call is refused when the price row is missing or the day's remaining room is smaller than the estimate. Another instance does not see this instance's count. The question is capped at 1000 characters and the estimate is deliberately high.

### D-086: Critic cut
- Date: 2026-12-04
- Status: ACCEPTED
- Supersedes: the critic part of D-010 and the Phase 3 critic step. D-033 (consistency) stays.
- Decision: Critic cut. Run 2 reached 196/196 without it, so it could not show a measurable gain, and it adds a model call and latency to every check.
- Options considered: keep the critic and measure it against run 2.
- Why: Valentina accepted this on 2026-12-04. Run 2 was already 196/196 with no critic, so a critic run could not show a gain, and every check would pay an extra model call.
- Evidence: evals/runs/20261203T234029Z-full; PLAN.md section 5.
- Tradeoff or risk: A later drop in accuracy has no second model arguing the opposite verdict.

### D-087: Each consistency run uses a different 8-of-12 subset
- Date: 2026-12-04
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Supersedes: the three-orders file named in D-080 (`evals/datasets/fewshot_sets.json`). D-033 stays. The pool and the system prompt do not change.
- Decision: The three consistency runs no longer reuse the same 12 examples in a different order. Each run keeps the first pool-order sentence of every label and adds the second sentence of two labels. The extras rotate by a seed-43 shuffle of the six labels, so each label is doubled in exactly one run. Every run has 8 examples, every label appears in every run, and the order inside a run follows the pool. The three calls run in parallel. If the effective categories differ, or any run fails to parse, the verdict is UNCLEAR. The eval reports the disagreement rate.
- Options considered: keep reordering the same 12 examples; drop to one run.
- Why: Reordering the same 12 examples did not make the runs differ, so disagreement could not be measured. Different membership can.
- Evidence: evals/fewshot.py; evals/datasets/fewshot_sets.json; evals/runs/20261204T225903Z-consistency. Disagreement rate 2/196 (w003 and w012). Run 0 matched gold on both, and the 3-run verdict became UNCLEAR. The one-call verdict accuracy stayed 196/196.
- Tradeoff or risk: Each run sees fewer examples than run 2, so a single run can be less accurate than 196/196. Disagreement then becomes UNCLEAR instead of a wrong verdict.

### D-102: Low effort is the default
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05 by Valentina.
- Supersedes: the effort rule in D-024, and the sentence in D-087 that returns UNCLEAR as soon as the three subset runs disagree. The 8-of-12 subsets in D-087 stay.
- Decision: Low effort is the default. High effort runs only when the 3 subset runs disagree: rerun the disagreeing runs at high, and return UNCLEAR only if they still disagree.
- Options considered: keep D-024, which picks high or low from the pre-scan on every row; leave D-087 as written, so every disagreement is UNCLEAR with no high rerun.
- Why: All-low matched run 2 at 196/196, with no false OPEN and no missed hard block. A full high-effort pass did not finish. High effort is reserved for the runs that disagree.
- Evidence: evals/runs/20261205T003126Z-effort-low (196/196, mean 2.31s, table $0.8008). On w003 and w012 the low categories were no_sponsorship_offered, silent, and no_sponsorship_offered, gold was no_sponsorship_offered, and the low verdict was UNCLEAR. The high-effort rerun of the disagreeing run (index 1, gemini-3.8-flash) did not return: w003 timed out at 120 seconds four times, and w012 timed out at 70 seconds. The three categories still disagree, so both stay UNCLEAR. evals/runs/20261205-disagree-high/w003-w012.json. Code: app/pipeline/classifier.py, app/pipeline/consistency.py.
- Tradeoff or risk: w003 and w012 stay UNCLEAR. A high call that times out does not resolve the row.

### D-100: Guidance and alternatives use the card's field names
- Date: 2026-12-05
- Status: ACCEPTED
- Accepted: 2026-12-05. The card schema now has the two fields this entry was missing.
- Supersedes: the chart shape in D-098, and the field names guessed in D-099. The ranking rule in D-098 stays.
- Decision: Suggested employers are `Alternative` rows: employer_name, role_family, state, level_i_filings, new_employment_filings (Level I filings that are also new employment), years_label, why, and `LOTTERY_NOTE` from `app/notes.py` when Level I filings are shown. The chart is the card's Level I bar chart, one bar per suggested employer, and only when there are two or more. It does not include the current employer. Kept guidance claims are `GuidanceCitation` rows: url, page_title, fetch_date, quoted_claim, chunk_id. `guidance_summary` is those claims joined. `NO_RECORD_NOTE` is imported from `app/notes.py` and is not copied. `guidance` may be empty only when the verdict is CLOSED. When it is empty, `guidance_skip_reason` is required and must be non-empty. `alternatives_note` is required when `alternatives` is non-empty. Its text is "These employers filed more entry-level (Level I) H-1Bs for this role family in this state during the recent fiscal years. A filing history is not a promise they will sponsor this role." followed by `NO_RECORD_NOTE`.
- Options considered: keep a grouped chart that includes the current employer and ask the schema to change; invent a citation when retrieval returns nothing.
- Why: D-085 already defines the object the page renders. A test builds these parts onto a card fixture and validates the card. Valentina approved the schema change so a CLOSED card can skip retrieval and a card with alternatives can show the note.
- Evidence: tests/test_card.py; tests/fixtures/cards/; app/schemas/card.py; app/notes.py.
- Tradeoff or risk: A CLOSED card that skips retrieval shows the skip reason instead of a citation. The alternatives note is the same sentence on every card that lists employers.

### D-094: Guidance corpus adds two Federal Register documents
- Date: 2026-12-04
- Status: PROPOSED
- Decision: The offline corpus is 21 official pages fetched on 2026-12-04. It adds the Federal Register full text of Proclamation 11069 (91 FR 60497, document 2026-19554) and the proposed $103,265 H-1B fee rule (91 FR 54817, document 2026-17324). Those two documents are not on the USCIS, Study in the States, ICE, or DOL pages in the corpus. Columbia ISSO pages are not included: each returned HTTP 403 from a Cloudflare check, not a login page.
- Options considered: stay inside USCIS, DHS, DOL, ICE, and ISSO only; add the Federal Register documents so the 17.8 percent figure and the proposed fee can be cited; paste ISSO text from a search snippet after the fetch failed.
- Why: D-041 and D-026 need a source for the 17.8 percent figure and for the proposed fee. The fetched USCIS pages state the court block on the $100,000 payment and the change-of-status exception. They do not state 17.8 percent. The Federal Register index as of 2026-12-03 listed the $103,265 item as a proposed rule and a correction, not a final rule. ISSO text was not saved because the script did not receive the article.
- Evidence: data/corpus/meta.json; data/corpus/fetch_report.json; data/corpus/pages/fr-proclamation-11069.md; data/corpus/pages/uscis-h1b.md; results/phase5_fee_recheck.md.
- Tradeoff or risk: Federal Register is outside the agency list in D-042. If this entry is rejected, drop those two pages and do not state 17.8 percent or $103,265 unless a chunk supports them. The ISSO omission drops Columbia-specific CPT guidance. A later fetch that gets past Cloudflare can add those four URLs.

### D-095: How guidance pages are cut into chunks
- Date: 2026-12-04
- Status: PROPOSED
- Decision: Each saved page is plain text with the URL, title, and fetch date in front matter. A page longer than 24,000 characters is cut at a paragraph break and marked truncated. Chunks are about 1,400 characters with a 200-character overlap. A fragment under 280 characters is merged into a neighbor. Site banners ("Skip to main content", the .gov notice) and navigation lists are dropped before chunking. Embeddings use gemini-embedding-2 at default settings, with no task type and no dimension override (D-056).
- Options considered: one chunk per page; token-based chunks; a retrieval task type on the embedding call.
- Why: The shipped corpus is 21 pages, 174 chunks, and 54,785 embedding tokens (API count), about $0.011. That is too large to paste on every request, which is what makes the retrieval real. Default embedding settings keep the dev route and the Vertex route comparable.
- Evidence: data/corpus/meta.json; offline/corpus_text.py; offline/embed_corpus.py.
- Tradeoff or risk: The cap cuts the long H-1B, cap-season, and proposed-fee pages, so a fact that appears only later in those pages is not retrievable. Overlap can repeat a sentence in two chunks.

### D-096: Retrieval uses the situation query plus a fee query
- Date: 2026-12-04
- Status: PROPOSED
- Decision: After the classifier, retrieval embeds a query built from the category, the situation, and the role type, and keeps the top 5 chunks. For every category except citizenship_or_clearance_required, it also embeds one fixed query about the $100,000 payment, change of status inside the United States, the proposed cap-subject fee, and wage level I, and adds the top 3 chunks from that query. Citizenship and clearance skip the fee query (D-034). CLOSED verdicts other than mandatory citizenship or clearance skip retrieval entirely. The posting text is not part of either query.
- Options considered: one query only; raise the single top-k until fee pages appear; always run the fee query, including for citizenship.
- Why: A situation query ranks CPT and OPT pages first. The fee and lottery pages sat around rank 40 to 70 on an OPT query, so a single top-8 list never reached them. The extra query costs one short embedding call.
- Evidence: results/phase5_retrieval_spots.json; app/rag/prompts.py; app/rag/retrieve.py; tests/test_rag.py.
- Tradeoff or risk: The fee chunks take three seats that could have been more OPT or CPT text. The fixed query is not tuned per situation.

### D-097: A claim must cite a chunk retrieved for this request
- Date: 2026-12-04
- Status: PROPOSED
- Decision: The explainer may return only a chunk_id. The citation check drops any claim whose chunk_id is not in the chunks retrieved for this request, including a chunk that exists in the corpus but was not retrieved. URL, title, and fetch date are copied from that chunk. If the model also sends a URL, title, or date and it disagrees with the chunk, the claim is dropped. Dropped sentences are not shown. A JSON parse failure returns no claims.
- Options considered: trust a URL written by the model; reject the whole answer when one claim fails; allow a citation to any corpus chunk.
- Why: The model can name an official-looking URL it was not given. Copying the fields from the retrieved chunk makes the card match the file that was fetched.
- Evidence: app/guardrails.py; app/rag/explain.py; tests/test_rag.py.
- Tradeoff or risk: The check does not prove the sentence is entailed by the chunk, only that it points at a retrieved chunk. A fluent sentence can still overstate the page.

### D-098: Similar employers are a stricter Level I record in the same role and state
- Date: 2026-12-04
- Status: PROPOSED
- Decision: Alternatives run for CLOSED, OPEN WITH RISK, and UNCLEAR. A similar employer is a different family with H-1B filings in the same soc6 list and the same worksite state, in the last two fiscal years in the database (the same window as history strength). It must have strictly more Level I filings than the current employer on that slice, and at least 3 H-1B filings on that slice. Rank is Level I, then Level I new employment, then family name. At most 5 are returned. The numbers on the chart are recomputed with company_history. The chart is a Vega-Lite grouped bar of Level I filings and Level I new employment, and it includes the current employer when one was matched. No column named employer_fein is read.
- Options considered: rank by the history-strength label only; require the strong threshold (10 Level I and 5 new); show alternatives for NOT MENTIONED when history is weak (D-030).
- Why: "Stronger entry-level history" is a comparison with this employer, not a fixed label. The minimum of 3 filings is the same floor as "some history," so a single Level I filing is not listed. The verdicts are the ones requested for this phase. D-030's weak-history case for a silent posting can call the same function later.
- Evidence: app/data/alternatives.py; app/charts.py; tests/test_alternatives.py.
- Tradeoff or risk: An employer with 11 Level I filings is listed above one with 4, even when both would be "strong" or neither would. The test database is a fixture, not the 4-year file. A role family with no soc6 codes returns no employers.

### D-099: The guidance explainer does not see the posting
- Date: 2026-12-04
- Status: PROPOSED
- Decision: Guidance is model step `guidance` (gemini-3.8-flash, same id as the card step). The prompt receives the situation, the category, the role type, and the retrieved excerpts. It does not receive the job posting. The call is refused before it is sent if the price-table estimate is over $5. app/pipeline, the templates, the static files, and the card schema were not changed. The pipeline should call `app.rag.after_classifier.run_after_classifier` after the verdict combiner. The card needs fields for `guidance.claims` (text, chunk_id, url, title, fetch_date) and `alternatives` (employers, current, chart). Those fields are not in the card schema yet.
- Options considered: put the explainer in the card writer; pass the posting into the prompt so the wording can quote the employer.
- Why: D-034 builds the query from the classifier output, and the posting is untrusted. Keeping the explainer out of the card module leaves the card schema to the worker who owns it.
- Evidence: app/rag/prompts.py; app/rag/explain.py; app/rag/after_classifier.py; config.prod.yaml.
- Tradeoff or risk: The claims explain the official rules for the situation. They do not quote the posting. The card writer has to place them. Until the schema has the fields, the UI cannot show them.

### D-101: The guidance card does not mention the H-1B fee amounts
- Date: 2026-12-05
- Status: PROPOSED
- Supersedes: D-026. D-041 stays. The lottery note on entry-level counts is unchanged.
- Decision: The guidance card does not mention the $100,000 payment or the $103,265 fee. Three pages that are only about those amounts are out of the corpus: the proposed fee rule (`fr-h1b-fee-proposed`, 19 chunks), the USCIS proclamation alert (`uscis-proclamation`, 2 chunks), and the USCIS H-1B FAQ about that payment (`uscis-h1b-faq`, 3 chunks). Chunks on pages that also cover other rules are not citable when they state either amount: `fr-proclamation-11069-001`, `fr-proclamation-11069-004`, `fr-proclamation-11069-006`, `fr-proclamation-11069-007`, `uscis-h1b-000` through `uscis-h1b-004`, `uscis-h1b-010`, `uscis-h1b-cap-000`, `uscis-h1b-cap-012`, `uscis-weighted-selection-001`, and `uscis-weighted-selection-002`. A claim that names either amount is dropped. Retrieval uses one query and does not ask for the payment. `LOTTERY_NOTE` in `app/notes.py` still shows on Level I counts.
- Options considered: keep the fee pages and instruct the model not to quote them; leave D-026 in force.
- Why: The card explains practical training and the entry-level lottery note. It does not explain the fee litigation or the proposed cap fee.
- Evidence: data/corpus/meta.json; app/rag/corpus_filter.py; app/rag/prompts.py; app/guardrails.py; tests/test_rag.py.
- Tradeoff or risk: The card does not say whether the $100,000 payment is being collected, or that $103,265 is only a proposal. The 17.8 percent sentence in the proclamation is in a chunk that also names the $100,000 payment, so that chunk is not cited. The lottery note still states 17.8 percent on the counts.

### D-103: A timed-out high-effort rerun gets one more low-effort subset
- Date: 2026-12-05
- Status: PROPOSED
- Supersedes: nothing already written in D-087 or D-102. Those entries stay as written. This adds what happens when the high-effort rerun in D-102 times out.
- Decision: The high-effort rerun reads its own timeout from config, llm.escalation_timeout_seconds, and that timeout is longer than the classifier timeout. If the high-effort call times out, the check makes one more low-effort run with a different 8-of-12 subset before it returns UNCLEAR. The log records that escalation ran, its latency, and whether the disagreement resolved.
- Options considered: keep retrying the same high-effort call; return UNCLEAR as soon as the high-effort call times out.
- Why: The high-effort rerun of run 1 on w003 and w012 did not return within 120 seconds. That call needs its own longer limit, and a timeout should try one different low-effort subset before the verdict is UNCLEAR.
- Evidence: evals/runs/20261205T235119Z-escalation-w003-w012. On this re-run both sentences agreed at low effort, no_sponsorship_offered on all three subsets, so escalation did not fire. Both verdicts were OPEN WITH RISK, matching gold. Escalation latency was 0. Table spend $0.0218. Estimate $0.04, under the $5 cap. The timeout path is covered by tests/test_consistency.py. Code: app/pipeline/consistency.py, app/llm.py, evals/fewshot.py.
- Tradeoff or risk: When the three low runs already agree, the longer timeout is not used. A high-effort call that still times out at 240 seconds waits that long before the extra low-effort subset.

### D-104: POST /check builds one card
- Date: 2026-12-05
- Status: PROPOSED
- Decision: POST /check takes a posting, a situation (CPT, OPT, or STEM OPT), and an optional student note. The posting and the note are untrusted. The classifier wraps the posting. The orchestrator wraps the note. The route returns one Card. The order is pre-scan, three low-effort classifier runs, a high-effort rerun only when those runs disagree, the combiner, the employer match, the route, company history and charts when the verdict is not CLOSED and the employer is found, guidance retrieval, similar employers when the verdict is CLOSED or the history is weak, and the orchestrator only when a student note is present or the verdict is NOT MENTIONED. A CLOSED verdict skips retrieval and sets a non-empty guidance_skip_reason. The page paste box and the four sample buttons call this route. The follow-up box calls POST /ask. Per-instance limits for /check live in config under check, with the same shape as ask: max_calls_per_hour and daily_cap_usd. Over either limit, the route returns a friendly message and does not call the model. Each request is logged with the tools that ran, the orchestrator tool calls, whether those calls changed the card, the effort, the cost, and the latency.
- Options considered: keep serving fixture cards from the sample buttons; send the follow-up note to POST /history; share the ask counter with /check.
- Why: The page should answer a pasted posting. Fixtures stay available for tests. A follow-up question is a filings question, which /ask already answers. A separate counter keeps a burst of checks from using up the question budget.
- Evidence: app/pipeline/check.py; app/main.py; app/ask_budget.py; app/static/page.js; tests/test_check.py.
- Tradeoff or risk: The card is built before the orchestrator runs, so an optional tool is logged and does not rewrite the card. Guidance for a non-CLOSED card still needs one citable sentence. If retrieval cannot supply one, the route returns an error instead of a partial card.

### D-105: POST /check uses the app escalation timeout, capped at 40 seconds
- Date: 2026-12-05
- Status: PROPOSED
- Decision: The eval high-effort rerun reads llm.eval_escalation_timeout_seconds. A config that still has the single key llm.escalation_timeout_seconds keeps that value for evals. POST /check reads llm.app_escalation_timeout_seconds and caps it at 40 seconds. A missing app value is 40 seconds. The eval value is not a fallback for /check. If that high-effort call times out, /check makes one more low-effort run with a different 8-of-12 subset before the verdict is UNCLEAR. The low-effort runs keep llm.timeout_seconds.
- Options considered: use the 240 second eval timeout on /check; leave the cap only in the page copy.
- Why: A student is waiting on the page. The eval rerun can wait 240 seconds. The app rerun should not.
- Evidence: app/pipeline/consistency.py; app/pipeline/check.py; config.prod.yaml; tests/test_check.py.
- Tradeoff or risk: A high-effort call that needs longer than 40 seconds on /check times out and gets one different low-effort subset. The eval path is unchanged and can still wait 240 seconds.

### D-106: A missing citation does not fail the check, and optional tools can change the card
- Date: 2026-12-05
- Status: PROPOSED
- Supersedes: the last tradeoff in D-104. D-104 stays as written. D-030 stays as written. This entry says how the changed-card rate is counted from here on.
- Decision: If guidance retrieval finds nothing citable, POST /check still returns the card. guidance is empty and guidance_skip_reason is "No matching official guidance was found for this case." An empty guidance list is valid on any verdict when guidance_skip_reason is non-empty. The orchestrator can change what the student sees. Card.more_context is a list of short items. Each item has text, the tool name (nearby_state, compare_company, or extra_slice), and an optional small Vega-Lite chart. A result from one of those optional tools is placed there. The check log sets changed_card=true only when at least one item is added. The D-030 changed-card rate is the share of orchestrator runs with changed_card=true under that rule. The four sample buttons load a saved card from data/demo_cards and do not call the model. A pasted posting still calls POST /check.
- Options considered: fail the check when no citation is accepted; keep optional tool results off the card and only in the log; keep the sample buttons on POST /check.
- Why: A student should still see the verdict when the corpus has no sentence that fits. An optional tool is real only if the student can see what it returned. The sample buttons should open immediately.
- Evidence: app/schemas/card.py; app/pipeline/check.py; app/main.py; evals/results.md.
- Tradeoff or risk: A non-CLOSED card can ship with no official citation. The saved sample cards can go stale until someone runs those postings again.

### D-107: GET /gallery shows saved cards and does not call a model
- Date: 2026-12-05
- Status: PROPOSED
- Decision: GET /gallery is available in production. It reads every JSON file in data/demo_cards and shows each card at full size. It also shows the trend chart, the wage-level chart, the role-and-state chart, an alternatives chart, and one Text2SQL chart example, each with a title and a description. The Microsoft trend is drawn again at three sizes: big, medium, and tiny. The page does not call a model. The alternatives chart on this page uses three sample bars, because the saved cards did not include one. The Text2SQL chart uses fixed rows.
- Options considered: build the gallery only on the check page; call the model again when the gallery opens.
- Why: The saved cards and the chart sizes should be reviewable without another check.
- Evidence: app/gallery.py; app/templates/gallery.html; tests/test_gallery.py.
- Tradeoff or risk: The sample alternatives bars are not filings for a named employer. The role-and-state chart uses the one recent count stored on the Grainger card, not a year-by-year series.

### D-108: Alternatives widen from the worksite state to neighboring states, then nationwide
- Date: 2026-12-05
- Status: PROPOSED
- Decision: When a CLOSED, OPEN WITH RISK, or UNCLEAR card looks for similar employers and the same role family in the worksite state has none, the search tries neighboring states, then every state. The alternatives note names the scope. A same-state list starts "These are in Indiana." A wider list starts "No similar employers in Indiana, so these are nationwide." or "so these are in neighboring states." A posting that names several states uses a Locations line when that line names one state. No new card field is added.
- Options considered: leave the list empty when the worksite state has no match; add an alternatives_scope field.
- Why: A student with a closed posting in a thin state should still see employers. The sentence has to say the list is not limited to that state.
- Evidence: app/data/alternatives.py; app/data/states.py; tests/test_alternatives.py.
- Tradeoff or risk: A nationwide list can name employers far from the worksite. Neighboring states are a fixed border list. The Locations line is ignored when it names more than one state.

### D-109: POST /ask picks employer SQL, market SQL, official guidance, or a refusal
- Date: 2026-12-05
- Status: PROPOSED
- Decision: POST /ask reads the question and picks one route. A phrase list still sends a confident market question to SQL over every certified H-1B filing, through a market_lca view, and a confident rules question to the guidance corpus with no SQL. Market SQL must be aggregate. A question that matches neither list, or both, gets one small structured-output call whose route is employer_sql, market_sql, rules, or out_of_scope. out_of_scope returns the fixed refusal and does not run SQL or retrieval. The response includes route and route_method. The log line names the method that picked the route. A question about this employer still requires a matched employer. D-108 is the alternatives decision in a separate pull request.
- Options considered: send every unmatched question through employer SQL; let the model pick the route for every question.
- Why: A student asks three kinds of follow-ups, and some questions are none of those. The employer filter is wrong for a market question, a filings table cannot answer a rules question, and a row-level market query would dump filings.
- Evidence: app/pipeline/ask_route.py; app/data/text2sql.py; app/rag/ask_rules.py; tests/test_ask_route.py; evals/datasets/ask_router.json.
- Tradeoff or risk: The phrase list can still miss a wording it does not contain, and the small model can pick the wrong route. Market SQL can return employers the student did not name.

### D-111: The smoke slice is 18/20 labels, 19/20 verdicts
- Date: 2026-12-05
- Status: PROPOSED
- Decision: The 20-row Vertex smoke slice is recorded as "18/20 labels, 19/20 verdicts". c029 and r017 are NOT MENTIONED on both routes, per D-072. Their labels differ (Gemini citizenship_or_clearance_required with mandatory false, Vertex silent). The one verdict mismatch is c011: Gemini OPEN WITH RISK, Vertex UNCLEAR, both labeled authorized_to_work_only. Prompt text was not changed. D-109 and D-110 are in other pull requests, so this file skips those numbers.
- Options considered: change the prompt so the labels match; treat the label pass line as the only record.
- Why: D-072 says a preferred or future clearance is not a restriction, so the verdict is the comparison that matters for those two rows. The label gap is still reported.
- Evidence: evals/results.md; evals/datasets/smoke_slice.json.
- Tradeoff or risk: The Gemini verdict is one eval call with history supplied. The Vertex verdict is the full deployed check. c011 is UNCLEAR because that sentence names no employer.

### D-112: The card stores category and evidence source
- Date: 2026-12-05
- Status: PROPOSED
- Decision: Card gains category (one of the six prescan labels) and evidence_source. POST /check fills category from the category already chosen before the verdict is combined, and evidence_source from the same source stored on evidence. The page picks the "what this means" sentence from category, verdict, and situation. Company baselines (a percentile among sponsors in the last two fiscal years, the Level I share across all sponsors, and a rank for a role family in a state) are computed from the database at startup and served by GET /baselines. They are not card fields and they do not call a model.
- Options considered: keep guessing the category from the note; add the baseline numbers as card fields.
- Why: The note does not always name the category, and the baselines are counts, not a new verdict.
- Evidence: app/schemas/card.py; app/pipeline/check.py; app/data/baselines.py.
- Tradeoff or risk: Saved cards and fixtures have to carry the two fields. The percentile uses the last two fiscal years in the database, while the yearly average on the card uses every year the card shows.

### D-113: The takeaway names a sponsor size instead of a percentile
- Date: 2026-12-05
- Status: PROPOSED
- Decision: The company takeaway does not say "more than X% of sponsors." The same two-year percentile becomes a size phrase: a large sponsor for the top 1%, a regular sponsor for the top 10% but not the top 1%, and an occasional sponsor otherwise. The sentence leads with that phrase, the yearly volume, and the role-and-state rank when both are known, then the entry-level share compared with all sponsors.
- Options considered: keep the percent in the sentence.
- Why: The percent is harder to read than the size word, and the rank and the entry-level comparison are the point of the paragraph.
- Evidence: app/static/page.js; app/data/baselines.py.
- Tradeoff or risk: A company just inside the top 1% and one at the very top share the same word.

### D-116: A classifier timeout is one retry, then the runs that came back
- Date: 2026-12-05
- Status: PROPOSED
- Numbered D-116 because pull request #20 already uses D-114 for the embedding split and D-115 for the pages.
- Decision: Each low-effort classifier call on POST /check waits 20 seconds. A timeout is logged with the run index and the elapsed time, then retried once with a different few-shot subset. If one or two runs still time out, the card is built from the runs that returned. Card.meta.timed_out_runs lists those indexes. If the returned runs disagree, the verdict is UNCLEAR. If all three time out, POST /check returns HTTP 503 and the sentence "The model did not respond. Try again." It does not return a traceback or HTTP 500. POST /ask model calls use the same 20 second limit, one retry, and the same 503. The classifier section stays inside 55 seconds. The deploy smoke step runs in python:3.12-slim and talks to the tagged URL with urllib. gcloud stays in the deploy and traffic steps.
- Options considered: let one 60 second timeout fail the whole check; keep python3 inside the Cloud SDK slim image.
- Why: A single litellm timeout was an uncaught 500, and the smoke step exited 127 because that image has no python3. Traffic never moved.
- Evidence: app/pipeline/consistency.py; app/llm.py; app/schemas/card.py; cloudbuild.yaml; tests/test_check.py.
- Tradeoff or risk: A card can rest on one returned run. The 503 is a clean error, not a verdict.

### D-110: Add the STEM CIP list and the USCIS students-and-employment page
- Date: 2026-12-05
- Status: PROPOSED
- Decision: The guidance corpus adds two public pages: the Study in the States list of CIP codes eligible for the STEM OPT extension, and the USCIS students-and-employment page. They were fetched on 2026-12-05 and embedded with gemini-embedding-2 on the gemini route. The four Columbia ISSO pages still return HTTP 403, so they stay out (D-042). D-108 and D-109 are in separate pull requests.
- Options considered: retry only the ISSO pages; leave the corpus at 18 pages.
- Why: STEM OPT eligibility and the general student-employment rules were not their own pages. ISSO still requires a login wall.
- Evidence: offline/sources.py; data/corpus/pages/sits-stem-cip.md; data/corpus/pages/uscis-students-employment.md; data/corpus/meta.json.
- Tradeoff or risk: The new embeddings were appended. Older chunks keep their previous vectors. A full re-embed was not run. ISSO advice is still absent.

### D-115: Add 8 CFR 214.2(f) and the cap-gap, reporting, and E-Verify pages
- Date: 2026-12-05
- Status: PROPOSED
- Numbered D-115 because main already uses D-111 for the smoke slice.
- Decision: The guidance corpus adds seven public pages, fetched on 2026-12-05 and embedded with gemini-embedding-2 on the gemini route. Older chunks keep their vectors. The pages are 8 CFR 214.2(f) (the student paragraph only, from the eCFR section 214.2 page), the USCIS cap-gap page, the Study in the States unemployment counter, the Study in the States page for adding or editing an OPT employer, the student and employer STEM OPT reporting pages, and the E-Verify answer that a STEM OPT employer must be enrolled in E-Verify. Paragraph (f) is kept in full, 84,033 characters and 71 chunks. The usual 24,000-character page cap would have stopped before practical training, so that cap is not applied to this paragraph. A script user agent sent to the eCFR page is redirected to unblock.federalregister.gov, a "Federal Register :: Request Access" wall, and that host stays off the allowlist. The browser user agent stays on www.ecfr.gov and returns the section. E-Verify returned the page. The four Columbia ISSO pages were not fetched again and stay out (D-042, D-110). Before this add the embedded corpus was 20 pages, 141 chunks, and 56,246 tokens. After it, 27 pages, 245 chunks, and 87,413 tokens. The new embedding call was 31,167 tokens and $0.006233.
- Options considered: save all of section 214.2; cut paragraph (f) at 24,000 characters; skip eCFR after the script user agent was redirected.
- Why: Cap-gap, the unemployment limits, OPT and STEM OPT reporting, the student regulation, and the E-Verify employer rule were not their own pages.
- Evidence: offline/sources.py; offline/corpus_text.py; data/corpus/pages/cfr-214-2-f.md; data/corpus/pages/uscis-cap-gap.md; data/corpus/pages/sits-opt-unemployment.md; data/corpus/pages/sits-opt-reporting.md; data/corpus/pages/sits-stem-reporting.md; data/corpus/pages/sits-stem-employer-reporting.md; data/corpus/pages/everify-stem-opt.md; data/corpus/meta.json.
- Tradeoff or risk: Paragraph (f) is 71 of the 245 chunks, so retrieval can surface admission rules as well as practical training. Older vectors were not recomputed. ISSO advice is still absent.

### D-114: Gemini and Vertex embeddings are separate files
- Date: 2026-12-05
- Status: PROPOSED
- Supersedes: the assumption in D-015 and in D-043 item 3 that one embedding file can serve either route. Those entries stay as written. Numbered D-114 because main already used D-112 for the card category and D-113 for the sponsor-size phrase (merge b1cb7e5).
- Decision: The D-043 check failed. The same three sentences embedded with gemini-embedding-2 at default settings, 3072 dimensions on both routes, had cosine 0.822 between `gemini/` and `vertex_ai/`. That is below the 0.999 bar, so a Vertex query must not search Gemini corpus vectors. Dev and evals keep `data/corpus/embeddings.gemini.npy`, committed, stamped `route: gemini` in `embeddings.gemini.json`. Production uses `embeddings.vertex.npy`, which is not committed. Config route `gemini` reads the Gemini file and route `vertex_ai` reads the Vertex file. The app refuses to start if the file's recorded route is not the query route. `scripts/embed_corpus_vertex.sh` is the Cloud Shell command: Vertex through Application Default Credentials, no API key, the same `embed_texts` call a query uses, then upload to `gs://can-i-apply-data-vt2450/corpus/` under a name that includes the SHA-256. `cloudbuild.yaml` copies that object to `data/corpus/embeddings.vertex.npy` and fails unless the SHA-256 matches `data/corpus/VERTEX_EMBEDDINGS_VERSION`, the same pattern as `DB_VERSION` (D-050). The version file in this pull request is a placeholder (`corpus/embeddings-vertex-PLACEHOLDER.npy`, SHA-256 sixty-four zeros). The copy fails because that object is not in the bucket, and the hash check would fail on any other file.
- Options considered: re-embed the whole corpus through Vertex and drop the Gemini file; keep one file and accept cosine 0.822.
- Why: Live retrieval was comparing Vertex query vectors with Gemini corpus vectors. The routes are not interchangeable.
- Evidence: the D-043 route check, cosine 0.822, 3072 and 3072; `app/rag/retrieve.py`; `scripts/embed_corpus_vertex.sh`; `cloudbuild.yaml`; `data/corpus/VERTEX_EMBEDDINGS_VERSION`.
- Tradeoff or risk: A production image cannot be built until Valentina runs the script, pastes the printed object name and SHA-256 into `VERTEX_EMBEDDINGS_VERSION`, and commits that file. The `.npy` stays out of git. Local `config.prod.yaml` will not boot until `embeddings.vertex.npy` is present. Dev still boots on the Gemini file.
- Correction: 2026-12-06. The Vertex rerun is uploaded, and its SHA-256 `db562c7941ba05f17b1e18d682d50a756d4c301e197fbe7e4b65d2de2929ac9e` (3,170,432 bytes) is byte-identical to `data/corpus/embeddings.gemini.npy`. The routes produce the same vectors. The 2026-12-05 cosine 0.822 was `scripts/check_embedding_routes.py` sending all three sentences in one embedding call and hitting the Vertex batch merge. That call does not return one vector per sentence. The text above stays as written.

### D-117: Sponsor size follows the yearly filing count
- Date: 2026-12-06
- Status: PROPOSED
- Supersedes: D-113
- Numbered D-117 because D-114 and D-115 are already used by pull request #20 and D-116 is the timeout decision.
- Decision: The takeaway still leads with a size phrase, the yearly volume, and the role-and-state rank when both are known, then the entry-level share compared with all sponsors. The size no longer comes from the two-year percentile in D-113. It uses the same yearly count the sentence prints: a large sponsor at 1,000 or more, a regular sponsor from 50 to 999, and an occasional sponsor under 50. The latest-year clause names the entry-level filings in that year, as in "423 entry-level filings in FY2026", instead of "423 were in FY2026". A year with no entry-level filings still says "none in FY...". An employer that is not in the filings keeps the not-found takeaway and does not get a size phrase.
- Options considered: keep the top 1% and top 10% cutoffs from D-113; size the company from the exact average instead of the rounded count printed in the sentence.
- Why: Under D-113 the top 1% starts low enough that Grainger, about 90 H-1Bs a year, and Microsoft, about 8,060 a year, are both called a large sponsor. The rounded yearly count is the number already in the sentence.
- Evidence: app/static/page.js.
- Tradeoff or risk: Companies whose printed yearly counts fall in the same band share a word. The percentile is still computed and is not shown.
