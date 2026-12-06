# Phase 1 runbook: commands Valentina runs in Cloud Shell

Project `valentinas-project-ieor4570`, region `us-east1`, bucket `gs://can-i-apply-data-vt2450`,
Artifact Registry repo `can-i-apply`, trigger `deploy-main` running as `can-i-apply-build`,
runtime service account `can-i-apply-run`. Cloud Run service name: `can-i-apply` (new name, D-053).

Two commits matter on branch `cursor/phase1-data-layer-342e`:

| Step | Commit | `data/DB_VERSION` points to |
|---|---|---|
| Smoke deploy | `08a251036cc6037a428b70ebb49fb62945d49c29` (branch `cursor/smoke-fy2026-342e`) | `lca-fy2026-v1.db.gz` (FY2026 only) |
| Full DB | branch head | `lca-fy2023-2026-v2.db.gz` (FY2023 to FY2026) |

The smoke commit is `69b2e03` plus the rename of `/healthz` to `/health` (D-064): Cloud Run's front end
answers any path ending in "z" itself with a Google 404, so the app never sees `/healthz`. Do not use
`69b2e03` any more.

Upload `lca-fy2023-2026-v2.db.gz` for the full deploy. A case is counted once if it was ever plain
Certified (D-051). The same build adds the D-060 aliases and d/b/a keys, keeps automatic prefix merges
inside one 2-digit NAICS code, and uses the other family rules in D-065. The v1 4-year parts are no
longer in the store. Do not upload `lca-fy2023-2026-v1.db.gz`.

## Hashes

Each DB has two SHA-256 values. The zipped hash is of the `.db.gz` file you download and upload; use it
to check your copy. The unzipped hash is of the `.db` inside; that is the one in `data/DB_VERSION` (D-050)
and the one the build checks after `gunzip`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `lca-fy2026-v1.db.gz` (zipped) | 40,546,729 | `d7bc10d359eb0339d88fec3b3918e3d48028f614a9548cb41141f361e2607dcb` |
| `lca-fy2026-v1.db` (unzipped, in `DB_VERSION` at the smoke commit) | 154,189,824 | `ba4e24907a80f0a77226f6c9b77636098c14a8ec54918c9e19fe361f8b36cfa9` |
| `lca-fy2023-2026-v2.db.gz` (zipped) | 155,283,788 | `0a83dd21237028ed254d3f1e27720583f56ad7c275bae81fcb152605f4e00ab2` |
| `lca-fy2023-2026-v2.db` (unzipped, in `DB_VERSION` at the branch head) | 616,472,576 | `7dbdab73db74648734963ff4d91817486108844f73148871ec50a54edccd96f0` |

## 0. Set the project (every new Cloud Shell session)

```bash
gcloud config set project valentinas-project-ieor4570
PROJECT=valentinas-project-ieor4570
BUCKET=gs://can-i-apply-data-vt2450
# "global" if the trigger uses a 1st gen GitHub connection, "us-east1" if 2nd gen
TRIGGER_REGION=global
```

## 1. Check that the build service account can read the bucket

You already granted `roles/storage.objectViewer` on the bucket to `can-i-apply-build`. That is the only
storage permission the build needs: `fetch-db` only downloads one object (`storage.objects.get`). To see it:

```bash
gcloud storage buckets get-iam-policy $BUCKET --format=json | python3 -c '
import json, sys
for b in json.load(sys.stdin).get("bindings", []):
    if any("can-i-apply-build@" in m for m in b["members"]):
        print(b["role"])'
```

Expect `roles/storage.objectViewer`. Nothing else is needed for the bucket. (If it prints nothing, the fix
is in the table at the end.)

## 2. Put the FY2026 DB in the bucket

Download `lca-fy2026-v1.db.gz` from the Project store, folder `docs/capstone/db/`, and upload it to
Cloud Shell (Cloud Shell menu: More, Upload).

```bash
sha256sum lca-fy2026-v1.db.gz
gcloud storage cp lca-fy2026-v1.db.gz $BUCKET/
gcloud storage ls -l $BUCKET/
gcloud storage cat $BUCKET/lca-fy2026-v1.db.gz | sha256sum
gcloud storage cat $BUCKET/lca-fy2026-v1.db.gz | gunzip | sha256sum
```

Success: the local `sha256sum` and the first `gcloud storage cat` line both print the zipped hash
`d7bc10d3...7dcb`, the listing shows 40,546,729 bytes, and the last line prints the unzipped hash
`ba4e2490...cfa9` (full values in Hashes).

