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


def complete(cfg, step, messages, reasoning_effort=None, response_schema=None, skip_pace=False):
    """One chat call. Returns text, token counts, cost, and latency. Does not retry.

    The classifier retries once on its own when the JSON does not match the schema.
    skip_pace is for a parallel fan-out that already waited once for the whole group.
    """
    import litellm

    if not skip_pace:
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
            "json_schema": {"name": "classification", "schema": response_schema, "strict": True},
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
