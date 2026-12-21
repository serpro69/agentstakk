## pal codereview invocation

`pal codereview` is a **multi-turn** tool. The initial call prepares review; complete the external continuation before treating it as an expert result. Select the caller branch below before constructing the payload. Common transport, native-output and failure rules apply to both branches.

Apply the caller’s review-evidence protocol **before planning** and again before every expert call, follow-up and replacement. Match attachments exactly to the allowed set for the stage. Inspect the entire request including `step`, `findings`, `files_checked`, filenames and resolved bytes. Use only checked paths, even when describing later attachments. Include the reviewer’s read limits in the framing. Withhold a request that fails these checks. Filter responses before reuse, indexing or display.

### Diff-review branch

Use the invoking skill’s review purpose and selected method. Give the expert the same scope, factual change context, criteria and permitted evidence as the independent reviewer. Label inferred intent and unresolved evidence. Exclude implementation history and other reviewers’ conclusions.

#### Assembling `relevant_files`

All paths are absolute and readable. Categorize them by role:

1. **Diff:** checked copy of the permitted diff, including reviewed deletions.
2. **Candidate source:** changed files at the selected worktree/index/revision, accounting for deletions. When current files differ, use materialized candidate snapshots with original-path/revision provenance.
3. **Affected behavior:** relevant entry points, dependencies, unchanged consumers, state/data contracts and delivery configuration. Ten surrounding files is an initial selection budget, not a correctness boundary. Follow identified contract questions through focused additions/continuations or report the uncovered boundary; do not scan whole repositories.
4. **Historical source:** actual local Git blobs or bounded excerpts required for compatibility, plus their provenance manifest (repository, full revision, original path, blob/content hash, line span, omitted/redacted extent). Prepare read-only bundles outside the reviewed worktree. A parent summary cannot replace source absent from candidate files/diff hunks.
5. **Review criteria:** the caller’s method, change context, scope and knowledge protocols plus every resolved checklist. Require the four common files even with no profile matches. Reconcile original paths against the caller’s completed instruction reads. Verify the contents of checked copies and compare the expert’s submitted criteria with the exact mapped set. A matching count alone cannot detect a substituted method. Block an incomplete or mismatched submission.
6. **Intent/context:** relevant design/implementation/task documents and the factual change-context record if file-based. Inline the same Task Scope block and factual context into `step` when not supplied as files; keep baselines and attributed test results explicit.

For a diff review, verify that the full criteria set is available before planning. Attach only the checked **diff file** in the initial call’s `relevant_files`. Supply the complete categorized bundle, including applicable historical source and criteria, in the expert continuation. Files carried through conversation history can be deduplicated from the new-file count. Keep the full expert attachments and check observable receipt even when that count is zero.

Retain the same relevant source additions for both reviewers. For a missing-evidence request, the parent obtains available local source, then uses continuation with the new files and provenance. Name the comparison still needed; unavailable evidence stays Unknown with a next action. Do not expand access permissions automatically.

### Document-review branch

For /kk:review-design, document inputs remain sufficient. No Git diff, code-review change context, historical bundle or code profile is required.

- **Documents:** every permitted in-scope design, implementation or task document from the checked manifest; these are the review targets.
- **Related source:** existing files the design references, where available, for technical context.
- **Review criteria:** the caller's resolved review criteria (for /kk:review-design, the shared design-review criteria and the verification policy), supplied as methodology rather than a review target.

Frame the review around technical soundness, completeness, consistency, edge cases, failure modes, constraints, ambiguity and proportionality to the stated problem. Preserve the caller's document scope; do not treat planned code as a missing current implementation. Use its own review criteria. The common call sequence below remains identical.

### Step 1 — initial call

