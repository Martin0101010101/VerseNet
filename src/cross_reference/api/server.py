"""
VerseNet API server.

Run with:
    uvicorn src.cross_reference.api.server:app --reload --port 8000

Pages:
    GET /          -> Bible reader with the focus graph beside it (also at /read)
    GET /search    -> redirects to the reader, whose search box replaced the old search page
    GET /arc       -> cross-reference arc diagram

API:
    GET /api/books
    GET /api/cross-refs/books
    GET /api/cross-refs/verses
    GET /api/verse/{osisRef}
    GET /api/chapter/{book}/{chapter}
    GET /api/focus/{verse|person|place|event}/{id}?k=9
    GET /api/define/{word}
    GET /api/verses/{person|place|event}/{id}?offset=0
    GET /api/focus-rules
    GET /api/health
    GET /api/search?q=Moses
    GET /api/entity/person/{name}
    GET /api/entity/place/{name}
    GET /api/entity/event/{title}
    GET /api/entity/book/{osisRef}
    GET /api/entity/dictionary/{term}
    GET /api/schema/relationships
    GET /api/path?a=person:Ruth&b=person:David
"""

from __future__ import annotations

import os
import re
import warnings
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

from fastapi import Body, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from neo4j import GraphDatabase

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


# "no-cache" means: keep a copy, but ask the server whether it is still current before using it.
# Without it a browser decides for itself how long a page stays fresh, and after a deploy a
# returning reader got the old page with the new API (seen 2026-11-20: the page from before
# the deploy was still shown an hour after it). The cost: the page, about 80 KB, is sent on every visit.
PAGE_HEADERS = {"Cache-Control": "no-cache"}


def _page(name: str) -> FileResponse:
    return FileResponse(VIZ_DIR / name, headers=PAGE_HEADERS)


@app.get("/")
def serve_home() -> FileResponse:
    return _page("read.html")


@app.get("/search")
def serve_search(q: str = "") -> RedirectResponse:
    """The separate search page was retired on 2026-11-17; old links land in the reader.

    /search?q=Moses opens the reader with the results for Moses.
    """
    query = q.strip()
    return RedirectResponse("/#search/" + quote(query, safe="") if query else "/", status_code=307)


@app.get("/arc")
def serve_arc() -> FileResponse:
    return _page("arc_diagram.html")


@app.get("/read")
def serve_reader() -> FileResponse:
    return _page("read.html")


