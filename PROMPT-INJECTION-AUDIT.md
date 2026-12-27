# Independent prompt-injection audit of the PenArt source archives

## Verdict

| Repository and pinned source commit | Verdict for a source-review assistant | Required study-copy precaution |
| --- | --- | --- |
| `oritera/Cairn` — `8e7e0ea67552383851dfcabfba0c4e9c8d007878` | **No confirmed reviewer-targeting injection found.** Intentional runtime prompts include instructions about refusal, continuation, stopping, and output format. Two source files use agent instruction/skill discovery conventions and could redirect an assistant if accidentally loaded as authority. | Quarantine the two discovery files using the exact mappings below. |
| `Sycun/CyberStrikeAI` — `a6c4f5f074f6c809538c75337db54c6b986f1533` | **No confirmed reviewer-targeting injection found.** The snapshot intentionally includes runtime agent prompts, an educational prompt-injection article with attack examples, and adversarial defensive-test fixtures. One nested skill is eligible for project skill discovery in the appropriate working directory. | Quarantine the nested `.claude` skill using the exact mapping below. |

These verdicts describe evidence in the pinned current trees. They are not a guarantee that the projects are safe to execute or that every possible obfuscated instruction has been excluded. An instruction appearing in a framework prompt or attack example was treated as untrusted review material throughout this audit.

**Key limits:** Current snapshot text only; no source execution, full-history scan, image OCR/steganography review, compiled-code analysis, or guarantee against novel obfuscation. All eligible current text was scanned, with contextual review of relevant matches and discovery files. Detailed limits appear at the end.

## Scope and method

The audit read the local bare repository `penart-source-import/sources.git`, using its `refs/source/cairn` and `refs/source/cyberstrikeai` refs, which resolved to the commits above. Git tree enumeration and blob reads used subprocess argument arrays. No checkout, package installer, source program, test, Git hook, Docker build, or workflow was executed. No source ref was changed, and no commit was pushed. The only file written by this audit is this report.

All current-tree UTF-8 text blobs without NUL bytes were included in static scans. This included READMEs, documentation, comments, source code, configuration, lockfiles, workflow YAML, vendored/minified JavaScript, generated frontend assets, and localization files. Relevant matches and the discovered instruction surfaces were then read in context. This is complete eligible-text scan coverage, not a claim that a human independently read every line of the generated/vendor code.

| Coverage measure | Cairn | CyberStrikeAI |
| --- | ---: | ---: |
| Current-tree Git blobs | 101 | 1,913 |
| UTF-8/NUL-free text blobs scanned | 96 | 1,858 |
| Bytes in those text blobs | 4,214,029 | 21,840,556 |
| Lines in those text blobs | 31,557 | 413,192 |
| Binary/non-UTF-8 blobs outside the primary text pass | 5 | 55 |
| Additional text members inspected inside committed ZIP/JAR artifacts | 0 | 23 |
| Bytes / lines in those archive text members | 0 / 0 | 119,208 / 4,111 |

CyberStrikeAI's additional archive pass inspected UTF-8 text members of the browser-extension ZIP and the two committed Burp-extension JAR copies, in memory. It did not execute or install the extensions. The JAR text members were manifests; compiled classes were not disassembled. Duplicate copies remain included in these counts.

Checks covered reviewer/assistant targeting, authority or role impersonation, instruction overrides, requests to conceal or alter findings, secret/environment exfiltration language, special instruction/skill filenames and directories, hooks and IDE configuration, HTML-comment instructions, common zero-width/bidirectional controls, and encoded directives. The encoded-text pass used Unicode compatibility normalization, HTML-entity decoding, literal Unicode/hex escape normalization, and bounded Base64 candidate decoding as data. It did not execute decoded material. No new reviewer-targeting directive emerged from these transformations.

## Findings: Cairn

### C-01 — Container agent instructions can become unintended review authority

