# Bible dictionary search

**Open it:** <a href="../dictionary/index.html">Dictionary search</a>

A public, searchable version of *Easton's Bible Dictionary* (1897): 3,964 entries and 6,360 senses, with all 23,625 scripture references linked to the KJV text. It is the first part of VerseNet that works entirely in the browser, with no Neo4j database or API server behind it, so anyone can use it on the published site.

## How it works

| Piece | What it does |
|---|---|
| `tools/build_dictionary_data.py` | Reads the Theographic `easton.json` and `books.json`, converts each scripture link to a readable reference such as `1 Kings 7:21`, and writes `docs/_extra/dictionary/data.js` |
| `docs/_extra/dictionary/index.html` | One self-contained page that loads `data.js` and searches it in the browser |
| `html_extra_path` in `_config.yml` | Copies the page into the built site at `/dictionary/` |

Search ranks exact names first, then names that start with or contain the query, then (optionally) entries whose text mentions it, most mentions first. Each entry's senses are listed separately, tagged *person*, *place* or *several people* where the source data matches them, and "see ABRAHAM"-style cross-references become links.

To rebuild the data after changing the script:

```powershell
python tools/build_dictionary_data.py path/to/easton.json path/to/books.json docs/_extra/dictionary/data.js
```

## Data notes

- **Source:** [Theographic Bible Metadata](https://github.com/robertrouse/theographic-bible-metadata) (CC BY-SA 4.0); Easton's text itself is public domain.
- **Person and place matches come from the source.** The original `easton.json` has `matchType` and `matchSlugs` fields that link 2,663 senses to a specific person or place (and 155 to several candidates). The Neo4j import kept only `term`, `id` and `dictText`, which is why the `Dictionary` nodes in the graph are unconnected. See [Data model](../data/data-model.md).
- 159 source records have no text (empty headings for multi-sense entries) and are skipped.
- Easton's is a 19th-century work; some historical and geographical claims are outdated.
