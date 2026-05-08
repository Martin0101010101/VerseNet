# Welcome to VerseNet

VerseNet is a senior computer science project that transforms the Bible from a linear text into a queryable, visual knowledge network. By modeling every verse, person, place, event, and cross-reference as connected nodes in a Neo4j graph database, VerseNet enables a fundamentally new kind of Biblical exploration — one where users can discover not just what the Bible says, but how it connects to itself across 66 books and 3,000 years of history.

Every existing Bible tool stores scripture as flat text and answers only one question: *"does this passage contain your keyword?"* VerseNet answers a richer question: *"what is this entity connected to?"* — surfacing relationships, genealogies, prophecy-fulfillment patterns, and thematic echoes that are invisible in traditional study tools. The project is inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison and Christoph Römhild (2007), whose creator himself wished for exactly this: a graph database layer over Biblical data.

VerseNet was built as a CS 396 Senior Project at [Calvin University](https://computing.calvin.edu/). The base Neo4j graph database was provided by Professor Araújo, who also connected the project to the OpenBible cross-reference dataset. The result is a live search engine and interactive arc diagram backed by a Neo4j database with 43,912 nodes, 344,640 relationships, and 256,648 cross-reference connections spanning all 66 books of the Bible.

---

## What is built

| Feature | Status | URL |
|---|---|---|
| Neo4j graph database (43,912 nodes, 344,640 relationships) | Done | — |
| 256,648 CROSS_REF relationships imported | Done | — |
| FastAPI backend (live Neo4j queries) | Done | `localhost:8000/api/` |
| Search engine (people, places, events, verses, dictionary) | Done | `localhost:8000` |
| Arc diagram visualization (256K connections) | Done | `localhost:8000/arc` |
| MyST documentation site | In progress | `docs/_build/html` |
| Jupyter notebook analysis | Planned | `notebooks/` |

---

## Database at a glance

| Category | Nodes | Key properties |
|---|---|---|
| Scripture | Testament (2), Book (66), Chapter (1,189), Verse (31,102) | osisRef, verseText |
| People & places | Person (3,069), Place (1,274), Event (395) | name, lat/lng |
| Reference | Dictionary (6,519), Year (266), PeopleGroup (20) | term, isoYear |

**Total: 43,912 nodes · 344,640 relationships · 256,648 CROSS_REF edges**

---

## Running the project

### Prerequisites

- Python 3.10+ with `.venv` activated
- Neo4j Desktop running the VerseNet database

### Start everything

```powershell
cd C:\Users\luckylaptop\CSproject\VerseNet
.venv\Scripts\activate
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

### Open in browser

| Page | URL |
|---|---|
| Search engine | http://127.0.0.1:8000 |
| Arc diagram | http://127.0.0.1:8000/arc |
| API health check | http://127.0.0.1:8000/api/health |
| API docs (auto-generated) | http://127.0.0.1:8000/docs |

---

## How to use this documentation

Use the table of contents on the left to navigate. Each feature has its own pages covering database design, implementation details, and visualization decisions.
