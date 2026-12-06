"""Phase 5 entry point. Call this after the verdict combiner, not from inside it.

The pipeline (owned separately) should pass the verdict, the classifier category,
the student's situation, and the role type. This module does not read the posting.

Card fields this step fills, from app/schemas/card.py:
  guidance[]: url, page_title, fetch_date, quoted_claim, chunk_id
  guidance_summary: the kept claims, joined
  alternatives[]: employer_name, role_family, state, level_i_filings,
      new_employment_filings, years_label, why, lottery_note
  alternatives_chart: {"spec": ...} when there are 2 or more alternatives, else null

The card has no field for a skipped retrieval, for rejected claims, or for the
alternatives note. Those stay on this result and are not copied onto the card.
No field here is employer_fein.
"""
from app.data.alternatives import alternatives_for_verdict
from app.pipeline.verdict import CLOSED
from app.rag.explain import citations_for_card, explain, guidance_summary_for_card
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
    role_family=None,
    state=None,
    years=None,
    cfg=None,
    index=None,
    embed_fn=None,
    complete_fn=None,
    k=TOP_K,
    explain_guidance=True,
    guidance_timeout=None,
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
            limit = 58.0 if guidance_timeout is None else float(guidance_timeout())
            if limit < 8:
                guidance["reason"] = "Not enough time left to ask for guidance."
                written = {"claims": [], "rejected": [], "ok": False}
            else:
                written = explain(
                    situation, category, role_type, found["hits"], cfg=cfg, complete_fn=complete_fn,
                    timeout_seconds=min(30.0, limit),
                    deadline_seconds=limit,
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
    guidance["citations"] = citations_for_card(guidance["claims"])
    guidance["summary"] = guidance_summary_for_card(guidance["citations"])

    alternatives = None
    if db is not None:
        alternatives = alternatives_for_verdict(
            db, verdict, family_id=family_id, role_soc6=role_soc6, role_family=role_family,
            state=state, years=years,
        )
    return {"guidance": guidance, "alternatives": alternatives}
