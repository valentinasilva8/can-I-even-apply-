"""LiteLLM calls from config.yaml. No environment variables.

Routes (D-044):
  gemini     dev and evals, Gemini API key from the local config.yaml
  vertex_ai  production, Vertex global endpoint, Cloud Run service account through ADC, no key

Cost uses the price table in config, not LiteLLM's cost map (D-014).
"""
import time

from app.config import ConfigError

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


# Stop before a single call whose price-table estimate is over this amount.
BUDGET_USD = 5.0


class BudgetExceeded(RuntimeError):
    """The next LLM call would cost more than BUDGET_USD. Do not send it."""


def projected_cost_usd(cfg, model: str, input_tokens: int, output_tokens: int = 0):
    """USD from the config price table for a call that has not been sent yet."""
    return cost_usd(cfg, model, {"input_tokens": input_tokens, "output_tokens": output_tokens})


def require_budget(cfg, model: str, input_tokens: int, output_tokens: int = 0, label: str = "LLM call"):
    """Raise BudgetExceeded before the call when the estimate is over BUDGET_USD."""
    usd = projected_cost_usd(cfg, model, input_tokens, output_tokens)
    if usd is None:
        raise ConfigError(f"no price for {model_id(model)} in the config price table")
    if usd > BUDGET_USD:
        raise BudgetExceeded(
            f"{label} estimated ${usd:.2f} ({input_tokens} input tokens, {output_tokens} output tokens), "
            f"over the ${BUDGET_USD:.0f} stop"
        )
    return usd


def estimate_tokens(text: str) -> int:
    """Rough input size used only to decide whether a call is over the stop. Not a bill."""
    return max(1, len(text or "") // 4)


def complete(cfg, step, messages, reasoning_effort=None, response_schema=None, schema_name="classification"):
    """One chat call. Returns text, token counts, cost, and latency. Does not retry.

    The classifier retries once on its own when the JSON does not match the schema.
    """
    import litellm

    _pace(cfg)
    llm, _route = _llm(cfg)
    model = model_name(cfg, step)
    kwargs = {
        "model": model,
        "messages": messages,
        "timeout": llm.get("timeout_seconds", 60),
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
    started = time.time()
    resp = litellm.completion(**kwargs)
    message = resp.choices[0].message
    counts = usage_counts(getattr(resp, "usage", None))
    return {
        "text": message.content or "",
        "reasoning_content": getattr(message, "reasoning_content", None) or "",
        "model": model,
        "latency_s": time.time() - started,
        "cost_usd": cost_usd(cfg, model, counts),
        **counts,
    }


def _embedding_counts(usage) -> dict:
    counts = usage_counts(usage)
    if counts["input_tokens"]:
        return counts
    if usage is None:
        return counts
    total = usage.get("total_tokens") if isinstance(usage, dict) else getattr(usage, "total_tokens", 0)
    counts["input_tokens"] = int(total or 0)
    return counts


def embed_texts(cfg, texts, step="embedding"):
    """Embed a list of strings. Same route and model settings as the route check (D-056).

    Returns vectors in input order, plus token counts and cost from the price table.
    """
    import litellm

    texts = list(texts)
    model = model_name(cfg, step)
    if not texts:
        return {"vectors": [], "model": model, "latency_s": 0.0, "cost_usd": 0.0,
                "input_tokens": 0, "output_tokens": 0}
    _pace(cfg)
    llm, _route = _llm(cfg)
    started = time.time()
    resp = litellm.embedding(
        model=model,
        input=texts,
        timeout=llm.get("timeout_seconds", 60),
        **route_kwargs(cfg),
    )
    rows = list(resp.data or [])

    def index_of(row, fallback):
        if isinstance(row, dict):
            return int(row.get("index", fallback))
        return int(getattr(row, "index", fallback))

    def vector_of(row):
        if isinstance(row, dict):
            return list(row["embedding"])
        return list(row.embedding)

    ordered = sorted(enumerate(rows), key=lambda pair: index_of(pair[1], pair[0]))
    vectors = [vector_of(row) for _, row in ordered]
    if len(vectors) != len(texts):
        raise RuntimeError(f"embedding API returned {len(vectors)} vectors for {len(texts)} inputs")
    counts = _embedding_counts(getattr(resp, "usage", None))
    return {
        "vectors": vectors,
        "model": model,
        "latency_s": time.time() - started,
        "cost_usd": cost_usd(cfg, model, counts),
        **counts,
    }
