"""Offline command-line interface for PenArt's defensive review prototype."""

import argparse
import json
import secrets
import sqlite3
import sys
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from penart import PenArt, evaluate, initialize


FIXTURES = Path(__file__).with_name("fixtures")


def unique_keys(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Repeated JSON field: {name}")
        result[name] = value
    return result


def read_json(path):
    limit = 1_048_576
    with Path(path).open("rb") as handle:
        contents = handle.read(limit + 1)
    if len(contents) > limit:
        raise ValueError("The normalized evidence or prediction file exceeds 1 MiB.")
    return json.loads(contents, object_pairs_hook=unique_keys)


def read_key(path):
    with Path(path).open("rb") as handle:
        return handle.read(33)


def demo():
    key = secrets.token_bytes(32)
    events = read_json(FIXTURES / "events.json")
    expected = read_json(FIXTURES / "expectations.json")
    case_id = "case-observed"
    with TemporaryDirectory(prefix="penart-defense-") as work:
        database = Path(work) / "evidence.sqlite"
        initialize(database, tenant="sample-team", asset="sample-saas", reviewer_key=key)
        with closing(PenArt(database)) as store:
            first = store.ingest(events)
            duplicate = store.ingest(events)
            result = evaluate(store, expected, expected)
            mismatched = {**expected, "case-external": {**expected["case-external"],
                                                        "assessment": "observed_access"}}
            rejected = evaluate(store, expected, mismatched)
            proposal = store.propose(case_id, expected[case_id], "baseline")
            denied = store.release(proposal["proposal"])
        with closing(PenArt(database)) as store:
            resumed = store.case(case_id)
            approval = store.approve(proposal["proposal"], key, timedelta(minutes=10))
            packet = store.release(proposal["proposal"], approval["grant"])
            replay = store.release(proposal["proposal"], approval["grant"])
            verification = store.verify(proposal["proposal"], "inconclusive", "fixture-review", key)
            return {
                "initial_ingest": first, "duplicate_ingest": duplicate,
                "permission_missing": denied, "resumed_assessment": resumed["assessment"],
                "approved_effect": packet["effect"], "release_replay": replay,
                "verification": verification["result"],
                "baseline_evaluation": result, "unsupported_claim_evaluation": rejected,
                "audit_records": len(store.audit()),
            }


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, help="Path to a trusted local SQLite workspace")
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("demo")
    setup = commands.add_parser("init")
    setup.add_argument("tenant")
    setup.add_argument("asset")
    setup.add_argument("--reviewer-key", type=Path, required=True)
    ingest = commands.add_parser("ingest")
    ingest.add_argument("file", type=Path)
    inspect = commands.add_parser("case")
    inspect.add_argument("case_id")
    propose = commands.add_parser("propose")
    propose.add_argument("case_id")
    propose.add_argument("file", type=Path)
    propose.add_argument("--model", required=True)
    approve = commands.add_parser("approve")
    approve.add_argument("proposal_id")
    approve.add_argument("--reviewer-key", type=Path, required=True)
    approve.add_argument("--minutes", type=int, default=10)
    revoke = commands.add_parser("revoke")
    revoke.add_argument("grant_id")
    revoke.add_argument("--reviewer-key", type=Path, required=True)
    release = commands.add_parser("release")
    release.add_argument("proposal_id")
    release.add_argument("--grant")
    packet = commands.add_parser("packet")
    packet.add_argument("proposal_id")
    verify = commands.add_parser("verify")
    verify.add_argument("proposal_id")
    verify.add_argument("result", choices=("verified", "needs_work", "inconclusive"))
    verify.add_argument("evidence_ref")
    verify.add_argument("--reviewer-key", type=Path, required=True)
    score = commands.add_parser("evaluate")
    score.add_argument("expected", type=Path)
    score.add_argument("candidate", type=Path)
    commands.add_parser("audit")
    args = p.parse_args()
    if args.command != "demo" and args.db is None:
        p.error("--db is required for workspace commands")
    return args


def run(args):
    if args.command == "demo":
        return demo()
    if args.command == "init":
        initialize(args.db, tenant=args.tenant, asset=args.asset, reviewer_key=read_key(args.reviewer_key))
        return {"initialized": str(args.db), "tenant": args.tenant, "asset": args.asset}
    with closing(PenArt(args.db)) as store:
        match args.command:
            case "ingest":
                return store.ingest(read_json(args.file))
            case "case":
                return store.case(args.case_id)
            case "propose":
                return store.propose(args.case_id, read_json(args.file), args.model)
            case "approve":
                return store.approve(args.proposal_id, read_key(args.reviewer_key),
                                     timedelta(minutes=args.minutes))
            case "revoke":
                return store.revoke(args.grant_id, read_key(args.reviewer_key))
            case "release":
                return store.release(args.proposal_id, args.grant)
            case "packet":
                packet = store.released(args.proposal_id)
                if packet is None:
                    raise ValueError("No review packet has been released for this proposal.")
                return {**packet, "verifications": store.verifications(args.proposal_id)}
            case "verify":
                return store.verify(args.proposal_id, args.result, args.evidence_ref, read_key(args.reviewer_key))
            case "evaluate":
                return evaluate(store, read_json(args.expected), read_json(args.candidate))
            case "audit":
                return store.audit()


def main():
    args = arguments()
    try:
        result = run(args)
    except (OSError, ValueError, OverflowError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.command == "evaluate" and result["passed"] != result["total"]:
        return 1
    return 2 if isinstance(result, dict) and result.get("decision") == "denied" else 0


if __name__ == "__main__":
    raise SystemExit(main())

