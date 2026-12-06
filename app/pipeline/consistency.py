"""Three classifier runs at once, each with a different few-shot subset (D-087).

Every call starts at low effort. If the effective categories differ, or any run fails to
parse, only the disagreeing runs are called again at high effort. Evals use
llm.eval_escalation_timeout_seconds. POST /check passes llm.app_escalation_timeout_seconds,
capped at 40 seconds. If that call times out, one more low-effort run uses a different
8-of-12 subset. The verdict is UNCLEAR only if they still disagree.
The critic is not part of this step (D-086).
"""
import asyncio
import logging
import time
from collections import Counter

from app.pipeline.classifier import Classification, classify
from app.pipeline.verdict import _llm_effective

logger = logging.getLogger(__name__)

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


# POST /check never waits longer than this on the high-effort rerun.
APP_ESCALATION_TIMEOUT_MAX = 40.0


def escalation_timeout_seconds(cfg) -> float:
    """Eval high-effort rerun. Not the timeout POST /check uses."""
    llm = (cfg or {}).get("llm") or {}
    raw = llm.get("eval_escalation_timeout_seconds")
    if raw is None:
        raw = llm.get("escalation_timeout_seconds")
    if isinstance(raw, dict):
        raw = raw.get("eval")
    if raw is None:
        base = float(llm.get("timeout_seconds") or 60)
        return max(base * 3.0, 180.0)
    return float(raw)


def app_escalation_timeout_seconds(cfg) -> float:
    """POST /check high-effort rerun. Reads the app value and caps it at 40 seconds.

    A bare eval timeout is not a fallback. A missing app value is 40 seconds.
    """
    llm = (cfg or {}).get("llm") or {}
    raw = llm.get("app_escalation_timeout_seconds")
    if raw is None:
        block = llm.get("escalation_timeout_seconds")
        if isinstance(block, dict):
            raw = block.get("app")
    if raw is None:
        raw = APP_ESCALATION_TIMEOUT_MAX
    try:
        seconds = float(raw)
    except (TypeError, ValueError):
        seconds = APP_ESCALATION_TIMEOUT_MAX
    if seconds <= 0:
        seconds = APP_ESCALATION_TIMEOUT_MAX
    return min(seconds, APP_ESCALATION_TIMEOUT_MAX)


def _timed_out(exc: BaseException) -> bool:
    if isinstance(exc, TimeoutError):
        return True
    if "timeout" in type(exc).__name__.lower():
        return True
    text = str(exc).lower()
    return "timed out" in text or "deadline exceeded" in text


def fanout_with_escalation(cfg, posting: str, rule=None, complete_fn=None, timeout_seconds=None):
    """Low effort first. Rerun only the disagreeing runs at high effort.

    timeout_seconds overrides the eval timeout for this call. POST /check passes the
    app timeout. None keeps llm.eval_escalation_timeout_seconds.

    Returns the three classifications, the rerun indexes, and an escalation record:
    whether it fired, its latency, and whether the disagreement resolved.
    """
    clfs = fanout(cfg, posting, rule, complete_fn, effort_override="low")
    rerun = indexes_to_rerun(clfs)
    record = {
        "fired": bool(rerun),
        "indexes": list(rerun),
        "latency_s": 0.0,
        "resolved": not runs_disagree(clfs),
        "timed_out": False,
        "fallback_used": False,
        "fallback_ids": [],
    }
    if not rerun:
        return clfs, rerun, record

    if timeout_seconds is None:
        high_timeout = escalation_timeout_seconds(cfg)
    else:
        high_timeout = float(timeout_seconds)
    timed_out_at = []
    for index in rerun:
        started = time.perf_counter()
        try:
            clfs[index] = classify(
                cfg, posting, run_index=index, rule=rule, complete_fn=complete_fn,
                effort_override="high", skip_pace=True, timeout_seconds=high_timeout,
            )
            record["latency_s"] += clfs[index].latency_s or (time.perf_counter() - started)
        except Exception as exc:
            elapsed = time.perf_counter() - started
            record["latency_s"] += elapsed
            if not _timed_out(exc):
                raise
            record["timed_out"] = True
            timed_out_at.append(index)
    if timed_out_at:
        from evals.fewshot import fallback_examples
        examples = fallback_examples()
        record["fallback_ids"] = [ex["id"] for ex in examples]
        slot = timed_out_at[0]
        started = time.perf_counter()
        try:
            fallback = classify(
                cfg, posting, run_index=slot, rule=rule, complete_fn=complete_fn,
                effort_override="low", skip_pace=True, examples=examples,
            )
        except Exception as exc:
            record["latency_s"] += time.perf_counter() - started
            if not _timed_out(exc):
                raise
        else:
            record["latency_s"] += fallback.latency_s or (time.perf_counter() - started)
            record["fallback_used"] = True
            clfs[slot] = fallback
    record["latency_s"] = round(record["latency_s"], 3)
    record["resolved"] = not runs_disagree(clfs)
    logger.info(
        "escalation fired indexes=%s latency_s=%.3f resolved=%s timed_out=%s fallback=%s",
        record["indexes"], record["latency_s"], record["resolved"],
        record["timed_out"], record["fallback_used"],
    )
    return clfs, rerun, record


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
