# Search engine

**Live at** <http://127.0.0.1:8000/search> when the API is running.

:::{note}
Since November 2026 the home page is the [reader](reader.md), which has this search built in: type in its search box and press Enter. The page described here is the earlier, separate search page, with entity profiles. It is still available at `/search`. Its question-answering panel was removed on 2026-11-17.
:::

Search for any person, place, event, book, dictionary term or verse text. Instead of a list of keyword matches, you get **connected entity profiles**: everything the graph knows about that subject.

## How it works

1. The page sends `GET /api/search?q=Moses`.
2. The API runs two full-text (Lucene) searches inside Neo4j:
   - **Names** of people, places, events, books and dictionary entries (`entity_name_ft`)
   - **Verse text**, with English stemming so *love* also finds *loved* (`verse_text_ft`)
3. Results are ranked by relevance and importance, then grouped by type.
4. Clicking a result opens its profile. People and places open by their unique `slug`, never by name.
5. The profile endpoint **discovers relationship types at query time**, and the page renders one card per type.

## Ranking

| Results | Ranked by |
|---|---|
| Names | Exact name first, then Lucene relevance × importance (how many verses mention the person or place) |
| Verses | Lucene relevance × importance (how many cross-references the verse has) |

Importance uses a logarithm, so it breaks ties without drowning out relevance.

| Query | Top results |
|---|---|
| `Jesus` | Jesus Christ (1,831 verses), then the other Jesus (1 verse) |
| `in the beginning` | Genesis 1:1, John 1:1 |
| `shepherd` | John 10:11, Ezekiel 34:2, Psalm 23:1 |
| `faith hope` | 1 Corinthians 13:13 first (9 verses contain both words) |

## Whole words, several words, typos

| Situation | Behavior | Example |
|---|---|---|
| One word | Whole-word match, not substring | `eve` finds Eve and 4 verses, not *evening* or *ever* |
| Several words | Verses with **all** the words, exact phrase ranked first; if none, verses with **any** of them | `faith hope` |
| Misspelled name | Typo-tolerant match (1–2 letters), used only when the exact search finds fewer than 3 names and the words do not appear in any verse | `glbeah` → Gibeah, `jerusalam` → Jerusalem |
| Small words in names | Words like *the*, *in*, *of* are ignored when matching names (except in the exact phrase) | `in the beginning` returns verses, not "the giant in Gath" |
| Misspelled verse word | If nothing matches, retried with typo tolerance | `jerusalam` |

User input is reduced to plain letters and digits before it reaches Lucene, so characters like `*`, `"` or `~` cannot change the query.

## Same-named people and places

Many names are shared: 26 people are called Zechariah, 4 are called John, and 2 places are called Gibeah. Each result and each link uses the node's unique `slug` (for example `john_1677` for John the Apostle). A name with no slug resolves to the most-mentioned person or place, and the profile lists everyone who shares the name, with verse counts, so the user can switch.

## Indexes and fallback

The indexes are created by `tools/search_indexes.py` (local, Aura, or both) and are also recreated by `tools/migrate_to_aura.py`. If they are missing, `/api/search` falls back to the original substring search, and its response says which engine answered (`"engine": "fulltext"` or `"basic"`).

## Dynamic relationship discovery

The search engine never hard-codes relationship types. It asks the database first:

```cypher
MATCH (p:Person {name: 'Moses'})-[r]->(connected)
RETURN type(r) AS relationship, labels(connected)[0] AS nodeType, count(*) AS count
ORDER BY count DESC
```

When a new relationship type is added to Neo4j, it appears on profiles automatically. To give it a friendly label, add one line to `REL_DISPLAY` in `server.py`:

```python
"HEALED": {"label": "People healed", "icon": "✚"}
```

## Example: "Moses"

```
PERSON
  Moses: 774 verses, 7 events, born in Egypt
  → Life events (PARTICIPATED_IN)
  → Parents (CHILD_OF): Amram, Jochebed
  → Children (PARENT_OF): Gershom, Eliezer
  → Wrote (WROTE): 230 chapters
  → Appears most in: Exodus (255), Numbers (216)
VERSES
  Exod.2.10 "…she called his name Moses…"
```

## Disambiguation

For names shared by several people (there are 26 people named Zechariah), the page shows a disambiguation panel when descriptions exist, a short notice when they don't, and the most prominent person by default.

## Related

- [Reader and focus graph](reader.md), which replaced this page as the home page
- [API reference](../api.md)
