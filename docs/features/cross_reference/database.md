# Database Design

> **See also:** [Cross-reference overview](overview.md) · [Visualization](visualization.md)

---

## Neo4j Schema

The VerseNet database contains **10 node types** and **12 relationship types**.

### Scripture hierarchy

```
(Testament)-[:CONTAINS]->(Division)-[:CONTAINS]->(Book)
                                   -[:CONTAINS]->(Chapter)
                                                -[:CONTAINS]->(Verse)
```

| Node | Count | Key Properties |
|---|---|---|
| Testament | 2 | title |
| Division | 10 | title |
| Book | 66 | title, shortName, bookOrder, osisRef, slug |
| Chapter | 1,189 | chapterNum, osisRef |
| Verse | 31,102 | verseText, mdText, osisRef, verseNum, verseId |

### People, places & events

| Node | Count | Key Properties |
|---|---|---|
| Person | 3,069 | name, gender, description, personId |
| Place | 1,274 | name, latitude, longitude, featureType |
| Event | 395 | title, startDate, duration |
| PeopleGroup | 20 | name |
| Year | 266 | isoYear, formattedYear |

### Reference

| Node | Count | Key Properties |
|---|---|---|
| Dictionary | 6,519 | term, dictText |

**Database totals: 43,912 nodes · 344,640 relationships**

---

## Cross-Reference Relationship

The `CROSS_REF` relationship connects two `Verse` nodes and is the core of the visualization:

```cypher
(v1:Verse)-[:CROSS_REF {votes: INTEGER}]->(v2:Verse)
```

| Property | Type | Description |
|---|---|---|
| `votes` | Integer | Community confidence score (higher = stronger connection) |

**Total imported: 256,648 CROSS_REF relationships**

---

## osisRef Index

Before importing, an index was created on `Verse.osisRef` to speed up lookups:

```cypher
CREATE INDEX verse_osisRef IF NOT EXISTS FOR (v:Verse) ON (v.osisRef)
```

Without this index the import scanned all 31,102 verses for every row — taking 20–30 minutes. With the index it completed in **7 seconds**.

---

## Data Cleaning

The raw OpenBible file required cleaning before import:

| Issue | Example | Action |
|---|---|---|
| Comment row | `#www.openbible.info CC-BY 2026` | Skipped |
| Header row | `From Verse  To Verse  Votes` | Replaced with clean header |
| Range verses | `Col.1.16-Col.1.17` | Skipped (no match in DB) |
| Tab-separated | `Gen.1.1\tIsa.45.18\t236` | Converted to comma-separated |

Run the cleaning script:

```powershell
python src/cross_reference/scripts/clean_cross_refs.py
```

Input: `src/cross_reference/data/cross_references.txt`
Output: `src/cross_reference/data/cross_refs_clean.csv`

---

## Import Query

```cypher
LOAD CSV WITH HEADERS FROM 'file:///cross_refs_clean.csv' AS row
MATCH (v1:Verse {osisRef: row.from_verse})
MATCH (v2:Verse {osisRef: row.to_verse})
MERGE (v1)-[:CROSS_REF {votes: toInteger(row.votes)}]->(v2)
```

### Step by step

1. Download from [https://www.openbible.info/labs/cross-references/](https://www.openbible.info/labs/cross-references/)
2. Place `cross_references.txt` in `src/cross_reference/data/`
3. Run the cleaning script: `python src/cross_reference/scripts/clean_cross_refs.py`
4. Copy `cross_refs_clean.csv` into Neo4j's import folder
5. Create the index (run once): `CREATE INDEX verse_osisRef IF NOT EXISTS FOR (v:Verse) ON (v.osisRef)`
6. Run the import query in Neo4j Browser
7. Verify: `MATCH ()-[r:CROSS_REF]->() RETURN count(r)`  → should return ~256,648

---

## Useful Cypher Queries

**Top 10 strongest verse connections:**
```cypher
MATCH (v1:Verse)-[r:CROSS_REF]->(v2:Verse)
RETURN v1.osisRef, v2.osisRef, r.votes
ORDER BY r.votes DESC
LIMIT 10
```

**Cross-references per book (outgoing):**
```cypher
MATCH (b:Book)-[:CONTAINS]->(c:Chapter)-[:CONTAINS]->(v:Verse)-[r:CROSS_REF]->()
RETURN b.title, count(r) AS outgoing_refs
ORDER BY outgoing_refs DESC
```

**All verse pairs between two specific books:**
```cypher
MATCH (b1:Book {osisRef: 'Rom'})-[:CONTAINS]->()-[:CONTAINS]->(v1:Verse)
      -[r:CROSS_REF]->
      (v2:Verse)<-[:CONTAINS]-()<-[:CONTAINS]-(b2:Book {osisRef: '1Pet'})
RETURN v1.osisRef, v2.osisRef, r.votes
ORDER BY r.votes DESC
```
