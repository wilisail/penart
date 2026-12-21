# PenArt upstream review for ARTEX v0.7.2

Reviewed on 21 December 2026 (WIB) using PenArt's imported code baseline `5355bee4418c7ea0824ed9c52cd80cf66b9b00f0`. ARTEX `v0.7.2` is the next review candidate. Revisit the development branch when an upstream tag includes its changes.

| Upstream snapshot | Delta from PenArt | Changes relevant to PenArt |
| --- | --- | --- |
| `v0.7.2` at `1418228f` | 46 commits and 78 files | Fixes the local-build isolation self-test, keeps linked traffic context in finding reports, improves Skills page handling of load failures, and adds one PostgreSQL migration for LLM profile options. [Pinned comparison](https://github.com/BaaRai/ARTEX/compare/5355bee4418c7ea0824ed9c52cd80cf66b9b00f0...1418228fc374b9df6bcb2fa1dded695571bf7ceb) |
| Development `main` at `521e0121` | 206 commits and 731 files, with 160 commits after `v0.7.2` | Adds runtime Linux worker filesystem restrictions, tighter operator scope approval, Windows Docker Desktop compatibility, faster database queries, and six more migrations. Unset traffic settings default to recording request and response bodies. Saved settings retain their values. [Pinned comparison](https://github.com/BaaRai/ARTEX/compare/5355bee4418c7ea0824ed9c52cd80cf66b9b00f0...521e0121694664128d6d6bde0832a51fe9b12a84) |

## Lineage from Autumn-27

Autumn-27's last verifiable public ARTEX release was `v0.3.15` on 7 October 2026, at `e6ec56999175509551a1e43a3ee3b053d0941bd9`. The original GitHub repository now returns 404. The FBI recorded that the author made it unavailable on 8 October after reports of misuse. [Original commit record](https://github.com/BaaRai/ARTEX/commit/e6ec56999175509551a1e43a3ee3b053d0941bd9) · [FBI advisory](https://www.ic3.gov/CSA/2026/261113.pdf)

BaaRai describes its repository as a community continuation. Its history includes `d1196853dc9567977cb36eed8f7912b6e27f2c9f`, a commit with the **same Git tree** as the last original snapshot. The file contents match exactly even though the commit IDs differ. From that baseline, BaaRai's `v0.7.2` adds 2,477 commits and differs at 1,837 file paths. PenArt's imported code already contains the first 2,431 of those commits. [Pinned comparison](https://github.com/BaaRai/ARTEX/compare/d1196853dc9567977cb36eed8f7912b6e27f2c9f...1418228fc374b9df6bcb2fa1dded695571bf7ceb)

| Area | Autumn-27 v0.3.15 | BaaRai v0.7.2 |
| --- | --- | --- |
| Deployment | Go backend, Next.js interface, and PostgreSQL | Per-task Docker sandboxing, a Kubernetes sandbox backend, and a Helm chart. [Sandbox release](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.1) · [v0.7.2 release](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.2) |
| Approval and account controls | Approval records and global and task-level interception | Scope fixed at operator approval, stricter outbound restrictions, and a users and sessions foundation. [Sandbox release](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.1) · [v0.7.2 release](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.2) |
| Evidence | Traffic records and approval details | Findings linked to supporting traffic, verification status and counterevidence, and offline verification for evidence exports. [Evidence release](https://github.com/BaaRai/ARTEX/releases/tag/v0.6.0) · [v0.7.2 release](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.2) |
| Operations | Original web console and notifications | Expanded report and settings interfaces, more UI languages, and Slack and Microsoft Teams notifications. [v0.7.2 release](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.2) |

The table compares the source snapshots and release notes. Runtime behavior remains pending verification.

## Defensive capabilities to verify

| Capability | Review check |
| --- | --- |
| Evidence and reports | Review a saved synthetic finding. Check that the report preserves its evidence link and that the linked record supports the claim. Mark unsupported claims as unconfirmed. |
| Scope and isolation | Review sample approval and denial records against the operator's written scope. Confirm which decision came from the operator and flag any out-of-scope approval. Review the candidate's isolation defaults. |
| Traffic privacy | Review capture defaults for fresh installs and existing installs with unset settings. Record where request and response bodies can be retained and who can access them. Use dummy data for the review. |
| Setup and stored data | Record the supported host environment, migration count, and any changes to local key storage or import and export behavior that affect PenArt. |

## Manual skill check

Before reading the tool's report, review a saved synthetic case and record the affected asset, the scope decision, one evidence-backed conclusion, and the remediation or escalation. Compare your answer with the evidence and the saved report. Repeat on a comparable case at the next review and record any missed scope decisions, unsupported claims, and corrections needed.

For each refresh, record the two commit IDs, the changed defensive capability, the evidence reviewed, and the decision. The commit and file comparisons for this entry are verified. Runtime and manual exercise results are pending.

[ARTEX release notes](https://github.com/BaaRai/ARTEX/releases/tag/v0.7.2) · [Traffic capture default change](https://github.com/BaaRai/ARTEX/pull/1673) · [Operator scope change](https://github.com/BaaRai/ARTEX/pull/1696)
