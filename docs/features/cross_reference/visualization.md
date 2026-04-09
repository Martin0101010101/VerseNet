# Visualization

> **See also:** [Cross-reference overview](overview.md) · [Database design](database.md) · [Live visualization](../../src/cross_reference/viz/arc_diagram.html)

---

## Arc Diagram

The cross-reference visualization is an **arc diagram** — a technique where:

- All 66 Bible books are laid out along a horizontal baseline
- Each book's **width is proportional to its chapter count** (Psalms is widest, Obadiah is narrowest)
- Cross-references are drawn as **arched lines** connecting two points on the baseline
- **Arc color** encodes the testament relationship (OT→OT, NT→NT, or OT→NT)
- **Arc thickness** encodes the `votes` score — stronger connections appear thicker

---

## Book-level vs Verse-level Views

The visualization supports two modes that answer different questions:

### Book level (default)

One arc per **book pair** — all verse-to-verse connections between two books are aggregated into a single arc. The arc's thickness reflects the **sum of all votes** between those books.

```
Romans → 1 Peter  (one arc, total votes: 4,850)
  ↑ collapses 187 individual verse pairs into one visual element
```

This gives the **big picture** — which books talk to each other the most.

### Verse level

One arc per **verse pair** — each individual cross-reference connection gets its own arc. This reveals the specific verses driving the connections.

```
Rom.8.29  →  1Pet.1.20    votes: 577
Rom.12.2  →  1Pet.1.14    votes: 567
Rom.8.28  →  1Pet.5.10    votes: 563
...184 more individual arcs...
```

This shows **exactly which verses** are connected and how strongly.

:::{note}
The verse-level view is filtered by `min_votes` to avoid overwhelming the browser. The slider controls how many arcs are shown — higher = fewer but stronger connections.
:::

---

## Architecture

The visualization is **fully dynamic** — it fetches live data from the API on every load and every slider change:

```
arc_diagram.html  →  FastAPI (localhost:8000)  →  Neo4j (localhost:7687)
     browser              server.py                  graph database
```

When you add new `CROSS_REF` relationships to Neo4j, click **↺ Refresh** in the visualization and they appear immediately — no code changes needed.

---

## API Endpoints

| Endpoint | Returns | Used by |
|---|---|---|
| `GET /api/books` | All 66 books with chapter counts and testament | Book baseline |
| `GET /api/cross-refs/books?min_votes=300` | Book pairs with summed votes and pair count | Book-level view |
| `GET /api/cross-refs/verses?min_votes=100` | Individual verse pairs with vote counts | Verse-level view |
| `GET /api/verse/{osisRef}` | Verse text for a single verse | Verse popup |
| `GET /api/health` | API + Neo4j connection status | Diagnostics |

---

## Running the Visualization

**Step 1 — Activate your virtual environment:**
```powershell
cd C:\path\to\VerseNet
.venv\Scripts\activate
```

**Step 2 — Start the API server:**
```powershell
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

Or double-click `start_api.bat`.

**Step 3 — Verify the API is working:**

Open [http://localhost:8000/api/health](http://localhost:8000/api/health) — you should see:
```json
{"status": "ok", "neo4j": "connected"}
```

**Step 4 — Open the visualization:**
```
src/cross_reference/viz/arc_diagram.html
```

Open this file directly in your browser. It will automatically connect to the API.

---

## Interactive Features

| Action | Result |
|---|---|
| **Book level / Verse level toggle** | Switch between aggregated and individual views |
| **Min votes slider** | Filter connections by strength — re-fetches from Neo4j live |
| **All / OT / NT / OT→NT buttons** | Filter by testament relationship |
| **Click a book bar** | Highlight only that book's connections |
| **Hover an arc** | Tooltip shows books/verses and vote count |
| **Click an arc (book view)** | Drill-down panel shows top verse pairs |
| **Click a verse pair** | Popup shows actual verse text from the database |
| **↺ Refresh button** | Re-fetches all data from Neo4j |

---

## Color Coding

| Color | Testament relationship | Example |
|---|---|---|
| Purple | OT → OT | Psalms → Isaiah |
| Green | NT → NT | Romans → Ephesians |
| Amber | OT → NT | Isaiah → Acts (prophecy fulfilled) |
| Brighter / thicker | Higher votes | Stronger connection |

The OT→NT arcs (amber) are visually the most dramatic — they span the greatest distances across the baseline, creating the tallest arches. This is what makes the original viz.bible poster so striking.

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Visualization | Vanilla JS + SVG | Arc rendering, interaction |
| API | Python FastAPI | Serve live data from Neo4j |
| DB driver | neo4j Python driver | Query execution |
| Database | Neo4j | Graph storage and queries |
