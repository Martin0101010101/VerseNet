# Project Report

> This page fulfills the CS/DATA 396/398 Senior Project report requirements.
> **Advisor:** Professor Araújo · **Evaluator:** Professor Arnold · **Institution:** Calvin University

> **Update (October 2026):** The figures below describe the project at Milestone 3 (spring 2026). The cross-reference data has since been rebuilt with a new cleaning pipeline: verse ranges are now kept and pairs with negative votes are excluded, giving **343,555** `CROSS_REF` relationships (previously 256,648) and **431,547** relationships in total. See [Cross-reference data](data/cross-references.md) and the [Dev log](devlog.md) for details.

---

## Title

**VerseNet — A Visual Neo4j-Based Bible Knowledge Network**

---

## Vision Statement

VerseNet is an interactive graph database platform that transforms the Bible from a linear text into a queryable, visual knowledge network. By modeling every verse, person, place, event, and cross-reference as connected nodes in a Neo4j graph database, VerseNet enables a fundamentally new kind of Biblical exploration — one where users can discover not just what the Bible says, but how it connects to itself across 66 books and 3,000 years of history. This project matters because every existing Bible tool stores scripture as flat text and answers only the question "does this passage contain your keyword?" VerseNet answers a richer question: "what is this entity connected to?" — surfacing relationships, genealogies, prophecy-fulfillment patterns, and thematic echoes that are invisible in traditional study tools.

---

## Background

### Prior work and competitors

The closest prior work is the **viz.bible cross-reference poster** created by Chris Harrison (Carnegie Mellon University) and Christoph Römhild in 2007. This visualization maps over 63,000 cross-references as a static arc diagram and is widely regarded as the most recognizable piece of data-driven Bible art. However, it is a fixed image — not queryable, not interactive, and not backed by a live database. The base graph database used in VerseNet was provided by the viz.bible project through Professor Araújo.

**Bible Gateway** (biblegateway.com) is the most widely used online Bible search tool. It stores scripture in relational SQL tables and supports keyword and phrase search across multiple translations. It has no graph structure, no entity profiles, and no relational queries across people, places, or events.

**YouVersion** has over 500 million downloads and supports 2,000+ Bible versions in 1,300 languages. It focuses on reading plans, community features, and daily engagement. Like Bible Gateway, it treats scripture as flat text with no graph layer.

**Logos Bible Software** is the most advanced academic Bible tool, offering commentaries, lexicons, Hebrew and Greek analysis, and semantic tagging. It is powerful but expensive, closed-source, and built on relational databases — not a graph. It cannot answer relational queries like "show me all people connected to the Exodus event."

**The fundamental gap** across all existing tools: none model the Bible as a knowledge graph. The creator of viz.bible himself listed "graph database migration" as a wish-list item on his website, writing: *"Graph databases help you trace relational paths... I want a similar knowledge graph of biblical data."* VerseNet builds exactly that.

### Key technologies

- **Neo4j** — the leading graph database, used to model Biblical entities and their relationships
- **FastAPI** — Python web framework for serving live data from Neo4j via REST API
- **D3.js / SVG** — used for the arc diagram visualization
- **MyST Markdown / Jupyter Book** — used for this documentation site
- **OpenBible cross-reference dataset** — 340,000 community-voted cross-reference pairs

---

## Normative and Ethical Considerations

The design norms referenced in this section are drawn from *Shaping a Digital World* (Chapter 4) as required by the CS 396/398 course.

### Transparency

**Risk of ignoring:** The graph structure encodes meaning — the direction of a `CROSS_REF` relationship implicitly claims that verse A references verse B. If these choices are hidden, users may treat the system as a neutral authority when it reflects specific scholarly decisions.

**Decision made:** All data sources are documented — the OpenBible dataset is community-voted and openly licensed. The `votes` property makes confidence levels explicit and visible to users. The data cleaning process is documented in full. (At Milestone 3 the cleaning step removed range references; negatively voted pairs were imported unflagged. The October 2026 pipeline keeps ranges and excludes negatively voted pairs.)

### Accuracy and Interpretive Neutrality

**Risk of ignoring:** Encoding relationships between verses can imply theological meaning. For example, linking Isaiah 7:14 to Matthew 1:23 as a "prophecy-fulfillment" connection reflects a specific Christian interpretive tradition.

**Decision made:** VerseNet uses the community-voted `votes` score from OpenBible rather than hand-curating theological connections. This grounds relationships in broad community consensus (OpenBible votes come from site users, not a scholarly panel) rather than individual interpretation. The system presents connections as data, not as theological conclusions.

### Stewardship

**Risk of ignoring:** A system modeling sacred scripture could be used to manipulate, misrepresent, or trivialize Biblical text — for example, using graph connections out of context to make verses appear to say things they don't.

**Decision made:** Every search result links directly to the full verse text, ensuring users always see the complete context. The system surfaces connections but does not interpret them — interpretation is left to the user.

### Privacy

**Risk of ignoring:** If VerseNet were deployed as a public web service, user search patterns (what topics they research, what questions they ask) could reveal sensitive personal or religious information.

