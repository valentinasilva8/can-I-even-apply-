"""Required route per branch. The lists are the guardrail the orchestrator is not allowed to drop."""
import pytest

from app.pipeline.router import plan_route, with_weak_alternatives
from app.data.history import WEAK, SOME, STRONG


CHARTS = ["trend", "wage_levels"]


@pytest.mark.parametrize("category,verdict,mandatory,depth,history,charts", [
    ("citizenship_or_clearance_required", "CLOSED", True, "skip", True, []),
    ("excludes_f1_students", "CLOSED", True, "skip", True, []),
    ("explicitly_welcomes", "OPEN", True, "full", False, CHARTS),
    ("no_sponsorship_offered", "OPEN WITH RISK", True, "full", False, CHARTS),
    ("authorized_to_work_only", "OPEN WITH RISK", True, "full", False, CHARTS),
    ("silent", "NOT MENTIONED", True, "full", False, CHARTS),
    ("citizenship_or_clearance_required", "NOT MENTIONED", False, "full", False, CHARTS),
    ("silent", "UNCLEAR", True, "full", False, CHARTS),
])
def test_route_by_branch(category, verdict, mandatory, depth, history, charts):
    route = plan_route(category, verdict, mandatory=mandatory)
    assert route["depth"] == depth
    assert route["skip_history"] is history
    assert route["charts"] == charts
    if history:
        assert "history" not in route["required"]
        assert route["required"] == ["alternatives"]
    else:
        assert "history" in route["required"]


def test_weak_full_history_adds_alternatives_and_some_does_not():
    route = plan_route("silent", "NOT MENTIONED")
    weak = with_weak_alternatives(route, WEAK, WEAK)
    some = with_weak_alternatives(route, SOME, WEAK)
    strong = with_weak_alternatives(route, STRONG, WEAK)
    assert weak["required"][-1] == "alternatives"
    assert "alternatives" not in some["required"]
    assert "alternatives" not in strong["required"]
    assert "history" in weak["required"] and "history" in some["required"]


def test_welcome_still_has_charts_and_does_not_add_alternatives_when_weak():
    route = plan_route("explicitly_welcomes", "OPEN")
    out = with_weak_alternatives(route, WEAK, WEAK)
    assert "alternatives" not in out["required"]
    assert out["charts"] == ["trend", "wage_levels"]
    assert "guidance" not in plan_route("silent", "UNCLEAR")["required"]
