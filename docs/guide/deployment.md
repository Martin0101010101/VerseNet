# Deployment

VerseNet runs in two places: your laptop, where all the data work happens, and the cloud, where anyone can use it.

| Part | Where it runs | How it updates |
|---|---|---|
| Docs site and dictionary search | GitHub Pages | Automatically on every `git push` to `main` |
| Graph database | **Neo4j AuraDB Free**, instance `VerseNet` (`2657bd1b`) | Manually, with `tools/migrate_to_aura.py` |
| API (FastAPI) | Not deployed yet; planned for Google Cloud Run | — |

## Local vs. online database

| | Local (Neo4j Desktop) | Online (AuraDB Free) |
|---|---|---|
| Role | Workshop: experiments, data pipelines | Showroom: stable copy for others |
| Nodes | 43,912 | 43,912 |
| Relationships | 431,547 | 298,118 |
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

## Next step: the API

The API can point at Aura by setting `NEO4J_URI`, `NEO4J_USERNAME` and `NEO4J_PASSWORD` to the values in `.env.aura`; no code changes are needed (`server.py` uses no plugins that Aura lacks). Planned hosting is Google Cloud Run, which runs the API only when it receives requests.
