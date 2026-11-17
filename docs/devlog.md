# Dev log

What changed, why, and what's next. Newest first.

:::{note}
Entries before October 2026 were reconstructed from project notes and file history, so their dates are approximate.
:::

---

## 2026-11-16 · Focus graph, reader, dictionary

**What I did**
- Direction from the meeting with my professor: a search that leads to a visualization of the related nodes, but filtered, because a node can have hundreds of connections and showing them all is useless. About 7-9 is enough
- Wrote the filter as `GET /api/focus/{verse|person|place|event}/{id}`. The rules are in `src/cross_reference/api/focus.py`; each node type has its own:
  - **Verse**: cross-references by votes (x1.5 if cited both ways, at most 2 per book, none within 3 verses, 5 votes or more; a verse with too few is topped up with 3-4 vote ones, see "Checking the filter" below), plus the people, places and events in the verse, rarest first
  - **Person**: events, then key verses, then family (parents first), birth and death place
  - **Place**: people born or buried there, people most often named with it, most-cited verses
  - **Event**: participants, most-cited verses, parent and child events
- Built a reader at `/` (left: the chapter, right: the focus graph). Select a verse or an underlined name to centre the graph on it; select a node to walk on. The old search page moved to `/search`
- Added `GET /api/chapter/{book}/{chapter}`: one query per chapter instead of one per verse
- Dictionary: people and places show an introduction, and double-clicking a word in the text looks it up (`GET /api/define/{word}`, plural and possessive forms included)
- Tests: 27 -> 55
- **Put it online**: synced the repaired database to AuraDB (43,896 nodes, 298,045 relationships, every count verified) and deployed the API and pages to Google Cloud Run: <https://versenet-657723931017.us-central1.run.app>. All data now comes from the online API ([details](guide/deployment.md))

**Checked against real data**

| Centre | Candidates | Shown | Result |
|---|---|---|---|
| John 3:16 | 83 | 9 | Rom 5:8, 1 John 4:9, Rom 8:32... The neighbouring verse John 3:15 and a 3rd and 4th verse from John were dropped |
| Ps 23:1 | 38 | 7 | Phil 4:19, John 10:11 (the good shepherd), Isa 40:11 |
| Lev 11:5 | 9 | 2 | Prov 30:26 (5 votes) and one weaker link, Ps 104:18 (3 votes). The 2-vote references are never shown |
| David | 932 | 9 | 3 events, 2 Sam 7:18, 1 Sam 17:45, Jesse, Solomon, Jerusalem |

**What did not work at first**
- Key verses of a person by total cross-reference votes: David got 1 Sam 23:16 (a verse about Jonathan) and prophecies about the "house of David". Famous people are named in passing in many popular verses. Fix: take the best verse of each event the person took part in
- A person listed in two groups could vanish: David both died in Jerusalem and is the person most named with it, and was dropped from both. Found in live testing; regression test added
- Family first, with the label "Child": God was shown with Adam and Eve as children. Family now comes after events and verses, takes 2 slots, says Father / Son / Wife, and is not shown for God

**Data problems found**
- Death places were wrong for everyone: the base import stored the real death place in an empty `Year` node and copied the birth place into `DIED_IN -> Place` (Moses "died in Egypt"). `tools/fix_death_places.py` restores 45 real death places, removes 73 wrong edges and 16 empty Year nodes (Year: 266 -> 250). Applied locally, then synced to AuraDB
- 25 Person descriptions contain a broken space character ("1?Samuel"). The reader hides it, and `tools/fix_broken_spaces.py` fixed it at the source (105 characters in 25 descriptions)
- `PARTNER_OF` is stored in both directions, so spouses come back twice (deduplicated in code)
- KJV spellings: the database has Melchisedec, and Peter is stored as Simon
- Events are uneven: Paul has 53, David 3
- A verse's people come from the text links, so 1 Sam 17:49 ("the Philistine") is not linked to Goliath

**Deployment problems and what fixed them**
- Aura was paused after two idle weeks: resumed it in the console
- "Unable to retrieve routing information" on every network. I first blamed the campus network; a phone hotspot failed the same way. `tools/check_aura.py` showed the real cause: Windows lacked the root certificate that signs Aura (SSL.com TLS RSA Root CA 2022). The tools and the API now use the `certifi` list
- First Cloud Run deploy failed with `PERMISSION_DENIED`: the project's default service account needed the `roles/run.builder` role

