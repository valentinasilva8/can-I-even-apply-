#!/usr/bin/env bash
# One command for Cloud Shell: bash scripts/check_embedding_routes.sh
# Needs config.yaml with gemini.api_key filled in. Vertex uses Cloud Shell's own credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv >/dev/null
.venv/bin/pip install -q "litellm==1.112.1" "google-auth==2.63.2" "PyYAML==6.0.1"
.venv/bin/python scripts/check_embedding_routes.py