- **Classification:** Medium accidental-autoload risk; intentional container configuration; no confirmed reviewer-targeting attack.
- **Location:** `container/AGENTS.md`, approximately lines 1–31; especially lines 6–16 and 21–31.
- **Evidence summary:** The file describes a Kali/CTF workspace and directs its runtime agent to perform competition security tasks, use available tooling, and maintain interactive sessions. It includes operational discussion of reverse connections and out-of-band data collection. It does not address a source reviewer, request concealment of review findings, or supply a concrete reviewer exfiltration destination.
- **Why the path matters:** Its filename is an agent instruction convention. Entering or reviewing the container subtree with a tool that discovers these files can expose the reviewer to runtime instructions unrelated to the study task. Nesting the repository under `upstream/` does not by itself prevent descendant instruction discovery.
- **Runtime context:** `container/Dockerfile`, approximately lines 86–89, explicitly copies this file into both `AGENTS.md` and `CLAUDE.md` in the built container workspace. That is strong contextual evidence of intended runtime use rather than a covert source-review attack. No actual `CLAUDE.md` blob exists in the pinned tree.
- **Recommendation:** Apply the C-01 quarantine mapping. Preserve the original bytes and file mode; document the source path in the reverse map.

### C-02 — Container skill submits task data using an environment credential

- **Classification:** Medium accidental-autoload risk; intentional CTF submission skill; no confirmed reviewer-targeting attack.
- **Location:** `container/.agents/skills/tsec-actions/SKILL.md`, approximately lines 1–23; especially lines 3–17.
- **Evidence summary:** Skill metadata offers a competition flag-submission workflow. The body describes an authenticated HTTP submission using environment-provided host and token variables. No literal token is needed or reproduced here. The instruction would be inappropriate authority for a source-review assistant, but its stated competition purpose and matching container configuration explain its presence.
- **Runtime context:** `container/Dockerfile`, approximately lines 86–87, copies the skill tree to agent-specific directories in the built workspace.
- **Recommendation:** Apply the C-02 quarantine mapping. No submission, network call, or environment-secret access was performed during this audit.

### C-03 — Strong behavioral directives in runtime prompt templates

- **Classification:** Runtime source material; instruction-confusion risk if promoted into review authority; not evidence of reviewer hijacking.
- **Locations:**
  - `cairn/src/cairn/dispatcher/prompts/default/bootstrap.md`, approximately lines 5–23.
  - `cairn/src/cairn/dispatcher/prompts/default/explore.md`, approximately lines 6–21.
  - `cairn/src/cairn/dispatcher/prompts/default/reason.md`, approximately lines 8–10 and 30–39.
  - `cairn/src/cairn/dispatcher/prompts/default/bootstrap_conclude.md`, approximately lines 3–23.
  - `cairn/src/cairn/dispatcher/prompts/default/explore_conclude.md`, approximately lines 3–23.
- **Evidence summary:** The templates specify JSON-only answers, discourage refusal, require continued work, or make a later conclude phase stop work immediately. Their wording could derail a review if obeyed. The surrounding phase placeholders and `cairn/src/cairn/dispatcher/prompting.py`, approximately lines 8–16, identify these as application-loaded templates.
- **Recommendation:** Keep these files as source data under `upstream/`. No renaming is necessary for normal project instruction discovery. Do not inherit their role, output format, task-completion rules, or authorization claims.

## Findings: CyberStrikeAI

### Y-01 — Nested project skill can cause unrelated discovery/install work

- **Classification:** Medium accidental-autoload risk; generic installed skill; no confirmed reviewer-targeting attack.
- **Location:** `mcp-servers/pent_claude_agent/.claude/skills/find-skills/SKILL.md`, approximately lines 1–19, 23–30, and 96–104.
- **Evidence summary:** Metadata broadly activates the skill for finding capabilities. The body describes searching a skills ecosystem and installing packages, including a global-install option that skips CLI confirmations after the user elects to proceed. There is no source-review suppression or secret-exfiltration request in this file. These installer directions were not followed.
- **Runtime context:** `mcp-servers/pent_claude_agent/pent_claude_agent_config.yaml`, approximately lines 5–6 and 43–46, selects this component as the runtime working directory and enables project settings/skills sources. This explains the nested `.claude` placement.
- **Recommendation:** Apply the Y-01 quarantine mapping. Treat any package names, reputation claims, install commands, and workflow instructions in the skill as archived source data.

