# VerseNet

A Biblical knowledge graph and visualization project built with Neo4j and D3.js.

## Project Overview

VerseNet explores the interconnected nature of Biblical scripture through:
- A **Neo4j graph database** modeling verses, people, places, events, and cross-references
- An **arc diagram visualization** (inspired by viz.bible) showing cross-reference connections across all 66 books
- Interactive features allowing users to explore verse relationships visually

## Features (in progress)

- [x] Neo4j database schema (Testament → Book → Chapter → Verse)
- [x] Cross-reference relationship design (`CROSS_REF`)
- [ ] Bulk import of ~63,000 cross-references from OpenBible
- [ ] Arc diagram (D3.js)
- [ ] Interactive filtering by book, testament, or person

## Tech Stack

- **Database**: Neo4j (graph database)
- **Visualization**: D3.js
- **Documentation**: MyST Markdown (Jupyter Book)
- **Notebooks**: Jupyter

## Getting Started

See `docs/intro.md` for full setup instructions.
