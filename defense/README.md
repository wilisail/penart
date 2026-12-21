# PenArt purple-team defense architecture

PenArt turns reviewed exercise evidence and first-party audit events into a defensive case. Each case links observations to an assessment, a proposed remediation, the owner’s decision, and a verification result. The asset owner authorizes any external exercise through their own process and records its scope and time window. After review, the operator can import a sanitized observation with ARTEX as its producer through PenArt’s scoped evidence intake.

## Defensive workflow

```mermaid
flowchart TD
    E["Reviewed exercise evidence"] --> I["Scoped evidence intake"]
    L["Identity and app audit events"] --> I
    I --> C["Persistent case and evidence"]
    C --> M["Rules and model proposal"]
    M --> G["Backend authorization gate"]
    O["Authenticated reviewer"] --> G
    G -->|Approved| R["Remediation review packet"]
    G -->|Denied| A["Decision audit"]
    R --> V["Reviewer verification"]
    V --> C
```

1. Register the tenant, asset, evidence sources, and exercise owner. Validate the evidence against that scope and deduplicate it by event ID. Keep the event timestamp and source alongside the normalized record.
2. Assess the case using the observed events. An exercise observation is reported evidence. An unapproved grant establishes exposure. A successful read linked by its audit record to that earlier grant establishes observed access in the fixture. Gaps in the evidence stay visible for review.
3. Let the model propose an assessment and one approved review action with evidence IDs. The backend independently checks those claims. The model can ask the operator for a decision when permission is missing.
4. Require the reviewer to authenticate before creating a grant. Check that grant again at the effect boundary. Upon approval, persist a review packet with the case, source event IDs, and the recommended review checks.
5. Record the verification outcome and its evidence reference after the reviewer checks the remediation. The operator can turn a reviewed case into a regression fixture for the next model version.

PenArt treats the producer label as a source claim. Reviewers corroborate observations against trusted audit records and keep attribution to a person as a separate evidence question. Production ingestion requires authenticated sources and retention of the available provenance.

## Authorization enforced by PenArt

| Request | Backend decision |
| --- | --- |
| Evidence for another tenant or asset | Reject the import transaction. |
| Model output with extra approval fields, unsupported claims, or an unknown action | Reject the output or deny the proposal and leave it unreleased. |
| Approval request | Require the reviewer credential and current evidence. Issue a grant bound to the exact immutable proposal, which contains the tenant, asset, action, model label, and evidence snapshot digest. |
| Release request | Check that the grant matches the proposal, is current and unrevoked, and still matches the case evidence. Commit release and audit together in one database transaction. |
| No valid grant | Record a denial. Return the reason so the operator can decide whether to issue a grant. |
| Duplicate release, changed evidence, or another model’s proposal | Deny reuse. A new proposal requires its own review and grant. |
| Verification result | Require the reviewer credential and an existing review packet, then store the outcome and evidence reference. |

An authenticated reviewer grants permission, and the backend enforces it. For a hosted deployment, authenticate the operator using the app’s identity provider, bind the requester and reviewer identities into each grant, require the connector's own minimum permissions, and put the model behind a typed proposal API. Keep reviewer credentials and privileged database access in a service outside the model's tool scope. Send decisions to an independently managed audit sink when investigation records must survive an app compromise. [OWASP guidance on excessive agency](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) · [NIST Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)

## Stack

| Layer | Runnable reference | Hosted product design |
| --- | --- | --- |
| Interface | Local Python CLI for case, packet, and audit review | Existing SaaS dashboard or chat through authenticated APIs |
| Evidence intake | Bounded JSON files with normalized IDs and explicit source types | Authenticated, read-only connectors for identity and app audit events plus reviewer-imported exercise observations |
| Persistence | SQLite workspace, cases, immutable-by-API events, proposals, grants, release records, verifications, and audit | PostgreSQL with tenant-scoped queries, evidence references, a durable job queue, and protected audit retention |
| Triage | Deterministic assessment and evidence checks, plus offline evaluation of structured model outputs | Background worker that reacts to new records or scheduled checks. Call the model for case interpretation and a proposed review action |
| Remediation | Authorize release of a local review packet and record human verification | Review a ticket, configuration correction, or draft patch in the owner’s change process. Verify the change against the original finding |
| Model revisions | Fixed synthetic cases, independent expected labels, and case-level scores | Store model and prompt versions, replay held-out cases, compare grounding and policy regressions, and approve model rollout separately from any action grant |

