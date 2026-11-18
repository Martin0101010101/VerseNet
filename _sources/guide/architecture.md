# Architecture

VerseNet has three layers and an offline data pipeline.

![VerseNet architecture](../images/architecture.png)

## Layers

**Browser.** Three plain HTML pages, served by the API so they share its origin and avoid CORS problems. None contains hard-coded data; everything is fetched live.

- `read.html`: the home page. The Bible text on the left, the focus graph and the path between two nodes on the right
- `search.html`: the earlier search page with entity profiles
- `arc_diagram.html`: the cross-reference arc diagram

**FastAPI server** (`src/cross_reference/api/server.py`, port 8000). Translates HTTP requests into Cypher queries and returns JSON. See the [API reference](../api.md).

**Neo4j** (port 7687). Stores the whole knowledge graph. See the [Data model](../data/data-model.md). A trimmed copy also runs online on Neo4j AuraDB Free; see [Deployment](deployment.md).

**Data pipeline** (`src/cross_reference/scripts/`). Offline scripts that clean the OpenBible dataset and load it into Neo4j. See [Cross-references](../data/cross-references.md).

## Key design decisions

| Decision | Why |
|---|---|
| Graph database instead of SQL | Questions like "who is connected to David, and where were they born?" are path queries, which graphs answer directly |
| Relationship types are discovered at query time | Entity pages pick up new relationship types without code changes |
| HTML served by FastAPI | Opening the files with `file:///` blocks API calls (CORS) |
| The database fetches candidates, Python chooses | The rules that pick about 9 connections per node (`focus.py`) and the path between two nodes (`paths.py`) are small pure functions, tested without a database |
| Every shown node says why it was chosen | The filter can be checked by a reader, and nothing is shown that the graph does not contain |
| Data cleaning is a separate, rerunnable pipeline | Rules can be changed and rerun without touching the database until the final import step |

## Tech stack

| Layer | Technology |
|---|---|
| Database | Neo4j 2026.x with APOC |
| API | Python + FastAPI, `neo4j` driver |
| Frontend | HTML, CSS, vanilla JavaScript + SVG |
| Docs | MyST Markdown + Jupyter Book, deployed with GitHub Actions |
| Tests | `unittest` + FastAPI `TestClient` with a mocked database |