| Parameter | Value |
|---|---|
| `model` | Most capable available model from `pal listmodels` |
| `step` | Framing, applicable scope/context summary and categorized file manifest below |
| `step_number` | `1` |
| `total_steps` | `2` |
| `next_step_required` | `true` |
| `review_validation_type` | `"external"` |
| `thinking_mode` | `"max"` |
| `review_type` | `"full"` |
| `findings` | `"Initial submission for review. No findings yet."` |
| `relevant_files` | Diff review: checked diff file only. Document review: in-scope documents, related source and review criteria as supplied by the caller |
| `confidence` | `"exploring"` |

#### `step` content

Keep framing lean; file contents belong in `relevant_files`, not pasted into `step`:

1. The caller’s review purpose, coverage limits and applicable criteria. Instruct the expert to read the selected branch’s criteria before assessing the targets. Keep the same purpose and limits in the expert continuation.
2. For diffs include Task Scope, change context and the specification summary. For documents name the selected documents and purpose.
3. Categorized absolute paths that distinguish criteria, targets, historical evidence and intent. For diffs identify the initial patch and the full bundle planned for the continuation. Only describe files as attached at the step that supplies them. A diff expert manifest might look like this.

   ```
   Files provided via relevant_files:
   - Diff: /tmp/kk-review-code-a1b2c3.patch
   - Candidate source: /project/src/client.py
   - Affected behavior: /project/src/settings.py
   - Historical source: /tmp/kk-evidence-a1b2c3/provider.py
   - Historical provenance: /tmp/kk-evidence-a1b2c3/manifest.json
   - Review criteria: {checked absolute paths for the selected method, protocols and checklists}
   - Intent/context: /project/docs/feat/wip/settings/design.md, ...
   ```

Document callers use **Documents**, **Related source** and **Review criteria** instead. Paths sent are not proof of source receipt: retain actual embedding/read evidence returned by the tool and distinguish it from requested coverage.

### Step 2 — continuation call

Use the initial response's `continuation_id`. Reattach the relevant source/criteria paths so the expert stage has the required inputs; record only genuinely inspected files in `files_checked` if that field is used, distinguishing the caller's checks from external receipt.

| Parameter | Value |
|---|---|
| `model` | Same model as step 1 |
| `continuation_id` | From step 1 response |
| `step` | Produce expert findings using the selected branch, supplied criteria and evidence; identify inspected coverage and unresolved comparisons |
| `step_number` | `2` |
| `total_steps` | `2` |
| `next_step_required` | `false` |
| `review_validation_type` | `"external"` |
| `relevant_files` | Required branch-specific files, including any new evidence/provenance |
| `findings` | Filter and summarize step 1's returned findings with attribution; do not insert the independent reviewer's conclusions |
| `confidence` | Match actual evidence; do not assert high confidence merely because this is the final step |

For focused later evidence/clarification, continue the same review using its returned continuation identifier, the new files and the outstanding comparison. Preserve request provenance and provisional findings. If continuation is unavailable, disclose it and re-invoke with the original scope/context and the requesting reviewer's own provisional results plus additions; do not silently claim an uninterrupted review.

### Parallel execution with sub-agents

Launch step 1 alongside the independent reviewer when supported, then complete PAL's continuation. Supply equivalent relevant evidence additions to both without sharing their conclusions.

### Failure modes and coverage

- No available model or tool/call failure: disclose it and retain the other reviewer's useful findings.
- Initial call succeeds but continuation fails: retain any useful returned findings as provisional and label the incomplete external review.
- Zero findings with demonstrated relevant source coverage may be a clean review; zero findings alone prove neither success nor failure.
- Zero embedded/read source, unverified receipt or materially incomplete coverage: disclose that limit. Do not claim independent corroboration or broad code/release approval from the underfed response. Retain useful source-backed findings from the available reviewer and qualify unresolved conclusions.

Preserve **native format** and attribution in filtered PAL output. Do not remap its severity or finding types. Agreement does not substitute for source evidence. Keep temporary artifacts through evidence requests and required retention, then clean up only files created for this review.
