"""Phase 1 smoke app (D-038). Grows into the real app in later phases.

GET /health proves the deploy path: the baked-in DB opens read-only, the config file loads, and
the corpus file matches the query route. It does not call a model. No config value is returned.
POST /check runs one posting through the card pipeline (D-104).
"""
import json
import os
import queue
import re
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app import smoke
from app.ask_budget import ASK, CHECK, UNPRICED_MESSAGE
from app.config import ROOT, config_source_label, load_config
from app.gallery import gallery_view
from app.data.baselines import build_baselines
from app.data.compare import answer_comparison
from app.data.db import ReadOnlyDB
from app.data.matcher import Matcher
from app.data.text2sql import ESTIMATE_INPUT_TOKENS, ESTIMATE_OUTPUT_TOKENS, answer_market, answer_question
from app.llm import MODEL_UNAVAILABLE, CostLimit, ModelNoResponse, estimate_cost
from app.pipeline.ask_route import RouteError, choose_route, keyword_route, log_route, out_of_scope_result
from app.rag.ask_rules import answer_rules
from app.rag.retrieve import (
    EMBEDDING_FILES,
    assert_corpus_matches_route,
    corpus_directory,
    get_index,
    stamped_route,
)
from app.pipeline.check import CheckFailed, check_posting, estimate_check_usd
from app.pipeline.orchestrator import run_history
from app.schemas.card import Card, UnknownCardFixture, load_card_fixture

FIXTURE_ROUTE = "/fixtures/cards/{name}"

# Saved postings for the "Try one" links. The names are the kinds of posting, not file paths.
SAMPLES = {
    "silent": ("clearwater_product_management_intern.txt", "CPT"),
    "closed": ("sdl_ml_llm_intern.txt", "CPT"),
    "welcoming": ("bridgelegal_product_manager.txt", "OPT"),
    "risk": ("grainger_ds_intern.txt", "CPT"),
}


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


def fixture_cards_enabled(cfg, source) -> bool:
    """The example-card route is for local UI work. Cloud Run uses the in-image config and does not mount it."""
    if config_source_label(source) != "local":
        return False
    env = str((cfg or {}).get("env") or "").strip().lower()
    return env in ("local", "dev")


def set_fixture_route(app, enabled):
    app.router.routes = [route for route in app.router.routes if getattr(route, "path", None) != FIXTURE_ROUTE]
    if enabled:
        app.add_api_route(FIXTURE_ROUTE, card_fixture, methods=["GET"], response_model=Card, name="card_fixture")


def card_fixture(name: str):
    """One example card for the UI. No model call and no database read."""
    try:
        return load_card_fixture(name)
    except UnknownCardFixture:
        raise HTTPException(status_code=404, detail="No card fixture with that name.") from None


@asynccontextmanager
async def lifespan(app):
    cfg, src = load_config()
    set_fixture_route(app, fixture_cards_enabled(cfg, src))
    data = cfg.get("data") or {}
    STATE["config_source"] = config_source_label(src)
    STATE["cfg"] = cfg
    STATE["db"] = ReadOnlyDB(ROOT / data.get("db_path", "data/lca.db"), max_rows=data.get("max_rows", 1000))
    STATE["matcher"] = Matcher(STATE["db"])
    STATE["db_version"] = read_db_version(ROOT / data.get("db_version_path", "data/DB_VERSION")).get("object")
    STATE["lca_rows"] = STATE["db"].one("SELECT COUNT(*) FROM lca")[0]
    STATE["baselines"] = build_baselines(STATE["db"])
    # Gemini query vectors cannot search Vertex corpus vectors (D-114). Refuse before serving.
    assert_corpus_matches_route(cfg)
    # Before yield, while startup still has CPU. A background thread freezes once Cloud Run
    # throttles CPU outside requests (D-066). /health only reads the cached result.
    if (cfg.get("smoke") or {}).get("llm_check_on_startup"):
        smoke.run_at_startup(cfg)
    yield


def asset_version() -> str:
    """Query-string cache buster. Cloud Build sets ASSET_VERSION to COMMIT_SHA.

    A local run has no build SHA. The fallback is the literal string dev, and static
    files are then sent with Cache-Control: no-cache so a reload sees CSS edits.
    """
    raw = (os.environ.get("ASSET_VERSION") or "").strip()
    return raw or "dev"


def static_href(name: str) -> str:
    return f"/static/{name}?v={asset_version()}"


class VersionedStaticFiles(StaticFiles):
    """A new deploy changes the query string, so yesterday's page.css cannot stay cached."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if asset_version() == "dev":
            response.headers["Cache-Control"] = "no-cache"
        else:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


app = FastAPI(title="Can I Even Apply?", lifespan=lifespan)

_APP_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(_APP_DIR / "templates"))
templates.env.globals["static_href"] = static_href
app.mount("/static", VersionedStaticFiles(directory=str(_APP_DIR / "static")), name="static")


def _html(request, name, context=None):
    """HTML must revalidate. The asset query string only changes when the browser fetches it."""
    response = templates.TemplateResponse(request, name, context or {})
    response.headers["Cache-Control"] = "no-cache"
    return response


DEMO_CARDS = ROOT / "data" / "demo_cards"
_DEMO_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Student page. The paste box calls POST /check. Sample buttons load a saved card."""
    return _html(request, "index.html")


