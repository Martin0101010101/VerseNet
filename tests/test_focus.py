"""Tests for the focus graph rules. No database needed: queries are faked."""
import unittest
from unittest.mock import patch

from src.cross_reference.api import focus


def ref_row(ref, votes, outgoing=True):
    return {"ref": ref, "text": f"text of {ref}", "votes": votes, "outgoing": outgoing}


class CrossRefRules(unittest.TestCase):
    def test_orders_by_votes(self):
        ranked = focus.rank_cross_refs("John.3.16", [ref_row("Rom.5.8", 50), ref_row("Gen.1.1", 90)])
        self.assertEqual([r["ref"] for r in ranked], ["Gen.1.1", "Rom.5.8"])

    def test_never_shows_references_under_three_votes(self):
        ranked = focus.rank_cross_refs("Lev.11.5", [ref_row("Prov.30.26", 5), ref_row("Job.36.14", 2), ref_row("Rom.2.18", 2)])
        self.assertEqual([r["ref"] for r in ranked], ["Prov.30.26"])

    def test_sparse_verse_is_topped_up_to_three_with_weaker_references(self):
        rows = [ref_row("Prov.30.26", 5), ref_row("Ps.104.18", 3), ref_row("Isa.1.1", 4), ref_row("Jer.1.1", 4), ref_row("Job.36.14", 2)]
        ranked = focus.rank_cross_refs("Lev.11.5", rows)
        self.assertEqual([r["ref"] for r in ranked], ["Prov.30.26", "Isa.1.1", "Jer.1.1"])   # strong first, then best weaker
        self.assertEqual([r["weak"] for r in ranked], [False, True, True])

    def test_verse_with_enough_strong_references_gets_no_weaker_ones(self):
        rows = [ref_row("Rom.5.8", 50), ref_row("Gen.1.1", 40), ref_row("Isa.1.1", 30), ref_row("Jer.1.1", 4)]
        ranked = focus.rank_cross_refs("John.3.16", rows)
        self.assertEqual([r["ref"] for r in ranked], ["Rom.5.8", "Gen.1.1", "Isa.1.1"])
        self.assertFalse(any(r["weak"] for r in ranked))

    def test_strong_reference_always_outranks_a_weaker_reciprocal_one(self):
        rows = [ref_row("Rom.5.8", 5), ref_row("Gen.1.1", 4, True), ref_row("Gen.1.1", 4, False)]   # 4 x 1.5 = 6 > 5
        ranked = focus.rank_cross_refs("John.3.16", rows)
        self.assertEqual([r["ref"] for r in ranked], ["Rom.5.8", "Gen.1.1"])

    def test_reciprocal_reference_gets_bonus_and_is_merged(self):
        rows = [ref_row("Rom.5.8", 100), ref_row("Matt.20.28", 80, outgoing=True), ref_row("Matt.20.28", 60, outgoing=False)]
        ranked = focus.rank_cross_refs("Isa.53.5", rows)
        self.assertEqual([r["ref"] for r in ranked], ["Matt.20.28", "Rom.5.8"])  # 80 x 1.5 = 120 beats 100
        self.assertTrue(ranked[0]["reciprocal"])
        self.assertEqual(ranked[0]["votes"], 80)
        self.assertFalse(ranked[1]["reciprocal"])

    def test_skips_neighbouring_verses_but_not_the_rest_of_the_chapter(self):
        rows = [ref_row("John.3.15", 483), ref_row("John.3.19", 300), ref_row("John.3.36", 364), ref_row("John.4.16", 10)]
        refs = [r["ref"] for r in focus.rank_cross_refs("John.3.16", rows)]
        self.assertNotIn("John.3.15", refs)   # 1 verse away
        self.assertNotIn("John.3.19", refs)   # 3 verses away
        self.assertIn("John.3.36", refs)      # same chapter, far away
        self.assertIn("John.4.16", refs)      # same verse number, other chapter

    def test_at_most_two_per_book(self):
        rows = [ref_row("John.11.25", 438), ref_row("John.6.40", 381), ref_row("John.3.36", 364), ref_row("Rom.5.8", 20)]
        refs = [r["ref"] for r in focus.rank_cross_refs("John.3.16", rows)]
        self.assertEqual(refs, ["John.11.25", "John.6.40", "Rom.5.8"])

    def test_book_names_with_digits(self):
        self.assertEqual(focus.parse_osis("1Sam.17.49"), ("1Sam", 17, 49))
        self.assertTrue(focus.is_adjacent("1Sam.17.49", "1Sam.17.50"))
        self.assertFalse(focus.is_adjacent("1Sam.17.49", "2Sam.17.50"))


class LinksAmongNeighbours(unittest.TestCase):
    @staticmethod
    def row(a, b, kind, votes=None):
        return {"source": a, "target": b, "type": kind, "votes": votes}

    def test_one_link_per_pair_whatever_the_direction(self):
        rows = [self.row("person:jesse", "person:david", "PARENT_OF"), self.row("person:david", "person:jesse", "CHILD_OF")]
        links = focus.pick_links(rows)
        self.assertEqual(len(links), 1)
        self.assertEqual((links[0]["source"], links[0]["target"], links[0]["label"]), ("person:david", "person:jesse", "parent and child"))

    def test_weak_cross_references_and_links_to_god_are_dropped(self):
        rows = [self.row("verse:A.1.1", "verse:B.1.1", "CROSS_REF", 2), self.row("verse:A.1.1", "verse:C.1.1", "CROSS_REF", 3),
                self.row("verse:A.1.1", "person:god_1324", "MENTIONS"), self.row("verse:A.1.1", "person:david_994", "MENTIONS")]
        links = focus.pick_links(rows)
        self.assertEqual([(l["source"], l["target"], l["label"]) for l in links], [
            ("person:david_994", "verse:A.1.1", "named in the verse"),
            ("verse:A.1.1", "verse:C.1.1", "cross-reference, 3 votes"),
        ])

    def test_unknown_relationship_types_are_ignored(self):
        self.assertEqual(focus.pick_links([self.row("person:a", "group:b", "MEMBER_OF"), self.row("verse:a", "chapter:b", "CONTAINS")]), [])

    def test_no_query_when_there_is_nothing_to_connect(self):
        def run(*args, **kwargs):
            raise AssertionError("no query expected")
        self.assertEqual(focus.links_between(run, [{"type": "verse", "id": "John.3.16"}]), [])
        self.assertEqual(focus.links_between(run, [{"type": "group", "id": "Tribe of Judah"}, {"type": "group", "id": "x"}]), [])


