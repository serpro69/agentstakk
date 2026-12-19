---
name: review-code
description: |
  Code review of current git changes with an expert senior-engineer lens. Detects SOLID violations, security risks, and proposes actionable improvements.
  Use when performing code reviews.
---
<!-- codex: tool-name mapping applied. See the kk Codex bootstrap instructions -->

# Code Review

## Overview

Review whether the current changes achieve their intended behavior, preserve affected contracts and meet applicable delivery constraints. Apply SOLID, architecture, security, quality and removal guidance alongside that reasoning. Default to review-only output unless the user asks to implement changes.

## Invocation

Choose one workflow before preparation. Consume `--isolated` as a mode flag only when it appears as a separate argument before any `--` separator. Pass the remaining file or range arguments unchanged to the selected workflow. If none remain, use its default scope.

- With the flag or an explicit request for isolated mode, follow only [review-isolated.md](review-isolated.md). Example `$kk:review-code --isolated HEAD~3..HEAD`.
- Otherwise follow the [standard workflow](#workflow) in this session without sub-agents or PAL. Example `$kk:review-code HEAD~3..HEAD`.

In either mode, remove sensitive values from reports and indexing inputs, including quoted evidence and diagnostics. Mark omissions and their effect on coverage.

## Required Outputs

Before declaring the review complete, verify all outputs are delivered:

- [ ] Review report presented to user
- [ ] Intent, scope/baselines, inspected behavior, applicable compatibility conclusions and evidence limits reported
- [ ] P0/P1 systemic findings indexed as `kk:review-findings` (skip if no qualifying findings)
- [ ] Required next steps handled, or clean review closed without proposing new work

Indexing is owned by this skill — callers (e.g., `$kk:implement`) do NOT duplicate it.

## Isolated Mode

The isolated workflow delegates to an independent `code-reviewer` and uses the shared external-review protocol to select the external backend once per review. The parent checks consequential findings against the reviewed source, attributes each finding and highlights corroborated findings.

- **Cost**: Higher (sub-agent + one or more external reviews + focused parent verification); clink cost scales with the roster size
- **Isolation**: Use fresh reviewer conversations. Report any exposure to earlier judgments and exclude affected claims from corroboration.
- **Degradation**: Disclose failures and continue with the remaining reviewers without switching backends. If every reviewer fails, suggest standard mode.
- **Requires**: When PAL advertises `clink`, `listmodels` must expose CLI observations even if the API qualifies. Report unresolved discovery or withheld reviews as coverage limits. Operator setup (the minimum PAL build, CLI read access outside the project, provider declarations) is described in the plugin README under "Isolated reviews with external models"
- **Best for**: When extra rigor is worth the cost (pre-merge, high-stakes changes)

## Severity Levels

| Level  | Name     | Description                                                      | Action                             |
| ------ | -------- | ---------------------------------------------------------------- | ---------------------------------- |
| **P0** | Critical | Demonstrated critical security, integrity or availability impact needing immediate mitigation | Must block merge                   |
| **P1** | High     | Logic error, significant SOLID violation, performance regression | Should fix before merge            |
| **P2** | Medium   | Code smell, maintainability concern, minor SOLID violation       | Fix in this PR or create follow-up |
| **P3** | Low      | Style, naming, minor suggestion                                  | Optional improvement               |

## Workflow

### Mandatory ordering — methodology before evidence

The standard workflow below is strictly sequential. **Load the process, shared protocols, common functional method and every resolved profile checklist before source investigation, `capy_search`, findings, edits or tests.** After basic process instructions load, the sole early-content exception is bounded inspection to resolve declared detection/conditional-load predicates: at most approximately 16 KiB per candidate file; log predicate/path, and conservatively load an instruction when its conditional is undecidable within the bound. No behavioral analysis or full-diff investigation is permitted during routing.

This ordering is load-bearing, not stylistic. Reviewing from a diff before loading profile checklists is the known failure mode this skill is designed to prevent: the LLM has enough from the diff to produce plausible findings, and optimizes away the methodology if the workflow permits.

Load these through [packet-preparation.md](packet-preparation.md)'s preparation
sequence. It supplies complete original instruction text in fewer Read calls;
the direct-read fallback uses the same sources.

- **Read capy knowledge base conventions** at [shared-capy-knowledge-protocol.md](shared-capy-knowledge-protocol.md).
- **Always read change context** at [shared-change-context.md](shared-change-context.md) and the common method at [functional-review.md](functional-review.md), even when no profile matches.
- **Read task scope** at [shared-review-scope-protocol.md](shared-review-scope-protocol.md); pending work does not excuse regressions in current flows.
- **Read profile detection** at [shared-profile-detection.md](shared-profile-detection.md). Use its records to select and load domain guidance before investigation.

**Phases** (same order as [review-process.md](./review-process.md)):

1. Prepare instruction packets — read [packet-preparation.md](packet-preparation.md), run the helper below for `bootstrap`, and Read every returned part; this loads process, shared protocols, common method and all known detection rules
2. Select the diff — use status/filenames only; task scope belongs to investigation
3. Detect profiles and route checklists — read and reconcile every known detection rule; filename/metadata signals, then bounded declared predicates; no deferred conditionals
4. Read every resolved checklist — build and Read the selected checklist packet; its manifest rejects missing index decisions and skipped always-load files. Confirm actual complete Read results before proceeding
5. Investigate — read available component contracts and establish context/task scope, then selected diff/current files; trace behavior and historical compatibility, and search relevant knowledge
6. Apply profile and general checklists to that behavior
7. Self-check findings and confidence through targeted verification
8. Index systemic P0/P1 findings as `kk:review-findings`
9. Present findings, coverage and evidence-qualified verdict
10. Close a clean review; confirm only supported next steps needing authorization
11. Verify required outputs

See [review-process.md](./review-process.md) for the detailed step-by-step process.

**Preparation helper:** execute [scripts/prepare_instructions.py](scripts/prepare_instructions.py)
with Python 3 using its resolved path. The installed path is
`../../skills/review-code/scripts/prepare_instructions.py`.
The helper reads instructions only and prints packet paths. Creating a packet
does not load it: use Read on every part, including continuations, before source
investigation. If execution is unavailable, use the direct-read fallback.
