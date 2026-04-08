# Visualization

## Arc Diagram

The cross-reference visualization is an **arc diagram** — a technique where:
- All 66 Bible books are laid out along a horizontal baseline
- Each book's width is proportional to its number of chapters
- Cross-references are drawn as arched lines connecting two points on the baseline
- Line color encodes the canonical distance between the two books
- Line thickness encodes the `votes` score (stronger references = thicker arcs)

## Inspiration

This design is inspired by the [viz.bible cross-reference poster](https://viz.bible/bible-cross-references-gallery/) by Chris Harrison (Carnegie Mellon University) and Christoph Römhild, created in 2007.

## Tech Stack

- **D3.js** — arc rendering, scales, interaction
- **Neo4j** — data source via Cypher queries
- **HTML/CSS** — layout and controls

## Key D3 Concepts Used

| Concept | Purpose |
|---|---|
| `d3.scaleLinear()` | Map book lengths to pixel widths |
| `d3.scaleSequential()` | Map canonical distance to arc color |
| SVG `<path>` with quadratic bezier | Draw smooth arcs |
| `d3.select().on('mouseover')` | Hover interactions |

## Source File

See `src/cross_reference/viz/arc_diagram.js` for the implementation.
