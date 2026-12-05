"""Sentences the history query and the card both show.

Shared sentences live here. app/schemas/card.py and app/data/history.py import them.
"""

NO_RECORD_NOTE = (
    "No H-1B record does not mean this employer does not hire international students. "
    "OPT and CPT hires leave no trace in this data."
)

# D-041. Shown wherever entry-level (Level I) filings are shown.
LOTTERY_NOTE = (
    "Entry-level filings do not mean good lottery odds for an entry-level candidate. "
    "The H-1B lottery is weighted by wage level, and Level I offers were only 17.8% of FY2027 selections."
)

# D-100. Shown when the card lists suggested employers. The no-record sentence is not copied.
ALTERNATIVES_NOTE = (
    "These employers filed more entry-level (Level I) H-1Bs for this role family in this state "
    "during the recent fiscal years. A filing history is not a promise they will sponsor this role. "
    + NO_RECORD_NOTE
)
