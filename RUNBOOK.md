# Phase 1 runbook: commands Valentina runs in Cloud Shell

Project `valentinas-project-ieor4570`, region `us-east1`, bucket `gs://can-i-apply-data-vt2450`,
Artifact Registry repo `can-i-apply`, trigger `deploy-main` running as `can-i-apply-build`,
runtime service account `can-i-apply-run`. Cloud Run service name: `can-i-apply` (new name, D-053).

Two commits matter on branch `cursor/phase1-data-layer-342e`:

| Step | Commit | `data/DB_VERSION` points to |
|---|---|---|
| Smoke deploy | `69b2e0324fd55293c34cd5caa51b2d1eb43f8480` | `lca-fy2026-v1.db.gz` (FY2026 only) |
| Full DB | branch head | `lca-fy2023-2026-v1.db.gz` (FY2023 to FY2026) |

## 0. Set the project (every new Cloud Shell session)

```bash
gcloud config set project valentinas-project-ieor4570
PROJECT=valentinas-project-ieor4570
BUCKET=gs://can-i-apply-data-vt2450
# "global" if the trigger uses a 1st gen GitHub connection, "us-east1" if 2nd gen
TRIGGER_REGION=global
```

## 1. Put the two DB files in the bucket

Download these files from the Project store, folder `docs/capstone/db/`, and upload them to Cloud Shell
(Cloud Shell menu: More, Upload). The 4-year file is split into 5 parts because the store limits file size.

- `lca-fy2026-v1.db.gz`
- `lca-fy2023-2026-v1.db.gz.part0` to `.part4`

```bash
cat lca-fy2023-2026-v1.db.gz.part0 lca-fy2023-2026-v1.db.gz.part1 lca-fy2023-2026-v1.db.gz.part2 \
    lca-fy2023-2026-v1.db.gz.part3 lca-fy2023-2026-v1.db.gz.part4 > lca-fy2023-2026-v1.db.gz
sha256sum lca-fy2026-v1.db.gz lca-fy2023-2026-v1.db.gz
```

Must print exactly:

```
d7bc10d359eb0339d88fec3b3918e3d48028f614a9548cb41141f361e2607dcb  lca-fy2026-v1.db.gz
4d15721bc9f2635bb0fa92d7c8ee93946e21d6601090e5316a4bf02ff49c6a01  lca-fy2023-2026-v1.db.gz
```

```bash
gcloud storage cp lca-fy2026-v1.db.gz lca-fy2023-2026-v1.db.gz $BUCKET/
gcloud storage ls -l $BUCKET/
```

Success: both objects listed, 40,546,729 and 151,108,453 bytes.

(If downloading from the store does not work, rebuild instead, see section 6.)

## 2. Smoke deploy with the FY2026-only DB

```bash
gcloud builds triggers run deploy-main --region=$TRIGGER_REGION \
  --sha=69b2e0324fd55293c34cd5caa51b2d1eb43f8480
# follow it
BUILD_ID=$(gcloud builds list --region=$TRIGGER_REGION --limit=1 --format='value(id)')
gcloud builds log --stream $BUILD_ID --region=$TRIGGER_REGION
```

In the log, step `fetch-db` must print `data/lca.db: OK`. The build ends with `STATUS: SUCCESS` and a
`Service URL`.

## 3. Prove the smoke deploy works

```bash
URL=$(gcloud run services describe can-i-apply --region=us-east1 --format='value(status.url)')
curl -s $URL/healthz | python3 -m json.tool
```

Success looks like this (wait about 30 seconds and repeat if `llm_check.status` is `running`):

```json
{
  "ok": true,
  "lca_rows": 505314,
  "db_version": "lca-fy2026-v1.db.gz",
  "db_years": "[2026]",
  "config_loaded": true,
  "config_source": "in-image",
  "llm_check": {
    "status": "done",
    "route": "vertex_ai",
    "chat_ok": true,
    "embedding_ok": true,
    "embedding_dimensions": 3072
  }
}
```

