# Kotlin implementation and testing guidance

[Implementation plan](implementation.md) · [Tasks](tasks.md)

## Problem and outcome

Developers using Claude Code and Codex need changes that fit the Kotlin module they are editing and a reliable account of what their tests covered. A developer working on a shared library should be able to tell whether a change works on the JVM, whether Android device tests ran and which other targets remain unverified.

The [Kotlin profile](../../../../klaude-plugin/profiles/kotlin/overview.md) already activates on `.kt` and `.kts` files. It supplies review checklists only. Extend it for two recurring workflows in existing projects, including new files and modules, mixed Java and Kotlin code and multi-module builds. Keep one profile across JVM, Android and Kotlin Multiplatform (KMP).

1. **Implementation.** Before editing, `/kk:implement` loads guidance for the language features and platforms involved. Changes preserve Java contracts, coroutine cancellation, Android ownership and source-set portability where applicable.
2. **Testing.** Before running checks, `/kk:test` loads guidance for authoring tests and selecting the project's validators. It reports the scope and limits of the evidence by module and target.

These are two independently verifiable deliveries. Both use existing Markdown entry points and generated Codex copies. No service, persistent state or new runtime dependency is needed.

## Decision

**Start with the file and the stated task. Confirm build ownership before acting on platform assumptions.** Deciding which instructions to read and deciding which tests prove a change are separate questions.

**Activation.** Follow the [shared detection procedure](../../../../klaude-plugin/skills/_shared/profile-detection.md). Kotlin requires a `.kt` or `.kts` path in the skill's input. For implementation this includes planned target paths and the accumulated diff. For testing it means the changed files during the feature or the feature file list after implementation. A new file can qualify by path before it exists. Task prose, reports and neighboring files outside that input cannot activate Kotlin.

