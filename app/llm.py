"""LiteLLM calls from config.yaml. No environment variables.

Routes (D-044):
  gemini     dev and evals, Gemini API key from the local config.yaml
  vertex_ai  production, Vertex global endpoint, Cloud Run service account through ADC, no key

Cost uses the price table in config, not LiteLLM's cost map (D-014).
"""
import json
import logging
import time

from app.config import ConfigError

logger = logging.getLogger(__name__)

# One pipeline call, or a batch of them, must stay under this estimate or we do not call the model.
CALL_BUDGET_USD = 5.0
ASK_CALL_TIMEOUT = 20.0
# Rules explainer and the SQL answer summary. Low effort, 30 seconds per call,
# one retry, and both attempts together stay inside the 58 second check deadline.
LOW_CALL_TIMEOUT = 30.0
LOW_CALL_DEADLINE_S = 58.0
MODEL_UNAVAILABLE = "The model did not respond. Try again."


class ModelNoResponse(Exception):
    """Every attempt timed out. POST /check and POST /ask return this as HTTP 503."""

    def __init__(self):
        super().__init__(MODEL_UNAVAILABLE)

ROUTES = {"gemini", "vertex_ai"}
_last_call = 0.0


def _llm(cfg):
    llm = cfg.get("llm") or {}
    route = llm.get("route")
    if route not in ROUTES:
        raise ConfigError(f"llm.route must be one of {sorted(ROUTES)}")
    return llm, route


def route_kwargs(cfg):
    """Auth and endpoint arguments for litellm.completion / litellm.embedding."""
    llm, route = _llm(cfg)
    if route == "vertex_ai":
        return {"vertex_project": llm["vertex_project"], "vertex_location": llm.get("vertex_location", "global")}
    key = (cfg.get("gemini") or {}).get("api_key")
    if not key or str(key).startswith("YOUR_"):
        raise ConfigError("llm.route is gemini but gemini.api_key is not set in config.yaml")
    return {"api_key": key}


def model_name(cfg, step):
    """LiteLLM model string for a pipeline step, for example ('chat' -> 'vertex_ai/gemini-3.8-flash')."""
    llm, route = _llm(cfg)
    models = llm.get("models") or {}
    if step not in models:
        raise ConfigError(f"llm.models.{step} is not set")
    return f"{route}/{models[step]}"


def model_id(model: str) -> str:
    """'gemini/gemini-3.8-flash' -> 'gemini-3.8-flash'."""
    return (model or "").split("/")[-1]


def usage_counts(usage) -> dict:
    def get(name):
        if usage is None:
            return 0
        if isinstance(usage, dict):
            return int(usage.get(name) or 0)
        return int(getattr(usage, name, 0) or 0)
    return {"input_tokens": get("prompt_tokens"), "output_tokens": get("completion_tokens")}


def cost_usd(cfg, model: str, usage: dict):
    """USD from the config price table. None if that model has no price."""
    prices = (cfg.get("prices") or {}).get(model_id(model))
    if not prices:
        return None
    inp = (usage.get("input_tokens") or 0) / 1_000_000 * float(prices["input"])
    out = (usage.get("output_tokens") or 0) / 1_000_000 * float(prices["output"])
    return inp + out


def _pace(cfg):
    global _last_call
    gap = float(((cfg.get("llm") or {}).get("min_seconds_between_calls"))
                or ((cfg.get("eval") or {}).get("min_seconds_between_calls"))
                or 0)
    wait = _last_call + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_call = time.time()


class CostLimit(RuntimeError):
    """The priced estimate is above the budget, or the model has no price, so no call is made."""


def estimate_cost(cfg, step, input_tokens, output_tokens):
    """USD for a hypothetical call. None when the price table has no row for that model."""
    return cost_usd(cfg, model_name(cfg, step),
                    {"input_tokens": input_tokens, "output_tokens": output_tokens})


def ensure_budget(cfg, step, n_calls, input_tokens, output_tokens, budget=CALL_BUDGET_USD):
    """Raise CostLimit before any call whose estimate is missing or over the budget."""
    each = estimate_cost(cfg, step, input_tokens, output_tokens)
    if each is None:
        raise CostLimit(f"no price for {step}; not calling the model")
    total = each * n_calls
    if total > budget:
        raise CostLimit(f"estimated ${total:.2f} for {n_calls} {step} call(s) is over ${budget:.2f}")
    return total


