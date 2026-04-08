# Welcome to VerseNet

VerseNet is a senior computer science project that models the Bible as a **knowledge graph** using Neo4j, and visualizes the connections between scriptures through an interactive arc diagram.

## Motivation

The Bible contains thousands of cross-references — verses that echo, quote, or respond to other verses across different books and centuries. Traditionally these connections are hidden in footnotes. VerseNet makes them **visible and explorable**.

Inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison and Christoph Römhild (2007), this project extends the idea into an **interactive, queryable system**.

## Project Goals

1. Build a Neo4j graph database modeling the full Biblical text and its metadata
2. Import ~63,000 cross-references as graph relationships
3. Visualize those relationships as an interactive arc diagram using D3.js
4. Document the entire process as a reproducible academic project

## Features (planned)

| Feature | Status |
|---|---|
| Neo4j schema design | Done |
| Cross-reference relationship (`CROSS_REF`) | In progress |
| Bulk import from OpenBible dataset | Planned |
| Arc diagram visualization (D3.js) | Planned |
| Interactive filtering | Planned |

## How to Use This Documentation

Navigate using the table of contents on the left. Each feature has its own section covering the database design, implementation, and visualization decisions.
