"""Answer a follow-up from the official guidance corpus. No SQL.

The claims come from the same explainer the card uses, over the top 8 chunks.
"""
from app.rag.corpus_filter import citable_chunk
from app.rag.explain import citations_for_card, explain, guidance_summary_for_card
from app.rag.retrieve import TOP_K, retrieve

NO_RULES = "The official pages I have don't answer this. Ask your DSO."


def _top_chunks(found, k: int) -> list:
    """Keep the best chunk from each page first, then fill from the remaining hits.

    A long page would otherwise occupy every slot and hide a shorter official page.
    """
    ordered = []
    for hit in found.get("hits") or []:
        if not citable_chunk(hit) or not hit.get("url") or not (hit.get("text") or "").strip():
            continue
        ordered.append(hit)
    first, rest, seen = [], [], set()
    for hit in ordered:
        page = hit.get("page_id") or hit.get("url")
        if page in seen:
            rest.append(hit)
            continue
        seen.add(page)
        first.append(hit)
    return (first + rest)[:k]


def answer_rules(question: str, index, embed_fn, cfg=None, complete_fn=None, k: int = TOP_K, on_progress=None) -> dict:
    found = retrieve(question, index, embed_fn, k=max(k * 3, k))
    hits = _top_chunks(found, k)
    usage = {
        "input_tokens": int(found.get("input_tokens") or 0),
        "output_tokens": int(found.get("output_tokens") or 0),
        "cost_usd": float(found.get("cost_usd") or 0),
        "calls": 1 if hits else 0,
    }
    citations = []
    if hits and (complete_fn is not None or cfg is not None):
        if on_progress is not None:
            on_progress({"progress": "citing", "label": "Checking every claim has a source"})
        written = explain(
            question, "rules", "student", hits, cfg=cfg, complete_fn=complete_fn,
        )
        citations = citations_for_card(written.get("claims"))
        usage["input_tokens"] += int(written.get("input_tokens") or 0)
        usage["output_tokens"] += int(written.get("output_tokens") or 0)
        if written.get("cost_usd"):
            usage["cost_usd"] += float(written["cost_usd"])
        if written.get("input_tokens") or written.get("output_tokens"):
            usage["calls"] += 1
    note = guidance_summary_for_card(citations) if citations else NO_RULES
    return {
        "ok": bool(citations),
        "route": "rules",
        "note": note,
        "citations": citations,
        "question": " ".join((question or "").split())[:1000],
        "rows": [],
        "columns": [],
        "chart": None,
        "sql": "",
        "error": None if citations else NO_RULES,
        "usage": usage,
    }
