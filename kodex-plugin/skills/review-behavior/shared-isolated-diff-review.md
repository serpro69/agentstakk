# Isolated diff review

## Workflow

**Mandatory order — methodology before evidence.** Follow these steps in
sequence. Load the instructions and all resolved checklists before reading
the change, searching knowledge, forming findings or preparing handoffs.
The sole early content access is bounded routing under step 3.

### 1. Load the caller’s instructions

Read the invoking skill’s entry, isolated workflow, method, this procedure
and the caller’s local links for knowledge, profile detection, task scope,
change context, review evidence, external review and PAL. Count complete,
unchanged reads once. Use the caller’s role, assignment, method, profile
phase and coverage requirements throughout. Stop and report any missing or
unreadable required instruction. Never silently switch to standard review.

### 2. Select the change from metadata

Honor caller-selected paths and revision metadata, retaining original names
and before/after selectors. For a direct request honor explicit files or a
range. Only without an explicit selection use Git status and filenames to
choose unstaged changes, falling back to staged changes. If both are empty,
report that and request a range. Keep the selection throughout.

Apply the review evidence protocol to old and new names before diff statistics,
routing reads or any content access. Record exclusions safely. Carry only
permitted paths forward. Defer full diffs and feature documents to step 5.

### 3. Resolve profiles and checklists

Resolve the plugin root from the installed skill location (parent of the
`skills/` directory). Construct absolute paths. Batch reads of every
`DETECTION.md` in the detection protocol’s **Known profiles** list when
possible. Reconcile expected and returned rule paths before applying detection
to the scoped filenames. An unread rule keeps routing incomplete. Never
infer rules from profile names or stop after an obvious extension match.

Use the selected revision for adjacency and predicates, including the
pre-change version for deletions. Apply metadata predicates first. Before any
routing content read, log the unresolved predicate from a loaded detection
rule or index and the candidate path. Inspect only what that predicate needs,
up to about 16 KiB per candidate file. Load uncertain conditionals
conservatively. No full diff, behavioral analysis, edits or tests during routing.

For each match, read `profiles/<profile>/<phase>/index.md` using the caller’s
phase. If the installed profile directory has no entry for that phase,
including links, keep the active match with zero checklists and continue.
Stop on uncertain absence, a dangling link, an unreadable phase or a missing
or invalid index in a present phase.

Resolve every index entry. Record each always-load, matching and conservative
selection with its profile, absolute checklist path, detection signal and
selection reason. The caller’s method applies even with no checklists.

### 4. Confirm loading

Read each selected checklist in full, separately from investigation. Reconcile
the selected paths with the contents returned. Stop on missing or truncated
instructions. Emit a compact checkpoint naming completed instructions,
detection results, active profiles including those without guidance, checklist
paths and conditional decisions.

### 5. Investigate and prepare equivalent evidence

This is the single investigation entry point.

1. Read relevant component contracts, README, specifications and task
   documents first. Apply the scope and change context protocols. Include
   the invoking implementation task even if still in progress. Use the
   no-task-scope block where applicable. Establish intent, preserved
   contracts, constraints, baselines and evidence limits. Label inferences
   when specifications are missing. Attribute test results and any relevant
   facts about rejected approaches.
2. Obtain the full permitted diff and read changed files at the selected
   candidate. Use index blobs for staged review, the selected revision for
   a range and before-images for deletions. Materialize snapshots outside
   the worktree where its files differ. Never substitute worktree bytes for
   the selection. For changes over 500 lines, batch by module as needed and
   disclose coverage limits.
3. Use the assigned method to select relevant callers, dependencies,
   consumers, contracts and delivery configuration. Start with up to ten
   surrounding files. Follow concrete questions through focused additions
   or name the uncovered boundary. Only the parent searches
   `kk:review-findings` and, for active programming languages, `kk:lang-idioms`.
   Filter the results under the evidence protocol.

If exploration adds targets, pause their analysis for routing and loading
before continuing. Refresh affected evidence if the selection changes.

#### Historical comparisons

When the candidate and diff lack necessary source, obtain the actual local
Git blob or a bounded excerpt. Check relevant documentation for the named
baseline’s location and try the stated ref and path. For a symbol or component,
use a bounded history or tree lookup. Record the attempt and result. A separate
repository reference or missing checkout file alone cannot establish absence
from local history. Neither a parent summary nor review-base mocks establish
a provider’s implementation.

Prepare a read-only bundle outside the worktree with repository identity,
full revision, original path, blob or content hash, original line span and
omitted or redacted extent. Distinguish historical source from candidate files
and verified deployment state. Mark unavailable comparisons **Unknown** with
a specific next action.

#### Checked manifest

