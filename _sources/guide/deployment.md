# Deployment

VerseNet runs in two places: your laptop, where all the data work happens, and the cloud, where anyone can use it.

| Part | Where it runs | How it updates |
|---|---|---|
| Docs site and dictionary search | GitHub Pages | Automatically on every `git push` to `main` |
| Graph database | **Neo4j AuraDB Free**, instance `VerseNet` (`2657bd1b`) | Manually, with `tools/migrate_to_aura.py` |
| API (FastAPI) and the three pages | **Google Cloud Run**, service `versenet` in `us-central1`: <https://versenet-657723931017.us-central1.run.app> | Manually, with `gcloud run deploy` (see below) |

## Local vs. online database

| | Local (Neo4j Desktop) | Online (AuraDB Free) |
|---|---|---|
| Role | Workshop: experiments, data pipelines | Showroom: stable copy for others |
| Nodes | 43,896 | 43,896 |
| Relationships | 431,474 | 298,045 |
| `CROSS_REF` | 343,555 (all) | 210,126 (3+ votes only) |

AuraDB Free allows at most 200,000 nodes and 400,000 relationships, so the online copy leaves out the 133,429 cross-references with 0–2 votes. Every node and every other relationship type is copied unchanged. The remaining headroom (about 101,900 relationships) leaves room to connect the Dictionary nodes later.

:::{warning}
Unused AuraDB Free instances are paused, and **deleted after 30 days of inactivity**. Nothing is lost if that happens: create a new instance, update `.env.aura`, and rerun the migration.
:::

## Credentials

| File | Points to | In git? |
|---|---|---|
| `.env` | Local Neo4j | No (ignored) |
| `.env.aura` | AuraDB instance (the credentials file Aura offers when an instance is created) | No (ignored) |

The Aura password is shown only once, when the instance is created. If it is lost, reset it in the Aura console and update `.env.aura`.

## Syncing the online database

Make all data changes locally, then publish them in one step. Do not edit data directly on Aura: the next sync wipes it.

```powershell
.venv\Scripts\activate
python tools/migrate_to_aura.py --dry-run   # counts only, writes nothing
python tools/migrate_to_aura.py --reset     # wipe Aura, copy, create indexes, verify
python tools/migrate_to_aura.py --verify    # compare local and Aura counts at any time
```

The script copies every node, then every relationship except `CROSS_REF` edges below `--min-votes` (default 3), creates the indexes the API uses, and finishes by comparing per-label and per-type counts. The first full copy took 91 seconds.

The migration also recreates the full-text search indexes. To add or refresh just those indexes without copying data:

```powershell
python tools/search_indexes.py --both     # local and Aura
```

Good times to sync: after finishing a feature, before an advisor meeting, before a demo. Note each sync in the [Dev log](../devlog.md).

### If the connection to Aura fails

"Unable to retrieve routing information" hides the real reason. Run the diagnosis, which reads only:

```powershell
python tools/check_aura.py
```

Two causes met so far (2026-11-16):

- **The instance is paused.** Free instances pause after a few idle days. Resume it in <https://console.neo4j.io> and wait until the status is RUNNING.
- **Windows lacks the root certificate.** Aura's certificate is signed by "SSL.com TLS RSA Root CA 2022". Windows fetches root certificates only when a Windows program needs them, and Python does not trigger that, so verification fails on every network. The tools and the API now add the `certifi` certificate list (`tools/_certs.py`), so nothing needs to be set by hand.

## The API on Google Cloud Run

The API and the three pages (reader, search, arc diagram) run as one container on Cloud Run, which starts it when a request arrives and stops it when idle. The first visit after a pause takes a few seconds.

| File | Role |
|---|---|
| `Dockerfile` | Builds the image: Python, the three runtime packages, `src/cross_reference/api` and `viz` |
| `requirements-api.txt` | Runtime packages only |
| `.dockerignore` | Keeps credentials, virtual environments, docs and tests out of the image |
| `cloudrun.env.yaml` | The Aura connection values, in YAML. Not in git |

`cloudrun.env.yaml` holds the same four values as `.env.aura`, written as `NAME: "value"`:

```yaml
NEO4J_URI: "neo4j+s://<instance>.databases.neo4j.io"
NEO4J_USERNAME: "<username>"
NEO4J_PASSWORD: "<password>"
NEO4J_DATABASE: "<database>"
```

### Deploying a new version

From the project root (the `.` in the command means "this folder"):

```powershell
gcloud run deploy versenet --source . --region us-central1 --allow-unauthenticated --env-vars-file cloudrun.env.yaml
```

It uploads the folder, builds the image and switches traffic to it, in about four minutes. Deploy after the tests pass; if the data changed, sync Aura first.

### One-time setup (already done)

1. Install the Google Cloud CLI and run `gcloud init`, choosing the `versenet` project. The Compute Engine error it prints can be ignored.
2. Let the project's default service account build for Cloud Run. Without this the first deploy fails with `PERMISSION_DENIED: Build failed because the default service account is missing required IAM permissions`:

   ```powershell
   gcloud projects add-iam-policy-binding versenet --member="serviceAccount:657723931017-compute@developer.gserviceaccount.com" --role="roles/run.builder"
   ```

### Local and online give the same focus graph

The online database leaves out cross-references with 0-2 votes, and the focus rules never show one under 5 votes, so the chosen nodes are identical. Only the "of N connections" count differs (John 3:16: 83 locally, 67 online). Checked on 2026-11-16 for John 3:16, Ps 23:1, Lev 11:5, David, Moses, Bethlehem, Jerusalem and David Kills Goliath.