**Guide selection.** Once Kotlin is active, load the phase core and resolve its additive **Load if** rules. Each index has **Always load** and **Conditional** sections. The [routing contract](implementation.md#routing-contract) defines which additional evidence may inform a decision.

1. **Select candidate guides.** Check already known task signals, conventional source-set names and real code constructs. Planned constructs can select guides for a new file. Do not read full plans early. A mention in a string, an unrelated module or a dependency declaration alone does not establish use of a language feature.
2. **Resolve ambiguity within the routing limit.** A known source-set scope takes precedence over the module's other targets. Use module metadata only to resolve an open question about that scope. A JVM plugin alone says nothing about Java interoperability. Only inspect candidate files for predicates declared in the phase index. Log the path and predicate, read at most about 16 KiB per candidate and load the affected guides conservatively when a condition remains undecidable. Never run the build to decide what to read.
3. **Investigate after loading.** Read all selected instructions, satisfy the consuming workflow's checkpoint and establish actual project ownership, source sets, versions and commands. If investigation reveals a newly applicable guide, load it before the affected edit or test. Apply advice only where supported by the resolved context.

[Gradle project paths can differ from directories](https://docs.gradle.org/current/userguide/multi_project_builds.html). [KMP compilation membership](https://kotlinlang.org/docs/multiplatform/multiplatform-configure-compilations.html#compilation-of-the-source-set-hierarchy) can also cross source sets. A nearby build script and a module's target list are useful clues. Neither proves which tests exercise a file.

### Routing examples

Each row assumes only the signals shown. Combine matching rows for mixed changes. Both phases load their entire core, then apply the parts relevant to the task.

| Change | Additional guides | Evidence needed before acting |
| --- | --- | --- |
| Plain synchronous utility under `src/main/kotlin` in a JVM-only module, no interop or JVM-specific work | None | Preserve the existing contract and toolchain. |
| Suspending Kotlin adapter calling a Java API | JVM interoperability in implementation, coroutines in both phases | Check Java callers, nullability, cancellation and the owning suite. |
| Android component collecting a Flow | Android and coroutines | Identify lifecycle owner and relevant host or device checks. |
| Shared KMP code | Multiplatform | Identify participating compilations and dependencies available to all of them. |
| iOS-only `iosMain` edit in a module that also targets Android | Multiplatform only | Check the iOS source-set mapping. The module's Android target alone adds no Android guidance. |
| KMP Android source set | Multiplatform and Android | Confirm actual platform and test wiring, including custom layouts. |
| Repository declaration in a Java project's `build.gradle.kts` | None | Apply the core's build-script guidance and check the affected build behavior. |

## Guidance and sources

Hand-author short, self-contained instructions. Explain the failure a rule prevents, the evidence that makes it applicable and how to verify the outcome. Distinguish language guarantees from recommendations and example project choices. Check version-sensitive advice against the project's resolved versions. Link specific official sources near consequential rules. A routine edit should not require fetching every reference.

| Topic | Authoritative starting points |
| --- | --- |
| Kotlin and public APIs | [Idioms](https://kotlinlang.org/docs/idioms.html), [library guidelines](https://kotlinlang.org/docs/api-guidelines-introduction.html), [Java interoperability](https://kotlinlang.org/docs/java-interop.html) |
| Concurrency | [Coroutines](https://kotlinlang.org/docs/coroutines-basics.html), [Flow](https://kotlinlang.org/docs/coroutines-flow.html), [coroutine testing](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/) |
| Android | [Coroutine ownership and cancellation](https://developer.android.com/kotlin/coroutines/coroutines-best-practices), [local and instrumented tests](https://developer.android.com/training/testing/fundamentals), [testing coroutines](https://developer.android.com/kotlin/coroutines/test) |
| Multiplatform | [Source sets](https://kotlinlang.org/docs/multiplatform/multiplatform-discover-project.html), [expected and actual declarations](https://kotlinlang.org/docs/multiplatform/multiplatform-expect-actual.html), [testing](https://kotlinlang.org/docs/multiplatform/multiplatform-run-tests.html) |
| Build and verification | [Gradle JVM tests](https://docs.gradle.org/current/userguide/java_testing.html), [task outcomes](https://docs.gradle.org/current/userguide/more_about_tasks.html#sec:task_outcomes), [Maven Surefire](https://maven.apache.org/surefire/maven-surefire-plugin/) |

Use official release notes and upstream tool documentation for version-specific exceptions. [Now in Android](https://github.com/android/nowinandroid) and the [Kotlin KMP sample](https://github.com/Kotlin/kmp-production-sample) illustrate choices a project might make. They do not prescribe a stack.

## Success criteria

Deliver [ten scenarios](implementation.md#evaluation-cases), five per phase. Check both generated and canonical guidance and compare selected cases with the [baseline for each delivery](implementation.md#comparison-plan). Grade candidate guide loading separately from the resulting edit, suite selection or interpretation of supplied reports. Check the benign controls against the completed index, when every competing rule exists. Record a verdict and evidence limits per attempted case.

The scenarios assess source edits, test selection and interpretation of supplied evidence. They can establish whether the agent chose the right suite and described its coverage accurately. They cannot establish that a command or an authored test runs successfully without separate execution evidence. In real projects, `/kk:test` still runs the applicable checks and reports unavailable prerequisites.

A demonstrated cancellation bug, platform dependency leaking into shared code, wrong module selection or claim that an unrun suite passed warrants correction. Investigate the fixture and grading rule before attributing a failure to the profile. Report missing hosts, tools or traces separately. Do not infer reliability from a small sample. Existing repository and release checks remain in force.

## Assumptions

- File and task signals keep the ordinary synchronous and build-only controls focused. Check selected guides and reads in the evaluation trace.
- An existing project's configuration or documented commands normally identify the relevant suites after loading. Check this against a remapped project and recorded results for a subset of targets. If ownership stays ambiguous, state the gap rather than guessing a task.
- The existing phase indexes can express these decisions for both providers. Verify generated instructions, fixtures and behavior before considering a change to shared routing.

## Not Doing

- **Project scaffolding.** The intended users already have a project, even when adding a module.
- **Framework catalogs and prescribed tooling.** Project conventions decide which frameworks, linters and runners to use.
- **Vendoring.** Concise guidance drawn from official sources avoids an upstream synchronization pipeline.
- **Detection, review and other phase changes.** Existing activation covers the intended files. The gap is confined to implementation and testing.
- **A new evaluation harness.** Existing fixture conventions and targeted runs can answer the adoption questions.

## Rejected Alternatives

- **Always inspect module metadata first.** This can reveal custom roots earlier, but adds work to simple edits and still requires resolving source-set membership. File-first selection with bounded fallback handles ambiguity before full investigation.
- **Import a third-party Kotlin guide wholesale.** The material would still need to be adapted to two workflows, platform-specific conditions and project versions. Hand-authoring keeps the relevant decisions close to their official sources.
