---
name: implement
description: |
  TRIGGER when: user asks to implement, fix, build, or work on something — whether from a
  docs/feat/wip plan OR a standalone task (bug fix, GitHub issue, one-off change).
  Examples: "work on task 1", "fix this bug", "implement feature X from the issue".
  Provides structured execution with profile detection, dependency handling, review checkpoints.
---
<!-- codex: tool-name mapping applied. See the kk Codex bootstrap instructions -->

# Implementing Work

**Start with instruction reads.** After loading this entry, read all shared protocols below and the selected mode procedure before any repository search or document read. Complete the profile-loading checkpoint before investigation, tests or edits. Only the bounded routing inspection below may inspect content earlier.

## Conventions

- **Read capy knowledge base conventions** at [shared-capy-knowledge-protocol.md](shared-capy-knowledge-protocol.md).
- **Always read change context** at [shared-change-context.md](shared-change-context.md), including when no profile matches. It defines the factual record used before editing and refreshed for independent review.
- **Read the scope protocol** at [shared-review-scope-protocol.md](shared-review-scope-protocol.md). Both modes supply an explicit implementation inventory to review.
- **Read profile detection** at [shared-profile-detection.md](shared-profile-detection.md). When the sub-task's target files activate a profile that contributes an `implement/` subdirectory (e.g., `../../profiles/k8s/implement/`), its `index.md` lists per-task gotchas the skill must consult BEFORE writing. See Step 2.

## Modes

Two modes, determined automatically: **plan mode** when the user references a docs/feat/wip feature or task number; **standalone mode** otherwise (bug fix, GitHub issue, one-off change). When ambiguous, ask.

- **Plan mode:** Read [plan-mode.md](plan-mode.md) for entry, iteration, and completion procedures.
- **Standalone mode:** Read [standalone-mode.md](standalone-mode.md) for entry procedure.

Both modes share preparation and investigation. Plan mode routes final verification separately from ordinary implementation.

## Required Outputs

After each execution + review cycle, verify all outputs:

- [ ] Implementation addresses intended outcomes, preserved contracts and hard task/delivery requirements
- [ ] Verification/tests pass for the claimed scope; unverified conditions are explicit
- [ ] Each required review completed with mode, candidate, outcome and coverage recorded separately. Each skip has a reason. Later corrections have verification evidence.
- [ ] Refreshed context and evidence supplied to review; findings resolved or permitted follow-up recorded durably
- [ ] Code completion distinguished from release/migration/activation conditions
- [ ] New project conventions indexed as `kk:project-conventions` (skip if none established)
- [ ] (Plan mode only) Completed task marked `done` in `tasks.md`. Only Completion closes the feature.

**Indexing ownership.** Each review skill indexes its own findings. Only index new non-obvious project conventions here.

### Review mode and backend

Default to isolated review. Honor an explicit standard-mode override within its stated scope. Standard review stays in session without PAL or delegation. Never silently switch modes.

The task selection below covers the three diff reviews. When the plan calls for `$kk:review-spec`, keep its separate workflow and existing `$kk:review-spec:isolated` invocation. It uses no PAL backend.

Pass the user’s latest explicit backend choice (clink or API) to each isolated diff review in this workflow, including later tasks and corrections. Update it when the user chooses directly or through a review. Honor any stated limit on an override, then return to the prior preference. Each review discovers availability anew, reports an unavailable preference and keeps its roster, conversations and findings local. A default or sole available backend creates no preference. A new workflow inherits none.

## Workflow

**Mandatory order — instructions before action.** The flow below is strictly sequential. Load this skill, the selected mode procedure, shared protocols and every resolved profile instruction before source/requirement investigation, edits (including task-status edits), tests or implementation decisions. Entry procedures collect minimal task/file metadata solely to select scope and profile guidance; they do not analyze requirement prose. After basic instructions load, the sole early-content exception is routing for a declared detection or conditional-load predicate: inspect at most approximately 16 KiB per candidate file, log the predicate/path, and conservatively load an instruction when its conditional is undecidable within that bound. Routing permits no behavioral analysis, full-diff read, findings, edits or tests.

**Phases:** load basic instructions and scope metadata → detect profiles and load their content → investigate requirements/source and establish change context → run either final feature verification or ordinary implementation, verification and task reviews → assess completion. Detailed investigation has one entry point in Step 2.

## The Process

### Step 1: Load Instructions and Mode Context

Read the shared protocols in Conventions, determine mode (see §Modes), then read the appropriate mode file and follow its entry procedure:

- **Plan mode:** Read [plan-mode.md](plan-mode.md) — locates the feature documents and selects task/target metadata for routing.
- **Standalone mode:** Read [standalone-mode.md](standalone-mode.md) — selects request/target metadata without investigation.

After completing the mode's entry procedure, continue with Step 2.

