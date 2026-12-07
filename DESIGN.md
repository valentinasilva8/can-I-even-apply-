## User story

As an international student applying for internships, one of the things that bothered me the most was spending more time scanning job postings looking for one line about work authorization than on the applications themselves. In most of the postings the language was either unclear, or there was nothing at all. So I thought it would be useful to build a tool called “Can I even apply?” targeted to internationals on the job hunt. The goal was to find out whether a posting mentions work authorization at all, and when there’s none, to display the company’s historical data on visa sponsorship so that the user can decide whether it’s worth applying.

## Design

```mermaid
%%{init: {"flowchart": {"htmlLabels": false}}}%%
flowchart TD
    A["1 Paste posting"] --> B["2 Keyword scan"]
    B --> C["3 Three classifiers"]
    C --> D["4 Combiner"]
    D -->|CLOSED| E["5a Similar sponsors"]
    D -->|Other labels| F["5b H-1B history"]
    E --> G["6 Rules RAG"]
    F --> G
    G --> H["7 Follow-up router"]
    H --> I["8 Three tools"]
```

1. The user pastes a job posting and picks their current work authorization type. It returns one of the labels {OPEN, OPEN WITH RISK, CLOSED, NOT MENTIONED, or UNCLEAR} and quoted sentence it used to decide 
2. Keywords flag phrases like "now or in the future" or "US citizen" before any model runs. Initially my design was rules-based only but since companies word these terms differently I added an LLM layer
3. Each classifier sees different dev-set examples so they can disagree. Ties get more effort (dynamic reasoning)
4. Final call is made by a deterministic combiner that contains guardrails
5. CLOSED shows similar companies that sponsor nearby as alternatives. Other labels display the company’s historical data on sponsorship and how they compare to others. 
6. RAG to find official rules for user’s situation. 258 embedded chunks of government pages. Every claim cites source chunk.
7. A cheap model sends each follow-up question to one of three tools.
8. Company history questions write one SELECT on that employer's rows (Text2SQL). Markey comparison uses fixed SQL. Policy rules go back to RAG.

## Evaluation
I built my own test dataset from real postings across different job platforms.
I collected every sentence mentioning work authorization and manually labeled 196 of them into six categories (from "explicitly welcomes" to "excludes F-1 students”) and then labeled their postings, which sometimes were tricky to define. One wrote that it "may not support future H-1B" sponsorship which made me question whether "we don't sponsor" and "we won't ever sponsor" should be treated as the same thing. Since CPT/OPT let students work for a while without the need for sponsorship, a company that doesn't sponsor for a role can still sponsor someone later as they grow there. On the other hand, a company that won't support a future visa won't hire anyone who will ever need one, and every F-1 student eventually does. So I labeled that CLOSED and made it a rule that any wording about future sponsorship closes a posting. 

Then I split the data into a 196 case development set and a 16 cases holdout test set.
The first I used while building to fix rules as responses came back wrong. The second was the actual test dataset with 16 postings the system had never seen. It got all 16 right, which was a big improvement from using keywords alone which had previously missed a clearance requirement and a line hidden in an equal opportunity paragraph. In both sets, it never told anyone they could apply when they couldn't, which was the main error I wanted to avoid. 


## Token cost

Depending on the verdict, a check costs between $0.016 and $0.025, and a follow-up question about $0.002. The amount of input tokens coming from the postings was driving all the costs, so I aimed to cut costs in 4 ways: 

1- The runs use low effort unless they disagree
2- Closed postings skip the history and rules
3- Comparisons between companies don't call the model (fixed SQL)
4- A cheaper model handles follow-up routing, since sorting questions into three tools is an easy task
5- Next step could be to enable prompt caching for repeated system instructions. 

## Metrics
1. Wrong "you can apply" rate = sampled OPEN or OPEN WITH RISK verdicts I re-label as CLOSED ÷ all sampled. I'd re-label 50 random ones each week, and two or more wrong would mean something changed.
2. Suspicious pair rate = flagged OPEN verdicts (like a company with zero H-1B filings, or a verdict based only on a job-board badge) ÷ all OPEN verdicts. I'd review these first.
3. Disagreement and UNCLEAR rates = checks where the three runs disagreed, and UNCLEAR verdicts, each ÷ all checks. A rise in either means the model or the way companies write postings is changing.
4. Usage and operations = postings per visit and one-week return rate. Speed, failure rate and cost per check.


## Risks
One of the biggest risks was cutting the rules in half while dividing the chunks in the RAG, so I split them at their numbers to keep all of them whole. Another risk was the model making up rankings for the market comparison follow ups, so I made those questions skip the LLM and rely on a fixed query. Lastly, saying that company x filled 90 visa applications doesn’t tell people much without context. My first summary said Grainger files more H-1Bs than 99.3% of sponsors, which was massively overselling it. Most sponsors only file one or two petitions, so any regular sponsor lands in the top 1% which was making Grainger look overly friendly for new grads right before I found that only 2.7% of its filings were entry level. Since most of my user base are students targeting entry-level roles, I decided to show them the entry-level share among total filings and the company's rank for their role in their state.