class ImpliedPeople(unittest.TestCase):
    @staticmethod
    def row(event, size, pid=None, label=None, in_event=0):
        return {"event": event, "eventVerses": size, "id": pid, "label": label, "inEvent": in_event}

    def test_goliath_comes_from_the_small_event_not_saul_from_the_reign(self):
        rows = [self.row("David Kills Goliath", 58, "goliath_1327", "Goliath", 2),
                self.row("Reign of Saul", 593, "saul_2478", "Saul", 217)]
        scene, people = focus.implied_people(rows)
        self.assertEqual(scene, "David Kills Goliath")
        self.assertEqual([p["id"] for p in people], ["goliath_1327"])

    def test_a_long_event_does_not_say_who_is_in_the_scene(self):
        rows = [self.row("Prophecies of Daniel", focus.IMPLIED_EVENT_MAX + 1, "darius", "Darius", 20)]
        self.assertEqual(focus.implied_people(rows), (None, []))

    def test_god_and_people_never_named_in_the_event_are_left_out(self):
        rows = [self.row("The Fall", 24, "god_1324", "God", 10), self.row("The Fall", 24, "eve_1", "Eve", 1),
                self.row("The Fall", 24, "adam_1", "Adam", 5), self.row("The Fall", 24, "jesus_905", "Jesus", 0)]
        scene, people = focus.implied_people(rows)
        self.assertEqual([p["id"] for p in people], ["adam_1", "eve_1"])   # most named in the event first

    def test_smallest_event_with_nobody_unnamed_gives_nothing(self):
        rows = [self.row("Birth of Jesus", 20), self.row("Life of Jesus", 150, "mary", "Mary", 9)]
        self.assertEqual(focus.implied_people(rows), ("Birth of Jesus", []))
        self.assertEqual(focus.implied_people([]), (None, []))


class PlacePeople(unittest.TestCase):
    @staticmethod
    def row(name, together, total):
        return {"id": name.lower(), "label": name, "together": together, "total": total}

    def test_jericho_rahab_outranks_moses_and_israel(self):
        rows = [self.row("Joshua", 10, 189), self.row("Israel", 8, 1009), self.row("Moses", 8, 774),
                self.row("Rahab", 3, 7), self.row("Elisha", 3, 53)]
        self.assertEqual([r["label"] for r in focus.rank_place_people(rows)],
                         ["Joshua", "Rahab", "Moses", "Israel", "Elisha"])

    def test_a_high_share_alone_is_not_enough(self):
        # Jerusalem: Hamutal is named 3 times, always with the city. David still comes first.
        rows = [self.row("Hamutal", 3, 3), self.row("David", 48, 896), self.row("Jesus", 30, 1831),
                self.row("Nebuchadnezzar", 22, 88)]
        ranked = focus.rank_place_people(rows)
        self.assertEqual([r["label"] for r in ranked], ["David", "Nebuchadnezzar", "Jesus", "Hamutal"])
        self.assertAlmostEqual(ranked[0]["share"], 48 / 896)

    def test_needs_two_verses_together(self):
        self.assertEqual(focus.rank_place_people([self.row("Once", 1, 1)]), [])


class EventSequence(unittest.TestCase):
    @staticmethod
    def ev(title, start, key, duration="1D", refs=(), parents=()):
        return {"title": title, "startDate": str(start), "sortKey": key, "duration": duration,
                "refs": list(refs), "parents": list(parents)}

    def test_a_scene_is_followed_by_a_scene_not_by_a_reign(self):
        center = self.ev("David Kills Goliath", -1066, -1065.9, refs=["1Sam.17.4"])
        rows = [self.ev("Reign of Saul", -1095, -1094.9, "40Y"), self.ev("Sampson destroys Temple of Dagon", -1101, -1100.9),
                self.ev("Reign of David", -1055, -1054.5, "40Y"), self.ev("Death of Saul", -1054, -1053.9),
                self.ev("Death of David", -1015, -1014.9)]
        before, after = focus.pick_sequence(center, rows)
        self.assertEqual((before["title"], after["title"]), ("Sampson destroys Temple of Dagon", "Death of Saul"))
        self.assertNotIn("sameYear", before)

    def test_inside_one_year_the_books_own_order_wins_over_sort_key(self):
        # The data sorts Matthew's events of 3 BC before Luke's, so Herod's massacre comes before the birth.
        center = self.ev("Birth of Jesus", -3, -2.5799, refs=["Luke.2.1", "Luke.2.7", "Matt.1.25"])
        rows = [self.ev("Herod slays male children", -3, -2.5999, refs=["Matt.2.16"]),
                self.ev("Jesus Circumsized", -3, -2.5797, refs=["Luke.2.21"]),
                self.ev("Temple Presentation of Jesus", -3, -2.5796, refs=["Luke.2.22"]),
                self.ev("Birth of John the Baptist", -4, -3.5799, refs=[])]
        before, after = focus.pick_sequence(center, rows)
        self.assertEqual(before["title"], "Birth of John the Baptist")   # nothing earlier in Luke that year
        self.assertEqual(after["title"], "Jesus Circumsized")
        self.assertTrue(after["sameYear"])

    def test_a_period_is_followed_by_the_next_period_under_the_same_parent(self):
        center = self.ev("Reign of David", -1055, -1054.5, "40Y", parents=["United Kingdom"])
        rows = [self.ev("Reign of Solomon", -1015, -1014.5, "40Y", parents=["United Kingdom"]),
                self.ev("Lifetime of Somebody", -1050, -1049.5, "70Y"),
                self.ev("Death of Saul", -1054, -1053.9, parents=["United Kingdom"])]
        before, after = focus.pick_sequence(center, rows)
        self.assertIsNone(before)
        self.assertEqual(after["title"], "Reign of Solomon")

    def test_helpers(self):
        self.assertEqual(focus.year_label("-1066"), "1066 BC")
        self.assertEqual(focus.year_label("30"), "AD 30")
        self.assertEqual(focus.year_label(None), "")
        self.assertEqual(focus.event_year("0033-05-15"), 33)   # the data's second date form
        self.assertEqual(focus.year_label("0048-04-01"), "AD 48")
        self.assertIsNone(focus.event_year("unknown"))
        self.assertTrue(focus.is_period("40Y"))
        self.assertFalse(focus.is_period("3M"))
        self.assertEqual(focus.main_book(["Luke.2.1", "Luke.2.7", "Matt.1.25"]), "Luke")
        self.assertEqual(focus.first_in_book(["Luke.2.7", "Luke.2.1", "Matt.1.25"]), {"Luke": (2, 1), "Matt": (1, 25)})
        self.assertEqual(focus.pick_sequence(self.ev("Alone", -5, -4.5), []), (None, None))


