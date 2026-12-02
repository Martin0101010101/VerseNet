"""
Focus graph: the few most relevant neighbours of one node.

A verse can have 100+ connections and a person 800+ verses. Showing all of
them is useless, so each node type has its own rules for choosing about
7-9 neighbours. The rules were checked against real data on 2026-11-16
(see the dev log entry of that date).

    Verse   cross-references by votes (x1.5 if cited both ways, at most 2 per
            book, none within 3 verses of the centre, none under 5 votes;
            a verse with fewer than 3 such references is topped up to 3 with
            3-4 vote ones, marked as weaker), plus the people, places and
            events in the verse, rarest first, and then the people who took
            part in the verse's event without being named in the verse.
            (1 Sam 17:49 never says "Goliath".)
    Person  family, events, key verses (the best verse of each event the
            person took part in), birth and death place, tribe or group.
    Place   people born or buried there, the people who belong to it (named
            with it often, and for a large share of their own mentions), and
            its most-cited verses.
    Event   participants, the event before and the event after, most-cited
            verses, the places named in its verses, parent and child events.

The Cypher only fetches candidates. The choosing is done in Python, in
small pure functions, so it can be tested without a database.
"""

from __future__ import annotations

import re
from typing import Any, Callable

RunQuery = Callable[..., list[dict[str, Any]]]

DEFAULT_K = 9
MIN_K, MAX_K = 3, 15

# --- Tunable rules -----------------------------------------------------------
MIN_VOTES = 5            # a cross-reference with this many votes is a strong one
# 27% of all verses have fewer than 3 strong references and would show an almost
# empty graph. Those verses are topped up to MIN_CROSS_REFS with weaker references
# (WEAK_VOTES to MIN_VOTES - 1 votes), which the page marks as weaker. Nothing under
# WEAK_VOTES is ever shown. Measured on all 31,102 verses: verses showing 0-2 nodes
# fall from 27% to 11%.
WEAK_VOTES = 3
MIN_CROSS_REFS = 3
RECIPROCAL_BONUS = 1.5   # A cites B and B cites A
MAX_PER_BOOK = 2         # variety: at most this many cross-references per book
ADJACENT_VERSES = 3      # skip refs this close to the centre in the same chapter
MIN_CO_MENTIONS = 2      # place: a person must share at least this many verses
# Place: a person's score is  together x (together / (total + PLACE_SMOOTHING)) ^ PLACE_SHARE_POWER
# where total is every verse that names the person. Counting alone puts the most
# famous names first everywhere (Moses and Israel above Rahab at Jericho). The
# share alone puts nobodies first (someone named 3 times, all 3 in Jerusalem).
# The cube root keeps the count in charge and lets the share break the famous
# names' hold; the smoothing stops a person with 2 mentions from scoring 100%.
PLACE_SHARE_POWER = 1 / 3
PLACE_SMOOTHING = 5
PLACE_CANDIDATES = 60    # how many co-named people are fetched before ranking
# Verse: people who took part in the verse's event but are not named in the verse
# are added after the named ones. Only from the smallest event the verse belongs
# to, and only if that event has at most this many verses: "David Kills Goliath"
# (58 verses) says who is in the scene, "Reign of Saul" (593) does not.
IMPLIED_EVENT_MAX = 200
# Named in 8,587 verses: says nothing about a place, and is shown without a
# family (the data records God as the parent of Adam and Eve).
GENERIC_PEOPLE = {"god_1324"}
# Person: the people whose verses are cross-referenced with this person's verses.
# Elijah has no family and shares his one event with nobody, so the story joins him to
# no one; the cross-references join him to John the Baptist, Enoch and Elisha. A person
# needs at least this many such references (one is chance), and is ranked like the people
# at a place: by the count, weighed by the share of that person's own verses, so that
# Jesus (1,832 verses) does not come first for everybody.
CITED_MIN_PAIRS = 2
CITED_CANDIDATES = 60
# Reader: the verses of a chapter that are marked as the most cross-referenced. At most this
# many per chapter, and only verses with at least KEY_VERSE_MIN strong references, so a
# chapter with nothing notable marks nothing. (Bible-wide, half of all verses have 3 or fewer
# strong references and one in ten has 20 or more.)
KEY_VERSES_PER_CHAPTER = 3
KEY_VERSE_MIN = 10
VERSE_LIST_PAGE = 150    # verses returned at a time when listing every verse that names a node

# The words a verse shares with each of its cross-references, marked in the list so the two can
# be compared. Measured on 2026-12-01 over all 343,510 cross-references against as many random
# pairs of verses: with every content word, 69% of cross-references share one and so do 15% of
# random pairs (mostly "Lord" and "God"); leaving out the 17 stems used in more than 1,000
# verses (COMMON_WORDS), 60% against 5.6%. Leaving out every stem in more than 300 verses drops
# chance to 1.6% but loses too much (43%). Words are matched on a crude stem (word_stem), so
# "parted" meets "part" and "loveth" meets "love", but "raiment" never meets "garments".
SHARED_STOP_WORDS = frozenset("""a about after again against all also am among an and any are as at be because
been before being between both but by came can come could did do doth does done down each even every for from
had hast hath have he her here him himself his how i if in into is it its let made make man many may me men more
most much must my neither no nor not now o of on one only or other our out over said saith say shall she should
so some such than that the thee their them themselves then there therefore these they thine this those thou
though through thus thy to unto up upon us was we were what when whence where wherefore which while who whom
whose why will with within without ye yea yet you your went go gone take took put give gave given
art wast wert wilt dost didst hadst canst couldest shouldest wouldest mayest mightest""".split())   # KJV forms of be, do, have...
COMMON_WORDS = frozenset("behold children day father god hand hous israel king land lord peopl say shalt "
                         "son thing word".split())   # as stems: "hous" is house, "peopl" people
_WORD = re.compile(r"[A-Za-z]+")

# Base quota per group, in priority order. Unused slots are handed to the
# other groups, in the same order, until k nodes are chosen.
QUOTAS: dict[str, list[tuple[str, int]]] = {
    "verse": [("cross_ref", 4), ("event", 2), ("person", 2), ("place", 1)],
    # "with" = the people named in the same verses (Saul and Jonathan for David). It was missing
    # until 2026-11-17: 732 people showed nothing but their verses. To make room, events went
    # from 3 to 2, and "cited" only fills places that are otherwise free.
    "person": [("event", 2), ("verse", 2), ("family", 2), ("with", 2), ("place", 1), ("cited", 0), ("group", 0)],
    # "near" = the places named in the same verses. Accad is named once, with Babel, Erech and
    # Calneh, and showed nothing but that verse. It has no place by right: it fills what is free.
    "place": [("born", 2), ("died", 1), ("person", 3), ("verse", 3), ("near", 0)],
    "event": [("person", 3), ("sequence", 2), ("verse", 2), ("place", 1), ("event", 1)],
}
# A group never grows past this, however many slots are free.
GROUP_CAPS = {"cross_ref": 6, "verse": 6, "event": 4, "family": 5, "person": 5, "with": 4, "cited": 3, "near": 4}


class NotFound(Exception):
    pass


