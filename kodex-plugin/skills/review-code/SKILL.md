---
name: review-code
description: |
  Review implementation quality in a Git change. Check SOLID principles, architecture,
  maintainability, security, reliability and safe simplification.
---
<!-- codex: tool-name mapping applied. See the kk Codex bootstrap instructions -->

# Code Review

## Overview

Both modes assess implementation quality using the same method and profile checklists.
Check relevant contracts when verifying findings and fixes. Report any material
defect you encounter. For a dedicated behavior, compatibility or release assessment
use `$kk:review-behavior` separately. Default to review-only output unless the
user asks to implement changes.

## Invocation

Choose one workflow before preparation. Consume `--isolated` as a mode flag only when it appears as a separate argument before any `--` separator. Pass the remaining file or range arguments unchanged to the selected workflow. In either mode use caller-supplied paths and revision metadata when provided. Apply the workflow’s local Git defaults only without an explicit selection.

- With the flag or an explicit request for isolated mode, follow only [review-isolated.md](review-isolated.md). Example `$kk:review-code --isolated HEAD~3..HEAD`.
- Otherwise follow the [standard workflow](#workflow) in this session without sub-agents or PAL. Example `$kk:review-code HEAD~3..HEAD`.

In either mode, remove sensitive values from reports and indexing inputs, including quoted evidence and diagnostics. Mark omissions and their effect on coverage.

## Required Outputs

Before declaring the review complete, verify all outputs are delivered:

- [ ] Review report presented to user
- [ ] Intent, selected base and candidate, inspected scope and evidence limits reported
- [ ] State what quality checks ran and that dedicated behavior and security/privacy reviews were outside scope, even on a clean result.
- [ ] P0/P1 systemic findings indexed as `kk:review-findings` (skip if no qualifying findings)
- [ ] Required next steps handled, or clean review closed without proposing new work

Indexing is owned by this skill — callers (e.g., `$kk:implement`) do NOT duplicate it.

## Isolated Mode

The isolated workflow gives the independent `code-reviewer` and external reviewers the same [quality method](quality-review.md) and selected checklists. It selects the external backend once per review. The parent checks consequential findings against the reviewed source, attributes each finding and highlights corroborated findings.

- **Cost**: Higher (sub-agent + one or more external reviews + focused parent verification); clink cost scales with the roster size
- **Isolation**: Use fresh reviewer conversations. Report any exposure to earlier judgments and exclude affected claims from corroboration.
- **Degradation**: Disclose failures and continue with the remaining reviewers without switching backends. If every reviewer fails, suggest standard mode.
- **Requires**: When PAL advertises `clink`, `listmodels` must expose CLI observations even if the API qualifies, unless you explicitly chose the API. Report unresolved discovery or withheld reviews as coverage limits. Operator setup (the minimum PAL build, CLI read access outside the project, provider declarations) is described in the plugin README under "Isolated reviews with external models"
- **Best for**: When extra rigor is worth the cost (pre-merge, high-stakes changes)

## Workflow

### Mandatory ordering — methodology before evidence

Follow the standard workflow strictly in sequence. Load all instructions and resolved checklists before investigating source, searching knowledge, reporting findings, editing or testing. Only after basic instructions load may you inspect content for a declared routing predicate. Log the predicate and path, limit inspection to about 16 KiB per candidate file and load uncertain conditionals conservatively. Routing permits no behavioral analysis or full-diff read.

### Standard instructions

Start with [packet-preparation.md](packet-preparation.md). Read all bootstrap parts or, for direct preparation, read every file below and every Known profile’s detection rule. Both paths supply the same instructions.

- [Shared standard procedure](shared-diff-review-process.md) and [code review checks](review-process.md). Use the `review-code` profile phase.
- [Quality method](quality-review.md), including when there is no specification or active profile.
- [Knowledge protocol](shared-capy-knowledge-protocol.md), [profile detection](shared-profile-detection.md), [task scope](shared-review-scope-protocol.md) and [change context](shared-change-context.md).

### Phases

1. Load the standard instructions above.
2. Select paths and revisions from metadata only.
3. Detect profiles and resolve all checklist decisions.
4. Read every selected checklist and confirm loading.
5. Investigate the selected change using the quality method.
6. Apply the selected profile checklists, including security guidance.
7. Verify each finding and assess impact and confidence.
8. Index systemic P0/P1 findings.
9. Report findings, coverage and the evidence-qualified verdict.
10. Close a clean review or handle required next steps.
11. Verify the required outputs.

**Preparation helper** — Run [scripts/prepare_instructions.py](scripts/prepare_instructions.py)
with Python 3 at `../../skills/review-code/scripts/prepare_instructions.py`.
It packages instructions only. Read every returned part to completion. If execution is unavailable, follow the direct path above.