**Bug found after going live: every book listed twice**
- **What I saw**: in the reader's book list, Genesis, Exodus and every other book appeared twice
- **Cause**: an old bug in `/api/books`, not something the deployment introduced. In the graph a Testament reaches each Book by two paths: directly (`Testament -> Book`) and through its Division (`Testament -> Division -> Book`, for example the Law or the Gospels). The query follows both (`CONTAINS*1..2`), so each book came back twice: 132 rows instead of 66
- **A hidden second effect**: at the last chapter of a book, "next chapter" went back to chapter 1 of the same book instead of on to the next book, because the next entry in the list was the same book again
- **Fix, in two places so one covers for the other**: the query now uses `RETURN DISTINCT` (checked on the database: 132 rows become 66), and the reader page also drops duplicates itself, so the list stays right even if the API ever returns repeats
- **Lesson**: when two node types are connected by more than one path, a variable-length match returns one row per path. Count the rows a query returns against the number expected (66 books) before trusting it

**Checking the filter on every verse, not just examples**
- **Question**: the 5-vote floor was a first guess, tested on about 20 verses. What does it do across the whole Bible?
- **Measured on all 31,102 verses**: half of all cross-references have 3 votes or fewer, so with a hard 5-vote floor 1,549 verses (5%) showed nothing at all and 6,720 (22%) showed only 1-2 nodes. More than a quarter of the Bible gave an almost empty graph
- **Were the 3-4 vote references worth showing?** I read a sample. Many are good (Josh 6:20, the walls of Jericho -> Judg 7:22, Gideon's trumpets; Mark 6:41, feeding the 5,000 -> Matt 15:36, feeding the 4,000). Some are loose (2 Kgs 5:14 -> Prov 25:11). So: useful, but not as reliable as the strong ones
- **New rule**: strong references (5+ votes) are always chosen first. Only when a verse has fewer than 3 of them is it topped up to 3 with 3-4 vote references. These are labelled "weaker link" and drawn with a dashed line, so the reader can tell. Nothing under 3 votes is ever shown, and a verse with enough strong references gets no weaker ones
- **Result**: verses showing nothing fall from 5% to 2%, verses showing 1-2 nodes from 22% to 8.5%. 11,895 verses gain something. Well-known verses are unchanged (John 3:16 shows the same nine nodes)
- Because the online database keeps references with 3+ votes, local and online still give identical results

**Trail**
- The focus panel now shows the path walked, for example `Leviticus 11:5 > John 3:16 > Jesus and Nicodemus`. Selecting an earlier step goes back to it and shortens the path
- Tests: 55 -> 58

**Search results inside the reader**
- This is the flow my professor asked for: search, then see the related nodes. Pressing Enter in the search box now fills the left side with every result (people, places, events, dictionary, books, verses) and opens the best match in the focus graph on the right
- Selecting another result re-centres the graph while the results stay in view, so several can be compared quickly. "Read in context" on a verse opens its chapter with the verse highlighted; "Back to reading" returns to the text
- The verse group says how many it shows out of how many matched ("the 20 most relevant of 895"), and says so when no verse had all the words
- The quick suggestions under the search box still work for jumping straight to one result

**One look for the whole site**
- The arc diagram was dark and the reader light, so they looked like two projects. The arc diagram now uses the reader's paper palette, has the same header, and each verse in a connection has an "Open in the reader" link
- The reader's search now does everything the old search page did except the question-answering panel, so the link to the old page is gone from the header. The page itself is still at `/search`

**Reader details**
- Poetry (Job, Psalms, Proverbs, Song of Solomon, Lamentations) is set one verse per line
- The text and the panel dim while something is loading, but only if it takes longer than a moment
- A legend under the graph names the colours, and shows the dashed line when a weaker link is present
- Keyboard: left and right arrows turn the chapter, `/` jumps to the search box, Escape closes what is open
- Phones and narrow windows: the text fills the screen and the connections slide up from the bottom, with shorter labels in larger type

**"How it works" panel**
- A link in the header opens a plain-language explanation of how each kind of node chooses its connections. This is the answer to "why these nine?"
- The numbers in the text (5 votes, 2 per book, topped up to 3...) are not typed into the page. They come from a new endpoint, `GET /api/focus-rules`, which reports the constants in `focus.py`. If a rule is tuned, the explanation changes with it and cannot go out of date
- Tests: 58 -> 59

**Documentation**
- New page, [Reader and focus graph](features/reader.md): the idea, how to use it, every rule with its value and reason, the results on real data and on all 31,102 verses, what did not work at first, and the limits
- The API reference lists the four new endpoints and the online address; the search page's doc notes that the reader now has search built in

**Next**
- Bring the question-answering panel into the reader, or retire it
- Keep tuning the rules as I read with it
- Decide with my professor how to connect the Dictionary nodes to the graph (today they are matched by name only)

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
