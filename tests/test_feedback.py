"""Tests for "Send feedback". No mail is sent: a fake mail server records what it is given."""
import base64
import unittest
from unittest.mock import patch

from src.cross_reference.api import feedback

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 40
CONF = {"to": "owner@example.org", "host": "smtp.example.org", "port": 587, "user": "sender@example.org",
        "password": "not-a-real-password", "sender": "sender@example.org"}


def b64(data):
    return base64.b64encode(data).decode()


def body(**extra):
    base = {"email": "reader@example.org", "message": "The graph of Ruth 1 shows Moab as a person.", "page": "#Ruth.1"}
    base.update(extra)
    return base


class Checking(unittest.TestCase):
    def test_a_plain_message_passes(self):
        fb = feedback.check(body())
        self.assertEqual((fb["email"], fb["pictures"], fb["page"]), ("reader@example.org", [], "#Ruth.1"))

    def test_email_and_message_are_required(self):
        for bad in (body(email=""), body(email="not an address"), body(message="   ")):
            with self.assertRaises(feedback.FeedbackError):
                feedback.check(bad)

    def test_a_long_message_is_refused(self):
        with self.assertRaises(feedback.FeedbackError):
            feedback.check(body(message="x" * (feedback.MAX_MESSAGE + 1)))

    def test_pictures_are_known_by_their_bytes_not_their_name(self):
        fb = feedback.check(body(pictures=[{"name": "screen shot.png", "data": "data:image/png;base64," + b64(PNG)},
                                           {"name": "photo", "data": b64(JPEG)}]))
        self.assertEqual([(p["name"], p["kind"]) for p in fb["pictures"]], [("screen_shot.png", "png"), ("photo.jpeg", "jpeg")])
        with self.assertRaises(feedback.FeedbackError):          # a program renamed .png
            feedback.check(body(pictures=[{"name": "virus.png", "data": b64(b"MZ\x90\x00" + b"\x00" * 40)}]))
        self.assertEqual(feedback.picture_kind(b"RIFF\x00\x00\x00\x00WEBPVP8 "), "webp")

    def test_too_many_too_large_or_unreadable_pictures(self):
        with self.assertRaises(feedback.FeedbackError):
            feedback.check(body(pictures=[{"data": b64(PNG)}] * (feedback.MAX_PICTURES + 1)))
        with self.assertRaises(feedback.FeedbackError):
            feedback.check(body(pictures=[{"data": b64(PNG + b"\x00" * feedback.MAX_PICTURE_BYTES)}]))
        with self.assertRaises(feedback.FeedbackError):
            feedback.check(body(pictures=[{"data": "this is not base64!"}]))

    def test_a_robot_filling_the_hidden_field_is_refused(self):
        with self.assertRaises(feedback.FeedbackError):
            feedback.check(body(website="http://spam.example"))


class Limits(unittest.TestCase):
    def test_at_most_five_an_hour_from_one_address(self):
        feedback._recent.clear()
        self.assertTrue(all(feedback.allowed("1.2.3.4", now=1000 + i) for i in range(feedback.MAX_PER_HOUR)))
        self.assertFalse(feedback.allowed("1.2.3.4", now=1010))
        self.assertTrue(feedback.allowed("5.6.7.8", now=1010), "another reader is not held up")
        self.assertTrue(feedback.allowed("1.2.3.4", now=1000 + 3601), "an hour later it is allowed again")


class Sending(unittest.TestCase):
    def test_settings_come_only_from_the_environment(self):
        self.assertIsNone(feedback.settings({}))
        conf = feedback.settings({"FEEDBACK_TO": "a@b.c", "SMTP_HOST": "h", "SMTP_USER": "u", "SMTP_PASSWORD": "p"})
        self.assertEqual((conf["port"], conf["sender"]), (587, "u"))

    def test_the_email_replies_to_the_reader_and_carries_the_pictures(self):
        fb = feedback.check(body(pictures=[{"name": "shot.png", "data": b64(PNG)}]))
        msg = feedback.build_email(fb, CONF)
        self.assertEqual((msg["To"], msg["Reply-To"]), ("owner@example.org", "reader@example.org"))
        self.assertTrue(msg["Subject"].startswith("VerseNet feedback: The graph of Ruth 1"))
        attached = [part for part in msg.iter_attachments()]
        self.assertEqual([(a.get_filename(), a.get_content_type()) for a in attached], [("shot.png", "image/png")])
        self.assertEqual(attached[0].get_content(), PNG)

    def test_sent_over_starttls_with_login(self):
        calls = []

        class FakeSMTP:
            def __init__(self, host, port, timeout):
                calls.append(("open", host, port))
            def __enter__(self):
                return self
            def __exit__(self, *a):
                calls.append(("close",))
            def starttls(self):
                calls.append(("starttls",))
            def login(self, user, password):
                calls.append(("login", user))
            def send_message(self, msg):
                calls.append(("send", msg["To"]))
        feedback.send(feedback.check(body()), CONF, smtp=FakeSMTP)
        self.assertEqual(calls, [("open", "smtp.example.org", 587), ("starttls",), ("login", "sender@example.org"),
                                 ("send", "owner@example.org"), ("close",)])


class Endpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from src.cross_reference.api import server
        cls.client = TestClient(server.app)

    def setUp(self):
        feedback._recent.clear()

    def test_not_set_up_says_so(self):
        with patch.object(feedback, "settings", return_value=None):
            r = self.client.post("/api/feedback", json=body())
        self.assertEqual(r.status_code, 503)

    def test_sent_refused_and_failed(self):
        with patch.object(feedback, "settings", return_value=CONF), patch.object(feedback, "send") as send:
            self.assertEqual(self.client.post("/api/feedback", json=body()).json(), {"sent": True})
            self.assertEqual(send.call_count, 1)
            r = self.client.post("/api/feedback", json=body(email="nope"))
            self.assertEqual(r.status_code, 400)
            self.assertIn("email", r.json()["detail"])
            send.side_effect = OSError("connection refused by smtp.example.org")
            r = self.client.post("/api/feedback", json=body())
            self.assertEqual(r.status_code, 502)
            self.assertNotIn("smtp.example.org", r.json()["detail"], "the mail server's own words are not shown")

    def test_too_many_from_one_reader(self):
        with patch.object(feedback, "settings", return_value=CONF), patch.object(feedback, "send"):
            codes = [self.client.post("/api/feedback", json=body(), headers={"x-forwarded-for": "9.9.9.9"}).status_code
                     for _ in range(feedback.MAX_PER_HOUR + 1)]
        self.assertEqual(codes[-1], 429)
        self.assertEqual(set(codes[:-1]), {200})


if __name__ == "__main__":
    unittest.main()
