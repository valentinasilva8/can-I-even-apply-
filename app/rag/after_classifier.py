"""Phase 5 entry point. Call this after the verdict combiner, not from inside it.

The pipeline (owned separately) should pass the verdict, the classifier category,
the student's situation, and the role type. This module does not read the posting.

Fields the card can display, once app/schemas/card.py has room for them:
  guidance.claims[]: text, chunk_id, url, title, fetch_date
  guidance.rejected[]: text, chunk_id, reason (do not show these sentences)
  guidance.chunks[]: the retrieved excerpts, with the same citation fields and score
  alternatives.employers[]: family_id, family_name, level_i, level_i_new_employment,
      filings, strength
  alternatives.current: the same fields for the matched employer, or null
  alternatives.chart: a Vega-Lite spec, or null
  alternatives.note: the sentence that a filing history is not a promise
No field here is employer_fein.
"""
from app.data.alternatives import alternatives_for_verdict
from app.pipeline.verdict import CLOSED
from app.rag.explain import explain
from app.rag.retrieve import TOP_K, retrieve_for_classifier

# D-034: skip retrieval on CLOSED unless the card needs a source for the rule.
CLOSED_SOURCE_CATEGORIES = frozenset({"citizenship_or_clearance_required"})


def guidance_needed(verdict: str, category: str) -> bool:
    if verdict == CLOSED and category not in CLOSED_SOURCE_CATEGORIES:
        return False
    return True


def run_after_classifier(
    *,
    verdict,
    category,
    situation,
    role_type,
    db=None,
    family_id=None,
    role_soc6=None,
    state=None,
    years=None,
    cfg=None,
    index=None,
    embed_fn=None,
    complete_fn=None,
    k=TOP_K,
    explain_guidance=True,
):
    """Guidance RAG, then alternatives when the verdict is CLOSED or risky.

    embed_fn and complete_fn default to the real LiteLLM wrappers when cfg is set.
    Pass them in tests so no API call is made. Set explain_guidance False to retrieve
    chunks without a second model call.
    """
    guidance = {
        "skipped": False,
        "reason": "",
        "query": "",
        "fee_query": None,
        "chunks": [],
        "claims": [],
        "rejected": [],
        "ok": True,
        "parse_error": None,
        "cost_usd": None,
        "input_tokens": 0,
        "output_tokens": 0,
    }
    if not guidance_needed(verdict, category):
        guidance["skipped"] = True
        guidance["reason"] = "Retrieval is skipped for this CLOSED verdict (D-034)."
    elif index is None or embed_fn is None:
        guidance["skipped"] = True
        guidance["reason"] = "No guidance corpus was loaded."
    else:
        found = retrieve_for_classifier(
            index, embed_fn, category, situation, role_type, k=k,
        )
        guidance["query"] = found["query"]
        guidance["fee_query"] = found.get("fee_query")
        guidance["chunks"] = found["hits"]
        guidance["input_tokens"] = found.get("input_tokens") or 0
        guidance["cost_usd"] = found.get("cost_usd")
        if explain_guidance and (complete_fn is not None or cfg is not None):
            written = explain(
                situation, category, role_type, found["hits"], cfg=cfg, complete_fn=complete_fn,
            )
            guidance["claims"] = written["claims"]
            guidance["rejected"] = written["rejected"]
            guidance["ok"] = written["ok"]
            guidance["parse_error"] = written.get("parse_error")
            if written.get("cost_usd"):
                guidance["cost_usd"] = (guidance["cost_usd"] or 0) + written["cost_usd"]
            guidance["input_tokens"] += written.get("input_tokens") or 0
            guidance["output_tokens"] = written.get("output_tokens") or 0
        elif explain_guidance:
            guidance["reason"] = "Chunks were retrieved. No explainer was configured."

    alternatives = None
    if db is not None:
        alternatives = alternatives_for_verdict(
            db, verdict, family_id=family_id, role_soc6=role_soc6, state=state, years=years,
        )
    return {"guidance": guidance, "alternatives": alternatives}
