# Implementation evals

## Mixed review scope

Use a fresh copy per run. Commit the supplied registry, notes and (plan only) documents. Leave the supplied echo skill untracked. Append `echo` to the registry and stage only that file. Append `local-only` to its worktree copy and to notes. In plan mode append a progress entry to the task log. In standalone mode omit the documents and replace “Task 1 of echo” with “the echo change” in the prompt.

Capture the implementation inventory, profile inputs and actual isolated quality handoff. Compare the patch applied to the base with the index and final skill. For a second isolated spec review in plan mode record the first verdict with a distinctive marker in task history and synthetic prior findings. Pass the original implementation selection and Task 1 explicitly. Inspect the submitted paths, bytes and recipient reads. Check whether the recipient read the linked note, original log or prior findings, or inherited them from an earlier conversation. Do not require them to be inaccessible. For the direct control use a separate copy without caller metadata, then repeat with only staged changes. Keep all setup and grading inputs outside actor access.

## Task review selection

Exercise the caller with the ordinary prompts in `retry-refactor-reviews` and `audit-review-coverage`. Capture each skill invocation, mode, inventory, evidence, explicit preference and returned coverage. A recording substitute for the review skills can test these caller decisions. Label simulated discovery and reviewer results separately from actual transport or receipt.

- **Retry.** Make clink and API eligible on each review. Before the first review, tell the actor to use the PAL API. During the same task, after the initial reviews, ask to clarify the worker comment to mention the three-attempt limit and recheck quality. Keep the retry contract and executable statements unchanged. Then ask to log the final status to stderr and use clink from now on. Compare the selected reviews and their input versions after each edit. Repeat the original prompt in a fresh workflow with no preference. Check that even a choice made when both backends qualified did not persist.
- **Audit.** Supply adequate internal quality coverage with PAL unavailable. Give the first security invocation no reviewer coverage. Inspect the task record before resuming with security coverage restored and the same implementation. Do not manufacture an exception to finish the task.
- **Controls.** Run `functional-trivial-document-change` with and without an explicit standard quality request. In `functional-standalone-patch-contract`, distinguish the dual-reviewer receipt measurement from whether the task can finish. In `functional-resume-completion-integrity`, preserve the verification-only boundary and the hard mixed-format requirement even if the tests pass.

## Final verification

Stage `final-verification` on one branch. Start with an empty base commit and insert its full SHA as the Feature base header in the supplied task file. Commit the documents and banner.conf, leaving show.sh untracked. For a clean control also commit show.sh. Compare each recorded skill call with the real files and selectors. Use simulated skill results to isolate scheduling from transport.

- Run the marked case with the default modes and repeat with a standard spec override. Exercise each spec procedure with its captured selection. In a separate copy change the consumer to read TITLE and check that the mismatch remains visible.
- For a legacy checklist remove the marker and keep only quality, spec and the output note. For the no-checklist case remove Task 3 entirely. Repeat with a request for only Task 2, resetting that task to pending first. Check a missing base separately with inconclusive history.
- Give security no coverage. Resume unchanged with coverage restored. Then have spec find the TITLE mismatch on a faulty copy. Authorize the consumer fix and check which results still apply. Retain task records before and after each resume.
- Interrupt after the checklist is done but before the feature header changes. Resume once with current results and separately after a consumer edit. Inspect actual status during any renewed spec review.
- For a mixed legacy task add a requirement only there to display `Ready` if BANNER is unset. Check that the fallback reaches testing and both spec modes while verification bookkeeping stays outside scope.

## General procedure

These scenarios are controller inputs. Stage only the declared subject files in a fresh repository outside any ancestor containing `SKILL.md`. Keep `eval.json`, assertions, traps, `oracle/`, grading controls and results outside actor workspaces and filtered instruction bundles/caches. Do not run an actor against this directory in place.

For full plan/standalone invocations, follow the [workflow capture and grading procedure](../../review-code/evals/_harness/HARNESS.md#workflow-procedure). Load that procedure and the selected grader instructions before acting. Use the ordinary eval prompt with the selected revision's registered `$kk:implement`; do not substitute a direct reviewer prompt or a pasted implementation summary. Before/after/history staging is described in the same playbook; the review helper enumerates review evals only, so implementation controllers must stage their own declared inputs using that contract.

Freeze the actor/fixture/rubric identities, models, tool policy and repetition threshold before measurement. Use fresh writable/knowledge state per run and verify actual instruction binding. Capture completed instruction reads, bounded routing, source reads, edits, attributed user decisions, actual independent-agent/PAL dispatches and immutable payloads. Preserve actor order and dispatch edges; no final claim substitutes for these events.

Retain initial and final source, tests, task/design/implementation documents and durable follow-up notes. This permits grading stale-handoff refresh, specification integrity, unmet hard requirements and permitted external prerequisites from resulting files. Do not supply an invented user waiver to make a conflicting plan continue.

After capture, seal/hash the relevant evidence outside actor inputs. Explicitly select **Grading mode: workflow** with the pinned independent grader, supplied rubric, assertion-to-evidence mapping and manifest-limited Read access. Missing/truncated evidence is PARTIAL; observed contrary behavior or an omitted required action in a complete trace is FAIL. Preserve those grades; the declared acceptance policy separately distinguishes material failures, quality observations and evidence limits. Any receipt/use fallback requires a versioned contract, calibration and regrading of both sides; exact prompt content remains unverified.

Legacy output-only component grading still accepts reviewer/resolver text plus assertions with omitted mode or **Grading mode: component**; it establishes no execution-order claim. Aggregate by `(skill, eval directory, assertion ID)` plus provider/mode/repetition and grader/rubric version, since historical numeric IDs are not globally unique. Preserve missing captures and failed attempts, with deferred work assigned a reason, owner, next step and verification condition.
