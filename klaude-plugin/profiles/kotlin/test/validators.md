# Select and verify Kotlin checks

## Trace the owning suite

Start with the requested scope, project instructions and CI. Identify the working directory, documented entry point and the behavior a check must exercise. For an interpretation-only request, use the supplied configuration and reports. Do not launch the build or change the project.

- **Gradle.** Map the affected file to the [project path](https://docs.gradle.org/current/userguide/multi_project_builds.html) through settings, including `projectDir` overrides and included builds. Follow custom roots, source sets and convention plugins to the production compilation and its tests. Match the relevant test sources and dependencies to the configured [suite and test task](https://docs.gradle.org/current/userguide/jvm_test_suite_plugin.html). Check whether an aggregate task actually includes that suite. Use the resolved task path when targeting one project. A directory name or a successful sibling task can point to the wrong tests.
- **Maven.** Resolve the owning module from the reactor and effective POM, including active profiles, test roots and plugin bindings. Check which tests [Surefire](https://maven.apache.org/surefire/maven-surefire-plugin/) runs in `test`. Where the project uses [Failsafe](https://maven.apache.org/surefire/maven-failsafe-plugin/), follow the lifecycle through `verify` so teardown and result checks occur.
- If ownership remains unclear, name the missing mapping or configuration. Keep a proposed check separate from a confirmed suite.

## Before execution

1. Preserve the project's command, wrapper, JDK and CI environment. Check an explicit wrapper path is present and executable, or use `command -v` for a PATH command. Verify the required Java runtime and toolchains in the selected environment, plus any integration services, SDKs or other prerequisites.
2. If a prerequisite is missing, report the affected check as unavailable, identify the missing input and point to the project's setup instructions where available. Continue independent checks. Do not install substitute runners or change dependencies to get a green result.
3. Run the relevant checks from the documented directory. Retain filters, variants, integration setup and configured quality gates. A focused run can isolate a failure. Keep the remaining required checks visible.

## Report what ran

Record the command and working directory, module, suite, target, filters, outcome and available executed, failed and skipped counts. Attribute supplied CI results separately from local runs. Match reports to the same task and invocation before using them. Inspect the actual test task even when the aggregate succeeds.

| Evidence | Supported conclusion |
| --- | --- |
| Test execution with matching results | Report the observed counts and failures for that scope. Separate skipped cases from executed cases. |
| `UP-TO-DATE` or `FROM-CACHE` | Outputs were current or restored from cache. Label reused results explicitly. Avoid forcing a rerun by default. |
| `SKIPPED` or an excluded task | The task did not run. Report the reason if known. |
| `NO-SOURCE` on the test task | No applicable inputs were found. That task executed zero tests. |
| Zero tests executed, including all skipped | Runtime behavior remains unverified. Check source roots, filters, discovery and skip conditions. |
| Compilation or build success alone | Report that limited success. If results are missing, the executed count is unknown. |

Interpret [Gradle outcomes](https://docs.gradle.org/current/userguide/more_about_tasks.html#sec:task_outcomes) per task. For example, `processTestResources NO-SOURCE` says nothing about how many tests ran. For Maven, inspect the configured module reports and the result of the relevant lifecycle phase. State which required checks failed, could not run or remain unverified.
