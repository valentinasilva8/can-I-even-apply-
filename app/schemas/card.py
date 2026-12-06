"""The card contract. One object, `Card`, is everything the page shows.

Counts in tests/fixtures/cards are examples for layout. They are not live query results.

History and charts are null on a CLOSED card. They are also absent when the employer
was not found, except for a history block that says so and shows the no-record note.
The trend chart is the employer overall. The wage chart is the role family nationally,
or all roles when that family has fewer than 10 filings.

The model rejects any field whose name contains "fein". Entry-level (Level I)
counts carry the lottery note from D-041. If the 3 classifier runs disagree,
the verdict is UNCLEAR.
"""
import re
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.notes import ALTERNATIVES_NOTE, LOTTERY_NOTE, NO_RECORD_NOTE

VERDICTS = ("OPEN", "OPEN WITH RISK", "CLOSED", "NOT MENTIONED", "UNCLEAR")
VerdictLabel = Literal["OPEN", "OPEN WITH RISK", "CLOSED", "NOT MENTIONED", "UNCLEAR"]
CATEGORY_LABELS = (
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
)
CategoryLabel = Literal[
    "citizenship_or_clearance_required",
    "excludes_f1_students",
    "no_sponsorship_offered",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
]
EvidenceSource = Literal["employer_text", "platform_field", "none"]
HistoryStrength = Literal["strong entry-level history", "some history", "weak or no history", ""]
HistoryPurpose = Literal["explains_wording", "context", "skipped"]
ReasoningEffort = Literal["low", "high"]
Situation = Literal["CPT", "OPT", "STEM OPT"]
WageScope = Literal["role family", "all roles"]

VEGA_LITE_SCHEMA = "https://vega.github.io/schema/vega-lite/v5.json"
SERIES_ALL = "All certified"
SERIES_LEVEL_I = "Level I"
WAGE_LABELS = ("Level I", "Level II", "Level III", "Level IV")
FISCAL_YEARS = (2023, 2024, 2025, 2026)
WAGE_ROLE_FAMILY_MIN = 10
DISCLAIMER = "Not legal advice. Confirm with your DSO."
NO_ROLE_STATE_LINE = (
    "No single role family or state was found in this posting, "
    "so the charts cover all roles and all states."
)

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
    """Certified H-1B LCAs at one wage level."""

    level: Literal["I", "II", "III", "IV"]
    filings: int = Field(ge=0)


