"""Required route for each branch. Plain code. The orchestrator cannot drop it (D-030, D-085).

Feature A (guidance) and Feature B (alternatives) are named here and built in Phase 5.
This phase still keeps them on the route so a later step cannot pretend they were not required.
"""
from app.pipeline.verdict import CLOSED, NOT_MENTIONED, UNCLEAR

LIGHT_CATEGORIES = {"explicitly_welcomes", "no_sponsorship_offered"}
FULL_CATEGORIES = {"authorized_to_work_only", "silent"}
CLOSED_CATEGORIES = {"citizenship_or_clearance_required", "excludes_f1_students"}


def _skip():
    return {
        "depth": "skip",
        "skip_history": True,
        "required": ["alternatives"],
        "charts": [],
        "alternatives_if_weak": False,
        "guidance": False,
    }


def plan_route(category, verdict, mandatory=True):
    """Return the required tools and which charts to build. Does not query the database."""
    category = category or "silent"
    # Preferred clearance is context, same as a silent posting (D-072, D-077).
    if category == "citizenship_or_clearance_required" and not mandatory and verdict != CLOSED:
        category = "silent"
    if verdict == CLOSED:
        return _skip()
    # UNCLEAR is uncertainty about the posting, not a request for the full trend.
    if verdict == UNCLEAR:
        return {
            "depth": "light",
            "skip_history": False,
            "required": ["history"],
            "charts": [],
            "alternatives_if_weak": False,
            "guidance": False,
            "reason": "unclear",
        }
    if category in CLOSED_CATEGORIES and verdict != NOT_MENTIONED:
        return _skip()
    if category in LIGHT_CATEGORIES and verdict != NOT_MENTIONED:
        return {
            "depth": "light",
            "skip_history": False,
            "required": ["history", "guidance"],
            "charts": [],
            "alternatives_if_weak": False,
            "guidance": True,
        }
    if category in FULL_CATEGORIES or verdict == NOT_MENTIONED:
        return {
            "depth": "full",
            "skip_history": False,
            "required": ["history", "trend", "wage_levels", "guidance"],
            "charts": ["trend", "wage_levels", "role_state"],
            "alternatives_if_weak": True,
            "guidance": True,
        }
    # UNCLEAR and any other label: numbers only. They do not change the verdict.
    return {
        "depth": "light",
        "skip_history": False,
        "required": ["history"],
        "charts": [],
        "alternatives_if_weak": False,
        "guidance": False,
        "reason": "unclear_or_other",
    }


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
