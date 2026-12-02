"""Tests for the path between two nodes. No database needed: the graph is built from rows."""
import unittest
import unittest.mock

from src.cross_reference.api import focus, paths


def edge(source, rel, target, sg=None, tg=None):
    st, sid = source.split(":", 1)
    tt, tid = target.split(":", 1)
    return {"st": st, "sid": sid, "sl": sid.capitalize(), "sg": sg, "rel": rel,
            "tt": tt, "tid": tid, "tl": tid.capitalize(), "tg": tg}


ROWS = [
    edge("person:ruth", "PARENT_OF", "person:obed", "Female", "Male"),
    edge("person:obed", "CHILD_OF", "person:ruth", "Male", "Female"),           # the same link, stored the other way
    edge("person:boaz", "PARENT_OF", "person:obed", "Male", "Male"),
    edge("person:ruth", "PARTNER_OF", "person:boaz", "Female", "Male"),
    edge("person:boaz", "PARTNER_OF", "person:ruth", "Male", "Female"),         # spouses are stored both ways
    edge("person:obed", "PARENT_OF", "person:jesse", "Male", "Male"),
    edge("person:jesse", "PARENT_OF", "person:david", "Male", "Male"),
    edge("person:david", "PARTICIPATED_IN", "event:David Kills Goliath", "Male"),
    edge("person:goliath", "PARTICIPATED_IN", "event:David Kills Goliath", "Male"),
    edge("person:david", "BORN_IN", "place:bethlehem", "Male"),
    edge("person:ruth", "PARTICIPATED_IN", "event:Genealogy", "Female"),
    edge("person:david", "PARTICIPATED_IN", "event:Genealogy", "Male"),
    edge("person:god_1324", "PARENT_OF", "person:adam", "Male", "Male"),
    edge("person:god_1324", "PARENT_OF", "person:goliath", "Male", "Male"),     # not true: only to test the block
    edge("person:adam", "PARENT_OF", "person:seth", "Male", "Male"),
    edge("person:esther", "PARTNER_OF", "person:ahasuerus", "Female", "Male"),
    edge("person:jesus", "BORN_IN", "place:bethlehem", "Male"),
    edge("person:jesus", "PARTICIPATED_IN", "event:Sermon", "Male"),
    edge("person:peter", "PARTICIPATED_IN", "event:Sermon", "Male"),
]


def names(path):
    return [n["id"] for n in path["nodes"]]


class GraphRules(unittest.TestCase):
    def setUp(self):
        self.graph = paths.build_graph(ROWS)

    def test_links_stored_twice_are_kept_once(self):
        to_obed = [h for h in self.graph.adj["person:ruth"] if h[0] == "person:obed"]
        self.assertEqual(to_obed, [("person:obed", "PARENT_OF", True)])
        to_boaz = [h for h in self.graph.adj["person:ruth"] if h[0] == "person:boaz"]
        self.assertEqual(len(to_boaz), 1)

    def test_line_of_descent_follows_parents_to_children_only(self):
        hops = paths.shortest(self.graph, "person:ruth", "person:david", {"PARENT_OF"}, forward_only=True)
        self.assertEqual([h[0] for h in hops], ["person:obed", "person:jesse", "person:david"])
        self.assertIsNone(paths.shortest(self.graph, "person:david", "person:ruth", {"PARENT_OF"}, forward_only=True))
        self.assertIsNone(paths.shortest(self.graph, "person:ruth", "person:boaz", {"PARENT_OF"}, forward_only=True))

    def test_shortest_path_may_go_through_an_event(self):
        hops = paths.shortest(self.graph, "person:ruth", "person:david")
        self.assertEqual([h[0] for h in hops], ["event:Genealogy", "person:david"])

    def test_a_blocked_node_can_be_an_end_but_not_a_step(self):
        blocked = {"person:god_1324"}
        self.assertIsNone(paths.shortest(self.graph, "person:goliath", "person:seth", {"PARENT_OF"}, blocked=blocked))
        self.assertEqual(len(paths.shortest(self.graph, "person:goliath", "person:seth", {"PARENT_OF"})), 3)
        self.assertEqual(len(paths.shortest(self.graph, "person:seth", "person:god_1324", blocked=blocked)), 2)

    def test_no_path_and_same_node(self):
        self.assertIsNone(paths.shortest(self.graph, "person:esther", "person:david"))
        self.assertEqual(paths.shortest(self.graph, "person:david", "person:david"), [])

    def test_step_words_read_from_the_node_the_step_leaves(self):
        female, male = {"gender": "Female"}, {"gender": "Male"}
        self.assertEqual(paths.step_words("PARENT_OF", True, female), "Mother of")
        self.assertEqual(paths.step_words("PARENT_OF", False, male), "Son of")
        self.assertEqual(paths.step_words("PARTNER_OF", True, female), "Wife of")
        self.assertEqual(paths.step_words("PARTICIPATED_IN", True, male), "took part in")
        self.assertEqual(paths.step_words("PARTICIPATED_IN", False, {}), "which involved")
        self.assertEqual(paths.step_words("BORN_IN", False, {}), "birthplace of")
        self.assertEqual(paths.step_words("DIED_IN", False, {}), "place of death of")
        self.assertEqual(paths.step_words("MENTIONS", False, {}), "named in")


