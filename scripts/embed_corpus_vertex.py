"""Embed data/corpus/chunks.jsonl through Vertex. Do not run this without ADC.

scripts/embed_corpus_vertex.sh is the command Valentina runs in Cloud Shell.
This uses config.prod.yaml and embed_texts, the same call a query uses:
vertex_ai/gemini-embedding-2, default dimensions, no API key.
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

BATCH = 16  # same batch size as offline/embed_corpus.py
CHUNKS = ROOT / "data" / "corpus" / "chunks.jsonl"
OUT = ROOT / "data" / "corpus" / "embeddings.vertex.npy"
MANIFEST = ROOT / "data" / "corpus" / "embeddings.vertex.manifest"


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
    for start in range(0, len(texts), BATCH):
        result = embed_texts(cfg, texts[start:start + BATCH])
        vectors.extend(result["vectors"])
        print(
            f"batch {start // BATCH + 1}  tokens {result.get('input_tokens')}  "
            f"cost {result.get('cost_usd')}",
            file=sys.stderr,
        )
    if len(vectors) != len(chunks):
        sys.exit(f"embedded {len(vectors)} of {len(chunks)} chunks")
    width = len(vectors[0])
    if any(len(vector) != width for vector in vectors):
        sys.exit("embedding dimensions differ across batches")
    array = np.asarray(vectors, dtype=np.float32)
    np.save(OUT, array)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    size = OUT.stat().st_size
    obj = f"corpus/embeddings-vertex-{digest}.npy"
    MANIFEST.write_text(f"SHA256 {digest}\nOBJECT {obj}\nBYTES {size}\nDIMENSIONS {width}\n")
    print(f"wrote {OUT}  {width} dimensions", file=sys.stderr)


if __name__ == "__main__":
    main()
