"""
VerseNet API server.

Run with:
    uvicorn src.cross_reference.api.server:app --reload --port 8000

Pages:
    GET /          -> Bible reader with the focus graph beside it (also at /read)
    GET /search    -> search page
    GET /arc       -> cross-reference arc diagram

API:
    GET /api/books
    GET /api/cross-refs/books
    GET /api/cross-refs/verses
    GET /api/verse/{osisRef}
    GET /api/chapter/{book}/{chapter}
    GET /api/focus/{verse|person|place|event}/{id}?k=9
    GET /api/define/{word}
    GET /api/focus-rules
    GET /api/health
    GET /api/search?q=Moses
    GET /api/entity/person/{name}
    GET /api/entity/place/{name}
    GET /api/entity/event/{title}
    GET /api/entity/book/{osisRef}
    GET /api/entity/dictionary/{term}
    GET /api/schema/relationships
    POST /api/qa/ask
"""

from __future__ import annotations

import os
import re
import time
import warnings
from contextlib import asynccontextmanager
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from neo4j import GraphDatabase
from pydantic import BaseModel, Field

from . import focus


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parents[2]
VIZ_DIR = BASE_DIR.parent / "viz"
ENV_FILE = PROJECT_ROOT / ".env"


def load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def parse_allowed_origins(value: str | None) -> list[str]:
    if not value:
        return [
            "http://127.0.0.1:8000",
            "http://localhost:8000",
        ]
    return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]


load_env_file(ENV_FILE)

NEO4J_URI = os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE") or None
ALLOWED_ORIGINS = parse_allowed_origins(os.getenv("VERSENET_ALLOWED_ORIGINS"))

CREDENTIALS_MESSAGE = (
    "Neo4j credentials are not configured. Create a .env file in the repo root with "
    "NEO4J_URI, NEO4J_USERNAME, and NEO4J_PASSWORD."
)
CREDENTIALS_CONFIGURED = bool(NEO4J_PASSWORD) and NEO4J_PASSWORD != "replace-with-your-password"
if not CREDENTIALS_CONFIGURED:
    # Don't crash on import: tests mock run_query and never need a real database.
    warnings.warn(CREDENTIALS_MESSAGE, RuntimeWarning, stacklevel=1)

# Neo4j Aura's certificate is signed by a root that some systems lack (a Windows
# computer that has never met it, an old container image). Add the certifi list
# so the certificate can be verified everywhere; see tools/_certs.py.
try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except ImportError:
    pass

# The driver connects lazily, so creating it without a running database is safe.
driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    driver.close()