(If downloading from the store does not work, rebuild instead, see section 8.)

## 3. Smoke deploy with the FY2026-only DB

```bash
gcloud builds triggers run deploy-main --region=$TRIGGER_REGION \
  --sha=08a251036cc6037a428b70ebb49fb62945d49c29
# follow it
BUILD_ID=$(gcloud builds list --region=$TRIGGER_REGION --limit=1 --format='value(id)')
gcloud builds log --stream $BUILD_ID --region=$TRIGGER_REGION
```

In the log, step `fetch-db` must print `data/lca.db: OK`. The build ends with `STATUS: SUCCESS` and a
`Service URL`.

## 4. Prove the smoke deploy works

```bash
URL=$(gcloud run services describe can-i-apply --region=us-east1 --format='value(status.url)')
curl -s $URL/health | python3 -m json.tool
```

Success looks like this. Startup runs the two smoke calls before it serves, 15 seconds each, so the
first response already has `llm_check.status` of `done` or `failed`. A cold start can take about 30
seconds. `ok` stays true when a check fails:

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

## 5. Re-run with the full 4-year DB

Download the v2 parts from `docs/capstone/db/`. The file is split into 5 parts because the store limits
file size. Join them, check, and upload:

```bash
cat lca-fy2023-2026-v2.db.gz.part0 lca-fy2023-2026-v2.db.gz.part1 lca-fy2023-2026-v2.db.gz.part2 \
    lca-fy2023-2026-v2.db.gz.part3 lca-fy2023-2026-v2.db.gz.part4 > lca-fy2023-2026-v2.db.gz
sha256sum lca-fy2023-2026-v2.db.gz          # zipped hash, see Hashes
gcloud storage cp lca-fy2023-2026-v2.db.gz $BUCKET/
gcloud storage cat $BUCKET/lca-fy2023-2026-v2.db.gz | gunzip | sha256sum   # unzipped hash, see Hashes
```

Success: the local `sha256sum` and the bytes you uploaded match the zipped hash `0a83dd21...0ab2`
(155,283,788 bytes), and the last line prints the unzipped hash `7dbdab73...96f0`.

Then build the branch head (its `DB_VERSION` names this file):

```bash
gcloud builds triggers run deploy-main --region=$TRIGGER_REGION --branch=cursor/phase1-data-layer-342e
BUILD_ID=$(gcloud builds list --region=$TRIGGER_REGION --limit=1 --format='value(id)')
gcloud builds log --stream $BUILD_ID --region=$TRIGGER_REGION
curl -s $URL/health | python3 -m json.tool
```

Success: `"lca_rows": 2073208`, `"db_version": "lca-fy2023-2026-v2.db.gz"`,
`"db_years": "[2023, 2024, 2025, 2026]"`, and `chat_ok` and `embedding_ok` true. The 2,073,208 rows are
FY2023 500,972, FY2024 514,896, FY2025 552,026, and FY2026 505,314.

## 6. Embedding route check (D-043 item 3)

Runs in Cloud Shell. The Gemini side uses the key in a `config.yaml` you create there; the Vertex side
uses your own Cloud Shell login through Application Default Credentials (as project owner you have
Vertex access), not a key. The script makes a virtual environment, installs 3 pinned packages, and makes
2 embedding calls of 3 sentences each (well under one cent).

```bash
git clone https://github.com/valentinasilva8/can-I-even-apply-.git && cd can-I-even-apply-
git checkout cursor/phase1-data-layer-342e
cp config.yaml.example config.yaml
cloudshell edit config.yaml      # replace YOUR_GEMINI_API_KEY with your key, save
bash scripts/check_embedding_routes.sh
```

Output: three `cosine ...` lines and then `PASS: either route is fine for the corpus` or
`FAIL: embed the corpus through Vertex`. Send me the output (also saved in
`results/embedding_route_check.json`, which holds no key).

If it says `DefaultCredentialsError` or `Reauthentication`, run `gcloud auth application-default login`,
then run the script again. If it says the Vertex AI API is not enabled, run
`gcloud services enable aiplatform.googleapis.com`.

Then delete the key file from Cloud Shell (Cloud Shell keeps your home folder between sessions):

```bash
rm -f config.yaml
ls config.yaml 2>/dev/null || echo "config.yaml deleted"
```

Expect `config.yaml deleted`.

## 7. What merging PR #1 does