def pair(votes, a, b):
    return {"votes": votes, "a": {"id": a, "text": "a"}, "b": {"id": b, "text": "b"}}


# strongest first, as the database returns them
CITED = [pair(155, "Exod.33.17", "Rom.8.29"), pair(150, "Exod.33.12", "Rom.8.29"),
         pair(85, "2Cor.3.7", "Heb.8.10"), pair(73, "John.5.46", "Deut.18.15"), pair(60, "Exod.33.12", "John.10.14")]


class Cited(unittest.TestCase):
    def test_no_verse_is_shown_twice(self):
        chosen = paths.pick_cited(CITED)
        self.assertEqual([(p["a"]["id"], p["b"]["id"]) for p in chosen],
                         [("Exod.33.17", "Rom.8.29"), ("2Cor.3.7", "Heb.8.10"), ("John.5.46", "Deut.18.15")])

    def test_fewer_than_the_limit(self):
        self.assertEqual(len(paths.pick_cited(CITED[:2])), 1)
        self.assertEqual(paths.pick_cited([]), [])

    def test_asked_with_the_vote_floor(self):
        asked = []

        def run(cypher, params=None):
            asked.append(params)
            return [{"total": 5, "best": CITED}]
        person = {"type": "person", "id": "moses"}
        found = paths.verses_cited(run, person, {"type": "person", "id": "jesus"})
        self.assertEqual(found["total"], 5)
        self.assertEqual(len(found["pairs"]), paths.MAX_CITED)
        self.assertEqual(asked[0]["votes"], paths.focus.MIN_VOTES)
        self.assertEqual(len(asked), 1)

    def test_a_verse_end_is_joined_through_the_verses_it_is_cross_referenced_with(self):
        asked = []
        best = [{"votes": 20, "a": {"id": "John.1.12", "text": "t"}, "b": {"id": "Gal.3.26", "text": "t"}}]

        def run(cypher, params=None):
            asked.append((cypher, params))
            return [{"total": 4, "best": best}]
        verse, jesus = {"type": "verse", "id": "John.1.12"}, {"type": "person", "id": "jesus_905"}
        found = paths.verses_cited(run, verse, jesus)
        self.assertEqual((found["total"], found["pairs"][0]["b"]["id"]), (4, "Gal.3.26"))
        self.assertEqual(asked[0][1], {"v": "John.1.12", "b": "jesus_905", "votes": paths.focus.MIN_VOTES, "limit": paths.MAX_CITED})
        self.assertIn("NOT (v)-[:MENTIONS|DESCRIBES]->(b)", asked[0][0])      # not a verse that names the other end itself
        # asked the other way round, each pair is turned so that it still reads from the first end to the second
        turned = paths.verses_cited(run, jesus, verse)
        self.assertEqual((turned["pairs"][0]["a"]["id"], turned["pairs"][0]["b"]["id"]), ("Gal.3.26", "John.1.12"))
        # two verses are joined by their own cross-reference, not this way; and none means none
        self.assertEqual(paths.verses_cited(run, verse, {"type": "verse", "id": "Gal.3.26"}), {"total": 0, "pairs": []})
        self.assertEqual(paths.verses_cited(lambda c, p=None: [{"total": 0, "best": []}], verse, jesus), {"total": 0, "pairs": []})


