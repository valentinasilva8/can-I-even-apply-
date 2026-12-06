"""Saved cards and chart examples for GET /gallery. This module never calls a model."""
import json

from markupsafe import Markup

from app.charts import alternatives_chart, followup_chart, role_state_chart
from app.config import ROOT
from app.schemas.card import Card

DEMO_DIR = ROOT / "data" / "demo_cards"

# The same Microsoft trend, drawn at three widths.
TREND_SIZES = (
    ("Microsoft", "big", 640, 320),
    ("Grainger", "medium", 360, 200),
    ("Raise", "tiny", 160, 110),
)


def load_demo_cards() -> list[tuple[str, Card]]:
    if not DEMO_DIR.is_dir():
        return []
    cards = []
    for path in sorted(DEMO_DIR.glob("*.json")):
        cards.append((path.stem, Card.model_validate_json(path.read_text(encoding="utf-8"))))
    return cards


def verdict_class(verdict: str) -> str:
    return "verdict-" + verdict.lower().replace(" ", "-")


def _sized(spec: dict, width: int, height: int) -> dict:
    drawn = dict(spec)
    drawn["width"] = width
    drawn["height"] = height
    return drawn


def _add(examples: list, specs: dict, key: str, title: str, description: str, spec: dict, size: str):
    specs[key] = spec
    examples.append({
        "key": key,
        "title": title,
        "description": description,
        "size": size,
    })


def chart_examples(cards: list[tuple[str, Card]]) -> tuple[list[dict], dict]:
    """Large chart examples plus the same trend at three sizes. No model and no database."""
    by_stem = {stem: card for stem, card in cards}
    examples: list[dict] = []
    specs: dict = {}

    microsoft = by_stem.get("microsoft_ai_strategy_operations_associate")
    if microsoft and microsoft.charts and microsoft.charts.trend:
        trend = microsoft.charts.trend.spec
        _add(
            examples, specs, "trend",
            trend.get("title") or "Trend",
            trend.get("description") or "",
            _sized(trend, 640, 320),
            "large",
        )
        for employer, label, width, height in TREND_SIZES:
            _add(
                examples, specs, f"trend-{label}",
                f"{employer} ({label})",
                "The same Microsoft trend chart, drawn at three sizes.",
                _sized(trend, width, height),
                label,
            )

    grainger = by_stem.get("grainger_ds_intern")
    if grainger and grainger.charts and grainger.charts.wage_levels:
        wage = grainger.charts.wage_levels.spec
        _add(
            examples, specs, "wage",
            wage.get("title") or "Wage levels",
            wage.get("description") or "",
            _sized(wage, 640, 320),
            "large",
        )
    if grainger and grainger.history and grainger.history.role_family and grainger.history.state_name:
        recent = grainger.history.role_family_state_level_i or 0
        built = role_state_chart(
            [{"fiscal_year": 2026, "level_i": recent}],
            recent,
            "FY2025 to FY2026",
            grainger.history.role_family,
            grainger.history.state_name,
            grainger.employer_name,
            "FY2025 to FY2026",
        )
        spec = built["spec"]
        description = spec.get("description") or ""
        if grainger.charts and grainger.charts.context_line:
            description = grainger.charts.context_line + " " + description
        _add(
            examples, specs, "role-state",
            spec.get("title") or "Role and state",
            description,
            _sized(spec, 640, 280),
            "large",
        )

    sample = alternatives_chart(
        [
            {"employer_name": "Employer A", "level_i_filings": 14},
            {"employer_name": "Employer B", "level_i_filings": 9},
            {"employer_name": "Employer C", "level_i_filings": 6},
        ],
        "Example alternatives chart: entry-level filings for other employers",
    )
    if sample:
        spec = sample["spec"]
        _add(
            examples, specs, "alternatives",
            spec.get("title") or "Alternatives",
            (spec.get("description") or "")
            + " These three bars are a sample so the chart can be seen. None of the saved cards included an alternatives chart.",
            _sized(spec, 640, 280),
            "large",
        )

    text = followup_chart(
        {"chart": "bar", "x": "state", "y": "filings"},
        ["state", "filings"],
        [("Illinois", 4), ("New York", 11), ("Texas", 6)],
        "Example employer",
        "FY2025 to FY2026",
    )
    spec = text["spec"]
    _add(
        examples, specs, "text2sql",
        "Text2SQL chart example: " + (spec.get("title") or "filings by state"),
        (spec.get("description") or "")
        + " These rows are fixed. This page does not call a model.",
        _sized(spec, 640, 280),
        "large",
    )
    return examples, specs


def card_charts(stem: str, card: Card, specs: dict) -> list[dict]:
    drawn = []
    if card.charts:
        for key, chart in (("trend", card.charts.trend), ("wage", card.charts.wage_levels)):
            if not chart:
                continue
            spec_id = f"{stem}-{key}"
            spec = _sized(chart.spec, 640, 300)
            specs[spec_id] = spec
            drawn.append({
                "key": spec_id,
                "title": spec.get("title") or "",
                "description": spec.get("description") or "",
                "size": "large",
            })
    if card.alternatives_chart:
        spec_id = f"{stem}-alternatives"
        spec = _sized(card.alternatives_chart.spec, 640, 280)
        specs[spec_id] = spec
        drawn.append({
            "key": spec_id,
            "title": spec.get("title") or "",
            "description": spec.get("description") or "",
            "size": "large",
        })
    return drawn


def gallery_view() -> dict:
    loaded = load_demo_cards()
    examples, specs = chart_examples(loaded)
    blocks = []
    for stem, card in loaded:
        blocks.append({
            "stem": stem,
            "card": card,
            "verdict_class": verdict_class(card.verdict),
            "charts": card_charts(stem, card, specs),
        })
    payload = json.dumps(specs).replace("<", "\\u003c")
    return {"blocks": blocks, "examples": examples, "specs_json": Markup(payload)}
