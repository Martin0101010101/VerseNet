# VerseNet

A knowledge graph of the Bible, and a reader built on it. Senior project in computer science at Calvin University.

**Online:** https://versenet-657723931017.us-central1.run.app

Read the King James text on the left. Select a verse, a person, a place or an event, and the right side shows its **focus graph**: about nine connections, chosen by rules from hundreds, each with the reason it was chosen. Under each cross-reference, the words it shares with the selected verse are marked.

---

## What it can do

| | |
|---|---|
| **Reader** | Every chapter, with people and places underlined. Arrow keys move between verses and chapters; up to three key verses per chapter are marked ◆ |
| **Focus graph** | The strongest connections of whatever is selected, by rules of its own for each kind of node: cross-references by reader votes, the people of a scene, family, people named together, events before and after. The rules and their numbers are in [docs/features/reader.md](docs/features/reader.md) |
| **Shared words** | What a verse and each of its cross-references have in common, so the two can be compared |
| **Search** | A reference (`John 3:16`, `约 3:16`), a name (`Mary`, with the seven Marys told apart), or a line of scripture |
| **Connect to…** | How two people, places, events or verses are joined: descent, family, shared events, cross-references |
| **Arc diagram** | Cross-references between books, or the strongest single verse pairs ([/arc](https://versenet-657723931017.us-central1.run.app/arc)) |

---

## The data

A Neo4j graph of **43,912 nodes and 433,245 relationships**.

| | Nodes | Source |
|---|---|---|
| Scripture | Testament, Division, Book (66), Chapter (1,189), Verse (31,102) | King James Version |
| People, places, events | Person (3,069), Place (1,269), Event (416), Year, PeopleGroup | [Theographic Bible Metadata](https://github.com/robertrouse/theographic-bible-metadata) (the data behind [viz.bible](https://viz.bible)), provided through Professor Araújo |
| Cross-references | 343,555 `CROSS_REF` relationships, each with reader votes | [OpenBible.info](https://www.openbible.info/labs/cross-references/) |
| Dictionary | 6,519 entries | Easton's Bible Dictionary |

The online copy (AuraDB Free) keeps the cross-references with 3 or more votes. Five faults found in the base data were repaired by the scripts in `tools/`; see [docs/tools.md](docs/tools.md).

---

## Running it

Windows, PowerShell, from the project root. Needs Python 3.10 or later, and a Neo4j database with the VerseNet data (credentials in `.env`; see `.env.example`).

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.cross_reference.api.server:app --reload --port 8000   # then open http://127.0.0.1:8000
```

| | |
|---|---|
| Tests | `python -m unittest discover -s tests -t .` The database is mocked, so no Neo4j is needed. The page's own functions are tested in Node, if it is installed |
| Full check | `python tools/check_all.py` asks the running API about every person, place, event and verse list (about two minutes) |
| Documentation | Jupyter Book, which needs Python 3.12: `.venv312\Scripts\activate`, then `jb build docs/` |
| Deployment | Google Cloud Run; see [docs/guide/deployment.md](docs/guide/deployment.md) |

---

## Where things are

```
src/cross_reference/
  api/server.py      FastAPI: the pages and every endpoint
  api/focus.py       the rules of the focus graph; every threshold is a constant at the top
  api/paths.py       "Connect to…"
  viz/read.html      the reader: one file, no build step
  viz/arc_diagram.html
  scripts/           the cross-reference import pipeline (export, clean, load)
tests/               unit tests, and the page's functions tested in Node
tools/               the full check, one repair script per data fault, moving data to AuraDB
docs/                the documentation site, published to GitHub Pages
experiments/         a 3D prototype, not part of the reader
```

---

## Documentation

- [Dev log](docs/devlog.md): every change, with what was seen, the cause, the fix and what was measured
- [Personal log](docs/devlog-personal.md) (and the [Chinese original](docs/devlog-personal-zh.md))
- [Reader and focus graph](docs/features/reader.md), [Search](docs/features/search.md), [API](docs/api.md)
- [Getting started](docs/guide/getting-started.md), [Architecture](docs/guide/architecture.md), [Deployment](docs/guide/deployment.md)

---

## Acknowledgements

The base graph of people, places and events comes from the Theographic Bible Metadata by Robert Rouse. The cross-references and their votes come from OpenBible.info. The arc diagram follows the cross-reference visualization by Chris Harrison and Christoph Römhild (2007).
