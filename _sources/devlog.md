# Dev log

What changed, why, and what's next. Newest first.

:::{note}
Entries before October 2026 were reconstructed from project notes and file history, so their dates are approximate.
:::

---

## 2026-11-04 · Search engine fixes

**What I did**
- Fixed same-named people and places: search results, links and profiles now use each node's unique `slug`. Searching *Jesus* used to open Jesus called Justus (Colossians 4:11, mentioned once); it now opens Jesus Christ (1,831 verses). A profile such as *John* used to mix the verses of all four Johns; each now shows only its own, plus a list of everyone with that name
- Replaced substring search with Neo4j full-text indexes: whole words, several words, English stemming, typo tolerance, and ranking by relevance and importance ([details](features/search.md))
- Added `tools/search_indexes.py` and made the Aura migration recreate the indexes
- Tests: 13 → 27, plus a browser test of the search page; checked live against the real API and database
- Fixed a crash on every person page introduced during the change (caught in live testing; regression test added)

**Before → after**

| Query | Before | After |
|---|---|---|
| `Jesus` | Opened a 1-verse person | Jesus Christ first |
| `eve` | 4,346 verses (*evening*, *ever*…) | Eve, and the 4 verses about her |
| `faith hope` | 0 results | 9 verses, 1 Corinthians 13:13 first |
| `in the beginning` | Unordered | Genesis 1:1, John 1:1 |
| `glbeah` (typo) | Nothing | Gibeah |
| `shepherd` | Genesis first | John 10:11, Ezekiel 34:2, Psalm 23:1 |

**Next**
- Make verses clickable to show their cross-references
- Deploy the API to Google Cloud Run

---

## 2026-11-03 · Database deployed online

**What I did**
- Created a Neo4j AuraDB Free instance (`VerseNet`, `2657bd1b`)
- Wrote `tools/migrate_to_aura.py`, which copies the local graph to Aura, creates the API's indexes and verifies every count
- Ran the first sync: 43,912 nodes and 298,118 relationships in 91 seconds, all counts verified ([details](guide/deployment.md))

**Why**
- So the project can be used online, not only on my laptop
- AuraDB Free caps relationships at 400,000 and the full graph has 431,547, so the online copy keeps only cross-references with 3 or more votes (210,126 of 343,555). Everything else is copied unchanged

**Next**
- Deploy the API to Google Cloud Run and point it at Aura
- Add a setting so the local API can mirror the online vote filter, plus a script that compares local and online query results

---

## 2026-10-28 · Cross-reference rebuild and project cleanup

**What I did**
- Rebuilt the cross-reference data with a new three-step pipeline: `export_verse_index.py` → `clean_cross_refs_v2.py` → `import_cross_refs_v2.py` ([details](data/cross-references.md))
- Added `GET /api/cross-refs/verse/{osisRef}`: every cross-reference for one verse, filterable by confidence and direction
- Gave each `CROSS_REF` edge a `confidence` level (`low` / `medium` / `high`) and range properties (`isRange`, `rangeEnd`, `rangeSize`)
- Moved the 3D universe prototype to `experiments/universe/`
- Made the API importable without a `.env` file (tests no longer need a database), replaced the deprecated `on_event` shutdown hook, and added tests for the new endpoint (13 tests pass)
- Restructured this documentation site and added this dev log
- Published a [Bible dictionary search](features/dictionary.md) that runs entirely in the browser: 3,964 Easton's entries with 23,625 linked scripture references, the first part of VerseNet anyone can use on the public site
- Found that the source dictionary data already links 2,663 entries to specific people and places, but the Neo4j import dropped those fields

**Why**
- The original cleaning script skipped every verse-range reference (e.g. `Gen.1.1 → John.1.1-John.1.3`): 88,150 rows, about a quarter of the dataset
- 1,033 negatively voted pairs (ones OpenBible users marked as wrong) had been imported without any flag
- There was no way to ask the most basic study question: "what does this one verse connect to?"

**Before → after**

| | Before | After |
|---|---|---|
| `CROSS_REF` edges | 256,648 | **343,555** |
| Range references | 0 (dropped) | **87,939** |
| Negatively voted pairs | 1,033, unflagged | **0** (excluded, logged in a rejects file) |
| Properties per edge | 1 (`votes`) | **12** |
| Total relationships | 344,640 | **431,547** |

**Audit findings still open**
- 6,519 `Dictionary` nodes have no relationships; their verse links exist only inside their text
- A few nodes have no connections: `Pharisees`, `Nation of Israel`, `Disciples of John`, and 2 people
- `server.py` (about 1,400 lines) should be split into route modules

**Next**
- Make verses in the search page clickable to show their cross-references
- Connect `Dictionary` nodes to the verses they cite
- Add screenshots to these docs

---

## 2026-09-27 · Restart and 3D universe prototype

**What I did**
- Restarted the project after the summer break
- Built a 3D prototype that shows all 31,102 verses as stars, with four switchable layouts: canon order, time, map and meaning ([details](experiments/universe.md))

**Why**
- To explore the core question behind the project: can the Bible be presented as a multi-dimensional space rather than a linear text?
- Prepared for a meeting with Professor Araújo on September 28

**Next**
- Decide on fall priorities after the advisor meeting

---

## 2026-05-07 · Milestone 3 report and documentation site

**What I did**
- Wrote the [Milestone 3 report](report.md)
- Published this documentation site to GitHub Pages with a GitHub Actions workflow (Python 3.12, because Jupyter Book is incompatible with 3.13)
- Added the Team and Resources pages

**Result**
- All four success criteria met at the stretch level

---

## 2026-04-21 · Midterm presentation and graph audit

**What I did**
- Presented a 10-slide midterm talk
- Audited the graph: found 6,519 isolated `Dictionary` nodes and proposed new node and relationship types

---

## 2026-04-20 · Search engine and graph-grounded Q&A

**What I did**
- Built the multi-entity search engine (`search.html`) with person profiles, readable references (`1 Kings 22:17` instead of `1Kgs.22.17`) and true verse counts
- Fixed a bug where a search for "shepherd" reported 10 verses instead of 74
- Added `POST /api/qa/ask`: graph-grounded answers with citations, intent routing, rate limiting and tests
- Built the arc diagram (`arc_diagram.html`)

---

## 2026-04-08 · Cross-references imported

**What I did**
- Connected Claude Desktop to the Neo4j database through MCP (required upgrading to Java 21 and installing APOC)
- Cleaned the OpenBible dataset and imported 256,648 `CROSS_REF` relationships
- Added an index on `Verse.osisRef`, which cut the import from 20–30 minutes to about 7 seconds