def rules() -> dict[str, Any]:
    """The numbers the rules use, for the "How it works" page.

    The page reads them from here, so its explanation cannot drift from the code.
    """
    from . import paths   # here, not at the top: paths imports this module
    return {
        "maxPathSteps": paths.MAX_STEPS, "pathShortcutGain": paths.SHORTCUT_GAIN,
        "defaultK": DEFAULT_K, "maxK": MAX_K,
        "minVotes": MIN_VOTES, "weakVotes": WEAK_VOTES, "minCrossRefs": MIN_CROSS_REFS,
        "reciprocalBonus": RECIPROCAL_BONUS, "maxPerBook": MAX_PER_BOOK,
        "adjacentVerses": ADJACENT_VERSES, "minCoMentions": MIN_CO_MENTIONS,
        "impliedEventMax": IMPLIED_EVENT_MAX,
        "keyVersesPerChapter": KEY_VERSES_PER_CHAPTER, "keyVerseMin": KEY_VERSE_MIN,
        "citedMinPairs": CITED_MIN_PAIRS,
        "quotas": {kind: [[group, n] for group, n in quota] for kind, quota in QUOTAS.items()},
        "groupCaps": GROUP_CAPS,
    }


# --- Pure helpers ------------------------------------------------------------
def parse_osis(ref: str) -> tuple[str, int, int]:
    """'1Sam.17.49' -> ('1Sam', 17, 49)."""
    book, chapter, verse = ref.split(".")[:3]
    return book, int(chapter), int(verse)


def is_adjacent(center: str, other: str, distance: int = ADJACENT_VERSES) -> bool:
    try:
        b1, c1, v1 = parse_osis(center)
        b2, c2, v2 = parse_osis(other)
    except (ValueError, TypeError):
        return False
    return b1 == b2 and c1 == c2 and abs(v1 - v2) <= distance


def word_stem(word: str) -> str:
    """A crude stem for matching KJV words: love, loveth, lovest, loved, loves -> lov."""
    w = word.lower()
    for end in ("eth", "est", "ing", "ed", "es", "s"):
        if len(w) >= len(end) + 3 and w.endswith(end):
            w = w[:-len(end)]
            break
    return w[:-1] if len(w) > 3 and w.endswith("e") else w


def _content_words(text: str | None) -> dict[str, set[str]]:
    """Stem -> the words of the text with that stem, common words left out."""
    found: dict[str, set[str]] = {}
    for w in _WORD.findall(text or ""):
        if len(w) < 3 or w.lower() in SHARED_STOP_WORDS:
            continue
        stem = word_stem(w)
        if stem not in COMMON_WORDS:
            found.setdefault(stem, set()).add(w.lower())
    return found


def shared_words(a: str | None, b: str | None) -> tuple[list[str], list[str]]:
    """The words of `a` and of `b` that the other also uses (by stem), each in text order, lower case."""
    wa, wb = _content_words(a), _content_words(b)
    both = wa.keys() & wb.keys()

    def in_order(text: str | None, words: dict[str, set[str]]) -> list[str]:
        out: list[str] = []
        for w in _WORD.findall(text or ""):
            lw = w.lower()
            if lw not in out and any(lw in words[s] for s in both):
                out.append(lw)
        return out

    return in_order(a, wa), in_order(b, wb)