class WhichPerson(unittest.TestCase):
    """Search results say who each person is: seven people are called Mary."""

    def row(self, **kw):
        base = {"gender": "Female", "alsoCalled": None, "parents": [], "partners": [], "children": []}
        base.update(kw)
        return base

    def test_another_name(self):
        self.assertEqual(focus.person_who(self.row(alsoCalled="Magdalene")), "also called Magdalene")

    def test_a_common_noun_is_not_a_name(self):
        self.assertEqual(focus.person_who(self.row(alsoCalled="mother")), "")
        self.assertEqual(focus.other_names("mother"), [])
        self.assertEqual(focus.other_names("Lord,Son, Christ"), ["Lord", "Son", "Christ"])
        self.assertEqual(focus.other_names(None), [])

    def test_father_before_mother(self):
        row = self.row(gender="Male", parents=[{"name": "Bathsheba", "gender": "Female"}, {"name": "David", "gender": "Male"}])
        self.assertEqual(focus.person_who(row), "son of David")

    def test_spouse_when_no_parent_is_known(self):
        self.assertEqual(focus.person_who(self.row(partners=[{"name": "Cleophas"}])), "wife of Cleophas")

    def test_children_when_nothing_else(self):
        row = self.row(children=[{"name": "John"}, {"name": "James"}, {"name": "Zed"}])
        self.assertEqual(focus.person_who(row), "mother of James and John")

    def test_unknown_gender(self):
        self.assertEqual(focus.person_who(self.row(gender=None, parents=[{"name": "Heli", "gender": "Male"}])), "child of Heli")

    def test_nothing_recorded(self):
        self.assertEqual(focus.person_who(self.row()), "")

    def test_lookup_by_slug(self):
        rows = [dict(self.row(alsoCalled="Magdalene"), slug="mary_1943", mentions=14, first="Matt.27.56")]
        self.assertEqual(focus.people_who(lambda q, p: rows, ["mary_1943"]),
                         {"mary_1943": {"who": "also called Magdalene", "first": "Matt.27.56", "mentions": 14}})
        self.assertEqual(focus.people_who(lambda q, p: self.fail("no query for no people"), []), {})


class CitedPeople(unittest.TestCase):
    """People joined to a person by cross-references between their verses."""

    def test_one_reference_is_not_enough(self):
        rows = [{"id": "dorcas", "label": "Dorcas", "pairs": 1, "total": 3},
                {"id": "jesus", "label": "Jesus", "pairs": 5, "total": 1832}]
        self.assertEqual([r["id"] for r in focus.rank_cited_people(rows)], ["jesus"])

    def test_share_breaks_the_hold_of_names_that_are_everywhere(self):
        # Daniel, on the real counts: Pharaoh and Nebuchadnezzar (dreams) above Israel, with the same 8.
        rows = [{"id": "israel", "label": "Israel", "pairs": 8, "total": 1009},
                {"id": "pharaoh", "label": "Pharaoh", "pairs": 8, "total": 63},
                {"id": "nebuchadnezzar", "label": "Nebuchadnezzar", "pairs": 8, "total": 88},
                {"id": "jesus", "label": "Jesus", "pairs": 17, "total": 1832}]
        self.assertEqual([r["id"] for r in focus.rank_cited_people(rows)],
                         ["pharaoh", "jesus", "nebuchadnezzar", "israel"])

    def test_the_count_stays_in_charge(self):
        # Elijah: Jesus (36) stays above Enoch (4 of his 10 verses).
        rows = [{"id": "enoch", "label": "Enoch", "pairs": 4, "total": 10},
                {"id": "jesus", "label": "Jesus", "pairs": 36, "total": 1832}]
        self.assertEqual([r["id"] for r in focus.rank_cited_people(rows)], ["jesus", "enoch"])

    def test_it_is_one_group_of_the_person_graph_with_a_small_share(self):
        quota = dict(focus.QUOTAS["person"])
        self.assertEqual(quota["cited"], 0)                      # only where a place is free
        self.assertLess(focus.GROUP_CAPS["cited"], focus.GROUP_CAPS["family"])
        order = [name for name, _ in focus.QUOTAS["person"]]
        self.assertLess(order.index("with"), order.index("cited"))   # what the text says comes first

    def test_free_places_go_to_the_people_the_story_does_not_reach(self):
        # Elijah: one event, no family, no place. The free places are shared out.
        person = lambda i, group: {"type": "person", "id": f"{group}{i}", "label": f"{group}{i}"}
        groups = {"event": [{"type": "event", "id": "Prophecies of Elijah"}],
                  "verse": [{"type": "verse", "id": f"1Kgs.18.{i}"} for i in range(5)],
                  "with": [person(i, "with") for i in range(6)], "cited": [person(i, "cited") for i in range(6)]}
        chosen = focus.allocate(groups, focus.QUOTAS["person"], 9)
        counts = {g: sum(1 for n in chosen if n["group"] == g) for g in ("event", "verse", "with", "cited")}
        self.assertEqual(counts, {"event": 1, "verse": 4, "with": 3, "cited": 1})

    def test_a_full_graph_has_no_place_for_them(self):
        # David: events, verses, family, companions and a place fill all nine.
        node = lambda kind, group, i: {"type": kind, "id": f"{group}{i}"}
        groups = {"event": [node("event", "event", i) for i in range(3)], "verse": [node("verse", "verse", i) for i in range(5)],
                  "family": [node("person", "family", i) for i in range(5)], "with": [node("person", "with", i) for i in range(5)],
                  "place": [node("place", "place", 0)], "cited": [node("person", "cited", i) for i in range(5)]}
        chosen = focus.allocate(groups, focus.QUOTAS["person"], 9)
        self.assertEqual([n["group"] for n in chosen],
                         ["event", "event", "verse", "verse", "family", "family", "with", "with", "place"])


