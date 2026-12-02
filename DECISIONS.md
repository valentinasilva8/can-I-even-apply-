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
- Status: ACCEPTED
- Status change: 2026-12-02, PROPOSED to ACCEPTED. Approved by Valentina as written.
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
- Status: PROPOSED
- Decision: Because the production config holds no secret (D-043 item 5), ship it as a committed file, `config.prod.yaml`, copied into the image. The app reads the first file that exists from a fixed list in code: `/secrets/config.yaml`, `./config.yaml`, `./config.prod.yaml`. The image never contains `config.yaml` (it is gitignored and excluded by `.dockerignore`), so on Cloud Run the in-image `config.prod.yaml` is used. The dev and eval Gemini key stays only in the local, gitignored `config.yaml`. The app refuses to start if the in-image file contains any field that looks like a credential, and a pytest checks the same. If accepted, this supersedes D-017; if not, the smoke deploy switches back to the Secret Manager mount with one changed line in `cloudbuild.yaml`.
- Options considered: keep the Secret Manager mount for a config with no secret (D-017); in-image config file; environment variables (ruled out by the spec).
- Why: Still a file, no environment variables. Removes one secret, one IAM grant (Secret Accessor), and a deploy flag. Config changes are reviewed in Git like code, and every revision has the exact config it was built with.
- Evidence: D-043 item 5.
- Tradeoff or risk: Changing a setting needs a rebuild instead of a new secret version. If a secret is ever needed in production again, it must go back to Secret Manager (D-017), never into `config.prod.yaml`. The project ID becomes visible in the repo; it is an identifier, not a credential.