def rank_cross_refs(center: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every cross-reference worth showing, best first.

    Strong references (MIN_VOTES or more) come first. Weaker ones are added only
    while there are fewer than MIN_CROSS_REFS, and carry weak=True.

    rows: one per CROSS_REF edge, either direction: {ref, text, votes, outgoing}.
    """
    merged: dict[str, dict[str, Any]] = {}
    for row in rows:
        ref = row["ref"]
        item = merged.setdefault(ref, {"ref": ref, "text": row.get("text") or "", "votes": 0, "dirs": set()})
        item["votes"] = max(item["votes"], int(row.get("votes") or 0))
        item["dirs"].add(bool(row.get("outgoing")))

    ranked = []
    for item in merged.values():
        if item["votes"] < WEAK_VOTES or is_adjacent(center, item["ref"]):
            continue
        both = len(item["dirs"]) == 2
        ranked.append({
            "ref": item["ref"], "text": item["text"], "votes": item["votes"], "reciprocal": both,
            "score": item["votes"] * (RECIPROCAL_BONUS if both else 1.0),
            "weak": item["votes"] < MIN_VOTES,
        })
    ranked.sort(key=lambda x: (x["weak"], -x["score"], x["ref"]))   # strong first

    per_book: dict[str, int] = {}
    chosen = []
    for item in ranked:
        if item["weak"] and len(chosen) >= MIN_CROSS_REFS:
            break   # weaker references only fill the gap, they never add to a full set
        book = item["ref"].split(".")[0]
        if per_book.get(book, 0) >= MAX_PER_BOOK:
            continue
        per_book[book] = per_book.get(book, 0) + 1
        chosen.append(item)
    return chosen


def allocate(groups: dict[str, list[dict[str, Any]]], quotas: list[tuple[str, int]], k: int) -> list[dict[str, Any]]:
    """Choose up to k nodes: each group's base quota first, then leftovers.

    Candidates inside a group must already be sorted best first. A node that
    appears in two groups (same type and id) is shown once, in the group that
    reaches it first; it is never dropped just because another group lists it.
    """
    queues = {name: [{**node, "group": name} for node in groups.get(name, [])] for name, _ in quotas}
    position = {name: 0 for name, _ in quotas}
    taken = {name: 0 for name, _ in quotas}
    seen: set[tuple[str, str]] = set()
    chosen: list[dict[str, Any]] = []

    def take(name: str) -> bool:
        if len(chosen) >= k or taken[name] >= GROUP_CAPS.get(name, k):
            return False
        queue = queues[name]
        while position[name] < len(queue):
            node = queue[position[name]]
            position[name] += 1
            key = (node["type"], str(node["id"]))
            if key in seen:  # already shown through another group
                continue
            seen.add(key)
            chosen.append(node)
            taken[name] += 1
            return True
        return False

    for name, quota in quotas:
        for _ in range(quota):
            if not take(name):
                break
    progress = True
    while len(chosen) < k and progress:
        progress = False
        for name, _ in quotas:
            if take(name):
                progress = True

    order = {name: i for i, (name, _) in enumerate(quotas)}
    chosen.sort(key=lambda n: order[n["group"]])  # stable: keeps best-first inside a group
    return chosen


# How two chosen nodes can also be connected to each other, in the words shown on the page.
LINK_LABELS = {
    "CROSS_REF": "cross-reference", "MENTIONS": "named in the verse", "DESCRIBES": "the verse describes the event",
    "PARTICIPATED_IN": "took part in the event", "CHILD_OF": "parent and child", "PARENT_OF": "parent and child",
    "PARTNER_OF": "married", "BORN_IN": "born there", "DIED_IN": "died there", "PART_OF": "part of the larger event",
}


def pick_links(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Connections among the chosen nodes themselves, one per pair.

    Without these the picture is only a star: a list drawn as spokes. With them
    it shows which of the neighbours belong together.

    rows: {source, target, type, votes}, keys such as 'verse:Rom.5.8'. Dropped:
    cross-references under WEAK_VOTES, relationship types the page has no words
    for, and links to the people in GENERIC_PEOPLE (God is named in so many
    verses that the link would join nearly everything).
    """
    generic = {f"person:{slug}" for slug in GENERIC_PEOPLE}
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        kind = row.get("type")
        source, target = row.get("source"), row.get("target")
        if kind not in LINK_LABELS or not source or not target or source == target:
            continue
        if source in generic or target in generic:
            continue
        votes = row.get("votes")
        if kind == "CROSS_REF" and int(votes or 0) < WEAK_VOTES:
            continue
        pair = (source, target) if source < target else (target, source)
        link = {"source": pair[0], "target": pair[1], "type": kind, "label": LINK_LABELS[kind]}
        if kind == "CROSS_REF":
            link["votes"] = int(votes)
            link["label"] = f"cross-reference, {_plural(int(votes), 'vote')}"
        current = best.get(pair)
        if current is None or (link.get("votes") or 0) > (current.get("votes") or 0):
            best[pair] = link
    return sorted(best.values(), key=lambda x: (x["source"], x["target"]))


LINKS_QUERY = """
CALL {
  MATCH (a:Verse) WHERE a.osisRef IN $verse RETURN a, 'verse' AS t, a.osisRef AS id
  UNION ALL
  MATCH (a:Person) WHERE a.slug IN $person RETURN a, 'person' AS t, a.slug AS id
  UNION ALL
  MATCH (a:Place) WHERE a.slug IN $place RETURN a, 'place' AS t, a.slug AS id
  UNION ALL
  MATCH (a:Event) WHERE a.title IN $event RETURN a, 'event' AS t, a.title AS id
}
WITH collect({n: a, key: t + ':' + id}) AS items
UNWIND items AS x UNWIND items AS y
WITH x.n AS a, y.n AS b, x.key AS source, y.key AS target
WHERE elementId(a) < elementId(b)
MATCH (a)-[r]-(b)
RETURN source, target, type(r) AS type, max(r.votes) AS votes
"""


def links_between(run: RunQuery, nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One query for every relationship among the chosen nodes (the centre is not included)."""
    ids: dict[str, list[str]] = {"verse": [], "person": [], "place": [], "event": []}
    for node in nodes:
        if node["type"] in ids:
            ids[node["type"]].append(str(node["id"]))
    if sum(len(v) for v in ids.values()) < 2:
        return []
    return pick_links(run(LINKS_QUERY, ids))


_BOOK_NAMES = {"Ps": "Psalm", "Song": "Song of Solomon"}


def pretty_ref(ref: str) -> str:
    """Gal.3.26 -> Gal 3:26, for a sentence. (The page has the full book names; this has not.)"""
    book, chapter, verse = (ref.split(".") + ["", ""])[:3]
    book = _BOOK_NAMES.get(book, re.sub(r"^(\d)", r"\1 ", book))
    return f"{book} {chapter}:{verse}" if verse else f"{book} {chapter}".strip()


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def _response(run: RunQuery, center: dict[str, Any], groups: dict[str, list[dict[str, Any]]], k: int,
              candidates: dict[str, int]) -> dict[str, Any]:
    nodes = allocate(groups, QUOTAS[center["type"]], k)
    edges = [
        {"source": f"{center['type']}:{center['id']}", "target": f"{n['type']}:{n['id']}",
         "type": n["rel"], "weight": n.get("score", 1)}
        for n in nodes
    ]
    total = sum(candidates.values())
    return {
        "center": center,
        "nodes": nodes,
        "edges": edges,
        "links": links_between(run, nodes),   # connections among the neighbours themselves
        "meta": {"k": k, "shown": len(nodes), "candidates": candidates, "totalCandidates": total},
    }


# --- Reader: marked verses, and every verse of a node -------------------------
def key_verses(rows: list[dict[str, Any]]) -> set[str]:
    """The verses of a chapter worth pointing out: its most cross-referenced ones.

    rows: {osisRef, strong}, strong = how many cross-references with MIN_VOTES or more.
    """
    ranked = sorted((r for r in rows if int(r.get("strong") or 0) >= KEY_VERSE_MIN),
                    key=lambda r: -int(r["strong"]))   # stable: an earlier verse wins a tie
    return {r["osisRef"] for r in ranked[:KEY_VERSES_PER_CHAPTER]}


VERSES_OF = {
    "person": "MATCH (n:Person {slug: $id})<-[:MENTIONS]-(v:Verse)",
    "place": "MATCH (n:Place {slug: $id})<-[:MENTIONS]-(v:Verse)",
    "event": "MATCH (n:Event {title: $id})<-[:DESCRIBES]-(v:Verse)",
}


def verses_of(run: RunQuery, node_type: str, node_id: str, offset: int = 0,
              limit: int = VERSE_LIST_PAGE) -> dict[str, Any]:
    """Every verse that names a person or place, or describes an event, in Bible order.

    The focus graph shows a few key verses; this is the whole list, a page at a time.
    Raises KeyError for another type and NotFound for an unknown node.
    """
    match = VERSES_OF[node_type]
    label = {"person": "Person", "place": "Place", "event": "Event"}[node_type]
    key = "title" if node_type == "event" else "slug"
    found = run(f"MATCH (n:{label} {{{key}: $id}}) RETURN coalesce(n.name, n.title) AS label", {"id": node_id})
    if not found:
        raise NotFound(f"{label} not found: {node_id}")
    offset, limit = max(0, int(offset)), max(1, min(500, int(limit)))
    total = run(match + " RETURN count(DISTINCT v) AS total", {"id": node_id})[0]["total"]
    rows = run(
        match + " WITH DISTINCT v ORDER BY v.verseId SKIP $offset LIMIT $limit "
                "RETURN v.osisRef AS id, v.verseText AS text",
        {"id": node_id, "offset": offset, "limit": limit},
    )
    return {"type": node_type, "id": node_id, "label": found[0]["label"], "total": total,
            "offset": offset, "verses": [{"id": r["id"], "text": r["text"]} for r in rows]}


# --- Dictionary --------------------------------------------------------------
def word_forms(word: str) -> list[str]:
    """Spellings to try in the dictionary, most likely first: 'Coneys' -> coneys, coney."""
    w = (word or "").strip().lower().replace("’", "'")
    w = w.strip(" .,;:!?()[]\"'")
    if w.endswith("'s"):
        w = w[:-2]
    forms = [w]
    if w.endswith("ies") and len(w) > 4:
        forms.append(w[:-3] + "y")
    if w.endswith("es") and len(w) > 3:
        forms.append(w[:-2])
    if w.endswith("s") and len(w) > 2:
        forms.append(w[:-1])
    seen: list[str] = []
    for f in forms:
        if f and f not in seen:
            seen.append(f)
    return seen


def define(run: RunQuery, word: str) -> dict[str, Any]:
    """Dictionary entries for a word. A term can have several entries (senses).

    The dictionary is a Bible dictionary (people, places, objects, concepts),
    so everyday words such as 'verily' have no entry.
    """
    forms = word_forms(word)
    rows = run(
        "MATCH (d:Dictionary) WHERE toLower(d.term) IN $forms RETURN d.term AS term, d.dictText AS text",
        {"forms": forms},
    ) if forms else []
    for form in forms:  # the first spelling that has entries wins
        entries = [{"term": r["term"], "text": (r.get("text") or "").strip()}
                   for r in rows if (r.get("term") or "").lower() == form]
        entries = [e for e in entries if e["text"]]   # "Wilderness" has six entries, one of them blank
        if entries:
            return {"query": word, "term": entries[0]["term"], "entries": entries}
    return {"query": word, "term": None, "entries": []}


def with_headword(name: str | None, text: str) -> str:
    """Put back the name a description was cut from.

    The descriptions come from Easton's Bible Dictionary with the entry's name taken off the
    front ("DAVID, beloved, the eighth..." is stored as "beloved, the eighth..."), so 172 of
    the 219 (88 people, 84 places) began in lower case or with a bracket, and read as broken
    off. Seen on 2026-12-01.
    """
    text = text.strip()
    if not name or not text or not (text[0].islower() or text[0] == "("):
        return text
    return f"{name} {text}" if text[0] == "(" else f"{name}, {text}"


def center_definition(run: RunQuery, name: str | None, description: str | None,
                      is_primary: bool | None) -> dict[str, Any] | None:
    """A short introduction for a person or place.

    The node's own description if it has one. Otherwise the dictionary entry
    with the same name, but only for the best-known bearer of that name, so a
    minor Zechariah is not given the entry of the prophet.
    """
    if description and description.strip():
        return {"source": "profile", "entries": [with_headword(name, description)]}
    if not name or not is_primary:
        return None
    entries = define(run, name)["entries"]
    return {"source": "dictionary", "entries": [e["text"] for e in entries]} if entries else None


# --- Verse -------------------------------------------------------------------
def implied_people(rows: list[dict[str, Any]]) -> tuple[str | None, list[dict[str, Any]]]:
    """People in the scene whom the verse does not name: (event title, people).

    rows: one per (event the verse belongs to, participant not named in the verse):
    {event, eventVerses, id, label, inEvent}; id is None for an event with no such
    participant. Only the smallest event counts, and only if it is small enough to
    describe a scene (IMPLIED_EVENT_MAX). A participant must be named somewhere in
    that event's verses, and the people in GENERIC_PEOPLE are left out.
    """
    sizes: dict[str, int] = {}
    for row in rows:
        if row.get("event"):
            sizes.setdefault(row["event"], int(row.get("eventVerses") or 0))
    if not sizes:
        return None, []
    title = min(sizes, key=lambda t: (sizes[t], t))
    if sizes[title] > IMPLIED_EVENT_MAX:
        return None, []
    seen: set[str] = set()
    people = []
    for row in rows:
        pid = row.get("id")
        if row.get("event") != title or not pid or pid in GENERIC_PEOPLE or pid in seen:
            continue
        if int(row.get("inEvent") or 0) < 1:
            continue
        seen.add(pid)
        people.append(row)
    people.sort(key=lambda r: (-int(r.get("inEvent") or 0), r.get("label") or ""))
    return title, people


def focus_verse(run: RunQuery, ref: str, k: int) -> dict[str, Any]:
    found = run("MATCH (v:Verse {osisRef: $ref}) RETURN v.osisRef AS ref, v.verseText AS text", {"ref": ref})
    if not found:
        raise NotFound(f"Verse not found: {ref}")

    ref_rows = run(
        """
        MATCH (v:Verse {osisRef: $ref})-[r:CROSS_REF]-(o:Verse)
        RETURN o.osisRef AS ref, o.verseText AS text, r.votes AS votes, startNode(r) = v AS outgoing
        """,
        {"ref": ref},
    )
    entity_rows = run(
        """
        MATCH (v:Verse {osisRef: $ref})-[r:MENTIONS|DESCRIBES]->(n)
        RETURN labels(n)[0] AS type, type(r) AS rel,
               CASE WHEN n:Event THEN n.title ELSE n.slug END AS id,
               coalesce(n.name, n.title) AS label,
               COUNT { (n)<-[:MENTIONS|DESCRIBES]-(:Verse) } AS verses
        ORDER BY verses ASC, label
        """,
        {"ref": ref},
    )

    center_text = found[0]["text"]
    cross = []
    for x in rank_cross_refs(ref, ref_rows):
        in_center, in_other = shared_words(center_text, x["text"])
        cross.append(
            {"type": "verse", "id": x["ref"], "label": x["ref"], "text": x["text"], "rel": "CROSS_REF",
             "score": x["score"], "votes": x["votes"], "reciprocal": x["reciprocal"], "weak": x["weak"],
             "shared": in_other, "centerShared": in_center,
             "reason": _plural(x["votes"], "vote") + (", cited both ways" if x["reciprocal"] else "")
                       + (", weaker link" if x["weak"] else "")})
    groups: dict[str, list[dict[str, Any]]] = {"cross_ref": cross, "event": [], "person": [], "place": []}
    for row in entity_rows:  # already rarest first
        kind = (row["type"] or "").lower()
        if kind not in groups or row["id"] is None:
            continue
        groups[kind].append({
            "type": kind, "id": row["id"], "label": row["label"], "rel": row["rel"],
            "score": round(1 / (1 + (row["verses"] or 0)), 6), "verses": row["verses"],
            "reason": ("Described in " if kind == "event" else "Named in ") + _plural(row["verses"] or 0, "verse"),
        })

    # People in the scene but not named in the verse, after the named ones.
    implied_rows = run(
        """
        MATCH (v:Verse {osisRef: $ref})-[:DESCRIBES]->(e:Event)
        WITH v, e, COUNT { (e)<-[:DESCRIBES]-(:Verse) } AS eventVerses
        OPTIONAL MATCH (e)<-[:PARTICIPATED_IN]-(p:Person) WHERE NOT (v)-[:MENTIONS]->(p)
        RETURN e.title AS event, eventVerses, p.slug AS id, p.name AS label,
               COUNT { (e)<-[:DESCRIBES]-(:Verse)-[:MENTIONS]->(p) } AS inEvent
        """,
        {"ref": ref},
    ) if groups["event"] else []
    scene, unnamed = implied_people(implied_rows)
    for row in unnamed:
        groups["person"].append({
            "type": "person", "id": row["id"], "label": row["label"], "rel": "PARTICIPATED_IN",
            "score": 0, "implied": True, "weak": True, "event": scene,
            "reason": f"Not named in this verse, took part in {scene}",
        })

    distinct_refs = len({r["ref"] for r in ref_rows})
    # "Connect to…" joins a verse through the people, places and events in it, never through
    # God. A verse with none of these (John 1:12, Psalm 23:1) can be joined to nothing, and the
    # page does not offer it: 0 of 10 well-known people were reached from four such verses.
    connectable = bool(groups["event"] or groups["place"]
                       or any(p["id"] not in GENERIC_PEOPLE for p in groups["person"]))
    if not connectable:
        # ...unless a verse it is cross-referenced with names someone: 5,483 of those 10,332 verses.
        connectable = bool(run(
            """
            MATCH (v:Verse {osisRef: $ref})-[r:CROSS_REF]-(w:Verse)-[:MENTIONS|DESCRIBES]->(n)
            WHERE r.votes >= $votes AND w <> v AND NOT (n:Person AND n.slug IN $generic)
            RETURN n.id AS id LIMIT 1
            """,
            {"ref": ref, "votes": MIN_VOTES, "generic": sorted(GENERIC_PEOPLE)}))
    center = {"type": "verse", "id": ref, "label": ref, "text": found[0]["text"], "connectable": connectable}
    return _response(run, center, groups, k, {
        "cross_ref": distinct_refs,
        "event": len(groups["event"]), "person": len(groups["person"]), "place": len(groups["place"]),
    })


# --- Person ------------------------------------------------------------------
ROLE_REL = {"parent": "CHILD_OF", "partner": "PARTNER_OF", "child": "PARENT_OF"}
ROLE_WORDS = {  # (male, female, unknown): the relative's relation to the centre person
    "parent": ("Father", "Mother", "Parent"),
    "partner": ("Husband", "Wife", "Spouse"),
    "child": ("Son", "Daughter", "Child"),
}


def relation_word(role: str, gender: str | None) -> str:
    male, female, unknown = ROLE_WORDS[role]
    g = (gender or "").lower()
    return male if g == "male" else female if g == "female" else unknown


# Which Mary? Seven people are called Mary, and four of them have no description.
# A search result says who each one is with what the graph records: another name,
# one family tie, and (added by the page) the first verse that names them.
PERSON_WHO_QUERY = """
MATCH (p:Person) WHERE p.slug IN $slugs
OPTIONAL MATCH (p)<-[:MENTIONS]-(v:Verse)
WITH p, v ORDER BY v.verseId
WITH p, count(v) AS mentions, head(collect(v.osisRef)) AS first
RETURN p.slug AS slug, p.gender AS gender, p.alsoCalled AS alsoCalled, mentions, first,
       [(p)-[:CHILD_OF]->(x:Person) | {name: x.name, gender: x.gender}] AS parents,
       [(p)-[:PARTNER_OF]-(x:Person) | {name: x.name}] AS partners,
       [(p)-[:PARENT_OF]->(x:Person) | {name: x.name}] AS children
"""


def other_names(also_called: Any) -> list[str]:
    """The other names of a person, from the data's alsoCalled.

    That field also holds common nouns ("mother" for Mary, the mother of Jesus), and the page
    printed "also called mother". A name starts with a capital letter; the rest is left out.
    """
    names = [n.strip() for n in str(also_called or "").split(",")]
    return [n for n in names if n[:1].isupper()]


def person_who(row: dict[str, Any]) -> str:
    """'also called Magdalene', 'wife of Cleophas', 'son of Jesse'. Empty when nothing is recorded.

    One family tie only, the one that identifies best: a parent (the father when both
    are known), else a spouse, else up to two children.
    """
    parts = []
    names = other_names(row.get("alsoCalled"))[:2]
    if names:
        parts.append("also called " + ", ".join(names))
    gender = row.get("gender")
    parents = sorted((x for x in row.get("parents") or [] if x.get("name")),
                     key=lambda x: (str(x.get("gender") or "").lower() != "male", x["name"]))
    partners = sorted({x["name"] for x in row.get("partners") or [] if x.get("name")})
    children = sorted({x["name"] for x in row.get("children") or [] if x.get("name")})
    if parents:
        parts.append(f"{relation_word('child', gender).lower()} of {parents[0]['name']}")
    elif partners:
        parts.append(f"{relation_word('partner', gender).lower()} of {partners[0]}")
    elif children:
        parts.append(f"{relation_word('parent', gender).lower()} of {' and '.join(children[:2])}")
    return ", ".join(parts)


def people_who(run: Callable[..., list[dict[str, Any]]], slugs: list[str]) -> dict[str, dict[str, Any]]:
    """{slug: {who, first, mentions}} for the people in a list of search results."""
    if not slugs:
        return {}
    return {r["slug"]: {"who": person_who(r), "first": r.get("first"), "mentions": r.get("mentions") or 0}
            for r in run(PERSON_WHO_QUERY, {"slugs": slugs})}


# Which Gibeah? 192 of the 1,274 places share a name with another, and the graph records
# nothing to tell them apart but where the text first names them and how often.
PLACE_WHERE_QUERY = """
MATCH (p:Place) WHERE p.slug IN $slugs
OPTIONAL MATCH (p)<-[:MENTIONS]-(v:Verse)
WITH p, v ORDER BY v.verseId
RETURN p.slug AS slug, count(v) AS mentions, head(collect(v.osisRef)) AS first
"""


def places_where(run: Callable[..., list[dict[str, Any]]], slugs: list[str]) -> dict[str, dict[str, Any]]:
    """{slug: {first, mentions}} for the places in a list of search results."""
    if not slugs:
        return {}
    return {r["slug"]: {"first": r.get("first"), "mentions": r.get("mentions") or 0}
            for r in run(PLACE_WHERE_QUERY, {"slugs": slugs})}


def rank_family(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Parents first, then spouses and children by how often they are named."""
    best: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row.get("id") and row["id"] not in best:  # PARTNER_OF is stored both ways
            best[row["id"]] = row
    people = list(best.values())
    people.sort(key=lambda r: (0 if r["role"] == "parent" else 1, -(r.get("mentions") or 0), r["label"] or ""))
    return people


CITED_PEOPLE_QUERY = """
MATCH (p:Person {slug: $slug})<-[:MENTIONS]-(va:Verse)-[r:CROSS_REF]-(vb:Verse)-[:MENTIONS]->(o:Person)
WHERE r.votes >= $votes AND o <> p AND NOT o.slug IN $generic
  AND NOT (va)-[:MENTIONS]->(o) AND NOT (vb)-[:MENTIONS]->(p)
WITH o, count(DISTINCT [va.osisRef, vb.osisRef]) AS pairs
ORDER BY pairs DESC LIMIT $limit
RETURN o.slug AS id, o.name AS label, pairs, COUNT { (o)<-[:MENTIONS]-(:Verse) } AS total
"""


def rank_cited_people(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """People whose verses are cross-referenced with the centre person's verses.

    rows: {id, label, pairs, total}: cross-references between a verse naming each (and
    not both), and every verse naming the other person. Same score as people at a place.
    """
    ranked = []
    for row in rows:
        pairs = int(row.get("pairs") or 0)
        total = max(int(row.get("total") or 0), 1)
        if pairs < CITED_MIN_PAIRS:
            continue
        score = pairs * (pairs / (total + PLACE_SMOOTHING)) ** PLACE_SHARE_POWER
        ranked.append({**row, "pairs": pairs, "total": total, "score": round(score, 4)})
    ranked.sort(key=lambda r: (-r["score"], -r["pairs"], r.get("label") or ""))
    return ranked


def pick_event_verses(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The best verse of each event first, then the events' other verses. Most-cited first.

    rows: {event, ref, text, importance}, several per event. No verse twice.

    The second pass matters for people with one long event. Elijah is named in 92
    verses and has one event, "Prophecies of Elijah"; with one verse per event his
    whole view was that event and a single verse.
    """
    rows = sorted(rows, key=lambda r: (-(r.get("importance") or 0), r["ref"]))
    used_refs: set[str] = set()
    used_events: set[str] = set()
    picked = []
    for row in rows:
        if row["ref"] in used_refs or row["event"] in used_events:
            continue
        used_refs.add(row["ref"])
        used_events.add(row["event"])
        picked.append(row)
    for row in rows:   # the same events' next-best verses
        if row["ref"] not in used_refs:
            used_refs.add(row["ref"])
            picked.append(row)
    return picked


def written_books(rows: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """The books a person is traditionally held to have written, in Bible order.

    rows: one per chapter, {book, title, order, chapter, of}, where `of` is how many chapters the
    book has. Returned per book: {book, title, chapters, of, first}. Paul has 14 books, each whole;
    David has 76 of the 150 Psalms, first Psalm 3. Shown under the person's title, not as nodes of
    the graph: the writer is a fact about a book, and most of these people's graphs are full already.
    """
    books: dict[str, dict[str, Any]] = {}
    for r in rows or []:
        if not r.get("book") or r.get("chapter") is None:
            continue
        b = books.setdefault(r["book"], {"book": r["book"], "title": r.get("title") or r["book"],
                                         "order": r.get("order") or 0, "of": r.get("of") or 0, "chapters": set()})
        b["chapters"].add(int(r["chapter"]))
    return [{"book": b["book"], "title": b["title"], "chapters": len(b["chapters"]), "of": b["of"],
             "first": min(b["chapters"])}
            for b in sorted(books.values(), key=lambda b: (b["order"], b["book"]))]


def focus_person(run: RunQuery, slug: str, k: int) -> dict[str, Any]:
    found = run(
        """
        MATCH (p:Person {slug: $slug})
        RETURN p.slug AS slug, coalesce(p.title, p.name) AS label, p.alsoCalled AS alsoCalled,
               p.name AS name, p.description AS description,
               NOT EXISTS { MATCH (o:Person) WHERE o <> p AND toLower(o.name) = toLower(p.name)
                    AND COUNT { (o)<-[:MENTIONS]-(:Verse) } > COUNT { (p)<-[:MENTIONS]-(:Verse) } } AS isPrimary,
               COUNT { (p)<-[:MENTIONS]-(:Verse) } AS mentions,
               [(p)-[:CHILD_OF]->(x:Person) | {id: x.slug, label: x.name, role: 'parent', gender: x.gender,
                    mentions: COUNT { (x)<-[:MENTIONS]-(:Verse) }}] +
               [(p)-[:PARTNER_OF]-(x:Person) | {id: x.slug, label: x.name, role: 'partner', gender: x.gender,
                    mentions: COUNT { (x)<-[:MENTIONS]-(:Verse) }}] +
               [(p)-[:PARENT_OF]->(x:Person) | {id: x.slug, label: x.name, role: 'child', gender: x.gender,
                    mentions: COUNT { (x)<-[:MENTIONS]-(:Verse) }}] AS family,
               [(p)-[:PARTICIPATED_IN]->(e:Event) | {id: e.title, label: e.title, startDate: e.startDate,
                    verses: COUNT { (e)<-[:DESCRIBES]-(:Verse) }}] AS events,
               [(p)-[:BORN_IN]->(x:Place) | {id: x.slug, label: x.name}] AS born,
               [(p)-[:DIED_IN]->(x:Place) | {id: x.slug, label: x.name}] AS died,
               [(p)-[:MEMBER_OF]->(g:PeopleGroup) | coalesce(g.name, g.title)] AS memberOf,
               [(p)-[:WROTE]->(c:Chapter)<-[:CONTAINS]-(b:Book) | {book: b.osisRef, title: b.title,
                    order: b.bookOrder, chapter: c.chapterNum, of: COUNT { (b)-[:CONTAINS]->(:Chapter) }}] AS wrote
        """,
        {"slug": slug},
    )
    if not found:
        raise NotFound(f"Person not found: {slug}")
    person = found[0]

    verse_rows = run(
        """
        MATCH (p:Person {slug: $slug})-[:PARTICIPATED_IN]->(e:Event)<-[:DESCRIBES]-(v:Verse)-[:MENTIONS]->(p)
        OPTIONAL MATCH (v)-[r:CROSS_REF]-()
        WITH e, v, sum(coalesce(r.votes, 0)) AS importance
        ORDER BY importance DESC
        WITH e, collect({ref: v.osisRef, text: v.verseText, importance: importance})[0..6] AS best
        UNWIND best AS b
        RETURN e.title AS event, b.ref AS ref, b.text AS text, b.importance AS importance
        """,
        {"slug": slug},
    )
    from_events = bool(verse_rows)
    if from_events:
        verse_rows = pick_event_verses(verse_rows)
    else:  # no events recorded: fall back to the most-cited verses that name the person
        verse_rows = run(
            """
            MATCH (p:Person {slug: $slug})<-[:MENTIONS]-(v:Verse)
            OPTIONAL MATCH (v)-[r:CROSS_REF]-()
            WITH v, sum(coalesce(r.votes, 0)) AS importance
            RETURN null AS event, v.osisRef AS ref, v.verseText AS text, importance
            ORDER BY importance DESC, ref
            LIMIT 5
            """,
            {"slug": slug},
        )

    relatives = [] if person["slug"] in GENERIC_PEOPLE else rank_family(person["family"])
    family = [
        {"type": "person", "id": r["id"], "label": r["label"], "rel": ROLE_REL[r["role"]], "role": r["role"],
         "relation": relation_word(r["role"], r.get("gender")), "score": r.get("mentions") or 0,
         "reason": f"{relation_word(r['role'], r.get('gender'))}, named in {_plural(r.get('mentions') or 0, 'verse')}"}
        for r in relatives
    ]
    events = sorted(person["events"], key=lambda e: (-(e.get("verses") or 0), e["label"] or ""))
    event_nodes = [
        {"type": "event", "id": e["id"], "label": e["label"], "rel": "PARTICIPATED_IN",
         "score": e.get("verses") or 0, "startDate": e.get("startDate"),
         "reason": "Took part, " + _plural(e.get("verses") or 0, "verse")}
        for e in events
    ]
    verse_nodes = [
        {"type": "verse", "id": v["ref"], "label": v["ref"], "text": v["text"], "rel": "MENTIONS",
         "score": v.get("importance") or 0, "event": v.get("event"),
         "reason": (f"Key verse of {v['event']}" if v.get("event") else "Most-cited verse naming this person")}
        for v in verse_rows
    ]
    places = (
        [{"type": "place", "id": x["id"], "label": x["label"], "rel": "BORN_IN", "score": 2, "reason": "Born here"}
         for x in person["born"]] +
        [{"type": "place", "id": x["id"], "label": x["label"], "rel": "DIED_IN", "score": 1, "reason": "Died here"}
         for x in person["died"]]
    )
    groups_nodes = [
        {"type": "group", "id": g, "label": g, "rel": "MEMBER_OF", "score": 1, "reason": "Member"}
        for g in sorted(set(x for x in person["memberOf"] if x))
    ]

    with_rows = [] if person["slug"] in GENERIC_PEOPLE else co_people(run, "Person", slug, person["mentions"])
    named_with = [
        {"type": "person", "id": r["id"], "label": r["label"], "rel": "MENTIONED_WITH",
         "score": r["score"], "together": r["together"], "reason": together_reason(r)}
        for r in with_rows
    ]
    cited_rows = [] if person["slug"] in GENERIC_PEOPLE else run(
        CITED_PEOPLE_QUERY, {"slug": slug, "votes": MIN_VOTES, "generic": sorted(GENERIC_PEOPLE),
                             "limit": CITED_CANDIDATES})
    cited = [
        {"type": "person", "id": r["id"], "label": r["label"], "rel": "CITED_WITH", "cited": True,
         "score": r["score"], "pairs": r["pairs"],
         "reason": f"{_plural(r['pairs'], 'cross-reference')} between verses naming each of them"}
        for r in rank_cited_people(cited_rows)
    ]

    center = {"type": "person", "id": person["slug"], "label": person["label"],
              "alsoCalled": ",".join(other_names(person.get("alsoCalled"))) or None, "mentions": person["mentions"],
              "wrote": written_books(person.get("wrote")),
              "definition": center_definition(run, person.get("name"), person.get("description"), person.get("isPrimary"))}
    return _response(
        run, center,
        {"family": family, "event": event_nodes, "verse": verse_nodes, "with": named_with, "place": places,
         "cited": cited, "group": groups_nodes},
        k,
        {"family": len(family), "event": len(event_nodes), "verse": person["mentions"], "with": len(named_with),
         "place": len(places), "cited": len(cited), "group": len(groups_nodes)},
    )


# --- Place -------------------------------------------------------------------
def co_minimum(mentions: int | None) -> int:
    """How many verses two names must share to count as belonging together.

    Normally MIN_CO_MENTIONS: once can be chance. But 1,683 people and 612 places are named
    in a single verse; for them once is all there is, and the others in that verse are the
    only company the text gives them.
    """
    return max(1, min(MIN_CO_MENTIONS, int(mentions or 0)))


def together_reason(row: dict[str, Any]) -> str:
    if row["together"] == 1:
        return "Named in the same verse"
    return (f"Named together in {_plural(row['together'], 'verse')}, "
            f"{max(1, round(100 * row['share']))}% of all their mentions")


CO_PEOPLE_QUERY = """
MATCH (c:{label} {{slug: $slug}})<-[:MENTIONS]-(v:Verse)-[:MENTIONS]->(p:{other})
WHERE p <> c AND NOT p.slug IN $generic
WITH p, count(DISTINCT v) AS together
WHERE together >= $min
RETURN p.slug AS id, p.name AS label, together,
       COUNT {{ (p)<-[:MENTIONS]-(:Verse) }} AS total
ORDER BY together DESC, label
LIMIT $limit
"""


def co_people(run: RunQuery, label: str, slug: str, mentions: int | None, other: str = "Person") -> list[dict[str, Any]]:
    """The people (or, with other="Place", the places) named in the same verses as a person or a
    place, the ones who belong first."""
    minimum = co_minimum(mentions)
    rows = run(CO_PEOPLE_QUERY.format(label=label, other=other),
               {"slug": slug, "generic": sorted(GENERIC_PEOPLE), "min": minimum, "limit": PLACE_CANDIDATES})
    return rank_place_people(rows, minimum)


def rank_place_people(rows: list[dict[str, Any]], minimum: int = MIN_CO_MENTIONS) -> list[dict[str, Any]]:
    """People named with a place (or with a person), the ones who belong to it first.

    rows: {id, label, together, total}: verses naming both, and every verse naming
    the person. Adds share (together / total) and score; see PLACE_SHARE_POWER.
    """
    ranked = []
    for row in rows:
        together = int(row.get("together") or 0)
        total = max(int(row.get("total") or 0), together)
        if together < minimum:
            continue
        score = together * (together / (total + PLACE_SMOOTHING)) ** PLACE_SHARE_POWER
        ranked.append({**row, "together": together, "total": total,
                       "share": together / total, "score": round(score, 4)})
    ranked.sort(key=lambda r: (-r["score"], -r["together"], r.get("label") or ""))
    return ranked


def focus_place(run: RunQuery, slug: str, k: int) -> dict[str, Any]:
    found = run(
        """
        MATCH (pl:Place {slug: $slug})
        RETURN pl.slug AS slug, pl.name AS label, pl.featureType AS featureType,
               pl.latitude AS latitude, pl.longitude AS longitude, pl.description AS description,
               NOT EXISTS { MATCH (o:Place) WHERE o <> pl AND toLower(o.name) = toLower(pl.name)
                    AND COUNT { (o)<-[:MENTIONS]-(:Verse) } > COUNT { (pl)<-[:MENTIONS]-(:Verse) } } AS isPrimary,
               COUNT { (pl)<-[:MENTIONS]-(:Verse) } AS mentions,
               [(pl)<-[:BORN_IN]-(x:Person) | {id: x.slug, label: x.name,
                    mentions: COUNT { (x)<-[:MENTIONS]-(:Verse) }}] AS born,
               [(pl)<-[:DIED_IN]-(x:Person) | {id: x.slug, label: x.name,
                    mentions: COUNT { (x)<-[:MENTIONS]-(:Verse) }}] AS died
        """,
        {"slug": slug},
    )
    if not found:
        raise NotFound(f"Place not found: {slug}")
    place = found[0]

    co_rows = co_people(run, "Place", slug, place["mentions"])
    verse_rows = run(
        """
        MATCH (pl:Place {slug: $slug})<-[:MENTIONS]-(v:Verse)
        OPTIONAL MATCH (v)-[r:CROSS_REF]-()
        WITH v, sum(coalesce(r.votes, 0)) AS importance
        RETURN v.osisRef AS ref, v.verseText AS text, importance
        ORDER BY importance DESC, ref
        LIMIT 6
        """,
        {"slug": slug},
    )

    def by_mentions(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(rows, key=lambda r: (-(r.get("mentions") or 0), r["label"] or ""))

    born = [{"type": "person", "id": r["id"], "label": r["label"], "rel": "BORN_IN",
             "score": r.get("mentions") or 0, "reason": "Born here"} for r in by_mentions(place["born"])]
    died = [{"type": "person", "id": r["id"], "label": r["label"], "rel": "DIED_IN",
             "score": r.get("mentions") or 0, "reason": "Died here"} for r in by_mentions(place["died"])]
    together = [{"type": "person", "id": r["id"], "label": r["label"], "rel": "MENTIONED_WITH",
                 "score": r["score"], "together": r["together"],
                 "reason": together_reason(r)}
                for r in co_rows]
    verses = [{"type": "verse", "id": v["ref"], "label": v["ref"], "text": v["text"], "rel": "MENTIONS",
               "score": v.get("importance") or 0, "reason": "Most-cited verse naming this place"}
              for v in verse_rows]
    near = [{"type": "place", "id": r["id"], "label": r["label"], "rel": "MENTIONED_WITH",
             "score": r["score"], "together": r["together"], "reason": together_reason(r)}
            for r in co_people(run, "Place", slug, place["mentions"], other="Place")]

    center = {"type": "place", "id": place["slug"], "label": place["label"], "featureType": place.get("featureType"),
              "latitude": place.get("latitude"), "longitude": place.get("longitude"), "mentions": place["mentions"],
              "definition": center_definition(run, place.get("label"), place.get("description"), place.get("isPrimary"))}
    return _response(
        run, center, {"born": born, "died": died, "person": together, "verse": verses, "near": near}, k,
        {"born": len(born), "died": len(died), "person": len(co_rows), "verse": place["mentions"], "near": len(near)},
    )


# --- Event -------------------------------------------------------------------
def is_period(duration: Any) -> bool:
    """'40Y' is a period (a reign, a lifetime); '1D' or '3M' is a scene."""
    return str(duration or "").strip().upper().endswith("Y")


def event_year(start: Any) -> int | None:
    """The year of a start date. The data has two forms: '-1066' and '0033-05-15'."""
    text = str(start if start is not None else "").strip()
    sign = -1 if text.startswith("-") else 1
    digits = ""
    for ch in text.lstrip("+-"):
        if not ch.isdigit():
            break
        digits += ch
    return sign * int(digits) if digits else None


def year_label(start: Any) -> str:
    """'-1066' -> '1066 BC', '30' -> 'AD 30'."""
    year = event_year(start)
    if year is None:
        return ""
    return f"{-year} BC" if year < 0 else f"AD {year}"


def first_in_book(refs: list[str]) -> dict[str, tuple[int, int]]:
    """The earliest (chapter, verse) of an event in each book it is told in."""
    first: dict[str, tuple[int, int]] = {}
    for ref in refs or []:
        try:
            book, chapter, verse = parse_osis(ref)
        except (ValueError, TypeError, AttributeError):
            continue
        if book not in first or (chapter, verse) < first[book]:
            first[book] = (chapter, verse)
    return first


def main_book(refs: list[str]) -> str | None:
    """The book that tells most of the event."""
    counts: dict[str, int] = {}
    for ref in refs or []:
        book = str(ref).split(".")[0]
        counts[book] = counts.get(book, 0) + 1
    return min(counts, key=lambda b: (-counts[b], b)) if counts else None


def pick_sequence(center: dict[str, Any], rows: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The event before and the event after: (before, after), either may be None.

    center and rows: {title, startDate, sortKey, duration, parents, refs}.

    A scene is followed by a scene and a period by a period: "David Kills Goliath"
    (1 day) is not followed by "Reign of David" (40 years), and "Reign of David" is
    preceded by "Reign of Saul", its neighbour under the same parent.

    The data's sortKey orders years correctly, but inside one year it orders by
    book, not by time: it puts "Herod slays male children" (Matthew) before "Birth
    of Jesus" (Luke). So inside the centre's year only events told in the centre's
    main book are used, in the order that book tells them. Each result carries
    sameYear=True when it was chosen that way.
    """
    def key(row: dict[str, Any]) -> float:
        return float(row.get("sortKey") or 0)

    others = [r for r in rows if r.get("title") and r["title"] != center.get("title")]
    if is_period(center.get("duration")):
        parents = set(center.get("parents") or [])
        peers = [r for r in others if is_period(r.get("duration")) and parents & set(r.get("parents") or [])]
        earlier = [r for r in peers if key(r) < key(center)]
        later = [r for r in peers if key(r) > key(center)]
        return (max(earlier, key=key) if earlier else None, min(later, key=key) if later else None)

    year = event_year(center.get("startDate"))
    book = main_book(center.get("refs") or [])
    here = first_in_book(center.get("refs") or []).get(book) if book else None
    same_before, same_after, earlier, later = [], [], [], []
    for row in others:
        if is_period(row.get("duration")):
            continue
        row_year = event_year(row.get("startDate"))
        if year is None or row_year is None:
            continue
        if row_year < year:
            earlier.append(row)
        elif row_year > year:
            later.append(row)
        elif here is not None:
            there = first_in_book(row.get("refs") or []).get(book)
            if there is None or there == here:
                continue   # told in another book: the order within the year is unknown
            (same_before if there < here else same_after).append({**row, "sameYear": True, "_at": there})
    before = max(same_before, key=lambda r: r["_at"]) if same_before else (max(earlier, key=key) if earlier else None)
    after = min(same_after, key=lambda r: r["_at"]) if same_after else (min(later, key=key) if later else None)
    return before, after


def focus_event(run: RunQuery, title: str, k: int) -> dict[str, Any]:
    found = run(
        """
        MATCH (e:Event) WHERE e.title = $title OR toLower(e.title) = toLower($title)
        WITH e ORDER BY CASE WHEN e.title = $title THEN 0 ELSE 1 END LIMIT 1
        RETURN e.title AS title, e.startDate AS startDate, e.duration AS duration, e.sortKey AS sortKey,
               [(e)<-[:DESCRIBES]-(v:Verse) | v.osisRef] AS refs,
               COUNT { (e)<-[:DESCRIBES]-(:Verse) } AS verses,
               [(e)<-[:PARTICIPATED_IN]-(p:Person) | {id: p.slug, label: p.name,
                    inEvent: COUNT { (e)<-[:DESCRIBES]-(:Verse)-[:MENTIONS]->(p) }}] AS people,
               [(e)-[:PART_OF]->(x:Event) | {id: x.title, label: x.title,
                    verses: COUNT { (x)<-[:DESCRIBES]-(:Verse) }}] AS parents,
               [(e)<-[:PART_OF]-(x:Event) | {id: x.title, label: x.title,
                    verses: COUNT { (x)<-[:DESCRIBES]-(:Verse) }}] AS children
        """,
        {"title": title},
    )
    if not found:
        raise NotFound(f"Event not found: {title}")
    event = found[0]

    verse_rows = run(
        """
        MATCH (e:Event {title: $title})<-[:DESCRIBES]-(v:Verse)
        OPTIONAL MATCH (v)-[r:CROSS_REF]-()
        WITH v, sum(coalesce(r.votes, 0)) AS importance
        RETURN v.osisRef AS ref, v.verseText AS text, importance
        ORDER BY importance DESC, ref
        LIMIT 6
        """,
        {"title": event["title"]},
    )

    # Every other event, to find the one before and the one after. Verse references
    # are only needed for events in the same year (see pick_sequence); the sort key
    # is a decimal year, so anything in the same year is within 1.5 of the centre.
    timeline_rows = run(
        """
        MATCH (c:Event {title: $title})
        MATCH (e:Event) WHERE e <> c
        RETURN e.title AS title, e.startDate AS startDate, e.sortKey AS sortKey, e.duration AS duration,
               [(e)-[:PART_OF]->(x:Event) | x.title] AS parents,
               CASE WHEN abs(e.sortKey - c.sortKey) < 1.5
                    THEN [(e)<-[:DESCRIBES]-(v:Verse) | v.osisRef] ELSE [] END AS refs
        """,
        {"title": event["title"]},
    )
    place_rows = run(
        """
        MATCH (e:Event {title: $title})<-[:DESCRIBES]-(v:Verse)-[:MENTIONS]->(pl:Place)
        WITH pl, count(DISTINCT v) AS inEvent
        RETURN pl.slug AS id, pl.name AS label, inEvent,
               COUNT { (pl)<-[:MENTIONS]-(:Verse) } AS total
        ORDER BY inEvent DESC, total ASC, label
        LIMIT 6
        """,
        {"title": event["title"]},
    )
    period = is_period(event.get("duration"))
    before, after = pick_sequence(
        {**event, "parents": [x["id"] for x in event["parents"]]}, timeline_rows)
    sequence_nodes = []
    for row, rel, word in ((before, "BEFORE", "before"), (after, "AFTER", "after")):
        if not row:
            continue
        how = "in the same year" if row.get("sameYear") else year_label(row.get("startDate"))
        sequence_nodes.append({
            "type": "event", "id": row["title"], "label": row["title"], "rel": rel, "score": 1,
            "startDate": row.get("startDate"),
            "reason": f"The {'period' if period else 'event'} {word} this one" + (f", {how}" if how else ""),
        })
    place_nodes = [{"type": "place", "id": r["id"], "label": r["label"], "rel": "TOOK_PLACE_AT",
                    "score": r.get("inEvent") or 0,
                    "reason": "Named in " + _plural(r.get("inEvent") or 0, "verse") + " of this event"}
                   for r in place_rows if r.get("id")]

    people = sorted(event["people"], key=lambda p: (-(p.get("inEvent") or 0), p["label"] or ""))
    people_nodes = [{"type": "person", "id": p["id"], "label": p["label"], "rel": "PARTICIPATED_IN",
                     "score": p.get("inEvent") or 0,
                     "reason": "Took part, named in " + _plural(p.get("inEvent") or 0, "verse") + " of it"}
                    for p in people]
    verse_nodes = [{"type": "verse", "id": v["ref"], "label": v["ref"], "text": v["text"], "rel": "DESCRIBES",
                    "score": v.get("importance") or 0, "reason": "Most-cited verse of this event"}
                   for v in verse_rows]
    related = (
        [{"type": "event", "id": x["id"], "label": x["label"], "rel": "PART_OF", "score": 10**9,
          "reason": "This event is part of it"} for x in event["parents"]] +
        [{"type": "event", "id": x["id"], "label": x["label"], "rel": "HAS_PART", "score": x.get("verses") or 0,
          "reason": "Part of this event, " + _plural(x.get("verses") or 0, "verse")}
         for x in sorted(event["children"], key=lambda c: (-(c.get("verses") or 0), c["label"] or ""))]
    )

    center = {"type": "event", "id": event["title"], "label": event["title"],
              "startDate": event.get("startDate"), "when": year_label(event.get("startDate")),
              "duration": event.get("duration"), "verses": event["verses"]}
    return _response(
        run, center,
        {"person": people_nodes, "sequence": sequence_nodes, "verse": verse_nodes, "place": place_nodes, "event": related},
        k,
        {"person": len(people_nodes), "sequence": len(sequence_nodes), "verse": event["verses"],
         "place": len(place_nodes), "event": len(related)},
    )


FOCUS_BUILDERS = {"verse": focus_verse, "person": focus_person, "place": focus_place, "event": focus_event}


def build_focus(run: RunQuery, node_type: str, node_id: str, k: int = DEFAULT_K) -> dict[str, Any]:
    """Raises NotFound for an unknown node and KeyError for an unknown type."""
    k = max(MIN_K, min(MAX_K, k))
    return FOCUS_BUILDERS[node_type](run, node_id, k)
