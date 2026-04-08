# Database Design

## Neo4j Schema

The VerseNet database contains 10 node types and 12 relationship types.

### Scripture hierarchy

```
(Testament)-[:CONTAINS]->(Division)-[:CONTAINS]->(Book)
          -[:CONTAINS]->(Chapter)-[:CONTAINS]->(Verse)
```

| Node | Count | Key Properties |
|---|---|---|
| Testament | 2 | title |
| Division | 10 | title |
| Book | 66 | title, slug, bookOrder, osisRef |
| Chapter | 1,189 | chapterNum, osisRef |
| Verse | 31,102 | verseText, osisRef, verseNum |

### People, places & events

| Node | Count | Key Properties |
|---|---|---|
| Person | 3,069 | name, gender, description |
| Place | 1,274 | name, latitude, longitude |
| Event | 395 | title, startDate |
| PeopleGroup | 20 | name |
| Year | 266 | isoYear, formattedYear |

### Reference

| Node | Count | Key Properties |
|---|---|---|
| Dictionary | 6,519 | term, dictText |

## Cross-Reference Relationship

The `CROSS_REF` relationship connects two `Verse` nodes:

```cypher
(v1:Verse)-[:CROSS_REF {votes: INTEGER}]->(v2:Verse)
```

### Properties

| Property | Type | Description |
|---|---|---|
| `votes` | Integer | Strength of the connection (from OpenBible dataset) |

## Import Query

```cypher
LOAD CSV WITH HEADERS FROM 'file:///cross_refs.csv' AS row
FIELDTERMINATOR '\t'
MATCH (v1:Verse {osisRef: row.from_verse})
MATCH (v2:Verse {osisRef: row.to_verse})
MERGE (v1)-[:CROSS_REF {votes: toInteger(row.votes)}]->(v2)
```

### Steps
1. Download the dataset from https://www.openbible.info/labs/cross-references/
2. Unzip and rename the file to `cross_refs.csv`
3. Place the file in Neo4j's `import` folder
4. Run the Cypher query above in Neo4j Browser
5. Verify: `MATCH ()-[r:CROSS_REF]->() RETURN count(r)`
