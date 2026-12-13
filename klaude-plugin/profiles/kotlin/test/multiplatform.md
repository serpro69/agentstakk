# Kotlin Multiplatform test coverage

Trace the changed source set through the [source-set hierarchy](https://kotlinlang.org/docs/multiplatform/multiplatform-advanced-project-structure.html) to each consuming compilation. Follow `dependsOn` from the platform sets back to their shared parents. A custom intermediate set can serve only a subset of the module's targets.

Map the relevant tests separately. Check the shared and platform test roots, [compilation associations](https://kotlinlang.org/docs/multiplatform/multiplatform-configure-compilations.html) and configured test tasks. A test in shared source is exercised through the [target's test run](https://kotlinlang.org/docs/multiplatform/multiplatform-run-tests.html). For an `expect` or `actual` change, check which implementations those runs use.

For each affected target, identify the applicable check and runtime. Check host restrictions, toolchains and required runtimes before execution. Match reports to the target and task, even behind an aggregate command. Distinguish compilation, executed tests, reused outputs, unavailable hosts and missing results. A passing JVM run leaves other targets unverified without their own evidence.
