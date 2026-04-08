# Cross-Reference Overview

## What is a Bible Cross-Reference?

A cross-reference is a link between two Bible verses that share a meaningful connection — a direct quotation, a parallel story, a fulfilled prophecy, or a shared theme.

For example:
- **Genesis 1:1** ("In the beginning...") is strongly linked to **John 1:1** ("In the beginning was the Word...")
- The longest connection spans from **Genesis** all the way to **Revelation**

## Why Model It as a Graph?

A graph database is the natural fit because:
- Verses are **nodes** — they already exist in the database
- Cross-references are **relationships** — a direct connection between two existing things
- Relationship **properties** (like `votes`) describe the strength of the connection
- Graph queries make it easy to find chains, clusters, and patterns

## Data Source

Cross-reference data comes from the **OpenBible cross-reference dataset**:
- URL: https://www.openbible.info/labs/cross-references/
- ~340,000 cross-reference pairs
- Each pair includes a `votes` score reflecting scholarly consensus
- Uses `osisRef` format (e.g. `Gen.1.1`) which matches our Neo4j Verse nodes exactly
- Free to use under Creative Commons Attribution License

## Relationship Design

```cypher
(v1:Verse)-[:CROSS_REF {votes: 40}]->(v2:Verse)
```

- **`CROSS_REF`** — the relationship type
- **`votes`** — confidence score from OpenBible (higher = stronger connection)
- Direction follows the reference (from the citing verse to the cited verse)