@app.get("/demo-cards/{name}")
def demo_card(name: str):
    """A saved example card. No model call."""
    if not _DEMO_NAME.fullmatch(name or ""):
        raise HTTPException(status_code=404, detail="No saved example with that name.")
    path = DEMO_CARDS / f"{name}.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="No saved example with that name.")
    try:
        card = Card.model_validate_json(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=404, detail="No saved example with that name.") from exc
    return card.model_dump(mode="json")


@app.get("/gallery", response_class=HTMLResponse)
def gallery(request: Request):
    """Every saved card, full size, plus chart examples. No model call."""
    return _html(request, "gallery.html", gallery_view())


def corpus_report(cfg):
    """Whether the on-disk corpus file matches the query route. No model call."""
    directory = corpus_directory(cfg)
    route = ((cfg or {}).get("llm") or {}).get("route") or ""
    filename = EMBEDDING_FILES.get(route, "")
    path = directory / filename if filename else None
    stamped = stamped_route(directory, route) if route in EMBEDDING_FILES else ""
    return {
        "route": route,
        "file": filename,
        "present": bool(path and path.is_file()),
        "route_matches": bool(filename) and stamped == route,
    }


@app.get("/health")
def health():
    meta = STATE["db"].meta()
    return {
        "ok": True,
        "lca_rows": STATE["lca_rows"],
        "db_version": STATE["db_version"],
        "db_years": meta.get("years"),
        "config_loaded": True,
        "config_source": STATE["config_source"],
        "corpus": corpus_report(STATE["cfg"]),
    }


class HistoryIn(BaseModel):
    employer: str
    category: str = "silent"
    verdict: str = "NOT MENTIONED"
    mandatory: bool = True
    situation: str = ""
    state: str = ""
    role_text: str = ""
    role_title: str = ""
    role_family: str = ""
    posting: str = ""
    student_note: str = ""
    # Also runs when the student writes a note, and on every NOT MENTIONED card (D-091, D-093).
    run_orchestrator: bool = False


class AskIn(BaseModel):
    employer: str
    question: str


class CheckIn(BaseModel):
    posting: str
    situation: str
    student_note: str = ""


def _wants_events(request):
    return "text/event-stream" in (request.headers.get("accept") or "")


def _event(payload):
    return "data: " + json.dumps(payload, separators=(",", ":")) + "\n\n"


@app.get("/samples/{name}")
def sample_posting(name: str):
    """The text of one saved posting, so a Try one link can fill the box. No model call."""
    item = SAMPLES.get(name)
    if item is None:
        raise HTTPException(status_code=404, detail="Unknown sample.")
    filename, situation = item
    text = (ROOT / "data" / "examples" / "postings" / filename).read_text(encoding="utf-8")
    return {"posting": text, "situation": situation}


@app.post("/check")
def check(body: CheckIn, request: Request):
    """One posting in, one card out. Over the instance limit, no model call is made.

    A request that accepts text/event-stream gets the same card, plus a progress event
    each time a real stage starts. Every other request still gets one JSON card.
    """
    cfg = STATE.get("cfg")
    estimate = estimate_check_usd(cfg, body.posting)
    if estimate is None:
        return {"ok": False, "error": UNPRICED_MESSAGE}
    blocked = CHECK.refusal(cfg, estimate)
    if blocked:
        return {"ok": False, "error": blocked}
    if not _wants_events(request):
        try:
            card = check_posting(
                STATE["db"], STATE["matcher"], cfg, body.posting, body.situation, body.student_note,
            )
        except ModelNoResponse:
            return JSONResponse({"ok": False, "error": MODEL_UNAVAILABLE}, status_code=503)
        except CheckFailed as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        CHECK.record(card.cost_usd)
        return card.model_dump(mode="json")

    events = queue.Queue()

    def work():
        try:
            card = check_posting(
                STATE["db"], STATE["matcher"], cfg, body.posting, body.situation, body.student_note,
                on_progress=lambda event: events.put(("progress", event)),
            )
        except ModelNoResponse:
            events.put(("error", MODEL_UNAVAILABLE))
        except CheckFailed as exc:
            events.put(("error", str(exc)))
        except Exception:
            events.put(("error", "This check could not be completed."))
        else:
            events.put(("card", card))
        finally:
            events.put(None)

    threading.Thread(target=work, daemon=True).start()

    def generate():
        while True:
            item = events.get()
            if item is None:
                break
            kind, payload = item
            if kind == "progress":
                body = payload if isinstance(payload, dict) else {"progress": payload}
                yield _event(body)
            elif kind == "card":
                CHECK.record(payload.cost_usd)
                yield _event({"card": payload.model_dump(mode="json")})
            else:
                yield _event({"ok": False, "error": payload})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/baselines")
