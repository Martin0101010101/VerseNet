# 3D verse universe (experiment)

:::{warning}
A concept sketch, not part of the main app. The code lives in `experiments/universe/`.
:::

Built in September 2026 to explore the project's core question: can the Bible be presented as a **multi-dimensional space** instead of a linear text?

## What it does

`versenet_universe.html` shows all 31,102 verses as stars and morphs between four layouts:

| View | Layout |
|---|---|
| Canon | A helix in book order |
| Time | Positioned by year |
| Map | Positioned by the latitude and longitude of places mentioned |
| Meaning | Text similarity (TF-IDF → LSA → UMAP) |

Gold lines show cross-references with 5+ votes (85,599 links). Clicking a verse also shows possible "hidden connections" in violet.

## Known limitations

- Uses static data (Theographic JSON plus the cross-reference CSV), **not** the live Neo4j database or the API
- Showing all 31,102 verses at once is visually cluttered
- The Meaning view only captures surface wording
- The Map view can only place verses that mention a place
- The question box only works when opened as a Claude artifact

## What's worth keeping

The idea of laying out the same verses along several dimensions (canon, time, place, meaning) and switching between them. A future version should load a focused subgraph from the API instead of every verse.
