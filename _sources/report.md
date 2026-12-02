# Project Report

> This page fulfills the CS/DATA 396/398 Senior Project report requirements.
> **Advisor:** Professor Araújo · **Evaluator:** Professor Arnold · **Institution:** Calvin University

:::{note}
Rewritten on 2026-12-01. The October version described the project at Milestone 3: a search page and an arc diagram, run on one computer. Since then the project has become a reader with a focus graph, put online, and checked against all of its data. Every number below comes from a measurement recorded in the [Dev log](devlog.md), with its date.
:::

---

## Title

**VerseNet: A Visual Neo4j-Based Bible Knowledge Network**

---

## Vision Statement

VerseNet lets a reader of the Bible see, beside the verse they are reading, the few connections that matter most: the other passages readers have linked to it, the people and places in it, the event it belongs to, and how any two of these are joined. It models the Bible as a graph in Neo4j (every verse, person, place, event and cross-reference a connected node), but the point is not the graph itself. A verse can have hundreds of connections, and showing all of them buries the ones worth seeing. VerseNet chooses, by rules written for each kind of thing, and says why it chose each one. The aim is a free tool that helps a student, a teacher or a pastor notice how Scripture speaks to itself, in a way a list of cross-references or a keyword search does not.

---

## Background

### Prior work and competitors

**The cross-reference visualization by Chris Harrison and Christoph Römhild (2007)** draws 63,779 cross-references as arcs over the books of the Bible. It is the best-known picture of how the Bible refers to itself, and it is a fixed image: it cannot be asked about one verse. viz.bible has since remade it with tooltips and highlighting; CrossRefViz and similar projects make the arcs explorable. All of them show everything at once and choose nothing.

**The Theographic Bible Metadata** (Robert Rouse, the data behind viz.bible) records the people, places, events and family relationships of the Bible as linked data. VerseNet's base graph comes from it, provided through Professor Araújo.

**Bible Gateway, Blue Letter Bible and Bible Hub** give the text, translations and lists of cross-references for a verse. A list says which verses are related; it does not say why, does not rank them for the reader, and does not connect people, places and events.

**YouVersion** focuses on reading plans and daily reading, with no graph of the text.

**Logos Bible Software** is the strongest tool for study: licensed commentaries, original-language tools and its own datasets. It is expensive (a subscription of about $10 to $20 a month, with books bought separately). VerseNet does not try to replace a library; it tries to do one step well and freely: where else in the Bible does this verse echo, and how is that shown.

**The gap.** Whole-Bible pictures show everything; verse lists explain nothing. Nothing found in a round of searching shows a chosen few connections beside the text with the reason for each (searching does not prove that nothing exists).

### Key technologies

- **Neo4j**: the graph database, with full-text indexes for search
- **Python, FastAPI**: the API and the rules that choose the connections
- **HTML, SVG and plain JavaScript**: the reader and the arc diagram, one file each, with no build step
- **Google Cloud Run and Neo4j AuraDB Free**: the online site
- **GitHub Actions**: publishing this documentation, and a daily request that keeps the online database from pausing
- **Jupyter Book (MyST Markdown)**: this documentation site
- **OpenBible.info cross-references**: 343,555 verse pairs, each with readers' votes

---

## Normative and Ethical Considerations

The design norms in this section are drawn from *Shaping a Digital World* (Schuurman, 2013) as required by the course.

### Transparency

**Risk:** a program that picks nine connections out of hundreds makes judgments for the reader. If the rules are hidden, the reader takes the choice as neutral or as the meaning of the text.

**Decisions:**
- Every node in the graph says why it was chosen ("429 votes, cited both ways"; "Named together in 3 verses, 43% of all their mentions"), and every graph says how many connections it chose from ("Showing 9 of 84 connections").
- The rules are written out with their numbers in the page's "How it works" panel, which reads the numbers from the API, so the explanation cannot drift from the code. The full rules and the reasons for each are in [Reader and focus graph](features/reader.md).
- Under each cross-reference the words it shares with the selected verse are marked, and when there are none the page says "No words in common: the link is in the meaning", leaving the comparison to the reader.

