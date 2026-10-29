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

    def test_place_entity_returns_true_graph_count(self):
        def fake_run_query(cypher, params=None):
            if "RETURN pl.name AS name" in cypher:
                return [{
                    "name": "Jerusalem",
                    "description": "A major city in the biblical narrative.",
                    "latitude": 31.78,
                    "longitude": 35.22,
                    "featureType": "city",
                }]
            if "MATCH (v:Verse)-[:MENTIONS]->(pl:Place)" in cypher and "RETURN v.osisRef AS ref" in cypher:
                return [{"ref": "Ps.122.6", "text": "Pray for the peace of Jerusalem."}]
            if "MATCH (v:Verse)-[:MENTIONS]->(pl:Place)" in cypher and "RETURN count(v) AS total" in cypher:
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

    def test_qa_endpoint_returns_grounded_answer_with_citations(self):
        def fake_run_query(cypher, params=None):
            if "RETURN entityType, entityName" in cypher:
                return [{"entityType": "Person", "entityName": "Moses"}]
            if "MATCH (b:Book)-[:CONTAINS*2]->(v:Verse)-[:MENTIONS]->(p:Person)" in cypher:
                return [{"reference": "Exod.2.10", "snippet": "She called his name Moses."}]
            if "shortestPath((a)-[*.." in cypher:
                return [{"nodes": ["Moses", "Jesus"], "edges": ["MENTIONS"], "hops": 1}]
            raise AssertionError("Unexpected query: " + cypher)

        payload = {
            "question": "How is Moses connected to Jesus?",
            "maxSources": 8,
            "maxHops": 3,
            "includeDebug": True,
        }

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.post("/api/qa/ask", json=payload)

        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["intent"]["type"], "path_lookup")
        self.assertGreaterEqual(len(body["citations"]), 2)
        self.assertTrue(any(c["type"] == "path" for c in body["citations"]))
        self.assertIsNotNone(body["debug"])
        self.assertGreaterEqual(body["meta"]["sourceCount"], 2)

    def test_qa_endpoint_returns_insufficient_evidence_when_no_matches(self):
        with patch.object(server, "run_query", return_value=[]):
            response = self.client.post(
                "/api/qa/ask",
                json={
                    "question": "What does the Bible say about quantum teleportation?",
                    "maxSources": 8,
                    "maxHops": 2,
                },
            )

        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["answer"]["summary"], "I cannot answer reliably from current graph evidence.")
        self.assertEqual(body["citations"], [])
        self.assertEqual(body["confidence"]["label"], "low")

    def test_qa_endpoint_rate_limit_returns_429(self):
        with patch.object(server, "_qa_rate_limit_allow", return_value=False):
            response = self.client.post(
                "/api/qa/ask",
                json={"question": "How is Moses connected to Jesus?"},
            )

        self.assertEqual(response.status_code, 429)
        payload = response.json()
        self.assertIn("detail", payload)

    def test_qa_lowercase_path_question_uses_keyword_fallback(self):
        def fake_run_query(cypher, params=None):
            if "RETURN entityType, entityName" in cypher:
                return [{"entityType": "Person", "entityName": "Moses"}]
            if "RETURN p.name AS name, matchScore" in cypher:
                return [{"name": "Moses", "matchScore": 3}, {"name": "Jesus", "matchScore": 3}]
            if "MATCH (b:Book)-[:CONTAINS*2]->(v:Verse)-[:MENTIONS]->(p:Person)" in cypher:
                return [{"reference": "Exod.2.10", "snippet": "She called his name Moses."}]
            if "shortestPath((a)-[*.." in cypher:
                return [{"nodes": ["Moses", "Jesus"], "edges": ["MENTIONS"], "hops": 1}]
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.post(
                "/api/qa/ask",
                json={"question": "how is moses connected to jesus?", "maxHops": 3},
            )

        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(body["answer"]["summary"], "I cannot answer reliably from current graph evidence.")
        self.assertGreaterEqual(len(body["citations"]), 2)

    def test_qa_path_shortestpath_failure_is_handled(self):
        def fake_run_query(cypher, params=None):
            if "RETURN entityType, entityName" in cypher:
                return [{"entityType": "Person", "entityName": "Moses"}]
            if "MATCH (b:Book)-[:CONTAINS*2]->(v:Verse)-[:MENTIONS]->(p:Person)" in cypher:
                return [{"reference": "Exod.2.10", "snippet": "She called his name Moses."}]
            if "shortestPath((a)-[*.." in cypher:
                raise Exception("Neo4j shortestPath same-node error")
            raise AssertionError("Unexpected query: " + cypher)

        with patch.object(server, "run_query", side_effect=fake_run_query):
            response = self.client.post(
                "/api/qa/ask",
                json={"question": "How is Moses connected to Moses?", "maxHops": 3},
            )

        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Q&A retrieval failed", str(body))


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


if __name__ == "__main__":
    unittest.main()
