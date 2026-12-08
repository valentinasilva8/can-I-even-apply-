## User story

When looking through job postings as an international student, the majority of my time was spent reading through job postings to see if they mentioned anything about work authorization. Most postings either didn’t include any information on this topic or used very unclear language. So I built “Can I even apply?” to show international job seekers if a particular posting even addresses the issue. If not, the site then shows the user the company’s previous visa sponsorship decisions to assist them in deciding whether it's worth applying.

## Design

```mermaid
%%{init: {"flowchart": {"htmlLabels": false}}}%%
flowchart TD
    A["1 Paste job"] --> B["2 Keyword scan"]
    B --> C["3 3 classifiers"]
    C --> D["4 Combiner"]
    D -->|CLOSED| E["5a Similar sponsors"]
    D -->|Other labels| F["5b H-1B history"]
    E --> G["6 RAG"]
    F --> G
    G --> H["7 Follow-ups"]
    H --> I["8 3 tools"]
```

1. The user pastes in a job posting and selects their current work authorization status. The app applies one of the following labels with an explanation to the user; OPEN, OPEN WITH RISK, CLOSED, NOT MENTIONED or UNCLEAR.

2. Prior to running any model on the text some keywords are checked for to flag potential issues. Originally I was going to use only rules to perform this task but since companies use various wordings I added an LLM component.

3. The 3 classifiers are shown different examples from my labeled set so they may come to different conclusions. In the case of a tie more effort is expended to make a decision.

4. The final decision is made by a hard coded combiner with guardrails.

5. If the decision is CLOSED other companies in the area that sponsor employees are identified for the user. With the other labels historical data on the company is retrieved and compared to other companies.

6. RAG to find official rules for user’s situation. 258 embedded chunks of government pages. Every claim cites source chunk.

7. Cheap model to send each follow up to their respective tools.

8. Company history questions are answered using Text2SQL (one SELECT on that employer's rows). Fixed SQL statements are used to compare company to peers in the market. General rules related questions go back to RAG.

## Evaluation
I created my own test data using job postings found on various websites.
I first divided 145 sentences referring to work authorization into one of 6 categories ranging from ‘explicitly welcomes’ to ‘excludes F-1 students’, which sometimes were tricky to define. One posting mentioned they may not sponsor an H-1B visa in the future so I had to decide if ‘we don’t sponsor’ should be interpreted the same as ‘we will never sponsor’. Since a company has no effect on an individual’s ability to do CPT or OPT to work, a company is free to not sponsor an individual for one position and later sponsor them for another. Conversely, a company that states they will never sponsor an employee to work in the U.S. with any type of visa would never hire an individual who would fall into that category. Therefore I considered postings with language regarding future visa sponsorship to mean the company would not consider hiring an F-1 student and classified those ‘CLOSED’.

132 sentences + 64 labeled postings made 196 cases that were used to correct rules based on incorrect classifications (excluding the 13 used by the classifiers). I later used 16 new unseen sample postings to test. The system correctly classified all 16 samples as opposed to previously misclassifying samples using keywords only. The system never suggested an individual was eligible to apply when in fact they were not, which was the main error I wanted to avoid.

## Token cost

The price of each check is between $0.016 and $0.025 depending on the verdict. The costs were mostly associated with the amount of input tokens, but I aimed to cut costs in the following areas:

1. Most runs use low effort unless models disagree.
2. With ‘closed’ postings there is no need to explain the history of the company.
3. Comparisons between companies use a fixed SQL and no model is needed.
4. Rerouting the questions to three different tools to perform the follow up work could be done using a cheaper model.

## Metrics

1. Wrong "you can apply" rate = sampled OPEN or OPEN WITH RISK verdicts I re-label as CLOSED over all sampled. I'd re-label 50 random ones each week, and if more than 2 of these 50 had been erroneously labeled I'd investigate.

2. “Suspicious pair rate” is the ratio of “OPEN” verdicts determined to be suspicious to all “OPEN” verdicts (like "OPEN" coming from a company with zero H-1B filings).

3. Increases in either the ‘Disagreement’ or ‘UNCLEAR’ rate would signify the method used by companies to post jobs is changing.

4. Other measures could include the average number of jobs posted per visit to the site and the percentage of users returning in a week’s time.

## Risks
While dividing the chunks in the RAG, I was scared that the same rule would end up in different segments, so I separated them at the numbers to keep them all intact. Another risk was having the model invent rank order lists to compare to other companies in the market. To mitigate this I made those questions bypass the LLM and use a hard coded query. Lastly, stating company X filed 90 H-1B applications gives very little information to users. In one of my initial summaries I stated Grainger files more H-1Bs than 99.3% of other companies. Very few companies file more than 1 or 2 of these applications so from a student’s point of view Grainger looks very generous in filing H-1Bs for recent graduates when in reality only 2.7% of their filings were entry-level. So I began showing users the percentage of each company’s filings that were for entry-level roles and that company’s rank in that occupation in the job's state.