def _tool_calls(message):
    raw = getattr(message, "tool_calls", None) or []
    out = []
    for tc in raw:
        fn = getattr(tc, "function", None)
        if fn is None and isinstance(tc, dict):
            fn = tc.get("function")
        if fn is None:
            continue
        if isinstance(fn, dict):
            name, args = fn.get("name"), fn.get("arguments")
        else:
            name, args = getattr(fn, "name", None), getattr(fn, "arguments", None)
        if isinstance(args, str):
            try:
                args = json.loads(args or "{}")
            except json.JSONDecodeError:
                args = {}
        if not isinstance(args, dict):
            args = {}
        if name:
            out.append({"name": name, "arguments": args})
    return out


def complete(cfg, step, messages, reasoning_effort=None, response_schema=None, *,
             schema_name="classification", tools=None, tool_choice=None, skip_pace=False,
             timeout_seconds=None):
    """One chat call. Returns text, token counts, cost, and latency. Does not retry.

    The classifier retries once on its own when the JSON does not match the schema.
    skip_pace is for a parallel fan-out that already waited once for the whole group.
    timeout_seconds overrides llm.timeout_seconds for this call. The eval high-effort
    rerun passes llm.eval_escalation_timeout_seconds. POST /check passes the app
    timeout, which is never longer than 40 seconds.
    """
    import litellm

    if not skip_pace:
        _pace(cfg)
    llm, _route = _llm(cfg)
    model = model_name(cfg, step)
    if timeout_seconds is None:
        timeout_seconds = llm.get("timeout_seconds", 60)
    kwargs = {
        "model": model,
        "messages": messages,
        "timeout": timeout_seconds,
        "drop_params": True,
        "num_retries": 0,
        **route_kwargs(cfg),
    }
    if reasoning_effort:
        kwargs["reasoning_effort"] = reasoning_effort
    if response_schema is not None:
        kwargs["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "schema": response_schema, "strict": True},
        }
    if tools:
        kwargs["tools"] = tools
        if tool_choice is not None:
            kwargs["tool_choice"] = tool_choice
    started = time.time()
    resp = litellm.completion(**kwargs)
    message = resp.choices[0].message
    counts = usage_counts(getattr(resp, "usage", None))
    return {
        "text": message.content or "",
        "tool_calls": _tool_calls(message),
        "reasoning_content": getattr(message, "reasoning_content", None) or "",
        "model": model,
        "latency_s": time.time() - started,
        "cost_usd": cost_usd(cfg, model, counts),
        **counts,
    }


def _call_timed_out(exc: BaseException) -> bool:
    if isinstance(exc, TimeoutError):
        return True
    if "timeout" in type(exc).__name__.lower():
        return True
    text = str(exc).lower()
    return "timed out" in text or "deadline exceeded" in text


def _retry_timeout(step, run_index, fn):
    """Call fn twice at most. A second timeout becomes ModelNoResponse."""
    for attempt in (1, 2):
        started = time.perf_counter()
        try:
            return fn()
        except Exception as exc:
            elapsed = time.perf_counter() - started
            if not _call_timed_out(exc):
                raise
            logger.warning(
                "model timeout run_index=%s step=%s elapsed_s=%.3f",
                run_index, step, elapsed,
            )
            if attempt == 2:
                raise ModelNoResponse() from exc
    raise ModelNoResponse()


def resilient_complete(cfg, step, messages, reasoning_effort=None, response_schema=None, *,
                       schema_name="classification", tools=None, tool_choice=None, skip_pace=False,
                       run_index="-"):
    """One /ask chat call with a 20 second limit and one retry."""

    def once():
        return complete(
            cfg, step, messages, reasoning_effort=reasoning_effort,
            response_schema=response_schema, schema_name=schema_name,
            tools=tools, tool_choice=tool_choice, skip_pace=skip_pace,
            timeout_seconds=ASK_CALL_TIMEOUT,
        )

    return _retry_timeout(step, run_index, once)


