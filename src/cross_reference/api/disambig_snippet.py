    disambiguation = run_query("""
        MATCH (p:Person)
        WHERE toLower(p.name) = toLower($name)
        OPTIONAL MATCH (p)-[:CHILD_OF]->(parent:Person)
        OPTIONAL MATCH (v:Verse)-[:MENTIONS]->(p)
        OPTIONAL MATCH (p)-[:PARTICIPATED_IN]->(e:Event)
        WITH p, collect(DISTINCT parent.name)[0] AS parentName,
             count(DISTINCT v) AS verseCount,
             collect(DISTINCT e.title)[0] AS eventName
        RETURN p.name AS name, p.personId AS personId,
               p.description AS description,
               parentName, verseCount, eventName
        ORDER BY verseCount DESC
    """, {"name": name})