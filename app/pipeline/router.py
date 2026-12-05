"""Required route for each branch. Plain code. The orchestrator cannot drop it (D-030, D-088).

Feature A (guidance) and Feature B (alternatives) are named here and built in Phase 5.
This phase still keeps them on the route so a later step cannot pretend they were not required.

Every verdict other than CLOSED asks for history and the trend and wage charts (D-085, D-088).
The history builder drops the charts when the employer is not found.
"""
from app.pipeline.verdict import CLOSED, NOT_MENTIONED, UNCLEAR

LIGHT_CATEGORIES = {"explicitly_welcomes", "no_sponsorship_offered"}
CHARTS = ["trend", "wage_levels"]


def _skip():
    return {
        "depth": "skip",
        "skip_history": True,
        "required": ["alternatives"],
        "charts": [],
        "alternatives_if_weak": False,
        "guidance": False,
    }


def _with_charts(guidance, alternatives_if_weak, reason=None):
    required = ["history", "trend", "wage_levels"]
    if guidance:
        required.append("guidance")
    out = {
        "depth": "full",
        "skip_history": False,
        "required": required,
        "charts": list(CHARTS),
        "alternatives_if_weak": alternatives_if_weak,
        "guidance": guidance,
    }
    if reason:
        out["reason"] = reason
    return out


def plan_route(category, verdict, mandatory=True):
    """Return the required tools and which charts to build. Does not query the database."""
    category = category or "silent"
    # Preferred clearance is context, same as a silent posting (D-072, D-077).
    if category == "citizenship_or_clearance_required" and not mandatory and verdict != CLOSED:
        category = "silent"
    if verdict == CLOSED:
        return _skip()
    # A welcome or a no-sponsorship line still gets the charts. Weak history does not add alternatives.
    light_verdict = category in LIGHT_CATEGORIES and verdict != NOT_MENTIONED
    if verdict == UNCLEAR:
        return _with_charts(False, False, reason="unclear")
    return _with_charts(guidance=True, alternatives_if_weak=not light_verdict)


def with_weak_alternatives(route, strength, weak_label):
    """Copy the route, adding alternatives when full history is weak (D-030)."""
    out = {
        "depth": route["depth"],
        "skip_history": route["skip_history"],
        "required": list(route["required"]),
        "charts": list(route["charts"]),
        "alternatives_if_weak": route["alternatives_if_weak"],
        "guidance": route["guidance"],
    }
    if route["alternatives_if_weak"] and strength == weak_label and "alternatives" not in out["required"]:
        out["required"].append("alternatives")
    return out


def show_strength_line(verdict, history_ran):
    """The strength line is on the history card whenever history runs.

    That covers OPEN WITH RISK and NOT MENTIONED (D-032, D-077) and light history
    on an OPEN verdict. CLOSED skips history, so it has no line.
    """
    del verdict
    return bool(history_ran)