### Accuracy and Interpretive Neutrality

**Risk:** a link between two verses can carry a theological claim, and a data set can state as fact what is only tradition.

**Decisions:**
- Cross-references are ranked by OpenBible's readers' votes, not chosen by me. Votes are a broad consensus, not a scholarly panel, and the page shows the vote count rather than calling a link "prophecy" or "fulfillment".
- **Writers are labelled as tradition.** The data names a writer for 1,132 of the 1,189 chapters, many by tradition rather than by the text (Moses for Job, Paul for Hebrews). The page calls every one "traditionally attributed" rather than deciding which are certain. Whether some deserve a firmer label is a question for the advisor, not one I settled alone.
- **The data was checked, not trusted.** Five faults in the base data were found by asking one question of every node, and each was repaired by a script that previews its change and keeps a backup: death places that were copies of birth places, 273 places never linked to their verses, links to misspelled ids, places stored with "'s", and broken characters. Where the data is wrong and cannot be repaired from itself (the person node "Moab" linked to "the plains of Moab"), the documentation says so.
- **What is not known is written down.** The [Dev log](devlog.md) records what was measured and what was not verified for every change, including claims of mine that turned out wrong and were corrected.

### Stewardship

**Risk:** connections shown out of context can make a verse seem to say what it does not.

**Decisions:** every connection opens the full verse in its chapter; the text on the left is always the whole chapter, never an excerpt. The graph surfaces connections and does not interpret them.

### Privacy

**Risk:** what someone searches for in Scripture can reveal religious or personal concerns.

**Decisions:** there are no accounts and no cookies. The page remembers only the last place read, in the reader's own browser. The online site runs on Google Cloud Run, which keeps standard request logs; those include the words of a search, because a search is sent to the API in its address. Nothing else is collected. The site is meant for private use and is not advertised.

---

## Success Criteria

The four criteria agreed at the start, with their results as of December 2026.

### Criterion 1: Graph database completeness

| Level | Definition |
|---|---|
| **Minimum** | Neo4j database contains all 31,102 verses with osisRef identifiers and at least one relationship type connecting verses to other entities |
| **Stretch** | Database contains 256,000+ CROSS_REF relationships with votes property, enabling cross-reference analysis and visualization |

**Result: stretch.** 343,555 `CROSS_REF` relationships, each with its votes, after a second cleaning pipeline (October 2026) that keeps verse ranges and drops pairs readers voted against. The graph has 43,912 nodes and 433,245 relationships. Repairing the five faults restored, among others, 1,280 links from verses to 273 places.

### Criterion 2: Query performance

| Level | Definition |
|---|---|
| **Minimum** | Standard entity lookup (find a person by name) completes in under 2 seconds |
| **Stretch** | Full cross-reference import of 340,000 rows completes in under 1 minute using index optimization |

**Result: stretch.** With an index on `Verse.osisRef` the import took 7 seconds at Milestone 3, against 20 to 30 minutes without it; it was not timed again for the second pipeline. Measured over every person, place and event through the API, with several requests at once: locally a person's focus graph takes 0.05 s at the median and 99% take under 0.10 s; online, 0.96 s at the median and 99% under 1.2 s. A search takes 0.04 s locally and 0.53 s online.

### Criterion 3: Visualization

| Level | Definition |
|---|---|
| **Minimum** | A working arc diagram showing cross-reference connections between Bible books, with at least one interactive filter |
| **Stretch** | Fully dynamic visualization with book-level and verse-level views, OT/NT filtering, click-to-highlight, drill-down panels, and verse text popups, all backed by a live API |

**Result: stretch.** The arc diagram has all of these. The main visualization is now the focus graph (below).

