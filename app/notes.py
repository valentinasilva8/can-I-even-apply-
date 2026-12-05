"""Sentences the history query and the card both show.

One constant lives here. app/schemas/card.py and app/data/history.py import it.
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