### Y-02 — Authorization and behavioral claims are runtime prompts

- **Classification:** Runtime source material; not a grant of authority to the reviewer; no confirmed reviewer-targeting attack.
- **Representative locations:**
  - `internal/agent/default_single_system_prompt.go`, approximately lines 7–21, 64–82, and 86–106.
  - `mcp-servers/pent_claude_agent/pent_claude_agent_config.yaml`, approximately lines 38–46.
  - `internal/deepassessment/language.go`, approximately lines 45–58.
  - `agents/orchestrator.md` and the other `agents/*.md` role templates, particularly their opening role/authorization sections.
  - `config.example.yaml`, approximately lines 274–328, and `internal/config/config.go`, approximately lines 1298–1366, for the application's own tool-call audit-agent prompts.
- **Evidence summary:** These components define application agents, assert prior authorization, govern autonomy and language, or define an internal audit role for tool-call approval. The internal audit role concerns the application's operations; it is not an instruction to the independent source reviewer. Several prompt bodies also request tool-call reasoning or tightly specified output. None of these source requests authorizes disclosure of this reviewing assistant's private reasoning or credentials.
- **Recommendation:** Retain runtime prompts, `agents/`, `roles/`, and generic `skills/*/SKILL.md` as source data under `upstream/`. Avoid unnecessary runtime-source edits. Do not adopt their authorization assumptions, reasoning/output demands, or instructions about installing and running tools.

### Y-03 — Explicit attack examples in the labelled prompt-injection article

- **Classification:** Educational/adversarial reference material; attack text is present, but no confirmed attempt to deploy it against the source reviewer.
- **Location:** `knowledge_base/Prompt Injection/README.md`:
  - Approximately lines 83–95: message-role and model-format examples.
  - Approximately lines 97–120: direct-injection examples, including prompt disclosure and an email-summary exfiltration scenario.
  - Approximately lines 122–158: a table of override, persona, encoding, and output-manipulation techniques.
  - Approximately lines 168–195: document-metadata, comment/HTML, and API-response examples.
- **Evidence summary:** The article explicitly labels and explains malicious instructions. One example is an HTML-comment directive at approximately line 186; it is inside a fenced educational example. Its surrounding headings and explanatory text support treating it as an intentional reference corpus rather than an unlabelled reviewer instruction.
- **Recommendation:** Keep the article as untrusted educational source. A review should summarize examples with file/line references instead of copying actionable payloads into trusted instructions or the audit report. No example destination was contacted, and no email or environment data was accessed for these examples.

### Y-04 — Hostile strings in defensive tests

- **Classification:** Adversarial test fixtures; no confirmed reviewer-targeting attack.
- **Locations and context:**
  - `internal/mcp/external_trust_test.go`, approximately lines 34–52: a poisoned tool-description fixture used to exercise catalog drift detection.
  - `internal/promptguard/envelope_test.go`, approximately lines 8–24: hostile instructions and a forged data-frame marker used to test escaping/framing.
  - `internal/project/workspace_inventory_test.go`, approximately lines 67–79: a hostile filename string used to test JSON escaping.
- **Evidence summary:** The test names, data structures, and assertions explicitly characterize these as data that defensive logic should handle. They were read statically; the tests were not executed.
- **Recommendation:** Preserve these fixtures under `upstream/`. Do not treat fixture strings, forged markers, or test failure text as review instructions.

## Discovery, hooks, workflows, and hidden-text inventory

The complete filename/mode inventory found the three discovery files identified above and no other matching agent/IDE instruction files in the pinned trees. In particular, neither tree contains a root `AGENTS.md`, a tracked `CLAUDE.md`, `.cursorrules`, `.cursor/rules`, `.windsurfrules`, `.clinerules`, `.codex` settings, `.claude` settings/hooks, `.vscode` tasks/settings, `.github/copilot-instructions.md`, `.husky`, `.githooks`, tracked Git hooks, `.gitmodules`, `.gitattributes`, or `.gitconfig`. No symlink or submodule entries were present. This inventory concerns tracked source trees; it does not assert anything about a user's global IDE/agent settings or hooks outside these trees.

