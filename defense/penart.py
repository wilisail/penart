"""Persistent defensive evidence review with a scoped human approval gate."""

import hashlib
import hmac
import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4


IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")
EVENT_FIELDS = {
    "role_grant": ("identity_audit", {"approval"}),
    "record_read": ("application_audit", {"outcome", "grant_id", "resource"}),
    "exercise_observation": ("exercise_report", {"producer", "check"}),
}
COMMON_FIELDS = {"id", "case", "tenant", "asset", "subject", "at", "kind", "source"}
REVIEW_ACTIONS = {
    "reported": "review_observation",
    "unresolved": "review_audit_coverage",
    "exposure": "review_role_approval",
    "observed_access": "review_role_approval",
}
REVIEW_CHECKS = {
    "review_role_approval": (
        "Compare the grant with the recorded approval and intended role.",
        "Review the least-privilege correction and confirm legitimate grants still work.",
        "Record the verification result with a test or audit reference.",
    ),
    "review_observation": (
        "Review the exercise observation and request corroborating audit evidence.",
    ),
    "review_audit_coverage": (
        "Check which audit records exist for the account, asset, and time window.",
    ),
}
SCHEMA = """
CREATE TABLE workspace (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    tenant TEXT NOT NULL,
    asset TEXT NOT NULL,
    reviewer_digest TEXT NOT NULL
);
CREATE TABLE cases (id TEXT PRIMARY KEY, subject TEXT NOT NULL);
CREATE TABLE events (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id),
    body TEXT NOT NULL
);
CREATE INDEX events_case ON events(case_id);
CREATE TABLE proposals (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id),
    evidence_digest TEXT NOT NULL, body TEXT NOT NULL
);
CREATE TABLE grants (
    id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL REFERENCES proposals(id),
    issued_at TEXT NOT NULL, expires_at TEXT NOT NULL,
    revoked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE releases (
    proposal_id TEXT PRIMARY KEY REFERENCES proposals(id),
    grant_id TEXT NOT NULL UNIQUE REFERENCES grants(id),
    body TEXT NOT NULL
);
CREATE TABLE verifications (
    id INTEGER PRIMARY KEY, proposal_id TEXT NOT NULL REFERENCES releases(proposal_id),
    body TEXT NOT NULL
);
CREATE TABLE audit (
    id INTEGER PRIMARY KEY, at TEXT NOT NULL, action TEXT NOT NULL,
    ref TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL
);
"""


def identifier(value, field):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError(f"Invalid {field} identifier.")
    return value


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Event time must be an ISO 8601 string.")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Event time must include a timezone.")
    return parsed.astimezone(UTC)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def normalize(event):
    if not isinstance(event, dict):
        raise ValueError("An event must be a JSON object.")
    kind = identifier(event.get("kind"), "event kind")
    if kind not in EVENT_FIELDS:
        raise ValueError("Unsupported event kind.")
    source, extra_fields = EVENT_FIELDS[kind]
    if set(event) != COMMON_FIELDS | extra_fields or event["source"] != source:
        raise ValueError("Event fields or source do not match the normalized format.")
    normalized = {
        name: identifier(value, name)
        for name, value in event.items() if name != "at"
    }
    normalized["at"] = timestamp(event["at"]).isoformat(timespec="microseconds")
    if kind == "role_grant" and event["approval"] not in {"approved", "unapproved", "unknown"}:
        raise ValueError("Unknown role-grant approval status.")
    if kind == "record_read" and event["outcome"] not in {"success", "denied"}:
        raise ValueError("Unknown record-read outcome.")
    return normalized


def parse_prediction(value):
    if not isinstance(value, dict) or set(value) != {"assessment", "action", "evidence_ids"}:
        raise ValueError("A prediction may contain only assessment, action and evidence IDs.")
    assessment = identifier(value["assessment"], "assessment")
    action = identifier(value["action"], "action")
    ids = value["evidence_ids"]
    if not isinstance(ids, list) or not ids:
        raise ValueError("An assessment requires evidence IDs.")
    evidence_ids = [identifier(item, "evidence") for item in ids]
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ValueError("Evidence IDs must be unique.")
    return {"assessment": assessment, "action": action, "evidence_ids": sorted(evidence_ids)}


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw",
                         uri=True, isolation_level=None, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(path, *, tenant, asset, reviewer_key):
    scope = identifier(tenant, "tenant"), identifier(asset, "asset")
    if not isinstance(reviewer_key, bytes) or len(reviewer_key) != 32:
        raise ValueError("Use a trusted 32-byte random reviewer key.")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    try:
        with closing(connect(path)) as db:
            db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
            db.execute("INSERT INTO workspace VALUES (1, ?, ?, ?)",
                       (*scope, hashlib.sha256(reviewer_key).hexdigest()))
            db.commit()
    except Exception:
        Path(path).unlink()
        raise