PenArt carries over ARTEX’s asset and evidence relationships as a design pattern. The defensive case replaces the original exploration goal with a question grounded in the organization’s own records. Evidence remains attached from assessment through verification. [ARTEX graph architecture](https://github.com/BaaRai/ARTEX#dual-graph-architecture-exploration-graph--asset-graph) · [NIST incident response guidance](https://csrc.nist.gov/pubs/sp/800/61/r3/final)

## Run the local reference

Use Python 3.11 or newer. The reference uses the standard library and runs offline with synthetic data.

```sh
python3 defense/cli.py demo
python3 -m unittest discover -s defense -v
```

The demo imports five fixture events and then replays them, evaluates two candidate output sets, opens a case, and attempts a release without approval. It reopens the database, applies an explicit test grant, records one review packet, denies a repeated release, and records a reviewer’s inconclusive verification. The model outputs in this demo are fixture data.

### Use a persistent local workspace

Run the following commands with a writable local directory and a reviewer key file in a location controlled by the operator. The key must contain exactly 32 random bytes. Keep it outside the repo and any model-accessible process. The SQLite database stores its fingerprint.

| CLI command | Purpose |
| --- | --- |
| `init TENANT ASSET --reviewer-key FILE` | Create a workspace for one tenant and registered asset. |
| `ingest FILE` | Import normalized evidence using the shape in `fixtures/events.json`. |
| `case CASE_ID` | Read the assessment, supporting event IDs, and normalized underlying records. |
| `propose CASE_ID FILE --model MODEL_ID` | Submit a single structured model prediction that matches the case evidence. |
| `approve PROPOSAL_ID --reviewer-key FILE --minutes 10` | Issue a time-limited grant as the authenticated reviewer. |
| `revoke GRANT_ID --reviewer-key FILE` | Revoke a grant. |
| `release PROPOSAL_ID --grant GRANT_ID` | Persist a local review packet after rechecking the grant and evidence. |
| `verify PROPOSAL_ID RESULT EVIDENCE_REF --reviewer-key FILE` | Append a human review outcome. Results are `verified`, `needs_work`, and `inconclusive`. |
| `packet PROPOSAL_ID` and `audit` | Read the saved packet, verification record, and authorization decisions. |
| `evaluate EXPECTED_JSON CANDIDATE_JSON` | Compare a candidate model’s outputs with reviewed labels. The evaluator is read-only. |

For these commands, pass the workspace path before the command using `python3 defense/cli.py --db PATH COMMAND`. Model evaluation files use the case-keyed shape in `fixtures/expectations.json`. Each individual prediction contains only `assessment`, `action`, and `evidence_ids`.

The SQLite file and CLI share a **trusted local operator boundary**. Keep both under OS access controls. Direct database access is privileged. This reference implements a local review-packet effect and records the later human verification. Hosted connectors, continuous scheduling, and production change execution are outside the reference runtime.

## Improve the model while retaining operator skill

Have the analyst write a manual assessment before opening the model’s suggestion on selected exercises. Compare the asset, observed action, evidence gaps, and proposed remediation. Preserve reviewer labels and the model version for future replay.

The four starting fixtures cover exposure, observed access, an external report, and incomplete audit context. Keep those labels independent of model output. Add realistic fixtures from reviewed cases, including late events and incomplete logs. Compare candidate models on case classification, exact evidence links, and appropriate review actions. Treat the backend denial tests as rollout gates. A new model can change the suggested assessment. Each proposal still needs its own permission.

The local reference verifies defensive workflow behavior. The tests cover restart and duplicate handling, cross-scope rejection, unsupported model claims, absent and expired permission, revocation after restart, changed evidence, repeat or concurrent release, and authorization to record verification.

