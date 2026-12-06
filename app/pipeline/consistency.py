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


def _live(clfs: list[Classification]) -> list[Classification]:
    """Runs that returned. A timed-out run is not a category."""
    return [clf for clf in clfs if not clf.timed_out]


def runs_disagree(clfs: list[Classification]) -> bool:
    """True when the returned effective categories are not the same, including a parse failure.

    A timed-out run is left out. One returned run is not a disagreement. The caller
    treats every run timing out as its own error, before this check.
    """
    live = _live(clfs)
    if not any(clf.timed_out for clf in clfs) and len(clfs) != N_RUNS:
        return True
    if not live:
        return True
    cats = [effective_category(c) for c in live]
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
    """Runs that do not share the majority effective category. All of them on a tie.

    Timed-out runs are not sent through the high-effort rerun. They already had one retry.
    """
    if not runs_disagree(clfs):
        return []
    live = [(i, clf) for i, clf in enumerate(clfs) if not clf.timed_out]
    cats = [effective_category(clf) for _, clf in live]
    ranked = Counter(cats).most_common()
    if len(ranked) > 1 and ranked[0][1] > ranked[1][1] and ranked[0][0] != "":
        majority = ranked[0][0]
        return [i for i, clf in live if effective_category(clf) != majority]
    return [i for i, _clf in live]


# POST /check never waits longer than this on the high-effort rerun.
APP_ESCALATION_TIMEOUT_MAX = 40.0
# One low-effort classifier call. A retry uses another 20 seconds. Three runs share the wait.
CLASSIFIER_CALL_TIMEOUT = 20.0
# Wall clock for the classifier section of POST /check, including the one retry and a short rerun.
CHECK_CLASSIFIER_BUDGET = 55.0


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


def fanout_with_escalation(cfg, posting: str, rule=None, complete_fn=None, timeout_seconds=None,
                           low_timeout=None):
    """Low effort first. Rerun only the disagreeing runs at high effort.

    timeout_seconds overrides the eval timeout for this call. POST /check passes the
    app timeout. None keeps llm.eval_escalation_timeout_seconds.
    low_timeout is the per-call limit for the three low-effort runs. POST /check passes
    20 seconds. None keeps llm.timeout_seconds.

    Returns the three classifications, the rerun indexes, and an escalation record:
    whether it fired, its latency, and whether the disagreement resolved.
    """
    origin = time.perf_counter()
    clfs = fanout(
        cfg, posting, rule, complete_fn, effort_override="low", call_timeout=low_timeout,
    )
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
    def remaining_s():
        return CHECK_CLASSIFIER_BUDGET - (time.perf_counter() - origin)

    if low_timeout is not None:
        remaining = remaining_s()
        if remaining < 8:
            record["latency_s"] = round(record["latency_s"], 3)
            record["resolved"] = not runs_disagree(clfs)
            return clfs, [], record
        high_timeout = min(high_timeout, remaining)
    timed_out_at = []
    for index in rerun:
        this_timeout = high_timeout
        if low_timeout is not None:
            remaining = remaining_s()
            if remaining < 8:
                break
            this_timeout = min(high_timeout, remaining)
        started = time.perf_counter()
        try:
            clfs[index] = classify(
                cfg, posting, run_index=index, rule=rule, complete_fn=complete_fn,
                effort_override="high", skip_pace=True, timeout_seconds=this_timeout,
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
        fallback_timeout = low_timeout
        skip_fallback = False
        if low_timeout is not None:
            remaining = remaining_s()
            if remaining < 8:
                skip_fallback = True
            else:
                fallback_timeout = min(float(low_timeout), remaining)
        if not skip_fallback:
            started = time.perf_counter()
            try:
                fallback = classify(
                    cfg, posting, run_index=slot, rule=rule, complete_fn=complete_fn,
                    effort_override="low", skip_pace=True, examples=examples,
                    timeout_seconds=fallback_timeout,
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


def _timed_out_run(index: int, elapsed: float) -> Classification:
    return Classification(
        category="silent",
        evidence_source="none",
        parse_error=True,
        quote_in_posting=False,
        run_index=index,
        latency_s=elapsed,
        timed_out=True,
    )


def _one_classifier(cfg, posting, index, rule, complete_fn, effort_override, call_timeout, examples):
    kwargs = {}
    if call_timeout is not None:
        kwargs["timeout_seconds"] = call_timeout
    if examples is not None:
        kwargs["examples"] = examples
    return classify(
        cfg, posting, run_index=index, rule=rule, complete_fn=complete_fn,
        effort_override=effort_override, skip_pace=True, **kwargs,
    )


def _classify_or_retry(cfg, posting, index, rule, complete_fn, effort_override, call_timeout):
    """One call. On a timeout, one more call with a different few-shot subset."""
    started = time.perf_counter()
    try:
        return _one_classifier(
            cfg, posting, index, rule, complete_fn, effort_override, call_timeout, None,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - started
        if not _timed_out(exc):
            raise
        logger.warning("classifier timeout run_index=%s elapsed_s=%.3f", index, elapsed)
    from evals.fewshot import fallback_examples
    started = time.perf_counter()
    try:
        return _one_classifier(
            cfg, posting, index, rule, complete_fn, effort_override, call_timeout,
            fallback_examples(),
        )
    except Exception as exc:
        elapsed = time.perf_counter() - started
        if not _timed_out(exc):
            raise
        logger.warning("classifier timeout run_index=%s elapsed_s=%.3f", index, elapsed)
        return _timed_out_run(index, elapsed)


def fanout(cfg, posting: str, rule=None, complete_fn=None, effort_override: str | None = None,
           call_timeout=None):
    """Run indexes 0, 1, and 2 in parallel. Returns the three classifications in that order.

    call_timeout is the per-call limit. POST /check passes 20 seconds. A timed-out call
    is retried once with a different few-shot subset. A second timeout stays on that run
    as timed_out and does not raise.
    """

    def one(index: int):
        if call_timeout is None:
            return classify(
                cfg, posting, run_index=index, rule=rule, complete_fn=complete_fn,
                effort_override=effort_override, skip_pace=True,
            )
        return _classify_or_retry(
            cfg, posting, index, rule, complete_fn, effort_override, call_timeout,
        )

    async def _go():
        return await asyncio.gather(*[asyncio.to_thread(one, i) for i in range(N_RUNS)])

    return list(asyncio.run(_go()))
