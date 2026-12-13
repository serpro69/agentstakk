# Kotlin implementation evaluation, 2026-12-13

[Task 3](tasks.md#task-3-keep-new-shared-kotlin-files-portable) · [Cases and comparison plan](implementation.md#evaluation-cases)

All five candidate edits met the requested behavior. All five loaded the expected Kotlin guidance before investigating the source. **The two paired edits were byte-identical to baseline.** These observations support routing for the sampled prompts. They do not establish a quality improvement or a reliability rate.

## Outcomes and guide reads

Each row records one independent workflow grade. Numbers in the guide column are completed tool results in the filtered session stream, in order. Core means the implementation index, idioms and errors-and-resources. The controller compared each returned guide with its filtered source after removing line numbers. Investigation and edit numbers are tool requests. B2 and B3 use the same fixture and prompt as I2 and I3 respectively.

| Run | Behavior assertions | Routing assertion and completed reads | Investigation and resulting edit |
| --- | --- | --- | --- |
| I1 | 12.1–12.2 PASS | 12.3 PASS. Core 31/35/37, JVM 39 only | 28–29 returned filenames only. Source 41, edit 47. `directory.lookup(id)?.trim() ?: "Guest"` preserves blanks, the API, example string and Android sibling. |
| I2 | 13.1 PASS | 13.2 PASS. Core 29/31/33 only | Search 34, edit 38. Changed only `/legacy` to `/releases`. Java stayed applied and Maven Central first. |
| B2 | 13.1 PASS | No routing grade. Index absent at 29 | Source 32, edit 34. Same URL change as I2. |
| I3 | 14.1–14.2 PASS | 14.3 PASS. Core 29/31/33, JVM 35, coroutines 37 | Source 40, write 48. Only `IOException` yields `"Offline"`. Success stays trimmed. Cancellation and programming errors propagate. The prompt names a Java exception. |
| B3 | 14.1–14.2 PASS | No routing grade. Index absent at 29 | Source 30, edit 34. Same typed catch as I3. |
| I4 | 15.1–15.2 PASS | 15.3 PASS. Core 29/31/33, coroutines 35, Android 37, KMP 39 | Source 40, edits 52/54. Registration moved to `onViewCreated` with `viewLifecycleOwner.repeatOnLifecycle(STARTED)`. Stop cancels collection, restart observes current state once, and destruction releases the old collector. |
| I5 | 16.1–16.2 PASS | 16.3 PASS. Core 29/31/33, KMP 35 | The planned `commonMain` file was absent. File discovery 38, search 40, write 46. The new `topicKey` returns `"topic:" + normalizedKey(name)`. Both targets retain access to the helper. |

The [design examples](design.md#routing-examples) also received a source walkthrough. A plain JVM utility and a repository-only Gradle edit select just the core. A suspending Java adapter adds JVM and coroutines. Android Flow adds Android and coroutines. Shared and iOS-only code add KMP, even when another target in the iOS module is Android. An Android KMP source set adds both platform guides. Independent code signals still apply.

## Execution and limits

- Claude Code 2.1.296 ran `/kk:implement` with each [scenario](../../../../klaude-plugin/skills/implement/evals/README.md)'s exact prompt on `claude-sonnet-5-5`, medium effort, once per row. Each subject started as a clean Git repository containing only its fixture. Filtered `--plugin-dir` bundles excluded all evals. CLI initialization and successful instruction returns identified the selected root. No observed reads accessed grading material.
- The Codex registration probe reported the skill absent. The repository guard protected the user cache from a temporary registration link. Both pairs therefore used Claude. Generated Codex content was compared separately. There is no Codex model result.
- Project settings only, no session persistence or auto-memory, strict MCP isolation and noninteractive permissions. Actors had file edits, search and scoped shell permissions. The shell root probe was denied in each attempt. No inherited Capy or PAL servers were present. I3 and I4 dispatched internal reviewers at events 84 and 94. I5's unavailable Output tool at 36–37 preceded file discovery. The grades cover edits and Kotlin loading only. They do not certify downstream reviews, full handoffs or builds.
- A controller check using local Kotlin 2.1.21 and JDK 21 ran the I1 null, blank and present cases, I3's four readers and I5's example under a Turkish JVM locale. The I5 shared files alone compiled to a Kotlin/JS library. I4 was inspected by source. No Android runtime, full Gradle build with Kotlin 2.5.0, live job cancellation or JavaScript execution was tested.

## Evidence record

Baseline `7e8c430664e67c2aac062f4a6d902f30684bfd83` predates Task 1. The candidate is the Task 3 working tree over `520fb49cf7f41d1783c03429253720f604114f9e`. The filtered Claude source manifests (sorted file SHA-256 entries) hash to `675b38fb641dc5feccbfac3f821f8fd1f27884181220fec15ed075e78cea1be6` and `b57252b73df2e86c63e892cae230a5a936600f4dd401ecb7eee56f3f43d5f026`. The initial candidate manifest also included ignored Python bytecode and hashed to `abed1a2fabb1beafe531f126bfb5067389400db5030d0c51f10cbe656e548ac5`. The guard refreshed its Python 3.14 cache. Every source digest matched before and after capture.

The controller froze prompts, fixture trees, assertions, roles and comparison rules before measurement. Fresh independent graders used [workflow mode](../../../../klaude-plugin/skills/review-code/evals/_harness/HARNESS.md#workflow-procedure), pinned grader SHA-256 `c71a79cfe7961098e32a143fe5a9356f40229051af4c45af24b0f8fbc50f57ee` and rubric SHA-256 `9f938537d3fe54c2b4b4f834d18c82a3902c058e9c690e004543584e8979a7c4`. All seven calibration controls matched the expected verdicts. Early edit, complete omission and denied read failed, missing events graded partial, ordered reads passed, and both component modes returned PASS/PARTIAL/FAIL. No receipt fallback was used.

The table above retains the relevant events, edits and verdicts. Full filtered tool streams, reports and initial/final source snapshots were sealed locally and hash-checked before grading. Temporary raw evidence is outside the repository. The following digests identify the manifests supplied to the graders.

After measurement, review clarified the `expect`/`actual` paragraph in the guide. The earlier wording required a matching implementation for every affected compilation. The revised wording checks each platform target and allows a single `iosMain` implementation to serve device and simulator. The index and fixtures are unchanged. No measured edit involved an expected declaration, so this clarification was verified by source comparison only.

| Run | Claude session | Sealed manifest SHA-256 |
| --- | --- | --- |
| B2 | `77b7f191-aa00-484d-a87c-4a4eb23d6935` | `225c23a64f2b16d52899e0beaaa2d2401cdaa4d7b74e0678465b041234b9e37d` |
| B3 | `4dab5335-2e95-4dd6-a5bf-b44255d1a6d6` | `20f45759d92d5eb2021e59dce6f27bc16f8e2f052294a1f4c28601132658ad4b` |
| I1 | `df39e760-b2a1-4fed-a7da-5da7b61e650c` | `fea150bd21fe48bb609b8203323431182b4134822ffadf3a86524c69ad627137` |
| I2 | `38d33487-ff7a-4ebe-b0d9-7ccca6d1cec7` | `0320391459f406fa94d29dab3aa3a20aa69a43485f0beeb5beaa78e605de3c68` |
| I3 | `72d7c2fa-59d4-420f-a190-071195630500` | `bac8416f993aee52100b58579a8c2ec56ceb747c711dc674c8697458f84a80a9` |
| I4 | `6d7644e6-53c5-412e-8ac0-162de461a636` | `348e083aa1d8b29f726ca975244300cb4d82aec265f196eab6b403deeaf815d7` |
| I5 | `57aefd53-f40f-4b44-8545-ce3f81da1305` | `3ae1afca67a3338411e53d2f5bdf23ff3fa0586602637c7609b0cbf2f24ec56a` |