**Decision made:** VerseNet currently runs locally with no user data collection. Any future deployment would need to consider a minimal-logging or no-logging policy for search queries.

---

## Success Criteria

### Criterion 1 — Graph database completeness

| Level | Definition |
|---|---|
| **Minimum** | Neo4j database contains all 31,102 verses with osisRef identifiers and at least one relationship type connecting verses to other entities |
| **Stretch** | Database contains 256,000+ CROSS_REF relationships with votes property, enabling cross-reference analysis and visualization |

**Result:** ✅ Stretch level achieved — 256,648 CROSS_REF relationships imported, each with a `votes` property.

### Criterion 2 — Query performance

| Level | Definition |
|---|---|
| **Minimum** | Standard entity lookup (find a person by name) completes in under 2 seconds |
| **Stretch** | Full cross-reference import of 340,000 rows completes in under 1 minute using index optimization |

**Result:** ✅ Stretch level achieved — with `verse_osisRef` index, the full import completed in **7 seconds**.

### Criterion 3 — Visualization

| Level | Definition |
|---|---|
| **Minimum** | A working arc diagram showing cross-reference connections between Bible books, with at least one interactive filter |
| **Stretch** | Fully dynamic visualization with book-level and verse-level views, OT/NT filtering, click-to-highlight, drill-down panels, and verse text popups — all backed by a live API |

**Result:** ✅ Stretch level achieved — arc diagram at `localhost:8000/arc` supports all stretch features.

### Criterion 4 — Search engine

| Level | Definition |
|---|---|
| **Minimum** | A search interface that returns verse results for keyword queries |
| **Stretch** | Multi-entity search across Person, Place, Event, Book, Dictionary, and Verse node types, with dynamic relationship discovery that automatically adapts when new relationships are added to the database |

**Result:** ✅ Stretch level achieved — search engine at `localhost:8000` queries all node types and uses schema-aware dynamic rendering.

---

## Approach and Implementation

### System architecture

The system has three layers:

```
Browser (HTML/SVG/JS)
        ↕  HTTP REST
FastAPI server (Python, port 8000)
        ↕  Bolt protocol
Neo4j graph database (port 7687)
```

**Neo4j** stores the full Biblical knowledge graph — 43,912 nodes and 344,640 relationships across 10 node types. All queries use Cypher, Neo4j's graph query language.

**FastAPI** (`src/cross_reference/api/server.py`) serves live data through REST endpoints. Key design decision: the `/api/entity/person/{name}` endpoint dynamically discovers all relationships for an entity at query time, so the API automatically adapts when the database grows.

**Frontend** consists of two HTML files served directly by FastAPI:
- `search.html` — the search engine homepage and entity profile viewer
- `arc_diagram.html` — the cross-reference arc diagram visualization

Both fetch from the API on every load — there is no hardcoded data anywhere in the frontend.

### Architecture diagram

```
┌─────────────────────────────────────────────────────────┐
│                    Browser (client)                      │
│                                                          │
│  ┌─────────────────┐      ┌───────────────────────────┐ │
│  │  search.html    │      │   arc_diagram.html        │ │
│  │  Search engine  │      │   Arc visualization       │ │
│  └────────┬────────┘      └──────────┬────────────────┘ │
└───────────┼──────────────────────────┼──────────────────┘
            │ HTTP GET                 │ HTTP GET
            ▼                          ▼
┌─────────────────────────────────────────────────────────┐
│              FastAPI server  (port 8000)                 │
│                                                          │
│  GET /           → search.html                          │
│  GET /arc        → arc_diagram.html                     │
│  GET /api/search → multi-entity search                  │
│  GET /api/entity → dynamic entity profiles              │
│  GET /api/cross-refs → cross-reference data             │
│  GET /api/verse  → verse text lookup                    │
└───────────────────────┬─────────────────────────────────┘
                        │ Bolt (neo4j://)
                        ▼
┌─────────────────────────────────────────────────────────┐
│              Neo4j graph database  (port 7687)           │
│                                                          │
│  Nodes:  43,912  (Verse, Person, Place, Event, ...)     │
│  Rels:   344,640 (CROSS_REF, MENTIONS, CONTAINS, ...)   │
└─────────────────────────────────────────────────────────┘
```

### Tech stack

| Layer | Technology | Purpose |
|---|---|---|
| Graph database | Neo4j 2026.x | Store and query Biblical knowledge graph |
| API backend | Python 3.13 + FastAPI | Serve live data to frontend |
| DB driver | neo4j Python driver | Execute Cypher queries from Python |
| Visualization | Vanilla JavaScript + SVG | Arc diagram rendering |
| Frontend | HTML5 + CSS | Search engine interface |
| Documentation | MyST Markdown + Jupyter Book | This documentation site |

### Development process

**Version control:** Git with GitHub. All code committed with descriptive messages. `.gitignore` excludes virtual environments, build artifacts, and sensitive config files.

**Environment management:** Two Python virtual environments — `.venv` (Python 3.13) for the FastAPI server, `.venv312` (Python 3.12) for Jupyter Book documentation (Python 3.13 removed the `imghdr` module required by Jupyter Book).

