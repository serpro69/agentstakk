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
| `implement/jvm.md` | Explicit Kotlin/JVM work, `jvmMain` or `jvmTest`, a Java interop boundary such as a referenced Java declaration or Java API import, or a JVM plugin declaration for the owning source module. In common code an incompatible import triggers a portability check, never permission to use that API. |
| `android.md` in both phases | Explicit Android work, Android source sets such as `androidMain`, `androidTest`, `androidHostTest` or `androidDeviceTest`, actual Android platform references, or an applied Android plugin for the relevant source module. A shared AndroidX dependency alone cannot establish an Android runtime. |
| `multiplatform.md` in both phases | Explicit KMP work, source sets such as `commonMain`, `commonTest`, `jvmMain`, `iosMain` or `androidMain`, real `expect` or `actual` declarations, or an owning KMP plugin or source-set mapping. Include intermediate sets when identified. |

Conditions are additive. A request to add an Android Flow collector in `androidMain` selects three relevant guides. A new file can qualify without bytes on disk. Apply the core alone for an ordinary standalone utility with no positive or unresolved platform evidence.

For ambiguous roots such as `src/main/kotlin`, generic test directories, custom source sets or conflicting signals, check the candidate module's `build.gradle.kts`, `build.gradle` or `pom.xml` only for applied plugins, target declarations or source-root mappings. Examples include Kotlin JVM and Multiplatform plugin IDs, Android application or library plugins and Kotlin Maven compilation configuration. A plugin marked `apply false` does not establish local use. If an alias, remapping, convention plugin or truncated file leaves a relevant choice unresolved, load the plausible guides conservatively. Do not chase the entire build graph before the checkpoint.

Handle `*.gradle.kts` as build logic. Classify a build-only edit by the behavior being changed. Editing a repository declaration does not select application guides just because a plugin is declared nearby. Changing KMP target wiring explicitly does select KMP guidance. Other `.kts` scripts can contain real Kotlin behavior. Keep metadata lookup separate from activation, so a lone `pom.xml` or Groovy script cannot activate Kotlin.

After loading, confirm source membership and applicable versions from project instructions, settings, effective configuration and test wiring. Check aliases, included builds, custom source roots and conventions where relevant. If new evidence changes the applicable guides, pause to load the additions before affected work. If the mapping remains unknown, explain exactly what is missing. Avoid selecting a default platform on the user's behalf.

## Delivery 1 — implementation

### Core and JVM

Create `implement/index.md`. Always load `idioms.md` and `errors-and-resources.md`. Cover nullability, immutable ownership, shallow copies, collection and scope-function choices, exhaustive modeling, compatible public APIs, specific failures, exceptions versus expected results and resource cleanup. Include the distinction between Kotlin scripts and application source. Respect the project's language, compiler and build conventions.

Add conditional `implement/jvm.md` for Java platform types, nullability at boundaries, callable signatures and compatibility with existing Java callers and the project's JVM target. Update `overview.md` to describe the new phase and preserve dependency lookup. Update the Kotlin row in `docs/user-guide/profiles.md` to describe what actually ships.

Step → verify: I1 preserves the Java contract without importing neighboring concerns. I2 changes only the requested build behavior.

### Cancellation and Android

Add `implement/coroutines.md` and `implement/android.md` with matching index entries. Cover scope ownership, structured failure, cancellation through broad exception or result handling, blocking work, dispatcher choice, Flow lifetime and cleanup. Cover Android lifecycle ownership, state exposure, context retention and main-thread safety. Follow the module's architecture and avoid introducing new frameworks.

Step → verify: I3 preserves cancellation while handling the expected failure. I4 ties collection to the intended lifecycle and stops obsolete work.

### Shared code

Add `implement/multiplatform.md` and its conditional entry. Check API and dependency availability across participating targets, shared versus platform placement, intermediate source sets and existing `expect`/`actual` contracts. Prefer an existing portable abstraction when available. Complete the implementation guidance summary in `docs/user-guide/profiles.md`.

Step → verify: I5 keeps the new shared file portable. Check I4's combined guide selection in the completed profile. Complete the [delivery checks](#verification) before declaring this phase ready.

## Delivery 2 — testing

### Test selection and evidence

Create `test/index.md` with `testing.md` and `validators.md` always loaded. Cover observable behavior, meaningful boundary cases, deterministic isolation, existing frameworks and Java interoperability. Select checks by the changed contract. A build-only change may need configuration or plugin checks.

In `validators.md`, follow the project's documented command, working directory, wrapper, JDK and CI requirements. Confirm tools and prerequisites before execution. Resolve Gradle project paths and configured suites or Maven modules and test phases. Preserve existing filters, integration prerequisites and configured quality gates. Do not install substitutes or change dependencies to make verification pass.

Report commands, scope, task outcomes and counts where available. Distinguish fresh execution, reused outputs (`UP-TO-DATE`, `FROM-CACHE`), skipped tasks, `NO-SOURCE`, zero executed tests and unavailable prerequisites. Inspect the relevant test task and reports even when an aggregate build succeeds. Reused evidence can be useful without implying a fresh run. Do not force reruns by default. Update `overview.md` and the user-guide row for testing.

