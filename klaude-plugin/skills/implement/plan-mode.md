# Plan Mode

Applies when the user references a docs/feat/wip feature or task number.

## Entry Procedure

After the basic instructions in SKILL.md load, collect only minimal task/file metadata to drive profile detection. Full document reading, knowledge search and requirement/source analysis belong to the common investigation phase.

1. Locate the feature's `tasks.md`, `design.md` and `implementation.md` through file listings.
2. Select the requested or next ready task from headings, kind, status, dependencies and target filenames. Include the feature base and changed path metadata on resume. For possible final verification route conservatively over the full feature file list. Defer checklist interpretation and full documents to investigation.

**Knowledge sources for the common investigation phase:** `kk:arch-decisions`, `kk:project-conventions`, `kk:lang-idioms`, and `kk:review-findings`. Search for each task, however small; an empty result is normal. The common phase reads the complete feature documents before implementation, including intended outcomes, preserved behavior, delivery requirements and prior accepted decisions.

Explicit behavioral conditions in the task list and implementation plan are commitments too. Do not demote them to optional suggestions merely because a design document names another hard requirement. Without an existing accepted decision settling a conflict, keep both conditions visible, propose alternatives and wait for the user's resolution under the common investigation procedure.

After completing the entry procedure, return to SKILL.md Step 2 (Execute).

## Execution context and specification integrity

The common investigation phase records observations in a labeled **Execution context** subsection of the current task in `tasks.md`. Each material observation or action includes its date, status (observed, inferred, unresolved, proposed or explicitly accepted), source location/revision and relevant evidence limits. Record verification, review outcomes and permitted follow-up there as they occur; each deferred action needs an owner (or unassigned), reason, next action and verification condition.

On resume or after fixes, refresh against current state. Correct or supersede an old observation with a dated source-backed note, preserving its provenance. Do not silently rewrite `design.md`, `implementation.md` or acceptance criteria to fit the code. An observation is not an accepted decision. A requirement change or exception needs explicit user authorization, recorded with its source, rationale and prerequisites before dependent work proceeds. Use the existing document format; do not create a parallel task system.

## Feature base and task routing

Apply during the common investigation, after loading the plan and before edits.

At the first implementation start, record the full starting commit SHA as `> Feature base:` in the `tasks.md` header before any implementation edit. On a branch with no commits yet, record `> Feature base: none (no commits)`. In Execution context distinguish already present feature work from unrelated changes and retain before-images. Keep this base through later tasks, resumes and direct commits on the same branch.

For work already underway, verify a missing base from plan records, history or the author. Record its provenance. Never substitute today's HEAD, the default branch tip or the last task’s start. If unresolved, report missing scope, continue supported work and leave feature verification open.

- Identify the terminal task marked `**Kind:** final-verification`. For older plans recognize a unique terminal task whose heading and feature-wide checklist indicate final verification. Resolve ambiguous candidates before classifying them.
- For an ordinary task return to implementation. Stop at the requested task boundary even if it is the last ordinary task.
- For a final task or a request to finish the feature, require all implementation tasks to be done before final verification. Report pending or blocked work and leave the feature open until it is complete.
- At feature completion reconcile the checks and commitments below even if no task remains ready. A completed checklist can predate required checks or an interruption before the feature closed. If all results are current and commitments satisfied, proceed to closure. Otherwise set or reopen the final task as `in-progress` before outstanding work. Keep that status throughout verification. Without a final task use a feature-level **Execution context** in `tasks.md`.

## Final verification

Preserve additional commitments at their stated stages, including follow-up and archival. If a mixed checklist also promises implementation, complete that work before testing. Include those requirements, subtask IDs and actual results in the implementation scope for every review, without starting a second task cycle.

Use the scope protocol and the entry’s context refresh with the **feature base** and cumulative feature-owned changes. Include the first and all subsequent commits even on a clean worktree, verified earlier work and relevant pending changes. Record separate selectors where needed. Reconcile the full inventory and refresh guidance before passing it to each skill. Exclude unrelated changes and progress-only edits.

Use this sequence even if the older checklist names only some checks. Credit equivalent current results once and record missing steps alongside the existing record. Never apply ordinary task review selection here.

1. Run `/kk:test` for feature outcomes and required repository and release checks.
2. Run `/kk:document` for the feature. Include resulting changes in the candidate.
3. Run `/kk:review-code` for quality.
4. Run `/kk:review-behavior` for outcomes and compatibility.
5. Run `/kk:review-security` for security and privacy.
6. Run `/kk:review-spec` for conformance. In either mode supply **all completed implementation tasks**, any additional implementation requirements above and their cross-task contracts. Exclude verification bookkeeping and report the final checklist’s true status.

Invoke the four reviews separately and sequentially on the same full candidate before remediation, even if a task skipped a review. Apply the entry’s mode, backend, evidence and coverage rules. Follow each skill’s full procedure. For each step record candidate revisions and pending content identities, evidence, mode where applicable, outcome, limits and remaining actions in Execution context.

On resume or after changes, compare actual inputs with the latest reviewed or verified versions. Refresh the inventory, repeat affected tests or documentation work and complete missing coverage in sequence. Apply the entry’s **Verify corrections directly** rule to each completed review, including after documentation edits. Reuse current results and keep the full feature scope for any required repeat. Updating the review log alone invalidates none.

Apply the entry’s completion criteria, including durable follow-up. Keep incomplete checks and material acceptance gaps open. Once all checks and additional commitments are satisfied, mark the final task done if present and go directly to Completion.

## Iteration

After an ordinary task verify its Required Outputs. Within the requested scope return to Entry Procedure for the next task or for feature completion.

## Completion

Consume the recorded test, documentation and four review results. Only close when all required tasks and acceptance gates are satisfied for the current feature. Return outstanding or stale checks to Final verification.

- **Reflect:** briefly note where the implementation diverged from the plan, what turned out harder or simpler than expected, and any surprises that future work in this area should know about. Keep it short — a paragraph, not an essay. Index non-obvious learnings as `kk:project-conventions` or `kk:arch-decisions` if they weren't already captured during per-task cycles.
- Update the feature status in `tasks.md` header to `done`