Yes, merging PR #1 fires a build: the merge is a push to `main`, which matches `deploy-main` (`^main$`).
But PR #1 only has documents, and `main` will not contain `cloudbuild.yaml` until PR #2 is merged. So
expect one build in Cloud Build history (Cloud Build, History, region of the trigger) that fails at once
with an error saying the build config file `cloudbuild.yaml` was not found. Nothing is built or deployed,
nothing is charged beyond that failed start, and Cloud Run is unchanged. You can ignore it.

After PR #1 is merged, GitHub moves PR #2 onto `main`. Merging PR #2 fires the real build from `main`
with whatever `data/DB_VERSION` says at that moment, so upload that DB to the bucket (section 5) before
merging PR #2. If the object is missing, `fetch-db` fails with a 404 and nothing is deployed.

## 8. Fallback: rebuild the DB in Cloud Shell

Only if the store download in section 2 or 5 does not work. Needs about 3.5 GB of disk.

```bash
cd ~/can-I-even-apply- && git checkout cursor/phase1-data-layer-342e
python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt
bash offline/download_lca.sh 2023 2024 2025 2026
.venv/bin/python offline/build_db.py --years 2026 --tag fy2026-v1
.venv/bin/python offline/build_db.py --years 2023 2024 2025 2026 --tag fy2023-2026-v2 --skip-stage
.venv/bin/python offline/package_db.py data/build/lca-fy2026-v1.db
.venv/bin/python offline/package_db.py data/build/lca-fy2023-2026-v2.db
gcloud storage cp data/build/lca-fy2026-v1.db.gz data/build/lca-fy2023-2026-v2.db.gz $BUCKET/
```

Package the 4-year file last. `package_db.py` rewrites `data/DB_VERSION` for whichever file it packaged
last, and the branch head must name `lca-fy2023-2026-v2.db.gz`. A rebuild records its build time inside
the DB, so its SHA-256 differs from mine. Commit and push the new `DB_VERSION`, then run section 5 with
that commit. Row counts must still be 505,314 (FY2026 file) and 2,073,208 (4-year file).

## If something fails

| Symptom | Likely cause | Fix |
|---|---|---|
| `fetch-db`: 403 or `AccessDenied` | build SA cannot read the bucket | `gcloud storage buckets add-iam-policy-binding $BUCKET --member=serviceAccount:can-i-apply-build@$PROJECT.iam.gserviceaccount.com --role=roles/storage.objectViewer` |
| `fetch-db`: `FAILED` from sha256sum | wrong or partial file uploaded | redo section 2 or 5 and compare with Hashes |
| `curl $URL/healthz` gives Google's 404 page | Cloud Run reserves paths ending in "z" | use `/health` (D-064); the app has no path ending in "z" |
| `fetch-db`: 404 or `No URLs matched` | the object in `DB_VERSION` is not in the bucket yet | upload it (section 2 or 5) |
| build rejected: logging or logs bucket | logging option missing | already set: `options.logging: CLOUD_LOGGING_ONLY` in `cloudbuild.yaml` |
| deploy: `iam.serviceaccounts.actAs` | missing Service Account User on the runtime SA | grant `roles/iam.serviceAccountUser` on `can-i-apply-run` to the build SA |
| deploy warns about `allUsers` / curl gets 403 | organization policy blocks public services | tell me; graders could not open the URL |
| `chat_error` or `embedding_error` is `PermissionDenied` | Vertex API off or role missing | `gcloud services enable aiplatform.googleapis.com`; check `roles/aiplatform.user` on `can-i-apply-run` |
| `chat_error` is `NotFoundError` | model not available on `global` for the project | run the curl checks in PRECHECKS.md section (f) |

After Phase 1 is merged, every push to `main` runs the same build automatically through `deploy-main`.

## Rollback a deploy

A push to `main` deploys a new revision with `--no-traffic` and the tag `smoke`. The build then
calls GET `/demo-cards/closed` and POST `/check` (the SDL posting, CPT, expecting CLOSED) on that
tagged URL. Traffic moves to the new revision only after both succeed. If either fails, the build
stops and the previous revision keeps 100% of traffic.

To send traffic back by hand:

```bash
gcloud config set project valentinas-project-ieor4570
gcloud run revisions list --service=can-i-apply --region=us-east1
gcloud run services update-traffic can-i-apply --region=us-east1 --to-revisions=PREVIOUS_REVISION=100
```

Replace `PREVIOUS_REVISION` with the revision that was serving before the bad deploy. The newer
revision stays deployed at 0% traffic.