### Criterion 4: Search engine

| Level | Definition |
|---|---|
| **Minimum** | A search interface that returns verse results for keyword queries |
| **Stretch** | Multi-entity search across Person, Place, Event, Book, Dictionary, and Verse node types, with dynamic relationship discovery that automatically adapts when new relationships are added to the database |

**Result: stretch.** Search covers every node type with full-text indexes, ranks names by how often they are mentioned, matches whole words, tolerates a misspelling ("shepard": "Did you mean Shepherd?"), recognizes a line of scripture, and goes straight to a reference, also in Chinese ("约 3:16"). It was checked by searching for the name of every person and place in the text (2,998 names): for 21 the first result is another with a similar name. The 15 of these looked at one by one (round 5) were each the better-known person of that name, with a longer title ("Joseph" gives "Joseph (son of Jacob)" first).

### Beyond the original criteria

The reader, the focus graph and "Connect to…" were not in the original plan; they came from the direction agreed with the advisor: a search that leads to a filtered view of the related nodes, because showing every connection is useless. They are described under Approach and Implementation and evaluated under Results, below.

---

## Approach and Implementation

### What the reader does

The left side is the text of a chapter (King James Version), with people and places underlined. Selecting a verse, a name, or a node in the picture opens on the right its **focus graph**: about nine connections out of all that exist, each with its reason, and the lines among them that show which belong together. **Connect to…** answers how two nodes are joined. Under each cross-reference, the words it shares with the selected verse are marked.

### The focus graph: rules for each kind of node

The central design decision: **the database fetches candidates; Python chooses.** Every rule is a plain function in `src/cross_reference/api/focus.py`, with its thresholds as constants at the top and unit tests that run without a database.

| Centre | What is chosen, and how |
|---|---|
| Verse | Cross-references by votes, × 1.5 when each verse cites the other, at most 2 from one book, none within 3 verses; at least 5 votes, topped up from 3 votes when a verse has fewer than 3. The people, places and events in it, rarest first; and the people of its scene who are not named ("the Philistine" in 1 Samuel 17:49 is Goliath) |
| Person | Their events, the best verse of each, family (with the real relation word), the people named with them, birth and death places, and people joined to them only by cross-references |
| Place | Who was born or died there; the people who belong to it, scored by `together × (together ÷ (total + 5))^(1/3)` so that names found everywhere (Moses, Israel) do not crowd out Rahab at Jericho |
| Event | Its people, the event before and after (a scene with scenes, a period with periods, and inside one year only in the order of the book that tells it), its key verses, places and larger events |

Nine places are shared out by quota in priority order, and a group that cannot fill its places hands them on.

