"""Score the /ask router on a fixed set of questions.

  python -m evals.run_ask_router

Keyword hits do not call the model. Every other question makes one structured-output
call. The report is accuracy per route. Questions and predictions are written under
evals/runs/ask-router/. The config key is never written.
"""
import json
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app.config import load_config
from app.llm import model_name
from app.pipeline.ask_route import choose_route

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "evals" / "datasets" / "ask_router.json"
OUT_DIR = ROOT / "evals" / "runs" / "ask-router"


def _safe_error(exc: BaseException) -> str:
    text = f"{type(exc).__name__}: {exc}"
    text = re.sub(r"AIza[0-9A-Za-z_\-]+", "[redacted]", text)
    text = re.sub(r"AQ\.[0-9A-Za-z_\-]+", "[redacted]", text)
    text = re.sub(r"(api[_ ]?key['\"]?\s*[:=]\s*)\S+", r"\1[redacted]", text, flags=re.I)
    return text[:300]


def _retryable(exc: BaseException) -> bool:
    text = f"{type(exc).__name__} {exc}".lower()
    return any(token in text for token in ("429", "rate limit", "resource exhausted", "503", "unavailable", "timeout"))


def _one(cfg, question: str) -> dict:
    last = None
    for attempt in range(4):
        try:
            decision = choose_route(question, cfg=cfg)
            return decision
        except Exception as exc:  # one routing call, retried only on rate limits
            last = exc
            if attempt < 3 and _retryable(exc):
                time.sleep(2 ** attempt)
                continue
            break
    return {"route": None, "method": "error", "usage": {}, "error": _safe_error(last)}


def main():
    cfg, source = load_config()
    rows = json.loads(QUESTIONS.read_text())
    counts = defaultdict(lambda: {"n": 0, "correct": 0})
    methods = defaultdict(int)
    results = []
    for row in rows:
        started = time.perf_counter()
        decision = _one(cfg, row["question"])
        elapsed = round(time.perf_counter() - started, 3)
        predicted = decision.get("route")
        ok = predicted == row["route"]
        bucket = counts[row["route"]]
        bucket["n"] += 1
        bucket["correct"] += int(ok)
        methods[decision.get("method") or "error"] += 1
        results.append({
            "id": row["id"],
            "gold": row["route"],
            "predicted": predicted,
            "method": decision.get("method"),
            "ok": ok,
            "seconds": elapsed,
            "error": decision.get("error"),
        })
        mark = "ok" if ok else "MISS"
        print(f"{row['id']} {mark} gold={row['route']} predicted={predicted} method={decision.get('method')} {elapsed:.2f}s")
    summary = {
        "ran_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "config_source": source.name,
        "router_model": model_name(cfg, "router"),
        "n": len(rows),
        "correct": sum(item["ok"] for item in results),
        "by_route": {
            route: {
                "n": bucket["n"],
                "correct": bucket["correct"],
                "accuracy": round(bucket["correct"] / bucket["n"], 3) if bucket["n"] else None,
            }
            for route, bucket in counts.items()
        },
        "methods": dict(methods),
        "results": results,
    }
    summary["accuracy"] = round(summary["correct"] / summary["n"], 3) if summary["n"] else None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"accuracy": summary["accuracy"], "by_route": summary["by_route"], "methods": summary["methods"]}, indent=2))


if __name__ == "__main__":
    main()
