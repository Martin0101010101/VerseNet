# Cross-Reference Overview

> **See also:** [Database design](database.md) · [Visualization](visualization.md) · [OpenBible dataset](https://www.openbible.info/labs/cross-references/)

---

## What is a Bible Cross-Reference?

A cross-reference is a link between two Bible verses that share a meaningful connection. There are three main types:

**1. Direct quotation** — a NT author quotes OT text word for word:
```
Isaiah 44:3  →  Acts 2:17   (votes: 881)
"I will pour my spirit       "I will pour out of my Spirit
 upon thy seed..."            upon all flesh..."
```

**2. Prophecy fulfilled** — an OT prediction and its NT fulfillment:
```
Isaiah 7:14  →  Matthew 1:23   (votes: 180)
"Behold a virgin              "...that it might be fulfilled
 shall conceive..."            which was spoken by Isaiah..."
```

**3. Thematic echo** — the same concept expressed in different books:
```
Isaiah 41:10  →  Philippians 4:13   (votes: 434)
"I will strengthen thee;       "I can do all things through
 I will help thee..."           Christ which strengtheneth me."
```

---

## Why Model It as a Graph?

A graph database is the natural fit because:

- Verses are **nodes** — they already exist in the database
- Cross-references are **relationships** — a direct connection between two existing things
- Relationship **properties** (like `votes`) describe the strength of each connection
- Graph queries make it easy to find chains, clusters, and patterns across the whole Bible

---

## The `votes` Score

Each cross-reference has a `votes` integer property from the OpenBible community voting system. Users browse verse connections and vote them up or down based on how meaningful they find each link.

| Votes range | Meaning |
|---|---|
| 500+ | Extremely well-known connection, widely cited |
| 200–500 | Strong, clear connection |
| 50–200 | Moderate connection |
| 1–50 | Loose or debatable connection |
| Negative | Community voted it as irrelevant |

The visualization uses `votes` to control **arc thickness** — stronger connections appear as thicker, more prominent arcs.

---

## Book-level vs Verse-level Connections

The visualization supports two views:

**Book level** — all verse pairs between two books are collapsed into one arc:
```
Romans → 1 Peter:
  187 verse pairs  ×  individual votes  =  4,850 total votes (one thick arc)
```

**Verse level** — each verse pair gets its own arc:
```
Rom.8.29  →  1Pet.1.20    votes: 577
Rom.12.2  →  1Pet.1.14    votes: 567
Rom.8.28  →  1Pet.5.10    votes: 563
...184 more pairs...
```

Book level gives the big picture; verse level shows individual connections.

---

## Data Source

Cross-reference data comes from the **OpenBible cross-reference dataset**:

- URL: [https://www.openbible.info/labs/cross-references/](https://www.openbible.info/labs/cross-references/)
- ~340,000 raw cross-reference pairs (tab-separated)
- After cleaning (removing ranges and comment rows): **256,648 imported**
- Uses `osisRef` format (e.g. `Gen.1.1`) matching Neo4j Verse nodes exactly
- Licensed under Creative Commons Attribution

---

## Relationship Design

```cypher
(v1:Verse)-[:CROSS_REF {votes: 40}]->(v2:Verse)
```

| Property | Type | Description |
|---|---|---|
| `votes` | Integer | Community confidence score from OpenBible |

Direction follows the reference: from the citing verse to the cited verse.