class NamedTogether(unittest.TestCase):
    """People named in the same verses as a person or a place."""

    def test_once_is_enough_only_for_a_name_that_appears_once(self):
        self.assertEqual(focus.co_minimum(1), 1)
        self.assertEqual(focus.co_minimum(2), 2)
        self.assertEqual(focus.co_minimum(896), focus.MIN_CO_MENTIONS)
        self.assertEqual(focus.co_minimum(0), 1)
        self.assertEqual(focus.co_minimum(None), 1)

    def test_people_in_the_one_verse_of_an_obscure_name(self):
        rows = [{"id": "a", "label": "Abda", "together": 1, "total": 2}]
        self.assertEqual(focus.rank_place_people(rows), [])                 # the usual floor of two
        ranked = focus.rank_place_people(rows, 1)
        self.assertEqual(focus.together_reason(ranked[0]), "Named in the same verse")

    def test_davids_company_on_the_real_counts(self):
        rows = [{"id": "jesus", "label": "Jesus", "together": 60, "total": 1832},
                {"id": "saul", "label": "Saul", "together": 111, "total": 265},
                {"id": "jonathan", "label": "Jonathan", "together": 35, "total": 83},
                {"id": "solomon", "label": "Solomon", "together": 53, "total": 273}]
        ranked = focus.rank_place_people(rows)
        self.assertEqual([r["id"] for r in ranked], ["saul", "solomon", "jonathan", "jesus"])
        self.assertEqual(focus.together_reason(ranked[0]), "Named together in 111 verses, 42% of all their mentions")

    def test_the_query_asks_with_the_floor_for_that_name(self):
        asked = []

        def run(cypher, params=None):
            asked.append((cypher, params))
            return [{"id": "amittai", "label": "Amittai", "together": 1, "total": 2}]
        found = focus.co_people(run, "Person", "obscure_1", 1)
        self.assertEqual(asked[0][1]["min"], 1)
        self.assertIn("(c:Person {slug: $slug})", asked[0][0])
        self.assertEqual(len(found), 1)
        self.assertEqual(focus.co_people(run, "Place", "jerusalem_636", 800), [])   # once is not enough there
        self.assertEqual(asked[1][1]["min"], focus.MIN_CO_MENTIONS)
        focus.co_people(run, "Place", "accad_7", 1, other="Place")                  # the towns named with a town
        self.assertIn("->(p:Place)", asked[2][0])

    def test_places_nearby_only_fill_what_is_free(self):
        self.assertEqual(dict(focus.QUOTAS["place"])["near"], 0)
        full = {"born": [{"type": "person", "id": f"b{i}"} for i in range(3)], "died": [{"type": "person", "id": "d0"}],
                "person": [{"type": "person", "id": f"p{i}"} for i in range(5)],
                "verse": [{"type": "verse", "id": f"v{i}"} for i in range(6)],
                "near": [{"type": "place", "id": f"n{i}"} for i in range(5)]}
        self.assertNotIn("near", [n["group"] for n in focus.allocate(full, focus.QUOTAS["place"], 9)])
        sparse = {"verse": [{"type": "verse", "id": "Gen.10.10"}], "near": full["near"]}
        self.assertEqual([n["group"] for n in focus.allocate(sparse, focus.QUOTAS["place"], 9)],
                         ["verse", "near", "near", "near", "near"])


