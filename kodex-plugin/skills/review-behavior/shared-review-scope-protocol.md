## Review scope protocol

Keep two questions separate. The change inventory selects the versions to inspect. Task status tells reviewers which requirements are due. Standard reviews use both locally. In isolated mode the parent prepares checked evidence and a factual scope for each recipient. Reviewers use only the supplied selection and request missing evidence through the parent.

### Implementation inventory

For direct diff reviews honor explicit files or revisions first. With no selection, choose tracked unstaged changes (`git diff --name-status`), then staged changes (`git diff --cached --name-status`) if the first is empty. Untracked files belong to neither default. If both diffs are empty, request a range.

For both plan and standalone work, `$kk:implement` supplies an explicit selection. An empty or incomplete inventory never triggers local diff discovery. Apply these rules to the supplied change.

1. **Select the net change.** Compare relevant commits, index, worktree and untracked paths with the recorded start. Include prior work verified as part of the request. Exclude unrelated edits and bookkeeping-only changes. Resolve uncertain ownership or report the gap and leave affected coverage open.
2. **Identify each target once.** Record original repository paths (both names for a rename), change kind, before and after selectors and contributing layers. Use pinned commit or index blobs for committed or staged-only edits, and final worktree bytes for subsequent relevant edits. Include untracked contents as additions from absence and deletions as the old path and before-image to absence.

   For mixed files, retain unrelated starting content as unchanged context. If later unrelated edits share the selected version, apply only verified task hunks from actual source to a separate copy of the before-image. Record the source versions and selected hunks. Use that result for routing, patch generation and the candidate snapshot. If the edits cannot be separated reliably, leave the comparison open.
3. **Route from metadata.** Use these logical names and versions for profile detection, adjacency and bounded predicates, including the old version for deletions. Temporary filenames have no routing authority. Observe path permissions before any read. Defer full evidence and task documents until the review’s instruction checkpoint.
4. **Reconcile during investigation.** The caller derives the patch and materialized files from the same selected pairs. Compare patch paths, kinds and resulting contents with routed entries and actual snapshots, including additions, deletions and any symlink targets. Distinguish supporting files from changed paths. Check again before dispatch. If inputs drift or disagree, refresh the inventory, affected guidance and evidence before proceeding. Report unavailable evidence instead of substituting another diff. In isolation apply the evidence protocol to every copy and both sides of the patch.

### Task Scope

Use the caller’s explicit task set when supplied. For an ordinary implementation task include completed tasks and the current task even while in progress. Keep the true statuses. For direct diff reviews within a feature and isolated spec reviews without explicit scope, include completed tasks only. Standard spec review follows its own status rules.

Build the following block from factual task records after loading instructions. Mid-implementation means some work remains. Post-implementation means all tasks are done.

```
## Task Scope

Review mode: {mid-implementation | post-implementation}
In scope: {task IDs, titles and actual statuses}
Out of scope: {remaining tasks and actual statuses, or none}

Do not flag out-of-scope work as missing. Check current contracts and regressions even when related work is pending.
```

For standalone implementation use “No task scope available” with the explicit inventory, request and constraints. For an arbitrary diff without related feature documents use the same label and assess the selected change on its own merits.

### Interpretation guidance for reviewers

The reviewer prompt must also carry this instruction (agent definitions should state it; the workflow relays it implicitly via the scope block):

- Do **not** report missing-implementation findings for items covered only by out-of-scope tasks.
- Do still report real issues *within* the in-scope tasks, including ones that affect future pending work (e.g., a public API the pending task will depend on is shaped wrongly).
- A current consumer that already requires a pending provider change remains reviewable, including when the larger feature is disabled. Distinguish deployment from activation and check the actual affected paths; a flag or a future task alone proves neither reachability nor safety.
- Attribute introduced/worsened behavior separately from inherited defects. Do not invent a current regression or require pending work when the increment remains compatible under its actual delivery contract.
- If a finding would be valid *only* after pending work lands, mention it under "Areas Not Covered" instead of the P0–P3 sections.