class HistoryNumbers(_Strict):
    """Company history the card shows. No FEIN.

    When found is false there are no counts and no SOC codes. The no-record note is still set.
    by_year is the employer overall (all roles, all states). wage_levels is the series on the
    wage chart: the role family nationally, or all roles when that family has fewer than 10 filings.
    """

    family_name: str = Field(min_length=1)
    legal_names: list[str] = []
    found: bool
    role_family: str = ""
    soc_codes: list[str] = []
    state: str = ""
    state_name: str = ""
    by_year: list[YearCount] = []
    wage_levels: list[WageLevelCount] = []
    wage_scope: WageScope | None = None
    role_family_filings: int | None = Field(default=None, ge=0)
    role_family_state_level_i: int | None = Field(default=None, ge=0)
    no_record_note: Literal[NO_RECORD_NOTE]
    lottery_note: str = ""

    @model_validator(mode="after")
    def shape(self):
        if not self.found:
            if self.by_year or self.wage_levels or self.soc_codes or self.legal_names:
                raise ValueError("An employer that was not found has no counts, no SOC codes, and no legal names.")
            if self.role_family or self.state or self.state_name:
                raise ValueError("An employer that was not found has no role-family or state counts.")
            if self.wage_scope is not None or self.role_family_filings is not None or self.role_family_state_level_i is not None:
                raise ValueError("An employer that was not found has no chart counts.")
            if self.lottery_note:
                raise ValueError("No entry-level filings are shown when the employer is not found.")
            return self
        if not self.legal_names or any(not name.strip() for name in self.legal_names):
            raise ValueError("A matched employer lists the legal names.")
        has_role = bool(self.role_family.strip())
        has_state = bool(self.state.strip() or self.state_name.strip())
        if has_role:
            if not self.soc_codes or any(not re.fullmatch(r"\d{2}-\d{4}", code) for code in self.soc_codes):
                raise ValueError("SOC codes must look like 15-2051.")
        elif self.soc_codes:
            raise ValueError("SOC codes need a role family.")
        if has_state:
            if not re.fullmatch(r"[A-Z]{2}", self.state) or not self.state_name.strip():
                raise ValueError("A state needs a 2-letter code and a name.")
        if [row.fiscal_year for row in self.by_year] != list(FISCAL_YEARS):
            raise ValueError("History years must be FY2023, FY2024, FY2025, FY2026 in that order.")
        if [row.level for row in self.wage_levels] != ["I", "II", "III", "IV"]:
            raise ValueError("Wage levels must be I, II, III, IV in that order.")
        if self.wage_scope is None or self.role_family_filings is None:
            raise ValueError("A matched employer includes the wage scope and the role-family total.")
        if has_role and has_state:
            if self.role_family_state_level_i is None:
                raise ValueError("The role-family and state count is required when both are known.")
        elif self.role_family_state_level_i is not None:
            raise ValueError("The role-family and state count needs both a role family and a state.")
        if not has_role and self.role_family_filings != 0:
            raise ValueError("Without a role family, the role-family total is 0.")
        if self.lottery_note != LOTTERY_NOTE:
            raise ValueError("History that shows Level I filings must include the lottery note.")
        if self.role_family_filings < WAGE_ROLE_FAMILY_MIN and self.wage_scope != "all roles":
            raise ValueError("When the role family has fewer than 10 filings, the wage chart shows all roles.")
        if self.role_family_filings >= WAGE_ROLE_FAMILY_MIN and self.wage_scope != "role family":
            raise ValueError("The wage chart shows the role family when that family has at least 10 filings.")
        wage_total = sum(row.filings for row in self.wage_levels)
        if self.wage_scope == "role family" and wage_total > self.role_family_filings:
            raise ValueError("Role-family wage levels cannot exceed the role-family total.")
        employer_total = sum(row.filings for row in self.by_year)
        if self.wage_scope == "all roles" and wage_total > employer_total:
            raise ValueError("All-roles wage levels cannot exceed the employer total.")
        if self.role_family_state_level_i is not None:
            employer_level_i = sum(row.level_i for row in self.by_year)
            if self.role_family_state_level_i > employer_level_i:
                raise ValueError("The role-family and state Level I count cannot exceed the employer total.")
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
        if not isinstance(spec.get("title"), str) or not spec["title"].strip():
            raise ValueError("Chart spec needs a title.")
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
    """Employer-wide trend, wage-level breakdown, the role-family and state sentence, and the lottery note."""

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
    """One official page behind the guidance section. chunk_id is the retrieved chunk."""

    url: str = Field(pattern=r"^https://[^\s]+$")
    page_title: str = Field(min_length=1)
    fetch_date: date
    quoted_claim: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)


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
    """Grouped bars: all certified H-1B LCAs for the employer, and Level I, FY2023 to FY2026."""
    values = []
    for row in by_year:
        label = f"FY{_row_value(row, 'fiscal_year')}"
        values.append({"fiscal_year": label, "series": SERIES_ALL, "filings": _row_value(row, "filings")})
        values.append({"fiscal_year": label, "series": SERIES_LEVEL_I, "filings": _row_value(row, "level_i")})
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "title": title,
        "description": (
            "Certified H-1B LCAs for this employer, all roles and all states, FY2023 to FY2026. "
            "Level I is its own series. " + LOTTERY_NOTE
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
    """Bars for Level I through Level IV. The title says role family or all roles, and the years."""
    values = [
        {"wage_level": f"Level {_row_value(row, 'level')}", "filings": _row_value(row, "filings")}
        for row in wage_levels
    ]
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "title": title,
        "description": "Certified H-1B LCAs by wage level, FY2023 to FY2026. " + LOTTERY_NOTE,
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


def build_alternatives_spec(alternatives, title: str) -> dict:
    """Bars comparing Level I filings for the suggested employers."""
    values = [
        {"employer": _row_value(row, "employer_name"), "level_i_filings": _row_value(row, "level_i_filings")}
        for row in alternatives
    ]
    return {
        "$schema": VEGA_LITE_SCHEMA,
        "title": title,
        "description": LOTTERY_NOTE,
        "data": {"values": values},
        "mark": {"type": "bar"},
        "encoding": {
            "x": {"field": "employer", "type": "nominal", "title": "Employer"},
            "y": {"field": "level_i_filings", "type": "quantitative", "title": "Level I filings"},
        },
    }


def trend_title(employer: str) -> str:
    return f"Certified H-1B LCAs for {employer}, all roles and all states, FY2023 to FY2026"


def wage_title(employer: str, role_family: str, scope: str) -> str:
    if scope == "role family":
        who = f"{role_family}, all states"
    else:
        who = f"{employer}, all roles"
    return f"Certified H-1B LCAs for {who}, by wage level, FY2023 to FY2026"


def chart_context_line(employer: str, count, role_family: str, state_name: str, years_label: str) -> str:
    """Role family and state Level I count, or what the trend covers when either is missing."""
    if not (role_family or "").strip() or not (state_name or "").strip():
        return NO_ROLE_STATE_LINE
    return (
        f"{employer} filed {count} entry-level (Level I) H-1Bs "
        f"for {role_family} in {state_name} in {years_label}."
    )


def _title_has_years(title: str) -> bool:
    return "FY2023" in title and "FY2026" in title


class MoreContext(_Strict):
    """One optional orchestrator result the student can see."""

    text: str = Field(min_length=1, max_length=280)
    tool: Literal["nearby_state", "compare_company", "extra_slice"]
    chart: VegaLiteChart | None = None


class CardMeta(_Strict):
    """Which classifier runs returned. A timed-out run is not a category."""

    timed_out_runs: list[int] = []
    runs_completed: int = 3


class Card(_Strict):
    """Everything the verdict card shows, including the footer."""

    verdict: VerdictLabel
    note: str = ""
    evidence: Evidence
    category: CategoryLabel
    evidence_source: EvidenceSource
    platform_only_note: str = ""
    situation: Situation
    situation_warnings: list[SituationWarning] = []
    role_title: str = Field(min_length=1)
    employer_name: str = Field(min_length=1)
    history_purpose: HistoryPurpose
    history_strength: HistoryStrength = ""
    history_strength_line: str = ""
    history: HistoryNumbers | None = None
    charts: ChartSpecs | None = None
    alternatives: list[Alternative] = []
    alternatives_chart: VegaLiteChart | None = None
    alternatives_note: str = ""
    guidance_summary: str = Field(min_length=1)
    guidance: list[GuidanceCitation] = []
    guidance_skip_reason: str = ""
    more_context: list[MoreContext] = []
    ask_recruiter: str = Field(min_length=1)
    reasoning_effort: ReasoningEffort
    run_agreement: RunAgreement
    meta: CardMeta = Field(default_factory=CardMeta)
    cost_usd: float = Field(ge=0)
    latency_ms: int = Field(ge=0)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    disclaimer: Literal[DISCLAIMER]

    def model_dump(self, **kwargs):
        """Leave meta off the card unless a classifier run timed out."""
        data = super().model_dump(**kwargs)
        meta = data.get("meta")
        if isinstance(meta, dict) and not meta.get("timed_out_runs") and meta.get("runs_completed") == 3:
            data.pop("meta", None)
        return data

    @model_validator(mode="before")
    @classmethod
    def no_fein(cls, data):
        _reject_fein(data)
        return data

    @model_validator(mode="after")
    def card_rules(self):
        if not self.run_agreement.agreed and self.verdict != "UNCLEAR":
            raise ValueError("When the 3 runs disagree, the verdict is UNCLEAR.")
        if self.evidence_source != self.evidence.source:
            raise ValueError("evidence_source must match evidence.source.")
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
        self._purpose_and_blocks()
        self._alternatives_chart()
        self._alternatives_note()
        self._guidance()
        return self

    def _purpose_and_blocks(self):
        if self.verdict in ("OPEN", "OPEN WITH RISK") and self.history_purpose != "explains_wording":
            raise ValueError("OPEN cards use history to explain the wording.")
        if self.verdict in ("NOT MENTIONED", "UNCLEAR") and self.history_purpose != "context":
            raise ValueError("NOT MENTIONED and UNCLEAR use history as context.")
        if self.verdict == "CLOSED":
            if self.history_purpose != "skipped":
                raise ValueError("A CLOSED card skips company history.")
            if self.history is not None or self.charts is not None:
                raise ValueError("A CLOSED card has no history and no charts.")
            return
        if self.history is None:
            raise ValueError("Only a CLOSED card omits the history block.")
        if self.employer_name != self.history.family_name:
            raise ValueError("The employer name on the card must match the history family name.")
        if not self.history.found:
            if self.charts is not None:
                raise ValueError("No charts when the employer is not found.")
            return
        if self.charts is None:
            raise ValueError(
                "A matched employer includes the trend and wage charts on every non-CLOSED card, "
                "including OPEN, OPEN WITH RISK, and UNCLEAR."
            )
        self._charts_match_history()

    def _charts_match_history(self):
        history = self.history
        charts = self.charts
        line = charts.context_line.strip()
        has_role_state = bool(history.role_family.strip()) and bool(history.state_name.strip())
        if has_role_state:
            if history.role_family not in line or history.state_name not in line:
                raise ValueError("The chart context line must name the role family and the state.")
            if f" {history.role_family_state_level_i} " not in f" {line} ":
                raise ValueError("The chart context line must include the role-family and state count.")
        elif line != NO_ROLE_STATE_LINE:
            raise ValueError(
                "When role family or state is missing, the context line says the charts cover all roles and all states."
            )
        trend_title = charts.trend.spec["title"]
        for bit in (history.family_name, "all roles", "all states", "FY2023", "FY2026"):
            if bit not in trend_title:
                raise ValueError(
                    "The trend chart title must name the employer, all roles, all states, and FY2023 to FY2026."
                )
        wage_title = charts.wage_levels.spec["title"]
        if not _title_has_years(wage_title) or "wage" not in wage_title.lower():
            raise ValueError("The wage chart title must say it counts wage levels in FY2023 to FY2026.")
        if history.wage_scope == "role family" and history.role_family not in wage_title:
            raise ValueError("The wage chart title must say it counts the role family.")
        if history.wage_scope == "all roles" and "all roles" not in wage_title:
            raise ValueError("The wage chart title must say it counts all roles.")
        trend = {
            (row["fiscal_year"], row["series"]): row["filings"]
            for row in charts.trend.spec["data"]["values"]
        }
        if len(trend) != 8:
            raise ValueError("The trend chart needs all certified and Level I for each year FY2023 to FY2026.")
        for year in history.by_year:
            label = f"FY{year.fiscal_year}"
            if trend.get((label, SERIES_ALL)) != year.filings:
                raise ValueError("The trend chart filings must match the employer-wide history.")
            if trend.get((label, SERIES_LEVEL_I)) != year.level_i:
                raise ValueError("The trend chart Level I counts must match the employer-wide history.")
        wage = {row["wage_level"]: row["filings"] for row in charts.wage_levels.spec["data"]["values"]}
        if set(wage) != set(WAGE_LABELS) or len(wage) != 4:
            raise ValueError("The wage chart must show Level I, Level II, Level III, and Level IV.")
        for row in history.wage_levels:
            if wage.get(f"Level {row.level}") != row.filings:
                raise ValueError("The wage chart must match the wage counts on the history block.")

    def _alternatives_chart(self):
        if len(self.alternatives) >= 2:
            if self.alternatives_chart is None:
                raise ValueError("Two or more alternatives need a Level I comparison chart.")
        elif self.alternatives_chart is not None:
            raise ValueError("An alternatives chart is only included when there are 2 or more alternatives.")
        if self.alternatives_chart is None:
            return
        title = self.alternatives_chart.spec["title"]
        if "FY" not in title or "Level I" not in title:
            raise ValueError("The alternatives chart title must say it counts Level I filings and name the fiscal years.")
        if LOTTERY_NOTE not in (self.alternatives_chart.spec.get("description") or ""):
            raise ValueError("The alternatives chart shows Level I filings, so it includes the lottery note.")
        rows = self.alternatives_chart.spec["data"]["values"]
        if len(rows) != len(self.alternatives):
            raise ValueError("The alternatives chart has one bar per suggested employer.")
        for alt, row in zip(self.alternatives, rows):
            if row.get("employer") != alt.employer_name or row.get("level_i_filings") != alt.level_i_filings:
                raise ValueError("The alternatives chart must match each employer's Level I filings.")

    def _alternatives_note(self):
        if self.alternatives:
            note = self.alternatives_note
            widened = (
                note.startswith("These are in ")
                or note.startswith("No similar employers in ")
                or note.startswith("No single worksite state was named, so these are nationwide.")
            )
            if note != ALTERNATIVES_NOTE and not widened:
                raise ValueError(
                    "A card with alternatives includes the filing-history note and the shared no-record note."
                )
            if "A filing history is not a promise they will sponsor this role." not in note:
                raise ValueError(
                    "A card with alternatives includes the filing-history note and the shared no-record note."
                )
            if not note.endswith(NO_RECORD_NOTE):
                raise ValueError(
                    "A card with alternatives includes the filing-history note and the shared no-record note."
                )
            return
        if self.alternatives_note:
            raise ValueError("The alternatives note is included only when alternatives are shown.")

    def _guidance(self):
        if self.guidance:
            if self.guidance_skip_reason.strip():
                raise ValueError("guidance_skip_reason is set only when guidance is empty.")
            return
        if not self.guidance_skip_reason.strip():
            raise ValueError("An empty guidance list needs a non-empty guidance_skip_reason.")


def load_card_fixture(name: str) -> Card:
    """Read one fixture by name. Does not call a model or open the database."""
    if not _NAME.fullmatch(name or ""):
        raise UnknownCardFixture(name)
    path = FIXTURE_DIR / f"{name}.json"
    if not path.is_file():
        raise UnknownCardFixture(name)
    return Card.model_validate_json(path.read_text(encoding="utf-8"))
