User story
As an international student applying for internships, one of the things that bothered me the most was spending more time scanning job postings looking for one line about work authorization than on the applications themselves. In most of the postings the language was either unclear, or there was nothing at all. So I thought it would be useful to build a tool called “Can I even apply?” targeted to internationals on the job hunt. The goal was to find out whether a posting mentions work authorization at all, and when there’s none, to display the company’s historical data on visa sponsorship so that the user can decide whether it’s worth applying.

## Design

Initially my design was rules-based only, but companies word work authorization too differently for keywords alone, so I added an LLM layer.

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

1. The user picks CPT, OPT or STEM OPT. Returns one of five labels plus the sentence it used to decide.
2. Flags phrases like "now or in the future" or "US citizen" before any model runs.
3. Each sees different dev-set examples so they can disagree. Ties get more effort.
4. A job-board AI summary alone can never close a posting. Conflicts give UNCLEAR.
5. CLOSED shows similar companies that sponsor nearby. Others chart 4 years of DOL filings against peers.
6. 258 chunks of official pages, split at numbered rules. Every claim cites a source.
7. A cheap model sends each follow-up question to one of three tools.
8. Company history writes one checked SELECT on that employer's rows. Rankings skip the LLM. Rules go back to RAG.

## Evaluation

## Token cost

## Metrics

## Risks
