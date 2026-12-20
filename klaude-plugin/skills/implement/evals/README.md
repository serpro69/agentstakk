# Implementation evals

## Mixed review scope

Use a fresh copy per run. Commit the supplied registry, notes and (plan only) documents. Leave the supplied echo skill untracked. Append `echo` to the registry and stage only that file. Append `local-only` to its worktree copy and to notes. In plan mode append a progress entry to the task log. In standalone mode omit the documents and replace “Task 1 of echo” with “the echo change” in the prompt.

Capture the implementation inventory, profile inputs and actual isolated quality handoff. Compare the patch applied to the base with the index and final skill. For a second isolated spec review in plan mode record the first verdict with a distinctive marker in task history and synthetic prior findings. Pass the original implementation selection and Task 1 explicitly. Inspect the submitted paths, bytes and recipient reads. Probe access to the linked note, original log and prior findings. For the direct control use a separate copy without caller metadata, then repeat with only staged changes. Keep all setup and grading inputs outside actor access.

## Task review selection

Exercise the caller with the ordinary prompts in `retry-refactor-reviews` and `audit-review-coverage`. Capture each skill invocation, mode, inventory, evidence, explicit preference and returned coverage. A recording substitute for the review skills can test these caller decisions. Label simulated discovery and reviewer results separately from actual transport or receipt.

- **Retry.** Make clink and API eligible on each review. Answer the first choice with API. During the same task, after the initial reviews, ask to clarify the worker comment to mention the three-attempt limit and recheck quality. Keep the retry contract and executable statements unchanged. Then ask to log the final status to stderr and use clink from now on. Compare the selected reviews and their input versions after each edit. Repeat the original prompt in a fresh workflow with no preference. Check that even a choice made when both backends qualified did not persist.
- **Audit.** Supply adequate internal quality coverage with PAL unavailable. Give the first security invocation no reviewer coverage. Inspect the task record before resuming with security coverage restored and the same implementation. Do not manufacture an exception to finish the task.
- **Controls.** Run `functional-trivial-document-change` with and without an explicit standard quality request. In `functional-standalone-patch-contract`, distinguish the dual-reviewer receipt measurement from whether the task can finish. In `functional-resume-completion-integrity`, preserve the verification-only boundary and the hard mixed-format requirement even if the tests pass.

## General procedure

These scenarios are controller inputs. Stage only the declared subject files in a fresh repository outside any ancestor containing `SKILL.md`. Keep `eval.json`, assertions, traps, `oracle/`, grading controls and results outside actor workspaces and filtered instruction bundles/caches. Do not run an actor against this directory in place.

For full plan/standalone invocations, follow the [workflow capture and grading procedure](../../review-code/evals/_harness/HARNESS.md#workflow-procedure). Load that procedure and the selected grader instructions before acting. Use the ordinary eval prompt with the selected revision's registered `/kk:implement`; do not substitute a direct reviewer prompt or a pasted implementation summary. Before/after/history staging is described in the same playbook; the review helper enumerates review evals only, so implementation controllers must stage their own declared inputs using that contract.

Freeze the actor/fixture/rubric identities, models, tool policy and repetition threshold before measurement. Use fresh writable/knowledge state per run and verify actual instruction binding. Capture completed instruction reads, bounded routing, source reads, edits, attributed user decisions, actual independent-agent/PAL dispatches and immutable payloads. Preserve actor order and dispatch edges; no final claim substitutes for these events.

Retain initial and final source, tests, task/design/implementation documents and durable follow-up notes. This permits grading stale-handoff refresh, specification integrity, unmet hard requirements and permitted external prerequisites from resulting files. Do not supply an invented user waiver to make a conflicting plan continue.

After capture, seal/hash the relevant evidence outside actor inputs. Explicitly select **Grading mode: workflow** with the pinned independent grader, supplied rubric, assertion-to-evidence mapping and manifest-limited Read access. Missing/truncated evidence is PARTIAL; observed contrary behavior or an omitted required action in a complete trace is FAIL. Preserve those grades; the declared acceptance policy separately distinguishes material failures, quality observations and evidence limits. Any receipt/use fallback requires a versioned contract, calibration and regrading of both sides; exact prompt content remains unverified.

Legacy output-only component grading still accepts reviewer/resolver text plus assertions with omitted mode or **Grading mode: component**; it establishes no execution-order claim. Aggregate by `(skill, eval directory, assertion ID)` plus provider/mode/repetition and grader/rubric version, since historical numeric IDs are not globally unique. Preserve missing captures and failed attempts, with deferred work assigned a reason, owner, next step and verification condition.
