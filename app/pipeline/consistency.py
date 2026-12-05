"""Three classifier runs at once, each with a different few-shot subset (D-087).

Every call starts at low effort. If the effective categories differ, or any run fails to
parse, only the disagreeing runs are called again at high effort. The verdict is UNCLEAR
only if they still disagree. The critic is not part of this step (D-086).
"""
import asyncio
from collections import Counter

from app.pipeline.classifier import Classification, classify
from app.pipeline.verdict import _llm_effective

N_RUNS = 3


def effective_category(clf: Classification) -> str:
    """Category the combiner would use. A parse failure is not a category."""
    if clf.parse_error:
        return ""
    return _llm_effective(clf)


def runs_disagree(clfs: list[Classification]) -> bool:
    """True when the three effective categories are not the same, including a parse failure."""
    if len(clfs) != N_RUNS:
        return True
    cats = [effective_category(c) for c in clfs]
    if any(cat == "" for cat in cats):
        return True
    return len(set(cats)) > 1


def majority_raw(clfs: list[Classification]) -> str:
    """Most common raw category. Empty on a tie or when every run failed to parse."""
    cats = [c.category for c in clfs if not c.parse_error]
    if not cats:
        return ""
    ranked = Counter(cats).most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return ""
    return ranked[0][0]


def indexes_to_rerun(clfs: list[Classification]) -> list[int]:
    """Runs that do not share the majority effective category. All of them on a tie."""
    if not runs_disagree(clfs):
        return []
    cats = [effective_category(c) for c in clfs]
    ranked = Counter(cats).most_common()
    if len(ranked) > 1 and ranked[0][1] > ranked[1][1] and ranked[0][0] != "":
        majority = ranked[0][0]
        return [i for i, cat in enumerate(cats) if cat != majority]
    return list(range(len(clfs)))


def fanout_with_escalation(cfg, posting: str, rule=None, complete_fn=None):
    """Low effort first. Rerun only the disagreeing runs at high effort."""
    clfs = fanout(cfg, posting, rule, complete_fn, effort_override="low")
    rerun = indexes_to_rerun(clfs)
    for index in rerun:
        clfs[index] = classify(
            cfg, posting, run_index=index, rule=rule, complete_fn=complete_fn,
            effort_override="high", skip_pace=True,
        )
    return clfs, rerun


def fanout(cfg, posting: str, rule=None, complete_fn=None, effort_override: str | None = None):
    """Run indexes 0, 1, and 2 in parallel. Returns the three classifications in that order."""

    def one(index: int):
        return classify(
            cfg, posting, run_index=index, rule=rule, complete_fn=complete_fn,
            effort_override=effort_override, skip_pace=True,
        )

    async def _go():
        return await asyncio.gather(*[asyncio.to_thread(one, i) for i in range(N_RUNS)])

    return list(asyncio.run(_go()))