Keep originals and the source record local. Apply the caller’s review evidence
protocol to every item. Create a checked patch outside the worktree from the
same permitted selection, including deletions. Give each reviewer equivalent
permitted facts and artifacts with checked absolute paths and safe mappings.

- **Criteria** include the caller’s method, `shared-change-context.md`,
  `shared-review-scope-protocol.md`, `shared-capy-knowledge-protocol.md` and
  every selected checklist, including always-load templates. All four common
  files are required even without profiles.
- **Targets and context** include the patch, candidate snapshots, deletion
  records, relevant surrounding files and applicable specifications. Identify
  historical source and its provenance separately.
- **Intent** includes Task Scope and factual change context. Supply the record
  inline or in a checked file available to every reviewer. Omit implementation
  history and earlier judgments.

Match exact original criteria paths and count against the loading record.
Verify each checked copy against the loaded bytes. Retain that mapping.
Compare submitted criteria to the full mapped set for the internal request,
each first clink request and the API expert continuation. Resolve missing,
extra or substituted items before sending. Withhold any dispatch that cannot
receive its required criteria intact.

### 6. Dispatch reviewers and resolve evidence requests

Run the external review protocol’s **Discovery** once. Record the decision
and basis. The internal review can proceed while questions are pending.
Otherwise launch it alongside the first selected external request when
supported. Keep each conversation fresh and independent.

Apply the review evidence protocol immediately before **every** submission,
including internal dispatch, both API stages, follow-ups and replacements.
Check outgoing fields, paths, resolved bytes, read limits and necessary
isolation. Withhold unsafe requests and disclose the affected coverage.
No reviewer receives implementation conversation history or another
reviewer’s conclusions.

#### Internal reviewer

Use the Agent tool with the caller’s `subagent_type` and description.
Expand plugin-relative checklist paths to absolute paths before dispatch.
Fill in the following payload from the caller and checked manifest.

```
{caller’s assignment and scope limits}
Load instructions before evidence.

## Plugin Root
{checked absolute plugin root or isolated copy containing the intact criteria}

## Instructions
{checked absolute paths to the selected method, change context, scope and knowledge protocols}

## Active Profiles and Resolved Checklists
{all active profiles and detection signals, including matches without the selected phase}
{selected (profile, absolute checklist path, triggered_by) records and conservative selections, or an empty list}

## Change Context and Spec Context
{factual record with provenance, assumptions, attributed execution results and spec paths,
or explicitly inferred intent when no spec exists}

{Task Scope block}

## Evidence Manifest
{allowed patch, source and provenance paths, safe source coordinates, selector and candidate identity, omissions, coverage limits and any prior exposure}

## Rejected Approaches
{concrete attributed facts only, or none}

Read only the listed paths. Do not follow other links, open originals or search knowledge or history.
Independently inspect the evidence and challenge inferences. Request specific missing source
by repository, revision, path/symbol and comparison needed. Report provisional findings and
limits in your agent output format. Never claim test execution from source-only access.
```

#### External reviewers

Give each the same assignment, scope limits, Task Scope, factual context and
categorized manifest. Keep file contents in attachments. Follow the selected
backend only.

- **API** — Use the PAL protocol’s diff branch with the selected model.
  Attach only the checked patch at planning. Verify the expert continuation’s
  `relevant_files` matches the complete permitted bundle exactly before
  sending. Complete the continuation before treating any result as expert
  findings. Keep planning output provisional if the continuation fails.
- **Clink** — Apply the external review protocol’s **Request contract** to
  each eligible client sequentially. Send the complete checked manifest on
  the first request, including applicable historical source and provenance.
  In the no-edit prompt identify the checked criteria in reading order,
  then the patch, candidate snapshots with selector and deletion records,
  surrounding sources, historical evidence and intent. Require the reviewer
  to use those snapshots exclusively, never a fresh `git diff` or worktree
  substitute. Request native severities, file and line references, actual
  reads, unread files and evidence requests.

Keep the external protocol’s **Reviewer record** for each client. Distinguish
requested, attempted, executed and adequately evidenced reviews. Record
configured and observed models separately. Inspect API file-context or
embedding metadata and clink tool results, denied reads and output limits.
A plausible citation, self-reported file list or the parent’s `files_checked`
cannot establish receipt. Require observable criteria and target receipt for
external corroboration.

#### Additional evidence

Track each request’s origin, repository, revision, path or symbol and comparison.
Obtain permitted local source under step 5, including a real lookup for any
baseline previously assumed unavailable. Route and load new guidance first.
Recheck additions and resumed context, including provisional findings, under
the evidence protocol.

