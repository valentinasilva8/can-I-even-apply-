"""Embed data/corpus/chunks.jsonl through Vertex. Do not run this without ADC.

scripts/embed_corpus_vertex.sh is the command Valentina runs in Cloud Shell.
This uses config.prod.yaml and embed_texts, the same call a query uses:
vertex_ai/gemini-embedding-2, one input per request, default dimensions, no API key.
After the rows are embedded it re-embeds chunks 0 and 100 through that same call
and refuses to write the file unless each cosine is at least 0.999.
It does not rewrite chunks.jsonl and it does not upload the file.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import load_config  # noqa: E402
from app.llm import embed_texts, ensure_budget, estimate_tokens  # noqa: E402

CHUNKS = ROOT / "data" / "corpus" / "chunks.jsonl"
OUT = ROOT / "data" / "corpus" / "embeddings.vertex.npy"
MANIFEST = ROOT / "data" / "corpus" / "embeddings.vertex.manifest"
QUERY_CHECK = (0, 100)
QUERY_COSINE = 0.999


def cosine(left, right):
    a = np.asarray(left, dtype=np.float64)
    b = np.asarray(right, dtype=np.float64)
    if a.shape != b.shape or a.size == 0:
        return 0.0
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


def matches_query_path(cfg, texts, vectors):
    """Re-embed through embed_texts([text]), the call retrieve uses for a query."""
    for index in QUERY_CHECK:
        if index >= len(texts):
            sys.exit(f"chunk {index} is not in the corpus; not saving")
        again = embed_texts(cfg, [texts[index]])
        got = again["vectors"][0]
        score = cosine(vectors[index], got)
        print(f"query-path check chunk {index} cosine {score:.6f}", file=sys.stderr)
        if score < QUERY_COSINE:
            sys.exit(
                f"chunk {index} cosine {score:.6f} is below {QUERY_COSINE}; not saving or uploading"
            )


def main():
    cfg, _src = load_config([ROOT / "config.prod.yaml"])
    route = (cfg.get("llm") or {}).get("route")
    if route != "vertex_ai":
        sys.exit(f"config.prod.yaml llm.route is {route!r}, want vertex_ai")
    if not CHUNKS.is_file():
        sys.exit(f"missing {CHUNKS}")
    chunks = [json.loads(line) for line in CHUNKS.read_text().splitlines() if line.strip()]
    if not chunks:
        sys.exit("chunks.jsonl is empty")
    texts = [chunk["text"] for chunk in chunks]
    estimate = sum(estimate_tokens(text) for text in texts)
    projected = ensure_budget(cfg, "embedding", 1, estimate, 0)
    print(
        f"chunks {len(chunks)}  estimated tokens {estimate}  estimated cost ${projected:.4f}",
        file=sys.stderr,
    )
    vectors = []
    for index, text in enumerate(texts):
        result = embed_texts(cfg, [text])
        vectors.extend(result["vectors"])
        done = index + 1
        if done % 25 == 0 or done == len(texts):
            print(f"embedded {done} of {len(texts)}", file=sys.stderr)
    if len(vectors) != len(chunks):
        sys.exit(f"embedded {len(vectors)} of {len(chunks)} chunks")
    width = len(vectors[0])
    if any(len(vector) != width for vector in vectors):
        sys.exit("embedding dimensions differ across chunks")
    matches_query_path(cfg, texts, vectors)
    array = np.asarray(vectors, dtype=np.float32)
    np.save(OUT, array)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    size = OUT.stat().st_size
    obj = f"corpus/embeddings-vertex-{digest}.npy"
    MANIFEST.write_text(f"SHA256 {digest}\nOBJECT {obj}\nBYTES {size}\nDIMENSIONS {width}\n")
    print(f"wrote {OUT}  {width} dimensions", file=sys.stderr)


if __name__ == "__main__":
    main()
