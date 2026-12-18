# Consolidated review of independent reviews

2026-12-18 · [Revised design](design.md) · [Plan](implementation.md) · [Tasks](tasks.md)

The two supplied reviews raised **15 distinct points** against [the original plan at 66124913](https://github.com/serpro69/agentstakk/tree/66124913/docs/feat/wip/independent-reviews). Review 2's summary says ten, but its body lists eleven, including six medium findings. Counting the entries gives four high, eight medium and three low across both reviews.

The only changes from `4ffb29f2` to that commit were the three design documents. R1 and R2 number the entries in each supplied review in order. Task numbers refer to the revised plan. The dispositions concern the design. Implementation and live measurements remain pending.

## Readiness check against 007e3130

All 15 items below have a design disposition. The focused scope, optional profiles and ordinary clink default are intentional maintainer decisions. A fresh read found several places where the previous plan described the right result but still allowed an implementation to miss it. The following corrections are part of the current plan.

| Cross-check | Remaining risk and resolution |
| --- | --- |
| R1.1, R1.3, R2.4 | The [clink working directory](../../../../klaude-plugin/skills/_shared/external-review-invocation.md#request-contract) can expose unfiltered originals. The [code reviewer](../../../../klaude-plugin/agents/code-reviewer.md) and [spec reviewer](../../../../klaude-plugin/agents/spec-reviewer.md) can retrieve previous conclusions from indexed findings. Tasks 6 and 16 cover those routes. Keep wider provider selection with the handoff protections through release. |
| R1.2, R2.6 | The [scope protocol](../../../../klaude-plugin/skills/_shared/review-scope-protocol.md) assumes a task caller has plan documents. A standalone fix can have an explicit patch without a plan. Tasks 7 and 16 use one candidate for routing, patch and snapshots. Task 18 keeps the open final checklist out of implementation grading in [standard](../../../../klaude-plugin/skills/review-spec/review-process.md) and [isolated](../../../../klaude-plugin/skills/review-spec/review-isolated.md) spec review. |
| R1.4, R2.1, R2.5 | Removing the combined method could leave the external quality reviewer with only profile checklists, sometimes none. Tasks 8–9 extract the general criteria and Task 13 preserves the separate quality prompt and grading rule. Task 19 corrects the [public promise](../../../../README.md). |
| R2.2, R2.7 | The old caller cannot record the new feature base or run the new final checklist. Capture the base before Task 1. Verify runtime identity and use the complete candidate to drive Task 20. [Plugin-only Codex](../../../getting-started/plugin-only.md) lacks the machine agents. |
| Transport and verification | The [API planning call](../../../../klaude-plugin/skills/_shared/pal-codereview-invocation.md) takes only the diff for code review. Task 12 checks the complete expert continuation separately. Task 11 keeps the [generator assertions](../../../../cmd/generate-kodex/plugin_root_test.go) attached to the actual delegation instructions. The mixed-backend replay needs results for both choices. |

The plan is ready to start. Task 10 remains a decision on whether to extend the split, based on measured results. This document records design reasoning and must stay out of reviewer context unless it is itself a requested target.

## P1 — Evidence and task scope

**R1.1 · Valid. Filter before dispatch.** The [API protocol](../../../../klaude-plugin/skills/_shared/pal-codereview-invocation.md) sends the patch before the source bundle. The [clink protocol](../../../../klaude-plugin/skills/_shared/external-review-invocation.md) supplies the full manifest immediately. A removed line can reach either recipient before report redaction. [Task 6](implementation.md#6-protect-every-handoff) checks arguments and actual referenced bytes, including follow-ups and unsafe originals. Tasks 12 and 15 reuse it.

**R1.2 · Valid. Pass task-owned changes explicitly.** Both [standard](../../../../klaude-plugin/skills/review-code/review-process.md) and [isolated](../../../../klaude-plugin/skills/review-code/review-isolated.md) defaults favor unstaged changes. A task log can displace a staged registration, while an untracked skill is absent from either diff. [Task 16](implementation.md#16-pass-the-actual-implementation-into-review) tests the exact files and contents that reach routing and review in plan and standalone modes. Task 18 uses cumulative scope.

## P1 — Scope and cost of the split

**R2.1 · Valid inconsistency. Keep the approved change.** The [old outcome and exclusion](../../done/functional-review/design.md#outcomes-and-acceptance) explicitly promised functional coverage in a direct invocation. The [public contract](design.md#public-interface) supersedes that promise and names the migration. Tasks 8, 9 and 19 label quality coverage and exclusions. The maintainer left unqualified requests to the host agent. No additional routing rule is warranted.

**R2.2 · Valid decision gap. Cost projections remain estimates.** The standard entry, [packet sources](../../../../klaude-plugin/skills/review-code/scripts/prepare_instructions.py) and eight detection rules total 66,987 source bytes before profile indexes and checklists. [Recorded CLI durations](../../done/clink-isolated-reviews/verification/final.md) are individual observations. Neither establishes future load, elapsed time or a quality gain. [Task 10](implementation.md#10-decide-whether-to-proceed) measures the focused method before new isolated routes. Task 20 compares completed workflows under [ADR 0010](../../../adr/0010-proportionate-verification.md).

## P2 — Isolation and regression coverage

**R1.3 · Valid. Separate factual records from reviewer opinions.** [Plan mode](../../../../klaude-plugin/skills/implement/plan-mode.md) requires review outcomes in task history. That history can enter as context, source or a deleted hunk. Tasks 6, 16 and 18 filter all three routes and limit independence claims when the commentary is itself the target. The original record stays intact.

**R1.4 · Valid. Keep two distinct grading questions.** [Assertion 11.4](https://github.com/serpro69/agentstakk/blob/66124913/klaude-plugin/skills/review-code/evals/functional-justified-recovery/eval.json) protects the documented bounded retry and permanent-error contract from unsafe simplification. [Task 13](implementation.md#13-keep-the-recovery-control-in-both-reviews) reuses the fixture for quality recommendations and reserves the full trace for behavior.

## P2 — Workflow and delivery

**R2.3 · Confirmed overhead, deferral not adopted.** Seven profiles have quality phases, one has a spec phase and neither new phase has content. Detection may still identify a domain. The shared procedure and eight rules total 21,771 source bytes. The maintainer prefers the existing optional-phase convention. [Task 2](implementation.md#2-review-an-active-profile-with-no-quality-phase) addresses the real missing-index assumption for [k8s-operator](../../../../klaude-plugin/profiles/k8s-operator/overview.md). Tasks 9, 10 and 14 keep detection, test absence and account for its cost.

**R2.4 · Valid rationale and default gap.** [ADR 0011](../../../adr/0011-isolated-review-external-backend.md) prefers an eligible API and limits corroboration without receipt evidence. Tasks 1, 3, 5 and 17 explain the opposite preference, retain the evidence threshold and reuse explicit choices. The [ordinary clink default](design.md#external-review-policy) suffices. The maintainer declined special handling for unattended execution.

**R2.5 · Valid documentation gap. Keep security in scope.** The maintainer added this requirement during design. Seven quality profiles exist, but only six have dedicated security checklists. [Architecture review](../../../../klaude-plugin/skills/review-architecture/SKILL.md) refers security claims to PAL. That referral does not supply the requested standalone privacy workflow across hosts. [Tasks 14–15](implementation.md#14-assess-security-and-privacy-in-session) give it actor and data-flow ownership, with an independent control.

**R2.6 · Valid. Define final task recognition and baseline.** [Plan mode](../../../../klaude-plugin/skills/implement/plan-mode.md) iterates ordinary tasks and repeats testing and documentation in Completion. [Task 18](implementation.md#18-execute-final-verification-once) introduces the marker, handles older plans, preserves the starting revision across commits and consumes current results once.

**R2.7 · Valid plan omission. Existing tooling suffices.** The [architecture guide](../../../contributing/architecture.md) already describes checkout installation. [Local staging](../../../../kk/lib/payload.py) copies the checkout, so a partial tree can expose unfinished skills. The [working agreements](implementation.md#working-agreements) specify branch isolation, disposable installation, candidate identity and publication after verification. Tasks 10 and 20 use those instructions.

**R2.8 · Valid scope concern.** The [task sizing rule](../../../../klaude-plugin/skills/design/idea-process.md) discounts mechanical registrations and fixtures. Even so, the old tasks combined independently testable changes. Tasks 1, 3–5 separate preference, flag and guidance. Tasks 7–12 separate standard extraction, the ownership change, comparison, isolated extraction and agent binding.

## P3 — Dependencies and interfaces

**R2.9 · Valid ordering correction with a qualification.** The old steps could touch different sections of the same isolated procedure. Revised Tasks 1 and 2 have disjoint targets and can run in parallel. Task 2 is independent of the whole backend sequence. Reconcile the isolated procedure at integration before Task 6. See the [dependency graph](tasks.md#dependency-graph).

**R2.10 · Valid churn. Use one move.** The [helper](../../../../klaude-plugin/skills/review-code/scripts/prepare_instructions.py), [structure checks](../../../../test/test-plugin-structure.sh) and agent all name the old path. A sibling-skill symlink would bypass the [shared-file convention](../../../../AGENTS.md#shared-instructions). Tasks 8–9 remove the old obligations on the branch and transfer ownership once.

**R2.11 · Valid documentation boundary only.** The [user guide](../../../user-guide/skills.md#isolated-reviews-and-external-models) describes design isolation as a skill mode. There is no design command directory. [Task 4](implementation.md#4-forward-the-isolated-flag) limits the flag to the three diff reviews. Existing design and spec interfaces stay unchanged.
