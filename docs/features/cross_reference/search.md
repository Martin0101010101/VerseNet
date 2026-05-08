# Search Engine

> **See also:** [Overview](overview.md) · [Database design](database.md) · [Visualization](visualization.md)
> **Live at:** http://127.0.0.1:8000

---

## What it does

The VerseNet search engine lets users explore the Bible knowledge graph by searching for any person, place, event, book, dictionary term, or verse. Unlike traditional Bible keyword search, it returns **connected entity profiles** — everything the graph database knows about that subject.

---

## How it works

When a user searches "Moses":

1. Frontend sends `GET /api/search?q=Moses` to the API
2. API queries **all node types simultaneously** — Person, Place, Event, Book, Dictionary, Verse
3. Results are grouped by type and ranked (exact matches first)
4. User clicks a result to load the full entity profile
5. Entity profile endpoint **dynamically discovers all relationships** for that entity
6. Frontend renders a card for each relationship type automatically

---

## Dynamic relationship discovery

The core design principle — the search engine **never hardcodes relationship types**. Instead it asks the database first:

```cypher
MATCH (p:Person {name: "Moses"})-[r]->(connected)
RETURN type(r) AS relationship,
       labels(connected)[0] AS node_type,
       count(*) AS count
ORDER BY count DESC
```

This returns whatever relationships exist. The frontend renders a card for each one. When new relationships are added to Neo4j, they automatically appear — **no code changes needed**.

---

## What a search returns

Searching "Moses" returns:

```
PERSON                         1 result
  Moses — 774 verses, 7 events, born in Egypt
  → Life events (PARTICIPATED_IN)
  → Parents (CHILD_OF): Amram, Jochebed
  → Children (PARENT_OF): Gershom, Eliezer
  → Born in (BORN_IN): Egypt
  → Wrote (WROTE): 230 chapters
  → Appears most in: Exodus (255), Numbers (216)...
  → NT appearances: Acts, Hebrews, John...

VERSES                         10 results
  Exod.2.10  "...she called his name Moses..."
  Exod.2.11  "...when Moses was grown..."
  ...
```

Searching "apple" returns:

```
DICTIONARY                     1 result
  Apple — (Heb. tappuah, "fragrance") Probably apricot...

VERSES                         5 results
  Deut.32.10  "kept him as the apple of his eye"
  Ps.17.8     "Keep me as the apple of the eye"
  ...
```

---

## Disambiguation

For names with multiple people (e.g. Zechariah = 26 people), the search engine:

- Shows a disambiguation panel if people have meaningful descriptions
- Shows a simple notice ("26 people share this name") if descriptions are missing
- Always shows the most prominent person by default

---

## API endpoints

| Endpoint | Description |
|---|---|
| `GET /api/search?q=Moses` | Multi-entity search across all node types |
| `GET /api/entity/person/{name}` | Full person profile with dynamic relationships |
| `GET /api/entity/place/{name}` | Full place profile |
| `GET /api/entity/event/{title}` | Full event profile |
| `GET /api/schema/relationships` | All relationship types in the database |
| `POST /api/qa/ask` | Graph-grounded Q&A with citations and evidence confidence |

---

## Recent implementation update: graph-grounded Q&A

The search page now includes a **Graph-grounded Q&A panel** that answers user questions using Neo4j retrieval first, then returns a cited answer.

### What was implemented

1. **New backend endpoint** — `POST /api/qa/ask` in `src/cross_reference/api/server.py`
2. **Intent routing** — classifies questions into `entity_lookup`, `thematic_lookup`, `path_lookup`, or `mixed`
3. **Evidence retrieval** — pulls verse, entity, and path evidence from Neo4j using Cypher templates
4. **Citation output** — each answer returns structured citations with reference, snippet, source node ID, and path detail (when available)
5. **Insufficient-evidence fallback** — returns a safe low-confidence response instead of fabricating claims
6. **Frontend integration** — Q&A input, ask button, loading state, confidence display, and clickable verse citations in `src/cross_reference/viz/search.html`

### Reliability fixes completed

1. **Lowercase query fallback** — questions like "how is moses connected to jesus" now resolve entities via keyword fallback
2. **Shortest path same-node guard** — avoids Neo4j `shortestPath` failures when start/end nodes are the same
3. **Path retrieval fail-safe** — path-query errors no longer crash the whole Q&A response
4. **Rate limiting** — basic per-client throttling added for `POST /api/qa/ask` to prevent abuse

### Score UX improvements completed

Citation scores are now translated into user-facing labels:

- `strong evidence`
- `moderate evidence`
- `weak evidence`

Each citation includes a short explanation of why it received that evidence level.

### Test coverage added

`tests/test_api.py` now includes Q&A tests for:

1. Success response with citations
2. Insufficient-evidence response
3. Rate-limit response (`429`)
4. Lowercase path question fallback
5. `shortestPath` failure handling

---

## Extending for new relationships

When you add a new relationship to Neo4j (e.g. `(Person)-[:HEALED]->(Person)`):

**Step 1** — Add a display name to `REL_DISPLAY` in `server.py`:

```python
"HEALED": {"label": "People healed", "icon": "✚"}
```

**Step 2** — That's it. The search engine automatically shows a "People healed" card on relevant entity pages.

---

## Running it

```powershell
.venv\Scripts\activate
uvicorn src.cross_reference.api.server:app --reload --port 8000
```

Then open: **http://127.0.0.1:8000**