Scope routing returns filenames/metadata only. For symbol lookup use a filename-only search (`Grep` with `output_mode: files_with_matches`, or `rg -l`), never matching source lines. In plan mode extract only the metadata specified by the mode procedure. Never read all of `tasks.md` as metadata, even when short. If a target is unclear, route a conservative file list.

### Step 2: Execute

1. **Detect and load profiles.** Run `shared-profile-detection.md` against candidate target filenames and any diff-so-far, however small the task. Read every Known profiles detection rule in a batch before choosing active profiles. Reconcile the set/count of returned rule-file paths against all expected paths, not the set of matching profiles: a nonmatching rule still must be read, never inferred from an extension. Resolve the plugin root from the loaded skill location (parent of `skills/`) or the hook-exported root; do not use profile-directory discovery as a substitute for the Known profiles list. For each active profile, read `../../profiles/<name>/implement/index.md`; ENOENT means no implement guidance for that profile. Read every always-load, matching and conservatively selected instruction. An index or requested read alone is not a loaded checklist. The next action after those returns is to emit the checkpoint below, naming returned paths and each conditional decision. No investigation may share a call with these instruction reads or precede that checkpoint. A failed/missing read keeps this gate closed; an empty profile set skips content loading, never detection.

   ```text
   Instruction-loading checkpoint:
   - Shared protocols and selected mode: [returned paths]
   - Detection rules: [expected and returned paths reconciled]
   - Active profiles and implement instructions: [returned paths; conditional decisions]
   - Unread required instructions: [none, or stop and resolve]
   ```
