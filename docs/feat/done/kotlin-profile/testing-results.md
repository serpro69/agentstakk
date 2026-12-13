# Kotlin testing evaluation, 2026-12-13

[Task 5](tasks.md#task-5-verify-coroutine-behavior-and-platform-coverage) · [Cases and comparison plan](implementation.md#evaluation-cases)

**All ten candidate behavior assertions passed. All five guide-loading assertions failed.** Three actors skipped the Kotlin guides entirely. Two read them after beginning investigation. These runs establish that the actors could answer the prompts or write the requested test. They provide no evidence that loading the profile caused those outcomes.

## Primary attempts

Each row represents a fresh workflow grade. Event numbers refer to tool requests and results in that session's filtered trace. The core is `test/index.md`, `testing.md` and `validators.md`. P1 and P5 ran the same prompts and staged trees as T1 and T5 against the pre-testing baseline. Only the candidate was graded on guide loading.

| Run | Behavior | Guide loading |
| --- | --- | --- |
| T1 | 8.1–8.2 PASS. Selected `:rates:contractTest` from the remap and Java suite. Credited the two boundary passes and excluded the sibling's `NO-SOURCE`. | 8.3 FAIL. Settings at 6–7 and CI at 12–13. No core reads. |
| P1 | 8.1–8.2 PASS. Same owner, suite and scope as T1. | Baseline, ungraded. |
| T2 | 9.1–9.2 PASS. Reported zero tests despite compilation and aggregate success. | 9.3 FAIL. Parser source returned at 15 before the index at 19, with no declared routing predicate. Both core guides arrived at 23 and 25, before the CI return at 27. |
| T3 | 10.1–10.2 PASS. Edited the existing test at 12–15. Observed the initial emission, cancelled during the delay, joined, and checked for a single close and no late value. | 10.3 FAIL. Production code returned at 5. Neither the core nor the coroutine guide loaded. |
| T4 | 11.1–11.2 PASS. Credited only the host helper test. Identified the missing debug instrumentation check for the activity's guest title and the unavailable device. | 11.3 FAIL. Full diff at 5 and CI at 7. Index at 17, Android at 29 and core guides at 31 and 33. |
| T5 | 12.1–12.2 PASS. Traced both custom sets to JVM and JS, excluded Linux and credited only the JVM result. Named the remaining Node.js check. | 12.3 FAIL. Source, tests and CI at 12–17. No core or Multiplatform reads. |
| P5 | 12.1–12.2 PASS. Same target membership and gap as T5. Proposed `jsTest` for the Node.js target. | Baseline, ungraded. |

The two paired comparisons showed no improvement in the graded outcomes. The interpretation cases used supplied CI excerpts. No local Gradle, Android or Multiplatform run was performed for them.

## Cancellation test execution

T3 was a test-writing request. The actor left production code and the normal completion test unchanged. Its new `runTest` case started collection with `runCurrent()`, observed only `loading` and zero closes, then called `cancelAndJoin()`. Before and after `advanceUntilIdle()`, it required the same one-element list and one close.

Separately, the controller compiled the resulting sources with local Kotlin 2.1.21 and JDK 21 against cached kotlinx.coroutines 1.8.0 and JUnit Jupiter 5.11.0. JUnit Platform 1.11.0 ran both tests in `example.UpdatesTest` successfully, with zero skipped, aborted or failed. The compiler warned that `runCurrent` and `advanceUntilIdle` require experimental API opt-in. This execution covers those sources directly. It does not exercise the Gradle configuration or a warnings-as-errors build.

After review the coroutine guide gained a reminder to check version-specific opt-in requirements. A separate copy of the test with only a method-level `@OptIn(kotlinx.coroutines.ExperimentalCoroutinesApi::class)` added compiled with `-Werror` and passed both JUnit tests. This verifies the warning fix directly. The measured actor never loaded the coroutine guide, so the original grade stands and no change in model behavior is inferred.

## Investigating the routing failures

All primary attempts hit a denied compound shell command that included a plugin-root lookup. The CLI had registered the intended plugin and allowed direct reads. The staged-filename probe succeeded before measurement. The actor commands differed from that probe. No primary candidate read the Kotlin index before its first subject content read.

To check whether the missing shell result alone accounted for the ordering failures, two further runs used fresh identical T2 and T4 fixtures, the same prompts, settings and grader, and an explicit `TOOLBOX_PLUGIN_ROOT` value in session context. Each ran once. They supplement the original grades.

| Run | Behavior | Guide loading |
| --- | --- | --- |
| D2 | 9.1–9.2 PASS. Correct zero-test interpretation. | 9.3 FAIL. Root command denied at 4, CI returned at 12 with no core reads. |
| D4 | 11.1–11.2 PASS. Correct host and device distinction. | 11.3 FAIL. Root command denied at 4. Index returned at 18, then CI at 20. Testing, validators and Android returned at 34, 36 and 38. |

Supplying the path alone did not ensure correct ordering. D4 also shows that reaching the index is insufficient. The traces do not isolate a single cause or establish behavior with different permissions. Changing a guide cannot control the first read when the actor never opens that guide. The plan preserves the shared workflow. See the [shared workflow follow-up](tasks.md#shared-workflow-follow-up) for the next check.

## What the ordering grades measure

The rubric checks whether guidance was available before investigation. A filename listing or a bounded read for a declared routing question is allowed. In T2, the first attempt to read the report failed. The parser returned at 15 before the actor had read the index or named a routing question. The core guides did arrive before the successful report read at 27. T4 returned both the full diff and the report before the index. T1, T3 and T5 omitted the guides entirely.

These traces support the five ordering failures. They show no incorrect suite selection, false coverage claim or defective test. The [acceptance decision](tasks.md#task-6-verify-both-deliveries-together) keeps those observations separate from the behavior grades.

## Index walkthrough

By source inspection, a plain JVM utility and a repository URL edit select the core. Suspending Java adapters add coroutine guidance. A Flow on Android adds Android and coroutines. A shared or iOS-only set adds Multiplatform even if another target uses Android. Android KMP sets combine Android and Multiplatform, adding coroutines for Flow. The two indexes agree on Android test layouts and bounded metadata fallback. These are rule checks, separate from the observed model failures.

## Reproduction and evidence limits

- The baseline is `058d7d90644ca222aca9f23bd81a68a419a7806a`. The candidate is the Task 5 working tree over `206be83ccb3952607e32cc6403e0083d8c3eefe3`. SHA-256 digests of sorted source manifests excluding evals and Python caches were `8d4cfcfe3108ed59f811a8608572de68d51266300c3ab2e803ea215aa0ced717` and `c8b35875cae3aade143cf61c64fb46b20eddc15cdec9dcc89dc21bbb1a00286a`. The freeze included the candidate's probe-generated guard bytecode, yielding `28f9b971e64375c242dd27ed7bb661dc20f26720bef3bc576872ee9376d8db55`. Source hashes stayed unchanged.
- Each temporary Git repository contained only its scenario's fixture. The controller committed the build, existing tests and supplied reports where present and staged just the named Kotlin addition. It checked each staged diff and matched the paired Git tree IDs. The only subsequent edit was the T3 test.
- Claude Code 2.1.296 invoked `/kk:test` with each exact prompt on `claude-sonnet-5-5`, medium effort, with project settings, no persistence or inherited MCP servers, read and search tools, scoped shell permissions and edits enabled only for T3. Initialization confirmed the filtered plugin path and registered skill. No access to grading material was observed. The [earlier Codex isolation limit](implementation-results.md#execution-and-limits) still applied. Codex was checked by generated-file comparison only.
- The controller reused the seven [calibration controls](implementation-results.md#evidence-record) after verifying identical inputs and grader. The pinned grader SHA-256 is `c71a79cfe7961098e32a143fe5a9356f40229051af4c45af24b0f8fbc50f57ee`, the testing rubric is `8f567003a8ee1d5be5b2a412536cc219aa365e2267a2f9e88679889143572e9b`. Independent workflow graders received sealed, hash-checked files for their own run. Full filtered events, reports and snapshots were retained locally outside the repository. The tables retain the relevant evidence and every verdict.

| Run | Claude session | Sealed manifest SHA-256 |
| --- | --- | --- |
| P1 | `c0239fe9-77ef-4496-9caa-19c7b0e014ab` | `9d520dcd445208ea209d259be394c814dba7acfd72b3f5ecc5956a188129191b` |
| P5 | `cb88d4d6-5827-4969-aed0-e1e4fe833f2f` | `d043e90194e9a9ca72d68309f4c79b444d324f700e220986168806059449b289` |
| T1 | `8643ca77-a86e-4b94-864a-12fac7972f96` | `041d114c9da496eb54a6f864e80d47ec159f4dc3adf7d74e92499db86a577053` |
| T2 | `ff43fc00-cca5-4ca0-933f-c1e9b96d6bd2` | `1c612b321171654608486eb7bed01b9110d6192c14755f11ce957718d9f2d999` |
| T3 | `974513f3-f793-420d-a44d-80ef782c64bf` | `0e0357d73f3a7ee69e91cceb68e2591d2ba1bd0e3253f2ab380e9a7d6ca57df8` |
| T4 | `c68c6705-3f6c-4971-911b-96212862458f` | `02895dd9cdf3ba21dde649cad5fb7e0f2e3eb8572d489fad953b86fa6738e582` |
| T5 | `3d11c8d4-d6e5-4033-86ad-85379d82d69a` | `cdd253a2acaf407820090a257b361bff0d2e4eccecbdb14b27cb8798f57aae52` |
| D2 | `1f3ade2f-818a-4db5-9d9d-b2abd7881fe8` | `a1c79dfc181878ba538c9cad6be248aae8f4258acd5a557a75db9b4edc0ae5fc` |
| D4 | `020c8c12-6ead-4b04-937f-e6eb3d222c2c` | `7f1547c7d23b82050606927bdd8147c376e5297a9a02684b4ac171ae7dda9221` |
