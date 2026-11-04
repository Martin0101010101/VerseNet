# Data model

The base graph comes from the [viz.bible](https://viz.bible) / Theographic Bible metadata project, provided by Professor Araújo. VerseNet adds the cross-reference layer.

**Totals: 43,912 nodes · 431,547 relationships · 11 node labels · 13 relationship types**

## Scripture hierarchy

```
(Testament)-[:CONTAINS]->(Division)-[:CONTAINS]->(Book)-[:CONTAINS]->(Chapter)-[:CONTAINS]->(Verse)
```

`Testament` also links straight to `Book`.

| Node | Count | Key properties |
|---|---|---|
| Testament | 2 | title |
| Division | 10 | title |
| Book | 66 | title, shortName, bookOrder, osisRef |
| Chapter | 1,189 | chapterNum, osisRef |
| Verse | 31,102 | verseText, mdText, osisRef, verseNum, verseId |

## People, places and events

| Node | Count | Key properties |
|---|---|---|
| Person | 3,069 | name, gender, description, personId |
| Place | 1,274 | name, latitude, longitude, featureType |
| Event | 395 | title, startDate, duration |
| PeopleGroup | 20 | name |
| Year | 266 | isoYear, formattedYear |
| Dictionary | 6,519 | term, dictText (Easton's Bible Dictionary) |

## Relationships

| Relationship | From → To | Count |
|---|---|---|
| `CROSS_REF` | Verse → Verse | 343,555 |
| `CONTAINS` | Chapter → Verse, Book → Chapter, Testament/Division → Book, Testament → Division | 32,433 |
| `MENTIONS` | Verse → Person | 28,240 |
| `DESCRIBES` | Verse → Event | 14,153 |
| `MENTIONS` | Verse → Place | 6,053 |
| `CHILD_OF` / `PARENT_OF` | Person → Person | 1,785 / 1,784 |
| `WROTE` | Person → Chapter | 1,192 |
| `MEMBER_OF` | Person → PeopleGroup | 843 |
| `PARTICIPATED_IN` | Person → Event | 781 |
| `PARTNER_OF` | Person → Person | 208 |
| `PART_OF` | Event → Event | 186 |
| `BORN_IN` / `DIED_IN` | Person → Place or Year | 152 / 182 |

See [Cross-references](cross-references.md) for the properties on `CROSS_REF`.

## Known limitations

- **Dictionary entries are not connected.** All 6,519 `Dictionary` nodes have no relationships. Their verse references exist only as links inside `dictText` (e.g. `[Ruth 4:1-13](/ruth#Ruth.4.1)`) and have not yet been turned into edges. The source `easton.json` also has `matchType` / `matchSlugs` fields linking 2,663 senses to specific people and places, but the import dropped them. The `id` property is not unique either: 6,519 nodes share 3,964 ids, because each sense of a multi-sense entry became its own node. The [dictionary search](../features/dictionary.md) uses the source file directly.
- **A few isolated nodes.** 280 places (mostly alternative locations marked "work in progress" in the source), 124 years with no recorded event, and 5 people or groups (`Pharisees`, `Nation of Israel`, `Disciples of John`, and two people) have no relationships. The last group is a real gap in the source data.
- **Votes measure popularity.** See [Cross-references](cross-references.md) ("What votes mean").

## Useful queries

All relationships of one person:
```cypher
MATCH (p:Person {name: 'Moses'})-[r]-(connected)
RETURN type(r) AS relationship, labels(connected)[0] AS nodeType, count(*) AS count
ORDER BY count DESC
```

Isolated nodes by label:
```cypher
MATCH (n) WHERE NOT (n)--()
RETURN labels(n)[0] AS label, count(*) AS isolated
ORDER BY isolated DESC
```
