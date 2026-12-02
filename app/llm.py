"""LiteLLM call settings built from config. Phase 1 needs only the route logic and the smoke checks;
structured output, reasoning effort, usage, and cost come in Phase 2.

Routes (D-044):
  gemini     dev and evals, Gemini API key from the local config.yaml
  vertex_ai  production, Vertex global endpoint, Cloud Run service account through ADC, no key
"""
from app.config import ConfigError

ROUTES = {"gemini", "vertex_ai"}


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
