"""Offline reference verifier for authenticated review records.

This is not a network service or an autonomous runner. All message text is
untrusted data; the verifier does not execute it or grant any authority.
"""
import hashlib
import hmac
import json
import re
import sqlite3
import time

FIELDS = {"id", "sender", "receiver", "kind", "issued_at", "expires_at",
          "reply_to", "artifact_sha256", "text"}
IDENT = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")
TTL = 300

class Rejected(ValueError):
    pass

def canonical(message):
    return json.dumps(message, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")

def signature(message, key):
    return hmac.new(key, canonical(message), hashlib.sha256).hexdigest()

class ReviewGate:
    def __init__(self, db_path, keys, allowed_pairs, limit=20, clock=time.time):
        if (not keys or any(type(k) is not bytes or len(k) < 32 for k in keys.values())
                or len(set(keys.values())) != len(keys)):
            raise ValueError("Distinct per-identity keys of at least 32 bytes required")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Invalid limit")
        self.keys = dict(keys)
        self.pairs = frozenset(allowed_pairs)
        self.limit, self.clock = limit, clock
        self.db = sqlite3.connect(db_path, timeout=5)
        self.db.execute("CREATE TABLE IF NOT EXISTS gate_records (id TEXT PRIMARY KEY, sender TEXT, receiver TEXT, kind TEXT, artifact TEXT, accepted INTEGER, reply_to TEXT, digest TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS gate_control (id INTEGER PRIMARY KEY CHECK(id=1), paused INTEGER NOT NULL)")
        self.db.execute("INSERT OR IGNORE INTO gate_control VALUES (1,1)")
        self.db.commit()

    def set_paused(self, paused):
        """Local operator method; do not expose via an agent-facing API."""
        if type(paused) is not bool:
            raise ValueError("Boolean required")
        with self.db:
            self.db.execute("UPDATE gate_control SET paused=? WHERE id=1", (int(paused),))

    def accept(self, msg, mac):
        if type(msg) is not dict or set(msg) != FIELDS:
            raise Rejected("Invalid envelope")
        for name in ("id", "sender", "receiver"):
            if type(msg[name]) is not str or not IDENT.fullmatch(msg[name]):
                raise Rejected("Invalid identity or message ID")
        sender, receiver = msg["sender"], msg["receiver"]
        if sender == receiver or sender not in self.keys or receiver not in self.keys:
            raise Rejected("Unknown identity or self-review")
        if (sender, receiver) not in self.pairs:
            raise Rejected("Route not authorized")
        if type(msg["kind"]) is not str or msg["kind"] not in ("review_request", "review_result"):
            raise Rejected("Only review messages permitted")
        if type(msg["text"]) is not str or not 1 <= len(msg["text"]) <= 4000:
            raise Rejected("Invalid text length")
        if type(msg["artifact_sha256"]) is not str or not DIGEST.fullmatch(msg["artifact_sha256"]):
            raise Rejected("Artifact digest required")
        reply = msg["reply_to"]
        if type(reply) is not str or (reply and not IDENT.fullmatch(reply)):
            raise Rejected("Invalid reply reference")
        now = int(self.clock())
        issued, expires = msg["issued_at"], msg["expires_at"]
        if (type(issued) is not int or type(expires) is not int
                or not issued <= now < expires or not 1 <= expires-issued <= TTL):
            raise Rejected("Expired or invalid lifetime")
        if type(mac) is not str or not DIGEST.fullmatch(mac):
            raise Rejected("Invalid signature")
        try:
            encoded = canonical(msg)
        except (ValueError, UnicodeError, TypeError) as exc:
            raise Rejected("Invalid encoding") from exc
        if len(encoded) > 20000:
            raise Rejected("Envelope too large")
        if not hmac.compare_digest(hmac.new(self.keys[sender], encoded, hashlib.sha256).hexdigest(), mac):
            raise Rejected("Invalid signature")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("SELECT paused FROM gate_control WHERE id=1").fetchone()[0]:
                raise Rejected("Operator paused")
            if self.db.execute("SELECT 1 FROM gate_records WHERE id=?", (msg["id"],)).fetchone():
                raise Rejected("Replay")
            count = self.db.execute("SELECT COUNT(*) FROM gate_records WHERE sender=? AND accepted>?", (sender, now-60)).fetchone()[0]
            if count >= self.limit:
                raise Rejected("Rate limit")
            if msg["kind"] == "review_request":
                if reply:
                    raise Rejected("Request cannot be a reply")
            else:
                orig = self.db.execute("SELECT sender,receiver,kind,artifact FROM gate_records WHERE id=?", (reply,)).fetchone()
                if orig != (receiver, sender, "review_request", msg["artifact_sha256"]):
                    raise Rejected("Review must match the independent request and artifact")
                if self.db.execute("SELECT 1 FROM gate_records WHERE kind='review_result' AND reply_to=?", (reply,)).fetchone():
                    raise Rejected("Review already recorded")
            digest = hashlib.sha256(encoded).hexdigest()
            self.db.execute("INSERT INTO gate_records VALUES (?,?,?,?,?,?,?,?)",
                            (msg["id"], sender, receiver, msg["kind"], msg["artifact_sha256"], now, reply, digest))
        return {"status": "recorded_not_verified", "message_id": msg["id"], "digest": digest}

    def close(self):
        self.db.close()