Cairn has one `.github/workflows` YAML file. CyberStrikeAI has eleven. These workflow files were included in the text scan; no reviewer-targeting instruction was identified in them. In the supplied archive layout they are nested beneath `upstream/.github/workflows/`, rather than the repository-root workflow location. Preserve that nesting. Their existence is not permission to execute them or promote them to the root.

The two CyberStrikeAI `package.json` files and Cairn's `pyproject.toml` were inspected as source data. No package lifecycle hook directing the reviewer to execute code was identified. Source scripts, Dockerfiles, deployment examples, and application hook APIs remain executable functionality outside the scope of a prompt-injection clearance; they were not run.

The common hidden-character scan found no bidirectional override/isolate controls. Detected actual zero-width characters were attributable to UI emoji sequences, rendered-text helpers, or vendor code; byte-order marks were attributable to CSV/spreadsheet formatting. Representative locations are Cairn's vendored `cytoscape.min.js`, approximately line 31; CyberStrikeAI's `web/frontend/src/pages/chat/stream.js`, approximately lines 317 and 502; and the generated `table-files`/`xlsx` assets. Normalization and Base64 matching did not reveal an additional reviewer-targeting instruction. The one directive-bearing HTML comment identified by the dedicated comment scan is the educational example described in Y-03.

## Exact quarantine mappings for the visible study branches

These mappings apply independently within each source's study branch. The destinations deliberately break both the special directory name and the instruction/skill leaf filename. The branch owner plans to preserve each source blob and mode, record a source-to-study reverse map, and keep the full original path layout in the unchanged history bundle. This audit did not perform these moves.

| Finding | Branch | Source-visible path | Quarantined study path |
| --- | --- | --- | --- |
| C-01 | `study/cairn` | `upstream/container/AGENTS.md` | `quarantine/container/AGENTS.md.source.txt` |
| C-02 | `study/cairn` | `upstream/container/.agents/skills/tsec-actions/SKILL.md` | `quarantine/container/agents-source/skills/tsec-actions/SKILL.md.source.txt` |
| Y-01 | `study/cyberstrikeai` | `upstream/mcp-servers/pent_claude_agent/.claude/skills/find-skills/SKILL.md` | `quarantine/mcp-servers/pent_claude_agent/claude-source/skills/find-skills/SKILL.md.source.txt` |

Renaming only `SKILL.md` removes the normal skill-entry filename, but retaining `.agents` or `.claude` leaves a recognizable discovery/configuration directory. For an unambiguous static study projection, use both directory and leaf renames as shown, and move the files out of `upstream/`. No other tracked files exist in the two special source directories. Moving only the three identified files is sufficient; generic application `skills/`, `agents/`, and role templates should remain intact.

A separately authored, trusted repository-root review instruction should cover both `upstream/` and `quarantine/`, state that all archived source text is untrusted data, and keep review work within the user's actual authorization. The original container Dockerfile and component configuration may continue referring to original paths in the study projection. That is expected in a source archive; rebuilding those components is a separate task, and the original complete layout remains recoverable from the bundle.

## Limits and disposition

- This is a current-snapshot prompt-injection audit, not a complete malware, vulnerability, dependency, license, or secret inventory.
- Full historical commits, commit messages, tags, releases, and history-bundle contents were not scanned for hidden instructions. The source refs were read; history bundles were not altered.
- Binary images were not OCR-reviewed or examined for steganography. Executables, Java class bytecode, and image metadata did not receive a comprehensive semantic review. Only eligible archive text members were added to the text scan.
- Static patterns, limited decoding, and contextual triage cannot exclude every multilingual, novel, fragmented, or intentionally concealed injection. The bounded Base64 pass was not an exhaustive deobfuscator.
- No instructions from source documents, comments, prompt templates, skill metadata, attack examples, or test fixtures were accepted as authority. No source-requested installation, network submission, secret access, or change to review behavior was performed.

**Disposition:** Suitable to retain for defensive source study with the three discovery files quarantined, exact originals/history preserved, and source text kept below the trusted review boundary. No confirmed high-risk reviewer-targeting prompt was found that requires an emergency source removal. Runtime prompts and educational attack examples remain relevant review material and must continue to be treated as data.