def fake_db(verses_with_both=2):
    def run(cypher, params=None):
        if "MATCH (n:Person) WHERE n.slug = $id" in cypher:
            known = {"ruth": "Female", "david": "Male", "esther": "Female", "boaz": "Male", "goliath": "Male",
                     "jesus": "Male", "peter": "Male", "jesse": "Male"}
            pid = params["id"].lower()
            return [{"id": pid, "label": pid.capitalize(), "gender": known[pid], "text": None}] if pid in known else []
        if "MATCH (n:Place) WHERE n.slug = $id" in cypher:
            return [{"id": "bethlehem", "label": "Bethlehem", "gender": None, "text": None}]
        if "MATCH (v:Verse {osisRef: $id})" in cypher:
            return [{"id": params["id"], "label": params["id"], "gender": None, "text": "And the Philistine..."}]
        if "[r:MENTIONS|DESCRIBES]->(n)" in cypher:   # the names in a verse that is one end
            return [{"type": "person", "id": "goliath", "label": "Goliath", "gender": "Male", "rel": "MENTIONS"}]
        if "collect({ref: w.osisRef" in cypher:   # the people named in the verses a verse is cross-referenced with
            return [{"id": "jesus", "label": "Jesus Christ", "ref": "Gal.3.26", "votes": 20},
                    {"id": "david", "label": "David", "ref": "1Sam.17.50", "votes": 9}]
        if "size(pairs) AS total" in cypher:     # cross-references between their verses
            return [{"total": len(CITED), "best": CITED}]
        if "size(verses) AS total" in cypher:
            best = [{"id": "Ruth.4.17", "text": "t", "importance": 9}, {"id": "Matt.1.5", "text": "t", "importance": 5}]
            return [{"total": verses_with_both, "best": best[:verses_with_both]}]
        if "[r:CROSS_REF]-(y:Verse" in cypher:
            return [{"votes": None}]
        raise AssertionError("Unexpected query: " + cypher)
    return run


class Suggestions(unittest.TestCase):
    """What "Connect to…" offers when it is opened: well-known people a chain really reaches."""

    def setUp(self):
        self.graph = paths.build_graph(ROWS)
        self.known = {"david": "David", "jesus": "Jesus Christ", "esther": "Esther", "nobody": "Not in the graph"}

    def test_only_people_a_chain_reaches_nearest_first(self):
        with unittest.mock.patch.object(paths, "CONNECT_SUGGESTIONS", self.known):
            found = paths.suggestions(fake_db(), "person", "ruth", self.graph)
        # Jesus is joined to David only by a birthplace, which is no bridge in a longer chain; Esther to nobody here
        self.assertEqual([s["id"] for s in found], ["david"])
        self.assertEqual(found[0]["label"], "David")
        self.assertEqual(found[0]["summary"], "David descends from Ruth: 3 generations")
        self.assertTrue(all(s["type"] == "person" for s in found))

    def test_the_node_itself_is_not_offered_and_no_more_than_the_limit(self):
        with unittest.mock.patch.object(paths, "CONNECT_SUGGESTIONS", self.known):
            found = paths.suggestions(fake_db(), "person", "david", self.graph)
        self.assertNotIn("david", [s["id"] for s in found])
        self.assertLessEqual(len(found), paths.MAX_SUGGESTIONS)

    def test_a_verse_is_joined_through_the_names_in_it(self):
        with unittest.mock.patch.object(paths, "CONNECT_SUGGESTIONS", self.known):
            found = paths.suggestions(fake_db(), "verse", "1Sam.17.49", self.graph)   # the fake verse names Goliath
        self.assertEqual(found[0]["id"], "david")
        # ...and where chains are too few, the people named in the verses it is cross-referenced with, each once
        self.assertEqual([s["id"] for s in found], ["david", "jesus"])
        self.assertEqual(found[1]["summary"], "named in Gal 3:26, which is cross-referenced with this verse")


