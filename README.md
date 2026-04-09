# VerseNet

> A Biblical knowledge graph and interactive arc diagram visualization — senior CS project

[![Documentation](https://img.shields.io/badge/docs-MyST-blue)](docs/intro.md)
[![Neo4j](https://img.shields.io/badge/database-Neo4j-green)](https://neo4j.com)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-teal)](https://fastapi.tiangolo.com)

---

## Quick Links

| | Link |
|---|---|
| Documentation site | [`docs/intro.md`](docs/intro.md) |
| Arc diagram visualization | [`src/cross_reference/viz/arc_diagram.html`](src/cross_reference/viz/arc_diagram.html) |
| API server | [`src/cross_reference/api/server.py`](src/cross_reference/api/server.py) |
| Cross-reference overview | [`docs/features/cross_reference/overview.md`](docs/features/cross_reference/overview.md) |
| Database design | [`docs/features/cross_reference/database.md`](docs/features/cross_reference/database.md) |
| Visualization design | [`docs/features/cross_reference/visualization.md`](docs/features/cross_reference/visualization.md) |

---

## What is VerseNet?

VerseNet models the Bible as a **knowledge graph** using Neo4j and visualizes scripture cross-references as an interactive arc diagram. It is inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison and Christoph Römhild (2007), extended into a fully dynamic, queryable system.

The database contains **43,912 nodes** and **344,640 relationships** including **256,648 cross-reference connections** across all 66 books.

---

## Features

- [x] Neo4j graph database — Testament → Book → Chapter → Verse hierarchy
- [x] People, places, events, and dictionary nodes
- [x] 256,648 cross-reference relationships imported from OpenBible
- [x] FastAPI backend serving live data from Neo4j
- [x] Interactive arc diagram with book-level and verse-level views
- [x] Filter by OT only / NT only / OT→NT connections
- [x] Click any arc to drill down to individual verse pairs
- [x] Click any verse pair to see the actual verse text
- [ ] Jupyter notebook analysis
- [ ] MyST documentation site

---

## Tech Stack

| Layer | Technology |
|---|---|
| Database | Neo4j |
| API | Python FastAPI + uvicorn |
| Visualization | Vanilla JS + SVG |
| Documentation | MyST Markdown (Jupyter Book) |
| Notebooks | Jupyter |

---

## Getting Started

### Prerequisites

- Python 3.10+
- Neo4j Desktop (with VerseNet database running)
- A modern web browser

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/versenet.git
cd versenet
```

### 2. Set up the virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Mac/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Neo4j

Make sure your Neo4j database is running. The default connection settings are in `src/cross_reference/api/server.py`:

```
URI:      neo4j://127.0.0.1:7687
Username: neo4j
Password: (your password)
```

You can also set these as environment variables:

```bash
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=yourpassword
```

### 5. Start the API server

```bash
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

Or double-click `start_api.bat` on Windows.

Verify it works by opening: http://localhost:8000/api/health

### 6. Open the visualization

Open this file in your browser:

```
src/cross_reference/viz/arc_diagram.html
```

---

## Project Structure

```
VerseNet/
├── docs/                              # MyST documentation
│   ├── _config.yml
│   ├── _toc.yml
│   ├── intro.md
│   └── features/cross_reference/
│       ├── overview.md
│       ├── database.md
│       └── visualization.md
├── notebooks/                         # Jupyter notebooks
│   └── cross_reference/
├── src/
│   └── cross_reference/
│       ├── api/
│       │   └── server.py              # FastAPI backend
│       ├── cypher/
│       │   └── load_cross_refs.cypher # Import queries
│       ├── data/                      # Raw data files
│       └── viz/
│           └── arc_diagram.html       # Visualization
├── requirements.txt
├── start_api.bat                      # Windows quick-start
└── README.md
```

---

## Data Source

Cross-reference data from [OpenBible.info](https://www.openbible.info/labs/cross-references/) — ~340,000 pairs under Creative Commons Attribution License.

---

## Inspiration

Inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison (Carnegie Mellon University) and Christoph Römhild (2007).