Resume the requesting internal reviewer with its original scope and context,
its own filtered provisional findings and the additions. If resume is
unavailable, re-invoke it with that package. Send equivalent relevant additions
to all affected reviewers. Use each external reviewer’s own `continuation_id`,
keeping `allow_edits: false` for clink. Follow the selected protocol’s
replacement rules if continuation is unavailable. Never share findings
between reviewers.

Reconcile every request with supplied source or a documented unsuccessful
bounded lookup. Stop once the comparison is settled or unavailable. Keep
essential unanswered conclusions open with a next action. Never expand
permissions or seek production or network access automatically.

#### Partial failures

- On unresolved discovery, a missing role, a withheld dispatch or a failed
  request, disclose the gap and retain useful results from the others.
  Never retry a failed review or switch backends. Record each clink outcome.
- Keep any usable part of malformed or truncated output with its limits.
  Wholly unusable output is a failure. Retain usable external findings if
  the internal reviewer fails and suggest standard review as a supplement.
- If every reviewer fails, report incomplete review and suggest standard
  mode. Never run it silently. A sourced clean review is valid. Zero or
  unverified coverage cannot establish clean approval.

### 7. Verify consequential findings and attribute results

Group duplicate claims by logical issue within this review. Keep each
reviewer’s attribution, native severity and disagreements. Rate demonstrated
impact using the caller’s method.

- Before indexing, recommending fixes or deciding the verdict, verify every
  P0/P1 equivalent and every other claim used for those decisions. Re-read
  the cited source at the selected candidate, using the prepared snapshots.
  Trace the claimed consequence through the relevant contract, dependency,
  caller or baseline. Add a **Parent check** naming the decisive evidence
  or gap and whether it supports, contradicts or leaves the claim unresolved.
- Explain contradictions. Only supported issues justify a correction,
  defect-based verdict or indexing as established. One verified finding can
  block on its own. Count unchecked observations alongside the verdict.
  Keep them attributed and exclude them from decisions.
- Apply the external protocol’s **Aggregation** rules. Mark a finding
  **corroborated** only with two independent, evidenced supporters and a
  supporting parent check where required. Name providers and mark assumptions.
  An internal finding needs a source trace. Exclude support affected by prior
  judgments even if discovered later, duplicate external providers and
  external responses with denied or unverified criteria or target receipt.
  Two independent external reviewers can support an issue the internal
  reviewer missed.
- Use the originating reviewer’s continuation to clarify ambiguity. Keep
  provisional findings separate. Label implementation rationale **Author
  context** and new parent observations **author-sourced**.

### 8. Index systemic findings

Filter returned material before reuse, display or indexing under the evidence
protocol. Preserve safe attribution, omissions and unresolved comparisons.
Index verified systemic P0/P1 patterns from any source on first encounter
as `kk:review-findings` under the knowledge protocol. Exclude one-off mistakes.
When none qualify, state “No findings to index.”

### 9. Report the result and confirm next steps

Apply the caller’s verdict rules to verified issues and material gaps.
If no reviewer supplies evidence of relevant review, withhold the verdict
and report incomplete coverage. An unresolved acceptance condition stays
open even when another reviewer succeeded.

Include the following in every isolated report, including clean and incomplete
results. Omit empty finding sections.

- Give the assessment (APPROVE, REQUEST_CHANGES, COMMENT or incomplete),
  unchecked count, intent, task scope, selector, base and candidate, and any
  difference from the worktree. Include the caller’s required coverage,
  exclusions and limits.
- Name the internal role and actual model if known. Report the backend
  decision and reason, roster and exclusions, and each reviewer’s outcome,
  provider source, configured and observed model, receipt, failures and
  actual inspected coverage separately from supplied files.
- Present corroborated findings once with all supporters. Attribute other
  findings to the internal reviewer, each external reviewer or the parent.
  Preserve native severity and filtered external output. Include safe file
  and line references, profile, checklist, trigger, expected and actual
  outcome, consequence, confidence and reasoning, correction where supported,
  parent check when checked and relevant author context.
- Identify outstanding evidence and prerequisites with owner, next action
  and durable tracking location for deferred work.

With no actionable issues or outstanding required evidence or prerequisites,
state that no changes are recommended and end with the scoped verdict and
coverage. Otherwise offer only supported actions. Review alone grants no
edit permission. Honor existing authorization for implementation fixes.
Changing an accepted requirement needs explicit user authorization.

### 10. Verify outputs and clean up

Check the caller’s required outputs, including coverage, parent checks,
reviewer outcomes, remaining gaps, indexing and closure. Retain permitted
evidence needed for unresolved requests or durable follow-up. After follow-ups
and required retention, remove only temporary copies, bundles and private
mappings created for this review.
