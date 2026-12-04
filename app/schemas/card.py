"""The card contract. One object, `Card`, is everything the page shows.

Counts in tests/fixtures/cards are examples for layout. They are not live query results.

Nested models are parts of that object (evidence, history, charts, citations).
They are not separate cards. `GET /fixtures/cards/{name}` returns one of these
so the UI can be built before the pipeline fills a live card.

The model rejects any field whose name contains "fein". Entry-level (Level I)
counts carry the lottery note from D-041. If the 3 classifier runs disagree,
the verdict is UNCLEAR.
"""
import re
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

VERDICTS = ("OPEN", "OPEN WITH RISK", "CLOSED", "NOT MENTIONED", "UNCLEAR")
VerdictLabel = Literal["OPEN", "OPEN WITH RISK", "CLOSED", "NOT MENTIONED", "UNCLEAR"]
EvidenceSource = Literal["employer_text", "platform_field", "none"]
HistoryStrength = Literal["strong entry-level history", "some history", "weak or no history", ""]
HistoryPurpose = Literal["evidence", "context", "skipped"]
ReasoningEffort = Literal["low", "high"]
Situation = Literal["CPT", "OPT", "STEM OPT"]

VEGA_LITE_SCHEMA = "https://vega.github.io/schema/vega-lite/v5.json"
SERIES_ALL = "All certified"
SERIES_LEVEL_I = "Level I"
WAGE_LABELS = ("Level I", "Level II", "Level III", "Level IV")
FISCAL_YEARS = (2023, 2024, 2025, 2026)

# Same sentence as app.data.history.NO_RECORD_NOTE. Tests keep the two copies in step.
NO_RECORD_NOTE = (
    "No H-1B record does not mean this employer does not hire international students. "
    "OPT and CPT hires leave no trace in this data."
)
# D-041. Shown wherever the card displays entry-level (Level I) filings.
LOTTERY_NOTE = (
    "Entry-level filings do not mean good lottery odds for an entry-level candidate. "
    "The H-1B lottery is weighted by wage level, and Level I offers were only 17.8% of FY2027 selections."
)
DISCLAIMER = "Not legal advice. Confirm with your DSO."

_FEIN_KEY = re.compile(r"fein", re.I)
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
FIXTURE_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "cards"


class UnknownCardFixture(LookupError):
    """No fixture with that name, or the name is not a plain fixture id."""