`lca_rows` 505314 is the local count (`tests/test_real_db.py`). `embedding_dimensions` is whatever the
model returns by default; any number means the call worked. `config_source: in-image` proves no Secret
Manager mount is used (D-045).

## 4. Re-run with the full 4-year DB

```bash
gcloud builds triggers run deploy-main --region=$TRIGGER_REGION --branch=cursor/phase1-data-layer-342e
BUILD_ID=$(gcloud builds list --region=$TRIGGER_REGION --limit=1 --format='value(id)')
gcloud builds log --stream $BUILD_ID --region=$TRIGGER_REGION
curl -s $URL/healthz | python3 -m json.tool
```

Success: `"lca_rows": 2020807`, `"db_version": "lca-fy2023-2026-v1.db.gz"`,
`"db_years": "[2023, 2024, 2025, 2026]"`, and `chat_ok` and `embedding_ok` true.

## 5. Embedding route check (D-043 item 3)

```bash
git clone https://github.com/valentinasilva8/can-I-even-apply-.git && cd can-I-even-apply-
git checkout cursor/phase1-data-layer-342e
cp config.yaml.example config.yaml
cloudshell edit config.yaml      # put your Gemini API key in gemini.api_key, save
bash scripts/check_embedding_routes.sh
```

Output: three `cosine ...` lines and then `PASS: either route is fine for the corpus` or
`FAIL: embed the corpus through Vertex`. Send me the output (also saved in
`results/embedding_route_check.json`). `config.yaml` is gitignored; never commit it.
If it says `DefaultCredentialsError`, run `gcloud auth application-default login`, then run the script again.

## 6. Fallback: rebuild the DB in Cloud Shell

Only if the store download in section 1 does not work. Needs about 3.5 GB of disk.

```bash
cd ~/can-I-even-apply- && git checkout cursor/phase1-data-layer-342e
python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt
bash offline/download_lca.sh 2023 2024 2025 2026
.venv/bin/python offline/build_db.py --years 2026 --tag fy2026-v1
.venv/bin/python offline/build_db.py --years 2023 2024 2025 2026 --tag fy2023-2026-v1 --skip-stage
.venv/bin/python offline/package_db.py data/build/lca-fy2026-v1.db
.venv/bin/python offline/package_db.py data/build/lca-fy2023-2026-v1.db
gcloud storage cp data/build/*.db.gz $BUCKET/
```

A rebuild records its build time inside the DB, so its SHA-256 differs from mine. `package_db.py` rewrote
`data/DB_VERSION` for the last file packaged; commit and push it, then run section 4 with that commit.
Row counts must still be 505,314 and 2,020,807.

## If something fails

| Symptom | Likely cause | Fix |
|---|---|---|
| `fetch-db`: 403 or `AccessDenied` | build SA cannot read the bucket | `gcloud storage buckets add-iam-policy-binding $BUCKET --member=serviceAccount:can-i-apply-build@$PROJECT.iam.gserviceaccount.com --role=roles/storage.objectViewer` |
| `fetch-db`: `FAILED` from sha256sum | wrong or partial file uploaded | redo section 1 and compare the SHA-256 lines |
| build rejected: logging or logs bucket | logging option missing | already set: `options.logging: CLOUD_LOGGING_ONLY` in `cloudbuild.yaml` |
| deploy: `iam.serviceaccounts.actAs` | missing Service Account User on the runtime SA | grant `roles/iam.serviceAccountUser` on `can-i-apply-run` to the build SA |
| deploy warns about `allUsers` / curl gets 403 | organization policy blocks public services | tell me; graders could not open the URL |
| `chat_error` or `embedding_error` is `PermissionDenied` | Vertex API off or role missing | `gcloud services enable aiplatform.googleapis.com`; check `roles/aiplatform.user` on `can-i-apply-run` |
| `chat_error` is `NotFoundError` | model not available on `global` for the project | run the curl checks in PRECHECKS.md section (f) |

After Phase 1 is merged, every push to `main` runs the same build automatically through `deploy-main`.