class BuildPaths(unittest.TestCase):
    def setUp(self):
        self.graph = paths.build_graph(ROWS)

    def test_ruth_to_david_gives_the_line_and_the_shortcut(self):
        result = paths.build_paths(fake_db(), "person", "ruth", "person", "david", self.graph)
        kinds = [p["kind"] for p in result["paths"]]
        self.assertEqual(kinds, ["descent"])   # the route through "Genealogy" saves one step: not worth a second answer
        descent = result["paths"][0]
        self.assertEqual(names(descent), ["ruth", "obed", "jesse", "david"])
        self.assertEqual([s["text"] for s in descent["steps"]], ["Mother of", "Father of", "Father of"])
        self.assertEqual(descent["summary"], "David descends from Ruth: 3 generations")
        self.assertEqual(result["together"]["total"], 2)

    def test_descent_is_read_from_the_first_name_given(self):
        result = paths.build_paths(fake_db(), "person", "david", "person", "ruth", self.graph)
        descent = [p for p in result["paths"] if p["kind"] == "descent"][0]
        self.assertEqual(names(descent), ["david", "jesse", "obed", "ruth"])
        self.assertEqual([s["text"] for s in descent["steps"]], ["Son of", "Son of", "Son of"])
        self.assertEqual(descent["summary"], "David descends from Ruth: 3 generations")

    def test_when_the_line_is_the_shortest_path_it_is_shown_once(self):
        result = paths.build_paths(fake_db(0), "person", "boaz", "person", "ruth", self.graph)
        self.assertEqual([p["kind"] for p in result["paths"]], ["shortest"])   # spouses: no line of descent
        self.assertEqual(result["paths"][0]["steps"][0]["text"], "Husband of")

    def test_no_connection_is_an_answer_not_an_error(self):
        result = paths.build_paths(fake_db(0), "person", "esther", "person", "david", self.graph)
        self.assertEqual(result["paths"], [])
        self.assertEqual(result["together"], {"total": 0, "verses": []})
        self.assertEqual(result["cited"]["total"], len(CITED))   # yet their verses cite one another

    def test_a_verse_end_is_joined_to_the_names_in_it(self):
        result = paths.build_paths(fake_db(), "verse", "1Sam.17.49", "place", "bethlehem", self.graph)
        path = result["paths"][0]
        self.assertEqual(names(path), ["1Sam.17.49", "goliath", "David Kills Goliath", "david", "bethlehem"])
        self.assertEqual([s["text"] for s in path["steps"]], ["names", "took part in", "which involved", "born in"])
        self.assertEqual(path["summary"], "4 steps")
        self.assertEqual(result["together"]["total"], 0)   # not asked for a verse end

    def test_a_place_joins_two_people_only_directly(self):
        # David and Jesus, both born in Bethlehem: two steps, shown.
        result = paths.build_paths(fake_db(0), "person", "david", "person", "jesus", self.graph)
        self.assertEqual(names(result["paths"][0]), ["david", "bethlehem", "jesus"])
        self.assertEqual([s["text"] for s in result["paths"][0]["steps"]], ["born in", "birthplace of"])
        # Jesse to Peter would need Bethlehem as a bridge in a longer path: not shown.
        result = paths.build_paths(fake_db(0), "person", "jesse", "person", "peter", self.graph)
        self.assertEqual(result["paths"], [])

    def test_a_route_only_one_step_shorter_than_the_line_is_not_shown(self):
        graph = paths.build_graph(ROWS + [edge("person:ruth", "PARTICIPATED_IN", "event:Harvest", "Female"),
                                          edge("person:jesse", "PARTICIPATED_IN", "event:Harvest", "Male")])
        result = paths.build_paths(fake_db(0), "person", "ruth", "person", "jesse", graph)   # line 2, other route 2
        self.assertEqual([p["kind"] for p in result["paths"]], ["descent"])

    def test_a_long_way_round_is_reported_but_not_shown(self):
        chain = [edge(f"person:p{i}", "PARTNER_OF", f"person:p{i + 1}") for i in range(paths.MAX_STEPS + 1)]
        graph = paths.build_graph(chain)
        run = lambda cypher, params=None: (
            [{"id": params["id"], "label": params["id"], "gender": None, "text": None}] if "n.slug = $id" in cypher
            else [{"total": 0, "best": []}])
        far = paths.build_paths(run, "person", "p0", "person", f"p{paths.MAX_STEPS + 1}", graph)
        self.assertEqual(far["paths"], [])
        self.assertEqual(far["tooFar"], paths.MAX_STEPS + 1)
        near = paths.build_paths(run, "person", "p0", "person", f"p{paths.MAX_STEPS}", graph)
        self.assertEqual(near["paths"][0]["length"], paths.MAX_STEPS)
        self.assertIsNone(near["tooFar"])

    def test_unknown_node_and_same_node(self):
        with self.assertRaises(focus.NotFound):
            paths.build_paths(fake_db(), "person", "nobody", "person", "david", self.graph)
        same = paths.build_paths(fake_db(), "person", "david", "person", "David", self.graph)
        self.assertTrue(same["same"])
        self.assertEqual(same["paths"], [])

    def test_graph_is_read_once_and_kept(self):
        calls = []
        def run(cypher, params=None):
            calls.append(cypher)
            return ROWS
        paths.forget_graph()
        first = paths.load_graph(run)
        self.assertIs(paths.load_graph(run), first)
        self.assertEqual(len(calls), 1)
        paths.forget_graph()


class PathEndpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from src.cross_reference.api import server
        cls.server = server
        cls.client = TestClient(server.app)

    def setUp(self):
        paths.forget_graph()

    def tearDown(self):
        paths.forget_graph()

    def run_query(self, cypher, params=None):
        if "RETURN toLower(labels(s)[0]) AS st" in cypher:   # the story graph
            return ROWS
        return fake_db()(cypher, params)

    def test_endpoint_returns_the_line_of_descent(self):
        from unittest.mock import patch
        with patch.object(self.server, "run_query", side_effect=self.run_query):
            response = self.client.get("/api/path", params={"a": "person:Ruth", "b": "person:David"})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([n["id"] for n in body["paths"][0]["nodes"]], ["ruth", "obed", "jesse", "david"])
        self.assertEqual(body["maxSteps"], paths.MAX_STEPS)

    def test_endpoint_rejects_a_badly_written_end_and_an_unknown_node(self):
        from unittest.mock import patch
        self.assertEqual(self.client.get("/api/path", params={"a": "Ruth", "b": "person:David"}).status_code, 422)
        self.assertEqual(self.client.get("/api/path", params={"a": "book:Gen", "b": "person:David"}).status_code, 422)
        self.assertEqual(self.client.get("/api/path", params={"a": "person:Ruth"}).status_code, 422)
        with patch.object(self.server, "run_query", side_effect=self.run_query):
            self.assertEqual(self.client.get("/api/path", params={"a": "person:Nobody", "b": "person:David"}).status_code, 404)

    def test_question_answering_endpoint_is_gone(self):
        self.assertIn(self.client.post("/api/qa/ask", json={"question": "Who was David?"}).status_code, (404, 405))


if __name__ == "__main__":
    unittest.main()
