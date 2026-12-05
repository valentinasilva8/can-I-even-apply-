"""Write cited guidance claims from retrieved chunks. The posting is not an input."""
import json
import re

from app.guardrails import check_citations
from app.llm import BudgetExceeded, estimate_tokens, model_name, require_budget
from app.rag.prompts import GUIDANCE_SCHEMA, guidance_messages

# Output budget used only for the pre-call stop. A guidance answer is a few sentences.
_OUTPUT_TOKEN_BUDGET = 800
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.I)


def guidance_step(cfg) -> str:
    models = ((cfg or {}).get("llm") or {}).get("models") or {}
    if "guidance" in models:
        return "guidance"
    if "card" in models:
        return "card"
    raise KeyError("llm.models.guidance is not set")


def parse_guidance(text: str) -> dict:
    cleaned = _FENCE.sub("", (text or "").strip())
    data = json.loads(cleaned)
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        raise ValueError("guidance JSON must be an object with a claims list")
    return data


def explain(situation, category, role_type, chunks, cfg=None, complete_fn=None) -> dict:
    """Ask for claims, then drop any claim that does not cite a retrieved chunk.

    complete_fn(messages) is for tests. When it is omitted, cfg is required and the
    call is refused if the price-table estimate is over $5.
    """
    messages = guidance_messages(situation, category, role_type, chunks)
    usage = {"model": None, "cost_usd": None, "input_tokens": 0, "output_tokens": 0, "latency_s": 0.0}
    if complete_fn is None:
        step = guidance_step(cfg)
        model = model_name(cfg, step)
        input_tokens = estimate_tokens("\n".join(m["content"] for m in messages))
        require_budget(cfg, model, input_tokens, _OUTPUT_TOKEN_BUDGET, "guidance")
        from app.llm import complete
        raw = complete(
            cfg, step, messages, reasoning_effort="low",
            response_schema=GUIDANCE_SCHEMA, schema_name="guidance",
        )
    else:
        raw = complete_fn(messages)
    for key in usage:
        if raw.get(key) is not None:
            usage[key] = raw.get(key)
    try:
        parsed = parse_guidance(raw.get("text") or "")
    except (ValueError, json.JSONDecodeError) as exc:
        return {
            "claims": [],
            "rejected": [],
            "ok": False,
            "parse_error": str(exc.__class__.__name__),
            **usage,
        }
    checked = check_citations(parsed["claims"], chunks)
    checked["parse_error"] = None
    checked.update(usage)
    return checked


def citations_for_card(claims) -> list[dict]:
    """Accepted claims as GuidanceCitation fields. URL, title, and date already come from the chunk."""
    citations = []
    for claim in claims or []:
        citations.append({
            "url": claim.get("url"),
            "page_title": claim.get("title") or claim.get("page_title"),
            "fetch_date": claim.get("fetch_date"),
            "quoted_claim": claim.get("text") or claim.get("quoted_claim"),
            "chunk_id": claim.get("chunk_id"),
        })
    return citations


def guidance_summary_for_card(citations) -> str:
    """The card's guidance_summary is the kept claims, in order."""
    parts = []
    for citation in citations or []:
        if isinstance(citation, dict):
            text = citation.get("quoted_claim") or ""
        else:
            text = getattr(citation, "quoted_claim", "") or ""
        text = str(text).strip()
        if text:
            parts.append(text)
    return " ".join(parts)


__all__ = [
    "explain", "guidance_step", "parse_guidance", "BudgetExceeded",
    "citations_for_card", "guidance_summary_for_card",
]