def baselines(family: str = "", state: str = "", soc: str = ""):
    """Percentile, Level I share, and role-family rank. Precomputed at startup. No model call."""
    built = STATE.get("baselines")
    if built is None:
        raise HTTPException(status_code=503, detail="Baselines are not ready.")
    codes = [part.strip() for part in (soc or "").split(",") if part.strip()]
    return built.lookup(family, state, codes)


@app.post("/history")
def history(body: HistoryIn):
    """History card, strength line, and Vega-Lite charts. Fixed SQL. No model call unless asked."""
    if not body.employer.strip():
        return JSONResponse({"ok": False, "error": "employer is required"}, status_code=400)
    return run_history(STATE["db"], STATE["matcher"], body.model_dump(), cfg=STATE.get("cfg"))


def _merge_usage(result, extra):
    if not extra or not extra.get("calls"):
        return
    usage = result.get("usage") or {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "calls": 0}
    for key in ("input_tokens", "output_tokens", "calls"):
        usage[key] = int(usage.get(key) or 0) + int(extra.get(key) or 0)
    usage["cost_usd"] = float(usage.get("cost_usd") or 0) + float(extra.get("cost_usd") or 0)
    result["usage"] = usage


def _employer_label(name):
    text = " ".join((name or "").split())
    return text or "this employer"


def _route_label(route, employer):
    """The step the page shows once the route is chosen. One line per real tool."""
    if route == "compare":
        return "Comparing with other companies"
    if route == "rules":
        return "Searching official pages (RAG)"
    if route == "market":
        return "Writing a query over the filings (Text2SQL)"
    if route == "employer":
        return f"Writing a query over {_employer_label(employer)}'s filings (Text2SQL)"
    return ""


def _ask_result(body, on_progress=None):
    """One follow-up. on_progress receives each real stage as it starts."""
    def step(name, label):
        if on_progress is not None and label:
            on_progress({"progress": name, "label": label})

    hit = keyword_route(body.question)
    cfg = STATE.get("cfg")
    estimate = estimate_cost(cfg, "text2sql", ESTIMATE_INPUT_TOKENS, ESTIMATE_OUTPUT_TOKENS) or 0
    blocked = ASK.refusal(cfg, estimate)
    if blocked:
        if hit:
            log_route("keyword", hit)
        return {
            "ok": False, "route": hit, "route_method": "keyword" if hit else None,
            "error": blocked, "rows": [], "chart": None, "sql": "",
        }
    step("choosing", "Choosing where to look")
    try:
        decision = choose_route(body.question, cfg=cfg)
    except (RouteError, CostLimit) as exc:
        return {
            "ok": False, "route": None, "route_method": "structured", "error": str(exc),
            "rows": [], "chart": None, "sql": "",
        }
    route = decision["route"]
    step("working", _route_label(route, body.employer))
    if route == "out_of_scope":
        result = out_of_scope_result()
    elif route == "rules":
        from app.llm import resilient_embed

        result = answer_rules(
            body.question, get_index(), lambda texts: resilient_embed(cfg, texts),
            cfg=cfg, on_progress=on_progress,
        )
    elif route == "compare":
        result = answer_comparison(STATE.get("baselines"), body.employer, body.question)
    elif route == "market":
        result = answer_market(STATE["db"], body.question, cfg=cfg)
    else:
        match = STATE["matcher"].match(body.employer)
        if match.get("status") != "found":
            result = {
                "ok": False, "error": "employer not found", "family_id": None,
                "rows": [], "chart": None, "sql": "",
            }
        else:
            result = answer_question(STATE["db"], match, body.question, cfg=cfg)
    result["route"] = route
    result["route_method"] = decision["method"]
    _merge_usage(result, decision.get("usage"))
    usage = result.get("usage") or {}
    if usage.get("calls"):
        ASK.record(usage.get("cost_usd") or 0)
    return result


@app.post("/ask")
def ask(body: AskIn, request: Request):
    """One follow-up. Employer SQL, market SQL, official guidance, or a refusal.

    A request that accepts text/event-stream gets the same result, plus a progress
    event each time a real stage starts. Every other request still gets one JSON object.
    """
    if not body.question.strip():
        return JSONResponse({"ok": False, "error": "question is required"}, status_code=400)
    if not _wants_events(request):
        try:
            return _ask_result(body)
        except ModelNoResponse:
            return JSONResponse({"ok": False, "error": MODEL_UNAVAILABLE}, status_code=503)

    events = queue.Queue()

    def work():
        try:
            result = _ask_result(body, on_progress=lambda event: events.put(("progress", event)))
        except ModelNoResponse:
            events.put(("error", MODEL_UNAVAILABLE))
        except Exception:
            events.put(("error", "The model did not respond. Try again."))
        else:
            events.put(("result", result))
        finally:
            events.put(None)

    threading.Thread(target=work, daemon=True).start()

    def generate():
        while True:
            item = events.get()
            if item is None:
                break
            kind, payload = item
            if kind == "progress":
                yield _event(payload if isinstance(payload, dict) else {"progress": payload})
            elif kind == "result":
                yield _event({"result": payload})
            else:
                yield _event({"ok": False, "error": payload})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