def _reject_fein(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if _FEIN_KEY.search(str(key)):
                raise ValueError("The card cannot include employer_fein.")
            _reject_fein(value)
    elif isinstance(node, list):
        for item in node:
            _reject_fein(item)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(_Strict):
    """The sentence the card quotes, and whether it came from the employer or a board field."""

    quote: str = ""
    source: EvidenceSource

    @model_validator(mode="after")
    def quote_when_sourced(self):
        if self.source != "none" and not self.quote.strip():
            raise ValueError("Evidence from the employer or a platform field needs a quote.")
        return self


class SituationWarning(_Strict):
    """A situation-specific line, such as the CPT return-offer warning."""

    text: str = Field(min_length=1)


class YearCount(_Strict):
    """Certified H-1B LCAs for one fiscal year. Level I is its own count."""

    fiscal_year: Literal[2023, 2024, 2025, 2026]
    filings: int = Field(ge=0)
    level_i: int = Field(ge=0)
    new_employment: int = Field(ge=0)
    level_i_new_employment: int = Field(ge=0)
    worker_positions: int = Field(ge=0)

    @model_validator(mode="after")
    def counts_fit(self):
        if self.level_i > self.filings:
            raise ValueError("Level I filings cannot exceed certified filings.")
        if self.new_employment > self.filings:
            raise ValueError("New-employment filings cannot exceed certified filings.")
        if self.level_i_new_employment > self.level_i:
            raise ValueError("Level I new-employment filings cannot exceed Level I filings.")
        if self.level_i_new_employment > self.new_employment:
            raise ValueError("Level I new-employment filings cannot exceed new-employment filings.")
        return self


class WageLevelCount(_Strict):
    """Certified H-1B LCAs at one wage level, for the role family."""

    level: Literal["I", "II", "III", "IV"]
    filings: int = Field(ge=0)


class HistoryNumbers(_Strict):
    """Company history the card shows. No FEIN. Level I counts include the lottery note."""

    family_name: str = Field(min_length=1)
    legal_names: list[str] = Field(min_length=1)
    found: bool
    role_family: str = Field(min_length=1)
    soc_codes: list[str] = Field(min_length=1)
    state: str = Field(pattern=r"^[A-Z]{2}$")
    state_name: str = Field(min_length=1)
    by_year: list[YearCount] = Field(min_length=4, max_length=4)
    wage_levels: list[WageLevelCount] = Field(min_length=4, max_length=4)
    no_record_note: Literal[NO_RECORD_NOTE]
    lottery_note: Literal[LOTTERY_NOTE]

    @model_validator(mode="after")
    def shape(self):
        if any(not name.strip() for name in self.legal_names):
            raise ValueError("Each legal name must be non-empty.")
        if any(not re.fullmatch(r"\d{2}-\d{4}", code) for code in self.soc_codes):
            raise ValueError("SOC codes must look like 15-2051.")
        years = [row.fiscal_year for row in self.by_year]
        if years != list(FISCAL_YEARS):
            raise ValueError("History years must be FY2023, FY2024, FY2025, FY2026 in that order.")
        levels = [row.level for row in self.wage_levels]
        if levels != ["I", "II", "III", "IV"]:
            raise ValueError("Wage levels must be I, II, III, IV in that order.")
        return self


class VegaLiteChart(_Strict):
    """A Vega-Lite v5 spec with inline data, ready for vega-embed."""

    spec: dict

    @model_validator(mode="after")
    def vega_lite(self):
        spec = self.spec
        if spec.get("$schema") != VEGA_LITE_SCHEMA:
            raise ValueError("Chart spec must use the Vega-Lite v5 schema.")
        mark = spec.get("mark")
        mark_type = mark.get("type") if isinstance(mark, dict) else mark
        if mark_type not in ("bar", "line"):
            raise ValueError("Card charts use a bar or line mark.")
        if not isinstance(spec.get("encoding"), dict):
            raise ValueError("Chart spec needs an encoding.")
        values = (spec.get("data") or {}).get("values")
        if not isinstance(values, list) or not values:
            raise ValueError("Chart spec needs inline data.values.")
        fields = [
            channel["field"]
            for channel in spec["encoding"].values()
            if isinstance(channel, dict) and "field" in channel
        ]
        if not fields:
            raise ValueError("Chart encoding must name at least one field.")
        for row in values:
            if not isinstance(row, dict):
                raise ValueError("Chart rows must be objects.")
            missing = [field for field in fields if field not in row]
            if missing:
                raise ValueError(f"Chart row is missing {missing}.")
        return self


class ChartSpecs(_Strict):
    """Trend, wage-level breakdown, the role-family and state line, and the lottery note."""

    trend: VegaLiteChart
    wage_levels: VegaLiteChart
    context_line: str = Field(min_length=1)
    lottery_note: Literal[LOTTERY_NOTE]


class Alternative(_Strict):
    """Another employer in the same role family and state, with recent entry-level filings."""

    employer_name: str = Field(min_length=1)
    role_family: str = Field(min_length=1)
    state: str = Field(pattern=r"^[A-Z]{2}$")
    level_i_filings: int = Field(ge=0)
    new_employment_filings: int = Field(ge=0)
    years_label: str = Field(min_length=1)
    why: str = Field(min_length=1)
    lottery_note: str = ""

    @model_validator(mode="after")
    def lottery_where_level_i_is_shown(self):
        if self.level_i_filings > 0 and self.lottery_note != LOTTERY_NOTE:
            raise ValueError("An alternative that shows entry-level filings must include the lottery note.")
        if self.level_i_filings == 0 and self.lottery_note:
            raise ValueError("The lottery note is attached only where entry-level filings are shown.")
        return self


class GuidanceCitation(_Strict):
    """One official page behind the guidance section."""

    url: str = Field(pattern=r"^https://[^\s]+$")
    page_title: str = Field(min_length=1)
    fetch_date: date
    quoted_claim: str = Field(min_length=1)


class RunAgreement(_Strict):
    """Three classifier runs. Disagreement makes the card UNCLEAR."""

    runs: Literal[3] = 3
    agreed: bool
    categories: list[str] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def agreement_matches_categories(self):
        if any(not category.strip() for category in self.categories):
            raise ValueError("Each run needs a category.")
        distinct = set(self.categories)
        if self.agreed and len(distinct) != 1:
            raise ValueError("Agreed runs must share one category.")
        if not self.agreed and len(distinct) < 2:
            raise ValueError("A disagreement needs more than one category.")
        return self


def _row_value(row, key):
    return row[key] if isinstance(row, dict) else getattr(row, key)


def build_trend_spec(by_year, title: str) -> dict:
    """Grouped bar spec: all certified H-1B LCAs, and Level I, for FY2023 to FY2026."""
    values = []
    for row in by_year:
        label = f"FY{_row_value(row, 'fiscal_year')}"
        values.append({"fiscal_year": label, "series": SERIES_ALL, "filings": _row_value(row, "filings")})
        values.append({"fiscal_year": label, "series": SERIES_LEVEL_I, "filings": _row_value(row, "level_i")})
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "title": title,
        "description": (
            "Certified H-1B LCAs by fiscal year, FY2023 to FY2026. "
            "Level I is shown separately from all certified filings."
        ),
        "data": {"values": values},
        "mark": {"type": "bar"},
        "encoding": {
            "x": {
                "field": "fiscal_year",
                "type": "ordinal",
                "title": "Fiscal year",
                "sort": ["FY2023", "FY2024", "FY2025", "FY2026"],
            },
            "y": {"field": "filings", "type": "quantitative", "title": "Certified LCAs"},
            "color": {
                "field": "series",
                "type": "nominal",
                "title": "Series",
                "scale": {"domain": [SERIES_ALL, SERIES_LEVEL_I]},
            },
            "xOffset": {"field": "series"},
        },
    }


