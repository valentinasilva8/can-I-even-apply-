# Can I even apply?

An F-1 student pastes a job posting and picks CPT, OPT, or STEM OPT. The page says whether that posting lets them apply, quotes the line it used, and, when the posting is not closed, shows the employer's certified H-1B filings.

Live app: https://can-i-apply-jq4klbcf7q-ue.a.run.app

A check calls the model and usually finishes within a minute. The status line under the form shows the server's limit message when a check is refused.

## 1. Closed posting, via Try one

1. Open https://can-i-apply-jq4klbcf7q-ue.a.run.app
2. Under the posting box, next to **Try one**, click **Closed**. The box fills with the Space Dynamics Laboratory summer intern posting, and **CPT** stays selected. This step only fills the box.
3. Click **Check this posting**.

You should see:

- A stamp that reads **Closed**, and the headline **This posting rules you out.**
- The line **Space Dynamics Laboratory · CPT** and the role **Summer Intern - Machine Learning and Large Language Models**.
- The sentence **This posting requires US citizenship or a clearance, so it is closed for a student on CPT.**
- A quote that includes **Must be a U.S. citizen with the ability to obtain and maintain a U.S. Government security clearance**, captioned **From the employer's text**.
- No yearly filing history and no wage-level chart. The "A question to ask the recruiter" block stays hidden.
- Under **Rules for CPT**, the line **This posting is closed, so official guidance is not retrieved.**

## 2. Open with risk: history, charts, and a follow-up question

**Try one** has Silent, Closed, and Welcoming. The open-with-risk example is the Grainger posting in the repo, `data/examples/postings/grainger_ds_intern.txt`. Its "At a glance" box says **US work authorization required**.

1. Copy that whole file into the posting box.
2. Leave **CPT** selected.
3. Click **Check this posting**.

You should see:

- A stamp that reads **Open** / **with risk**, and the headline **You can apply, with a risk.**
- **Grainger · CPT** and the role **Data Science Intern (Summer 2027)**.
- **You can likely do this internship on CPT, since CPT is work authorization, but the posting never says whether they sponsor.**
- The quote **US work authorization required**, captioned **From a job-board field, not the employer's text.**
- **Will you sponsor an H-1B after this role?**
- A history paragraph on Grainger's certified H-1B filings (about 90 a year across FY2023 to FY2026, with a small entry-level share). After the baseline lookup returns, the same paragraph can add how Grainger compares with other sponsors.
- Two bar charts: certified filings by fiscal year, and filings by wage level. A **See the numbers** switch opens the yearly table.
- Under **Ask a follow-up**, the question **How many entry-level H-1Bs did Grainger file?**

## 3. A rules question in the follow-up box

Stay on the Grainger card from task 2.

1. Under **Ask a follow-up**, find **What do the official pages say about CPT?**
2. Click that question, or type it into the box and press Enter.

The status line under the box reads **Coming soon.** The same three suggested questions are links; each one shows that status. The official sentences for this check, when retrieval finds them, are in the **Rules for CPT** disclosure above the footer, each with a source link and a fetch date.

## Where the concepts live

| Concept | File | Function |
|---|---|---|
| Structured output | `app/llm.py` | `complete` |
| Guardrails | `app/guardrails.py` | `wrap_untrusted` |
| Dynamic reasoning effort | `app/pipeline/consistency.py` | `fanout_with_escalation` |
| Offline eval suite | `evals/run_evals.py` | `run` |
| Semantic RAG | `app/rag/retrieve.py` | `retrieve` |
| Text2SQL | `app/data/text2sql.py` | `answer_question` |
| Permissions on data access | `app/data/db.py` | `connect` |
| Generating charts | `app/charts.py` | `followup_chart` |
| Parallel fan-out | `app/pipeline/consistency.py` | `fanout` |
| Router pattern | `app/pipeline/ask_route.py` | `choose_route` |

`complete` sends a strict JSON schema. The classifier, the ask router, and Text2SQL pass their schemas into it. `wrap_untrusted` marks the posting as data the model must not obey. `check_citations` in the same file drops a guidance claim that does not match a retrieved chunk. `fanout_with_escalation` starts the three classifier runs at low effort and reruns only a disagreement at high effort. `run` scores a fixed posting set and writes `evals/runs/` plus `evals/results.md`. `retrieve` embeds the query and ranks corpus chunks by similarity. `answer_question` turns one follow-up into a single checked `SELECT`. `connect` opens the database read-only and installs an authorizer that allows only whitelisted reads and denies `employer_fein`. `followup_chart` builds a Vega-Lite bar or line from the model's choice and rejects any other mark. The history charts on a card are `trend_chart` and `wage_chart` in the same file. `fanout` runs classifier indexes 0, 1, and 2 with `asyncio.gather`. `choose_route` sends a follow-up to employer SQL, market SQL, official rules, or a refusal. `plan_route` in `app/pipeline/router.py` is the separate code router that decides which sections a check card includes.

## Run locally / run evals

From the repo root, with Python 3.12:

```
pip install -r requirements-dev.txt
python -m pytest
uvicorn app.main:app --host 127.0.0.1 --port 8080
```

The server opens `data/lca.db`, which is not in git. Cloud Build copies it into the image. A local `config.yaml` (gitignored) holds the Gemini key for dev and evals. With no local file, the app loads `config.prod.yaml` and calls Vertex.

Evals, from the repo root:

```
python -m evals.run_evals --estimate
python -m evals.run_phase3 --estimate
```

`--estimate` prints a cost and does not call the model. `--dry-run` and `--full` on `python -m evals.run_evals` do call the model and need the local config. Reports land in `evals/runs/` and `evals/results.md`.
