# Welcome to VerseNet

> **Quick links:** [Cross-reference overview](features/cross_reference/overview.md) · [Database design](features/cross_reference/database.md) · [Visualization](features/cross_reference/visualization.md)

VerseNet is a senior computer science project that models the Bible as a **knowledge graph** using Neo4j, and visualizes scripture connections through a live, interactive arc diagram.

---

## Motivation

The Bible contains hundreds of thousands of cross-references — verses that quote, echo, fulfill, or respond to other verses across different books and centuries. Traditionally these connections are buried in footnotes. VerseNet makes them **visible and explorable**.

Inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison and Christoph Römhild (2007), this project extends the idea into a **dynamic, queryable system** backed by a real graph database.

---

## Project Goals

1. Build a Neo4j graph database modeling the full Biblical text and its metadata
2. Import 256,648 cross-references as graph relationships (`CROSS_REF`)
3. Serve live data through a Python FastAPI backend
4. Visualize those relationships as an interactive arc diagram
5. Document the entire process as a reproducible academic project

---

## Current Status

| Feature | Status |
|---|---|
| Neo4j schema (Testament → Book → Chapter → Verse) | Done |
| People, places, events, dictionary nodes | Done |
| `CROSS_REF` relationship design | Done |
| OpenBible dataset import (256,648 relationships) | Done |
| `osisRef` index for fast lookups | Done |
| FastAPI backend serving live data | Done |
| Arc diagram visualization | Done |
| Jupyter notebook analysis | In progress |
| MyST documentation site | In progress |

---

## Database at a Glance

| Category | Nodes | Key Properties |
|---|---|---|
| Scripture | Testament (2), Book (66), Chapter (1,189), Verse (31,102) | osisRef, verseText |
| People & places | Person (3,069), Place (1,274), Event (395) | name, lat/lng |
| Reference | Dictionary (6,519), Year (266), PeopleGroup (20) | term, isoYear |

**Total: 43,912 nodes · 344,640 relationships · 256,648 CROSS_REF edges**

---

## Running the Project

### Prerequisites

- Python 3.10+ with `.venv` activated
- Neo4j Desktop running the VerseNet database

### Start the API

```powershell
cd VerseNet
.venv\Scripts\activate
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

Check it's working: [http://localhost:8000/api/health](http://localhost:8000/api/health)

### Open the visualization

```
src/cross_reference/viz/arc_diagram.html
```

Open this file in your browser — it will automatically fetch live data from the API.

---

## How to Use This Documentation

Use the table of contents on the left to navigate. Each feature has three pages:

- **Overview** — what the feature does and why
- **Database** — schema design and Cypher queries
- **Visualization** — how the data is rendered and explored