def build_wage_spec(wage_levels, title: str) -> dict:
    """Bar spec: Level I through Level IV, filtered to the role family."""
    values = [
        {"wage_level": f"Level {_row_value(row, 'level')}", "filings": _row_value(row, "filings")}
        for row in wage_levels
    ]
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "title": title,
        "description": "Certified H-1B LCAs by wage level for this role family.",
        "data": {"values": values},
        "mark": {"type": "bar"},
        "encoding": {
            "x": {
                "field": "wage_level",
                "type": "ordinal",
                "title": "Wage level",
                "sort": list(WAGE_LABELS),
            },
            "y": {"field": "filings", "type": "quantitative", "title": "Certified LCAs"},
        },
    }


def chart_context_line(role_family: str, soc_codes: list[str], state_name: str) -> str:
    codes = ", ".join(f"SOC {code}" for code in soc_codes)
    return (
        f"{role_family} ({codes}) in {state_name}. "
        "The trend counts certified H-1B LCAs for this role family in this state, "
        "with Level I shown separately. Wage levels count this role family in all states."
    )


class Card(_Strict):
    """Everything the verdict card shows, including the footer."""

    verdict: VerdictLabel
    note: str = ""
    evidence: Evidence
    platform_only_note: str = ""
    situation: Situation
    situation_warnings: list[SituationWarning] = []
    role_title: str = Field(min_length=1)
    employer_name: str = Field(min_length=1)
    history_purpose: HistoryPurpose
    history_strength: HistoryStrength = ""
    history_strength_line: str = ""
    history: HistoryNumbers
    charts: ChartSpecs
    alternatives: list[Alternative] = []
    guidance_summary: str = Field(min_length=1)
    guidance: list[GuidanceCitation] = Field(min_length=1)
    ask_recruiter: str = Field(min_length=1)
    reasoning_effort: ReasoningEffort
    run_agreement: RunAgreement
    cost_usd: float = Field(ge=0)
    latency_ms: int = Field(ge=0)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    disclaimer: Literal[DISCLAIMER]

    @model_validator(mode="before")
    @classmethod
    def no_fein(cls, data):
        _reject_fein(data)
        return data

    @model_validator(mode="after")
    def card_rules(self):
        if not self.run_agreement.agreed and self.verdict != "UNCLEAR":
            raise ValueError("When the 3 runs disagree, the verdict is UNCLEAR.")
        if self.evidence.source == "platform_field":
            if self.verdict == "CLOSED":
                raise ValueError("A platform-only restriction cannot be CLOSED.")
            if not self.platform_only_note.strip():
                raise ValueError("Platform-field evidence needs a platform-only note.")
        elif self.platform_only_note.strip():
            raise ValueError("platform_only_note is only used when the evidence is a platform field.")
        if self.verdict in ("OPEN WITH RISK", "NOT MENTIONED"):
            if not self.history_strength:
                raise ValueError("This verdict shows a history strength line.")
            if self.history_strength not in self.history_strength_line:
                raise ValueError("The history strength line must include the strength label.")
        elif self.history_strength and self.history_strength not in self.history_strength_line:
            raise ValueError("The history strength line must include the strength label.")
        if self.verdict == "NOT MENTIONED" and self.history_purpose != "context":
            raise ValueError("On NOT MENTIONED, history is context. It does not decide the verdict.")
        if self.verdict == "CLOSED" and self.history_purpose != "skipped":
            raise ValueError("A CLOSED card skips company history.")
        if self.employer_name != self.history.family_name:
            raise ValueError("The employer name on the card must match the history family name.")
        line = self.charts.context_line
        if self.history.role_family not in line or self.history.state_name not in line:
            raise ValueError("The chart context line must name the role family and the state.")
        self._charts_match_history()
        return self

    def _charts_match_history(self):
        trend = {
            (row["fiscal_year"], row["series"]): row["filings"]
            for row in self.charts.trend.spec["data"]["values"]
        }
        if len(trend) != 8:
            raise ValueError("The trend chart needs all certified and Level I for each year FY2023 to FY2026.")
        for year in self.history.by_year:
            label = f"FY{year.fiscal_year}"
            if trend.get((label, SERIES_ALL)) != year.filings:
                raise ValueError("The trend chart filings must match the history numbers.")
            if trend.get((label, SERIES_LEVEL_I)) != year.level_i:
                raise ValueError("The trend chart Level I counts must match the history numbers.")
        wage = {
            row["wage_level"]: row["filings"]
            for row in self.charts.wage_levels.spec["data"]["values"]
        }
        if set(wage) != set(WAGE_LABELS) or len(wage) != 4:
            raise ValueError("The wage chart must show Level I, Level II, Level III, and Level IV.")
        for row in self.history.wage_levels:
            if wage.get(f"Level {row.level}") != row.filings:
                raise ValueError("The wage chart must match the role-family wage counts.")


def load_card_fixture(name: str) -> Card:
    """Read one fixture by name. Does not call a model or open the database."""
    if not _NAME.fullmatch(name or ""):
        raise UnknownCardFixture(name)
    path = FIXTURE_DIR / f"{name}.json"
    if not path.is_file():
        raise UnknownCardFixture(name)
    return Card.model_validate_json(path.read_text(encoding="utf-8"))
