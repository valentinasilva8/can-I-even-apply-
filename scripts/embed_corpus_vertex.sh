#!/usr/bin/env bash
# Cloud Shell, from the repo root, after the corpus text is committed:
#   bash scripts/embed_corpus_vertex.sh
# Vertex uses this machine's Application Default Credentials. No API key.
# Embeds data/corpus/chunks.jsonl with vertex_ai/gemini-embedding-2, the same
# embed_texts call the app uses for a query. Writes data/corpus/embeddings.vertex.npy,
# uploads it under gs://can-i-apply-data-vt2450/corpus/ with a content-addressed name,
# and prints the SHA-256 and the gsutil command. Do not commit the .npy.
set -euo pipefail
cd "$(dirname "$0")/.."
PKGS=("litellm==1.112.1" "google-auth==2.63.2" "PyYAML==6.0.3" "numpy==1.26.4")
if python3 -m venv .venv >/dev/null 2>&1; then
  PY=.venv/bin/python
  "$PY" -m pip install -q "${PKGS[@]}"
else
  echo "python3 -m venv is not available here; installing into the user site instead."
  rm -rf .venv
  python3 -m pip install -q --user "${PKGS[@]}"
  PY=python3
fi
"$PY" scripts/embed_corpus_vertex.py
MANIFEST=data/corpus/embeddings.vertex.manifest
SHA=$(awk '/^SHA256 /{print $2}' "$MANIFEST")
OBJECT=$(awk '/^OBJECT /{print $2}' "$MANIFEST")
BYTES=$(awk '/^BYTES /{print $2}' "$MANIFEST")
test -n "$SHA"
test -n "$OBJECT"
test -n "$BYTES"
DEST="gs://can-i-apply-data-vt2450/${OBJECT}"
gsutil cp data/corpus/embeddings.vertex.npy "${DEST}"
echo "SHA-256: ${SHA}"
echo "gsutil cp data/corpus/embeddings.vertex.npy ${DEST}"
echo "Replace data/corpus/VERTEX_EMBEDDINGS_VERSION with these lines, commit that file, and do not commit embeddings.vertex.npy:"
echo "object: ${OBJECT}"
echo "sha256: ${SHA}"
echo "bytes: ${BYTES}"
echo "route: vertex_ai"
