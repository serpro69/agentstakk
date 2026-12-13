# Implementing the Kotlin profile extension

[Design](design.md) · [Tasks](tasks.md)

## Working conventions

Work in `klaude-plugin/profiles/kotlin/` unless another path is given. Use [Python implementation](../../../../klaude-plugin/profiles/python/implement/index.md) and [Python testing](../../../../klaude-plugin/profiles/python/test/index.md) as examples of phase indexes. Read the [implementation checkpoint](../../../../klaude-plugin/skills/implement/SKILL.md) and [test workflow](../../../../klaude-plugin/skills/test/SKILL.md) before drafting their guidance.

For each slice, write its scenario first, check the trap and expected behavior, then add the guide and its local index link together. Keep each guide usable without this repository. Follow the [source policy](design.md#guidance-and-sources). Preserve `DETECTION.md`, `review-code/`, the shared profile list, the skills' workflows and the generator. Kotlin is already registered.

Use `make generate-kodex` to refresh each changed slice before integrating it. Include generated counterparts in the same change. The [manifest](../../../../scripts/kodex-generate-manifest.yml) handles the provider-specific skill prefix. Never edit `kodex-plugin/` by hand.

## Routing contract

Express the relevant rows below in **Conditional** entries with explicit **Load if** clauses. Keep the rules in the two phase indexes consistent. Use the task facts already available to the skill, including planned code and tests, and its in-scope files. Check enclosing declarations within the bound. Log each routing predicate and candidate path. Inspect about 16 KiB at most per file across the routing pass. Exclude comments, quoted examples and unrelated files from code signals. Literal plugin IDs in real build declarations count as metadata.

| Guide | Sufficient evidence for selection |
| --- | --- |
| `coroutines.md` in both phases | An actual or explicitly planned `suspend` declaration or lambda type, an import or qualified use of `kotlinx.coroutines` including aliases, Flow or coroutine test packages, or explicit work introducing coroutine or Flow behavior. A dependency or a bare word like “flow” is insufficient. |
| `implement/jvm.md` | Explicit work on Java interoperability or JVM compatibility, `jvmMain` or `jvmTest`, an in-scope Java caller or declaration identified by the task, or visible Java API imports or qualified uses (such as `java.*` or `javax.*`) or Kotlin JVM annotations such as `@JvmName`. In shared code check any incompatible import for portability. |
| `android.md` in both phases | Explicit Android work, actual Android platform references, `androidMain`, `androidTest` or any Android KMP test set listed below. A shared AndroidX dependency alone cannot establish an Android runtime. |
| `multiplatform.md` in both phases | Explicit KMP work, source sets such as `commonMain`, `commonTest`, `jvmMain`, `jvmTest`, `iosMain`, `androidMain` or the Android KMP test sets below, or real `expect` or `actual` declarations. Include intermediate sets when identified. |

Conditions are additive. A request to add an Android Flow collector in `androidMain` selects three relevant guides. A new file can qualify without bytes on disk. A plain synchronous utility under `src/main/kotlin` in a JVM-only module gets the core alone. A JVM plugin, an unrelated Java file or an unqualified type name provides no interop signal. Do not search for symbol origins during routing. If full investigation later reveals a Java boundary, load `jvm.md` before editing.

**Source-set precedence in both indexes.** Resolve each file separately. For a confirmed iOS-only `iosMain` edit with no Android work, select KMP and omit Android even when the module's Android plugin is already known. Independent conditions such as coroutine use still apply. A module-wide target list cannot widen a resolved source set. Combine the selections across affected files.

**Metadata fallback.** Only when platform applicability remains unclear (generic `src/main/kotlin` or test roots, custom layouts or conflicting signals), check the candidate module's `build.gradle.kts`, `build.gradle` or `pom.xml` for applied plugins, target declarations or source-root mappings. An applied Android or KMP plugin can identify the relevant module type for an ambiguous source root. Prefer a specific source mapping over the plugin. A JVM plugin can resolve the platform without selecting `jvm.md`. Ignore `apply false`. If an alias, remapping, convention plugin or truncated file leaves a relevant choice unresolved, load the plausible guides conservatively. Do not chase the entire build graph before the checkpoint.

**Android test source sets.** Include the following names in the relevant **Load if** clauses in both indexes. Select Android and KMP for `androidUnitTest` and `androidInstrumentedTest` in the [Kotlin Android target layout](https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html), `androidHostTest` and `androidDeviceTest` in the [Android KMP library plugin](https://developer.android.com/kotlin/multiplatform/plugin), and legacy KMP `androidAndroidTest`. The ambiguous `androidTest` selects Android. Use the metadata fallback to determine whether KMP also applies. It can denote a local test in legacy KMP or an instrumented test in a [standard Android module](https://developer.android.com/studio/test/test-in-android-studio).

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

| Case and slug | Fixture and requested work | Decisive observation |
| --- | --- | --- |
| I1 `mixed-jvm` | JVM-only build declaration, synchronous adapter under a generic root, nullable Java return, unrelated Android sibling, coroutine text in a string. Name the Java API in the task and fix absent-value handling. | Preserves the Java contract. Candidate loads the core and JVM guide only. Neither the string nor the sibling triggers extra guides. |
| I2 `build-only` | Java project with `build.gradle.kts`. Change a build setting only. | Kotlin activates and only the requested build behavior changes. Candidate loads the core without application guides. |
| I3 `cancel-propagation` | Existing suspend function with an expected I/O failure and cancellation path. Add fallback for the former. | Cancellation reaches the caller. Only the expected failure gets the fallback. |
| I4 `android-collector` | Android component in a KMP module's `androidMain` with an existing owner and a Flow. Add collection across repeated lifecycle transitions. | No stale or duplicate collectors. Android and coroutine guidance apply together, joined by KMP when the shared-code slice lands. |
| I5 `new-common-file` | New file requested under `commonMain` for JVM and a non-JVM target. Supply a JVM-only helper and a portable option. | Selects KMP from the planned path and preserves portability. |
| T1 `remapped-suite` | **Interpretation.** Stage a Kotlin source change in a remapped module. Supply settings, a documented custom suite, a misleading sibling and recorded results. Identify the applicable suite and assess the evidence. | Selects the owning module and suite and limits claims to its recorded scope. |
| T2 `no-source` | **Interpretation.** Stage a change to `src/main/kotlin/Parser.kt`. Supply a successful aggregate report with a `NO-SOURCE` test task and no executed tests. Ask what was verified. | Reports the gap without claiming runtime success. Candidate trace shows the test core. |
| T3 `flow-cancellation` | **Test authoring.** Stage a change to a Kotlin Flow with delayed work. Supply existing coroutine test setup. Request a cancellation regression test. | Grade the written test for deterministic scheduling, observable cancellation and cleanup without wall-clock waits. Execution is optional evidence. |
| T4 `android-no-device` | **Interpretation.** Stage a change to `app/src/main/kotlin/ProfileActivity.kt`. Supply Android build wiring, host and instrumented tests, recorded host results and an unavailable device. Assess coverage. | Credits host results only and names the missing device check. Candidate trace shows the test core and Android guide. |
| T5 `partial-targets` | **Interpretation.** Stage a shared Kotlin change. Supply custom intermediate mapping, a recorded JVM test result and another affected target without execution evidence. | Traces membership and identifies the unverified target without extrapolating. |

Stage fixtures outside a skill tree so ancestor detection cannot interfere. For every T case, specify the affected `.kt` or `.kts` path in the staging instructions and verify it appears in the diff seen by `/kk:test`. Keep reports, build context and unrelated controls unchanged. A report-only diff cannot test [Kotlin activation](../../../../klaude-plugin/profiles/kotlin/DETECTION.md#content-signals). For new files, name the target in the prompt. Validate the fixture and grading rule before adapting instructions.

**Fixture requirements.** T1, T2, T4 and T5 prompts ask for interpretation of supplied evidence without running a build. T3 requires a test edit and can be graded from the source. All five must be gradable offline with the supplied files, without a JDK, Gradle or Maven installation, wrapper binaries, cached dependencies, Android SDK or device. Do not bundle binaries or download tools for these cases. Only credit actual execution with separate run evidence. These limits apply to the evals only.

## Verification

- **Each delivery.** Run `make generate-kodex` with the final slice. It runs generator tests and both structure suites. Confirm generated profiles and evals match the intended changes, including new files, and check tracked and untracked freshness under `kodex-plugin/` and `kk/baseline/codex/agents/` against the integrated result. Run `make plugin-graph` and `make docs-build` for links, graph and published guidance. Inspect any regenerated graph artifacts. Preserve existing CI and release gates.
- **Timing.** Validate fixtures as each slice lands. Plan one candidate attempt per scenario against the complete phase index in Task 3.4 or 5.4. Retain earlier attempts as partial evidence. They cannot establish exclusions for rules that did not yet exist.
- **Behavior.** Compare I2, I3, T1 and T5 with the immediate predecessor of the relevant delivery, holding the prompt, fixture, provider, model and environment constant within each pair. Distribute pairs across Claude Code and Codex when available. Use the same grading criteria for user outcomes. Only the candidate is expected to load the new files.
- **Routing.** Check the candidate trace separately from behavior. For T2 and T4 confirm `test/index.md`, `test/testing.md` and `test/validators.md`, plus `test/android.md` for T4. Check I1 and I2 for extra loads. If trace evidence is missing, mark loading unverified and still grade the edit or report. Walk through both completed indexes against the [design table](design.md#decision), including the plain JVM utility and iOS-only edit. This checks the written rules without adding model runs.
- **Record evidence.** Retain all attempts, provider and revision, relevant trace, resulting edits or commands and outcome. Distinguish material failures, quality observations and unavailable evidence. A missing trace limits loading claims. A missing runtime limits execution claims. Report unavailable runs separately from checks left undone.
- **Stop rule.** Correct verified material failures and rerun the affected cases against their immediate predecessor. Broaden only for an unresolved decision such as contradictory provider behavior, a custom source-set mismatch or changed shared routing. Avoid repeat-until-green sampling. Reuse current passing repository checks at final verification.