app = FastAPI(title="VerseNet API", version="2.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def run_query(cypher: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    if not CREDENTIALS_CONFIGURED:
        raise HTTPException(status_code=503, detail=CREDENTIALS_MESSAGE)
    session_kwargs: dict[str, Any] = {}
    if NEO4J_DATABASE:
        session_kwargs["database"] = NEO4J_DATABASE

    with driver.session(**session_kwargs) as session:
        result = session.run(cypher, params or {})
        return [dict(record) for record in result]


def resolve_slug(label: Literal["Person", "Place"], key: str) -> str | None:
    """Return the slug of one Person/Place for a slug or a name.

    An exact slug match wins. A name shared by several people (26 Zechariahs,
    two places called Gibeah) resolves to the most-mentioned one, so "Jesus"
    opens Jesus Christ (1,831 verses), not the Jesus mentioned once.
    """
    rows = run_query(
        f"""
        MATCH (n:{label})
        WHERE n.slug = $key OR toLower(n.name) = toLower($key)
        RETURN n.slug AS slug
        ORDER BY CASE WHEN n.slug = $key THEN 0 ELSE 1 END,
                 COUNT {{ (n)<-[:MENTIONS]-() }} DESC, n.slug
        LIMIT 1
        """,
        {"key": key},
    )
    return rows[0]["slug"] if rows else None


REL_DISPLAY = {
    "PARTICIPATED_IN": {"label": "Life events", "icon": "\U0001F4C5"},
    "BORN_IN": {"label": "Born in", "icon": "\U0001F30D"},
    "DIED_IN": {"label": "Died in", "icon": "\u2020"},
    "CHILD_OF": {"label": "Parents", "icon": "\U0001F46A"},
    "PARENT_OF": {"label": "Children", "icon": "\U0001F476"},
    "PARTNER_OF": {"label": "Partner", "icon": "\U0001F48D"},
    "MEMBER_OF": {"label": "Tribe or group", "icon": "\U0001F3DB"},
    "WROTE": {"label": "Wrote", "icon": "\u270D"},
    "MENTIONS": {"label": "Mentioned in", "icon": "\U0001F4D6"},
    "DESCRIBES": {"label": "Described in", "icon": "\U0001F4DC"},
    "CONTAINS": {"label": "Contains", "icon": "\U0001F4C2"},
    "CROSS_REF": {"label": "Cross references", "icon": "\U0001F517"},
    "PART_OF": {"label": "Part of", "icon": "\U0001F517"},
}


def rel_display(rel_type: str) -> dict[str, str]:
    return REL_DISPLAY.get(rel_type, {"label": rel_type.replace("_", " ").title(), "icon": "->"})


def is_safe_rel_type(rel_type: str) -> bool:
    return bool(re.fullmatch(r"[A-Z_][A-Z0-9_]*", rel_type))


QA_INTENT_TYPES = {"entity_lookup", "thematic_lookup", "path_lookup", "mixed"}
QA_TESTAMENT_VALUES = {"ot", "nt", "both"}
QA_RATE_LIMIT_WINDOW_SEC = int(os.getenv("VERSENET_QA_RATE_LIMIT_WINDOW_SEC", "60"))
QA_RATE_LIMIT_MAX_REQUESTS = int(os.getenv("VERSENET_QA_RATE_LIMIT_MAX_REQUESTS", "30"))
QA_REQUEST_LOG: dict[str, list[float]] = defaultdict(list)


class QARequestFilters(BaseModel):
    testament: Literal["ot", "nt", "both"] = "both"
    books: list[str] = Field(default_factory=list)
    entityTypes: list[str] = Field(default_factory=lambda: ["Person", "Place", "Event", "Verse"])


class QARequest(BaseModel):
    question: str = Field(min_length=5, max_length=500)
    filters: QARequestFilters = Field(default_factory=QARequestFilters)
    maxSources: int = Field(default=8, ge=3, le=20)
    maxHops: int = Field(default=2, ge=1, le=4)
    includeDebug: bool = False


class QAIntent(BaseModel):
    type: Literal["entity_lookup", "thematic_lookup", "path_lookup", "mixed"]
    confidence: float


class QAFinding(BaseModel):
    text: str
    citationIds: list[str]


class QAAnswer(BaseModel):
    summary: str
    keyFindings: list[QAFinding]
    limitations: str


class QACitationPath(BaseModel):
    nodes: list[str]
    edges: list[str]


class QACitation(BaseModel):
    id: str
    type: Literal["verse", "entity", "path"]
    reference: str
    snippet: str
    sourceNodeId: str | None = None
    score: float
    scoreLabel: Literal["weak", "moderate", "strong"]
    scoreExplanation: str
    path: QACitationPath | None = None


class QAConfidence(BaseModel):
    overall: float
    label: Literal["low", "medium", "high"]


class QAMeta(BaseModel):
    retrievalMs: int
    generationMs: int
    totalMs: int
    sourceCount: int


class QAResponse(BaseModel):
    question: str
    intent: QAIntent
    answer: QAAnswer
    citations: list[QACitation]
    confidence: QAConfidence
    meta: QAMeta
    debug: dict[str, Any] | None = None


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _extract_keywords(question: str) -> list[str]:
    stop_words = {
        "what",
        "where",
        "when",
        "who",
        "how",
        "why",
        "does",
        "about",
        "with",
        "from",
        "into",
        "that",
        "this",
        "those",
        "these",
        "bible",
        "verse",
        "verses",
        "between",
        "connected",
        "connection",
        "show",
        "tell",
        "please",
    }
    words = re.findall(r"[A-Za-z']+", question.lower())
    filtered = [w for w in words if len(w) >= 4 and w not in stop_words]
    seen: set[str] = set()
    ordered: list[str] = []
    for word in filtered:
        if word not in seen:
            seen.add(word)
            ordered.append(word)
    return ordered[:5]


def _extract_candidate_names(question: str) -> list[str]:
    names = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b", question)
    banned = {"What", "Where", "When", "Who", "How", "Why", "Tell", "Show", "Please"}
    seen: set[str] = set()
    ordered: list[str] = []
    for name in names:
        if name in banned:
            continue
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered[:4]


def _classify_question(question: str) -> tuple[str, float]:
    q = question.lower()
    path_markers = ("connected", "connect", "relationship", "path", "between")
    entity_markers = ("who is", "tell me about", "profile", "biography")

    has_path = any(marker in q for marker in path_markers)
    has_entity = any(marker in q for marker in entity_markers)
    if has_path and has_entity:
        return "mixed", 0.8
    if has_path:
        return "path_lookup", 0.85
    if has_entity or _extract_candidate_names(question):
        return "entity_lookup", 0.75
    return "thematic_lookup", 0.7


def _verse_filter_clause(filters: QARequestFilters) -> tuple[str, dict[str, Any]]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if filters.testament in QA_TESTAMENT_VALUES and filters.testament != "both":
        if filters.testament == "ot":
            clauses.append("b.bookOrder < 40")
        else:
            clauses.append("b.bookOrder >= 40")

    if filters.books:
        params["books"] = filters.books
        clauses.append("(b.title IN $books OR b.osisRef IN $books)")

    if not clauses:
        return "", params
    return "WHERE " + " AND ".join(clauses), params


def _retrieve_thematic_evidence(
    question: str,
    filters: QARequestFilters,
    max_sources: int,
    debug_queries: list[str],
) -> list[dict[str, Any]]:
    keywords = _extract_keywords(question)
    if not keywords:
        keywords = [question.strip().lower()[:30]]

    where_clause, filter_params = _verse_filter_clause(filters)
    cypher = f"""
    UNWIND $keywords AS keyword
    MATCH (b:Book)-[:CONTAINS*2]->(v:Verse)
    {where_clause}
    WITH keyword, v
    WHERE toLower(v.verseText) CONTAINS keyword
    OPTIONAL MATCH (v)-[r:CROSS_REF]->(:Verse)
    WITH keyword, v, coalesce(max(r.votes), 0) AS maxVotes
    RETURN v.osisRef AS reference,
           v.verseText AS snippet,
           maxVotes AS votes,
           keyword AS keyword
    ORDER BY maxVotes DESC
    LIMIT $limit
    """
    params = {"keywords": keywords, "limit": max_sources * 3, **filter_params}
    debug_queries.append("thematic_verse_lookup")
    rows = run_query(cypher, params)

    evidence: list[dict[str, Any]] = []
    for row in rows:
        evidence.append(
            {
                "type": "verse",
                "reference": row["reference"],
                "snippet": _normalize_text(row.get("snippet") or "")[:220],
                "sourceNodeId": f"Verse:{row['reference']}",
                "votes": int(row.get("votes") or 0),
                "keyword": row.get("keyword") or "",
            }
        )
    return evidence


def _retrieve_entity_evidence(
    question: str,
    filters: QARequestFilters,
    max_sources: int,
    debug_queries: list[str],
) -> list[dict[str, Any]]:
    allowed_types = set(filters.entityTypes or ["Person", "Place", "Event", "Verse"])
    terms = _extract_candidate_names(question)
    if not terms:
        terms = _extract_keywords(question)
    if not terms:
        terms = [question.strip()[:40]]

    entity_cypher = """
    CALL {
        MATCH (p:Person)
        WHERE any(term IN $terms WHERE toLower(p.name) CONTAINS toLower(term))
        RETURN 'Person' AS entityType, p.name AS entityName
        LIMIT 5
        UNION ALL
        MATCH (pl:Place)
        WHERE any(term IN $terms WHERE toLower(pl.name) CONTAINS toLower(term))
        RETURN 'Place' AS entityType, pl.name AS entityName
        LIMIT 5
        UNION ALL
        MATCH (e:Event)
        WHERE any(term IN $terms WHERE toLower(e.title) CONTAINS toLower(term))
        RETURN 'Event' AS entityType, e.title AS entityName
        LIMIT 5
    }
    RETURN entityType, entityName
    """
    debug_queries.append("entity_candidates")
    entity_rows = run_query(entity_cypher, {"terms": terms})

    evidence: list[dict[str, Any]] = []
    for row in entity_rows:
        entity_type = row["entityType"]
        if entity_type not in allowed_types:
            continue

        entity_name = row["entityName"]
        evidence.append(
            {
                "type": "entity",
                "reference": f"{entity_type}: {entity_name}",
                "snippet": f"{entity_name} matched in {entity_type} nodes.",
                "sourceNodeId": f"{entity_type}:{entity_name}",
                "votes": 0,
            }
        )

        if entity_type == "Person":
            verse_cypher = """
            MATCH (b:Book)-[:CONTAINS*2]->(v:Verse)-[:MENTIONS]->(p:Person)
            WHERE toLower(p.name) = toLower($name)
            RETURN v.osisRef AS reference, v.verseText AS snippet
            ORDER BY v.verseId
            LIMIT $limit
            """
            where_clause, filter_params = _verse_filter_clause(filters)
            if where_clause:
                verse_cypher = verse_cypher.replace("WHERE toLower(p.name) = toLower($name)", f"WHERE toLower(p.name) = toLower($name) AND {where_clause[6:]}")
            debug_queries.append("entity_person_verses")
            verse_rows = run_query(verse_cypher, {"name": entity_name, "limit": max_sources, **filter_params})
            for verse_row in verse_rows:
                evidence.append(
                    {
                        "type": "verse",
                        "reference": verse_row["reference"],
                        "snippet": _normalize_text(verse_row.get("snippet") or "")[:220],
                        "sourceNodeId": f"Verse:{verse_row['reference']}",
                        "votes": 0,
                    }
                )

    return evidence


def _resolve_person_names_from_terms(terms: list[str], max_count: int = 2) -> list[str]:
    if not terms:
        return []

    cypher = """
    MATCH (p:Person)
    WHERE any(term IN $terms WHERE toLower(p.name) CONTAINS toLower(term))
    WITH p, reduce(score = 0, term IN $terms |
        score + CASE
            WHEN toLower(p.name) = toLower(term) THEN 3
            WHEN toLower(p.name) STARTS WITH toLower(term) THEN 2
            ELSE 1
        END
    ) AS matchScore
    RETURN p.name AS name, matchScore
    ORDER BY matchScore DESC, p.name
    LIMIT $limit
    """
    try:
        rows = run_query(cypher, {"terms": terms, "limit": max_count})
    except Exception:
        return []
    return [str(row["name"]) for row in rows if row.get("name")]


def _retrieve_path_evidence(
    question: str,
    max_hops: int,
    debug_queries: list[str],
) -> list[dict[str, Any]]:
    names = _extract_candidate_names(question)
    if len(names) < 2:
        fallback_terms = _extract_keywords(question)
        names = _resolve_person_names_from_terms(fallback_terms, max_count=2)
        if names:
            debug_queries.append("path_names_from_keyword_fallback")

    # Guard against same-person pairs, which cause Neo4j shortestPath to fail.
    unique_names: list[str] = []
    seen_lower: set[str] = set()
    for name in names:
        lower_name = name.lower()
        if lower_name in seen_lower:
            continue
        seen_lower.add(lower_name)
        unique_names.append(name)
    names = unique_names

    if len(names) < 2:
        return []

    path_cypher = f"""
    MATCH (a:Person), (b:Person)
    WHERE toLower(a.name) = toLower($nameA)
      AND toLower(b.name) = toLower($nameB)
      AND id(a) <> id(b)
    MATCH p = shortestPath((a)-[*..{max_hops}]-(b))
    RETURN [n IN nodes(p) | coalesce(n.name, n.title, n.osisRef, n.term, 'node')] AS nodes,
           [r IN relationships(p) | type(r)] AS edges,
           length(p) AS hops
    LIMIT 1
    """
    debug_queries.append("path_shortest_person_person")
    try:
        rows = run_query(path_cypher, {"nameA": names[0], "nameB": names[1]})
    except Exception:
        debug_queries.append("path_shortest_person_person_failed")
        return []
    if not rows:
        return []

    row = rows[0]
    node_labels = [str(node_name) for node_name in row.get("nodes") or []]
    edges = [str(edge_name) for edge_name in row.get("edges") or []]
    hops = int(row.get("hops") or 0)
    if not node_labels:
        return []

    reference = f"{names[0]} -> {names[1]}"
    return [
        {
            "type": "path",
            "reference": reference,
            "snippet": f"Path with {hops} hops connecting {names[0]} and {names[1]}.",
            "sourceNodeId": f"Path:{reference}",
            "votes": 0,
            "path": {"nodes": node_labels, "edges": edges},
            "hops": hops,
        }
    ]


def _score_evidence(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for item in evidence:
        votes = int(item.get("votes") or 0)
        if item["type"] == "path":
            hops = int(item.get("hops") or 1)
            score = 0.88 - (0.07 * max(hops - 1, 0))
        elif item["type"] == "entity":
            score = 0.62
        else:
            score = 0.55 + min(votes / 1500.0, 0.3)
        item["score"] = round(max(0.05, min(score, 0.99)), 3)
    return evidence


def _dedupe_evidence(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:
    best_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for item in evidence:
        key = (item["type"], item["reference"])
        existing = best_by_key.get(key)
        if not existing or item["score"] > existing["score"]:
            best_by_key[key] = item
    return list(best_by_key.values())


def _confidence_label(score: float) -> Literal["low", "medium", "high"]:
    if score >= 0.8:
        return "high"
    if score >= 0.5:
        return "medium"
    return "low"


def _citation_score_label(score: float) -> Literal["weak", "moderate", "strong"]:
    if score >= 0.8:
        return "strong"
    if score >= 0.6:
        return "moderate"
    return "weak"


def _citation_score_explanation(item: dict[str, Any]) -> str:
    item_type = item.get("type")
    if item_type == "path":
        hops = int(item.get("hops") or 0)
        if hops <= 1:
            return "Direct graph path between entities."
        return f"Graph path found with {hops} hops; shorter paths score higher."

    if item_type == "entity":
        return "Entity node matched your question terms."

    votes = int(item.get("votes") or 0)
    if votes > 0:
        return f"Verse evidence plus cross-reference support (votes: {votes})."
    return "Verse text matched, but with limited cross-reference strength for this query."


def _client_key(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _qa_rate_limit_allow(client_key: str, now: float | None = None) -> bool:
    if QA_RATE_LIMIT_MAX_REQUESTS <= 0:
        return True
    current = now if now is not None else time.time()
    window_start = current - QA_RATE_LIMIT_WINDOW_SEC
    history = QA_REQUEST_LOG[client_key]

    while history and history[0] < window_start:
        history.pop(0)

    if len(history) >= QA_RATE_LIMIT_MAX_REQUESTS:
        return False

    history.append(current)
    return True


def _build_findings(citations: list[QACitation]) -> list[QAFinding]:
    if not citations:
        return []

    findings: list[QAFinding] = []
    top = citations[0]
    findings.append(
        QAFinding(
            text=f"Primary supporting source: {top.reference}.",
            citationIds=[top.id],
        )
    )

    top_verse = next((citation for citation in citations if citation.type == "verse"), None)
    if top_verse:
        findings.append(
            QAFinding(
                text=f"Verse evidence centers on {top_verse.reference} with direct textual support.",
                citationIds=[top_verse.id],
            )
        )

    top_path = next((citation for citation in citations if citation.type == "path"), None)
    if top_path:
        findings.append(
            QAFinding(
                text=f"Graph path evidence is available via {top_path.reference}.",
                citationIds=[top_path.id],
            )
        )

    if len(findings) < 2 and len(citations) >= 2:
        findings.append(
            QAFinding(
                text="Multiple evidence sources support this answer.",
                citationIds=[citations[0].id, citations[1].id],
            )
        )

    return findings[:3]


def _build_insufficient_response(
    question: str,
    intent_type: str,
    intent_confidence: float,
    retrieval_ms: int,
    include_debug: bool,
    debug_data: dict[str, Any],
) -> QAResponse:
    confidence_score = 0.2
    return QAResponse(
        question=question,
        intent=QAIntent(type=intent_type, confidence=round(intent_confidence, 3)),
        answer=QAAnswer(
            summary="I cannot answer reliably from current graph evidence.",
            keyFindings=[],
            limitations="No sufficient verse, entity, or path evidence matched this question.",
        ),
        citations=[],
        confidence=QAConfidence(overall=confidence_score, label=_confidence_label(confidence_score)),
        meta=QAMeta(
            retrievalMs=retrieval_ms,
            generationMs=0,
            totalMs=retrieval_ms,
            sourceCount=0,
        ),
        debug=debug_data if include_debug else None,
    )


def _compose_answer(
    question: str,
    intent_type: str,
    intent_confidence: float,
    evidence: list[dict[str, Any]],
    max_sources: int,
    retrieval_ms: int,
    generation_ms: int,
    include_debug: bool,
    debug_data: dict[str, Any],
) -> QAResponse:
    scored = _score_evidence(evidence)
    deduped = _dedupe_evidence(scored)
    ranked = sorted(deduped, key=lambda item: item["score"], reverse=True)[:max_sources]

    if len(ranked) < 2 or (sum(item["score"] for item in ranked) / len(ranked)) < 0.45:
        return _build_insufficient_response(
            question=question,
            intent_type=intent_type,
            intent_confidence=intent_confidence,
            retrieval_ms=retrieval_ms,
            include_debug=include_debug,
            debug_data=debug_data,
        )

    citations: list[QACitation] = []
    for index, item in enumerate(ranked, start=1):
        citation_path = None
        if item["type"] == "path" and item.get("path"):
            citation_path = QACitationPath(
                nodes=item["path"].get("nodes") or [],
                edges=item["path"].get("edges") or [],
            )
        citations.append(
            QACitation(
                id=f"c{index}",
                type=item["type"],
                reference=item["reference"],
                snippet=item.get("snippet") or "",
                sourceNodeId=item.get("sourceNodeId"),
                score=float(item["score"]),
                scoreLabel=_citation_score_label(float(item["score"])),
                scoreExplanation=_citation_score_explanation(item),
                path=citation_path,
            )
        )

    findings = _build_findings(citations)
    summary = ""
    if intent_type == "path_lookup":
        summary = "Graph paths and supporting verses indicate meaningful connections for this question."
    elif intent_type == "entity_lookup":
        summary = "Entity matches and verse mentions provide the strongest evidence for this answer."
    elif intent_type == "mixed":
        summary = "The answer combines entity evidence with graph path relationships and verse support."
    else:
        summary = "Theme-relevant verses and cross-reference signals support this answer."

    if not findings:
        findings = [
            QAFinding(
                text="Top evidence points are grounded in retrieved graph nodes and verse relationships.",
                citationIds=[citations[0].id],
            )
        ]

    average_score = sum(citation.score for citation in citations) / len(citations)
    overall_confidence = max(0.2, min(0.99, (average_score * 0.8) + (intent_confidence * 0.2)))
    total_ms = retrieval_ms + generation_ms

    return QAResponse(
        question=question,
        intent=QAIntent(type=intent_type, confidence=round(intent_confidence, 3)),
        answer=QAAnswer(
            summary=summary,
            keyFindings=findings,
            limitations="Results reflect available graph data and cross-reference edges, not doctrinal conclusions.",
        ),
        citations=citations,
        confidence=QAConfidence(overall=round(overall_confidence, 3), label=_confidence_label(overall_confidence)),
        meta=QAMeta(
            retrievalMs=retrieval_ms,
            generationMs=generation_ms,
            totalMs=total_ms,
            sourceCount=len(citations),
        ),
        debug=debug_data if include_debug else None,
    )


@app.get("/")
def serve_home() -> FileResponse:
    return FileResponse(VIZ_DIR / "read.html")


@app.get("/search")
def serve_search() -> FileResponse:
    return FileResponse(VIZ_DIR / "search.html")


@app.get("/arc")
def serve_arc() -> FileResponse:
    return FileResponse(VIZ_DIR / "arc_diagram.html")


@app.get("/read")
def serve_reader() -> FileResponse:
    return FileResponse(VIZ_DIR / "read.html")


@app.get("/api/chapter/{book}/{chapter}")
def get_chapter(book: str, chapter: int) -> dict[str, Any]:
    """One chapter in one query: every verse with its text and linked text (mdText)."""
    rows = run_query(
        """
        MATCH (b:Book)-[:CONTAINS]->(c:Chapter {chapterNum: $chapter})-[:CONTAINS]->(v:Verse)
        WHERE toLower(b.osisRef) = toLower($book)
        RETURN b.osisRef AS book, b.title AS title, v.osisRef AS osisRef,
               toInteger(v.verseNum) AS num, v.verseText AS text, v.mdText AS mdText
        ORDER BY v.verseId
        """,
        {"book": book, "chapter": chapter},
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Chapter not found: {book} {chapter}")
    return {
        "book": rows[0]["book"],
        "title": rows[0]["title"],
        "chapter": chapter,
        "verses": [{"osisRef": r["osisRef"], "num": r["num"], "text": r["text"], "mdText": r["mdText"]} for r in rows],
    }


@app.get("/api/books")
def get_books() -> list[dict[str, Any]]:
    cypher = """
    MATCH (b:Book)-[:CONTAINS]->(c:Chapter)
    WITH b, count(c) AS chapterCount
    MATCH (t:Testament)-[:CONTAINS*1..2]->(b)
    // DISTINCT: a Testament reaches each Book twice, directly and through its Division.
    RETURN DISTINCT b.osisRef AS id, b.title AS title, b.shortName AS shortName,
           b.bookOrder AS bookOrder, chapterCount, t.title AS testament
    ORDER BY b.bookOrder
    """
    return run_query(cypher)


@app.get("/api/cross-refs/books")
def get_book_cross_refs(min_votes: int = Query(default=300, ge=1)) -> list[dict[str, Any]]:
    cypher = """
    MATCH (b1:Book)-[:CONTAINS]->(:Chapter)-[:CONTAINS]->(:Verse)
          -[r:CROSS_REF]->(:Verse)<-[:CONTAINS]-(:Chapter)<-[:CONTAINS]-(b2:Book)
    WITH b1, b2, sum(r.votes) AS totalVotes, count(r) AS refCount
    WHERE totalVotes >= $min_votes
    RETURN b1.osisRef AS from_book, b2.osisRef AS to_book,
           b1.bookOrder AS from_order, b2.bookOrder AS to_order,
           totalVotes, refCount
    ORDER BY totalVotes DESC
    """
    return run_query(cypher, {"min_votes": min_votes})


@app.get("/api/cross-refs/verses")
def get_verse_cross_refs(min_votes: int = Query(default=100, ge=1)) -> list[dict[str, Any]]:
    cypher = """
    MATCH (b1:Book)-[:CONTAINS]->(:Chapter)-[:CONTAINS]->(v1:Verse)
          -[r:CROSS_REF]->(v2:Verse)<-[:CONTAINS]-(:Chapter)<-[:CONTAINS]-(b2:Book)
    WHERE r.votes >= $min_votes
    RETURN v1.osisRef AS from_verse, v2.osisRef AS to_verse,
           b1.osisRef AS from_book, b2.osisRef AS to_book,
           b1.bookOrder AS from_order, b2.bookOrder AS to_order,
           r.votes AS votes
    ORDER BY r.votes DESC
    LIMIT 1000
    """
    return run_query(cypher, {"min_votes": min_votes})


CONFIDENCE_LEVELS = {"low": 0, "medium": 1, "high": 2}


@app.get("/api/cross-refs/verse/{osis_ref}")
def get_cross_refs_for_verse(
    osis_ref: str,
    min_confidence: Literal["low", "medium", "high"] = Query(default="low"),
    direction: Literal["both", "outgoing", "incoming"] = Query(default="both"),
    limit: int = Query(default=50, ge=1, le=500),
) -> dict[str, Any]:
    """All cross-references for one verse, strongest first.

    outgoing = this verse points to another; incoming = another verse points here.
    Range references (e.g. John 1:1-3) carry rangeEnd/rangeSize.
    """
    exists = run_query("MATCH (v:Verse {osisRef: $ref}) RETURN v.verseText AS text", {"ref": osis_ref})
    if not exists:
        raise HTTPException(status_code=404, detail=f"Verse not found: {osis_ref}")

    cypher = """
    MATCH (v:Verse {osisRef: $ref})-[r:CROSS_REF]-(other:Verse)
    WITH v, r, other, CASE WHEN startNode(r) = v THEN 'outgoing' ELSE 'incoming' END AS dir
    WHERE ($direction = 'both' OR dir = $direction)
      AND $levels[r.confidence] >= $min_level
    RETURN other.osisRef AS osisRef,
           other.verseText AS verseText,
           dir AS direction,
           r.votes AS votes,
           r.confidence AS confidence,
           r.isRange AS isRange,
           r.rangeEnd AS rangeEnd,
           r.rangeSize AS rangeSize,
           r.sameBook AS sameBook,
           r.crossTestament AS crossTestament,
           r.reciprocal AS reciprocal
    ORDER BY r.votes DESC
    LIMIT $limit
    """
    refs = run_query(cypher, {
        "ref": osis_ref,
        "direction": direction,
        "levels": CONFIDENCE_LEVELS,
        "min_level": CONFIDENCE_LEVELS[min_confidence],
        "limit": limit,
    })
    return {
        "osisRef": osis_ref,
        "verseText": exists[0]["text"],
        "count": len(refs),
        "crossReferences": refs,
    }


@app.get("/api/focus/{node_type}/{node_id:path}")
def get_focus(
    node_type: Literal["verse", "person", "place", "event"],
    node_id: str,
    k: int = Query(default=focus.DEFAULT_K, ge=1, le=focus.MAX_K),
) -> dict[str, Any]:
    """The few most relevant neighbours of one node, as nodes + edges.

    id is an osisRef for a verse (John.3.16), a slug or name for a person or
    place (david_994, David), and the title for an event. The rules for what
    is chosen live in focus.py.
    """
    if node_type in {"person", "place"}:
        node_id = resolve_slug("Person" if node_type == "person" else "Place", node_id) or node_id
    try:
        return focus.build_focus(run_query, node_type, node_id, k)
    except focus.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/focus-rules")
def get_focus_rules() -> dict[str, Any]:
    """The numbers behind the focus graph, shown on the reader's "How it works" panel."""
    return focus.rules()


@app.get("/api/define/{word}")
def define_word(word: str) -> dict[str, Any]:
    """Dictionary entries for a word in the text (plural and possessive forms are tried too)."""
    return focus.define(run_query, word)


@app.get("/api/verse/{osis_ref:path}")
def get_verse(osis_ref: str) -> dict[str, Any]:
    cypher = """
    MATCH (v:Verse {osisRef: $osisRef})
    RETURN v.osisRef AS osisRef, v.verseText AS verseText, v.mdText AS mdText
    """
    results = run_query(cypher, {"osisRef": osis_ref})
    return results[0] if results else {"error": "Verse not found"}


@app.get("/api/health")
def health() -> dict[str, str]:
    try:
        run_query("RETURN 1 AS ok")
        return {"status": "ok", "neo4j": "connected"}
    except Exception as exc:  # pragma: no cover - exercised in live use
        return {"status": "error", "message": str(exc)}


# ---------------------------------------------------------------------------
# Search
#
# Primary engine: Neo4j full-text (Lucene) indexes, created by
# tools/search_indexes.py:
#   entity_name_ft  Person/Place/Event/Book/Dictionary names (standard analyzer)
#   verse_text_ft   Verse text (english analyzer: whole words, stemming)
# If those indexes do not exist yet, /api/search falls back to the original
# substring search, so the page keeps working either way.
# ---------------------------------------------------------------------------
SEARCH_TOKEN = re.compile(r"[A-Za-z0-9]+")
NAME_TYPE_LIMITS = {"Person": 10, "Place": 5, "Event": 5, "Book": 5, "Dictionary": 5}
VERSE_LIMIT = 20
SEARCH_TYPE_ORDER = ["Person", "Place", "Event", "Book", "Dictionary", "Verse"]


def search_tokens(q: str) -> list[str]:
    """Lowercase word tokens. Only letters and digits survive, so user input can
    never inject Lucene syntax; lowercase 'and'/'or' are not Lucene operators."""
    return [t.lower() for t in SEARCH_TOKEN.findall(q)][:8]


NAME_FUZZY_THRESHOLD = 3  # fewer exact/prefix name hits than this -> also try close spellings
# Small words that would otherwise match names like "the giant in Gath".
NAME_STOPWORDS = {
    "a", "an", "and", "as", "at", "be", "by", "for", "from", "he", "his", "i", "in", "is", "it",
    "me", "my", "not", "of", "on", "or", "that", "the", "their", "they", "this", "to", "unto",
    "was", "we", "with", "ye", "you",
}


def name_lucene_query(tokens: list[str], fuzzy: bool = False) -> str:
    """Exact word (strongest), then prefix. With fuzzy=True, also close
    spellings (glbeah -> Gibeah); used only when the strict query finds little,
    so a correct spelling like 'Jesus' is not padded with look-alikes."""
    parts = []
    if len(tokens) > 1:
        parts.append('"' + " ".join(tokens) + '"^8')
    words = [t for t in tokens if t not in NAME_STOPWORDS] or tokens
    for t in words:
        alts = [f"{t}^4", f"{t}*^2"]
        if fuzzy and len(t) >= 4:
            alts.append(f"{t}~{1 if len(t) < 7 else 2}")
        parts.append("(" + " OR ".join(alts) + ")")
    return " OR ".join(parts)


def verse_lucene_query(tokens: list[str], mode: str) -> str:
    """mode 'all': every word must appear, the exact phrase ranks highest.
    mode 'any': any word may appear. mode 'fuzzy': all words, typos allowed."""
    if mode == "fuzzy":
        return " AND ".join(f"{t}~1" if len(t) >= 5 else t for t in tokens)
    if len(tokens) == 1:
        return tokens[0]
    if mode == "any":
        return " OR ".join(tokens)
    return "(" + " AND ".join(tokens) + ') OR "' + " ".join(tokens) + '"^4'


NAME_SEARCH_CYPHER = """
CALL db.index.fulltext.queryNodes('entity_name_ft', $q, {limit: 300}) YIELD node, score
WITH node, score, labels(node)[0] AS type,
     CASE WHEN node:Person OR node:Place THEN COUNT { (node)<-[:MENTIONS]-() }
          WHEN node:Event THEN COUNT { (node)<-[:DESCRIBES]-() }
          ELSE 0 END AS mentions
RETURN type,
       CASE type WHEN 'Person' THEN coalesce(node.title, node.name)
                 WHEN 'Place' THEN node.name
                 WHEN 'Dictionary' THEN node.term
                 ELSE node.title END AS label,
       CASE type WHEN 'Person' THEN node.slug
                 WHEN 'Place' THEN node.slug
                 WHEN 'Event' THEN node.title
                 WHEN 'Book' THEN node.osisRef
                 ELSE node.term END AS id,
       CASE type WHEN 'Dictionary' THEN node.dictText ELSE node.description END AS description,
       CASE type WHEN 'Place' THEN node.featureType
                 WHEN 'Event' THEN node.startDate
                 WHEN 'Book' THEN toString(node.bookOrder)
                 ELSE null END AS extra,
       mentions,
       toLower(coalesce(node.name, node.title, node.term)) = $exact AS exact,
       score * (1 + log10(1 + mentions) / 2) AS rank
ORDER BY exact DESC, rank DESC
"""

VERSE_SEARCH_CYPHER = """
CALL db.index.fulltext.queryNodes('verse_text_ft', $q, {limit: 2000}) YIELD node, score
WITH node, score, COUNT { (node)-[:CROSS_REF]-() } AS refs
RETURN node.osisRef AS label, node.osisRef AS id, node.verseText AS description,
       refs, score * (1 + log10(1 + refs) / 3) AS rank
ORDER BY rank DESC
LIMIT $limit
"""

VERSE_COUNT_CYPHER = """
CALL db.index.fulltext.queryNodes('verse_text_ft', $q, {limit: 50000}) YIELD node
RETURN count(node) AS total
"""


def _fulltext_search(query: str) -> dict[str, Any]:
    tokens = search_tokens(query)
    grouped: dict[str, list[dict[str, Any]]] = {}
    if not tokens:
        return {"results": grouped, "true_verse_count": 0, "verse_match": None}

    # Verses first: whether the words appear in scripture decides if a
    # typo-tolerant name search makes sense ("shepherd" is a word, "glbeah" a typo).
    verse_match = None
    verses: list[dict[str, Any]] = []
    total = 0
    for mode in ("all", "any", "fuzzy") if len(tokens) > 1 else ("all", "fuzzy"):
        lucene = verse_lucene_query(tokens, mode)
        verses = run_query(VERSE_SEARCH_CYPHER, {"q": lucene, "limit": VERSE_LIMIT})
        if verses:
            total = run_query(VERSE_COUNT_CYPHER, {"q": lucene})[0]["total"]
            verse_match = mode
            break

    exact = " ".join(tokens)
    name_rows = run_query(NAME_SEARCH_CYPHER, {"q": name_lucene_query(tokens), "exact": exact})
    if len(name_rows) < NAME_FUZZY_THRESHOLD and verse_match != "all":
        name_rows = run_query(NAME_SEARCH_CYPHER, {"q": name_lucene_query(tokens, fuzzy=True), "exact": exact})

    seen: set[tuple[str, str]] = set()
    for row in name_rows:
        item_type = row["type"]
        if item_type not in NAME_TYPE_LIMITS or row["id"] is None:
            continue
        key = (item_type, row["id"])
        if key in seen or len(grouped.get(item_type, [])) >= NAME_TYPE_LIMITS[item_type]:
            continue
        seen.add(key)
        description = row["description"] or ""
        if not description and row["mentions"]:
            description = f"Mentioned in {row['mentions']} verse{'s' if row['mentions'] != 1 else ''}"
        grouped.setdefault(item_type, []).append({
            "label": row["label"],
            "id": row["id"],
            "description": description[:200],
            "extra": row["extra"],
        })

    if verses:
        grouped["Verse"] = [
            {"label": v["label"], "id": v["id"], "description": (v["description"] or "")[:200], "extra": v["refs"]}
            for v in verses
        ]
    return {"results": grouped, "true_verse_count": total, "verse_match": verse_match}


def _basic_search(query: str) -> dict[str, Any]:
    """Original substring search, used until the full-text indexes exist."""
    cypher = """
    CALL {
        MATCH (p:Person)
        WHERE toLower(p.name) CONTAINS toLower($query)
        RETURN coalesce(p.title, p.name) AS label, 'Person' AS type,
               p.slug AS id, p.description AS description,
               null AS extra
        ORDER BY CASE WHEN toLower(p.name) = toLower($query) THEN 0 ELSE 1 END,
                 COUNT { (p)<-[:MENTIONS]-() } DESC
        LIMIT 10

        UNION ALL

        MATCH (pl:Place)
        WHERE toLower(pl.name) CONTAINS toLower($query)
        RETURN pl.name AS label, 'Place' AS type,
               pl.slug AS id, pl.description AS description,
               pl.featureType AS extra
        ORDER BY CASE WHEN toLower(pl.name) = toLower($query) THEN 0 ELSE 1 END,
                 COUNT { (pl)<-[:MENTIONS]-() } DESC
        LIMIT 5

        UNION ALL

        MATCH (e:Event)
        WHERE toLower(e.title) CONTAINS toLower($query)
        RETURN e.title AS label, 'Event' AS type,
               e.title AS id, null AS description,
               e.startDate AS extra
        LIMIT 5

        UNION ALL

        MATCH (b:Book)
        WHERE toLower(b.title) CONTAINS toLower($query)
           OR toLower(b.shortName) CONTAINS toLower($query)
        RETURN b.title AS label, 'Book' AS type,
               b.osisRef AS id, null AS description,
               toString(b.bookOrder) AS extra
        LIMIT 5

        UNION ALL

        MATCH (d:Dictionary)
        WHERE toLower(d.term) CONTAINS toLower($query)
        RETURN d.term AS label, 'Dictionary' AS type,
               d.term AS id, d.dictText AS description,
               null AS extra
        LIMIT 5

        UNION ALL

        MATCH (v:Verse)
        WHERE toLower(v.verseText) CONTAINS toLower($query)
        RETURN v.osisRef AS label, 'Verse' AS type,
               v.osisRef AS id, v.verseText AS description,
               null AS extra
        LIMIT 20
    }
    RETURN label, type, id, description, extra
    """
    results = run_query(cypher, {"query": query})
    verse_total_result = run_query(
        """
        MATCH (v:Verse)
        WHERE toLower(v.verseText) CONTAINS toLower($query)
        RETURN count(v) AS total
        """,
        {"query": query},
    )
    grouped: dict[str, list[dict[str, Any]]] = {}
    seen: set[tuple[str, str]] = set()
    for result in results:
        key = (result["type"], result["id"])
        if key in seen:
            continue
        seen.add(key)
        grouped.setdefault(result["type"], []).append(
            {
                "label": result["label"],
                "id": result["id"],
                "description": (result["description"] or "")[:200] if result["description"] else "",
                "extra": result["extra"],
            }
        )
    return {
        "results": grouped,
        "true_verse_count": verse_total_result[0]["total"] if verse_total_result else 0,
        "verse_match": "substring",
    }


@app.get("/api/search")
def search(q: str = Query(..., min_length=1)) -> dict[str, Any]:
    query = q.strip()
    try:
        found = _fulltext_search(query)
        engine = "fulltext"
    except HTTPException:
        raise
    except Exception:  # full-text indexes missing (or unsupported): use the original search
        found = _basic_search(query)
        engine = "basic"

    grouped = {t: found["results"][t] for t in SEARCH_TYPE_ORDER if t in found["results"]}
    return {
        "query": query,
        "total": sum(len(items) for items in grouped.values()),
        "true_verse_count": found["true_verse_count"],
        "results": grouped,
        "engine": engine,
        "verse_match": found["verse_match"],
    }

@app.get("/api/entity/person/{name:path}")
def get_person(name: str) -> dict[str, Any]:
    slug = resolve_slug("Person", name)
    if not slug:
        return {"error": f"Person '{name}' not found"}
    person_data = run_query(
        """
        MATCH (p:Person {slug: $slug})
        RETURN p.name AS name, p.title AS title, p.slug AS slug,
               p.description AS description,
               p.gender AS gender, p.personId AS personId,
               p.alsoCalled AS alsoCalled, p.status AS status
        """,
        {"slug": slug},
    )
    person = person_data[0]

    outgoing = run_query(
        """
        MATCH (p:Person {slug: $slug})-[r]->(connected)
        RETURN type(r) AS relationship,
               labels(connected)[0] AS node_type,
               count(*) AS count
        ORDER BY count DESC
        """,
        {"slug": slug},
    )

    relationship_data: dict[str, Any] = {}
    for rel in outgoing:
        rel_type = rel["relationship"]
        if rel_type in {"MENTIONS", "CROSS_REF"} or not is_safe_rel_type(rel_type):
            continue

        data = run_query(
            f"""
            MATCH (p:Person {{slug: $slug}})-[r:{rel_type}]->(connected)
            RETURN connected
            LIMIT 20
            """,
            {"slug": slug},
        )
        display = rel_display(rel_type)
        relationship_data[rel_type] = {
            "label": display["label"],
            "icon": display["icon"],
            "direction": "outgoing",
            "node_type": rel["node_type"],
            "count": rel["count"],
            "data": [dict(item["connected"]) for item in data],
        }

    verse_by_book = run_query(
        """
        MATCH (v:Verse)-[:MENTIONS]->(p:Person {slug: $slug})
        MATCH (b:Book)-[:CONTAINS*2]->(v)
        RETURN b.title AS book, b.bookOrder AS order, count(v) AS count
        ORDER BY count DESC
        LIMIT 10
        """,
        {"slug": slug},
    )

    verse_sample = run_query(
        """
        MATCH (v:Verse)-[:MENTIONS]->(p:Person {slug: $slug})
        RETURN v.osisRef AS ref, v.verseText AS text
        ORDER BY v.verseId
        LIMIT 5
        """,
        {"slug": slug},
    )

    total_verses = run_query(
        """
        MATCH (v:Verse)-[:MENTIONS]->(p:Person {slug: $slug})
        RETURN count(v) AS total
        """,
        {"slug": slug},
    )

    nt_verses = run_query(
        """
        MATCH (v:Verse)-[:MENTIONS]->(p:Person {slug: $slug})
        MATCH (b:Book)-[:CONTAINS*2]->(v)
        WHERE b.bookOrder >= 40
        RETURN v.osisRef AS ref, v.verseText AS text, b.title AS book
        ORDER BY b.bookOrder
        LIMIT 5
        """,
        {"slug": slug},
    )

    disambiguation = run_query(
        """
        MATCH (p:Person)
        WHERE toLower(p.name) = toLower($name)
        RETURN p.name AS name, p.title AS title, p.slug AS slug,
               p.personId AS personId, p.description AS description,
               COUNT { (p)<-[:MENTIONS]-() } AS verses
        ORDER BY verses DESC, p.slug
        """,
        {"name": person["name"]},
    )

    return {
        "person": person,
        "relationships": relationship_data,
        "verse_by_book": verse_by_book,
        "verse_sample": verse_sample,
        "total_verses": total_verses[0]["total"] if total_verses else 0,
        "nt_appearances": nt_verses,
        "disambiguation": disambiguation if len(disambiguation) > 1 else [],
    }


@app.get("/api/entity/place/{name:path}")
def get_place(name: str) -> dict[str, Any]:
    slug = resolve_slug("Place", name)
    if not slug:
        return {"error": f"Place '{name}' not found"}
    place_data = run_query(
        """
        MATCH (pl:Place {slug: $slug})
        RETURN pl.name AS name, pl.slug AS slug, pl.description AS description,
               pl.latitude AS latitude, pl.longitude AS longitude,
               pl.featureType AS featureType
        """,
        {"slug": slug},
    )

    verses = run_query(
        """
        MATCH (v:Verse)-[:MENTIONS]->(pl:Place {slug: $slug})
        RETURN v.osisRef AS ref, v.verseText AS text
        LIMIT 5
        """,
        {"slug": slug},
    )

    verse_total = run_query(
        """
        MATCH (v:Verse)-[:MENTIONS]->(pl:Place {slug: $slug})
        RETURN count(v) AS total
        """,
        {"slug": slug},
    )

    people_born = run_query(
        """
        MATCH (p:Person)-[:BORN_IN]->(pl:Place {slug: $slug})
        RETURN p.name AS name, p.slug AS slug
        LIMIT 10
        """,
        {"slug": slug},
    )
    people_died = run_query(
        """
        MATCH (p:Person)-[:DIED_IN]->(pl:Place {slug: $slug})
        RETURN p.name AS name, p.slug AS slug
        LIMIT 10
        """,
        {"slug": slug},
    )
    same_name = run_query(
        """
        MATCH (pl:Place)
        WHERE toLower(pl.name) = toLower($name)
        RETURN pl.name AS name, pl.slug AS slug, pl.featureType AS featureType,
               pl.latitude AS latitude, pl.longitude AS longitude,
               COUNT { (pl)<-[:MENTIONS]-() } AS verses
        ORDER BY verses DESC, pl.slug
        """,
        {"name": place_data[0]["name"]},
    )
    return {
        "place": place_data[0],
        "same_name": same_name if len(same_name) > 1 else [],
        "verses": verses,
        "people_born": people_born,
        "people_died": people_died,
        "total_verses": verse_total[0]["total"] if verse_total else 0,
    }


@app.get("/api/entity/event/{title:path}")
def get_event(title: str) -> dict[str, Any]:
    event_data = run_query(
        """
        MATCH (e:Event)
        WHERE toLower(e.title) = toLower($title) OR e.title = $title
        RETURN e.title AS title, e.startDate AS startDate,
               e.duration AS duration
        LIMIT 1
        """,
        {"title": title},
    )
    if not event_data:
        return {"error": f"Event '{title}' not found"}

    people = run_query(
        """
        MATCH (p:Person)-[:PARTICIPATED_IN]->(e:Event)
        WHERE toLower(e.title) = toLower($title) OR e.title = $title
        RETURN p.name AS name, p.slug AS slug
        LIMIT 20
        """,
        {"title": title},
    )

    verses = run_query(
        """
        MATCH (v:Verse)-[:DESCRIBES]->(e:Event)
        WHERE toLower(e.title) = toLower($title) OR e.title = $title
        RETURN v.osisRef AS ref, v.verseText AS text
        LIMIT 5
        """,
        {"title": title},
    )
    return {"event": event_data[0], "people": people, "verses": verses}


@app.get("/api/entity/book/{osis_ref:path}")
def get_book(osis_ref: str) -> dict[str, Any]:
    book_data = run_query(
        """
        MATCH (b:Book)
        WHERE toLower(b.osisRef) = toLower($osisRef)
           OR toLower(b.title) = toLower($osisRef)
        OPTIONAL MATCH (t:Testament)-[:CONTAINS*1..2]->(b)
        OPTIONAL MATCH (b)-[:CONTAINS]->(c:Chapter)
        OPTIONAL MATCH (c)-[:CONTAINS]->(v:Verse)
        RETURN b.osisRef AS osisRef, b.title AS title, b.shortName AS shortName,
               b.bookOrder AS bookOrder, t.title AS testament,
               count(DISTINCT c) AS chapterCount,
               count(DISTINCT v) AS verseCount
        LIMIT 1
        """,
        {"osisRef": osis_ref},
    )
    if not book_data:
        return {"error": f"Book '{osis_ref}' not found"}

    sample_verses = run_query(
        """
        MATCH (b:Book)
        WHERE toLower(b.osisRef) = toLower($osisRef)
           OR toLower(b.title) = toLower($osisRef)
        MATCH (b)-[:CONTAINS]->(:Chapter)-[:CONTAINS]->(v:Verse)
        RETURN v.osisRef AS ref, v.verseText AS text
        ORDER BY v.verseId
        LIMIT 5
        """,
        {"osisRef": osis_ref},
    )

    related_books = run_query(
        """
        MATCH (b:Book)
        WHERE toLower(b.osisRef) = toLower($osisRef)
           OR toLower(b.title) = toLower($osisRef)
        MATCH (b)-[:CONTAINS]->(:Chapter)-[:CONTAINS]->(:Verse)-[r:CROSS_REF]->(:Verse)
              <-[:CONTAINS]-(:Chapter)<-[:CONTAINS]-(related:Book)
        WHERE related <> b
        RETURN related.title AS book, related.osisRef AS osisRef,
               count(r) AS refCount
        ORDER BY refCount DESC
        LIMIT 5
        """,
        {"osisRef": osis_ref},
    )

    return {
        "book": book_data[0],
        "sample_verses": sample_verses,
        "related_books": related_books,
    }


@app.get("/api/entity/dictionary/{term:path}")
def get_dictionary(term: str) -> dict[str, Any]:
    entry = run_query(
        """
        MATCH (d:Dictionary)
        WHERE toLower(d.term) = toLower($term) OR d.term = $term
        RETURN d.term AS term, d.dictText AS dictText
        LIMIT 1
        """,
        {"term": term},
    )
    if not entry:
        return {"error": f"Dictionary term '{term}' not found"}

    verses = run_query(
        """
        MATCH (v:Verse)
        WHERE toLower(v.verseText) CONTAINS toLower($term)
        RETURN v.osisRef AS ref, v.verseText AS text
        LIMIT 5
        """,
        {"term": term},
    )

    verse_total = run_query(
        """
        MATCH (v:Verse)
        WHERE toLower(v.verseText) CONTAINS toLower($term)
        RETURN count(v) AS total
        """,
        {"term": term},
    )

    return {
        "entry": entry[0],
        "verses": verses,
        "total_verses": verse_total[0]["total"] if verse_total else 0,
    }


@app.get("/api/schema/relationships")
def get_schema_relationships() -> dict[str, Any]:
    cypher = """
    CALL db.relationshipTypes() YIELD relationshipType
    RETURN relationshipType ORDER BY relationshipType
    """
    results = run_query(cypher)
    rel_types = [row["relationshipType"] for row in results]
    return {
        "relationships": rel_types,
        "display_names": {rel_type: rel_display(rel_type) for rel_type in rel_types},
    }


@app.post("/api/qa/ask", response_model=QAResponse)
def ask_qa(request: Request, payload: QARequest) -> QAResponse:
    client = _client_key(request)
    if not _qa_rate_limit_allow(client):
        raise HTTPException(status_code=429, detail="Too many Q&A requests. Please try again shortly.")

    question = _normalize_text(payload.question)
    intent_type, intent_confidence = _classify_question(question)

    retrieval_start = time.perf_counter()
    debug_queries: list[str] = []
    evidence: list[dict[str, Any]] = []

    try:
        if intent_type in {"thematic_lookup", "mixed"}:
            evidence.extend(
                _retrieve_thematic_evidence(
                    question=question,
                    filters=payload.filters,
                    max_sources=payload.maxSources,
                    debug_queries=debug_queries,
                )
            )

        if intent_type in {"entity_lookup", "mixed", "path_lookup"}:
            evidence.extend(
                _retrieve_entity_evidence(
                    question=question,
                    filters=payload.filters,
                    max_sources=payload.maxSources,
                    debug_queries=debug_queries,
                )
            )

        if intent_type in {"path_lookup", "mixed"}:
            evidence.extend(
                _retrieve_path_evidence(
                    question=question,
                    max_hops=payload.maxHops,
                    debug_queries=debug_queries,
                )
            )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Q&A retrieval failed: {exc}") from exc

    retrieval_ms = int((time.perf_counter() - retrieval_start) * 1000)

    generation_start = time.perf_counter()
    debug_data = {
        "intent": intent_type,
        "queries": debug_queries,
        "rawEvidenceCount": len(evidence),
    }
    response = _compose_answer(
        question=question,
        intent_type=intent_type if intent_type in QA_INTENT_TYPES else "thematic_lookup",
        intent_confidence=intent_confidence,
        evidence=evidence,
        max_sources=payload.maxSources,
        retrieval_ms=retrieval_ms,
        generation_ms=int((time.perf_counter() - generation_start) * 1000),
        include_debug=payload.includeDebug,
        debug_data=debug_data,
    )
    return response


# --- How two nodes are connected ------------------------------------------------
from . import paths  # noqa: E402  (kept beside its only route)


def _path_end(value: str) -> tuple[str, str]:
    """'person:ruth_2450' -> ('person', 'ruth_2450'). An event title may itself contain ':' or '/'."""
    node_type, _, node_id = (value or "").partition(":")
    if node_type not in paths.NODE_TYPES or not node_id.strip():
        raise HTTPException(status_code=422, detail="Give each end as type:id, with type one of "
                            + ", ".join(paths.NODE_TYPES) + ". For example a=person:Ruth&b=person:David")
    return node_type, node_id.strip()


@app.get("/api/path")
def get_path(a: str, b: str) -> dict[str, Any]:
    """How a and b are connected: the line of descent, the shortest connection, and the verses naming both."""
    a_type, a_id = _path_end(a)
    b_type, b_id = _path_end(b)
    try:
        return paths.build_paths(run_query, a_type, a_id, b_type, b_id)
    except focus.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