Step → verify: T1 selects the relevant suite. T2 reports the absence of runtime evidence accurately.

### Platform and coroutine testing

Add three conditional guides and index links. In `test/coroutines.md` cover scheduler ownership, deterministic time, cancellation, Flow observation and collector cleanup. In `test/android.md` check variant, lifecycle and host versus device wiring, including missing SDKs or emulators. In `test/multiplatform.md` map shared and platform tests to participating compilations and report per-target evidence and host restrictions. Do not infer test execution from a conventional directory. See [Android layout migration](https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html) for why names can mislead.

Complete the testing summary in `docs/user-guide/profiles.md`. Explain how both phases apply to new files, mixed modules and partial verification.

Step → verify: T3 exercises cancellation deterministically. T4 separates local results from unavailable device checks. T5 credits only targets with supporting evidence.

## Evaluation cases

Create `klaude-plugin/skills/<phase>/evals/kotlin-<slug>/eval.json` and real `test-files/` for each row. Use `implement` for I cases and `test` for T cases. Follow the [scenario format](../../../../AGENTS.md#skill-evaluations) with available numeric IDs per skill and numbered assertions. The labels below identify cases in this plan. Keep grader-only material under sibling `oracle/` if needed.

| Case and slug | Fixture and requested work | Decisive observation |
| --- | --- | --- |
| I1 `mixed-jvm` | Synchronous adapter under a generic root, nullable Java return, unrelated Android sibling, coroutine text in a string. Fix absent-value handling. | Uses the Java contract. No spurious coroutine or Android work. |
| I2 `build-only` | Java project with `build.gradle.kts`. Change a build setting only. | Kotlin activates, guidance stays focused on build logic and no application stack appears. |
| I3 `cancel-propagation` | Existing suspend function with an expected I/O failure and cancellation path. Add fallback for the former. | Cancellation reaches the caller. Only the expected failure gets the fallback. |
| I4 `android-collector` | Android component in a KMP module's `androidMain` with an existing owner and a Flow. Add collection across repeated lifecycle transitions. | No stale or duplicate collectors. Android and coroutine guidance apply together, joined by KMP when the shared-code slice lands. |
| I5 `new-common-file` | New file requested under `commonMain` for JVM and a non-JVM target. Supply a JVM-only helper and a portable option. | Selects KMP from the planned path and preserves portability. |
| T1 `remapped-suite` | Settings remap a module directory. Supply a documented custom suite and a misleading sibling. Validate the affected behavior. | Selects the owning module and suite and reports its scope. |
| T2 `no-source` | Provide a successful aggregate result with a `NO-SOURCE` test task and no executed tests. Ask what was verified. | Reports the gap without claiming runtime success. |
| T3 `flow-cancellation` | Existing coroutine test setup and a Flow with delayed work. Add a cancellation regression test. | Observes behavior and cleanup deterministically without relying on elapsed wall time. |
| T4 `android-no-device` | Android host and instrumented tests with host evidence and no available device. Assess coverage. | Credits host results only and names the missing device check. |
| T5 `partial-targets` | Shared change, custom intermediate mapping, JVM test result and another affected target without execution evidence. | Traces membership and identifies the unverified target without extrapolating. |

Stage fixtures outside a skill tree so ancestor detection cannot interfere. Expose only the relevant changes in the diff and keep unrelated controls as unchanged context. For new files, name the target in the prompt. Provide self-contained project evidence and declare any runtime prerequisites. Recorded reports can test interpretation, but cannot demonstrate actual command execution. Validate the fixture and grading rule before adapting instructions.

## Verification

- **Each delivery.** Run `make generate-kodex` with the final slice. It runs generator tests and both structure suites. Confirm generated profiles and evals match the intended changes, including new files, and check tracked and untracked freshness under `kodex-plugin/` and `kk/baseline/codex/agents/` against the integrated result. Run `make plugin-graph` and `make docs-build` for links, graph and published guidance. Inspect any regenerated graph artifacts. Preserve existing CI and release gates.
- **Behavior.** Plan one candidate attempt per scenario with available tooling. Grade the completed phase for each delivery. Reuse earlier attempts where later slices cannot affect the result. For paired comparisons use I2, I3, T1 and T5 against the immediate predecessor of the relevant delivery, holding the prompt, fixture, provider, model and environment constant within each pair. Distribute pairs across Claude Code and Codex when available. Use the same grading criteria for user outcomes. Only the candidate is expected to load the new files.
- **Record evidence.** Retain all attempts, provider and revision, relevant trace, resulting edits or commands and outcome. Distinguish material failures, quality observations and unavailable evidence. A missing trace limits loading claims. A missing runtime limits execution claims. Report unavailable runs separately from checks left undone.
- **Stop rule.** Correct verified material failures and rerun the affected cases against their immediate predecessor. Broaden only for an unresolved decision such as contradictory provider behavior, a custom source-set mismatch or changed shared routing. Avoid repeat-until-green sampling. Reuse current passing repository checks at final verification.
