"""Thin LiteLLM wrapper that reads credentials from config.yaml only (no environment variables)."""
import json
import os
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "config.yaml")
PLACEHOLDER_MARKERS = ("YOUR_", "/absolute/path/")


def _is_set(v) -> bool:
    return bool(v) and not any(m in str(v) for m in PLACEHOLDER_MARKERS)


def load_config():
    if not os.path.exists(CONFIG):
        return None
    return yaml.safe_load(open(CONFIG)) or {}


def llm_available() -> bool:
    cfg = load_config()
    if not cfg:
        return False
    model = cfg.get("llm", {}).get("model", "")
    if model.startswith("vertex_ai/"):
        v = cfg.get("vertex", {})
        return _is_set(v.get("api_key")) or (_is_set(v.get("project")) and _is_set(v.get("credentials_file")))
    return _is_set(cfg.get("gemini", {}).get("api_key"))


def complete(prompt: str, system: str = "") -> str:
    import litellm

    cfg = load_config()
    if not llm_available():
        raise RuntimeError("No Gemini credentials in config.yaml (see config.yaml.example).")
    llm = cfg.get("llm", {})
    model = llm.get("model", "gemini/gemini-3.8-flash")
    # Newer Gemini models reject `temperature`; drop_params removes it instead of failing.
    kwargs = {"model": model, "temperature": llm.get("temperature", 0), "drop_params": True,
              "num_retries": llm.get("num_retries", 6)}
    if model.startswith("vertex_ai/"):
        v = cfg["vertex"]
        if _is_set(v.get("credentials_file")):
            kwargs.update(vertex_project=v["project"], vertex_location=v.get("location", "us-central1"),
                          vertex_credentials=json.dumps(json.load(open(v["credentials_file"]))))
        else:
            kwargs["api_key"] = v["api_key"]
    else:
        kwargs["api_key"] = cfg["gemini"]["api_key"]
    kwargs["num_retries"] = 0
    kwargs["timeout"] = llm.get("timeout", 120)
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    # Free-tier keys allow about 5 requests per minute; pace calls and back off on 429 / 503.
    gap = llm.get("min_seconds_between_calls", 0)
    global _last_call
    models = [model] + list(llm.get("fallback_models", []))
    retries = llm.get("num_retries", 6)
    for attempt in range(retries + 1):
        kwargs["model"] = models[attempt % len(models)]
        wait = _last_call + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
        try:
            resp = litellm.completion(messages=msgs, **kwargs)
            global last_model_used
            last_model_used = kwargs["model"]
            return resp.choices[0].message.content or ""
        except (litellm.RateLimitError, litellm.ServiceUnavailableError, litellm.InternalServerError,
                litellm.Timeout, litellm.APIConnectionError) as e:
            print(f"  [llm retry {attempt + 1}/{retries} on {kwargs['model']}: {type(e).__name__}]", flush=True)
            if attempt == retries:
                raise
            time.sleep(10 * (attempt + 1))
    return ""


last_model_used = None


_last_call = 0.0
