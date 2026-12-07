"""
"Send feedback": a reader's email, a message and up to three pictures, sent to Martin by email.

Asked for by Martin (2026-12-04) so that readers can report a problem with a screenshot.

Nothing about the recipient is in the code or the page, which are public: the address and the
mail account come from the environment, like the database password.

    FEEDBACK_TO      where feedback is sent (Martin's own address)
    SMTP_HOST        for Gmail smtp.gmail.com; for Resend smtp.resend.com
    SMTP_PORT        587 (STARTTLS) unless set
    SMTP_USER        the account that sends (a Gmail address; "resend" for Resend)
    SMTP_PASSWORD    a Gmail app password, or the service's key
    FEEDBACK_FROM    the sender shown; SMTP_USER unless set

When these are missing the endpoint says that feedback is not set up, rather than failing.

The page sends JSON, pictures as base64, so no new package is needed to read a form.
Everything a stranger can send is checked here: sizes, the number of pictures, that each
picture really is a PNG, JPEG, GIF or WebP (by its first bytes, not its name), and how often
one address may send. Nothing is stored: the message is sent and forgotten.
"""

from __future__ import annotations

import base64
import binascii
import os
import re
import smtplib
import time
from collections import defaultdict, deque
from email.message import EmailMessage
from typing import Any

MAX_MESSAGE = 5000            # characters
MAX_PICTURES = 3
MAX_PICTURE_BYTES = 3_000_000  # each, after decoding
MAX_PER_HOUR = 5              # from one address: a public form with uploads draws robots
EMAIL_RE = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")

# The first bytes of each kind of picture accepted, and the type to send it as.
SIGNATURES = [(b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpeg"), (b"GIF87a", "gif"), (b"GIF89a", "gif")]

_recent: dict[str, deque[float]] = defaultdict(deque)


class FeedbackError(ValueError):
    """Something the sender can fix; the message is shown to them as it is."""


def picture_kind(data: bytes) -> str | None:
    for head, kind in SIGNATURES:
        if data.startswith(head):
            return kind
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def check(body: dict[str, Any]) -> dict[str, Any]:
    """The fields of a feedback, checked and cleaned. Raises FeedbackError."""
    if body.get("website"):
        # a field hidden from people: only a robot fills it in
        raise FeedbackError("Your message could not be sent.")
    email = str(body.get("email") or "").strip()
    message = str(body.get("message") or "").strip()
    if not EMAIL_RE.match(email) or len(email) > 200:
        raise FeedbackError("Enter your email address, so that we can reply.")
    if not message:
        raise FeedbackError("Write a few words about what you saw.")
    if len(message) > MAX_MESSAGE:
        raise FeedbackError(f"Keep the message under {MAX_MESSAGE:,} characters.")
    pictures = body.get("pictures") or []
    if not isinstance(pictures, list):
        raise FeedbackError("The pictures could not be read.")
    if len(pictures) > MAX_PICTURES:
        raise FeedbackError(f"Attach at most {MAX_PICTURES} pictures.")
    cleaned = []
    for i, picture in enumerate(pictures, 1):
        if not isinstance(picture, dict):
            raise FeedbackError("The pictures could not be read.")
        raw = str(picture.get("data") or "")
        raw = raw.split(",", 1)[1] if raw.startswith("data:") else raw
        if len(raw) > MAX_PICTURE_BYTES * 4 // 3 + 8:
            raise FeedbackError(f"Picture {i} is too large: at most {MAX_PICTURE_BYTES // 1_000_000} MB each.")
        try:
            data = base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError):
            raise FeedbackError(f"Picture {i} could not be read.") from None
        if len(data) > MAX_PICTURE_BYTES:
            raise FeedbackError(f"Picture {i} is too large: at most {MAX_PICTURE_BYTES // 1_000_000} MB each.")
        kind = picture_kind(data)
        if kind is None:
            raise FeedbackError(f"Picture {i} is not a PNG, JPEG, GIF or WebP image.")
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(picture.get("name") or f"picture-{i}"))[:60]
        cleaned.append({"name": name if "." in name else f"{name}.{kind}", "kind": kind, "data": data})
    page = str(body.get("page") or "")[:300]
    return {"email": email, "message": message, "pictures": cleaned, "page": page}


def allowed(sender: str, now: float | None = None) -> bool:
    """At most MAX_PER_HOUR from one address in an hour. Kept in memory: a restart forgets it."""
    now = time.time() if now is None else now
    seen = _recent[sender]
    while seen and now - seen[0] > 3600:
        seen.popleft()
    if len(seen) >= MAX_PER_HOUR:
        return False
    seen.append(now)
    return True


def settings(env: dict[str, str] | None = None) -> dict[str, Any] | None:
    """The mail settings, or None when feedback is not set up."""
    env = os.environ if env is None else env
    need = ("FEEDBACK_TO", "SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD")
    if not all(env.get(k) for k in need):
        return None
    return {"to": env["FEEDBACK_TO"], "host": env["SMTP_HOST"], "port": int(env.get("SMTP_PORT") or 587),
            "user": env["SMTP_USER"], "password": env["SMTP_PASSWORD"],
            "sender": env.get("FEEDBACK_FROM") or env["SMTP_USER"]}


def build_email(fb: dict[str, Any], conf: dict[str, Any]) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = "VerseNet feedback: " + re.sub(r"\s+", " ", fb["message"])[:60]
    msg["From"] = conf["sender"]
    msg["To"] = conf["to"]
    msg["Reply-To"] = fb["email"]
    msg.set_content(f"From: {fb['email']}\nPage: {fb['page'] or '(not given)'}\n\n{fb['message']}\n")
    for p in fb["pictures"]:
        msg.add_attachment(p["data"], maintype="image", subtype=p["kind"], filename=p["name"])
    return msg


def send(fb: dict[str, Any], conf: dict[str, Any], smtp=smtplib.SMTP) -> None:
    """Send by SMTP with STARTTLS. `smtp` is replaced in the tests."""
    with smtp(conf["host"], conf["port"], timeout=20) as server:
        server.starttls()
        server.login(conf["user"], conf["password"])
        server.send_message(build_email(fb, conf))