class ReaderRules(unittest.TestCase):
    @staticmethod
    def rows(*counts):
        return [{"osisRef": f"John.3.{i + 1}", "strong": c} for i, c in enumerate(counts)]

    def test_the_three_most_cross_referenced_verses_of_a_chapter_are_marked(self):
        marked = focus.key_verses(self.rows(3, 19, 54, 4, 47, 32, 64, 62))
        self.assertEqual(marked, {"John.3.7", "John.3.8", "John.3.3"})

    def test_a_chapter_with_nothing_notable_marks_nothing(self):
        self.assertEqual(focus.key_verses(self.rows(1, 0, 9, 4)), set())
        self.assertEqual(focus.key_verses(self.rows(2, 12, 5)), {"John.3.2"})   # only what clears the floor
        self.assertEqual(focus.key_verses([]), set())

    def test_an_earlier_verse_wins_a_tie(self):
        self.assertEqual(focus.key_verses(self.rows(20, 20, 20, 20)), {"John.3.1", "John.3.2", "John.3.3"})

    def test_every_verse_of_a_person_is_listed_a_page_at_a_time(self):
        asked = []
        def run(cypher, params=None):
            asked.append((cypher, params))
            if "RETURN coalesce(n.name, n.title) AS label" in cypher:
                return [] if params["id"] == "nobody" else [{"label": "Ruth"}]
            if "count(DISTINCT v) AS total" in cypher:
                return [{"total": 13}]
            return [{"id": "Ruth.1.4", "text": "And they took them wives"}, {"id": "Matt.1.5", "text": "And Salmon begat Booz"}]
        got = focus.verses_of(run, "person", "ruth_2450", offset=0, limit=2)
        self.assertEqual((got["label"], got["total"], got["offset"]), ("Ruth", 13, 0))
        self.assertEqual([v["id"] for v in got["verses"]], ["Ruth.1.4", "Matt.1.5"])
        self.assertIn("ORDER BY v.verseId", asked[-1][0])            # Bible order
        self.assertEqual(asked[-1][1], {"id": "ruth_2450", "offset": 0, "limit": 2})
        self.assertIn("[:DESCRIBES]", focus.VERSES_OF["event"])       # an event's verses describe it
        with self.assertRaises(focus.NotFound):
            focus.verses_of(run, "person", "nobody")
        with self.assertRaises(KeyError):
            focus.verses_of(run, "verse", "John.3.16")


class Allocation(unittest.TestCase):
    @staticmethod
    def nodes(kind, n, prefix):
        return [{"type": kind, "id": f"{prefix}{i}", "label": f"{prefix}{i}", "rel": "X"} for i in range(n)]

    def test_base_quotas_then_leftovers_up_to_k(self):
        groups = {"cross_ref": self.nodes("verse", 20, "v"), "event": [], "person": self.nodes("person", 1, "p"), "place": []}
        chosen = focus.allocate(groups, focus.QUOTAS["verse"], 9)
        kinds = [n["group"] for n in chosen]
        self.assertEqual(kinds.count("person"), 1)
        self.assertEqual(kinds.count("cross_ref"), focus.GROUP_CAPS["cross_ref"])  # capped, not 8
        self.assertEqual([n["id"] for n in chosen[:3]], ["v0", "v1", "v2"])  # best first

    def test_never_pads_when_there_is_little_to_show(self):
        groups = {"cross_ref": self.nodes("verse", 1, "v"), "event": [], "person": [], "place": []}
        self.assertEqual(len(focus.allocate(groups, focus.QUOTAS["verse"], 9)), 1)

    def test_never_more_than_k(self):
        groups = {"family": self.nodes("person", 9, "f"), "event": self.nodes("event", 9, "e"),
                  "verse": self.nodes("verse", 9, "v"), "place": self.nodes("place", 2, "pl"), "group": []}
        chosen = focus.allocate(groups, focus.QUOTAS["person"], 9)
        self.assertEqual(len(chosen), 9)
        self.assertEqual({n["group"] for n in chosen}, {"family", "event", "verse", "place"})

    def test_same_node_in_two_groups_is_kept_once(self):
        solomon = {"type": "person", "id": "solomon_2762", "label": "Solomon", "rel": "BORN_IN"}
        groups = {"born": [solomon], "died": [dict(solomon, rel="DIED_IN")], "person": [dict(solomon, rel="MENTIONED_WITH")], "verse": []}
        chosen = focus.allocate(groups, focus.QUOTAS["place"], 9)
        self.assertEqual(len(chosen), 1)
        self.assertEqual(chosen[0]["group"], "born")


    def test_node_listed_in_a_full_group_can_still_appear_in_another(self):
        # Jerusalem: Jesus fills the one "died" slot; David also died there and is
        # the person most often named with the city, so he must still be shown.
        jesus = {"type": "person", "id": "jesus_905", "label": "Jesus", "rel": "DIED_IN"}
        david = {"type": "person", "id": "david_994", "label": "David", "rel": "DIED_IN"}
        groups = {"born": [], "died": [jesus, david],
                  "person": [dict(david, rel="MENTIONED_WITH")] + self.nodes("person", 6, "p"),
                  "verse": self.nodes("verse", 6, "v")}
        chosen = focus.allocate(groups, focus.QUOTAS["place"], 9)
        ids = [n["id"] for n in chosen]
        self.assertEqual(ids.count("david_994"), 1)
        self.assertEqual(len(chosen), 9)


class DictionaryRules(unittest.TestCase):
    def test_word_forms(self):
        self.assertEqual(focus.word_forms("Coneys,"), ["coneys", "coney"])
        self.assertEqual(focus.word_forms("tabernacles"), ["tabernacles", "tabernacl", "tabernacle"])
        self.assertEqual(focus.word_forms("Naomi’s"), ["naomi"])
        self.assertEqual(focus.word_forms("cities"), ["cities", "city", "citi", "citie"])
        self.assertEqual(focus.word_forms("  "), [])

    def test_define_prefers_the_word_as_written_and_keeps_every_sense(self):
        def run(cypher, params=None):
            self.assertEqual(params["forms"], ["coneys", "coney"])
            return [{"term": "Coney", "text": " an animal "}, {"term": "Coney", "text": "second sense"}]
        found = focus.define(run, "Coneys")
        self.assertEqual(found["term"], "Coney")
        self.assertEqual([e["text"] for e in found["entries"]], ["an animal", "second sense"])

    def test_define_leaves_out_blank_entries(self):
        rows = [{"term": "Wilderness", "text": "  "}, {"term": "Wilderness", "text": "A desert."}]
        found = focus.define(lambda c, p=None: rows, "wilderness")
        self.assertEqual([e["text"] for e in found["entries"]], ["A desert."])
        blank = focus.define(lambda c, p=None: rows[:1], "wilderness")
        self.assertEqual(blank["entries"], [])

    def test_define_unknown_word(self):
        self.assertEqual(focus.define(lambda c, p=None: [], "verily"), {"query": "verily", "term": None, "entries": []})

    def test_center_definition_rules(self):
        run = lambda c, p=None: [{"term": "Ruth", "text": "A Moabitess"}]
        self.assertEqual(focus.center_definition(run, "David", "Own text", True), {"source": "profile", "entries": ["Own text"]})
        self.assertEqual(focus.center_definition(run, "Ruth", None, True), {"source": "dictionary", "entries": ["A Moabitess"]})
        self.assertIsNone(focus.center_definition(run, "Ruth", "", False))  # a lesser-known namesake gets no entry


