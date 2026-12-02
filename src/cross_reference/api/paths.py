"""
How two nodes are connected.

The focus graph answers "what is around this node". This answers the question a
list cannot: "how do I get from Ruth to David?" (Ruth, mother of Obed, father of
Jesse, father of David.)

Up to three answers are given, because they mean different things:

    descent    the line of parents and children, when one person descends from
               the other. Abraham to David is 13 generations.
    shortest   the fewest steps through family and shared events. Goliath to
               Solomon is 3: Goliath, David Kills Goliath, David, Solomon.
    together   the most-cited verses that name both.

The whole "story graph" (parents, spouses, who took part in which event, where
people were born and died, which event is part of which) is about 3,000
relationships. It is read from the database once and kept in memory, and the
searching is done here in plain Python, so it can be tested without a database.
Verses are not part of that graph: there are 35,000 verse-to-name links and
nearly everything would be two steps from everything else through some verse.
A verse can still be one end of a path; it is joined to the names in it.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Any, Callable

from . import focus

RunQuery = Callable[..., list[dict[str, Any]]]

NODE_TYPES = ("verse", "person", "place", "event")
MAX_TOGETHER = 3
CACHE_SECONDS = 600
# A chain of family links and events longer than this is true but says nothing: among the
# 80 most-named people, a third of all pairs are joined only by chains of 11 steps or more
# (Jesus to Samuel: 29, through genealogies and marriages). A line of descent is shown at
# any length, because it is one relationship, not a detour.
MAX_STEPS = 6
SHORTCUT_GAIN = 2   # a second route is shown beside a line of descent only if it saves this many steps
# Among paths of the same length, one through family is preferred to one through an event.
REL_ORDER = {"PARENT_OF": 0, "PARTNER_OF": 1, "PARTICIPATED_IN": 2, "BORN_IN": 3, "DIED_IN": 3,
             "PART_OF": 4, "MENTIONS": 5, "DESCRIBES": 5, "CROSS_REF": 6}

Hop = tuple[str, str, bool]   # (the node reached, relationship type, True if followed in its own direction)


def key_of(node_type: str, node_id: Any) -> str:
    return f"{node_type}:{node_id}"


class Graph:
    """The story graph: nodes by key, and for each node the hops that leave it."""

    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.adj: dict[str, list[Hop]] = {}

    def add_node(self, node_type: str, node_id: Any, label: Any = None, gender: Any = None) -> str:
        key = key_of(node_type, node_id)
        if key not in self.nodes:
            self.nodes[key] = {"type": node_type, "id": node_id, "label": label or str(node_id), "gender": gender}
        return key

    def add_edge(self, source: str, target: str, rel: str) -> None:
        """source -[rel]-> target. Stored once in each direction; repeats are ignored."""
        if source == target:
            return
        for here, there, forward in ((source, target, True), (target, source, False)):
            hops = self.adj.setdefault(here, [])
            if not any(h[0] == there and h[1] == rel for h in hops):
                hops.append((there, rel, forward))

    def sort(self) -> None:
        for hops in self.adj.values():
            hops.sort(key=lambda h: (REL_ORDER.get(h[1], 9), self.nodes.get(h[0], {}).get("label") or "", h[0]))


def build_graph(rows: list[dict[str, Any]]) -> Graph:
    """rows: {st, sid, sl, sg, rel, tt, tid, tl, tg} = source type, id, label, gender, relationship, target ...

    CHILD_OF is stored as PARENT_OF the other way round, so a family line reads one way.
    """
    graph = Graph()
    for row in rows:
        if row.get("sid") is None or row.get("tid") is None:
            continue
        source = graph.add_node(row["st"], row["sid"], row.get("sl"), row.get("sg"))
        target = graph.add_node(row["tt"], row["tid"], row.get("tl"), row.get("tg"))
        if row["rel"] == "CHILD_OF":
            graph.add_edge(target, source, "PARENT_OF")
        else:
            graph.add_edge(source, target, row["rel"])
    graph.sort()
    return graph


def shortest(graph: Graph, start: str, goal: str, rels: set[str] | None = None, forward_only: bool = False,
             blocked: set[str] | None = None, extra: dict[str, list[Hop]] | None = None) -> list[Hop] | None:
    """The hops of a shortest path from start to goal, or None. Breadth-first.

    rels: only these relationship types. forward_only: only in the relationship's
    own direction (parent to child). blocked: nodes that may not be passed through.
    extra: hops that are not in the graph (the names in a verse that is one end).
    """
    if start == goal:
        return []
    blocked = blocked or set()
    extra = extra or {}
    came_from: dict[str, tuple[str, Hop]] = {}
    seen = {start}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for hop in graph.adj.get(here, []) + extra.get(here, []):
            there, rel, forward = hop
            if there in seen or (rels is not None and rel not in rels) or (forward_only and not forward):
                continue
            if there in blocked and there != goal:
                continue
            seen.add(there)
            came_from[there] = (here, hop)
            if there == goal:
                hops = []
                while there != start:
                    there, hop = came_from[there]
                    hops.append(hop)
                return hops[::-1]
            queue.append(there)
    return None


def step_words(rel: str, forward: bool, source: dict[str, Any]) -> str:
    """How the step reads from the node it leaves: 'Mother of', 'took part in'."""
    gender = source.get("gender")
    if rel == "PARENT_OF":
        return focus.relation_word("parent" if forward else "child", gender) + " of"
    if rel == "PARTNER_OF":
        return focus.relation_word("partner", gender) + " of"
    words = {
        "PARTICIPATED_IN": ("took part in", "which involved"),
        "BORN_IN": ("born in", "birthplace of"),
        "DIED_IN": ("died in", "place of death of"),
        "PART_OF": ("part of", "which includes"),
        "MENTIONS": ("names", "named in"),
        "DESCRIBES": ("describes", "described in"),
        "CROSS_REF": ("cross-reference to", "cross-reference to"),
    }
    pair = words.get(rel, (rel.lower().replace("_", " "),) * 2)
    return pair[0] if forward else pair[1]


def public(node: dict[str, Any]) -> dict[str, Any]:
    return {"type": node["type"], "id": node["id"], "label": node["label"]}


def as_path(kind: str, title: str, summary: str, start: dict[str, Any], hops: list[Hop],
            nodes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    chain = [start]
    steps = []
    for there, rel, forward in hops:
        steps.append({"rel": rel, "text": step_words(rel, forward, chain[-1])})
        chain.append(nodes[there])
    return {"kind": kind, "title": title, "summary": summary, "length": len(hops),
            "nodes": [public(n) for n in chain], "steps": steps}


# --- Reading the graph ---------------------------------------------------------
EDGES_QUERY = """
MATCH (s)-[r:PARENT_OF|CHILD_OF|PARTNER_OF|PARTICIPATED_IN|BORN_IN|DIED_IN|PART_OF]->(t)
WHERE (s:Person OR s:Event) AND (t:Person OR t:Place OR t:Event)
RETURN toLower(labels(s)[0]) AS st, CASE WHEN s:Event THEN s.title ELSE s.slug END AS sid,
       coalesce(s.name, s.title) AS sl, s.gender AS sg, type(r) AS rel,
       toLower(labels(t)[0]) AS tt, CASE WHEN t:Event THEN t.title ELSE t.slug END AS tid,
       coalesce(t.name, t.title) AS tl, t.gender AS tg
