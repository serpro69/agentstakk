---
name: review-security
description: |
  Review a Git change for security and privacy risks. Use for access controls,
  tenant isolation, trust boundaries and sensitive data flows across components.
---
<!-- codex: tool-name mapping applied. See the kk Codex bootstrap instructions -->

# Security and privacy review

Give one scoped verdict on how the change protects people, data and resources.
Run in session without PAL or sub-agents. Review alone grants no permission
to edit, test live systems or obtain additional access.

## Invocation

Use `$kk:review-security` for local changes or supply files or a revision
range, for example `$kk:review-security HEAD~3..HEAD`. If asked for isolation
or given `--isolated` before the `--` separator, report that isolated review
is unavailable and stop. Never silently switch modes.

## Workflow

**Mandatory order — instructions before investigation.** Follow this sequence
strictly. Block investigation, knowledge searches, findings, edits and tests
until every required instruction has loaded. Once basic instructions load,
only declared routing predicates permit early content inspection. Log each
predicate and path, inspect at most about 16 KiB per candidate file and load
uncertain conditionals conservatively. Defer analysis and full diffs.

1. Read the [standard procedure](shared-diff-review-process.md),
   [security and privacy method](security-review.md),
   [task scope](shared-review-scope-protocol.md),
   [change context](shared-change-context.md),
   [knowledge protocol](shared-capy-knowledge-protocol.md) and
   [profile detection](shared-profile-detection.md) directly. Read every
   Known profile’s detection rule.
2. Select paths and revisions from metadata. Resolve only the
   **`review-security`** phase. Read the applicable indexes and selected
   guidance directly. A confirmed absent phase keeps the profile match
   with zero checklists. Do not import another review’s method, packet or
   checklists.
3. Complete the loading checkpoint. Enter investigation only through the
   standard procedure’s **Investigate the selected change** section. Apply
   the security and privacy method even without profile guidance or a
   written policy.
4. Apply selected guidance, verify concerns against safeguards and rate
   the demonstrated impact. Follow the standard procedure for indexing,
   reporting, closure and output verification.

## Required Outputs

- [ ] Give the reviewed scope, revisions, intent, evidence limits and a
      security and privacy verdict. If there is no relevant evidence,
      disclose incomplete coverage and withhold the verdict.
- [ ] Identify relevant actors, affected people, data flows, safeguards and
      residual risks. Explain briefly when the change affects none of them.
- [ ] Keep sensitive values out of reports and index entries. Index verified
      systemic P0/P1 patterns as `kk:review-findings` or state when none qualify.
- [ ] Identify supported actions or close a clean review without proposing work.
