# Tasks for Kotlin implementation and testing guidance

> Design: [design.md](design.md)
> Implementation: [implementation.md](implementation.md)
> Status: pending
> Created: 2026-12-13
> Not Doing: Project scaffolding, framework catalogs, prescribed tooling, vendoring, detection changes, review changes, other phases, new evaluation harness

Tasks 1–3 deliver implementation guidance. Tasks 4–5 deliver testing guidance. Each delivery can be verified on its own. The sequence keeps edits to shared indexes, the overview, user guide and generated outputs together. Paths inside the profile are relative to `klaude-plugin/profiles/kotlin/`. Use the [routing contract](implementation.md#routing-contract) and [evaluation cases](implementation.md#evaluation-cases) throughout.

## Task 1: Preserve mixed JVM contracts and build-only scope

- **Status:** pending
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Core and JVM](implementation.md#core-and-jvm)

### Subtasks

- [ ] 1.1 Add I1 and I2 under `klaude-plugin/skills/implement/evals/` with Java interoperability and Gradle Kotlin DSL controls. Check the fixtures and capture the I2 predecessor comparison.
- [ ] 1.2 Create `implement/index.md`, `idioms.md`, `errors-and-resources.md` and `jvm.md` in that phase. Declare the bounded lookup rules, script handling and JVM conditions.
- [ ] 1.3 Update `overview.md` and the Kotlin row of `docs/user-guide/profiles.md`. Preserve detection and review behavior.
- [ ] 1.4 Run `make generate-kodex` and inspect the projections. Assess I1 and I2 for correct Java behavior and focused build changes.

## Task 2: Preserve cancellation and Android lifecycle ownership

- **Status:** pending
- **Depends on:** Task 1
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Cancellation and Android](implementation.md#cancellation-and-android)

### Subtasks

- [ ] 2.1 Add I3 and I4 to the implementation evals. Distinguish cancellation from expected failure and cover repeated lifecycle transitions.
- [ ] 2.2 Add `implement/coroutines.md` and `implement/android.md`. Link each from `implement/index.md` with explicit conditions that can match together.
- [ ] 2.3 Regenerate with `make generate-kodex`. Check I3 against the delivery predecessor and inspect I4 for stale or duplicate collectors.

## Task 3: Keep new shared Kotlin files portable

- **Status:** pending
- **Depends on:** Task 2
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Shared code](implementation.md#shared-code)

### Subtasks

- [ ] 3.1 Add I5 to the implementation evals with a planned shared file and a JVM-only alternative.
- [ ] 3.2 Add `implement/multiplatform.md` and its `implement/index.md` rule. Cover intermediate sets, platform-specific APIs and existing declaration contracts.
- [ ] 3.3 Finish the implementation summary in `docs/user-guide/profiles.md`. Check I5 for portable behavior and confirm combined selection where applicable.
- [ ] 3.4 Complete the [delivery checks](implementation.md#verification), including Codex regeneration. Record I1–I5 outcomes, I2 and I3 comparisons and any evidence limits.

## Task 4: Select the owning suite and report actual execution

- **Status:** pending
- **Depends on:** Task 3
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Test selection and evidence](implementation.md#test-selection-and-evidence)

### Subtasks

- [ ] 4.1 Add T1 and T2 under `klaude-plugin/skills/test/evals/`. Check the project remapping and the successful build with no executed tests.
- [ ] 4.2 Create `test/index.md`, `test/testing.md` and `test/validators.md`. Cover project commands, runner prerequisites, module and suite selection, task outcomes and reporting.
- [ ] 4.3 Update `overview.md` and the Kotlin row of `docs/user-guide/profiles.md` for testing. Run `make generate-kodex` and inspect the output.
- [ ] 4.4 Compare T1 with the testing delivery's predecessor. Verify T2 distinguishes a successful build from runtime test evidence.

## Task 5: Verify coroutine behavior and platform coverage

- **Status:** pending
- **Depends on:** Task 4
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Platform and coroutine testing](implementation.md#platform-and-coroutine-testing)

### Subtasks

- [ ] 5.1 Add T3–T5 to the testing evals with deterministic cancellation, unavailable device checks and partial target evidence.
- [ ] 5.2 Add `test/coroutines.md`, `test/android.md` and `test/multiplatform.md`. Link from `test/index.md` using explicit conditions for planned tests, code and source sets.
- [ ] 5.3 Finish the testing summary in `docs/user-guide/profiles.md`. Verify T3 and T4, then compare T5 with the testing delivery's predecessor.
- [ ] 5.4 Complete the [delivery checks](implementation.md#verification), including Codex regeneration. Record T1–T5 outcomes, T1 and T5 comparisons and evidence limits.

## Task 6: Verify both deliveries together

- **Status:** pending
- **Depends on:** Task 3, Task 5
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Verification](implementation.md#verification) · [Success criteria](design.md#success-criteria)

### Subtasks

- [ ] 6.1 Use `/kk:test` to reconcile the ten cases, four paired comparisons, generation and structure checks, plugin graph, strict docs build and applicable repository and release gates. Reuse valid results. Check the shared-file and partial-target outcomes together.
- [ ] 6.2 Use `/kk:document` to check `docs/user-guide/profiles.md`, `overview.md` and official links against shipped behavior. Regenerate affected outputs after corrections.
- [ ] 6.3 Use `/kk:review-code` with Markdown profile instructions, JSON scenarios, Kotlin, Java and build fixtures as applicable. Check both provider projections and unchanged detection and review behavior.
- [ ] 6.4 Use `/kk:review-spec` against the approved design and plan. Record material issues, observations and unavailable evidence separately. Broaden verification only for unresolved risks such as divergent provider behavior or wrong target selection.
- [ ] 6.5 Resolve material issues and document any outstanding gaps with their next action. On completion, move this feature directory to `docs/feat/done/kotlin-profile/` and update affected links.

## Dependency Graph

```text
Implementation                     Testing             Verification
Task 1 --> Task 2 --> Task 3 ----> Task 4 --> Task 5 --> Task 6
                       |                                   ^
                       +-----------------------------------+
```