"""

_cache: dict[str, Any] = {"graph": None, "at": 0.0}


def load_graph(run: RunQuery, max_age: float = CACHE_SECONDS) -> Graph:
    """The story graph, read at most once every max_age seconds."""
    now = time.monotonic()
    if _cache["graph"] is None or now - _cache["at"] > max_age:
        _cache["graph"] = build_graph(run(EDGES_QUERY))
        _cache["at"] = now
    return _cache["graph"]


def forget_graph() -> None:
    _cache["graph"] = None


def resolve(run: RunQuery, node_type: str, node_id: str) -> dict[str, Any]:
    """The node for a type and an id. A person or place may be given by slug or by name
    (the most-named bearer of the name is taken)."""
    if node_type == "verse":
        rows = run("MATCH (v:Verse {osisRef: $id}) RETURN v.osisRef AS id, v.osisRef AS label, null AS gender, "
                   "v.verseText AS text", {"id": node_id})
    elif node_type == "event":
        rows = run("MATCH (e:Event) WHERE e.title = $id OR toLower(e.title) = toLower($id) "
                   "RETURN e.title AS id, e.title AS label, null AS gender, null AS text "
                   "ORDER BY CASE WHEN e.title = $id THEN 0 ELSE 1 END LIMIT 1", {"id": node_id})
    elif node_type in ("person", "place"):
        label = "Person" if node_type == "person" else "Place"
        # The title when there is one: "John the Baptist" and "Mary (Mother of Jesus)" say who is
        # meant; the bare names "John" and "Mary" do not.
        rows = run(f"MATCH (n:{label}) WHERE n.slug = $id OR toLower(n.name) = toLower($id) "
                   "RETURN n.slug AS id, coalesce(n.title, n.name) AS label, n.gender AS gender, null AS text "
                   "ORDER BY CASE WHEN n.slug = $id THEN 0 ELSE 1 END, COUNT { (n)<-[:MENTIONS]-(:Verse) } DESC LIMIT 1",
                   {"id": node_id})
    else:
        raise KeyError(node_type)
    if not rows:
        raise focus.NotFound(f"{node_type.capitalize()} not found: {node_id}")
    return {"type": node_type, **rows[0]}


VERSE_HOPS_QUERY = """
MATCH (v:Verse {osisRef: $ref})-[r:MENTIONS|DESCRIBES]->(n)
WHERE n:Person OR n:Place OR n:Event
RETURN toLower(labels(n)[0]) AS type, CASE WHEN n:Event THEN n.title ELSE n.slug END AS id,
       coalesce(n.name, n.title) AS label, n.gender AS gender, type(r) AS rel
