"""Smoke checks for the deploy path (D-038, D-043): one tiny chat call and one embedding call.

Run once during startup, before the app serves, and cached (D-046, D-066). /health only reads the
cache and never calls a paid API. Cloud Run gives CPU during startup and throttles it afterward, so
a background thread would freeze after the first response and leave llm_check at "running".
Only booleans, latency, and an error class name are exposed; never a config value or a key.
"""
import threading
import time

from app.llm import model_name, route_kwargs

# Each smoke call. Short on purpose: startup waits for both, and a hung call must not block boot.
SMOKE_TIMEOUT_SECONDS = 15

_state = {"status": "not_started"}
_lock = threading.Lock()


def _timed(fn):
    t = time.time()
    try:
        extra = fn() or {}
        return {"ok": True, "latency_ms": int((time.time() - t) * 1000), **extra}
    except Exception as e:  # report, never crash the app
        return {"ok": False, "latency_ms": int((time.time() - t) * 1000), "error": type(e).__name__}


def run_llm_checks(cfg, timeout=SMOKE_TIMEOUT_SECONDS):
    import litellm

    kw = route_kwargs(cfg)

    def chat():
        resp = litellm.completion(model=model_name(cfg, "chat"), timeout=timeout, reasoning_effort="low",
                                  messages=[{"role": "user", "content": "Reply with the word OK."}], **kw)
        text = (resp.choices[0].message.content or "").strip()
        return {"replied_ok": "ok" in text.lower()}

    def embed():
        resp = litellm.embedding(model=model_name(cfg, "embedding"), input=["OPT STEM extension"],
                                 timeout=timeout, **kw)
        return {"dimensions": len(resp.data[0]["embedding"])}

    return {"route": (cfg.get("llm") or {}).get("route"), "chat": _timed(chat), "embedding": _timed(embed)}


def run_at_startup(cfg):
    """Both smoke calls, inline, before the app accepts traffic. Never raises."""
    with _lock:
        if _state.get("status") not in (None, "not_started"):
            return
        _state["status"] = "running"
    try:
        result = run_llm_checks(cfg, timeout=SMOKE_TIMEOUT_SECONDS)
    except Exception as e:
        with _lock:
            _state.clear()
            _state.update({"status": "failed", "error": type(e).__name__})
        return
    with _lock:
        _state.clear()
        _state.update({"status": "done", **result})


def reset_state():
    """Test helper. Production starts from not_started once per process."""
    with _lock:
        _state.clear()
        _state["status"] = "not_started"


def state():
    with _lock:
        return dict(_state)
