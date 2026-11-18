import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.cross_reference.api import server


class VerseNetApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(server.app)

    def test_health_returns_ok(self):
        with patch.object(server, "run_query", return_value=[{"ok": 1}]):
            response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "neo4j": "connected"})

    def test_search_groups_results_and_true_verse_count(self):
        def fake_run_query(cypher, params=None):
            if "RETURN label, type, id, description, extra" in cypher:
                return [
                    {"label": "Moses", "type": "Person", "id": "Moses", "description": "Leader of Israel", "extra": None},
                    {"label": "Exod.2.10", "type": "Verse", "id": "Exod.2.10", "description": "She called his name Moses", "extra": None},
                ]
            if "RETURN count(v) AS total" in cypher:
                return [{"total": 42}]
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.get("/api/search", params={"q": "Moses"})

        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["query"], "Moses")
        self.assertEqual(payload["true_verse_count"], 42)
        self.assertIn("Person", payload["results"])
        self.assertIn("Verse", payload["results"])
        self.assertEqual(payload["results"]["Person"][0]["label"], "Moses")
        self.assertEqual(payload["engine"], "basic")  # no full-text index in this fake database

    def test_place_entity_returns_true_graph_count(self):
        def fake_run_query(cypher, params=None):
            if "RETURN n.slug AS slug" in cypher:
                return [{"slug": "jerusalem_636"}]
            if "pl.featureType AS featureType,\n               pl.latitude" in cypher:
                return [{"name": "Jerusalem", "slug": "jerusalem_636", "featureType": "city",
                         "latitude": 31.78, "longitude": 35.22, "verses": 99}]
            if "RETURN pl.name AS name" in cypher:
                return [{
                    "name": "Jerusalem",
                    "description": "A major city in the biblical narrative.",
                    "latitude": 31.78,
                    "longitude": 35.22,
                    "featureType": "city",
                }]
            if "MATCH (v:Verse)-[:MENTIONS]->(pl:Place" in cypher and "RETURN v.osisRef AS ref" in cypher:
                return [{"ref": "Ps.122.6", "text": "Pray for the peace of Jerusalem."}]
            if "MATCH (v:Verse)-[:MENTIONS]->(pl:Place" in cypher and "RETURN count(v) AS total" in cypher:
                return [{"total": 99}]
            if "[:BORN_IN]" in cypher:
                return [{"name": "Solomon"}]
            if "[:DIED_IN]" in cypher:
                return [{"name": "Jesus"}]
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.get("/api/entity/place/Jerusalem")

        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["total_verses"], 99)
        self.assertEqual(payload["place"]["name"], "Jerusalem")
        self.assertEqual(payload["verses"][0]["ref"], "Ps.122.6")
        self.assertEqual(payload["same_name"], [])  # only one Jerusalem, so no namesake list

    def test_book_entity_returns_detail_payload(self):
        def fake_run_query(cypher, params=None):
            if "RETURN b.osisRef AS osisRef" in cypher:
                return [{
                    "osisRef": "Gen",
                    "title": "Genesis",
                    "shortName": "Gen",
                    "bookOrder": 1,
                    "testament": "Old Testament",
                    "chapterCount": 50,
                    "verseCount": 1533,
                }]
            if "RETURN v.osisRef AS ref" in cypher:
                return [{"ref": "Gen.1.1", "text": "In the beginning God created the heaven and the earth."}]
            if "RETURN related.title AS book" in cypher:
                return [{"book": "Exodus", "osisRef": "Exod", "refCount": 25}]
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.get("/api/entity/book/Gen")

        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["book"]["title"], "Genesis")
        self.assertEqual(payload["related_books"][0]["book"], "Exodus")
        self.assertEqual(payload["sample_verses"][0]["ref"], "Gen.1.1")

    def test_dictionary_entity_returns_definition_and_verse_count(self):
        def fake_run_query(cypher, params=None):
            if "RETURN d.term AS term" in cypher:
                return [{"term": "apple", "dictText": "A fruit referenced in poetic passages."}]
            if "MATCH (v:Verse)" in cypher and "RETURN v.osisRef AS ref" in cypher:
                return [{"ref": "Ps.17.8", "text": "Keep me as the apple of the eye."}]
            if "MATCH (v:Verse)" in cypher and "RETURN count(v) AS total" in cypher:
                return [{"total": 5}]
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.get("/api/entity/dictionary/apple")

        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["entry"]["term"], "apple")
        self.assertEqual(payload["total_verses"], 5)
        self.assertEqual(payload["verses"][0]["ref"], "Ps.17.8")


