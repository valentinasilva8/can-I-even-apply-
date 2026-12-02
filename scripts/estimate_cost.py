"""Phase 0 pre-check (c): estimate LLM cost per posting for the full pipeline.

No API key is used. Token counts are assumptions (listed below) to be replaced by measured
numbers in Phase 2 and 3. Prices come from https://ai.google.dev/gemini-api/docs/pricing (read 2026-12-02).

Usage: python3 scripts/estimate_cost.py   (prints a Markdown table)
"""

# USD per 1M tokens, paid tier, standard (not batch). Output price includes thinking tokens.
PRICES = {
    "gemini-3.8-flash (Dec 2026 promo)": (0.75, 3.75),
    "gemini-3.8-flash (from 2027-01-01)": (1.50, 7.50),
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-4-neon": (3.00, 15.00),
}
EMBED_PRICE = 0.20  # gemini-embedding-2, text input, per 1M tokens

POSTING = 1500  # a pasted LinkedIn posting incl. boilerplate, about 1,100 words
THINK = {"low": 400, "high": 3000, "high_pessimistic": 8000}  # thinking tokens per call, unmeasured


def calls(effort):
    """(name, input_tokens, visible_output_tokens, thinking_tokens) for one posting."""
    t = THINK[effort]
    return [
        # 3 classifier runs: system prompt with label definitions + few-shot examples (~2,000) + posting.
        *[("classifier run %d" % i, 2000 + POSTING, 250, t) for i in (1, 2, 3)],
        # Critic: instructions + posting + the majority classification.
        ("critic", 1000 + POSTING + 300, 300, t),
        # Guidance RAG answer: instructions + 6 retrieved chunks of ~400 tokens + posting facts.
        ("guidance (RAG) answer", 800 + 6 * 400 + 500, 450, t),
        # Orchestrator: tool definitions + classifier result + tool outputs over ~2 turns.
        ("orchestrator (2 turns)", 2 * 2500, 2 * 200, 2 * t // 2),
    ]


def run():
    lines = ["| Scenario | Model | Input tokens | Output + thinking tokens | Cost per posting (USD) |",
             "|---|---|---|---|---|"]
    for effort in ("low", "high", "high_pessimistic"):
        cs = calls(effort)
        tin = sum(c[1] for c in cs)
        tout = sum(c[2] + c[3] for c in cs)
        for model, (pin, pout) in PRICES.items():
            cost = tin / 1e6 * pin + tout / 1e6 * pout + 200 / 1e6 * EMBED_PRICE
            lines.append(f"| effort={effort} | {model} | {tin:,} | {tout:,} | {cost:.4f} |")
    print("\n".join(lines))
    print()
    print("Per-call breakdown (effort=high):")
    for c in calls("high"):
        print(f"- {c[0]}: in {c[1]:,}, out {c[2]:,}, thinking {c[3]:,}")
    corpus = 300_000  # one-time offline embedding of the guidance corpus, upper bound
    print(f"\nOne-time corpus embedding ({corpus:,} tokens): ${corpus / 1e6 * EMBED_PRICE:.3f}")
    t2s_in, t2s_out = 3500, 300 + THINK["low"]
    for model in ("gemini-3.8-flash (from 2027-01-01)",):
        pin, pout = PRICES[model]
        print(f"Text2SQL follow-up question ({model}): ${t2s_in / 1e6 * pin + t2s_out / 1e6 * pout:.4f}")


if __name__ == "__main__":
    run()
