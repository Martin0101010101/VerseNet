# Search engine

**Live at** <http://127.0.0.1:8000> when the API is running.

Search for any person, place, event, book, dictionary term or verse text. Instead of a list of keyword matches, you get **connected entity profiles**: everything the graph knows about that subject.

## How it works

1. The page sends `GET /api/search?q=Moses`.
2. The API searches every node type in one query (`CALL { … UNION ALL … }`) and runs a separate count so the true number of matching verses is shown, not just the first 20.
3. Results are grouped by type, exact matches first.
4. Clicking a result loads a profile from `/api/entity/{type}/{name}`.
5. The profile endpoint **discovers relationship types at query time**, and the page renders one card per type.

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

- [Graph-grounded Q&A](qa.md), the question box on the same page
- [API reference](../api.md)
