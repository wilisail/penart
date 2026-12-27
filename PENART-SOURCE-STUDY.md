# CyberStrikeAI source study for PenArt

Source: https://github.com/Sycun/CyberStrikeAI

Pinned upstream `main`: `a6c4f5f074f6c809538c75337db54c6b986f1533`. Original tree: `6f717c117943019220f9adedb16848be03536cc9`.
Captured and checked against upstream on 27 December 2026 (Asia/Jakarta).
Original license: Apache-2.0; the original license file and attribution remain in `upstream/`.

The CyberStrikeAI source is Sycun's public continuation. This archive does not claim to be a fresh copy of the unavailable original author's repository.

## What this branch preserves

The full source snapshot is copied into `upstream/`, with the instruction metadata below
moved into `quarantine/`. Every source blob and file mode is preserved. The original tree,
including the original metadata paths, and all commits reachable from the pinned head
are retained in `UPSTREAM-HISTORY.bundle`. This branch's own Git log records the import
and review; upstream ancestry is in the bundle. It is a standalone archive branch inside
PenArt, rather than a separate repository in GitHub's fork network.

Root source workflows stay under `upstream/.github/` and are not active workflows of this
archive branch. No upstream framework code, installer, container, or test was executed
for the import or review. External package registries, container images, Git LFS payloads,
release assets, issues, and every upstream branch/tag are not included by implication.

## Prompt injection review and quarantine

The user-requested independent static review is recorded in `PROMPT-INJECTION-AUDIT.md`.
It found no confirmed reviewer-targeting injection in the inspected text. This is a bounded
static finding, not a guarantee that source execution or future agent use is safe.

The following source instruction files were moved and renamed so common agent discovery
does not load them as instructions. Their contents were not edited.

| Original source path | Inert study path |
| --- | --- |
| `mcp-servers/pent_claude_agent/.claude/skills/find-skills/SKILL.md` | `quarantine/mcp-servers/pent_claude_agent/claude-source/skills/find-skills/SKILL.md.source.txt` |

Framework runtime prompts, generic skills, and labelled adversarial examples remain source
data for study. The trusted root `AGENTS.md` defines the review boundary. The manifest
records the exact source pin, history checksum, license hash, and reverse path mappings.

## Persistent defense study targets

Durable sessions, batch queues, scheduling, task resume, and evidence receipts.

Use the defensive implementation on `feature/penart-defense` as the baseline. This archive
does not implement a persistent defense service. For each proposed improvement, record
the observed source behavior, the defensive coverage gap, the evidence source, and a
regression check before changing PenArt's capabilities.

| Defensive requirement | Evidence to add before claiming coverage |
| --- | --- |
| Continuous visibility | Collect identity, application, host, and network events with outage and intake-gap alerts; measure unattended coverage. |
| Durable state | Preserve jobs, cursors, evidence, retries, and cancellation across restarts; test recovery and duplicate handling. |
| Authorization | Enforce target scope, action limits, expiry, and revocation outside model text; reject attempted scope expansion from retrieved content. |
| Safe response | Separate detection from privileged remediation, retain decision receipts, and verify rollback and patch effectiveness. |
| Capability preservation | Compare detection recall, false positives, response latency, and permission-denial behavior against the previous baseline. |

The runtime may need continuous monitoring even when a framework is idle or scheduled.
Source-level persistence and scheduling features alone do not establish observed attack
timing or human-downtime targeting; those claims require incident evidence.
