"""Cosine search over the offline guidance corpus (D-015, D-034).

Loads data/corpus/chunks.jsonl and embeddings.npy. Does not fetch pages.
The query embedding is the one network call, and only when the caller asks for it.
"""
import json
from pathlib import Path

import numpy as np

from app.rag.prompts import build_query, fee_query_for

ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = ROOT / "data" / "corpus"
TOP_K = 8

_INDEX = None


class CorpusError(RuntimeError):
    pass


def load_index(corpus_dir=None):
    """Read the shipped chunks and vectors. Raises CorpusError if a file is missing or mismatched."""
    directory = Path(corpus_dir or CORPUS_DIR)
    chunks_path = directory / "chunks.jsonl"
    vectors_path = directory / "embeddings.npy"
    meta_path = directory / "meta.json"
    if not chunks_path.is_file() or not vectors_path.is_file():
        raise CorpusError(f"guidance corpus is not in {directory}")
    chunks = []
    with open(chunks_path) as handle:
        for line in handle:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))
    vectors = np.load(vectors_path)
    if len(chunks) != int(vectors.shape[0]):
        raise CorpusError(
            f"corpus has {len(chunks)} chunks and {vectors.shape[0]} embeddings"
        )
    meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
    return CorpusIndex(chunks, vectors, meta)


def get_index(corpus_dir=None):
    """Process-wide cache of the shipped corpus. Tests pass their own index instead."""
    global _INDEX
    if corpus_dir is not None:
        return load_index(corpus_dir)
    if _INDEX is None:
        _INDEX = load_index()
    return _INDEX


class CorpusIndex:
    def __init__(self, chunks, embeddings, meta=None):
        self.chunks = list(chunks)
        self.embeddings = np.asarray(embeddings, dtype=np.float32)
        self.meta = meta or {}
        norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        self._normed = self.embeddings / np.maximum(norms, 1e-12)

    @property
    def page_count(self):
        if self.meta.get("pages"):
            return int(self.meta["pages"])
        return len({c.get("page_id") for c in self.chunks})

    def search(self, vector, k=TOP_K):
        if not self.chunks:
            return []
        query = np.asarray(vector, dtype=np.float32)
        query = query / max(float(np.linalg.norm(query)), 1e-12)
        sims = self._normed @ query
        k = min(int(k), len(self.chunks))
        if k == len(self.chunks):
            order = np.argsort(-sims)
        else:
            picked = np.argpartition(-sims, k - 1)[:k]
            order = picked[np.argsort(-sims[picked])]
        hits = []
        for index in order:
            i = int(index)
            chunk = dict(self.chunks[i])
            chunk["score"] = float(sims[i])
            hits.append(chunk)
        return hits


def retrieve(query: str, index: CorpusIndex, embed_fn, k=TOP_K) -> dict:
    """embed_fn(texts) -> {vectors: [[...]]}. One query string, no posting text."""
    embedded = embed_fn([query])
    vector = embedded["vectors"][0]
    if len(vector) != int(index.embeddings.shape[1]):
        raise CorpusError(
            f"query embedding has {len(vector)} dimensions and the corpus has {index.embeddings.shape[1]}"
        )
    return {
        "query": query,
        "hits": index.search(vector, k=k),
        "model": embedded.get("model"),
        "cost_usd": embedded.get("cost_usd"),
        "input_tokens": embedded.get("input_tokens") or 0,
        "output_tokens": embedded.get("output_tokens") or 0,
        "latency_s": embedded.get("latency_s") or 0.0,
    }


def _add_usage(total, part):
    if part.get("cost_usd"):
        total["cost_usd"] = (total.get("cost_usd") or 0) + part["cost_usd"]
    total["input_tokens"] = (total.get("input_tokens") or 0) + (part.get("input_tokens") or 0)
    total["output_tokens"] = (total.get("output_tokens") or 0) + (part.get("output_tokens") or 0)
    total["latency_s"] = (total.get("latency_s") or 0) + (part.get("latency_s") or 0)


def retrieve_for_classifier(index, embed_fn, category, situation, role_type, k=TOP_K) -> dict:
    """Situation query, plus a short fee and lottery query for categories that need it.

    The two hit lists are merged. A chunk is kept once. The situation hits come first.
    """
    query = build_query(category, situation, role_type)
    primary_k = 5 if fee_query_for(category) else k
    found = retrieve(query, index, embed_fn, k=primary_k)
    hits = list(found["hits"])
    extra_query = fee_query_for(category)
    if extra_query:
        extra = retrieve(extra_query, index, embed_fn, k=3)
        seen = {hit["id"] for hit in hits}
        for hit in extra["hits"]:
            if hit["id"] not in seen:
                hits.append(hit)
                seen.add(hit["id"])
        _add_usage(found, extra)
    found["query"] = query
    found["fee_query"] = extra_query
    found["hits"] = hits[:k]
    found["category"] = category
    found["situation"] = situation
    found["role_type"] = role_type
    return found
