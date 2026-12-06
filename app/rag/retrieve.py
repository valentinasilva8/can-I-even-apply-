"""Cosine search over the offline guidance corpus (D-015, D-034).

Loads data/corpus/chunks.jsonl and the embedding file for the query route.
Dev and evals use embeddings.gemini.npy. Production uses embeddings.vertex.npy.
The query embedding is the one network call, and only when the caller asks for it.
A corpus file whose recorded route is not the query route is refused (D-114).
"""
import json
from pathlib import Path

import numpy as np

from app.rag.corpus_filter import citable_chunk
from app.rag.prompts import build_query

ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = ROOT / "data" / "corpus"
TOP_K = 8
# One file per route. The names are the contract: a Gemini query never reads the Vertex file.
EMBEDDING_FILES = {
    "gemini": "embeddings.gemini.npy",
    "vertex_ai": "embeddings.vertex.npy",
}

_INDEX = None


class CorpusError(RuntimeError):
    pass


def read_version_file(path) -> dict:
    """VERSION files use 'key: value' lines. Blank lines and # comments are skipped."""
    out = {}
    file = Path(path)
    if not file.is_file():
        return out
    for line in file.read_text().splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        out[key.strip()] = value.strip()
    return out


def corpus_directory(cfg=None, directory=None) -> Path:
    if directory is not None:
        return Path(directory)
    data = (cfg or {}).get("data") or {}
    if data.get("corpus_dir"):
        return Path(data["corpus_dir"])
    return CORPUS_DIR


def query_route(cfg) -> str:
    route = ((cfg or {}).get("llm") or {}).get("route")
    if route not in EMBEDDING_FILES:
        raise CorpusError(f"llm.route {route!r} has no embedding file")
    return route


def stamped_route(directory: Path, route: str) -> str:
    """The route recorded for the file this query route would load."""
    if route == "gemini":
        stamp = directory / "embeddings.gemini.json"
        if not stamp.is_file():
            return ""
        try:
            return str(json.loads(stamp.read_text()).get("route") or "")
        except json.JSONDecodeError:
            return ""
    if route == "vertex_ai":
        return read_version_file(directory / "VERTEX_EMBEDDINGS_VERSION").get("route") or ""
    return ""


def assert_corpus_matches_route(cfg, directory=None) -> Path:
    """Refuse when the corpus file's route is not the route that will embed the query."""
    directory = corpus_directory(cfg, directory)
    route = query_route(cfg)
    stamped = stamped_route(directory, route)
    if stamped != route:
        raise CorpusError(
            f"corpus file route is {stamped or 'unset'} and the query route is {route}"
        )
    path = directory / EMBEDDING_FILES[route]
    if not path.is_file():
        raise CorpusError(f"no {route} embeddings at {path}")
    return path


def load_index(corpus_dir=None, route=None):
    """Read the shipped chunks and the vectors for one route.

    Raises CorpusError if the file is missing or its recorded route differs.
    """
    directory = Path(corpus_dir or CORPUS_DIR)
    if route is None:
        from app.config import load_config
        cfg, _ = load_config()
    else:
        cfg = {"llm": {"route": route}, "data": {"corpus_dir": str(directory)}}
    vectors_path = assert_corpus_matches_route(cfg, directory)
    chunks_path = directory / "chunks.jsonl"
    meta_path = directory / "meta.json"
    if not chunks_path.is_file() or not vectors_path.is_file():
        raise CorpusError(f"guidance corpus is not in {directory}")
    chunks = []
    keep = []
    with open(chunks_path) as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            chunk = json.loads(line)
            chunks.append(chunk)
            keep.append(citable_chunk(chunk))
    vectors = np.load(vectors_path)
    if len(chunks) != int(vectors.shape[0]):
        raise CorpusError(
            f"corpus has {len(chunks)} chunks and {vectors.shape[0]} embeddings"
        )
    if not all(keep):
        chunks = [chunk for chunk, ok in zip(chunks, keep) if ok]
        vectors = vectors[np.asarray(keep)]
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


def retrieve_for_classifier(index, embed_fn, category, situation, role_type, k=TOP_K) -> dict:
    """One query from the category, the situation, and the role type. No posting text.

    The guidance card does not cite the $100,000 payment or the $103,265 fee (D-101).
    """
    query = build_query(category, situation, role_type)
    found = retrieve(query, index, embed_fn, k=k)
    found["hits"] = [hit for hit in found["hits"] if citable_chunk(hit)]
    found["fee_query"] = None
    found["category"] = category
    found["situation"] = situation
    found["role_type"] = role_type
    return found