"""

TOGETHER_QUERY = """
MATCH (a {{{a_key}: $a}})<-[:MENTIONS|DESCRIBES]-(v:Verse)-[:MENTIONS|DESCRIBES]->(b {{{b_key}: $b}})
WHERE a:{a_label} AND b:{b_label}
WITH DISTINCT v
OPTIONAL MATCH (v)-[r:CROSS_REF]-()
WITH v, sum(coalesce(r.votes, 0)) AS importance
ORDER BY importance DESC, v.osisRef
WITH collect({{id: v.osisRef, text: v.verseText, importance: importance}}) AS verses
RETURN size(verses) AS total, verses[0..$limit] AS best
"""
LABELS = {"person": ("Person", "slug"), "place": ("Place", "slug"), "event": ("Event", "title")}


def verses_together(run: RunQuery, a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """The most-cited verses that name (or describe) both. Not for a verse end."""
    if a["type"] not in LABELS or b["type"] not in LABELS:
        return {"total": 0, "verses": []}
    (a_label, a_key), (b_label, b_key) = LABELS[a["type"]], LABELS[b["type"]]
    rows = run(TOGETHER_QUERY.format(a_label=a_label, a_key=a_key, b_label=b_label, b_key=b_key),
               {"a": a["id"], "b": b["id"], "limit": MAX_TOGETHER})
    if not rows:
        return {"total": 0, "verses": []}
    return {"total": rows[0]["total"], "verses": rows[0]["best"] or []}


# Elijah and John the Baptist share no family, no event and no verse, so the graph has no
# chain between them. But Malachi 4:5 ("I will send you Elijah") is cross-referenced with
# Matthew 11:13, and 2 Kings 1:8 (a hairy man with a leather girdle) with Mark 1:6. Scripture
# citing scripture is the largest thing this graph holds, and it joins people the story does not.
MAX_CITED = 3          # pairs shown
CITED_CANDIDATES = 40  # pairs fetched, strongest first, for Python to choose from

CITED_QUERY = """
MATCH (a {{{a_key}: $a}})<-[:MENTIONS|DESCRIBES]-(va:Verse)-[r:CROSS_REF]-(vb:Verse)-[:MENTIONS|DESCRIBES]->(b {{{b_key}: $b}})
WHERE a:{a_label} AND b:{b_label} AND r.votes >= $votes AND va <> vb
  AND NOT (va)-[:MENTIONS|DESCRIBES]->(b) AND NOT (vb)-[:MENTIONS|DESCRIBES]->(a)
