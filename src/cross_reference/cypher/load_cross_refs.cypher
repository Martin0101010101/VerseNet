// Step 1: Verify verse osisRef format
MATCH (v:Verse) RETURN v.osisRef LIMIT 5;

// Step 2: Count all verses
MATCH (v:Verse) RETURN count(v) AS total_verses;

// Step 3: Import cross-references from CSV
// Place cross_refs.csv in Neo4j's import folder first
LOAD CSV WITH HEADERS FROM 'file:///cross_refs.csv' AS row
FIELDTERMINATOR '\t'
MATCH (v1:Verse {osisRef: row.from_verse})
MATCH (v2:Verse {osisRef: row.to_verse})
MERGE (v1)-[:CROSS_REF {votes: toInteger(row.votes)}]->(v2);

// Step 4: Verify import
MATCH ()-[r:CROSS_REF]->() RETURN count(r) AS total_cross_refs;

// Step 5: Sample - top 10 strongest cross-references
MATCH (v1:Verse)-[r:CROSS_REF]->(v2:Verse)
RETURN v1.osisRef, v2.osisRef, r.votes
ORDER BY r.votes DESC
LIMIT 10;

// Step 6: Count cross-refs per book
MATCH (b:Book)-[:CONTAINS]->(c:Chapter)-[:CONTAINS]->(v:Verse)-[r:CROSS_REF]->()
RETURN b.title, count(r) AS outgoing_refs
ORDER BY outgoing_refs DESC;
