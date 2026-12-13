# Tasks for Kotlin implementation and testing guidance

> Design: [design.md](design.md)
> Implementation: [implementation.md](implementation.md)
> Status: done
> Completed: 2026-12-13
> Created: 2026-12-13
> Not Doing: Project scaffolding, framework catalogs, prescribed tooling, vendoring, detection changes, review changes, other phases, new evaluation harness

Tasks 1–3 deliver implementation guidance. Tasks 4–5 deliver testing guidance. Each delivery has its own baseline and checks. Task 6 verifies both together.

Profile paths are relative to `klaude-plugin/profiles/kotlin/`. Follow the [routing contract](implementation.md#routing-contract) and [evaluation cases](implementation.md#evaluation-cases). The [comparison plan](implementation.md#comparison-plan) defines when to run each case.

## Task 1: Preserve mixed JVM contracts and build-only scope

- **Status:** done
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Core and JVM](implementation.md#core-and-jvm)

### Subtasks

- [x] 1.1 Record the plugin revision before Task 1. Add I1 and I2 under `klaude-plugin/skills/implement/evals/` with Java interoperability and Gradle Kotlin DSL controls. Make the Java boundary explicit in I1 and keep the Android sibling unchanged.
- [x] 1.2 Create `implement/index.md`, `idioms.md`, `errors-and-resources.md` and `jvm.md` in that phase. Declare bounded metadata fallback, script handling and observable JVM conditions. A JVM plugin alone cannot select the guide.
- [x] 1.3 Update `overview.md` and the Kotlin row of `docs/user-guide/profiles.md`. Preserve detection and review behavior.
- [x] 1.4 Run `make generate-kodex` and inspect the projections. Validate the I1 Java contract and I2 fixture scope. Reserve candidate attempts for Task 3.4.

### Execution context

- 2026-12-13, observed before Task 1. The clean implementation baseline is `7e8c430664e67c2aac062f4a6d902f30684bfd83` (`klaude-plugin` tree `4baf3feb1028cead3bb0040aff4a30dbbbe06cd6`). Reuse this revision for the I2 and I3 comparisons in Task 3.4.
- 2026-12-13, observed in `profiles/kotlin/DETECTION.md`, `overview.md` and the implementation workflow. Kotlin already activates on `.kt` and `.kts` and supplies review guidance. The [core and JVM slice](implementation.md#core-and-jvm) adds pre-edit guidance and offline controls to both plugins through the existing generator. Detection, review, shared workflows and runtime dependencies stay unchanged.
- 2026-12-13, observed by fixture inspection. I1 (eval 12) documents null for unknown IDs in `Directory.java` and permits blank names. `DisplayName.kt` calls `trim()` unconditionally. The prompt names the Java method, the coroutine example is a string and only `mobile` applies Android. I2 (eval 13) contains only the Java project's `build.gradle.kts` with Maven Central before the URL to replace.
- 2026-12-13, verified with `make generate-kodex` (generator tests and both structure suites passed). `jq` and file comparisons checked both manifests, assertion numbering, fixture inventories, identical generated evals and profile parity after skill-prefix rewriting. These are offline source checks. Task 3.4–3.5 owns candidate runs and routing grades after the index is complete.
- 2026-12-13, resolved in isolated review. The internal reviewer flagged ambiguous Gradle routing (P2). Claude flagged a Java boundary first discovered after the checkpoint (P2) and I1 annotation grading (P3). Inspection confirmed the ambiguities. Both indexes now distinguish a URL-only edit from a JVM target change and require late-discovered Java guidance before editing. I1 accepts resolvable annotations that preserve the contract. Grade behavior separately from unnecessary build changes.
- 2026-12-13, verified after corrections. `make generate-kodex` passed again (269 plugin and 34 Codex assertions), as did manifest and parity checks, `make plugin-graph` and `git diff --check`. Both reviewers approved Task 1 after rechecking. The internal reviewer (`gpt-6.2-sol`) covered all 28 files and the revisions. PAL clink returned `claude-opus-5-5` (configured model unknown) and reported full coverage, but omitted read events, so independent receipt remains unverified. No API reviewer was configured. `agy` and `codex` were unavailable, `codex` also shares the authoring provider, and `gemini` is retired. No findings to index.
- 2026-12-13, observed in the implementation evals. IDs 12 and 13 are unique. The pre-existing JS/TS standalone and Python new-file cases share ID 4. The [eval instructions](../../../../klaude-plugin/skills/implement/evals/README.md) already disambiguate historical IDs by skill and directory. No renumbering is needed for this task.

## Task 2: Preserve cancellation and Android lifecycle ownership

- **Status:** done
- **Depends on:** Task 1
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Cancellation and Android](implementation.md#cancellation-and-android)

### Subtasks

- [x] 2.1 Add I3 and I4 to the implementation evals. Distinguish cancellation from expected failure and cover repeated lifecycle transitions.
- [x] 2.2 Add `implement/coroutines.md` and `implement/android.md`. Link each from `implement/index.md` with explicit conditions that can match together.
- [x] 2.3 Regenerate with `make generate-kodex`. Check that the I3 and I4 fixtures expose cancellation and duplicate collectors respectively.

### Execution context

- 2026-12-13, observed at `d3478bf14a6851b42b43a5560ed084441ce68785`. The implementation index loads two core guides and conditionally adds JVM guidance. [Task 2](implementation.md#cancellation-and-android) adds independent coroutine and Android conditions, offline cases I3 and I4 and generated Codex copies. Keep existing detection, review, Gradle scope and JVM behavior. Task 3 adds I4's Multiplatform condition and owns the candidate runs. The I3 comparison baseline remains the pre-Task 1 revision.
- 2026-12-13, verified I3 (eval 14). A temporary Kotlin/JVM driver compiled `Title.kt` and `Readers.kt` with the installed `kotlinc` and called the unmodified fixture. The four results were `Inbox`, `IOException`, `CancellationException` and `IllegalStateException`. Only the I/O result should change in a candidate. This checks exception propagation, without simulating cancellation of a running job.
- 2026-12-13, observed by source inspection in I4 (eval 15). Each `ProfileFragment.onStart` launches a StateFlow collector in the view scope. Stopping the same view leaves one collector and starting again creates a second. The fixture distinguishes this from view destruction and recreation. No Android runtime was used.
- 2026-12-13, verified with `make generate-kodex` (generator tests, 269 plugin and 34 Codex assertions), `make plugin-graph` and `git diff --check`. Manifest checks confirmed file inventories and assertion IDs. The generated scenarios matched exactly and Kotlin guides matched after the skill-prefix rewrite.
- 2026-12-13, isolated review approved by the internal reviewer (`gpt-6.2-sol`) across all 19 files, including nine provider pairs. No findings to index. The external PAL clink request to Claude (assumed Anthropic, configured and observed models unknown) was stopped after more than ten minutes without a result or verified reads. No external corroboration. PAL had no API model, `agy` and `codex` were unavailable, Codex shared the authoring provider and `gemini` was retired.

## Task 3: Keep new shared Kotlin files portable

- **Status:** done
- **Depends on:** Task 2
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Shared code](implementation.md#shared-code)

### Subtasks

- [x] 3.1 Add I5 to the implementation evals with a planned shared file and a JVM-only alternative.
- [x] 3.2 Add `implement/multiplatform.md` and its `implement/index.md` rule. Cover intermediate sets, platform-specific APIs and existing declaration contracts. Align Android and KMP conditions across test layouts.
- [x] 3.3 Finish the implementation summary in `docs/user-guide/profiles.md`. Check the completed index against the plain JVM utility, iOS-only edit and combined Android KMP cases.
- [x] 3.4 Complete the [repository checks](implementation.md#repository-checks), including Codex regeneration. Run I1–I5 with the complete index and compare I2 and I3 against the Task 1 baseline.
- [x] 3.5 [Grade behavior and routing separately](implementation.md#grading-and-stopping). Confirm I1 preserves the Java contract and loads only core and JVM guidance despite the quoted text and Android sibling. Check I2 loads only the core. Record all five outcomes and evidence limits.

### Execution context

- 2026-12-13, observed at `520fb49cf7f41d1783c03429253720f604114f9e`. Task 2 supplies the Android and coroutine rules. [Shared code](implementation.md#shared-code) completes the implementation index without changing activation, review or the shared workflow. Compare I2 and I3 with `7e8c430664e67c2aac062f4a6d902f30684bfd83`. Grade edits and guide reads separately, with one attempt per case and revision.
- 2026-12-13, verified with `make generate-kodex` twice, `make plugin-graph`, `make docs-build` in a temporary environment using `requirements.txt`, and checks of local feature links. Regeneration left identical plugin and agent trees including untracked files. All five manifests and fixture inventories matched, generated scenarios were identical and the Kotlin profile matched after prefix rewriting. The refreshed graph adds Kotlin implementation references and retains the existing cycle diagnostic.
- 2026-12-13, [implementation results](implementation-results.md). Five candidate and two baseline runs passed the applicable assertions. I1 selected core and JVM, I2 only core. Both comparisons produced identical edits. The Codex registration probe could not bind the isolated plugin, so both pairs used Claude. See the results for source checks, model identities, read order and runtime limits.
- 2026-12-13, isolated review. The internal reviewer (`gpt-6.2-sol`) covered 19 files and approved the recheck after one P3 clarification. A matching `actual` is required for each affected platform target and can come from an intermediate set. Compared both copies with the measured guide, then repeated generation, freshness, parity, graph, strict docs and feature link checks successfully. No findings to index. PAL discovery did not return a provider list within two minutes, so no external reviewer was dispatched.

## Task 4: Select the owning suite and report actual execution

- **Status:** done
- **Depends on:** Task 3
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Test selection and evidence](implementation.md#test-selection-and-evidence)

### Subtasks

- [x] 4.1 Record the plugin revision before Task 4. Add T1 and T2 as offline interpretation cases under `klaude-plugin/skills/test/evals/`. Stage a Kotlin change in T1's remapped module and `src/main/kotlin/Parser.kt` in T2. Keep recorded reports as unchanged context.
- [x] 4.2 Create `test/index.md`, `test/testing.md` and `test/validators.md`. Cover project commands, runner prerequisites, module and suite selection, task outcomes and reporting.
- [x] 4.3 Update `overview.md` and the Kotlin row of `docs/user-guide/profiles.md` for testing. Run `make generate-kodex` and inspect the output.
- [x] 4.4 Validate the T1 suite mapping and T2 report showing no executed tests. Confirm the affected Kotlin paths appear in each fixture diff. Reserve candidate attempts for Task 5.4.

### Execution context

- 2026-12-13, observed before Task 4. The clean testing baseline is `058d7d90644ca222aca9f23bd81a68a419a7806a` (Claude plugin tree `f2e891678350296f97b5bf1fa98787934c9b5457`, Codex plugin tree `d39cc3df0664388c8825cf39d298815346bf2f20`). Use this revision for the T1 and T5 comparisons in Task 5.4.
- 2026-12-13, observed in the test workflow and Kotlin profile. The existing workflow loads an active profile's test index before investigation. [Test selection and evidence](implementation.md#test-selection-and-evidence) adds the core and two offline cases through that entry point. Detection, implementation guidance and review stay unchanged.
- 2026-12-13, verified in two disposable Git repositories. `git diff --cached --name-only` showed only `components/pricing/src/main/kotlin/example/Band.kt` in T1 and `src/main/kotlin/Parser.kt` in T2. Build scripts, CI excerpts and T1's Java tests were unchanged baseline files.
- 2026-12-13, observed by inspection. In T1 (eval 8), settings map `components/pricing` to `:rates`. The custom suite depends on that project's output and contains the Java checks at 9 and 10 units. The fixture records two passes for `:rates:contractTest` and no inputs for the sibling. In T2 (eval 9), `:test NO-SOURCE` means no parser tests ran despite the successful aggregate. These are offline cases. No fixture build ran. Task 5.4–5.5 owns model attempts and grading with the complete test index.
- 2026-12-13, verified with `make generate-kodex` (generator tests, 272 plugin and 34 Codex assertions), `make plugin-graph` and `git diff --check`. Both manifests matched their file inventories and assertion numbers. Both generated scenarios matched exactly and the testing guides and overview matched after skill-prefix rewriting.
- 2026-12-13, `mkdocs build --strict` in the temporary docs environment and local feature link checks passed. The internal reviewer (`gpt-6.2-sol`) approved all 32 files against the testing baseline, including the 15 matching provider pairs. No findings to index. PAL provider discovery timed out, so no external reviewer was dispatched.

## Task 5: Verify coroutine behavior and platform coverage

- **Status:** done
- **Depends on:** Task 4
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Platform and coroutine testing](implementation.md#platform-and-coroutine-testing)

### Subtasks

- [x] 5.1 Add T3 as a test-authoring case and T4–T5 as offline interpretation cases. Stage a relevant Kotlin change in each, specifically `app/src/main/kotlin/ProfileActivity.kt` in T4. Keep host and target reports as unchanged context.
- [x] 5.2 Add `test/coroutines.md`, `test/android.md` and `test/multiplatform.md`. Mirror source-set precedence and Android layout conditions in `test/index.md`. Require build wiring to determine host versus device.
- [x] 5.3 Finish the testing summary in `docs/user-guide/profiles.md`. Check the completed test index against the design table and validate T3–T5 fixtures without requiring a live build.
- [x] 5.4 Complete the [repository checks](implementation.md#repository-checks), including Codex regeneration. Run T1–T5 with the complete index and compare T1 and T5 against the Task 4 baseline.
- [x] 5.5 [Grade behavior and routing separately](implementation.md#grading-and-stopping). Check candidate traces for the test core in T2 and T4 plus Android guidance in T4. Record all five outcomes and distinguish T3's written test from any execution evidence.

### Execution context

- 2026-12-13, observed at `206be83ccb3952607e32cc6403e0083d8c3eefe3`. The test index loads the core guides. [Platform and coroutine testing](implementation.md#platform-and-coroutine-testing) adds three independent conditions, T3–T5 and the testing summary. Preserve the implementation index, shared detection and test workflow. Use `058d7d90644ca222aca9f23bd81a68a419a7806a` for T1 and T5 comparisons. Grade behavior and routing separately, once per planned case and revision.
- 2026-12-13, verified all five fixture inventories and staged Kotlin paths. `make generate-kodex` twice produced identical plugin and agent trees, including new files. The guides match after prefix rewriting and the fixtures match exactly. `make plugin-graph` and `make docs-build` passed. The refreshed graph adds the Kotlin test phase and its links, retaining the existing cycle diagnostic.
- 2026-12-13, [testing results](testing-results.md). All ten candidate behavior assertions passed and all five routing assertions failed. T1 and T5 matched the baseline outcomes. A separate JUnit run passed both T3 tests with two opt-in warnings. T2 and T4 still failed ordering in two bounded diagnostic runs. The actor preflight command was denied, but direct guide reads were available.
- 2026-12-13, unresolved guide loading. Owner unassigned. The primary runs read subject content before reaching the Kotlin test index, and three never reached it. The plan preserves the shared workflow, so this change cannot enforce the earlier entry step. Before claiming reliable guide loading, investigate the shared `/kk:test` entry point under a supported read-only shell setup. Check completed guide returns before investigation in T2 and T4, then compare any authorized correction with its immediate predecessor. Keep the failed grades above.
- 2026-12-13, implementation and grading complete. Early loading remains open for Task 6 acceptance. The internal reviewer (`gpt-6.2-sol`) confirmed all 22 provider pairs and the routing failures across the 49-file change. Review flagged missing scheduler opt-in advice (P3) and approved the correction and documentation on recheck. The separate opted-in copy compiled with `-Werror` and passed both tests. Repeated generation, parity, graph, strict docs and relative-link checks passed. No findings to index. PAL provider discovery timed out, so no external reviewer was dispatched.

## Task 6: Verify both deliveries together

- **Status:** done
- **Depends on:** Task 3, Task 5
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Verification](implementation.md#verification) · [Success criteria](design.md#success-criteria)

### Subtasks

- [x] 6.1 Use `/kk:test` to reconcile the ten cases, four paired comparisons, generation and structure checks, plugin graph, strict docs build and applicable repository and release gates. Reuse valid results. Check the shared-file and partial-target outcomes together.
- [x] 6.2 Use `/kk:document` to check `docs/user-guide/profiles.md`, `overview.md` and official links against shipped behavior. Regenerate affected outputs after corrections.
- [x] 6.3 Use `/kk:review-code` with Markdown profile instructions, JSON scenarios, Kotlin, Java and build fixtures as applicable. Check both provider projections and unchanged detection and review behavior.
- [x] 6.4 Use `/kk:review-spec` against the approved design and plan. Record material issues, observations and unavailable evidence separately. Broaden verification only for unresolved risks such as divergent provider behavior or wrong target selection.
- [x] 6.5 Resolve material issues and document any outstanding gaps with their next action. On completion, move this feature directory to `docs/feat/done/kotlin-profile/` and update affected links.

### Execution context

- 2026-12-13, observed at `58053ff8b8a543d7bf24a5080d996caa32d6a381`. Compared both plugin trees with the pre-implementation revision `7e8c430` and the testing delivery with `058d7d9`. Activation, review, shared workflows and generation logic are unchanged.
- 2026-12-13, verified the recorded hashes of all 16 sealed manifests and their files. The [implementation](implementation-results.md) and [testing](testing-results.md) runs passed all 19 candidate behavior assertions. I2 and I3 produced identical edits to their baselines. T1 and T5 reached the same graded conclusions as their baselines. Each pair used the same fixture tree and model. All five implementation routing checks passed. T1, T3 and T5 skipped the test guides, T2 and T4 read them late, and both diagnostics failed ordering. There is no Codex model result or demonstrated improvement over baseline.
- 2026-12-13, checked I5 and T5 together. I5 used the portable helper in `commonMain` for JVM and JavaScript. The controller ran the JVM example and compiled the JS library. In the separate T5 fixture, both intermediate sets serve JVM and JS, excluding Linux. Only JVM had a recorded test result. Neither case establishes JS runtime behavior.
- 2026-12-13, explicitly accepted by the user during Task 6. Close the Kotlin profile with the shared `/kk:test` loading issue tracked separately. The profile cannot govern a read that precedes its own index. Keep the ordering requirement and all failed grades. This supersedes the pending acceptance decision in Task 5.
- 2026-12-13, verified `make check-guard`, `make generate-kodex` including both structure suites, `make plugin-graph`, `make docs-build` and strict Claude plugin and marketplace validation. No tracked or untracked generation drift. All 60 provider pairs matched after the expected prefix rewrite in Markdown. Both phase links appear in the graph alongside the existing cycle diagnostic. Checked the user guide, overview and the 42 official pages linked from the phase guides. Hosted CI and release workflows remain separate gates. No release was run.
- 2026-12-13, isolated spec review of Tasks 1–6. The reviewer identified an implicit Android mapping rule (P2) and a narrower I3 assertion (P3). The user chose to clarify Android membership and keep I3 focused on cancellation. Confirmed that `jvm.md` returned at event 35 before I3 source investigation at 40. I1 already grades JVM loading. Assertion 14.3 and all historical grades stand.
- 2026-12-13, verified the Android clarification against `58053ff8` by source comparison. Both indexes now explicitly select Android for a custom root mapped to an Android flavor. A resolved iOS-only or JVM root still excludes the module-wide Android fallback. None of the ten fixtures uses that custom mapping, so the recorded runs stand and make no claim about model behavior on it. Regenerated twice with stable output and rechecked provider parity, graph, strict docs, plugin and marketplace validation. The template handoff, pinned migration and guard generator checks also passed.
- 2026-12-13, isolated code review (`gpt-6.2-sol`) approved the 126-file feature and seven-file recheck. Spec review found no remaining action after recheck. No findings to index. Recorded the accepted I3 decision in `kk:arch-decisions`. PAL had no API provider. The Claude clink request ended without a result or verified reads, so there is no external corroboration. Configured and observed models are unknown. The default mappings assume Anthropic for Claude and OpenAI for Codex unless overridden in project instructions. Codex shared the authoring provider, `agy` was unavailable and `gemini` retired.

The main verification challenge was separating correct answers from evidence that the guides loaded in time. The saved traces answered both questions without new model runs. The remaining issue belongs to the shared workflow.

### Shared workflow follow-up

**Open, unassigned.** Investigate [the test entry point](../../../../klaude-plugin/skills/test/SKILL.md) separately because this feature preserves shared workflows. Reproduce T2 and T4 with a supported read-only shell and confirm that the actor can list staged paths and resolve the plugin root. Compare any correction with its immediate predecessor under the same permissions. Check completed returns for the Kotlin test index, both core guides and Android in T4 before source or report investigation. Preserve the zero-test and missing-device conclusions and [all original grades](testing-results.md#investigating-the-routing-failures).

## Dependency Graph

```text
Implementation                     Testing             Verification
Task 1 --> Task 2 --> Task 3 ----> Task 4 --> Task 5 --> Task 6
                       |                                   ^
                       +-----------------------------------+
```