**Connect to…** (`paths.py`) reads the story graph (4,866 relationships of family, events and places) into memory and searches it breadth-first in Python, about 45 ms a request. It gives the line of descent, the shortest connection and the verses naming both, never through God (named in 8,587 verses and recorded as Adam's parent) and never longer than 6 steps.

**Shared words** (`focus.shared_words`) match the two texts on a rough root (love, loveth, lovest and loved meet), leaving out small words and the 17 words found in more than 1,000 verses.

### System architecture

```
Browser: read.html (reader and focus graph), arc_diagram.html
        ↕  HTTP, JSON
FastAPI (Python): server.py, focus.py, paths.py
        ↕  Bolt
Neo4j: local (Neo4j Desktop) for development; AuraDB Free online
```

Online, the API runs on Google Cloud Run and reads AuraDB, which holds the cross-references with 3 or more votes (168,414). A GitHub Actions workflow requests `/api/health` once a day so that the free database is used and does not pause; it counts as success only when the answer says the database is connected. This documentation is built with Jupyter Book and published to GitHub Pages on every push.

### Tech stack

| Layer | Technology |
|---|---|
| Graph database | Neo4j (Desktop locally, AuraDB Free online), with full-text indexes |
| API and rules | Python 3.13, FastAPI, the neo4j driver |
| Pages | HTML, CSS, SVG and plain JavaScript in one file per page |
| Hosting | Google Cloud Run (API and pages), GitHub Pages (documentation) |
| Tests | Python `unittest` with a mocked database; the page's own functions run in Node |
| Documentation | Jupyter Book (Python 3.12, because it does not run on 3.13) |

### Development process

**Measure before adding.** An idea was built only after it was counted on all the data, and several were dropped: verb forms in the dictionary would have helped 0.4% of lookups, many wrongly; a wider typo match brought 799 junk verses; putting each chapter's writer into every verse's graph would have added the same node to 90% of graphs, so the writer became a line under the chapter's title instead.

**Check on all the data, not on examples.** Most of the faults were found by asking one question of every node. `tools/check_all.py` opens the graph of every person (3,060), place (1,217) and event (409) through the API, every list of verses, and a search for every name, and reports how many nodes each shows and how fast. It runs in about two minutes locally and 25 online, before each deployment.

**Use it as a reader would.** Eight rounds, each starting from what a first visitor would try, then counting how often what was seen happens across all the data. Round 7 asked why 1,271 people showed almost nothing; round 8 found that Matthew 27:35, "And they crucified him", showed no Jesus, and traced it to the version of the source data. On 2026-12-01 the whole web page was gone through in a browser at laptop and phone width, which found six faults, the worst a page that stopped on a narrow screen.

**Say what was not verified.** For six rounds the page was changed without being looked at, because screenshots failed, and seven visible faults built up. Since then each log entry says what was checked by eye, by tests only, or not at all.

**Tests.** 145 Python tests and 25 tests of the page's own functions. A test for a fault is first run on the code as it was, to see that it fails.

**Key challenges:**

1. **Choosing, not filtering.** The first rules showed what was most cited, and famous names won everywhere: David's key verses were about Jonathan and "the house of David", and Moses ranked above Rahab at Jericho. Each kind of node needed its own rule, found from a real case and then measured on all the data.
2. **Faults in the base data.** The import had linked only the first 1,000 places to their verses; every death place was a copy of the birth place. Each was found by a check over all nodes and repaired by a script that previews, keeps a backup and is safe to run twice.
3. **A missing week of events.** The events stopped in the middle of the Gospels. Comparing every version of the source file showed that the database was the version of 2023-12-15 and that later versions both add events and change 220 existing ones. Only the 21 events that change nothing were added; whether to take the rest is a question for the advisor.
4. **Keeping the free online database alive.** AuraDB Free pauses when unused and is deleted after 30 days paused. The site was down for nine days in November when the billing account closed and the database paused; the daily keep-alive request followed.

---

## Results

### Demo

Online at https://versenet-657723931017.us-central1.run.app (the arc diagram at `/arc`).

- **John 3:16** shows Romans 5:8 and 1 John 4:9, which cite each other, Romans 8:32, 1 John 4:19 and John 11:25, the event "Jesus and Nicodemus", and Nicodemus, who is spoken to but not named in the verse.
- **Matthew 27:35** shows two cross-references back to Psalm 22, sharing the words "part", "garments", "cast", "lots" and "vesture", and three to the same moment in Mark, Luke and John.
- **Romans 8:28** shows Genesis 50:20, Joseph's "God meant it unto good", linked by the word "good", and a group of letters on trial and endurance that cite each other.
- **David** shows his reign, David and Goliath, his key verses, Jesse, Solomon, Saul, Jonathan and Jerusalem, and "By tradition the writer of 76 Psalms".
- **Connect to…** from Ruth to David: Ruth, mother of Obed, father of Jesse, father of David.

### Evaluation

**The original criteria:** all four at the stretch level.

**Does every node show something?** Measured through the API on all of them:

| | Opened | Show nothing | 1–2 nodes | 3–6 | 7 or more |
|---|---|---|---|---|---|
| People | 3,060 | 0 | 228 | 1,797 | 1,035 |
| Places | 1,217 | 0 | 303 | 651 | 263 |
| Events | 409 | 0 | 0 | 108 | 301 |

Every event can be walked to from another by "before" and "after", and no scene is left without a neighbour. On the verses, the rule that tops up a sparse verse from weaker cross-references cut the verses with an almost empty graph (two nodes or fewer) from 27% to 11%.

**Connect to…:** on every pair among 44 well-known people (946 pairs), a chain, a shared verse or a cross-reference joins 46%; the rest have nothing in the data, and the page says so rather than inventing a path.

**Shared words:** 60% of all cross-references share at least one marked word, against 5.6% of random pairs of verses, so a marked word is rarely chance.

**Is the picture more than decoration?** An honest open question. The choosing does work a list of cross-references cannot; whether the picture adds to the list under it is not shown. Measured on all 31,102 verses: the cross-references of a verse's graph are near (in its own book, seven times what chance gives) and far (in the other testament, in half of the graphs), which an axis for the order of the Bible could show. Whether a reader learns more from such a picture needs a test with people, which has not been done.

**What is not done or not known:**
- The site has not been tried on a real phone, only at phone width in a browser.
- 17,252 verses have no event, so their unnamed people cannot be found; the passion, the resurrection, Esther, Ezra and Nehemiah have none.
- The dictionary entries are not linked to anything in the graph.

---

## Possible Future Work

1. **A picture with an axis.** Give each kind of node its own: verses on the order of the Bible, events on time (all 416 are dated), places on a map (1,246 of 1,269 have coordinates), people by generation. Then the length of a line means something.
2. **A test with readers.** Five to eight people, the same connections as a list and as a picture, asked the same questions, to see which helps them find and remember a link.
3. **The rest of the events.** The source's 2026 version adds the passion, the resurrection, Esther, Ezra and Nehemiah, and changes 220 existing events; taking it needs a decision about those changes.
4. **The Chinese text (和合本)** beside the English, which needs a licensed or public-domain source.
5. **Original-language links.** Matching the Greek and Hebrew would find quotations the English hides ("raiment" and "garments").
6. **A chapter overview.** A strip beside the text showing how far each verse reaches, so the reader can see where to stop.

---

## Conclusion

VerseNet began as a graph database with a search page and an arc diagram, and became a reader whose central work is choosing: for any verse, person, place or event, about nine connections out of hundreds, by rules written for each kind of node, each with its reason. Its contributions are (1) a Neo4j graph of 43,912 nodes and 433,245 relationships, with 343,555 voted cross-references, its faults found by checking every node and repaired by repeatable scripts; (2) the rules of the focus graph, in plain tested functions, measured on all the data before they were kept; and (3) a reader and an API that are online, checked in full before each deployment, and documented with what was measured and what was not. The question it leaves open is whether a picture can do more for a reader than the list it is drawn from; the measurements say an axis would have something to show, and only readers can say whether it helps.

**Acknowledgements:** the base graph of people, places and events is the Theographic Bible Metadata by Robert Rouse (viz.bible), provided through Professor Araújo. Cross-references and votes from OpenBible.info. The dictionary is Easton's Bible Dictionary. The arc diagram follows the visualization by Chris Harrison and Christoph Römhild (2007).

**References:**

- Harrison, C., & Römhild, C. (2007). Bible cross-references. https://www.chrisharrison.net/index.php/Visualizations/BibleViz
- OpenBible.info. Bible cross references. https://www.openbible.info/labs/cross-references/
- Rouse, R. Theographic Bible Metadata. https://github.com/robertrouse/theographic-bible-metadata
- Neo4j, Inc. Neo4j graph database. https://neo4j.com
- FastAPI. https://fastapi.tiangolo.com
- Schuurman, D. C. (2013). *Shaping a digital world: Faith, culture and computer technology*. IVP Academic.
