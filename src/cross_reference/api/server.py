"""
VerseNet API Server
-------------------
FastAPI backend that queries Neo4j live and serves data
to the arc diagram visualization.

Run with:
    uvicorn server:app --reload --port 8000

Endpoints:
    GET /api/books              → all 66 books with chapter counts
    GET /api/cross-refs/books   → book-level aggregated cross-references
    GET /api/cross-refs/verses  → verse-level individual cross-references
    GET /api/verse/{osisRef}    → single verse text lookup
"""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from neo4j import GraphDatabase
import os

# ── Neo4j connection ──────────────────────────────────────────────────────────
NEO4J_URI      = os.getenv("NEO4J_URI",      "neo4j://127.0.0.1:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "818141428Martin")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))

# ── App setup ─────────────────────────────────────────────────────────────────
app = FastAPI(title="VerseNet API", version="1.0.0")

# Allow the HTML file to fetch from this API (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ── Helper ────────────────────────────────────────────────────────────────────
def run_query(cypher: str, params: dict = {}):
    with driver.session() as session:
        result = session.run(cypher, params)
        return [dict(record) for record in result]

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/api/books")
def get_books():
    """Return all 66 books with chapter counts and testament."""
    cypher = """
    MATCH (b:Book)-[:CONTAINS]->(c:Chapter)
    WITH b, count(c) AS chapterCount
    MATCH (t:Testament)-[:CONTAINS*1..2]->(b)
    RETURN b.osisRef      AS id,
           b.title        AS title,
           b.shortName    AS shortName,
           b.bookOrder    AS bookOrder,
           chapterCount,
           t.title        AS testament
    ORDER BY b.bookOrder
    """
    return run_query(cypher)


@app.get("/api/cross-refs/books")
def get_book_cross_refs(
    min_votes: int = Query(default=300, ge=1, description="Minimum total votes")
):
    """
    Return book-level aggregated cross-references.
    Each result is one book pair with the sum of all verse votes between them.
    """
    cypher = """
    MATCH (b1:Book)-[:CONTAINS]->(c1:Chapter)-[:CONTAINS]->(v1:Verse)
          -[r:CROSS_REF]->
          (v2:Verse)<-[:CONTAINS]-(c2:Chapter)<-[:CONTAINS]-(b2:Book)
    WITH b1, b2, sum(r.votes) AS totalVotes, count(r) AS refCount
    WHERE totalVotes >= $min_votes
    RETURN b1.osisRef  AS from_book,
           b2.osisRef  AS to_book,
           b1.bookOrder AS from_order,
           b2.bookOrder AS to_order,
           totalVotes,
           refCount
    ORDER BY totalVotes DESC
    """
    return run_query(cypher, {"min_votes": min_votes})


@app.get("/api/cross-refs/verses")
def get_verse_cross_refs(
    min_votes: int = Query(default=100, ge=1, description="Minimum votes per verse pair")
):
    """
    Return individual verse-to-verse cross-references.
    Each result is a single verse pair with its vote count.
    """
    cypher = """
    MATCH (b1:Book)-[:CONTAINS]->(c1:Chapter)-[:CONTAINS]->(v1:Verse)
          -[r:CROSS_REF]->
          (v2:Verse)<-[:CONTAINS]-(c2:Chapter)<-[:CONTAINS]-(b2:Book)
    WHERE r.votes >= $min_votes
    RETURN v1.osisRef  AS from_verse,
           v2.osisRef  AS to_verse,
           b1.osisRef  AS from_book,
           b2.osisRef  AS to_book,
           b1.bookOrder AS from_order,
           b2.bookOrder AS to_order,
           r.votes     AS votes
    ORDER BY r.votes DESC
    LIMIT 1000
    """
    return run_query(cypher, {"min_votes": min_votes})


@app.get("/api/verse/{osis_ref:path}")
def get_verse(osis_ref: str):
    """Return a single verse by osisRef (e.g. Gen.1.1)."""
    cypher = """
    MATCH (v:Verse {osisRef: $osisRef})
    RETURN v.osisRef   AS osisRef,
           v.verseText AS verseText,
           v.mdText    AS mdText
    """
    results = run_query(cypher, {"osisRef": osis_ref})
    return results[0] if results else {"error": "Verse not found"}


@app.get("/api/health")
def health():
    """Check if the API and Neo4j connection are working."""
    try:
        run_query("RETURN 1 AS ok")
        return {"status": "ok", "neo4j": "connected"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.on_event("shutdown")
def shutdown():
    driver.close()