@app.get("/api/chapter/{book}/{chapter}")
def get_chapter(book: str, chapter: int) -> dict[str, Any]:
    """One chapter in one query: every verse with its text and linked text (mdText).

    writers: who the data says wrote the chapter (Person -[:WROTE]-> Chapter), shown under the
    title. These are traditional attributions (Moses for Genesis, Paul for Hebrews), recorded for
    1,132 of the 1,189 chapters; the 57 without are anonymous psalms. Measured on 2026-11-30: put
    in every verse's graph, the writer would have been the same node on 90% of all verses, so it
    belongs to the chapter, not to the verse.
    """
    rows = run_query(
        """
        MATCH (b:Book)-[:CONTAINS]->(c:Chapter {chapterNum: $chapter})-[:CONTAINS]->(v:Verse)
        WHERE toLower(b.osisRef) = toLower($book)
        RETURN b.osisRef AS book, b.title AS title, v.osisRef AS osisRef,
               toInteger(v.verseNum) AS num, v.verseText AS text, v.mdText AS mdText,
               COUNT { (v)-[r:CROSS_REF]-() WHERE r.votes >= $strong } AS strong,
               [(p:Person)-[:WROTE]->(c) | {id: p.slug, name: coalesce(p.title, p.name)}] AS writers
        ORDER BY v.verseId
        """,
        {"book": book, "chapter": chapter, "strong": focus.MIN_VOTES},
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Chapter not found: {book} {chapter}")
    key = focus.key_verses(rows)
    writers = {w["id"]: w for w in (rows[0].get("writers") or []) if w.get("id")}
    return {
        "book": rows[0]["book"],
        "title": rows[0]["title"],
        "chapter": chapter,
        "writers": sorted(writers.values(), key=lambda w: w.get("name") or ""),
        # key: one of the chapter's most cross-referenced verses, marked in the text
        "verses": [{"osisRef": r["osisRef"], "num": r["num"], "text": r["text"], "mdText": r["mdText"],
                    "strong": r.get("strong") or 0, "key": r["osisRef"] in key} for r in rows],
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


@app.get("/api/verses/{node_type}/{node_id:path}")
def get_verses_of(
    node_type: Literal["person", "place", "event"],
    node_id: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=focus.VERSE_LIST_PAGE, ge=1, le=500),
) -> dict[str, Any]:
    """Every verse that names a person or place, or describes an event, in Bible order, a page at a time."""
    if node_type in {"person", "place"}:
        node_id = resolve_slug("Person" if node_type == "person" else "Place", node_id) or node_id
    try:
        return focus.verses_of(run_query, node_type, node_id, offset, limit)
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
# A name typed exactly lists everyone who has it: 26 people are called Zechariah, and with
# the limit of 10 the other 16 could not be reached by searching for their own name.
# A title that begins with the name counts as the name: the patriarch is stored as name "Israel",
# title "Jacob (Israel)", and a search for Jacob used to open a Jacob named in two verses.
EXACT_NAME_LIMIT = 40
VERSE_LIMIT = 20
VERSE_MORE = 50          # verses added by each "show more" in the results
SEARCH_TYPE_ORDER = ["Person", "Place", "Event", "Book", "Dictionary", "Verse"]


def search_tokens(q: str) -> list[str]:
    """Lowercase word tokens. Only letters and digits survive, so user input can
    never inject Lucene syntax; lowercase 'and'/'or' are not Lucene operators."""
    q = re.sub(r"['\u2019]s\b", "", q)   # "David's" is a search for David, not for David and the letter s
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
        # One slip only. Two were tried (2026-11-17) so that "shepard" would reach "shepherd":
        # it did, along with 799 verses about shearing and stewards. A wider slip is offered
        # as "Did you mean Shepherd?" instead (did_you_mean), which the reader can refuse.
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
       mentions, node.alsoCalled AS also,
       (toLower(coalesce(node.name, node.title, node.term)) IN $exact
        OR any(e IN $exact WHERE toLower(coalesce(node.title, '')) STARTS WITH e + ' (')) AS exact,
       score * (1 + log10(1 + mentions) / 2) AS rank
ORDER BY exact DESC, CASE WHEN exact THEN mentions ELSE 0 END DESC, rank DESC
"""

VERSE_SEARCH_CYPHER = """
CALL db.index.fulltext.queryNodes('verse_text_ft', $q, {limit: 2000}) YIELD node, score
WITH node, score, COUNT { (node)-[:CROSS_REF]-() } AS refs
RETURN node.osisRef AS label, node.osisRef AS id, node.verseText AS description,
       refs, score * (1 + log10(1 + refs) / 3) AS rank
ORDER BY rank DESC, node.verseId
SKIP $skip LIMIT $limit
"""

VERSE_COUNT_CYPHER = """
CALL db.index.fulltext.queryNodes('verse_text_ft', $q, {limit: 50000}) YIELD node
RETURN count(node) AS total
"""


def _edits(a: str, b: str) -> int:
    """How many slips turn a into b: a letter added, dropped or changed, or two neighbours swapped."""
    rows = [list(range(len(b) + 1))]
    for i, ca in enumerate(a, 1):
        row = [i]
        for j, cb in enumerate(b, 1):
            best = min(rows[-1][j] + 1, row[j - 1] + 1, rows[-1][j - 1] + (ca != cb))
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                best = min(best, rows[-2][j - 2] + 1)   # "pharoah" -> "pharaoh" is one slip
            row.append(best)
        rows.append(row)
    return rows[-1][-1]


def did_you_mean(tokens: list[str], names: list[dict[str, Any]]) -> str | None:
    """The word the reader probably meant, taken from names found by close spelling.

    Only for a single typed word. One slip away is enough; two slips away must also start
    alike and be about as long, which keeps "Shepherd" for "shepard" and refuses "Shear"
    and "Steward". Among equally close words the one named in more verses wins:
    "pharoah" is one slip from both Pharaoh and Pharosh. None when nothing is close.
    """
    if len(tokens) != 1:
        return None
    typed = tokens[0]
    words: dict[str, tuple[int, str]] = {}   # lowercase word -> (most verses, as written)
    for item in names:
        for w in re.findall(r"[A-Za-z]{4,}", item.get("label") or ""):
            seen = words.get(w.lower())
            if seen is None or (item.get("mentions") or 0) > seen[0]:
                words[w.lower()] = (item.get("mentions") or 0, w)
    words.pop(typed, None)

    def shared_start(word: str) -> int:
        n = 0
        while n < min(len(word), len(typed)) and word[n] == typed[n]:
            n += 1
        return n

    close = sorted((edits, -words[w][0], -shared_start(w), w) for w in words
                   for edits in [_edits(typed, w)]
                   if edits == 1 or (edits == 2 and shared_start(w) >= 3 and abs(len(w) - len(typed)) <= 1))
    return words[close[0][3]][1] if close else None


def search_lead(tokens: list[str], names: list[dict[str, Any]], verse_match: str | None) -> str:
    """Which comes first on the page: 'names' or 'verses'.

    "the Lord is my shepherd" is a line of scripture: Psalm 23:1 is the answer, and
    God, Jesus Christ and "City of the Lord" only share a word with it. So verses lead
    when the query has two or more real words, verses contain all of them, and no name
    holds all of them ("Death of Moses" is a name and still leads).
    """
    words = [t for t in tokens if t not in NAME_STOPWORDS]
    if len(words) < 2 or verse_match != "all":
        return "names"
    for item in names:
        held = set(search_tokens(f"{item.get('label') or ''} {item.get('also') or ''}"))
        if all(w in held for w in words):
            return "names"
    return "verses"


def _verse_item(v: dict[str, Any]) -> dict[str, Any]:
    return {"label": v["label"], "id": v["id"], "description": v["description"] or "", "extra": v["refs"]}


def _fulltext_search(query: str, verse_offset: int = 0) -> dict[str, Any]:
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
        verses = run_query(VERSE_SEARCH_CYPHER, {"q": lucene, "skip": 0, "limit": VERSE_LIMIT})
        if verses:
            total = run_query(VERSE_COUNT_CYPHER, {"q": lucene})[0]["total"]
            verse_match = mode
            if verse_offset:   # "show more": the next verses of the same search, nothing else
                more = run_query(VERSE_SEARCH_CYPHER, {"q": lucene, "skip": verse_offset, "limit": VERSE_MORE})
                return {"results": {"Verse": [_verse_item(v) for v in more]}, "true_verse_count": total,
                        "verse_match": mode}
            break
    if verse_offset:
        return {"results": grouped, "true_verse_count": 0, "verse_match": None}

    # The name as typed and as split into words: "Egypt's" is a place of its own in the data.
    exact = sorted({" ".join(tokens), query.strip().lower()})
    name_rows = run_query(NAME_SEARCH_CYPHER, {"q": name_lucene_query(tokens), "exact": exact})
    name_match = "exact"
    if len(name_rows) < NAME_FUZZY_THRESHOLD and verse_match != "all":
        fuzzy_rows = run_query(NAME_SEARCH_CYPHER, {"q": name_lucene_query(tokens, fuzzy=True), "exact": exact})
        if len(fuzzy_rows) > len(name_rows):
            name_match = "fuzzy"   # the page says so: these are close spellings, not what was typed
        name_rows = fuzzy_rows

    seen: set[tuple[str, str]] = set()
    for row in name_rows:
        item_type = row["type"]
        if item_type not in NAME_TYPE_LIMITS or row["id"] is None:
            continue
        key = (item_type, row["id"])
        limit = EXACT_NAME_LIMIT if row.get("exact") else NAME_TYPE_LIMITS[item_type]
        if key in seen or len(grouped.get(item_type, [])) >= limit:
            continue
        seen.add(key)
        description = row["description"] or ""
        if not description and row["mentions"]:
            description = f"Mentioned in {row['mentions']} verse{'s' if row['mentions'] != 1 else ''}"
        grouped.setdefault(item_type, []).append({
            "label": row["label"],
            "id": row["id"],
            "description": description.strip()[:200],
            "extra": row["extra"],
            "also": row.get("also"),
            "mentions": row.get("mentions") or 0,
        })

    # Which Mary? Say who each person is, from what the graph records.
    people = grouped.get("Person", [])
    who = focus.people_who(run_query, [p["id"] for p in people])
    for person in people:
        known = who.get(person["id"])
        if known:
            person.update(known)
            if person["description"].startswith("Mentioned in "):
                person["description"] = ""   # the count is shown with the first verse instead

    places = grouped.get("Place", [])
    where = focus.places_where(run_query, [p["id"] for p in places])
    for place in places:
        known = where.get(place["id"])
        if known:
            place.update(known)
            if place["description"].startswith("Mentioned in "):
                place["description"] = ""

    names = [item for items in grouped.values() for item in items]
    if verses:
        grouped["Verse"] = [_verse_item(v) for v in verses]   # the whole verse: a cut verse is not worth reading
    return {"results": grouped, "true_verse_count": total, "verse_match": verse_match,
            "name_match": name_match if names else None, "lead": search_lead(tokens, names, verse_match),
            "suggest": did_you_mean(tokens, names) if name_match == "fuzzy" else None}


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
def search(q: str = Query(..., min_length=1), verse_offset: int = Query(0, ge=0, le=50000)) -> dict[str, Any]:
    """Names and verses for a query. With verse_offset, only the next verses of the same search."""
    query = q.strip()
    try:
        found = _fulltext_search(query, verse_offset)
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
        "name_match": found.get("name_match"),
        "lead": found.get("lead", "names"),
        "suggest": found.get("suggest"),
        "verse_more": VERSE_MORE,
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


# --- How two nodes are connected ------------------------------------------------
from . import paths  # noqa: E402  (kept beside its only route)


def _path_end(value: str) -> tuple[str, str]:
    """'person:ruth_2450' -> ('person', 'ruth_2450'). An event title may itself contain ':' or '/'."""
    node_type, _, node_id = (value or "").partition(":")
    if node_type not in paths.NODE_TYPES or not node_id.strip():
        raise HTTPException(status_code=422, detail="Give each end as type:id, with type one of "
                            + ", ".join(paths.NODE_TYPES) + ". For example a=person:Ruth&b=person:David")
    return node_type, node_id.strip()


from . import feedback  # noqa: E402


@app.post("/api/feedback")
def post_feedback(request: Request, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """A reader's email, message and up to three pictures, sent to Martin by email. Nothing is stored."""
    conf = feedback.settings()
    if conf is None:
        raise HTTPException(status_code=503, detail="Feedback is not set up on this server yet.")
    try:
        fb = feedback.check(body)
    except feedback.FeedbackError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    # Cloud Run puts the reader's address first in X-Forwarded-For
    sender = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
    if not feedback.allowed(sender or "unknown"):
        raise HTTPException(status_code=429, detail="Thank you; that is enough for one hour. Please try again later.")
    try:
        feedback.send(fb, conf)
    except Exception as exc:  # the mail server's own words are not shown to the reader
        raise HTTPException(status_code=502, detail="Your message could not be sent just now. Please try again later.") from exc
    return {"sent": True}


@app.get("/api/path-suggestions")
def get_path_suggestions(a: str) -> dict[str, Any]:
    """Well-known people a chain reaches from a, to offer when "Connect to…" is opened. May be empty."""
    a_type, a_id = _path_end(a)
    try:
        return {"suggestions": paths.suggestions(run_query, a_type, a_id)}
    except focus.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/path")
def get_path(a: str, b: str) -> dict[str, Any]:
    """How a and b are connected: the line of descent, the shortest connection, and the verses naming both."""
    a_type, a_id = _path_end(a)
    b_type, b_id = _path_end(b)
    try:
        return paths.build_paths(run_query, a_type, a_id, b_type, b_id)
    except focus.NotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
