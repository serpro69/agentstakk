# Standard diff review

Follow this sequence in session without sub-agents or PAL. The invoking skill
supplies the method, profile phase and required outputs. Use its local links
and resolve the plugin root from its loaded location (the parent of `skills/`).

## 1. Load instructions

Read this procedure, the caller’s method and its knowledge, profile detection,
task scope and change context protocols in full. Read every `DETECTION.md` in
the detection protocol’s **Known profiles** list. Batch reads when possible.
Complete, unchanged contents already returned count once, including sources
in a packet supplied by the caller. A manifest alone cannot establish loading.

## 2. Select the change from metadata

Use caller-selected paths and revisions first. Preserve original names,
change kinds and before/after selectors even when snapshots live elsewhere.
For a direct request honor explicit files or a range. Only without an explicit
selection use Git status and filenames to select unstaged changes, falling
back to staged changes. If both are empty, report that and request a range.
Keep the selected scope throughout. Never silently combine scopes.

Defer task-document reads and full diffs until investigation. For changes
over 500 lines plan focused batches and disclose any resulting coverage limits.

## 3. Resolve profiles and checklists

Reconcile every expected detection path with its returned rule or the shared
procedure’s explicit unavailable-file outcome. Apply its ENOENT and root
fallbacks. Record each match or non-match. An obvious extension never ends
enumeration. Path signals alone cannot activate a profile.

Use the selected revision for filename adjacency and content predicates,
including the pre-change version for deletions. Apply metadata predicates
first. The only early content access is bounded inspection for a declared
detection or **Load if** predicate. Log the predicate and path, inspect at
most about 16 KiB per candidate file and apply the protocol’s YAML document
rules. Select undecidable conditionals conservatively. Never use this step for
behavioral analysis, a full diff, knowledge searches, findings, edits or tests.

For each active profile read `profiles/<profile>/<phase>/index.md` using the
caller’s phase. Confirm absence by checking the installed profile directory
for the phase entry, including links, or use a confirmed absent-phase result
from the caller’s preparation. Keep an active match with zero checklists when
the phase is absent and continue with the others. Stop on uncertain absence,
a dangling link, an unreadable phase or a missing or invalid index in a
present phase.

Resolve every index entry before investigation. Collect every always-load,
matching and conservatively selected checklist with its profile, absolute
path, detection signal and selection reason. Apply the caller’s method even
when no profile or checklist applies.

## 4. Confirm instruction loading

Read every selected checklist in full. Compare the actual returned contents
with the selected paths. An index or a requested read alone is insufficient.
Stop and report missing or truncated instructions until resolved. Keep
investigation out of these calls.

Emit one compact checkpoint naming the selection, completed common and
method reads, all detection outcomes, checklist paths and conditional
decisions. Distinguish no active profiles from active profiles without
guidance. Include completed packet parts when used.

## 5. Investigate the selected change

This is the sole investigation entry point.

1. Read available component contracts, README and relevant requirements and
   task documents first. Apply the scope and change context protocols.
   Establish intent, preserved behavior, delivery constraints and evidence
   limits. Label inferred intent. Separate the review base and candidate from
   any release or deployment baseline. Pending work cannot excuse a current
   regression.
2. Obtain the full selected diff and read every changed file at its selected
   revision. Use the supplied snapshots, index blobs for staged changes or the
   candidate revision for a range. Account for additions and use before-images
   for deletions. Never substitute a different worktree version or remembered
   source. Reconcile paths and versions with the routed selection.
3. Apply the caller’s method. Follow relevant dependencies and unchanged
   consumers. Obtain actual historical source when needed and record provenance
   and missing evidence under the change context protocol.
4. Search `kk:review-findings` for relevant patterns and `kk:lang-idioms` for
   active programming languages under the knowledge protocol. With no language
   results, a canonical idioms source may be indexed under that label.

If scope or versions change, refresh the affected selection and guidance.
Pause analysis of new targets until any additional profiles and conditionals
have been resolved and their instructions loaded.

## 6. Apply the checks

Apply each loaded checklist to the affected change alongside the caller’s
general checks. Merge duplicate issues within this review. Retain each
finding’s profile, checklist and triggering signal. Label common findings
`Profile: generic · Checklist: —` and `Triggered by: —`.

## 7. Verify findings and rate impact

Re-read the cited source and surrounding context for each claim. Check for
counterexamples in actual callers, configuration, runtime behavior and existing
safeguards. Separate defects from preferences. Verify that the proposed fix
preserves required behavior. Drop unsupported claims and adjust severity to
the demonstrated consequence. Give confidence (1–100%) with what was verified,
the supporting evidence and remaining uncertainty.

| Level | Impact | Action |
| --- | --- | --- |
| P0 Critical | Demonstrated critical security, integrity or availability impact | Block merge and mitigate immediately |
| P1 High | Significant defect or regression | Fix before merge |
| P2 Medium | Limited impact or maintainability concern | Fix here or track follow-up |
| P3 Low | Minor improvement | Optional |

## 8. Index systemic findings

Under the knowledge protocol, index verified systemic or structural P0/P1
patterns as `kk:review-findings` on first encounter. Exclude one-off mistakes.
When none qualify, explicitly report “No findings to index”. Remove sensitive
values from index inputs, reports, quoted evidence and diagnostics. Mark
omissions and how they affect coverage.

## 9. Report the result

Lead with the scope, files and lines changed, intent, baselines and verdict.
Include the caller’s coverage assessment even for a clean result. Reconcile
claims with successful reads and executions. Attribute supplied evidence,
separate inherited issues and identify uncovered paths, residual risks and
required next actions. Name durable tracking for deferred work.

Group findings by severity, highest first. Give file and line, title, profile
labels, trigger and path, expected and actual outcome, consequence, confidence
with reasoning and a concrete correction. For inline comments use:

```
::code-comment{file="path/to/file" line="42" severity="P1"}
Description of the issue and suggested fix.
::
```

- **REQUEST_CHANGES** for a verified P0/P1 or any violated hard acceptance or
  delivery requirement, even at a lower severity.
- **COMMENT** for an actionable nonblocking issue or material missing evidence
  absent a stronger blocker.
- **APPROVE** only for supported conclusions within the stated scope.

## 10. Close the review

With no actionable issues or outstanding required evidence or prerequisites,
state that no changes are recommended and end with the scoped verdict and
coverage. Omit menus and invitations to start pending work.

Otherwise describe only substantiated issues and specific required actions.
The same evidence threshold applies to optional suggestions. Preserve the
method’s qualifications and unresolved requirements. Ask which actions to take
only if the request has not authorized them. Review alone grants no edit
permission. Changing an accepted requirement needs explicit user authorization
even when fixes are authorized.

## 11. Verify outputs

Check the invoking skill’s **Required Outputs** against the delivered report,
indexing and closure. Complete missing items or disclose the specific gap
before claiming completion.
