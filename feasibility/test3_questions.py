"""Test 3: 15 student questions with hand-written ground-truth SQL.

Each question carries the employer filter the name matcher (Test 2) would hand to the Text2SQL step,
because in the app the employer is resolved first and Text2SQL answers the question about it.
"""

QUESTIONS = [
    {
        "id": 1,
        "question": "How many H-1B LCAs did Google get certified this year?",
        "employer_filter": "employer_name_norm LIKE 'google%'",
        "sql": "SELECT COUNT(*) FROM lca WHERE employer_name_norm LIKE 'google%' AND visa_class = 'H-1B'",
    },
    {
        "id": 2,
        "question": "How many New York Times filings are classified under the Data Scientists occupation?",
        "employer_filter": "employer_name_norm = 'new york times'",
        "sql": "SELECT COUNT(*) FROM lca WHERE employer_name_norm = 'new york times' "
               "AND soc_code LIKE '15-2051%'",
    },
    {
        "id": 3,
        "question": "What are the 5 job titles Meta files the most LCAs for?",
        "employer_filter": "employer_name_norm = 'meta platforms'",
        "sql": "SELECT job_title, COUNT(*) AS n FROM lca WHERE employer_name_norm = 'meta platforms' "
               "GROUP BY job_title ORDER BY n DESC LIMIT 5",
        "ordered": True,
    },
    {
        "id": 4,
        "question": "What is the average yearly salary on Amazon's LCAs for Data Scientist titles?",
        "employer_filter": "employer_name_norm LIKE 'amazon%'",
        "sql": "SELECT ROUND(AVG(annual_wage), 0) FROM lca WHERE employer_name_norm LIKE 'amazon%' "
               "AND job_title LIKE '%data scientist%'",
    },
    {
        "id": 5,
        "question": "Which 5 states have the most Goldman Sachs H-1B worksites?",
        "employer_filter": "employer_name_norm LIKE 'goldman sachs%'",
        "sql": "SELECT worksite_state, COUNT(*) AS n FROM lca WHERE employer_name_norm LIKE 'goldman sachs%' "
               "AND visa_class = 'H-1B' GROUP BY worksite_state ORDER BY n DESC LIMIT 5",
        "ordered": True,
    },
    {
        "id": 6,
        "question": "How many LCAs did JPMorgan file under the Data Scientists occupation code?",
        "employer_filter": "employer_name_norm LIKE 'jpmorgan%'",
        "sql": "SELECT COUNT(*) FROM lca WHERE employer_name_norm LIKE 'jpmorgan%' AND soc_code LIKE '15-2051%'",
    },
    {
        "id": 7,
        "question": "Does Spotify sponsor analyst roles? How many analyst filings are there?",
        "employer_filter": "employer_name_norm = 'spotify'",
        "sql": "SELECT COUNT(*) FROM lca WHERE employer_name_norm = 'spotify' AND job_title LIKE '%analyst%'",
    },
    {
        "id": 8,
        "question": "What is the lowest yearly salary Capital One listed for any analyst title?",
        "employer_filter": "employer_name_norm LIKE 'capital one%'",
        "sql": "SELECT MIN(annual_wage) FROM lca WHERE employer_name_norm LIKE 'capital one%' "
               "AND job_title LIKE '%analyst%'",
    },
    {
        "id": 9,
        "question": "How many machine learning jobs did Uber file for, and what is the average yearly wage?",
        "employer_filter": "employer_name_norm LIKE 'uber%'",
        "sql": "SELECT COUNT(*), ROUND(AVG(annual_wage), 0) FROM lca WHERE employer_name_norm LIKE 'uber%' "
               "AND job_title LIKE '%machine learning%'",
    },
    {
        "id": 10,
        "question": "Which prevailing wage levels does Two Sigma use, and how often?",
        "employer_filter": "employer_name_norm LIKE 'two sigma%'",
        "sql": "SELECT pw_wage_level, COUNT(*) AS n FROM lca WHERE employer_name_norm LIKE 'two sigma%' "
               "GROUP BY pw_wage_level ORDER BY n DESC",
    },
    {
        "id": 11,
        "question": "Which 3 cities does Databricks file the most LCAs for?",
        "employer_filter": "employer_name_norm = 'databricks'",
        "sql": "SELECT worksite_city, COUNT(*) AS n FROM lca WHERE employer_name_norm = 'databricks' "
               "GROUP BY worksite_city ORDER BY n DESC LIMIT 3",
    },
    {
        "id": 12,
        "question": "How many Citibank LCAs are for jobs in New York state?",
        "employer_filter": "employer_name_norm LIKE 'citibank%'",
        "sql": "SELECT COUNT(*) FROM lca WHERE employer_name_norm LIKE 'citibank%' AND worksite_state = 'NY'",
    },
    {
        "id": 13,
        "question": "Is Anthropic marked as H-1B dependent or as a willful violator?",
        "employer_filter": "employer_name_norm = 'anthropic pbc'",
        "sql": "SELECT DISTINCT h_1b_dependent, willful_violator FROM lca WHERE employer_name_norm = 'anthropic pbc'",
    },
    {
        "id": 14,
        "question": "How many different job titles has Nvidia filed under the Data Scientists occupation code?",
        "employer_filter": "employer_name_norm = 'nvidia'",
        "sql": "SELECT COUNT(DISTINCT job_title) FROM lca WHERE employer_name_norm = 'nvidia' "
               "AND soc_code LIKE '15-2051%'",
    },
    {
        "id": 15,
        "question": "How many LCAs did Microsoft get certified in each quarter of the fiscal year?",
        "employer_filter": "employer_name_norm = 'microsoft'",
        "sql": "SELECT source_quarter, COUNT(*) FROM lca WHERE employer_name_norm = 'microsoft' "
               "GROUP BY source_quarter ORDER BY source_quarter",
        "ordered": True,
    },
]
