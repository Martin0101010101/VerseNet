# Arc Diagram Visualization

> **See also:** [Overview](overview.md) · [Database design](database.md) · [Search engine](search.md)
> **Live at:** http://127.0.0.1:8000/arc

---

## What it shows

The arc diagram visualizes all 256,648 cross-reference connections across the 66 books of the Bible:

- All 66 books laid out along a horizontal baseline
- Each book's **width is proportional to its chapter count** (Psalms is widest, Obadiah is narrowest)
- Cross-references drawn as **arched curves** connecting two points on the baseline
- **Arc color** encodes the testament relationship
- **Arc thickness** encodes the `votes` score — stronger connections appear thicker

---

## Two display modes

### Book level (default)

One arc per **book pair** — all verse connections between two books aggregated into one arc. The thickness reflects the **sum of all votes**.

```
Romans → 1 Peter  (one arc, total votes: 4,850)
  ↑ collapses 187 individual verse pairs
```

This gives the **big picture** — which books talk to each other the most.

### Verse level

One arc per **verse pair** — each individual cross-reference gets its own arc.

```
Rom.8.29  →  1Pet.1.20    votes: 577
Rom.12.2  →  1Pet.1.14    votes: 567
...184 more individual arcs...
```

This shows exactly which verses are connected and how strongly.

:::{note}
The verse-level view is filtered by `min_votes` to avoid overwhelming the browser. Slide to a higher value to see fewer but stronger connections.
:::

---

## Architecture

The visualization is **fully dynamic** — it fetches live data from the API on every load:

```
arc_diagram.html  →  FastAPI (:8000)  →  Neo4j (:7687)
     browser           server.py          graph database
```

When you add new `CROSS_REF` relationships to Neo4j, click **↺ Refresh** and they appear immediately.

---

## API endpoints used

| Endpoint | Returns |
|---|---|
| `GET /api/books` | All 66 books with chapter counts and testament |
| `GET /api/cross-refs/books?min_votes=300` | Book pairs with summed votes |
| `GET /api/cross-refs/verses?min_votes=100` | Individual verse pairs |
| `GET /api/verse/{osisRef}` | Verse text for popup |

---

## Running it

```powershell
.venv\Scripts\activate
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

Then open: **http://127.0.0.1:8000/arc**

---

## Interactive features

| Action | Result |
|---|---|
| Book level / Verse level toggle | Switch between aggregated and individual views |
| Min votes slider | Filter connections — re-fetches from Neo4j live |
| All / OT / NT / OT→NT buttons | Filter by testament relationship |
| Click a book bar | Highlight only that book's connections |
| Hover an arc | Tooltip shows books/verses and vote count |
| Click an arc (book view) | Drill-down panel shows top verse pairs |
| Click a verse pair | Popup shows actual verse text from database |
| ↺ Refresh button | Re-fetches all data from Neo4j |

---

## Color coding

| Color | Testament relationship | Example |
|---|---|---|
| Purple | OT → OT | Psalms → Isaiah |
| Green | NT → NT | Romans → Ephesians |
| Amber | OT → NT | Isaiah → Acts (prophecy fulfilled) |
| Thicker / brighter | Higher votes | Stronger connection |

The OT→NT arcs (amber) span the greatest distances — these are the tall dramatic arches that make the visualization striking.

---

## Tech stack

| Layer | Technology |
|---|---|
| Visualization | Vanilla JavaScript + SVG |
| API | Python FastAPI |
| Database driver | neo4j Python driver |
| Database | Neo4j |