class CrossRefsForVerseTests(unittest.TestCase):
    """GET /api/cross-refs/verse/{osisRef} (added October 2026)."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(server.app)

    def test_unknown_verse_returns_404(self):
        with patch.object(server, "run_query", return_value=[]):
            response = self.client.get("/api/cross-refs/verse/Gen.99.99")

        self.assertEqual(response.status_code, 404)

    def test_returns_refs_and_passes_filters(self):
        calls = []

        def fake_run_query(cypher, params=None):
            calls.append(params or {})
            if "RETURN v.verseText AS text" in cypher:
                return [{"text": "For God so loved the world"}]
            return [
                {"osisRef": "Rom.5.8", "verseText": "But God commendeth", "direction": "outgoing",
                 "votes": 956, "confidence": "high", "isRange": False, "rangeEnd": None,
                 "rangeSize": 1, "sameBook": False, "crossTestament": False, "reciprocal": True},
                {"osisRef": "1John.4.9", "verseText": "In this was manifested", "direction": "outgoing",
                 "votes": 678, "confidence": "high", "isRange": True, "rangeEnd": "1John.4.10",
                 "rangeSize": 2, "sameBook": False, "crossTestament": False, "reciprocal": False},
            ]

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.get(
                "/api/cross-refs/verse/John.3.16",
                params={"min_confidence": "high", "direction": "outgoing", "limit": 10},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["osisRef"], "John.3.16")
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["crossReferences"][1]["rangeEnd"], "1John.4.10")
        query_params = calls[-1]
        self.assertEqual(query_params["min_level"], 2)
        self.assertEqual(query_params["direction"], "outgoing")
        self.assertEqual(query_params["limit"], 10)

    def test_invalid_confidence_is_rejected(self):
        response = self.client.get("/api/cross-refs/verse/John.3.16", params={"min_confidence": "great"})

        self.assertEqual(response.status_code, 422)


class SearchQueryBuilderTests(unittest.TestCase):
    """Pure functions that turn user input into Lucene queries."""

    def test_tokens_strip_lucene_syntax(self):
        self.assertEqual(server.search_tokens('Moses* OR "x"~3 (AND) ^9'), ["moses", "or", "x", "3", "and", "9"])
        self.assertEqual(server.search_tokens("  !!!  "), [])
        self.assertEqual(server.search_tokens("David's house, Zion\u2019s sake"), ["david", "house", "zion", "sake"])

    def test_name_query_is_strict_unless_fuzzy_requested(self):
        self.assertEqual(server.name_lucene_query(["jesus"]), "(jesus^4 OR jesus*^2)")
        self.assertEqual(server.name_lucene_query(["eve"], fuzzy=True), "(eve^4 OR eve*^2)")  # too short for fuzzy
        self.assertEqual(server.name_lucene_query(["glbeah"], fuzzy=True), "(glbeah^4 OR glbeah*^2 OR glbeah~1)")
        self.assertIn("jerusalam~2", server.name_lucene_query(["jerusalam"], fuzzy=True))
        self.assertTrue(server.name_lucene_query(["moses", "jesus"]).startswith('"moses jesus"^8 OR '))

    def test_name_query_ignores_small_words_except_in_the_phrase(self):
        q = server.name_lucene_query(["in", "the", "beginning"])
        self.assertEqual(q, '"in the beginning"^8 OR (beginning^4 OR beginning*^2)')
        self.assertEqual(server.name_lucene_query(["the"]), "(the^4 OR the*^2)")  # nothing else to search

    def test_verse_query_modes(self):
        self.assertEqual(server.verse_lucene_query(["love"], "all"), "love")
        self.assertEqual(server.verse_lucene_query(["faith", "hope"], "all"), '(faith AND hope) OR "faith hope"^4')
        self.assertEqual(server.verse_lucene_query(["faith", "hope"], "any"), "faith OR hope")
        self.assertEqual(server.verse_lucene_query(["jerusalam", "eve"], "fuzzy"), "jerusalam~1 AND eve")


class FullTextSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(server.app)

    def fake_db(self, name_rows, verse_rows_by_mode, counts_by_mode=None, who_rows=None):
        calls = []

        def fake_run_query(cypher, params=None):
            params = params or {}
            calls.append((cypher, params))
            if "(p:Person) WHERE p.slug IN $slugs" in cypher:      # who each person in the results is
                return who_rows or []
            if "(p:Place) WHERE p.slug IN $slugs" in cypher:
                return []
            if "entity_name_ft" in cypher:
                return name_rows
            if "verse_text_ft" in cypher:
                mode = "any" if " OR " in params["q"] and "AND" not in params["q"] else (
                    "fuzzy" if "~" in params["q"] else "all")
                if "count(node) AS total" in cypher:
                    return [{"total": (counts_by_mode or {}).get(mode, len(verse_rows_by_mode.get(mode, [])))}]
                rows = verse_rows_by_mode.get(mode, [])
                return rows[params.get("skip", 0):params.get("skip", 0) + params.get("limit", len(rows))]
            raise AssertionError("Unexpected query: " + cypher)

        return fake_run_query, calls

    @staticmethod
    def person(label, slug, mentions=0, exact=True):
        return {"type": "Person", "label": label, "id": slug, "description": None, "extra": None,
                "mentions": mentions, "exact": exact, "rank": 1.0}

    def test_people_are_returned_by_slug_with_full_titles(self):
        rows = [self.person("Jesus Christ", "jesus_905", 1831), self.person("Jesus", "jesus_904", 1)]
        fake, _ = self.fake_db(rows, {"all": [{"label": "John.3.16", "id": "John.3.16", "description": "For God so loved", "refs": 93, "rank": 2.0}]})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "Jesus"}).json()

        self.assertEqual(payload["engine"], "fulltext")
        people = payload["results"]["Person"]
        self.assertEqual([p["id"] for p in people], ["jesus_905", "jesus_904"])
        self.assertEqual(people[0]["label"], "Jesus Christ")
        self.assertEqual(people[1]["description"], "Mentioned in 1 verse")
        self.assertEqual(payload["true_verse_count"], 1)
        self.assertEqual(list(payload["results"]), ["Person", "Verse"])

    def test_duplicates_removed_and_type_limits_applied(self):
        rows = [self.person(f"Person {i}", f"p_{i}", exact=False) for i in range(15)] + [self.person("Person 0", "p_0", exact=False)]
        rows += [{"type": "Dictionary", "label": "Abda", "id": "Abda", "description": "x", "extra": None,
                  "mentions": 0, "exact": True, "rank": 1.0}] * 3
        fake, _ = self.fake_db(rows, {})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "person"}).json()

        self.assertEqual(len(payload["results"]["Person"]), 10)
        self.assertEqual(len(payload["results"]["Dictionary"]), 1)
        self.assertNotIn("Verse", payload["results"])
        self.assertIsNone(payload["verse_match"])

    def test_multi_word_falls_back_from_all_words_to_any_word(self):
        verse = {"label": "1Cor.13.13", "id": "1Cor.13.13", "description": "faith, hope, charity", "refs": 40, "rank": 1.0}
        fake, calls = self.fake_db([], {"all": [], "any": [verse]}, {"any": 120})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "faith hopes"}).json()

        self.assertEqual(payload["verse_match"], "any")
        self.assertEqual(payload["true_verse_count"], 120)
        self.assertEqual(payload["results"]["Verse"][0]["extra"], 40)

    def test_typo_falls_back_to_fuzzy_verses(self):
        verse = {"label": "Ps.122.6", "id": "Ps.122.6", "description": "peace of Jerusalem", "refs": 9, "rank": 1.0}
        fake, calls = self.fake_db([], {"all": [], "fuzzy": [verse]})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "Jerusalam"}).json()

        self.assertEqual(payload["verse_match"], "fuzzy")
        self.assertIn("jerusalam~1", [p.get("q") for _, p in calls])


    @staticmethod
    def verse(ref, text="x"):
        return {"label": ref, "id": ref, "description": text, "refs": 5, "rank": 1.0}

    def test_people_with_one_name_are_told_apart(self):
        rows = [self.person("Mary", "mary_1943", 14), self.person("Mary", "mary_1940", 8)]
        who = [
            {"slug": "mary_1943", "gender": "Female", "alsoCalled": "Magdalene", "mentions": 14, "first": "Matt.27.56",
             "parents": [], "partners": [], "children": []},
            {"slug": "mary_1940", "gender": "Female", "alsoCalled": None, "mentions": 8, "first": "Matt.27.56",
             "parents": [], "partners": [{"name": "Cleophas"}], "children": []},
        ]
        fake, _ = self.fake_db(rows, {}, who_rows=who)
        with patch.object(server, "run_query", side_effect=fake):
            people = self.client.get("/api/search", params={"q": "Mary"}).json()["results"]["Person"]

        self.assertEqual([p["who"] for p in people], ["also called Magdalene", "wife of Cleophas"])
        self.assertEqual(people[0]["first"], "Matt.27.56")
        self.assertEqual(people[0]["mentions"], 14)
        self.assertEqual(people[0]["description"], "")   # the count is not said twice

    def test_everyone_with_the_exact_name_is_listed(self):
        rows = [self.person("Zechariah", f"zechariah_{i}", 30 - i) for i in range(26)]
        rows += [self.person(f"Zechariah the {i}th", f"other_{i}", exact=False) for i in range(15)]
        fake, _ = self.fake_db(rows, {})
        with patch.object(server, "run_query", side_effect=fake):
            people = self.client.get("/api/search", params={"q": "Zechariah"}).json()["results"]["Person"]
        self.assertEqual(len(people), 26)                       # all the exact ones, and no padding after them
        self.assertTrue(all(p["id"].startswith("zechariah_") for p in people))

    def test_places_with_one_name_are_told_apart(self):
        def fake_run_query(cypher, params=None):
            if "entity_name_ft" in cypher:
                return [FuzzyNameFallbackTests.place("Gibeah", "gibeah_466"), FuzzyNameFallbackTests.place("Gibeah", "gibeah_467")]
            if "(p:Place) WHERE p.slug IN $slugs" in cypher:
                return [{"slug": "gibeah_466", "mentions": 41, "first": "Josh.18.28"},
                        {"slug": "gibeah_467", "mentions": 2, "first": "Josh.15.57"}]
            return []
        with patch.object(server, "run_query", side_effect=fake_run_query):
            places = self.client.get("/api/search", params={"q": "Gibeah"}).json()["results"]["Place"]
        self.assertEqual([(p["first"], p["mentions"]) for p in places], [("Josh.18.28", 41), ("Josh.15.57", 2)])

    def test_a_line_of_scripture_puts_verses_first(self):
        god = self.person("God", "god_1324", 4000, exact=False)
        fake, _ = self.fake_db([god], {"all": [self.verse("Ps.23.1", "The LORD is my shepherd; I shall not want.")]})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "the Lord is my shepherd"}).json()
        self.assertEqual(payload["lead"], "verses")

    def test_a_name_of_several_words_still_leads(self):
        event = {"type": "Event", "label": "Death of Moses", "id": "Death of Moses", "description": None,
                 "extra": "-1451", "mentions": 13, "exact": True, "rank": 1.0}
        fake, _ = self.fake_db([event], {"all": [self.verse("Deut.34.5")]})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "death of Moses"}).json()
        self.assertEqual(payload["lead"], "names")

    def test_lead_rule(self):
        mary = {"label": "Mary", "also": "Magdalene"}
        self.assertEqual(server.search_lead(["mary", "magdalene"], [mary], "all"), "names")   # the other name counts
        self.assertEqual(server.search_lead(["jesus", "wept"], [{"label": "Jesus Christ"}], "all"), "verses")
        self.assertEqual(server.search_lead(["moses"], [], "all"), "names")                   # one word: as before
        self.assertEqual(server.search_lead(["the", "lord"], [], "all"), "names")             # one real word
        self.assertEqual(server.search_lead(["faith", "hopes"], [], "any"), "names")          # no verse has both

    def test_a_long_verse_is_not_cut(self):
        text = "word " * 80
        fake, _ = self.fake_db([], {"all": [self.verse("Esth.8.9", text)]})
        with patch.object(server, "run_query", side_effect=fake):
            payload = self.client.get("/api/search", params={"q": "word"}).json()
        self.assertEqual(payload["results"]["Verse"][0]["description"], text)

    def test_more_verses_of_the_same_search(self):
        verses = [self.verse(f"Ps.{i}.1") for i in range(1, 91)]
        fake, calls = self.fake_db([self.person("Love", "love_1")], {"all": verses})
        with patch.object(server, "run_query", side_effect=fake):
            first = self.client.get("/api/search", params={"q": "love"}).json()
            more = self.client.get("/api/search", params={"q": "love", "verse_offset": 20}).json()

        self.assertEqual(len(first["results"]["Verse"]), 20)
        self.assertEqual(list(more["results"]), ["Verse"])                      # verses only, no names again
        self.assertEqual(more["results"]["Verse"][0]["id"], "Ps.21.1")
        self.assertEqual(len(more["results"]["Verse"]), first["verse_more"])
        self.assertEqual(more["true_verse_count"], 90)

    def test_names_found_only_by_close_spelling_are_marked(self):
        def fake_run_query(cypher, params=None):
            if "entity_name_ft" in cypher:
                return [FuzzyNameFallbackTests.place("Gibeah", "gibeah_466")] if "~" in params["q"] else []
            return []
        with patch.object(server, "run_query", side_effect=fake_run_query):
            payload = self.client.get("/api/search", params={"q": "glbeah"}).json()
        self.assertEqual(payload["name_match"], "fuzzy")
        self.assertEqual(payload["suggest"], "Gibeah")

    def test_did_you_mean(self):
        names = [{"label": "Shear-jashub"}, {"label": "Eliezer (Abraham's Steward)"}, {"label": "Shepherd"}]
        self.assertEqual(server.did_you_mean(["shepard"], names), "Shepherd")
        self.assertIsNone(server.did_you_mean(["shepard"], names[:2]))            # nothing close enough
        self.assertIsNone(server.did_you_mean(["shepherd"], [{"label": "Shepherd"}]))  # the word itself
        self.assertIsNone(server.did_you_mean(["good", "shepard"], names))       # one word only
        pharaohs = [{"label": "Pharosh", "mentions": 6}, {"label": "Pharaoh", "mentions": 230}]
        self.assertEqual(server.did_you_mean(["pharoah"], pharaohs), "Pharaoh")   # swapped letters; the better known


class FuzzyNameFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(server.app)

    def run_search(self, q, strict_rows, fuzzy_rows):
        name_queries = []

        def fake_run_query(cypher, params=None):
            params = params or {}
            if "entity_name_ft" in cypher:
                name_queries.append(params["q"])
                return fuzzy_rows if "~" in params["q"] else strict_rows
            if "verse_text_ft" in cypher or "WHERE p.slug IN $slugs" in cypher:
                return []
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            payload = self.client.get("/api/search", params={"q": q}).json()
        return payload, name_queries

    @staticmethod
    def place(label, slug):
        return {"type": "Place", "label": label, "id": slug, "description": None, "extra": None,
                "mentions": 5, "exact": False, "rank": 1.0}

    def test_correct_spelling_skips_fuzzy(self):
        strict = [self.place(f"P{i}", f"p_{i}") for i in range(3)]
        payload, queries = self.run_search("Jesus", strict, [self.place("Jebus", "jebus_629")])
        self.assertEqual(len(queries), 1)
        self.assertNotIn("Jebus", [p["label"] for p in payload["results"]["Place"]])

    def test_real_word_skips_fuzzy_names(self):
        """'shepherd' is in 74 verses, so no one should be matched as 'Hepher'."""
        name_queries = []
        verse = {"label": "John.10.11", "id": "John.10.11", "description": "I am the good shepherd", "refs": 57, "rank": 1.0}

        def fake_run_query(cypher, params=None):
            params = params or {}
            if "entity_name_ft" in cypher:
                name_queries.append(params["q"])
                return [self.place("Hepher", "hepher_561")] if "~" in params["q"] else []
            if "count(node) AS total" in cypher:
                return [{"total": 74}]
            if "verse_text_ft" in cypher:
                return [verse]
            if "WHERE p.slug IN $slugs" in cypher:
                return []
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            payload = self.client.get("/api/search", params={"q": "shepherd"}).json()

        self.assertEqual(len(name_queries), 1)
        self.assertNotIn("Place", payload["results"])
        self.assertEqual(payload["true_verse_count"], 74)

    def test_misspelling_uses_fuzzy(self):
        payload, queries = self.run_search("glbeah", [], [self.place("Gibeah", "gibeah_466")])
        self.assertEqual(len(queries), 2)
        self.assertIn("~", queries[1])
        self.assertEqual(payload["results"]["Place"][0]["id"], "gibeah_466")


class PersonIdentityTests(unittest.TestCase):
    """Same-named people: 'Jesus' must open Jesus Christ, and every query must use one slug."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(server.app)

    def test_person_resolves_one_slug_and_lists_namesakes(self):
        calls = []

        def fake_run_query(cypher, params=None):
            params = params or {}
            calls.append((cypher, params))
            if "RETURN n.slug AS slug" in cypher:
                return [{"slug": "jesus_905"}]
            if "RETURN p.name AS name, p.title AS title, p.slug AS slug,\n               p.description" in cypher:
                return [{"name": "Jesus", "title": "Jesus Christ", "slug": "jesus_905", "description": "",
                         "gender": "Male", "personId": 905, "alsoCalled": None, "status": None}]
            if "COUNT { (p)<-[:MENTIONS]-() } AS verses" in cypher:
                return [{"name": "Jesus", "title": "Jesus Christ", "slug": "jesus_905", "personId": 905, "description": "", "verses": 1831},
                        {"name": "Jesus", "title": "Jesus", "slug": "jesus_904", "personId": 904, "description": "", "verses": 1}]
            if "RETURN count(v) AS total" in cypher:
                return [{"total": 1831}]
            return []

        with patch.object(server, "run_query", side_effect=fake_run_query):
            payload = self.client.get("/api/entity/person/Jesus").json()

        self.assertEqual(payload["person"]["title"], "Jesus Christ")
        self.assertEqual(payload["total_verses"], 1831)
        self.assertEqual([p["slug"] for p in payload["disambiguation"]], ["jesus_905", "jesus_904"])
        resolver = [p for c, p in calls if "RETURN n.slug AS slug" in c]
        self.assertEqual(resolver, [{"key": "Jesus"}])
        # Every other person query is pinned to the resolved slug, never to the shared name.
        for cypher, params in calls:
            if "MATCH (p:Person {slug: $slug})" in cypher or "(p:Person {slug: $slug})" in cypher:
                self.assertEqual(params.get("slug"), "jesus_905")
            self.assertNotIn("OR p.name = $name", cypher)

    def test_person_relationship_cards_query_by_slug(self):
        """Regression: the per-relationship query is an f-string; its {slug: $slug} must be escaped."""
        calls = []

        def fake_run_query(cypher, params=None):
            params = params or {}
            calls.append((cypher, params))
            if "RETURN n.slug AS slug" in cypher:
                return [{"slug": "adam_78"}]
            if "p.description AS description,\n               p.gender" in cypher:
                return [{"name": "Adam", "title": "Adam", "slug": "adam_78", "description": "", "gender": "Male",
                         "personId": 78, "alsoCalled": None, "status": None}]
            if "RETURN type(r) AS relationship" in cypher:
                return [{"relationship": "PARTNER_OF", "node_type": "Person", "count": 1}]
            if "-[r:PARTNER_OF]->(connected)" in cypher:
                return [{"connected": {"name": "Eve", "slug": "eve_1231"}}]
            return []

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.get("/api/entity/person/adam_78")

        self.assertEqual(response.status_code, 200)
        card = response.json()["relationships"]["PARTNER_OF"]
        self.assertEqual(card["data"], [{"name": "Eve", "slug": "eve_1231"}])
        rel_query = [c for c, p in calls if "-[r:PARTNER_OF]->" in c][0]
        self.assertIn("MATCH (p:Person {slug: $slug})-[r:PARTNER_OF]->(connected)", rel_query)

    def test_unknown_person_returns_error(self):
        with patch.object(server, "run_query", return_value=[]):
            payload = self.client.get("/api/entity/person/Nobody").json()
        self.assertIn("not found", payload["error"])


if __name__ == "__main__":
    unittest.main()
