"""D-043 item 3: do the gemini/ and vertex_ai/ routes return the same embeddings?

Embeds the same 3 sentences through both routes with gemini-embedding-2 and prints the cosine
similarity of each pair. If every pair is at least 0.999, the corpus can be embedded on either route.
If any pair is lower, embed the corpus through Vertex (the production route).

Credentials: the Gemini key from config.yaml (gitignored), Vertex through Application Default
Credentials (Cloud Shell has them). Run with: bash scripts/check_embedding_routes.sh
Writes results/embedding_route_check.json.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import litellm  # noqa: E402

from app.config import load_config  # noqa: E402

THRESHOLD = 0.999
SENTENCES = [
    "Applicants must be authorized to work in the United States without sponsorship now or in the future.",
    "F-1 students on OPT can work in a job directly related to their major for up to 12 months.",
    "The STEM OPT extension adds 24 months for students with a qualifying STEM degree.",
]


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def embed(model, **kw):
    resp = litellm.embedding(model=model, input=SENTENCES, **kw)
    return [d["embedding"] for d in resp.data]


def main():
    cfg, src = load_config([ROOT / "config.yaml"])
    llm = cfg["llm"]
    model = llm["models"]["embedding"]
    key = (cfg.get("gemini") or {}).get("api_key", "")
    if not key or key.startswith("YOUR_"):
        sys.exit("Put your Gemini API key in config.yaml (gemini.api_key) first.")
    g = embed(f"gemini/{model}", api_key=key)
    v = embed(f"vertex_ai/{model}", vertex_project=llm["vertex_project"],
              vertex_location=llm.get("vertex_location", "global"))
    rows = []
    for s, a, b in zip(SENTENCES, g, v):
        same_dim = len(a) == len(b)
        rows.append({"sentence": s, "gemini_dims": len(a), "vertex_dims": len(b),
                     "cosine": round(cosine(a, b), 6) if same_dim else None})
    passed = all(r["cosine"] is not None and r["cosine"] >= THRESHOLD for r in rows)
    out = {"model": model, "threshold": THRESHOLD, "pairs": rows, "pass": passed,
           "decision": "either route is fine for the corpus" if passed else "embed the corpus through Vertex"}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "embedding_route_check.json").write_text(json.dumps(out, indent=2))
    for r in rows:
        print(f"cosine {r['cosine']}  dims {r['gemini_dims']}/{r['vertex_dims']}  {r['sentence'][:60]}")
    print(("PASS: " if passed else "FAIL: ") + out["decision"])


if __name__ == "__main__":
    main()