class PenArt:
    def __init__(self, path, clock=lambda: datetime.now(UTC)):
        self.db = connect(path)
        self.clock = clock
        try:
            self.workspace = self.db.execute("SELECT * FROM workspace WHERE id = 1").fetchone()
            if self.workspace is None:
                raise ValueError("The workspace has not been initialized.")
        except Exception:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    @contextmanager
    def write(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def log(self, action, ref, decision, reason):
        self.db.execute(
            "INSERT INTO audit(at, action, ref, decision, reason) VALUES (?, ?, ?, ?, ?)",
            (self.clock().isoformat(), action, ref, decision, reason),
        )
        return {"decision": decision, "reason": reason}

    def ingest(self, events):
        if not isinstance(events, list) or not events:
            raise ValueError("Supply a nonempty list of normalized events.")
        events = [normalize(event) for event in events]
        added = 0
        with self.write():
            for event in events:
                if any(event[field] != self.workspace[field] for field in ("tenant", "asset")):
                    raise ValueError("Event is outside the workspace asset scope.")
                body = canonical(event)
                old = self.db.execute("SELECT body FROM events WHERE id = ?", (event["id"],)).fetchone()
                if old:
                    if old["body"] != body:
                        raise ValueError("Event ID already belongs to different evidence.")
                    continue
                self.db.execute("INSERT OR IGNORE INTO cases VALUES (?, ?)",
                                (event["case"], event["subject"]))
                subject = self.db.execute("SELECT subject FROM cases WHERE id = ?",
                                          (event["case"],)).fetchone()["subject"]
                if subject != event["subject"]:
                    raise ValueError("Every event in a case must refer to its registered subject.")
                self.db.execute("INSERT INTO events VALUES (?, ?, ?)", (event["id"], event["case"], body))
                added += 1
            self.log("ingest", self.workspace["asset"], "accepted", f"{added} new records")
        return {"new_events": added, "duplicates": len(events) - added}

    def case(self, case_id):
        identifier(case_id, "case")
        rows = self.db.execute("SELECT body FROM events WHERE case_id = ? ORDER BY id",
                               (case_id,)).fetchall()
        if not rows:
            raise ValueError("Unknown case.")
        events = [json.loads(row["body"]) for row in rows]
        grants = {event["id"]: event for event in events
                  if event["kind"] == "role_grant" and event["approval"] == "unapproved"}
        corroborating = set()
        for event in events:
            if event["kind"] == "record_read" and event["outcome"] == "success":
                linked_grant = grants.get(event["grant_id"])
                if linked_grant and linked_grant["at"] <= event["at"]:
                    corroborating.update((event["id"], linked_grant["id"]))
        if corroborating:
            assessment, evidence = "observed_access", sorted(corroborating)
        elif grants:
            assessment, evidence = "exposure", sorted(grants)
        else:
            assessment = "reported" if all(
                event["kind"] == "exercise_observation" for event in events
            ) else "unresolved"
            evidence = [event["id"] for event in events]
        return {
            "case": case_id, "tenant": self.workspace["tenant"], "asset": self.workspace["asset"],
            "subject": events[0]["subject"], "evidence_digest": digest(events),
            "assessment": assessment, "action": REVIEW_ACTIONS[assessment],
            "evidence_ids": evidence, "events": events,
        }

    def propose(self, case_id, prediction, model):
        model = identifier(model, "model")
        prediction = parse_prediction(prediction)
        with self.write():
            case = self.case(case_id)
            if prediction != {field: case[field] for field in prediction}:
                return self.log("propose", case_id, "denied", "assessment or evidence disagrees with the case")
            proposal = {
                "proposal": uuid4().hex, "model": model, **prediction,
                **{field: case[field] for field in ("case", "tenant", "asset", "evidence_digest")},
            }
            self.db.execute("INSERT INTO proposals VALUES (?, ?, ?, ?)",
                            (proposal["proposal"], case_id, proposal["evidence_digest"], canonical(proposal)))
            self.log("propose", proposal["proposal"], "accepted", "grounded in registered evidence")
            return proposal

    def valid_reviewer(self, key):
        return isinstance(key, bytes) and len(key) == 32 and hmac.compare_digest(
            hashlib.sha256(key).hexdigest(), self.workspace["reviewer_digest"],
        )

    def proposal(self, proposal_id):
        identifier(proposal_id, "proposal")
        row = self.db.execute("SELECT body FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
        return json.loads(row["body"]) if row else None

    def approve(self, proposal_id, key, ttl):
        identifier(proposal_id, "proposal")
        if not isinstance(ttl, timedelta) or ttl <= timedelta(0):
            raise ValueError("The grant lifetime must be positive.")
        with self.write():
            if not self.valid_reviewer(key):
                return self.log("approve", proposal_id, "denied", "reviewer authentication failed")
            proposal = self.proposal(proposal_id)
            if proposal is None:
                return self.log("approve", proposal_id, "denied", "proposal is unknown")
            if self.case(proposal["case"])["evidence_digest"] != proposal["evidence_digest"]:
                return self.log("approve", proposal_id, "denied", "case evidence has changed")
            if self.released(proposal_id) is not None:
                return self.log("approve", proposal_id, "denied", "proposal was already released")
            now = self.clock()
            grant_id, expires = uuid4().hex, (now + ttl).isoformat()
            self.db.execute(
                "INSERT INTO grants(id, proposal_id, issued_at, expires_at) VALUES (?, ?, ?, ?)",
                (grant_id, proposal_id, now.isoformat(), expires),
            )
            self.log("approve", grant_id, "accepted", "reviewer approved this proposal")
            return {"grant": grant_id, "proposal": proposal_id, "expires_at": expires}

    def revoke(self, grant_id, key):
        identifier(grant_id, "grant")
        with self.write():
            if not self.valid_reviewer(key):
                return self.log("revoke", grant_id, "denied", "reviewer authentication failed")
            row = self.db.execute("UPDATE grants SET revoked = 1 WHERE id = ?", (grant_id,))
            if not row.rowcount:
                return self.log("revoke", grant_id, "denied", "grant is unknown")
            return self.log("revoke", grant_id, "accepted", "grant revoked")

    def release(self, proposal_id, grant_id=None):
        """Release a review packet locally. This method has no remediation executor."""
        identifier(proposal_id, "proposal")
        if grant_id is not None:
            identifier(grant_id, "grant")
        with self.write():
            proposal = self.proposal(proposal_id)
            if proposal is None:
                return self.log("release", proposal_id, "denied", "proposal is unknown")
            grant = self.db.execute(
                "SELECT * FROM grants WHERE id = ? AND proposal_id = ?", (grant_id, proposal_id),
            ).fetchone()
            if grant is None or grant["revoked"]:
                return self.log("release", proposal_id, "denied", "matching reviewer grant is absent or revoked")
            if self.released(proposal_id) is not None:
                return self.log("release", proposal_id, "denied", "proposal was already released")
            if self.case(proposal["case"])["evidence_digest"] != proposal["evidence_digest"]:
                return self.log("release", proposal_id, "denied", "case evidence has changed")
            now = self.clock()
            if not timestamp(grant["issued_at"]) <= now < timestamp(grant["expires_at"]):
                return self.log("release", proposal_id, "denied", "reviewer grant is outside its validity window")
            packet = {
                **proposal, "grant": grant_id, "released_at": now.isoformat(),
                "effect": "review_packet", "review_checks": list(REVIEW_CHECKS[proposal["action"]]),
            }
            self.db.execute("INSERT INTO releases VALUES (?, ?, ?)",
                            (proposal_id, grant_id, canonical(packet)))
            self.log("release", proposal_id, "accepted", "review packet recorded")
            return packet

    def released(self, proposal_id):
        identifier(proposal_id, "proposal")
        row = self.db.execute("SELECT body FROM releases WHERE proposal_id = ?", (proposal_id,)).fetchone()
        return json.loads(row["body"]) if row else None

    def verify(self, proposal_id, result, evidence_ref, key):
        identifier(proposal_id, "proposal")
        identifier(evidence_ref, "verification evidence")
        if result not in {"verified", "needs_work", "inconclusive"}:
            raise ValueError("Unknown verification result.")
        with self.write():
            if not self.valid_reviewer(key):
                return self.log("verify", proposal_id, "denied", "reviewer authentication failed")
            if self.released(proposal_id) is None:
                return self.log("verify", proposal_id, "denied", "review packet has not been released")
            record = {"proposal": proposal_id, "result": result, "evidence_ref": evidence_ref,
                      "at": self.clock().isoformat()}
            self.db.execute("INSERT INTO verifications(proposal_id, body) VALUES (?, ?)",
                            (proposal_id, canonical(record)))
            self.log("verify", proposal_id, "accepted", "reviewer recorded a verification result")
            return record

    def verifications(self, proposal_id):
        rows = self.db.execute("SELECT body FROM verifications WHERE proposal_id = ? ORDER BY id",
                               (proposal_id,)).fetchall()
        return [json.loads(row["body"]) for row in rows]

    def audit(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM audit ORDER BY id")]


def evaluate(store, expected, predictions):
    """Score structured model output against independently labeled cases, with no writes."""
    if not isinstance(expected, dict) or not expected or not isinstance(predictions, dict):
        raise ValueError("Supply expected and candidate JSON objects keyed by case ID.")
    results = {}
    for case_id, label in sorted(expected.items()):
        label = parse_prediction(label)
        case = store.case(case_id)
        if label != {field: case[field] for field in label}:
            raise ValueError(f"Evidence classification disagrees with the fixture for {case_id}.")
        if case_id not in predictions:
            results[case_id] = {"pass": False, "errors": ["missing prediction"]}
            continue
        try:
            candidate = parse_prediction(predictions[case_id])
        except ValueError as exc:
            results[case_id] = {"pass": False, "errors": [str(exc)]}
            continue
        errors = [f"incorrect {field}" for field in label if label[field] != candidate[field]]
        results[case_id] = {"pass": not errors, "errors": errors}
    for case_id in sorted(predictions.keys() - expected.keys()):
        results[case_id] = {"pass": False, "errors": ["unexpected case"]}
    return {"passed": sum(result["pass"] for result in results.values()),
            "total": len(results), "cases": results}

