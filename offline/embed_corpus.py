"""Chunk the saved guidance pages and embed them with gemini-embedding-2.

Run after offline/fetch_corpus.py. Refuses to call the API when the price-table
estimate is over $5. Writes data/corpus/chunks.jsonl, the route's .npy, and meta.json.
The Gemini route writes embeddings.gemini.npy. The Vertex route is
scripts/embed_corpus_vertex.sh, which embeds chunks.jsonl and does not rewrite it.
The app reads those files. It does not run this script.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import load_config  # noqa: E402
from app.llm import (  # noqa: E402
    CALL_BUDGET_USD,
    embed_texts,
    ensure_budget,
    estimate_tokens,
    model_name,
)
from app.rag.corpus_filter import FEE_ONLY_PAGES, citable_chunk  # noqa: E402
from app.rag.retrieve import EMBEDDING_FILES  # noqa: E402
from offline.corpus_text import chunk_page, read_page  # noqa: E402

PAGES_DIR = ROOT / "data" / "corpus" / "pages"
CORPUS_DIR = ROOT / "data" / "corpus"
BATCH = 16


def load_pages(directory=PAGES_DIR) -> list[dict]:
    pages = []
    for path in sorted(directory.glob("*.md")):
        page = read_page(path.read_text())
        page["id"] = page.get("id") or path.stem
        pages.append(page)
    return pages


def all_chunks(pages) -> list[dict]:
    chunks = []
    for page in pages:
        if page.get("id") in FEE_ONLY_PAGES:
            continue
        chunks.extend(chunk for chunk in chunk_page(page) if citable_chunk(chunk))
    ids = [c["id"] for c in chunks]
    if len(ids) != len(set(ids)):
        raise RuntimeError("duplicate chunk ids")
    return chunks


def estimate_input_tokens(chunks) -> int:
    return sum(estimate_tokens(c["text"]) for c in chunks)


def embed_all(cfg, chunks, batch=BATCH) -> tuple[list, dict]:
    """Embed every chunk. Returns vectors aligned with chunks, and usage totals."""
    estimate = estimate_input_tokens(chunks)
    ensure_budget(cfg, "embedding", 1, estimate, 0)
    vectors = []
    totals = {"input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "calls": 0}
    for start in range(0, len(chunks), batch):
        group = chunks[start:start + batch]
        result = embed_texts(cfg, [c["text"] for c in group])
        if any(len(v) != len(result["vectors"][0]) for v in result["vectors"]):
            raise RuntimeError("embedding dimensions differ inside one batch")
        vectors.extend(result["vectors"])
        totals["input_tokens"] += result.get("input_tokens") or 0
        totals["output_tokens"] += result.get("output_tokens") or 0
        totals["cost_usd"] += result.get("cost_usd") or 0
        totals["calls"] += 1
        spent = totals["cost_usd"]
        if spent > CALL_BUDGET_USD:
            raise RuntimeError(f"embedding spend reached ${spent:.2f}, over the ${CALL_BUDGET_USD:.0f} stop")
    if len(vectors) != len(chunks):
        raise RuntimeError("not every chunk was embedded")
    width = len(vectors[0]) if vectors else 0
    if any(len(v) != width for v in vectors):
        raise RuntimeError("embedding dimensions differ across batches")
    return vectors, totals


def write_corpus(chunks, vectors, meta, directory=CORPUS_DIR, route="gemini"):
    directory.mkdir(parents=True, exist_ok=True)
    chunks_path = directory / "chunks.jsonl"
    with open(chunks_path, "w") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    name = EMBEDDING_FILES.get(route)
    if not name:
        raise RuntimeError(f"no embedding file for route {route}")
    array = np.asarray(vectors, dtype=np.float32)
    np.save(directory / name, array)
    if route == "gemini":
        raw = (directory / name).read_bytes()
        stamp = {
            "route": "gemini",
            "model": meta.get("embed_model"),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "chunks": len(chunks),
            "dimensions": int(array.shape[1]) if array.size else 0,
        }
        (directory / "embeddings.gemini.json").write_text(json.dumps(stamp, indent=2) + "\n")
    (directory / "meta.json").write_text(json.dumps(meta, indent=2))


def build_meta(pages, chunks, vectors, totals, cfg, model, estimate, projected) -> dict:
    token_count = totals["input_tokens"] or estimate
    return {
        "fetch_date": pages[0].get("fetch_date") if pages else None,
        "embed_model": model.split("/")[-1],
        "embed_route": (cfg.get("llm") or {}).get("route"),
        "pages": len({c["page_id"] for c in chunks}),
        "page_ids": sorted({c["page_id"] for c in chunks}),
        "chunks": len(chunks),
        "embed_tokens": token_count,
        "embed_tokens_from_api": bool(totals["input_tokens"]),
        "embed_cost_usd": round(totals["cost_usd"], 6),
        "estimated_tokens": estimate,
        "estimated_cost_usd": round(projected, 6),
        "char_count": sum(len(c["text"]) for c in chunks),
        "dimensions": len(vectors[0]) if vectors else 0,
        "truncated_pages": sorted(p["id"] for p in pages if p.get("truncated")),
    }


def run(cfg, directory=CORPUS_DIR, pages_dir=PAGES_DIR):
    pages = load_pages(pages_dir)
    if not pages:
        sys.exit(f"no pages in {pages_dir}. Run offline/fetch_corpus.py first.")
    chunks = all_chunks(pages)
    model = model_name(cfg, "embedding")
    estimate = estimate_input_tokens(chunks)
    projected = ensure_budget(cfg, "embedding", 1, estimate, 0)
    print(
        f"pages {len(pages)}  chunks {len(chunks)}  "
        f"estimated tokens {estimate}  estimated cost ${projected:.4f}"
    )
    vectors, totals = embed_all(cfg, chunks)
    meta = build_meta(pages, chunks, vectors, totals, cfg, model, estimate, projected)
    write_corpus(chunks, vectors, meta, directory, route=(cfg.get("llm") or {}).get("route"))
    return meta


def main():
    cfg, src = load_config()
    print(f"config {src.name}")
    meta = run(cfg)
    print(
        f"embedded {meta['pages']} pages, {meta['chunks']} chunks, "
        f"{meta['embed_tokens']} tokens, ${meta['embed_cost_usd']:.4f}, "
        f"{meta['dimensions']} dimensions"
    )


if __name__ == "__main__":
    main()