def low_effort_within(cfg, step, messages, response_schema=None, *,
                      schema_name="guidance", per_call=LOW_CALL_TIMEOUT,
                      deadline_s=LOW_CALL_DEADLINE_S, tools=None, tool_choice=None):
    """One low-effort call, then one retry. The pair stays inside deadline_s.

    Each attempt waits at most per_call seconds, and never longer than the time
    still left in the deadline. A second timeout becomes ModelNoResponse.
    """
    origin = time.perf_counter()

    def once():
        left = deadline_s - (time.perf_counter() - origin)
        if left < 1:
            raise TimeoutError("deadline")
        return complete(
            cfg, step, messages, reasoning_effort="low",
            response_schema=response_schema, schema_name=schema_name,
            tools=tools, tool_choice=tool_choice,
            timeout_seconds=min(float(per_call), left),
        )

    return _retry_timeout(step, "-", once)


def resilient_embed(cfg, texts, step="embedding", run_index="-"):
    """One /ask embedding call with a 20 second limit and one retry."""

    def once():
        return embed_texts(cfg, texts, step=step, timeout_seconds=ASK_CALL_TIMEOUT)

    return _retry_timeout(step, run_index, once)


def estimate_tokens(text: str) -> int:
    """Rough input size used only to decide whether a call is over the stop. Not a bill."""
    return max(1, len(text or "") // 4)


def _embedding_counts(usage) -> dict:
    counts = usage_counts(usage)
    if counts["input_tokens"]:
        return counts
    if usage is None:
        return counts
    total = usage.get("total_tokens") if isinstance(usage, dict) else getattr(usage, "total_tokens", 0)
    counts["input_tokens"] = int(total or 0)
    return counts


def _vectors_in_order(rows):
    def index_of(row, fallback):
        if isinstance(row, dict):
            return int(row.get("index", fallback))
        return int(getattr(row, "index", fallback))

    def vector_of(row):
        if isinstance(row, dict):
            return list(row["embedding"])
        return list(row.embedding)

    ordered = sorted(enumerate(rows), key=lambda pair: index_of(pair[1], pair[0]))
    return [vector_of(row) for _, row in ordered]


def embed_texts(cfg, texts, step="embedding", timeout_seconds=None):
    """Embed a list of strings. Same route, price table, and budget check as a chat call.

    Production uses the vertex_ai route (D-044). That route returns one vector per request
    even when several inputs are sent, so each input is its own request. The gemini route
    still sends the list in one request. Cost comes from the config price table.
    The call is not sent when the estimate is missing or over the budget.
    """
    import litellm

    texts = list(texts)
    model = model_name(cfg, step)
    if not texts:
        return {"vectors": [], "model": model, "latency_s": 0.0, "cost_usd": 0.0,
                "input_tokens": 0, "output_tokens": 0}
    ensure_budget(cfg, step, 1, sum(estimate_tokens(text) for text in texts), 0)
    llm, route = _llm(cfg)
    started = time.time()
    if timeout_seconds is None:
        timeout_seconds = llm.get("timeout_seconds", 60)
    if route == "vertex_ai":
        vectors = []
        counts = {"input_tokens": 0, "output_tokens": 0}
        for text in texts:
            _pace(cfg)
            resp = litellm.embedding(
                model=model,
                input=[text],
                timeout=timeout_seconds,
                **route_kwargs(cfg),
            )
            got = _vectors_in_order(list(resp.data or []))
            if len(got) != 1:
                raise RuntimeError(f"embedding API returned {len(got)} vectors for 1 inputs")
            vectors.append(got[0])
            one = _embedding_counts(getattr(resp, "usage", None))
            counts["input_tokens"] += one["input_tokens"]
            counts["output_tokens"] += one["output_tokens"]
    else:
        _pace(cfg)
        resp = litellm.embedding(
            model=model,
            input=texts,
            timeout=timeout_seconds,
            **route_kwargs(cfg),
        )
        vectors = _vectors_in_order(list(resp.data or []))
        counts = _embedding_counts(getattr(resp, "usage", None))
    if len(vectors) != len(texts):
        raise RuntimeError(f"embedding API returned {len(vectors)} vectors for {len(texts)} inputs")
    return {
        "vectors": vectors,
        "model": model,
        "latency_s": time.time() - started,
        "cost_usd": cost_usd(cfg, model, counts),
        **counts,
    }
