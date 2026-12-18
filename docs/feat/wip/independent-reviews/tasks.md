# Tasks for independent reviews

> Design: [design.md](design.md)
> Implementation: [implementation.md](implementation.md)
> Issue: [#169](https://github.com/serpro69/agentstakk/issues/169) · [Consolidated findings](findings.md)
> Status: pending
> Created: 2026-12-18
> Feature base: record the full SHA before the first implementation edit
> Not Doing: comprehensive invocation, generic prompt routing, cross-skill verdict, parallel review orchestration, PAL upgrade, new selection engine, blanket profile content, quality profile rename, spec methodology changes, certification or compliance audit

Apply the [working agreements](implementation.md#working-agreements) throughout. Keep observations, limitations and deferred actions in each task's Execution context. These are the revised task numbers. For the original review numbering see the [finding dispositions](findings.md).

## Task 1. Centralize discovery for existing callers

- **Status:** pending
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** Task 2
- **Docs:** [Centralize discovery for existing callers](implementation.md#1-centralize-discovery-for-existing-callers)

- [ ] 1.1 Remove API-first copies in both review entry points and the code shortcut. Keep the shared preference unchanged in this task.
- [ ] 1.2 Check that existing discovery still runs once and design evidence stays document-only.

## Task 2. Review an active profile with no quality phase

- **Status:** pending
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** Task 1, Task 3, Task 4, Task 5
- **Docs:** [Review an active profile with no quality phase](implementation.md#2-review-an-active-profile-with-no-quality-phase)

- [ ] 2.1 Handle an absent quality phase in `select_sources`, `checklist_entries`, direct reads, the packet guide and profile resolver.
- [ ] 2.2 Exercise `PROJECT`, a mixed profile, an unreadable selection and a broken index in `test/review_instructions_test.py`. Run `bash test/test-review-instructions.sh`.

## Task 3. Select the backend once

- **Status:** pending
- **Depends on:** Task 1
- **Size:** M
- **Can run in parallel with:** Task 2, Task 4
- **Docs:** [Select the backend once](implementation.md#3-select-the-backend-once)

- [ ] 3.1 Implement clink preference and the optional API choice in `skills/_shared/external-review-invocation.md`. Align the two isolated callers and amend ADR 0011.
- [ ] 3.2 Update `external-api-available` and API-failure fixtures. Check both choices, a single eligible backend, the existing roster rules and no runtime fallback.

## Task 4. Forward the isolated flag

- **Status:** pending
- **Depends on:** Task 1
- **Size:** S
- **Can run in parallel with:** Task 2, Task 3, Task 5
- **Docs:** [Forward the isolated flag](implementation.md#4-forward-the-isolated-flag)

- [ ] 4.1 Handle `--isolated` in `skills/review-code/SKILL.md` and forward the existing Claude shortcut without duplicating the process.
- [ ] 4.2 Compare flag and shortcut on the same range. Verify Codex argument handling and unchanged standard mode.

## Task 5. Explain the backend change

- **Status:** pending
- **Depends on:** Task 3
- **Size:** M
- **Can run in parallel with:** Task 2, Task 4
- **Docs:** [Explain the backend change](implementation.md#5-explain-the-backend-change)

- [ ] 5.1 Update both plugin READMEs and `docs/user-guide/{skills,mcp-servers}.md` for the preference, lifetime and receipt trade-off.
- [ ] 5.2 Compare both hosts’ examples and design-review mode syntax with the workflows. Ship the policy and documentation together.

## Task 6. Protect every handoff

- **Status:** pending
- **Depends on:** Task 2, Task 4, Task 5
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Protect every handoff](implementation.md#6-protect-every-handoff)

- [ ] 6.1 Apply the shared handoff rules to internal, clink and API requests in both existing isolated paths, including evidence additions and continuations.
- [ ] 6.2 Capture actual outgoing arguments and referenced bytes with synthetic values in deleted lines, source and follow-ups. Check redaction, withheld evidence, source mapping, reports and indexing.
- [ ] 6.3 Seed earlier findings in `tasks.md`. Verify factual context survives without the verdict and deliberate exposure as a target cannot corroborate affected claims.

## Task 7. Extract the standard review procedure

- **Status:** pending
- **Depends on:** Task 6
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Extract the standard review procedure](implementation.md#7-extract-the-standard-review-procedure)

- [ ] 7.1 Extract `skills/_shared/diff-review-process.md` from the existing quality process. Update direct reads, the packet `COMMON` list and entry point.
- [ ] 7.2 Compare loaded instructions for both paths and verify the combined standard review still detects the retry defect.

## Task 8. Separate the isolated quality responsibility

- **Status:** pending
- **Depends on:** Task 7
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Separate the isolated quality responsibility](implementation.md#8-separate-the-isolated-quality-responsibility)

- [ ] 8.1 Narrow `skills/review-code/review-isolated.md`, `agents/code-reviewer.md` and the shared API code branch to the selected criteria. Keep this intermediate state unpublished.
- [ ] 8.2 Exercise a missing criterion and a staged snapshot. Verify source checks, omitted-review disclosure and independent quality guidance.

## Task 9. Split standard behavior and quality

- **Status:** pending
- **Depends on:** Task 8
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Split standard behavior and quality](implementation.md#9-split-standard-behavior-and-quality)

- [ ] 9.1 Move `functional-review.md` directly to `skills/review-behavior/` and add the standard entry. Register the optional phase, local shared links, word budget and generated-copy check.
- [ ] 9.2 Remove functional obligations from the quality entry, process and packet helper. Verify both quality modes retain security checklists and label their scope.
- [ ] 9.3 Check a matched profile without a behavior phase, a populated fixture and the no-spec path. Verify one investigation entry and no PAL calls.

## Task 10. Decide whether to proceed

- **Status:** pending
- **Depends on:** Task 9
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Decide whether to proceed](implementation.md#10-decide-whether-to-proceed)

- [ ] 10.1 Record matched inputs before running `functional-retry-lifecycle` on the last combined standard entry and focused behavior candidate on both hosts.
- [ ] 10.2 Compare actual returned instructions including detection, outcomes, duration and available tokens. Apply the decision rule before new isolated routes. Record evidence and any corrective comparison here.

## Task 11. Reuse the isolated quality process

- **Status:** pending
- **Depends on:** Task 10
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Reuse the isolated quality process](implementation.md#11-reuse-the-isolated-quality-process)

- [ ] 11.1 Extract `skills/_shared/isolated-diff-review.md` from the working isolated quality process. Retain the role, method and coverage in its caller.
- [ ] 11.2 Compare staged and unsupported-claim cases before and after extraction. Confirm filtering, source verification, partial results and accurate attribution.

## Task 12. Run isolated behavior review

- **Status:** pending
- **Depends on:** Task 11
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Run isolated behavior review](implementation.md#12-run-isolated-behavior-review)

- [ ] 12.1 Add `agents/behavior-reviewer.md`, the isolated skill binding and `commands/review-behavior/isolated.md`.
- [ ] 12.2 Check both invocation forms and generated agent paths. Exercise conflicting staged and worktree versions, historical evidence and filtered payloads for both backends.

## Task 13. Keep the recovery control in both reviews

- **Status:** pending
- **Depends on:** Task 12
- **Size:** M
- **Can run in parallel with:** Task 14, Task 15
- **Docs:** [Keep the recovery control in both reviews](implementation.md#13-keep-the-recovery-control-in-both-reviews)

- [ ] 13.1 Move the functional cases to `skills/review-behavior/evals/`. Retarget live prompts, agent names and checkpoints while preserving expected outcomes.
- [ ] 13.2 Extend the existing staging helper, its test and guide. Run the review staging and functional tooling checks. Verify oracle separation and historical tags.
- [ ] 13.3 Run `functional-justified-recovery` separately through both skills. Grade 11.4 on quality suggestions and the full recovery trace on behavior.

## Task 14. Assess security and privacy in session

- **Status:** pending
- **Depends on:** Task 12
- **Size:** M
- **Can run in parallel with:** Task 13
- **Docs:** [Assess security and privacy in session](implementation.md#14-assess-security-and-privacy-in-session)

- [ ] 14.1 Add `skills/review-security/SKILL.md`, the threat and data-flow procedure, and its optional phase registration. Align the stale security-skill reference in `skills/review-architecture/SKILL.md`.
- [ ] 14.2 Use the tenant-boundary case, downstream disclosure and redacted control. Check actual consequence, safe reporting, absent guidance and no sibling method loading.

## Task 15. Assess security and privacy independently

- **Status:** pending
- **Depends on:** Task 14
- **Size:** M
- **Can run in parallel with:** Task 13
- **Docs:** [Assess security and privacy independently](implementation.md#15-assess-security-and-privacy-independently)

- [ ] 15.1 Bind `agents/security-reviewer.md` and `commands/review-security/isolated.md` to the shared isolated process. Verify the generated Codex agent.
- [ ] 15.2 Check actual outgoing evidence, no-edit requests and independent conversations. Retain a supported finding beside denied evidence without claiming corroboration.

## Task 16. Pass the actual implementation into review

- **Status:** pending
- **Depends on:** Task 13, Task 15
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Pass the actual implementation into review](implementation.md#16-pass-the-actual-implementation-into-review)

- [ ] 16.1 Carry the task’s actual paths, selectors and permitted contents through `skills/implement/` and `skills/_shared/review-scope-protocol.md`. Keep direct defaults unchanged.
- [ ] 16.2 Exercise staged registration, untracked skill, bookkeeping and an unrelated edit in both modes. Check routing and reviewer contents, including a second review after recording a verdict.

## Task 17. Select and refresh task reviews

- **Status:** pending
- **Depends on:** Task 16
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Select and refresh task reviews](implementation.md#17-select-and-refresh-task-reviews)

- [ ] 17.1 Update `skills/implement/SKILL.md` outputs and review checkpoints for conditional, sequential selection and explicit workflow preference reuse.
- [ ] 17.2 Revise `functional-trivial-document-change` assertion 10.5. Check an uncertain refactor, a privacy-sensitive change, user overrides, preference lifetime and review refresh after a correction.

## Task 18. Execute final verification once

- **Status:** pending
- **Depends on:** Task 17
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Execute final verification once](implementation.md#18-execute-final-verification-once)

- [ ] 18.1 Mark final verification and generate six separate steps in `skills/design/{idea-process.md,example-tasks.md}`.
- [ ] 18.2 Add feature-base recording, legacy recognition and the final path in `skills/implement/{SKILL.md,plan-mode.md}`. Have Completion consume the verified results.
- [ ] 18.3 Check direct commits, pending work, clean-worktree review, a missing legacy base and resume. Inspect the filtered final task evidence for prior verdicts. Verify no duplicate task review, test or documentation cycle.

## Task 19. Publish the migration guidance

- **Status:** pending
- **Depends on:** Task 18
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Publish the migration guidance](implementation.md#19-publish-the-migration-guidance)

- [ ] 19.1 Update user and contributor guides and `instructions/behavior.md` to document the changed quality guarantee, optional phases and distinct caller responsibilities.
- [ ] 19.2 Check both hosts’ invocation examples and generated instructions. Confirm there is no special rule for generic prompts.

## Task 20. Final verification

- **Kind:** final-verification
- **Status:** pending
- **Depends on:** Task 19
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Verification plan](implementation.md#verification-plan)

- [ ] 20.1 Run `/kk:test` for the selected cases and repository checks. Record the revision, coverage, instruction volume, costs and limits.
- [ ] 20.2 Run `/kk:document`, `make docs-build` and the feature link check. Confirm ADR and migration guidance agree.
- [ ] 20.3 Run the candidate `/kk:review-code` on the complete feature with Agent Skills, Python, Go and shell context. Check quality and generated parity.
- [ ] 20.4 Run the candidate `/kk:review-behavior` across the feature. Check caller selection, baselines, retry preservation and failure handling.
- [ ] 20.5 Run the candidate `/kk:review-security` across the feature. Check both transports, privacy, isolation and no-edit boundaries.
- [ ] 20.6 Run `/kk:review-spec` against all feature documents. Record conformance and outstanding material gaps.
- [ ] 20.7 Resolve blockers, repeat affected checks and record durable follow-up with ownership. After acceptance, move the feature to `docs/feat/done/` and fix active references. Keep the verified split together for release.

## Dependency Graph

```text
1 -> 3
1 -> 4
3 -> 5
2 + 4 + 5 -> 6 -> 7 -> 8 -> 9 -> 10 -> 11 -> 12
12 -> 13
12 -> 14 -> 15
13 + 15 -> 16 -> 17 -> 18 -> 19 -> 20
```
