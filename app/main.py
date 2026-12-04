"""Phase 1 smoke app (D-038). Grows into the real app in later phases.

GET /health proves the deploy path: the baked-in DB opens read-only, the config file loads, and
(on Cloud Run) one Vertex chat call and one embedding call succeeded. No config value is returned.
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException

from app import smoke
from app.config import ROOT, config_source_label, load_config
from app.data.db import ReadOnlyDB
from app.schemas.card import Card, UnknownCardFixture, load_card_fixture


def read_db_version(path):
    """data/DB_VERSION has 'object: <name>' and 'sha256: <hex>' lines."""
    out = {}
    p = Path(path)
    if p.is_file():
        for line in p.read_text().splitlines():
            if ":" in line and not line.lstrip().startswith("#"):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out


STATE = {}


@asynccontextmanager
async def lifespan(app):
    cfg, src = load_config()
    data = cfg.get("data") or {}
    STATE["config_source"] = config_source_label(src)
    STATE["db"] = ReadOnlyDB(ROOT / data.get("db_path", "data/lca.db"), max_rows=data.get("max_rows", 1000))
    STATE["db_version"] = read_db_version(ROOT / data.get("db_version_path", "data/DB_VERSION")).get("object")
    STATE["lca_rows"] = STATE["db"].one("SELECT COUNT(*) FROM lca")[0]
    # Before yield, while startup still has CPU. A background thread freezes once Cloud Run
    # throttles CPU outside requests (D-066). /health only reads the cached result.
    if (cfg.get("smoke") or {}).get("llm_check_on_startup"):
        smoke.run_at_startup(cfg)
    yield


app = FastAPI(title="Can I Even Apply?", lifespan=lifespan)


@app.get("/")
def index():
    return {"app": "Can I Even Apply?", "status": "smoke test build", "health": "/health"}


@app.get("/fixtures/cards/{name}", response_model=Card)
def card_fixture(name: str):
    """One example card for the UI. No model call and no database read."""
    try:
        return load_card_fixture(name)
    except UnknownCardFixture:
        raise HTTPException(status_code=404, detail="No card fixture with that name.") from None


@app.get("/health")
def health():
    meta = STATE["db"].meta()
    llm = smoke.state()
    return {
        "ok": True,
        "lca_rows": STATE["lca_rows"],
        "db_version": STATE["db_version"],
        "db_years": meta.get("years"),
        "config_loaded": True,
        "config_source": STATE["config_source"],
        "llm_check": {
            "status": llm.get("status"),
            "route": llm.get("route"),
            "chat_ok": (llm.get("chat") or {}).get("ok"),
            "chat_latency_ms": (llm.get("chat") or {}).get("latency_ms"),
            "chat_error": (llm.get("chat") or {}).get("error"),
            "embedding_ok": (llm.get("embedding") or {}).get("ok"),
            "embedding_dimensions": (llm.get("embedding") or {}).get("dimensions"),
            "embedding_error": (llm.get("embedding") or {}).get("error"),
        },
    }