2. **Load applicable dependency instructions.** For an introduced/changed dependency — import, version, unfamiliar call, Kubernetes API, CRD, Helm chart/dependency or container image — apply `$kk:dependency-handling` before writing the call. Use its lookup cascade and the active profile's `overview.md`; do not guess signatures or configuration. Revisit this gate if investigation discovers a dependency change.
3. **Investigate and establish change context.** This is the common investigation entry point for both modes. First load full requirement context: in plan mode read the entire `tasks.md`, `design.md` and `implementation.md`; in standalone mode examine the request and any referenced issue (`gh issue view`). Search the mode's declared Capy sources for relevant context, even for trivial work. Then read relevant source/current diff, trace affected entry points and unchanged callers through state and response contracts, and reproduce the problem where useful. Apply the shared change-context contract: establish intended outcomes and their authority, preserved behavior, actual scope/baselines and applicable delivery constraints before implementation edits. On resume, compare current repository state with earlier context and supersede stale evidence. If requirement loading or source exploration adds a target or reveals a new profile/conditional, pause that investigation to re-detect and load its guidance before proceeding.

   Check whether the proposed approach satisfies the requirement and delivery policy. A concrete conflict requires the affected flow, trade-off and smallest viable alternatives before dependent edits; pending future work is no excuse for breaking a current flow. If explicit requirements conflict and no existing accepted decision settles them, record the alternatives as **proposals** and stop dependent edits until the user resolves the conflict. Do not invent document precedence, label your preferred interpretation an accepted decision, or weaken one requirement merely because the alternative preserves compatibility. Reuse actual accepted decisions and authorization; choices within those requirements create no new approval gate. State a brief approach for non-trivial work. Keep trivial changes proportionate, without irrelevant release gates or duplicate tests.

   **Check the proposed resolution against a concrete boundary case.** For each conflicting condition, compare the outcome it requires with what the alternative would do. If the alternative permits an outcome an explicit condition forbids, it changes that requirement. In particular, replacing an unconditional guarantee/rejection with conditional or best-effort behavior is not merely an interpretation, even when it satisfies another hard requirement. Record that counterexample and wait for an actual user decision before dependent edits; saying the alternative “honors both” or assigning precedence to a document is not authorization.

   **Before the first edit**, including progress updates, record the full starting commit and relevant staged, unstaged and untracked state. On a branch with no commits yet, record that instead and treat the files already present as the starting state. Preserve recoverable before-images of permitted dirty targets before changing them, including newly discovered targets. Identify any unfinished implementation already present. On resume keep the original baseline and verify ownership against the earlier record. Save the baseline and evidence references in plan execution context or the standalone conversation.

   **Plan mode:** Apply [Feature base and task routing](plan-mode.md#feature-base-and-task-routing) now. For an ordinary task set it to `in-progress` and use its **Execution context**. For feature verification follow that procedure through Completion **instead of** the remaining implementation and verification steps and the ordinary task review cycle. Standalone context remains conversational unless material work must be deferred.
4. **Implement.** Follow the established requirements and plan, if present. An observation or passing test does not authorize rewriting a requirement. Keep task/subtask progress accurate as work completes.
5. **Verify outcomes.** Invoke `$kk:test` and load its resolved instructions before running verification; running a test command alone does not execute that skill's workflow. Use relevant focused checks for intended behavior, preserved contracts and applicable compatibility cases. Record commands, actual results, baselines and limits. Green tests support only the scenarios exercised; they do not prove deployment readiness.

### Step 3: Report and Review

1. **Refresh the review context.** After edits, fixes or resume, build the scope protocol’s implementation inventory from the recorded start and actual current state. Pass it explicitly to each review workflow, including standard overrides. Give routing only original names, change kinds and selectors. Make the matching patch, before-images, candidate snapshots and factual context available for investigation after instruction loading. Never stage changes for review or reconstruct a failed read from memory.

   Refresh the requirements, baseline identities, attributed test results and unknowns. Include done, current and pending tasks with actual statuses in plan mode. In standalone mode supply the request and its constraints without requiring plan documents. Keep earlier verdicts, reviewer advice and implementation history out of the handoff.
2. **Select initial task reviews.** Default to one round per plan task or standalone request. Assess each row independently against the actual change. Require the review if requested, applicable or uncertain. A spelling fix in non-operative prose can skip all three after the usual preparation and verification. Shipped Markdown instructions can change behavior.

   | In order | Run when |
   | --- | --- |
   | Quality — `$kk:review-code` | Implementation code, executable instructions or runtime configuration changed. |
   | Behavior — `$kk:review-behavior` | Outcomes, state, compatibility or operations could change, including through a refactor. |
   | Security and privacy — `$kk:review-security` | Access, trust, data handling, dependencies or privileges could change, including new logging. |

   On resume, compare current inputs with the latest reviewed or verified version. Reuse matching evidence and finish outstanding reviews. Updating the review log alone invalidates none. Apply initial selection to new requirements and the correction rule below to fixes within the existing task, whether continuing or resuming.

   Invoke the selected diff reviews sequentially in table order on the same candidate **before applying fixes**. Use `--isolated` unless overridden. Follow each skill’s full workflow, reading its entry and selected procedure explicitly if there is no invocation tool. Give each the same factual scope and refreshed evidence. Leave delegation, evidence requests and PAL calls to that skill.

   Record each result in the task’s Execution context or standalone report. Distinguish completed reviews (mode, candidate, verdict and limits), justified skips and incomplete reviews (gap and next action). Adequate internal coverage can stand without PAL. A failed or withheld review with no adequate coverage stays open even if another review passed.

3. **Verify corrections directly.** Check findings against the requirements, reconcile overlapping fixes and refresh the inventory. Inspect the correction and rerun affected checks. Keep the original review result and record the corrected version, what you verified and how it resolves each material finding. Even a serious defect can have a directly verifiable fix.

   Run newly applicable reviews (such as security for new logging) and honor explicit rerun requests. Repeat an affected review when a fix materially changes the approach, introduces consequential risk outside prior coverage or leaves material uncertainty that direct checks cannot resolve. Before each such repeat, explain what risk remains beyond the checks. Select only the affected review types, supplying the full refreshed scope and the relevant facts without prior judgments.

   Otherwise count the review and verified correction together as current, including on resume. Proceed to completion without seeking a fresh `APPROVE`. Apply this rule after every round. Minor suggestions alone never start another round.
4. **Assess completion.** Keep the task open while any applicable or requested review is incomplete or material acceptance evidence is missing. Report requirement coverage, verification and individual review outcomes separately from release, migration or activation conditions. A known unmet hard task or delivery requirement prevents completion unless explicit user authorization changes it or accepts an exception. Record the source, rationale and prerequisites. An external prerequisite may outlive code completion only when consistent with the agreed contract. Describe release readiness as conditional or unknown.

   Record every deferred material action durably with owner (or explicitly unassigned), reason, concrete next action and verification condition: the current task's Execution context in plan mode; existing tracking or a concise repository-local review note in standalone mode. A final-chat caveat alone is insufficient. Only then mark the plan task `done` if the contract and all **Required Outputs** are satisfied; otherwise keep required work open. Do not continue with incomplete outputs.

### Step 4: Continue (plan mode only)

Follow the iteration procedure in [plan-mode.md](plan-mode.md) — move to next task, repeat Steps 1–3.

### Step 5: Complete (plan mode only)

Follow [Completion](plan-mode.md#completion) to consume current final verification results, reflect and close the feature.

## When to Stop and Ask for Help

**STOP executing immediately when:**

- An external blocker cannot be resolved within the authorized scope
- (Plan mode) Plan has critical gaps preventing starting
- You don't understand a requirement or instruction is ambiguous
- Verification fails repeatedly

Ask for the missing decision or capability rather than inventing a requirement. Continue independent authorized work while dependent work waits; ordinary fixable test failures should be corrected and reverified.

## When to Revisit Earlier Steps

**Return to Step 1 when:**

- Partner updates the plan or clarifies the problem
- Fundamental approach needs rethinking

**IMPORTANT! Don't force through blockers** — stop and ask.

## Remember

- Review plan critically first
- Follow the agreed plan; record explicit authorization for any requirement change
- Don't skip verifications
- Honor applicable skills and the plan’s explicit review requirements.
- Between batches: just report and wait
- Stop when blocked, don't guess