WITH va, vb, max(r.votes) AS votes
ORDER BY votes DESC, va.verseId, vb.verseId
WITH collect({{votes: votes, a: {{id: va.osisRef, text: va.verseText}}, b: {{id: vb.osisRef, text: vb.verseText}}}}) AS pairs
RETURN size(pairs) AS total, pairs[0..$limit] AS best
"""


def pick_cited(pairs: list[dict[str, Any]], limit: int = MAX_CITED) -> list[dict[str, Any]]:
    """The strongest pairs in which no verse appears twice.

    Romans 8:29 is cross-referenced with Exodus 33:12 and with 33:17; showing both
    says the same thing twice. Pairs arrive strongest first.
    """
    chosen: list[dict[str, Any]] = []
    used: set[str] = set()
    for pair in pairs:
        if pair["a"]["id"] in used or pair["b"]["id"] in used:
            continue
        chosen.append(pair)
        used.update((pair["a"]["id"], pair["b"]["id"]))
        if len(chosen) == limit:
            break
    return chosen


# A verse that is itself one end: the verses it is cross-referenced with that name the other
# end. John 1:12 ("as many as received him") names nobody but God, so no chain starts from
# it; but it is cross-referenced with Galatians 3:26, which names Jesus. Measured on
# 2026-12-02: of the 10,332 verses with nothing of their own to be joined through, 5,483 are
# joined to someone this way, to two people at the median. It stops there: the people so
# reached are not followed on into chains, which would join every verse to everyone.
VERSE_CITED_QUERY = """
MATCH (v:Verse {{osisRef: $v}})-[r:CROSS_REF]-(w:Verse)-[:MENTIONS|DESCRIBES]->(b {{{b_key}: $b}})
WHERE b:{b_label} AND r.votes >= $votes AND w <> v AND NOT (v)-[:MENTIONS|DESCRIBES]->(b)
WITH v, w, max(r.votes) AS votes
ORDER BY votes DESC, w.verseId
WITH collect({{votes: votes, a: {{id: v.osisRef, text: v.verseText}}, b: {{id: w.osisRef, text: w.verseText}}}}) AS pairs
RETURN size(pairs) AS total, pairs[0..$limit] AS best
"""

CITED_PEOPLE_QUERY = """
MATCH (v:Verse {osisRef: $v})-[r:CROSS_REF]-(w:Verse)-[:MENTIONS]->(p:Person)
WHERE r.votes >= $votes AND w <> v AND NOT p.slug IN $generic AND NOT (v)-[:MENTIONS]->(p)
WITH p, w, max(r.votes) AS votes
ORDER BY votes DESC, w.verseId
WITH p, collect({ref: w.osisRef, votes: votes})[0] AS best
RETURN p.slug AS id, coalesce(p.title, p.name) AS label, best.ref AS ref, best.votes AS votes
ORDER BY votes DESC, label
LIMIT $limit
"""


def verse_cited(run: RunQuery, verse: dict[str, Any], other: dict[str, Any], verse_first: bool) -> dict[str, Any]:
    """The verses this verse is cross-referenced with that name the other end, strongest first."""
    label, key = LABELS[other["type"]]
    rows = run(VERSE_CITED_QUERY.format(b_label=label, b_key=key),
               {"v": verse["id"], "b": other["id"], "votes": focus.MIN_VOTES, "limit": MAX_CITED})
    if not rows or not rows[0]["total"]:
        return {"total": 0, "pairs": []}
    pairs = rows[0]["best"] or []
    if not verse_first:                       # keep each pair in the order the two ends were given
        pairs = [{"votes": p["votes"], "a": p["b"], "b": p["a"]} for p in pairs]
    return {"total": rows[0]["total"], "pairs": pairs}


def verses_cited(run: RunQuery, a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Cross-references between a verse naming one and a verse naming the other.

    Only verses that do not already name both (those are "named together"), and only
    references with at least focus.MIN_VOTES votes. When one end is itself a verse, the
    verses it is cross-referenced with that name the other end (verse_cited).
    """
    if a["type"] == "verse" and b["type"] in LABELS:
        return verse_cited(run, a, b, True)
    if b["type"] == "verse" and a["type"] in LABELS:
        return verse_cited(run, b, a, False)
    if a["type"] not in LABELS or b["type"] not in LABELS:
        return {"total": 0, "pairs": []}
    (a_label, a_key), (b_label, b_key) = LABELS[a["type"]], LABELS[b["type"]]
    rows = run(CITED_QUERY.format(a_label=a_label, a_key=a_key, b_label=b_label, b_key=b_key),
               {"a": a["id"], "b": b["id"], "votes": focus.MIN_VOTES, "limit": CITED_CANDIDATES})
    if not rows:
        return {"total": 0, "pairs": []}
    return {"total": rows[0]["total"], "pairs": pick_cited(rows[0]["best"] or [])}