class PersonRules(unittest.TestCase):
    def test_relation_words(self):
        self.assertEqual(focus.relation_word("parent", "Male"), "Father")
        self.assertEqual(focus.relation_word("child", "Female"), "Daughter")
        self.assertEqual(focus.relation_word("partner", "Female"), "Wife")
        self.assertEqual(focus.relation_word("child", None), "Child")

    def test_family_comes_after_events_and_verses_and_takes_two(self):
        names = [name for name, _ in focus.QUOTAS["person"]]
        self.assertLess(names.index("event"), names.index("family"))
        self.assertLess(names.index("verse"), names.index("family"))
        self.assertEqual(dict(focus.QUOTAS["person"])["family"], 2)

    def test_family_parents_first_and_spouse_not_doubled(self):
        rows = [
            {"id": "solomon", "label": "Solomon", "role": "child", "mentions": 273},
            {"id": "michal", "label": "Michal", "role": "partner", "mentions": 18},
            {"id": "michal", "label": "Michal", "role": "partner", "mentions": 18},
            {"id": "jesse", "label": "Jesse", "role": "parent", "mentions": 40},
            {"id": "ibhar", "label": "Ibhar", "role": "child", "mentions": 3},
        ]
        self.assertEqual([r["id"] for r in focus.rank_family(rows)], ["jesse", "solomon", "michal", "ibhar"])

    def test_one_verse_per_event_and_no_repeats(self):
        rows = [
            {"event": "Second Missionary Journey", "ref": "Acts.16.25", "text": "", "importance": 661},
            {"event": "Paul and Silas imprisoned", "ref": "Acts.16.25", "text": "", "importance": 661},
            {"event": "Paul and Silas imprisoned", "ref": "Acts.16.31", "text": "", "importance": 500},
            {"event": "First Missionary Journey", "ref": "Acts.13.46", "text": "", "importance": 440},
            {"event": "First Missionary Journey", "ref": "Acts.13.47", "text": "", "importance": 300},
        ]
        picked = focus.pick_event_verses(rows)
        # One per event first; then the events' next-best verses (Acts 13:47), never a repeat.
        self.assertEqual([p["ref"] for p in picked], ["Acts.16.25", "Acts.16.31", "Acts.13.46", "Acts.13.47"])
        self.assertEqual(len({p["event"] for p in picked[:3]}), 3)

    def test_one_long_event_gives_several_verses(self):
        # Elijah: 92 verses, one event. One verse per event left his view almost empty.
        rows = [{"event": "Prophecies of Elijah", "ref": f"1Kgs.18.{n}", "text": "", "importance": 100 - n} for n in (21, 36, 38, 39)]
        self.assertEqual([p["ref"] for p in focus.pick_event_verses(rows)], ["1Kgs.18.21", "1Kgs.18.36", "1Kgs.18.38", "1Kgs.18.39"])


def fake_verse_db(cypher, params=None):
    if "RETURN v.osisRef AS ref, v.verseText AS text" in cypher:
        return [] if params["ref"] == "Nope.1.1" else [{"ref": params["ref"], "text": "For God so loved the world"}]
    if "[r:CROSS_REF]-(o:Verse)" in cypher:
        return [ref_row("Rom.5.8", 956), ref_row("Rom.5.8", 900, outgoing=False), ref_row("John.3.15", 483),
                ref_row("1John.4.9", 678), ref_row("Job.1.1", 2)]
    if "elementId(a) < elementId(b)" in cypher:   # connections among the chosen nodes
        assert sorted(params) == ["event", "person", "place", "verse"], params
        return [
            {"source": "verse:Rom.5.8", "target": "verse:1John.4.9", "type": "CROSS_REF", "votes": 92},
            {"source": "verse:Rom.5.8", "target": "person:god_1324", "type": "MENTIONS", "votes": None},
            {"source": "person:jesus_905", "target": "event:Jesus and Nicodemus", "type": "PARTICIPATED_IN", "votes": None},
        ]
    if "AS eventVerses" in cypher:   # people in the verse's event who are not named in the verse
        return [{"event": "Jesus and Nicodemus", "eventVerses": 21, "id": "nicodemus_2156", "label": "Nicodemus", "inEvent": 3}]
    if "[r:MENTIONS|DESCRIBES]->(n)" in cypher:
        return [
            {"type": "Event", "rel": "DESCRIBES", "id": "Jesus and Nicodemus", "label": "Jesus and Nicodemus", "verses": 21},
            {"type": "Person", "rel": "MENTIONS", "id": "jesus_905", "label": "Jesus", "verses": 1831},
            {"type": "Person", "rel": "MENTIONS", "id": "god_1324", "label": "God", "verses": 8587},
        ]
    raise AssertionError("Unexpected query: " + cypher)


