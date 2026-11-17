# VerseNet

> A Biblical knowledge graph — search engine and arc diagram visualization — senior CS project

---

## Quick links

| | Link |
|---|---|
| **Online** (reader, search, arc diagram) | https://versenet-657723931017.us-central1.run.app |
| Reader with focus graph (local) | http://127.0.0.1:8000 |
| Search engine (live) | http://127.0.0.1:8000/search |
| Arc diagram (live) | http://127.0.0.1:8000/arc |
| API health check | http://127.0.0.1:8000/api/health |
| API auto-docs | http://127.0.0.1:8000/docs |
| Graph Q&A endpoint | POST http://127.0.0.1:8000/api/qa/ask |
| Documentation source | [`docs/intro.md`](docs/intro.md) |
| Cross-reference overview | [`docs/features/cross_reference/overview.md`](docs/features/cross_reference/overview.md) |
| Database design | [`docs/features/cross_reference/database.md`](docs/features/cross_reference/database.md) |
| Visualization | [`docs/features/cross_reference/visualization.md`](docs/features/cross_reference/visualization.md) |
| Search engine | [`docs/features/cross_reference/search.md`](docs/features/cross_reference/search.md) |
| API server | [`src/cross_reference/api/server.py`](src/cross_reference/api/server.py) |
| Arc diagram | [`src/cross_reference/viz/arc_diagram.html`](src/cross_reference/viz/arc_diagram.html) |
| Search page | [`src/cross_reference/viz/search.html`](src/cross_reference/viz/search.html) |

---

## What is VerseNet?

VerseNet models the Bible as a **knowledge graph** using Neo4j — where verses, people, places, events, and cross-references are all connected entities that can be queried relationally. It makes two things possible that no traditional Bible software does:

1. **Search by entity** — search "Moses" and get a rich connected profile (774 verses, 7 life events, family tree, NT appearances) — not just a list of text matches

2. **Visualize connections** — see 343,555 cross-reference arcs spanning all 66 books of the Bible, from Genesis to Revelation

3. **Graph-grounded Q&A with citations** — ask natural-language questions and get answers grounded in retrieved graph evidence, with source citations and evidence strength labels

The base graph database was provided by the [viz.bible](https://viz.bible) project through Professor Araújo. VerseNet extends it with cross-references, a live API backend, a search engine, and an arc diagram visualization.

---

## Database

| Category | Nodes | Relationships |
|---|---|---|
| Scripture hierarchy | Testament (2), Book (66), Chapter (1,189), Verse (31,102) | CONTAINS |
| People & places | Person (3,069), Place (1,274), Event (395) | MENTIONS, DESCRIBES, PARTICIPATED_IN, BORN_IN, DIED_IN, CHILD_OF, PARENT_OF |
| Cross-references | — | CROSS_REF (343,555) with `votes`, `confidence`, and range properties |
| Reference | Dictionary (6,519), Year (266), PeopleGroup (20) | MEMBER_OF, WROTE |

**Total: 43,912 nodes · 431,547 relationships**

---

## Getting started

### Prerequisites

- Python 3.10+
- Neo4j Desktop with VerseNet database running

### Setup

```powershell
git clone https://github.com/Martin0101010101/VerseNet.git
cd VerseNet
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Run

```powershell
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

Then open http://127.0.0.1:8000 in your browser.

### Run tests

```powershell
python -m unittest discover -s tests -t .
```

The tests mock the database, so they need neither Neo4j nor a `.env` file.

### Build documentation

```powershell
.venv312\Scripts\activate
.venv312\Scripts\jb build docs/
start docs\_build\html\index.html
```

---

## Project structure

```
VerseNet/
├── docs/                              # Documentation site (Jupyter Book)
│   ├── intro.md · devlog.md · api.md · report.md · team.md · resources.md
│   ├── guide/                         # Getting started, architecture
│   ├── data/                          # Data model, cross-reference pipeline
│   ├── features/                      # Search, Q&A, arc diagram
│   ├── experiments/                   # 3D universe write-up
│   └── images/                        # Diagrams
├── notebooks/                         # Jupyter notebooks (planned)
├── src/cross_reference/
│   ├── api/
│   │   └── server.py                  # FastAPI backend
│   ├── cypher/
│   │   └── load_cross_refs.cypher     # Import queries
│   ├── data/                          # Raw data files
│   ├── scripts/
│   │   ├── clean_cross_refs.py        # Data cleaning (v1, superseded)
│   │   ├── export_verse_index.py      # Pipeline v2 step 1: export verse list
│   │   ├── clean_cross_refs_v2.py     # Pipeline v2 step 2: clean + validate
│   │   └── import_cross_refs_v2.py    # Pipeline v2 step 3: load into Neo4j
│   └── viz/
│       ├── arc_diagram.html           # Arc diagram
│       └── search.html                # Search engine
├── experiments/universe/            # 3D universe prototype (concept sketch)
├── requirements.txt
├── start_api.bat
└── README.md
```

---

## Inspiration

Inspired by [viz.bible](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison (Carnegie Mellon University) and Christoph Römhild (2007).
