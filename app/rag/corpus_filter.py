"""Pages and chunks the guidance card does not cite (D-101, which supersedes D-026).

Pages that exist only to explain the fee amounts are left out of the corpus.
A chunk on any other page that states either amount is not retrievable.
The D-041 lottery note on entry-level counts is a separate sentence and is not filtered here.
"""
from app.guardrails import mentions_excluded_fee

FEE_ONLY_PAGES = frozenset({
    "fr-h1b-fee-proposed",
    "uscis-h1b-faq",
    "uscis-proclamation",
})


def citable_chunk(chunk: dict) -> bool:
    if chunk.get("page_id") in FEE_ONLY_PAGES:
        return False
    return not mentions_excluded_fee(chunk.get("text") or "")
