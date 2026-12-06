FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/
COPY config.prod.yaml .
COPY data/DB_VERSION data/aliases.yaml data/family_overrides.yaml data/
# Guidance pages are fetched offline and embedded before the image is built (D-015).
COPY data/corpus/chunks.jsonl data/corpus/embeddings.npy data/corpus/meta.json data/corpus/
# The classifier reads these two files on every check. The timeout fallback imports the module.
COPY evals/__init__.py evals/fewshot.py evals/
COPY evals/datasets/fewshot_sets.json evals/datasets/fewshot_pool.proposed.json evals/datasets/
# Saved example cards. The sample buttons read this directory and do not call a model.
COPY data/demo_cards/ data/demo_cards/
# Copied into the build context by cloudbuild.yaml from Cloud Storage; never committed (D-016).
COPY data/lca.db data/lca.db

# Files are owned by root, so the non-root app user cannot change them.
RUN useradd --uid 10001 --no-create-home appuser
USER appuser

# PORT is set by Cloud Run (platform contract); app settings come only from config files.
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --workers 1
