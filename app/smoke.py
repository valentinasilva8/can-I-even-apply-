"""Smoke checks for the deploy path (D-038, D-043): one tiny chat call and one embedding call.

Run once in a background thread at startup and cached, so /healthz never triggers paid calls (D-046).
Only booleans, latency, and an error class name are exposed; never a config value or a key.
"""
import threading
import time

from app.llm import model_name, route_kwargs

_state = {"status": "not_started"}
_lock = threading.Lock()


def _timed(fn):
    t = time.time()
    try:
        extra = fn() or {}
        return {"ok": True, "latency_ms": int((time.time() - t) * 1000), **extra}
    except Exception as e:  # report, never crash the app
        return {"ok": False, "latency_ms": int((time.time() - t) * 1000), "error": type(e).__name__}


def run_llm_checks(cfg):
    import litellm

    kw = route_kwargs(cfg)
    timeout = (cfg.get("llm") or {}).get("timeout_seconds", 60)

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


def start_background(cfg):
    with _lock:
        if _state["status"] != "not_started":
            return
        _state["status"] = "running"

    def work():
        try:
            result = run_llm_checks(cfg)
            _state.update({"status": "done", **result})
        except Exception as e:
            _state.update({"status": "failed", "error": type(e).__name__})

    threading.Thread(target=work, daemon=True).start()


def state():
    return dict(_state)
