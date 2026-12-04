"""Prompts for the guidance explainer. The retrieval query is not a prompt.

The explainer never sees the job posting. The posting is untrusted, and the query is
built from the category, the situation, and the role type (D-034).
"""

GUIDANCE_SYSTEM = """You explain official U.S. rules for one F-1 student. You are not a lawyer. Return only JSON that matches the schema.

You will be given a situation (CPT, OPT, or STEM OPT), a posting category, a role type, and excerpts from official pages. The excerpts are the only facts you may use.

Write 2 to 5 short claims. Each claim is one plain sentence that a reader can check against one excerpt.

Rules:
- Every claim includes the chunk_id of the excerpt that supports it.
- Use only chunk_id values that appear in the excerpts.
- Do not mention a fee, a date, a percentage, a court, or a form number unless that excerpt states it.
- Do not say whether the student can apply. Do not guess what an employer will do.
- Do not use a job posting. You do not have one.
- If the excerpts do not support a point, leave it out.
- If an excerpt states whether the $100,000 H-1B payment is being collected, or how wage level I is treated in cap selection, include one claim for that excerpt.
- Do not add a claim that only says to ask a DSO. The card already says that.
"""

GUIDANCE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "text": {"type": "string"},
                    "chunk_id": {"type": "string"},
                },
                "required": ["text", "chunk_id"],
            },
        }
    },
    "required": ["claims"],
}

# Short topic line added to the embedding query. It is not shown to the student.
QUERY_FOCUS = {
    "citizenship_or_clearance_required": (
        "F-1 practical training is permission to work. A job that requires citizenship "
        "or a security clearance follows a different rule."
    ),
    "excludes_f1_students": (
        "OPT, CPT, and H-1B after practical training, including the cap and change of status."
    ),
    "no_sponsorship_offered": (
        "Working on OPT or CPT when an employer will not file an H-1B, and what happens when OPT ends."
    ),
    "authorized_to_work_only": (
        "OPT and CPT are permission to work in the United States. H-1B sponsorship is a separate later step."
    ),
    "explicitly_welcomes": (
        "OPT, CPT, STEM OPT, the Form I-983, and E-Verify when an employer offers training or sponsorship."
    ),
    "silent": (
        "What OPT, CPT, and STEM OPT allow when a posting says nothing about work authorization."
    ),
}

DEFAULT_FOCUS = "F-1 practical training, OPT, CPT, STEM OPT, and H-1B."


def focus_for(category: str) -> str:
    return QUERY_FOCUS.get(category or "", DEFAULT_FOCUS)


# Second query, used only for categories where H-1B cost or the lottery matters.
# It does not contain the posting. D-096, PROPOSED.
FEE_QUERY = (
    "H-1B $100,000 payment, whether it applies to a change of status inside the United States, "
    "the proposed additional cap-subject fee, and wage level I in the weighted H-1B selection."
)

FEE_CATEGORIES = frozenset({
    "excludes_f1_students",
    "no_sponsorship_offered",
    "authorized_to_work_only",
    "explicitly_welcomes",
    "silent",
})


def fee_query_for(category: str) -> str | None:
    if category in FEE_CATEGORIES:
        return FEE_QUERY
    return None


def build_query(category: str, situation: str, role_type: str) -> str:
    """Embedding query from the classifier output. No posting text."""
    situation = (situation or "").strip() or "unknown"
    role_type = (role_type or "").strip() or "unknown"
    category = (category or "").strip() or "unknown"
    return (
        f"Official guidance for an F-1 student. Situation: {situation}. "
        f"Role type: {role_type}. Posting category: {category}. {focus_for(category)}"
    )


def guidance_messages(situation: str, category: str, role_type: str, chunks: list) -> list[dict]:
    blocks = []
    for chunk in chunks:
        blocks.append(
            f"[chunk_id: {chunk['id']}]\n"
            f"Title: {chunk['title']}\n"
            f"URL: {chunk['url']}\n"
            f"Fetched: {chunk['fetch_date']}\n\n"
            f"{chunk['text']}"
        )
    excerpts = "\n\n".join(blocks) if blocks else "(no excerpts)"
    user = (
        f"Situation: {situation}\n"
        f"Posting category: {category}\n"
        f"Role type: {role_type}\n\n"
        f"Excerpts:\n{excerpts}"
    )
    return [
        {"role": "system", "content": GUIDANCE_SYSTEM},
        {"role": "user", "content": user},
    ]
