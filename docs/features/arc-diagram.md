# Arc diagram

**Live at** <http://127.0.0.1:8000/arc> when the API is running.

All 66 books sit along a horizontal baseline, each **as wide as its chapter count** (Psalms widest, Obadiah narrowest). Cross-references are drawn as arcs between two points on the baseline.

## Two views

**Book level (default).** One arc per pair of books, summing every verse-level reference between them. Romans → 1 Peter, for example, is one arc representing 242 references and 5,687 votes. Pairs below the **minimum summed votes** (300 by default) are hidden.

**Verse level.** One arc per individual reference with at least the **minimum votes** (100 by default). To keep the browser responsive, at most the **1,000 strongest** are drawn.

:::{note}
Neither view draws all 343,555 references at once; both filter by votes. Lower the slider to see more, raise it to see only the strongest.
:::

## Reading the arcs

| Encoding | Meaning |
|---|---|
| Purple | OT → OT |
| Green | NT → NT |
| Amber | OT → NT (often quotation or prophecy) |
| Thicker, brighter | More votes |

The amber OT → NT arcs span the greatest distance and form the tall arches that make the diagram striking.

## Interactions

| Action | Result |
|---|---|
| Book / verse toggle | Switch views |
| Minimum votes slider | Re-fetch from Neo4j with the new threshold |
| All / OT / NT / NT→OT | Filter by testament. NT→OT: cross-references listed under a New Testament verse that point to the Old (until 2026-12-08 the button was OT→NT, the other direction) |
| Click a book | Show only that book's arcs |
| Hover an arc | Books or verses and vote count |
| Click an arc (book view) | Drill down to the top verse pairs |
| Click a verse pair | Show both verses' text |
| ↺ Refresh | Re-fetch all data |

## Data

| Endpoint | Returns |
|---|---|
| `GET /api/books` | The 66 books with chapter counts and testament |
| `GET /api/cross-refs/books?min_votes=300` | Book pairs with summed votes |
| `GET /api/cross-refs/verses?min_votes=100` | Up to 1,000 verse pairs |
| `GET /api/verse/{osisRef}` | Verse text for the popup |

Built with vanilla JavaScript and SVG. Everything is fetched live, so new `CROSS_REF` edges show up after a refresh.
