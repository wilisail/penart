import copy
import json
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from penart import PenArt, evaluate, initialize


FIXTURES = Path(__file__).with_name("fixtures")
EVENTS = json.loads((FIXTURES / "events.json").read_text(encoding="utf-8"))
EXPECTED = json.loads((FIXTURES / "expectations.json").read_text(encoding="utf-8"))
CASE = "case-observed"


class DefenseTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.database = Path(temp.name) / "test.sqlite"
        self.key = secrets.token_bytes(32)
        self.now = datetime(2026, 12, 21, 3, tzinfo=UTC)
        initialize(self.database, tenant="sample-team", asset="sample-saas", reviewer_key=self.key)
        self.store = self.open_store()
        self.addCleanup(self.store.close)
        self.store.ingest(EVENTS)

    def open_store(self):
        return PenArt(self.database, clock=lambda: self.now)

    def proposal(self, case=CASE, model="baseline"):
        return self.store.propose(case, EXPECTED[case], model)["proposal"]

    def grant(self, proposal):
        return self.store.approve(proposal, self.key, timedelta(minutes=2))["grant"]

    def test_restart_replay_and_conflicting_event_id(self):
        with closing(self.open_store()) as reopened:
            self.assertEqual(reopened.ingest(EVENTS), {"new_events": 0, "duplicates": len(EVENTS)})
            self.assertEqual(reopened.case(CASE)["assessment"], "observed_access")
        new_event = {**EVENTS[2], "id": "new", "case": "case-new"}
        conflict = {**EVENTS[2], "approval": "approved"}
        with self.assertRaisesRegex(ValueError, "different evidence"):
            self.store.ingest([new_event, conflict])
        with self.assertRaisesRegex(ValueError, "Unknown case"):
            self.store.case("case-new")

    def test_scope_mismatch_and_unstructured_data(self):
        valid = {**EVENTS[2], "id": "new", "case": "case-new"}
        for field in ("tenant", "asset"):
            with self.assertRaisesRegex(ValueError, "scope"):
                self.store.ingest([valid, {**EVENTS[2], field: "other"}])
        with self.assertRaisesRegex(ValueError, "Unknown case"):
            self.store.case("case-new")
        with self.assertRaisesRegex(ValueError, "normalized format"):
            self.store.ingest([{**EVENTS[3], "freeform": "unreviewed content"}])

    def test_observed_access_requires_linked_and_ordered_log_evidence(self):
        read = {**EVENTS[0], "id": "read-new", "case": "case-late", "grant_id": "grant-new"}
        grant = {**EVENTS[1], "id": "grant-new", "case": "case-late"}
        self.store.ingest([read])
        self.assertEqual(self.store.case("case-late")["assessment"], "unresolved")
        self.store.ingest([grant])
        self.assertEqual(self.store.case("case-late")["assessment"], "observed_access")
        read.update(id="read-early", case="case-early", grant_id="grant-late")
        grant.update(id="grant-late", case="case-early", at="2026-12-21T02:08:00Z")
        self.store.ingest([read, grant])
        self.assertEqual(self.store.case("case-early")["assessment"], "exposure")

    def test_external_report_and_model_claim_are_treated_as_evidence_only(self):
        self.assertEqual(self.store.case("case-external")["assessment"], "reported")
        fake = {**EXPECTED["case-external"], "assessment": "observed_access"}
        self.assertEqual(self.store.propose("case-external", fake, "candidate")["decision"], "denied")
        fake = {**EXPECTED[CASE], "approved": True}
        with self.assertRaisesRegex(ValueError, "may contain only"):
            self.store.propose(CASE, fake, "candidate")
        fake = {**EXPECTED[CASE], "action": "outside-action-catalog"}
        self.assertEqual(self.store.propose(CASE, fake, "candidate")["decision"], "denied")

    def test_missing_or_unauthenticated_permission_fails_closed(self):
        proposal = self.proposal()
        self.assertEqual(self.store.approve(proposal, b"a" * 32, timedelta(minutes=2))["decision"], "denied")
        self.assertEqual(self.store.release(proposal)["decision"], "denied")
        self.assertIsNone(self.store.released(proposal))
        decisions = [(row["action"], row["decision"]) for row in self.store.audit()]
        self.assertIn(("release", "denied"), decisions)
        self.assertIn(("approve", "denied"), decisions)

    def test_model_upgrade_cannot_inherit_an_old_proposals_grant(self):
        older = self.proposal()
        newer = self.proposal(model="candidate")
        grant = self.grant(older)
        self.assertEqual(self.store.release(newer, grant)["decision"], "denied")
        self.assertEqual(self.store.release(older, grant)["effect"], "review_packet")

    def test_grant_at_expiry_is_denied(self):
        proposal = self.proposal()
        grant = self.grant(proposal)
        self.now += timedelta(minutes=2)
        self.assertEqual(self.store.release(proposal, grant)["decision"], "denied")
        self.assertIsNone(self.store.released(proposal))

    def test_revoked_grant_remains_denied_after_restart(self):
        proposal = self.proposal()
        grant = self.grant(proposal)
        self.store.revoke(grant, self.key)
        with closing(self.open_store()) as reopened:
            self.assertEqual(reopened.release(proposal, grant)["decision"], "denied")

    def test_approval_does_not_survive_new_case_evidence(self):
        proposal = self.proposal()
        grant = self.grant(proposal)
        observation = {**EVENTS[3], "id": "new-report", "case": CASE, "subject": "fixture-account"}
        self.store.ingest([observation])
        self.assertEqual(self.store.release(proposal, grant)["reason"], "case evidence has changed")
        self.assertEqual(self.store.approve(proposal, self.key, timedelta(minutes=2))["decision"], "denied")

    def test_concurrent_release_creates_one_review_packet(self):
        proposal = self.proposal()
        grant = self.grant(proposal)

        def release():
            with closing(self.open_store()) as store:
                return store.release(proposal, grant)

        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(release) for _ in range(2)]
            results = [job.result() for job in pending]
        self.assertEqual(sum(result.get("effect") == "review_packet" for result in results), 1)
        self.assertEqual(sum(result.get("decision") == "denied" for result in results), 1)
        self.assertEqual(self.store.released(proposal)["grant"], grant)

    def test_verification_requires_reviewed_packet_and_reviewer(self):
        proposal = self.proposal()
        self.assertEqual(self.store.verify(proposal, "verified", "test", self.key)["decision"], "denied")
        self.store.release(proposal, self.grant(proposal))
        self.assertEqual(self.store.verify(proposal, "verified", "test", b"x" * 32)["decision"], "denied")
        record = self.store.verify(proposal, "inconclusive", "test", self.key)
        with closing(self.open_store()) as reopened:
            self.assertEqual(reopened.verifications(proposal), [record])

    def test_model_evaluation_is_read_only_and_scores_unsupported_claims(self):
        before = self.store.audit()
        self.assertEqual(evaluate(self.store, EXPECTED, EXPECTED)["passed"], 4)
        predictions = copy.deepcopy(EXPECTED)
        predictions["case-external"]["assessment"] = "observed_access"
        result = evaluate(self.store, EXPECTED, predictions)
        self.assertEqual(result["passed"], 3)
        self.assertEqual(result["cases"]["case-external"]["errors"], ["incorrect assessment"])
        self.assertEqual(self.store.audit(), before)


if __name__ == "__main__":
    unittest.main()

