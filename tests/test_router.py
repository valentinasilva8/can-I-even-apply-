"""Required route per branch. The lists are the guardrail the orchestrator is not allowed to drop."""
import pytest

from app.pipeline.router import plan_route, with_weak_alternatives
from app.data.history import WEAK, SOME, STRONG


@pytest.mark.parametrize("category,verdict,mandatory,depth,history,charts", [
    ("citizenship_or_clearance_required", "CLOSED", True, "skip", True, []),
    ("excludes_f1_students", "CLOSED", True, "skip", True, []),
    ("explicitly_welcomes", "OPEN", True, "light", False, []),
    ("no_sponsorship_offered", "OPEN WITH RISK", True, "light", False, []),
    ("authorized_to_work_only", "OPEN WITH RISK", True, "full", False, ["trend", "wage_levels", "role_state"]),
    ("silent", "NOT MENTIONED", True, "full", False, ["trend", "wage_levels", "role_state"]),
    ("citizenship_or_clearance_required", "NOT MENTIONED", False, "full", False, ["trend", "wage_levels", "role_state"]),
    ("silent", "UNCLEAR", True, "light", False, []),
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


def test_light_route_does_not_add_alternatives_when_weak():
    route = plan_route("explicitly_welcomes", "OPEN")
    out = with_weak_alternatives(route, WEAK, WEAK)
    assert out["required"] == ["history", "guidance"]
    assert out["charts"] == []
