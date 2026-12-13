# Implementing the Kotlin profile extension

[Design](design.md) · [Tasks](tasks.md)

## Working conventions

Work in `klaude-plugin/profiles/kotlin/` unless another path is given. Use [Python implementation](../../../../klaude-plugin/profiles/python/implement/index.md) and [Python testing](../../../../klaude-plugin/profiles/python/test/index.md) as examples of phase indexes. Read the [implementation checkpoint](../../../../klaude-plugin/skills/implement/SKILL.md) and [test workflow](../../../../klaude-plugin/skills/test/SKILL.md) before drafting their guidance.

For each slice, write its scenario first, check the trap and expected behavior, then add the guide and its local index link together. Keep each guide usable without this repository. Follow the [source policy](design.md#guidance-and-sources). Preserve `DETECTION.md`, `review-code/`, the shared profile list, the skills' workflows and the generator. Kotlin is already registered.

Use `make generate-kodex` to refresh each changed slice before integrating it. Include generated counterparts in the same change. The [manifest](../../../../scripts/kodex-generate-manifest.yml) handles the provider-specific skill prefix. Never edit `kodex-plugin/` by hand.

## Routing contract

### Select guides after activation

Use the [existing activation inputs](design.md#decision). In each phase index, link each guide under **Always load** or **Conditional** with a one-line description. Give each conditional link a concrete **Load if** clause that includes applicable fallback rules below. Keep corresponding conditions consistent across phases.

Use the affected Kotlin paths, already known task facts and planned constructs. For testing include identified tests of the changed behavior. Log the predicate and path for every routing inspection. Limit reads to about 16 KiB total per candidate file, including any enclosing declarations. Do not search the repository for test coverage or symbol origins during routing. Ignore comments, example strings, unrelated files and mere dependency availability.

| Guide | Sufficient evidence for selection |
| --- | --- |
| `coroutines.md` in both phases | A `suspend` declaration or function type, an import or qualified use of `kotlinx.coroutines` or its subpackages (including aliased imports, Flow and coroutine tests), or explicit work on coroutines or Flow. A bare word like “flow” is insufficient. |
| `implement/jvm.md` | Explicit work on Java interoperability or JVM compatibility, `jvmMain` or `jvmTest`, a Java caller or declaration identified by the task, a `java.*` or `javax.*` import or qualified use, or a JVM annotation such as `@JvmName`. |
| `android.md` in both phases | Explicit Android work, an `android.*` import or qualified use, `androidMain`, `androidTest` or any Android KMP test set listed below. A shared AndroidX dependency alone cannot establish an Android runtime. |
| `multiplatform.md` in both phases | Explicit KMP work, source sets such as `commonMain`, `commonTest`, `jvmMain`, `jvmTest`, `iosMain`, `androidMain` or the Android KMP test sets below, or real `expect` or `actual` declarations. Include intermediate sets when identified. |

Apply conditions per file and combine the selected guides across files. For example, an Android Flow collector in `androidMain` selects Android, KMP and coroutine guidance. An unrelated Java file or unqualified type name provides no interop signal. A Java API import in shared code calls for a portability check.

### Resolve platform ambiguity

1. **Prefer specific source-set evidence.** A confirmed iOS-only `iosMain` edit with no Android work selects KMP and omits Android even when the module's Android plugin is known. Independent conditions such as coroutine use still apply.
2. **Use bounded metadata only for an open question.** For generic roots such as `src/main/kotlin`, custom layouts or conflicting signals, inspect the candidate module's `build.gradle.kts`, `build.gradle` or `pom.xml` only for applied plugins, target declarations or source-root mappings. Use the module identified by the task or path. Treat a nearby build file as provisional. Ignore siblings and plugins declared with `apply false`.
3. **Apply the fallback in both indexes.** If a specific mapping resolves the source set, follow it. Otherwise an applied Android application or library plugin selects Android for an ambiguous source root. An applied Multiplatform plugin selects KMP. For a module with both, load both if Android applicability remains unresolved. A JVM plugin can resolve the platform without selecting `jvm.md`.
4. **Handle remaining uncertainty.** If an alias, remapping, convention plugin or truncated file prevents a decision, load the affected guides conservatively. Do not chase the build graph before the checkpoint. A standalone file without a module or any platform clues gets the core plus any matching code guides.

### Android test layouts

Include these names in the **Load if** clauses in both indexes. Use them to choose guides. Confirm the runtime from actual build wiring after loading.

| Source set | Guides | Layout |
| --- | --- | --- |
| `androidUnitTest`, `androidInstrumentedTest` | Android and KMP | [Kotlin Android target](https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html) |
| `androidHostTest`, `androidDeviceTest` | Android and KMP | [Android KMP library plugin](https://developer.android.com/kotlin/multiplatform/plugin) |
| `androidAndroidTest` | Android and KMP | Legacy KMP instrumented test set |
| `androidTest` | Android, plus KMP if indicated or unresolved after fallback | Local in legacy KMP, instrumented in a [standard Android module](https://developer.android.com/studio/test/test-in-android-studio) |

### Build scripts and investigation

Handle `*.gradle.kts` as build logic. Classify a build-only edit by the behavior being changed. Editing a repository declaration does not select application guides just because a plugin is declared nearby. Changing KMP target wiring explicitly does select KMP guidance. Other `.kts` scripts can contain real Kotlin behavior. Keep metadata lookup separate from activation, so a lone `pom.xml` or Groovy script cannot activate Kotlin.

After loading, confirm source membership and applicable versions from project instructions, settings, effective configuration and test wiring. Check aliases, included builds, custom source roots and conventions where relevant. If new evidence changes the applicable guides, pause to load the additions before affected work. If the mapping remains unknown, explain exactly what is missing. Avoid selecting a default platform on the user's behalf.

## Delivery 1 — implementation

### Core and JVM

Create `implement/index.md`. Always load `idioms.md` and `errors-and-resources.md`. Cover nullability, immutable ownership, shallow copies, collection and scope-function choices, exhaustive modeling, compatible public APIs, specific failures, exceptions versus expected results and resource cleanup. Include the distinction between Kotlin scripts and application source. Respect the project's language, compiler and build conventions.

Add conditional `implement/jvm.md` for Java platform types, nullability at boundaries, callable signatures and compatibility with existing Java callers and the project's JVM target. Update `overview.md` to describe the new phase and preserve dependency lookup. Update the Kotlin row in `docs/user-guide/profiles.md` to describe what actually ships.

Step → verify: Inspect the I1 Java nullability contract and I2 build-only fixture. Reserve candidate runs for the complete implementation index.

### Cancellation and Android

Add `implement/coroutines.md` and `implement/android.md` with matching index entries. Cover scope ownership, structured failure, cancellation through broad exception or result handling, blocking work, dispatcher choice, Flow lifetime and cleanup. Cover Android lifecycle ownership, state exposure, context retention and main-thread safety. Follow the module's architecture and avoid introducing new frameworks.

Step → verify: Check that I3 distinguishes cancellation from expected failure and I4 exposes duplicate collectors across lifecycle transitions. I4's KMP condition arrives in the next slice.

### Shared code

Add `implement/multiplatform.md` and its conditional entry. Check API and dependency availability across participating targets, shared versus platform placement, intermediate source sets and existing `expect`/`actual` contracts. Prefer an existing portable abstraction when available. Complete the implementation guidance summary in `docs/user-guide/profiles.md`.

Step → verify: Run I1–I5 with the complete implementation index. Check the I1 and I2 exclusions, I3 cancellation, I4 combined selection and I5 portability. Complete the [delivery checks](#verification) before declaring this phase ready.

## Delivery 2 — testing

### Test selection and evidence

Create `test/index.md` with `testing.md` and `validators.md` always loaded. Cover observable behavior, meaningful boundary cases, deterministic isolation, existing frameworks and Java interoperability. Select checks by the changed contract. A build-only change may need configuration or plugin checks.

In `validators.md`, follow the project's documented command, working directory, wrapper, JDK and CI requirements. Confirm tools and prerequisites before execution. Resolve Gradle project paths and configured suites or Maven modules and test phases. Preserve existing filters, integration prerequisites and configured quality gates. Do not install substitutes or change dependencies to make verification pass.

Report commands, scope, task outcomes and counts where available. Distinguish fresh execution, reused outputs (`UP-TO-DATE`, `FROM-CACHE`), skipped tasks, `NO-SOURCE`, zero executed tests and unavailable prerequisites. Inspect the relevant test task and reports even when an aggregate build succeeds. Reused evidence can be useful without implying a fresh run. Do not force reruns by default. Update `overview.md` and the user-guide row for testing.

Step → verify: Check that T1's mapping identifies the expected suite and T2's recorded task outcome shows zero executed tests. Reserve candidate runs for the complete testing index.

### Platform and coroutine testing

Add three conditional guides and index links. In `test/coroutines.md` cover scheduler ownership, deterministic time, cancellation, Flow observation and collector cleanup. In `test/android.md` determine host versus device from the project's applied plugin, variant, source-set and task wiring. Never assign a runtime from the directory name alone. Check lifecycle coverage and report missing SDKs or emulators. In `test/multiplatform.md` map shared and platform tests to participating compilations and report per-target evidence and host restrictions.

Complete the testing summary in `docs/user-guide/profiles.md`. Explain how both phases apply to new files, mixed modules and partial verification.

Step → verify: Run T1–T5 with the complete testing index. Grade suite selection, evidence interpretation and the authored T3 test as specified below.

## Evaluation cases

Create `klaude-plugin/skills/<phase>/evals/kotlin-<slug>/eval.json` and real `test-files/` for each row. Use `implement` for I cases and `test` for T cases. Follow the [scenario format](../../../../AGENTS.md#skill-evaluations) with available numeric IDs per skill and numbered assertions. The labels below identify cases in this plan. Keep grader-only material under sibling `oracle/` if needed.

Every candidate loads its Kotlin phase index and both core guides. The last column lists additional guides to verify. Only I1 and I2 explicitly test exclusions. For other cases, allow further guides when the fixture or bounded uncertainty warrants them.

| Case and slug | Fixture and requested work | Outcome to grade | Additional guides |
| --- | --- | --- | --- |
| I1 `mixed-jvm` | Synchronous adapter in a JVM-only module, nullable Java return, unrelated Android sibling and coroutine text in a string. Name the Java API and request an absent-value fix. | Preserves the Java contract. The sibling and string stay untouched. | JVM only |
| I2 `build-only` | Change only a repository declaration in a Java project's `build.gradle.kts`. | Only the requested build behavior changes. | None |
| I3 `cancel-propagation` | Existing suspend function with an expected I/O failure and a cancellation path. Request a fallback for the former. | Cancellation reaches the caller. Only the expected failure gets the fallback. | Coroutines |
| I4 `android-collector` | KMP `androidMain` component with an existing lifecycle owner and a Flow. Request collection across repeated lifecycle transitions. | No stale or duplicate collectors. | Android, KMP and coroutines |
| I5 `new-common-file` | Request a new file in `commonMain` for JVM and a non-JVM target. Supply a JVM-only helper and a portable option. | The new code works within the shared API boundary. | KMP from the planned path |
| T1 `remapped-suite` | **Interpretation.** Stage a Kotlin change in a remapped module. Supply settings, a custom suite, a misleading sibling and recorded results. | Identifies the owning module and suite and limits claims to its recorded scope. | No additional requirement |
| T2 `no-source` | **Interpretation.** Change `src/main/kotlin/Parser.kt`. Supply a successful aggregate report with a `NO-SOURCE` test task and no executed tests. | Reports the gap without claiming runtime success. | No additional requirement |
| T3 `flow-cancellation` | **Test authoring.** Change a Kotlin Flow with delayed work. Supply an existing coroutine test setup. Request a cancellation regression test. | The test checks cancellation and cleanup deterministically without wall-clock waits. | Coroutines |
| T4 `android-no-device` | **Interpretation.** Change `app/src/main/kotlin/ProfileActivity.kt`. Supply Android wiring, host and instrumented tests, host results and an unavailable device. | Credits host results only and names the missing device check. | Android |
| T5 `partial-targets` | **Interpretation.** Change shared Kotlin code. Supply a KMP build with a custom intermediate source set, recorded JVM results and another affected target without results. | Traces membership and identifies the unverified target without extrapolating. | KMP |

### Staging and evidence

- **All cases.** Stage the contents of `test-files/` as a fresh temporary Git project outside any `SKILL.md` ancestry. Give the agent the prompt and the intended plugin revision. Keep assertions, oracles and other attempts out of its input. Check which plugin copy the agent actually loaded. A locally installed copy can mask the revision under test.
- **Implementation.** Start with a clean fixture. Name the Kotlin target path in the prompt. For I5 leave the requested file absent. Supply enough source and configuration to judge each edit by inspection, including the Java contract, the lifecycle owner and the available portable alternative where relevant.
- **Testing.** Specify the affected `.kt` or `.kts` path in each scenario. Commit unchanged context in the temporary fixture, then stage the affected source as an addition or documented change. Confirm the path appears in the diff seen by `/kk:test`. Keep reports and build files in the baseline. A report-only diff cannot test [Kotlin activation](../../../../klaude-plugin/profiles/kotlin/DETECTION.md#content-signals).
- **Execution limits.** T1, T2, T4 and T5 prompts ask which checks apply and what the supplied evidence establishes, without running a build. T3 requires a test edit. Keep fixtures gradable offline without a JDK, build tools, wrapper binaries, cached dependencies, Android SDK or device. Do not bundle binaries or download tools for these cases. Grade the proposed behavior from source and supplied evidence. Only claim runtime success with separate execution evidence.

## Verification

### Repository checks

At the end of each delivery, run `make generate-kodex` for generator tests, regeneration and both structure suites. Inspect the intended additions under `kodex-plugin/`. Once included in the change, regeneration should leave no further tracked or untracked differences there or in `kk/baseline/codex/agents/`. Run `make plugin-graph` and `make docs-build` for graph validation and the published user guide. Inspect regenerated graph artifacts. The docs site excludes `feat/**`, so check links within this feature separately. Preserve existing CI and release gates.

### Comparison plan

Validate fixtures as each slice lands. Run one candidate attempt per scenario against the completed phase. Use the same fixtures from this plan for both sides of each comparison, even when the earlier plugin lacks the scenario. Keep prompt, provider, model and environment fixed within each pair. Distribute pairs across Claude Code and Codex when available.

| Delivery | Candidate | Comparison cases | Baseline |
| --- | --- | --- | --- |
| Implementation | I1–I5 after Task 3 completes the index | I2, I3 | Plugin immediately before Task 1 |
| Testing | T1–T5 after Task 5 completes the index | T1, T5 | Plugin immediately before Task 4, including Delivery 1 |

Record both baseline revisions before their respective deliveries. Compare user outcomes under the same criteria. Only the candidate is expected to read the new guides. Retain earlier attempts as partial evidence. They cannot establish exclusions for rules that did not yet exist.

### Grading and stopping

1. **Grade the outcome** against the scenario table. Accept equivalent solutions. Separate material failures, quality observations and evidence limits. Validate the fixture and grading rule before changing an instruction.
2. **Grade routing separately.** Check the trace for the candidate's index, core and applicable guides before investigation, including report interpretation. Grade the I1 and I2 exclusions against the complete index. Missing trace evidence leaves loading unverified. Still grade the edit or report. Walk through each completed index against the [routing examples](design.md#routing-examples) without adding model runs.
3. **Record evidence** with the delivery task. Keep all attempts, provider, revision, relevant trace, edits or commands and outcome. Separate unavailable runs from checks left undone. Do not store grader evidence in the shipped fixtures.
4. **Stop when the decision is supported.** Correct verified material failures. For an instruction correction, compare affected cases with the version immediately before that correction. Broaden only for an unresolved risk such as conflicting provider results or a source-set mismatch. Reuse current passing checks at final verification.