class SharedWords(unittest.TestCase):
    """The words a verse shares with a cross-reference, for marking them side by side."""

    MATT = ("And they crucified him, and parted his garments, casting lots: that it might be fulfilled which "
            "was spoken by the prophet, They parted my garments among them, and upon my vesture did they cast lots.")

    def test_a_quotation_shares_its_words_matched_by_stem(self):
        center, other = focus.shared_words(self.MATT, "They part my garments among them, and cast lots upon my vesture.")
        self.assertEqual(other, ["part", "garments", "cast", "lots", "vesture"])
        self.assertEqual(center, ["parted", "garments", "casting", "lots", "vesture", "cast"])

    def test_a_link_of_meaning_shares_nothing(self):
        self.assertEqual(focus.shared_words(self.MATT, "they pierced my hands and my feet."), ([], []))

    def test_common_and_small_words_are_never_marked(self):
        # "LORD" and "God" are in thousands of verses; "and", "my" in nearly all
        self.assertEqual(focus.shared_words("The LORD is my God and my shepherd", "my God, the LORD, and my shepherd"),
                         (["shepherd"], ["shepherd"]))

    def test_kjv_forms_of_be_and_do_are_small_words(self):
        # Psalm 2:7 and Hebrews 1:5 were matched on "art" ("Thou art my Son")
        self.assertEqual(focus.shared_words("Thou art my Son; this day have I begotten thee",
                                            "Thou art my Son, this day have I begotten thee"),
                         (["begotten"], ["begotten"]))

    def test_kjv_endings(self):
        self.assertEqual({focus.word_stem(w) for w in ("love", "loveth", "lovest", "loved", "loves")}, {"lov"})
        self.assertEqual(focus.word_stem("sin"), "sin")          # too short to cut
        self.assertEqual(focus.shared_words(None, "text"), ([], []))


class Headword(unittest.TestCase):
    """Easton's descriptions are stored without the name they begin with; it is put back."""

    def test_name_put_back_before_a_lower_case_start(self):
        self.assertEqual(focus.with_headword("David", " beloved, the eighth and youngest son of Jesse"),
                         "David, beloved, the eighth and youngest son of Jesse")
        self.assertEqual(focus.with_headword("God", "(A.S. and Dutch God), the name"), "God (A.S. and Dutch God), the name")

    def test_a_description_that_reads_whole_is_left_alone(self):
        self.assertEqual(focus.with_headword("Ruth", "A Moabitess, the wife of Mahlon."), "A Moabitess, the wife of Mahlon.")
        self.assertEqual(focus.with_headword(None, "beloved"), "beloved")


class Writers(unittest.TestCase):
    """What a person is traditionally held to have written: grouped by book, in Bible order."""

    def row(self, book, title, order, chapter, of):
        return {"book": book, "title": title, "order": order, "chapter": chapter, "of": of}

    def test_whole_books_in_bible_order(self):
        rows = [self.row("Heb", "Hebrews", 58, c, 13) for c in range(13, 0, -1)] + \
               [self.row("Rom", "Romans", 45, c, 16) for c in range(1, 17)]
        self.assertEqual(focus.written_books(rows), [
            {"book": "Rom", "title": "Romans", "chapters": 16, "of": 16, "first": 1},
            {"book": "Heb", "title": "Hebrews", "chapters": 13, "of": 13, "first": 1}])

    def test_part_of_a_book_is_counted_from_its_first_chapter(self):
        rows = [self.row("Ps", "Psalms", 19, c, 150) for c in (51, 3, 23, 23)]   # a chapter given twice counts once
        self.assertEqual(focus.written_books(rows), [{"book": "Ps", "title": "Psalms", "chapters": 3, "of": 150, "first": 3}])

    def test_nothing_written_and_incomplete_rows(self):
        self.assertEqual(focus.written_books(None), [])
        self.assertEqual(focus.written_books([{"book": None, "chapter": 1}, {"book": "Job", "chapter": None}]), [])


class FocusVerse(unittest.TestCase):
    def test_verse_focus_shape(self):
        result = focus.build_focus(fake_verse_db, "verse", "John.3.16", 9)
        self.assertEqual(result["center"]["id"], "John.3.16")
        ids = [n["id"] for n in result["nodes"]]
        # Nicodemus is not named in John 3:16; he comes from the event, after the named people.
        self.assertEqual(ids, ["Rom.5.8", "1John.4.9", "Jesus and Nicodemus", "jesus_905", "god_1324", "nicodemus_2156"])
        self.assertEqual(result["nodes"][0]["reason"], "956 votes, cited both ways")
        self.assertTrue(result["nodes"][5]["implied"])
        self.assertEqual(result["nodes"][5]["reason"], "Not named in this verse, took part in Jesus and Nicodemus")
        self.assertEqual(result["meta"]["shown"], 6)
        self.assertEqual(result["meta"]["candidates"]["cross_ref"], 4)  # 4 distinct verses, 2 shown
        self.assertEqual(len(result["edges"]), 6)
        # Links among the neighbours: the cross-reference and Jesus-event stay, the link to God is dropped.
        self.assertEqual([(l["source"], l["target"], l["label"]) for l in result["links"]], [
            ("event:Jesus and Nicodemus", "person:jesus_905", "took part in the event"),
            ("verse:1John.4.9", "verse:Rom.5.8", "cross-reference, 92 votes"),
        ])
        self.assertEqual(result["edges"][0], {"source": "verse:John.3.16", "target": "verse:Rom.5.8",
                                              "type": "CROSS_REF", "weight": 1434.0})

    def test_a_verse_says_whether_a_path_can_start_from_it(self):
        # John 3:16 names Jesus and has an event; a verse naming only God can be joined to nothing
        self.assertTrue(focus.build_focus(fake_verse_db, "verse", "John.3.16", 9)["center"]["connectable"])

        def only_god(named_in_a_cross_reference):
            def run(cypher, params=None):
                if "(w:Verse)-[:MENTIONS|DESCRIBES]->(n)" in cypher:      # does a cross-referenced verse name anyone?
                    self.assertEqual(params["votes"], focus.MIN_VOTES)
                    return [{"id": "x"}] if named_in_a_cross_reference else []
                rows = fake_verse_db(cypher, params)
                if "[r:MENTIONS|DESCRIBES]->(n)" in cypher:
                    return [r for r in rows if r.get("id") == "god_1324"]
                return rows
            return run
        self.assertFalse(focus.build_focus(only_god(False), "verse", "John.3.16", 9)["center"]["connectable"])
        # John 1:12 names only God, but is cross-referenced with Galatians 3:26, which names Jesus
        self.assertTrue(focus.build_focus(only_god(True), "verse", "John.3.16", 9)["center"]["connectable"])

    def test_references_written_for_a_sentence(self):
        self.assertEqual(focus.pretty_ref("Gal.3.26"), "Gal 3:26")
        self.assertEqual(focus.pretty_ref("1Sam.17.49"), "1 Sam 17:49")
        self.assertEqual(focus.pretty_ref("Ps.23.1"), "Psalm 23:1")

    def test_unknown_verse(self):
        with self.assertRaises(focus.NotFound):
            focus.build_focus(fake_verse_db, "verse", "Nope.1.1", 9)

    def test_k_is_clamped(self):
        result = focus.build_focus(fake_verse_db, "verse", "John.3.16", 1)
        self.assertEqual(result["meta"]["k"], focus.MIN_K)
        self.assertEqual(len(result["nodes"]), focus.MIN_K)


class FocusEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from src.cross_reference.api import server
        cls.server = server
        cls.client = TestClient(server.app)

    def test_endpoint_returns_focus(self):
        with patch.object(self.server, "run_query", side_effect=fake_verse_db):
            response = self.client.get("/api/focus/verse/John.3.16", params={"k": 7})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["meta"]["k"], 7)
        self.assertEqual(response.json()["nodes"][0]["id"], "Rom.5.8")

    def test_endpoint_404_for_unknown_node(self):
        with patch.object(self.server, "run_query", side_effect=fake_verse_db):
            response = self.client.get("/api/focus/verse/Nope.1.1")
        self.assertEqual(response.status_code, 404)

    def test_define_endpoint(self):
        with patch.object(self.server, "run_query", return_value=[{"term": "Coney", "text": "an animal"}]):
            response = self.client.get("/api/define/coney")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["entries"], [{"term": "Coney", "text": "an animal"}])

    def test_chapter_endpoint(self):
        # Every row of the query carries the chapter's writers; the endpoint gives them once, by name.
        writers = [{"id": "samuel_2577", "name": "Samuel"}, {"id": "nathan_2178", "name": "Nathan"},
                   {"id": "samuel_2577", "name": "Samuel"}, {"id": None, "name": "nobody"}]
        rows = [{"book": "John", "title": "John", "osisRef": "John.3.16", "num": 16, "text": "For God",
                 "mdText": "For [God](/person/god_1324)", "strong": 64, "writers": writers},
                {"book": "John", "title": "John", "osisRef": "John.3.17", "num": 17, "text": "For God sent", "mdText": "",
                 "strong": 4, "writers": writers}]
        with patch.object(self.server, "run_query", return_value=rows):
            response = self.client.get("/api/chapter/john/3")
        self.assertEqual(response.status_code, 200)
        verses = response.json()["verses"]
        self.assertEqual(verses[0]["osisRef"], "John.3.16")
        self.assertEqual([(v["strong"], v["key"]) for v in verses], [(64, True), (4, False)])
        self.assertEqual(response.json()["writers"], [{"id": "nathan_2178", "name": "Nathan"}, {"id": "samuel_2577", "name": "Samuel"}])
        for row in rows:   # an anonymous psalm: no writer
            row["writers"] = []
        with patch.object(self.server, "run_query", return_value=rows):
            self.assertEqual(self.client.get("/api/chapter/john/3").json()["writers"], [])
        with patch.object(self.server, "run_query", return_value=[]):
            self.assertEqual(self.client.get("/api/chapter/john/99").status_code, 404)

    def test_home_is_the_reader_and_the_old_search_address_leads_to_it(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("id=\"reader\"", home.text)
        self.assertEqual(self.client.get("/read").text, home.text)
        # A browser must ask whether the page changed: after a deploy, an old copy with the new API is broken.
        for address in ("/", "/read", "/arc"):
            self.assertEqual(self.client.get(address).headers.get("cache-control"), "no-cache", address)
        # The separate search page is retired: its address redirects to the reader.
        plain = self.client.get("/search", follow_redirects=False)
        self.assertEqual((plain.status_code, plain.headers["location"]), (307, "/"))
        asked = self.client.get("/search", params={"q": "Mount Hor"}, follow_redirects=False)
        self.assertEqual(asked.headers["location"], "/#search/Mount%20Hor")
        self.assertEqual(self.client.get("/search").text, home.text)   # followed, it is the reader

    def test_rules_endpoint_reports_the_numbers_the_code_uses(self):
        rules = self.client.get("/api/focus-rules").json()
        self.assertEqual(rules["minVotes"], focus.MIN_VOTES)
        self.assertEqual(rules["weakVotes"], focus.WEAK_VOTES)
        self.assertEqual(rules["minCrossRefs"], focus.MIN_CROSS_REFS)
        self.assertEqual(rules["maxPerBook"], focus.MAX_PER_BOOK)
        self.assertEqual(rules["defaultK"], focus.DEFAULT_K)
        self.assertEqual(rules["quotas"]["verse"][0], ["cross_ref", 4])
        from src.cross_reference.api import paths
        self.assertEqual(rules["maxPathSteps"], paths.MAX_STEPS)

    def test_verses_endpoint(self):
        def run(cypher, params=None):
            if "AS label" in cypher:
                return [{"label": "David Kills Goliath"}]
            if "AS total" in cypher:
                return [{"total": 58}]
            return [{"id": "1Sam.17.4", "text": "And there went out a champion"}]
        with patch.object(self.server, "run_query", side_effect=run):
            response = self.client.get("/api/verses/event/David Kills Goliath", params={"offset": 0})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["total"], 58)
        self.assertEqual(self.client.get("/api/verses/verse/John.3.16").status_code, 422)

    def test_endpoint_rejects_unknown_type(self):
        response = self.client.get("/api/focus/book/Gen")
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
