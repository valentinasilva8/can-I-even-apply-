#!/usr/bin/env bash
# One command for Cloud Shell: bash scripts/check_embedding_routes.sh
# Needs config.yaml with gemini.api_key filled in. Vertex uses Cloud Shell's own credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
PKGS=("litellm==1.112.1" "google-auth==2.63.2" "PyYAML==6.0.3")
if python3 -m venv .venv >/dev/null 2>&1; then
  PY=.venv/bin/python
  "$PY" -m pip install -q "${PKGS[@]}"
else
  echo "python3 -m venv is not available here; installing into the user site instead."
  rm -rf .venv
  python3 -m pip install -q --user "${PKGS[@]}"
  PY=python3
fi
"$PY" scripts/check_embedding_routes.py