def verse_extra(run: RunQuery, graph: Graph, verse: dict[str, Any], extra: dict[str, list[Hop]],
                nodes: dict[str, dict[str, Any]]) -> None:
    """Join a verse that is one end of the path to the people, places and events in it."""
    here = key_of("verse", verse["id"])
    nodes[here] = verse
    for row in run(VERSE_HOPS_QUERY, {"ref": verse["id"]}):
        if row.get("id") is None:
            continue
        there = key_of(row["type"], row["id"])
        nodes.setdefault(there, graph.nodes.get(there) or
                         {"type": row["type"], "id": row["id"], "label": row["label"], "gender": row.get("gender")})
        extra.setdefault(here, []).append((there, row["rel"], True))
        extra.setdefault(there, []).append((here, row["rel"], False))


def build_paths(run: RunQuery, a_type: str, a_id: str, b_type: str, b_id: str,
                graph: Graph | None = None) -> dict[str, Any]:
    """Raises focus.NotFound for an unknown node and KeyError for an unknown type."""
    a = resolve(run, a_type, a_id)
    b = resolve(run, b_type, b_id)
    graph = graph or load_graph(run)
    start, goal = key_of(a["type"], a["id"]), key_of(b["type"], b["id"])
    result: dict[str, Any] = {"from": public(a) | {"text": a.get("text")}, "to": public(b) | {"text": b.get("text")},
                              "paths": [], "together": {"total": 0, "verses": []},
                              "cited": {"total": 0, "pairs": []}, "same": start == goal,
                              "tooFar": None, "maxSteps": MAX_STEPS}
    if start == goal:
        return result

    nodes = dict(graph.nodes)
    nodes.setdefault(start, a)
    nodes.setdefault(goal, b)
    extra: dict[str, list[Hop]] = {}
    for end in (a, b):
        if end["type"] == "verse":
            verse_extra(run, graph, end, extra, nodes)
    if a["type"] == "verse" and b["type"] == "verse":
        rows = run("MATCH (x:Verse {osisRef: $a})-[r:CROSS_REF]-(y:Verse {osisRef: $b}) RETURN max(r.votes) AS votes",
                   {"a": a["id"], "b": b["id"]})
        if rows and rows[0].get("votes") is not None:
            extra.setdefault(start, []).append((goal, "CROSS_REF", True))
            extra.setdefault(goal, []).append((start, "CROSS_REF", False))
    for hops in extra.values():
        hops.sort(key=lambda h: (REL_ORDER.get(h[1], 9), nodes[h[0]]["label"] or ""))

    result["paths"], result["tooFar"] = routes(graph, a, b, nodes, extra)
    result["together"] = verses_together(run, a, b)
    result["cited"] = verses_cited(run, a, b)
    return result


