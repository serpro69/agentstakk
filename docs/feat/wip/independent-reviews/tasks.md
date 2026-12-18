# Tasks for independent reviews

> Design: [design.md](design.md)
> Implementation: [implementation.md](implementation.md)
> Issue: [#169](https://github.com/serpro69/agentstakk/issues/169)
> Status: pending
> Created: 2026-12-18
> Not Doing: comprehensive invocation, lens router, cross-skill verdict, parallel orchestration, PAL upgrade, new selection engine, blanket profile content, quality profile rename, spec methodology changes, certification or compliance audit

Apply the [working agreements](implementation.md#working-agreements) to every slice. Paths below use the same plugin-relative convention. Keep each task's observations, evidence and remaining actions in its own Execution context as work proceeds.

## Task 1. Choose clink or API for existing isolated reviews

- **Status:** pending
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [External selection](implementation.md#1-choose-the-external-backend-for-existing-isolated-reviews)

- [ ] 1.1 Update mixed-backend and continuation-failure scenarios in `skills/{review-code,review-design}/evals/` → verify an explicit API choice, clink default, sole backend, failed discovery and no switching after failure.
- [ ] 1.2 Change `skills/_shared/external-review-invocation.md` and reconcile both isolated callers and the code shortcut → verify one discovery and only the selected backend, with every eligible CLI attempted once on clink.
- [ ] 1.3 Support `/kk:review-code --isolated` and preserve shortcut scope → verify the staged or explicit candidate reaches the same workflow.
- [ ] 1.4 Amend ADR 0011, plugin READMEs and backend guidance → verify document review keeps its own criteria and standard review makes no external calls.

## Task 2. Review a change with an absent profile phase

- **Status:** pending
- **Depends on:** Task 1
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Optional phases](implementation.md#2-handle-an-active-profile-without-review-guidance)

- [ ] 2.1 Add absent, broken and mixed-phase cases to `test/review_instructions_test.py`. Adjust `select_sources` and `checklist_entries` in `prepare_instructions.py` → verify only a genuinely absent phase contributes no checklist.
- [ ] 2.2 Align the quality packet guide, direct reads, shared detection and `agents/profile-resolver.md` → verify a `PROJECT`-only change still receives generic review and a broken index stops investigation.
- [ ] 2.3 Run `bash test/test-review-instructions.sh` → verify existing mandatory and conditional decisions and source boundaries still hold.

## Task 3. Review behavior in the current session

- **Status:** pending
- **Depends on:** Task 2
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Behavior review](implementation.md#3-run-behavior-review-in-session)

- [ ] 3.1 Add `skills/review-behavior/` and extract the reusable standard workflow into `skills/_shared/diff-review-process.md` → verify a direct invocation follows one investigation sequence with no PAL or agent calls.
- [ ] 3.2 Share the current functional method temporarily, preserving the quality bootstrap and packaging checks → verify both entries can trace the same retry regression before cutover.
- [ ] 3.3 Register the skill and optional phase in shared detection, graph recognition, structure checks and phase conventions → verify a generic review without a specification and a synthetic populated phase through `make plugin-graph`.

## Task 4. Review behavior with independent reviewers

- **Status:** pending
- **Depends on:** Task 3
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Behavior isolation](implementation.md#4-run-behavior-review-in-isolation)

- [ ] 4.1 Extract `skills/_shared/isolated-diff-review.md` from the existing isolated process and adapt the shared PAL code branch → verify exact current-method criteria, candidate snapshots and historical evidence for each reviewer.
- [ ] 4.2 Add `agents/behavior-reviewer.md`, the skill's isolated path and `commands/review-behavior/isolated.md` → verify both invocation forms preserve scope and the generated agent resolves supplied instruction paths.
- [ ] 4.3 Exercise a staged/worktree mismatch and a failed external reviewer → verify the parent checks consequential claims against the correct source and reports the remaining coverage.

## Task 5. Stage the behavior regression suite independently

- **Status:** pending
- **Depends on:** Task 4
- **Size:** M
- **Can run in parallel with:** Task 6, Task 7
- **Docs:** [Evaluation ownership](implementation.md#5-preserve-behavior-evaluations-under-their-new-owner)

- [ ] 5.1 Move functional scenarios into `skills/review-behavior/evals/`, updating prompts, agent names, checkpoints and live grader references → verify retry, compatibility, missing evidence and benign cases still test their original outcomes.
- [ ] 5.2 Extend `skills/review-code/evals/_harness/setup.sh` and its staging test and documentation → verify both suites preserve candidate revisions, history and oracle separation.
- [ ] 5.3 Run `bash test/test-review-eval-staging.sh` and `bash test/test-functional-review-tools.sh` → verify staging and reusable experiment tools without changing historical records.

## Task 6. Review security and privacy in the current session

- **Status:** pending
- **Depends on:** Task 4
- **Size:** M
- **Can run in parallel with:** Task 5
- **Docs:** [Security methodology](implementation.md#6-run-security-and-privacy-review-in-session)

- [ ] 6.1 Add `skills/review-security/SKILL.md` and its threat and data-flow method. Register the skill and optional phase in detection, graph and structure checks → verify generic assessment and only the applicable phase guidance load.
- [ ] 6.2 Add synthetic access-control and downstream disclosure scenarios with a protected control → verify the reviewer explains the affected path, checks mitigations and avoids reproducing private values or inventing legal duties.
- [ ] 6.3 Compare direct review against the quality entry → verify the original security checklists remain available to quality and no sibling review is launched.

## Task 7. Review security and privacy in isolation

- **Status:** pending
- **Depends on:** Task 6
- **Size:** M
- **Can run in parallel with:** Task 5
- **Docs:** [Security isolation](implementation.md#7-run-security-and-privacy-review-in-isolation)

- [ ] 7.1 Add `agents/security-reviewer.md`, bind the security skill to the shared isolated procedure and add `commands/review-security/isolated.md` → verify shortcut and argument forms select equivalent criteria and evidence.
- [ ] 7.2 Exercise a disclosure finding alongside denied evidence → verify the parent preserves supported results, distinguishes receipt from execution and avoids unsupported corroboration.
- [ ] 7.3 Check registration and generated Codex agent access → verify reviewers use separate conversations and the existing no-edit contract.

## Task 8. Select applicable reviews after implementation

- **Status:** pending
- **Depends on:** Task 5, Task 7
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Implementation checkpoints](implementation.md#8-select-reviews-for-an-implementation-task)

- [ ] 8.1 Update `skills/implement/SKILL.md` required outputs, review defaults, Step 3 and completion rules → verify isolated reviews run separately, uncertain applicability runs the review, and an explicit standard override is honored.
- [ ] 8.2 Revise `functional-trivial-document-change` assertion 10.5 and add ambiguous refactor and privacy-sensitive tasks → verify justified skips preserve pre-write checks while consequential changes receive appropriate review.
- [ ] 8.3 Exercise two eligible backends across tasks and a correction → verify the caller retains the choice, refreshes evidence, respects overrides and repeats only affected reviews. Confirm a fresh request inherits no preference.

## Task 9. Generate and execute separate final review steps

- **Status:** pending
- **Depends on:** Task 8
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Final feature workflow](implementation.md#9-run-all-final-feature-reviews)

- [ ] 9.1 Update `skills/design/idea-process.md` and `example-tasks.md` → verify a generated plan names all four reviews after testing and documentation.
- [ ] 9.2 Align `skills/implement/{SKILL.md,plan-mode.md}` and `instructions/behavior.md` → verify a completed task cannot suppress feature-level reviews or trigger a duplicate final cycle.
- [ ] 9.3 Add a multi-task case with committed and pending changes → verify each review receives the full relevant feature scope and prior task evidence is attributed.

## Task 10. Complete the quality cutover

- **Status:** pending
- **Depends on:** Task 9
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Quality cutover](implementation.md#10-complete-the-quality-cutover)

- [ ] 10.1 Move the method into `skills/review-behavior/functional-review.md`, remove the temporary links and update the structure assertions → verify the original word budget and generated method still hold.
- [ ] 10.2 Narrow `skills/review-code/`, its bootstrap, shortcut and `agents/code-reviewer.md` to quality → verify original profile and security guidance remains and no functional or release verdict is implied.
- [ ] 10.3 Compare packet and direct loading, standard and isolated review on a quality defect → verify the defect is detected, each skill owns its criteria and the parent checks consequential findings.

## Task 11. Final verification

- **Status:** pending
- **Depends on:** Task 10
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Verification plan](implementation.md#verification-plan)

- [ ] 11.1 Run `/kk:test` with the required generator, graph, structure, staging, functional, machine delivery and repository checks → verify the matched cases and report instruction volume, time, tokens and gaps.
- [ ] 11.2 Run `/kk:document` for both plugin READMEs, user and contributor guides, repository instructions and affected ADRs. Run `make docs-build` and check feature links → verify the narrower quality entry and migration are clear.
- [ ] 11.3 Run `/kk:review-code` for the full change with Agent Skills, Python, Go and shell context → verify maintained quality checks, scope and generated parity.
- [ ] 11.4 Run `/kk:review-behavior` on the complete feature → verify both hosts, review selection, backend choice, retained regressions and failure handling.
- [ ] 11.5 Run `/kk:review-security` on the complete feature → verify evidence handling, provider boundaries, privacy and the no-edit contract.
- [ ] 11.6 Run `/kk:review-spec` for the entire feature → verify conformance to all three documents and record outstanding material gaps.
- [ ] 11.7 Resolve blocking findings and repeat affected checks. Record durable follow-up with an owner and verification condition. Once accepted, move this feature to `docs/feat/done/` and fix affected links → verify no unfinished hard requirement is marked complete.

## Dependency Graph

```text
1 -> 2 -> 3 -> 4 -> 5 ------> 8 -> 9 -> 10 -> 11
               |              ^
               +--> 6 -> 7 ---+
```