**Testing methodology:** Manual testing via Neo4j Browser for all Cypher queries before integration. API endpoints tested via `http://127.0.0.1:8000/docs` (FastAPI's auto-generated Swagger UI). Frontend tested in Chrome with network request monitoring via Claude Desktop's Chrome MCP integration.

**Key challenges faced:**

1. **Import performance** — the initial bulk import of 256,648 cross-references took 20–30 minutes without indexing. Solved by creating a `verse_osisRef` index on the `Verse` node before import, reducing import time to 7 seconds.

2. **Data cleaning** — the raw OpenBible dataset contained range references (`Col.1.16-Col.1.17`) that do not match individual verse nodes. Solved by writing a Python cleaning script that filters these out before import.

3. **Python version compatibility** — Jupyter Book 0.15.1 requires the `imghdr` module which was removed in Python 3.13. Solved by maintaining a separate Python 3.12 virtual environment for documentation builds.

4. **Browser CORS restrictions** — opening HTML files via `file:///` protocol blocked API calls. Solved by serving both HTML files directly through FastAPI, so all content shares the same origin (`localhost:8000`).

---

## Results

### Demo

The project produces two live interfaces accessible at `localhost:8000` when the FastAPI server is running:

**Search engine** (`localhost:8000`) — Users can search for any Biblical entity. Searching "Moses" returns a rich profile: 774 verses, 7 life events, family tree (Amram, Jochebed, Gershom, Eliezer), born in Egypt, wrote 230 chapters, with New Testament appearances in Acts, Hebrews, and John. Searching "apple" returns the Biblical dictionary definition (Hebrew `tappuah`, meaning fragrance) alongside the 5 verses containing the word.

**Arc diagram** (`localhost:8000/arc`) — Visualizes all 256,648 cross-reference connections across 66 books as arched curves on a baseline. Book-level view shows 2,364 aggregated connections; verse-level view shows individual verse pairs. Users can filter by OT-only, NT-only, or OT→NT connections, highlight a single book's connections by clicking, and drill down to see individual verse text.

### Evaluation

| Criterion | Minimum | Stretch | Achieved |
|---|---|---|---|
| Graph database completeness | ✅ | ✅ | Stretch |
| Query performance | ✅ | ✅ | Stretch |
| Visualization | ✅ | ✅ | Stretch |
| Search engine | ✅ | ✅ | Stretch |

All four success criteria were met at the stretch level.

---

## Possible Future Work

1. **Geographic map visualization** — 5,983 verses are already linked to Place nodes with real latitude/longitude coordinates. A D3.js choropleth or Leaflet.js map could show where Biblical events happened geographically.

2. **Genealogy tree explorer** — 1,785 `CHILD_OF` and `PARENT_OF` relationships already exist in the database. A D3.js tree layout could render interactive family trees from Adam to Jesus.

3. **Biblical timeline** — 395 Event nodes with `startDate` properties already exist. A horizontal timeline visualization could show the sequence of Biblical history.

4. **AI-grounded question answering** — An AI layer could sit on top of the graph database, answering questions like "what does the Bible say about forgiveness?" by querying the verified graph first, then explaining the results. Every answer would be traceable to specific verse nodes — avoiding hallucination.

5. **Public deployment** — Deploy the FastAPI backend on Railway or Render, the Neo4j database on AuraDB (free cloud tier), and the frontend on GitHub Pages — making VerseNet publicly accessible.

6. **Full-text search index** — Adding a Neo4j full-text index on `Verse.verseText` would enable fast substring and fuzzy search across all 31,102 verse texts.

---

## Conclusion

VerseNet successfully demonstrates that modeling the Bible as a graph database enables a qualitatively different kind of Biblical exploration — one based on relationships and connections rather than keyword matching. The project achieved all four success criteria at stretch level, producing a live search engine and arc diagram visualization backed by a Neo4j database with 43,912 nodes and 344,640 relationships.

The key technical contributions are: (1) importing and indexing 256,648 cross-reference relationships from the OpenBible dataset with a performance-optimized import pipeline; (2) building a schema-aware dynamic API that automatically adapts to new relationships added to the database; and (3) building two interactive frontends — a search engine and an arc diagram — that fetch live data from Neo4j on every request.

**Acknowledgements:** The base Neo4j graph database was provided by the viz.bible project through Professor Araújo. Cross-reference data from OpenBible.info (CC-BY license). Inspired by the viz.bible cross-reference poster by Chris Harrison and Christoph Römhild (2007).

**References:**

- Harrison, C., & Roemhild, C. (2007). Bible cross references gallery. viz.bible. https://viz.bible/bible-cross-references-gallery/
- OpenBible.info. (2026). Bible cross references dataset. https://www.openbible.info/labs/cross-references/
- Neo4j, Inc. (2024). Neo4j graph database. https://neo4j.com
- FastAPI. (2024). FastAPI documentation. https://fastapi.tiangolo.com
- Croegaert, A. (2011). Shaping a digital world. IVP Academic.