def routes(graph: Graph, a: dict[str, Any], b: dict[str, Any], nodes: dict[str, dict[str, Any]],
           extra: dict[str, list[Hop]]) -> tuple[list[dict[str, Any]], int | None]:
    """The chains from a to b, shortest first, and how far apart they are when that is too far to show."""
    start, goal = key_of(a["type"], a["id"]), key_of(b["type"], b["id"])
    result: dict[str, Any] = {"paths": [], "tooFar": None}
    # God is named in 8,587 verses and recorded as the parent of Adam: a path through
    # him connects anything to anything. He may be an end of a path, never a step in it.
    blocked = {key_of("person", slug) for slug in focus.GENERIC_PEOPLE}

    descent = None
    if a["type"] == "person" and b["type"] == "person":
        down = shortest(graph, start, goal, {"PARENT_OF"}, forward_only=True, blocked=blocked)
        up = None if down else shortest(graph, goal, start, {"PARENT_OF"}, forward_only=True, blocked=blocked)
        if down:
            descent = down
            summary = f"{b['label']} descends from {a['label']}: {focus._plural(len(down), 'generation')}"
        elif up:
            # read it from a to b: child to parent
            descent = shortest(graph, start, goal, {"PARENT_OF"}, blocked=blocked)
            summary = f"{a['label']} descends from {b['label']}: {focus._plural(len(up), 'generation')}"
        if descent:
            result["paths"].append(as_path("descent", "Line of descent", summary, nodes[start], descent, nodes))

    # A place is a weak bridge: 26 kings died in Jerusalem, and "died in the same city" would
    # join any of them to Jesus. So a path may end at a place but not pass through one. The
    # one exception is the direct case, two steps: both were born in, or died in, the same place.
    places = {key for key, node in nodes.items() if node["type"] == "place"} - {start, goal}
    direct = shortest(graph, start, goal, blocked=blocked | places, extra=extra)
    if direct is None or len(direct) > 2:
        through_place = shortest(graph, start, goal, blocked=blocked, extra=extra)
        if through_place is not None and len(through_place) == 2:
            direct = through_place
    # Beside a line of descent, another route is worth showing only if it is clearly shorter.
    if direct and len(direct) > MAX_STEPS:
        if descent is None:
            result["tooFar"] = len(direct)   # said on the page, so "nothing shown" is not read as "nothing there"
        direct = None
    if direct and direct != descent and (descent is None or len(direct) <= len(descent) - SHORTCUT_GAIN):
        result["paths"].append(as_path("shortest", "Shortest connection", focus._plural(len(direct), "step"),
                                       nodes[start], direct, nodes))
    result["paths"].sort(key=lambda p: p["length"])
    return result["paths"], result["tooFar"]


# Offered when "Connect to…" is opened, so the box is not empty: well-known people, and of
# them only those a chain really reaches from here. Measured on 2026-12-02: from a verse that
# names only God (John 1:12, Psalm 23:1) none of them is reached, and nothing is offered.
# The names are written out: the graph's own labels are bare ("Simon", "Mary").
CONNECT_SUGGESTIONS = {"abraham_58": "Abraham", "moses_2108": "Moses", "david_994": "David",
                       "jesus_905": "Jesus Christ", "paul_2479": "Paul", "peter_2745": "Simon Peter",
                       "mary_1938": "Mary (Mother of Jesus)", "elijah_1131": "Elijah", "adam_78": "Adam",
                       "isaiah_617": "Isaiah"}
MAX_SUGGESTIONS = 4


def suggestions(run: RunQuery, a_type: str, a_id: str, graph: Graph | None = None) -> list[dict[str, Any]]:
    """Well-known people joined to this node by a chain, nearest first, each with the chain in a few words."""
    a = resolve(run, a_type, a_id)
    graph = graph or load_graph(run)
    start = key_of(a["type"], a["id"])
    nodes = dict(graph.nodes)
    nodes.setdefault(start, a)
    extra: dict[str, list[Hop]] = {}
    if a["type"] == "verse":
        verse_extra(run, graph, a, extra, nodes)
    found = []
    for slug, name in CONNECT_SUGGESTIONS.items():
        goal = key_of("person", slug)
        b = graph.nodes.get(goal)
        if b is None or goal == start:
            continue
        chains, _ = routes(graph, a, b, nodes, extra)
        if chains:
            found.append({"type": "person", "id": slug, "label": name,
                          "summary": chains[0]["summary"], "length": chains[0]["length"]})
    found.sort(key=lambda s: s["length"])
    found = found[:MAX_SUGGESTIONS]
    if a["type"] == "verse" and len(found) < MAX_SUGGESTIONS:
        # A verse with too few chains to offer: the people named in the verses it is cross-referenced with.
        have = {s["id"] for s in found}
        for row in run(CITED_PEOPLE_QUERY, {"v": a["id"], "votes": focus.MIN_VOTES,
                                            "generic": sorted(focus.GENERIC_PEOPLE), "limit": MAX_SUGGESTIONS}):
            if row["id"] in have or len(found) == MAX_SUGGESTIONS:
                continue
            found.append({"type": "person", "id": row["id"], "label": row["label"], "length": None,
                          "summary": f"named in {focus.pretty_ref(row['ref'])}, which is cross-referenced with this verse"})
    return found
