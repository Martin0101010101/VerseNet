# VerseNet

**VerseNet turns the Bible from a linear text into a connected, explorable knowledge graph.**

Every verse, person, place, event and cross-reference is a node or relationship in a Neo4j graph database. Instead of asking *"which passages contain this word?"*, VerseNet asks *"what is this connected to?"*: genealogies, places, events and the cross-references that tie 66 books together.

VerseNet is a CS 396/398 senior project at [Calvin University](https://computing.calvin.edu/), advised by Professor Araújo. It is inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison and Christoph Römhild (2007).

---

## At a glance

| | |
|---|---|
| **Graph** | 43,912 nodes · 431,547 relationships |
| **Cross-references** | 343,555 verse-to-verse links from OpenBible.info |
| **Interfaces** | Bible reader with a filtered focus graph and paths between nodes · arc diagram |
| **Stack** | Neo4j · FastAPI (Python) · vanilla JavaScript + SVG |
| **Status** | Active: see the [Dev log](devlog.md) for the latest work |

---

## What's built

| Feature | Status | Page |
|---|---|---|
| Neo4j knowledge graph | Done | [Data model](data/data-model.md) |
| Cross-reference data pipeline (v2) | Done | [Cross-references](data/cross-references.md) |
| Reader with a filtered focus graph (about 9 connections per node) | Done | [Reader and focus graph](features/reader.md) |
| Path between two nodes ("Connect to…") | Done | [Reader and focus graph](features/reader.md) |
| Full-text search across all node types, inside the reader | Done | [Search engine](features/search.md) |
| Graph-grounded Q&A with citations | Retired November 2026, replaced by the path between two nodes | [Q&A](features/qa.md) |
| Arc diagram visualization | Done | [Arc diagram](features/arc-diagram.md) |
| Public Bible dictionary search (runs in the browser) | Done | [Dictionary search](features/dictionary.md) |
| REST API (16 endpoints) | Done | [API reference](api.md) |
| 3D "verse universe" prototype | Experimental | [3D universe](experiments/universe.md) |

---

## Where to start

- **Just want to try something?** Open the <a href="dictionary/index.html">Bible dictionary search</a>. It works right here, with no setup.

- **New here?** Read [Architecture](guide/architecture.md) for how the pieces fit together.
- **Want to run it?** Follow [Getting started](guide/getting-started.md).
- **Grading or reviewing?** The [Project report](report.md) covers the course requirements, and the [Dev log](devlog.md) shows how the project evolved.
