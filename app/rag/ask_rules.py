"""Answer a follow-up from the official guidance corpus. No SQL and no new prompt."""
from app.rag.corpus_filter import citable_chunk
from app.rag.retrieve import retrieve

NO_RULES = "No matching official guidance was found for this question."


def answer_rules(question: str, index, embed_fn, k: int = 3) -> dict:
    found = retrieve(question, index, embed_fn, k=k)
    citations = []
    for hit in found.get("hits") or []:
        if not citable_chunk(hit):
            continue
        quote = " ".join((hit.get("text") or "").split())
        if not quote or not hit.get("url"):
            continue
        citations.append({
            "url": hit["url"],
            "page_title": hit.get("title") or hit["url"],
            "chunk_id": hit.get("id") or "",
            "quoted_claim": quote[:400],
        })
        if len(citations) >= k:
            break
    note = citations[0]["quoted_claim"] if citations else NO_RULES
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
        "usage": {
            "input_tokens": int(found.get("input_tokens") or 0),
            "output_tokens": int(found.get("output_tokens") or 0),
            "cost_usd": found.get("cost_usd") or 0.0,
            "calls": 1,
        },
    }
