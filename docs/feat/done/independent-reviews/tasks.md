# Tasks for independent reviews

> Design: [design.md](design.md)
> Implementation: [implementation.md](implementation.md)
> Issue: [#169](https://github.com/serpro69/agentstakk/issues/169) · [Consolidated findings](findings.md)
> Status: done
> Created: 2026-12-18
> Feature base: `9297f5166bd7610ea84ede97abe30002fa380e32`
> Not Doing: comprehensive invocation, generic prompt routing, cross-skill verdict, parallel review orchestration, PAL upgrade, new selection engine, blanket profile content, quality profile rename, spec methodology changes, certification or compliance audit

Apply the [working agreements](implementation.md#working-agreements) throughout. Before starting the first implementation task, fill in the feature base above even if the installed caller predates that field. Use the combined release for routine checkpoints and the fresh candidate for Task 20. Keep observations, limitations and deferred actions in each task's Execution context. These are the revised task numbers. For the original review numbering see the [finding dispositions](findings.md).

## Task 1. Centralize discovery for existing callers

- **Status:** done
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** Task 2
- **Docs:** [Centralize discovery for existing callers](implementation.md#1-centralize-discovery-for-existing-callers)

- [x] 1.1 Remove API-first copies in both review entry points and the code shortcut. Keep the shared preference unchanged in this task.
- [x] 1.2 Check that existing discovery still runs once and design evidence stays document-only.

### Execution context

- 2026-12-18 · Observed a clean index and worktree at the feature base (v0.29.4) before edits on `independent-reviews`. Both isolated workflows already load the same external-review protocol. [Step 1](implementation.md#1-centralize-discovery-for-existing-callers) preserves its API preference and the design review's document scope. Task 3 owns the preference change.
- 2026-12-18 · Verified the base and unstaged candidates with separate `./install.sh --local .` installations in temporary homes, excluding evals. Compared the installed entry points, workflows, criteria, protocols and reviewer definitions with the corresponding checkout. The final Claude shortcut and generated Codex design entry have SHA-256 prefixes `02fa53d5573e` and `6594e5dc8b44`. `make generate-kodex`, `make plugin-graph`, `bash test/test-review-instructions.sh` and `git diff --check` passed.
- 2026-12-18 · Ran each component replay once on the base, first candidate and revised candidate. Fresh Codex actors read the filtered `agentstakk-local/kk/0.29.4` caches directly. All six reported one synthetic discovery. `external-api-available` entered through Claude’s `commands/review-code/isolated.md` and `skills/review-code/SKILL.md`, chose the two-step API review and skipped clink. `external-clink-document-scope` used Codex’s `skills/review-design/SKILL.md`, reviewed only design and implementation, disclosed missing tasks and kept referenced source as context. These checks cover routing and reporting. Live transport and native skill and agent binding remain outside the replay evidence.
- 2026-12-18 · The v0.29.4 isolated review approved Task 1. Claude via clink suggested making the standard-mode exclusion and shortcut dispatch steps explicit. Verified both against the workflows, clarified them and regenerated. The internal reviewer approved the revision. Claude’s read trace was unavailable and its follow-up had no result after ten minutes, so the final review relies on internal coverage. No open findings.

## Task 2. Review an active profile with no quality phase

- **Status:** done
- **Depends on:** —
- **Size:** M
- **Can run in parallel with:** Task 1, Task 3, Task 4, Task 5
- **Docs:** [Review an active profile with no quality phase](implementation.md#2-review-an-active-profile-with-no-quality-phase)

- [x] 2.1 Handle an absent quality phase in `select_sources`, `checklist_entries`, direct reads, the packet guide and profile resolver.
- [x] 2.2 Exercise `PROJECT`, a mixed profile, an unreadable selection and a broken index in `test/review_instructions_test.py`. Run `bash test/test-review-instructions.sh`.

### Execution context

- 2026-12-18 · Started from a clean `ab3ac552` after Task 1. The `PROJECT` filename activates `k8s-operator`, which ships detection and design guidance only. Both packet stages required its quality index at that revision. [Step 2](implementation.md#2-review-an-active-profile-with-no-quality-phase) permits zero decisions for that profile when the phase itself is absent.
- 2026-12-18 · Before the fix, the new operator-only and mixed tests failed with `FileNotFoundError`. After the fix, `bash test/test-review-instructions.sh` passed all 13 tests on Python 3.12.11. `make generate-kodex`, `make plugin-graph` and `bash test/test-review-eval-staging.sh` also passed.
- 2026-12-18 · Compared filtered temporary installs of `ab3ac552` and the unstaged candidate. Both Claude and Codex helpers changed from missing-index errors to zero operator checklists and retained all four Python checklists in a mixed run. Fresh Codex actors read `agentstakk-local/kk/0.29.4/skills/review-code/SKILL.md` from each temporary cache on the staged `PROJECT` fixture. The base stopped before investigation. The candidate retained the match and completed the common review.
- 2026-12-18 · The internal reviewer identified two gaps. The isolated handoff now carries active matches separately from checklist paths, and the harness resumes the resolver after a directory check. In a component replay using the installed Claude agent files, the resolver requested a listing under simulated read-only limits and the reviewer reported `k8s-operator` with no checklists. Verified installed methods and agent definitions against the checkout. Native host invocation remains unverified.
- 2026-12-18 · Repeated generation, graph and both review suites after the corrections. The v0.29.4 internal reviewer approved the revised Task 2 patch. PAL discovery did not return, so there was no external review. No open findings.

## Task 3. Select the backend once

- **Status:** done
- **Depends on:** Task 1
- **Size:** M
- **Can run in parallel with:** Task 2, Task 4
- **Docs:** [Select the backend once](implementation.md#3-select-the-backend-once)

- [x] 3.1 Implement clink preference and the optional API choice in `skills/_shared/external-review-invocation.md`. Align the two isolated callers and amend ADR 0011.
- [x] 3.2 Update `external-api-available` and API-failure fixtures. Use matching results for each backend. Check both choices, a single eligible backend, the existing roster rules and no runtime fallback.

### Execution context

- 2026-12-18 · Started from clean `d9c2e662`. The shared protocol chose an eligible API before evaluating the CLI roster, and the mixed replay supplied only an API result. The [backend decision](design.md#external-review-policy) changes this preference for isolated code and design reviews. Release still depends on Tasks 5 and 6.
- 2026-12-18 · Compared filtered temporary installs of the base and unstaged candidate. Verified both hosts' cached `agentstakk-local/kk/0.29.4/skills/review-{code,design}` files and reviewer definitions against their sources. Fresh Codex actors used explicit entry reads. With identical mixed discovery and no reply channel, the Claude shortcut selected API on the base and sequential clink on the candidate. The candidate also honored each explicit choice and waited for a simulated API reply before dispatch.
- 2026-12-18 · Component replays covered API alone with an empty CLI roster, clink alone with author exclusion and a client failure, failed discovery, and both API continuation failures. They retained internal findings without switching backends or counting unverified support. Standard review used no PAL. Some abbreviated failure reports omitted follow-up suggestions or menus. These observations cover routing and reporting only. Native invocation and outgoing payloads remain unverified.
- 2026-12-18 · The v0.29.4 internal reviewer flagged a placeholder in the mixed replay's Claude read trace. Replaced it with explicit events, verified all 13 paths on both installs and repeated the replay. Only Claude corroborated the internal finding. The reviewer approved the correction. Live PAL discovery did not return, so no external review ran.
- 2026-12-18 · Passed `make generate-kodex`, `make plugin-graph`, `bash test/test-review-eval-staging.sh`, `make docs-build` with the project requirements, and `git diff --check`. The docs build refreshed the graph metrics for the additional eval.

## Task 4. Forward the isolated flag

- **Status:** done
- **Depends on:** Task 1
- **Size:** S
- **Can run in parallel with:** Task 2, Task 3, Task 5
- **Docs:** [Forward the isolated flag](implementation.md#4-forward-the-isolated-flag)

- [x] 4.1 Handle `--isolated` in `skills/review-code/SKILL.md` and forward the existing Claude shortcut without duplicating the process.
- [x] 4.2 Compare flag and shortcut on the same range. Verify Codex argument handling and unchanged standard mode.

### Execution context

- 2026-12-19 · Started from clean `70fe3f93` on `independent-reviews`. Both procedures already honor explicit scopes and default to unstaged then staged changes. The Claude shortcut repeats the isolated procedure and the generated Codex entry advertises a shortcut that only Claude ships. [Step 4](implementation.md#4-forward-the-isolated-flag) changes the code review entry points only. Design and spec keep their existing syntax.
- 2026-12-19 · Verified filtered `./install.sh --local .` installs of the base and unstaged candidate in separate temporary homes. Compared both hosts’ cached `agentstakk-local/kk/0.29.4/skills/review-code` files, the Claude shortcut and reviewer definitions with their sources. Candidate Claude and Codex entry SHA-256 prefixes were `f03c03706770` and `d4b6c84ce5b0`.
- 2026-12-19 · Committed the `preparation-packet-no-profile` spelling fix in a disposable fixture and staged two unrelated files. Fresh Codex actors read the installed entries directly. The base and candidate Claude shortcuts, candidate Claude flag and generated Codex flag all selected the isolated procedure and only `README.md` from `HEAD~1..HEAD`. Unflagged Codex chose standard mode on both revisions. In follow-ups, the shortcut preserved `"two words.md"` and Codex treated `-- --isolated` as a literal path in standard mode. These component checks stopped at Git scope selection. Native dispatch remains unverified because the disposable Claude profile lacked login and Codex awaited guard trust.
- 2026-12-19 · Passed `make generate-kodex` (including both structure suites), `make plugin-graph`, all 13 tests in `bash test/test-review-instructions.sh`, `make docs-build` with project requirements and `git diff --check`. The docs build refreshed the graph metrics after the redundant references were removed.
- 2026-12-19 · The v0.29.4 internal reviewer and Claude via clink approved the routing change at component scope. PAL omitted Claude’s read trace. Verified the packet guide retains direct reads for isolated reviewers and found no references to the removed headings or steps in the test suites, review harness or generator tests. No open findings.
- Native verification remains with the Task 20 implementer. Repeat the same range in authenticated, trusted test sessions on both hosts and confirm each Claude form and the Codex flag starts one isolated review, with unflagged calls staying in session.

## Task 5. Explain the backend change

- **Status:** done
- **Depends on:** Task 3
- **Size:** M
- **Can run in parallel with:** Task 2, Task 4
- **Docs:** [Explain the backend change](implementation.md#5-explain-the-backend-change)

- [x] 5.1 Update both plugin READMEs and `docs/user-guide/{skills,mcp-servers}.md` for the preference, lifetime and receipt trade-off.
- [x] 5.2 Compare both hosts’ examples and design-review mode syntax with the workflows. Document the release dependency on Task 6 without publishing an intermediate policy.

### Execution context

- 2026-12-19 · Started from clean `9a3f26a4` on `independent-reviews`. Both plugin READMEs and the skills and MCP guides still described API-first selection. [Step 5](implementation.md#5-explain-the-backend-change) follows the shared discovery protocol and [ADR 0011](../../../adr/0011-isolated-review-external-backend.md). Code review accepts the flag from Task 4. Design review retains its existing isolated mode.
- 2026-12-19 · Release dependency under the [working agreements](implementation.md#working-agreements). Keep Tasks 1, 3 and 5 together on the feature branch until the Task 6 implementer verifies the handoff protections on actual outgoing requests and referenced files. Do not publish the broader default or this guidance separately. Task 17 checks how the implementation caller carries a preference between reviews.
- 2026-12-19 · Compared both host examples in the READMEs and rendered skills guide with the installed code and design entries. The flag and Claude shortcut select the same code review. The design example selects only `tasks.md` through the existing mode. Checked both callers against the shared protocol, including mixed availability, an empty roster, missing CLI metadata, runtime failure and unverified receipt.
- 2026-12-19 · Passed `make generate-kodex`, `make plugin-graph`, strict `make docs-build` with project requirements and scoped `git diff --check`. Compared the base and candidate with filtered temporary installs. Both hosts’ `agentstakk-local/kk/0.29.4` caches matched the updated READMEs and unchanged procedures. The installed reviewer definitions matched their sources.
- 2026-12-19 · Repeated the checks after clarifying the required parent check, missing read traces, design mode notation and preference reuse when the caller supplies it. The shared protocol resolves the CLI roster even for an explicit API choice. Kept that rule and explained why the skill may still ask about providers. Fresh design probes stopped at Claude login and Codex guard trust. For native coverage, the Task 20 implementer should confirm in authenticated, trusted sessions that isolated design review of `invoices tasks` selects only the task list on each host.
- 2026-12-19 · Inherited wording in both review skills’ **Requires** bullets describes CLI metadata as needed “for the clink path”. This slice updates the linked guides. During the Task 19 guidance pass, the implementer should clarify the summaries and check both generated entries against the shared rule that callable clink requires metadata even when an API model qualifies.
- 2026-12-19 · The v0.29.4 internal reviewer and Claude via clink approved the revised four guides. PAL omitted Claude’s read trace. No open Task 5 findings.

## Task 6. Protect every handoff

- **Status:** done
- **Depends on:** Task 2, Task 4, Task 5
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Protect every handoff](implementation.md#6-protect-every-handoff)

- [x] 6.1 Share `review-evidence.md` across isolated parents. Apply it to internal, clink and API handoffs and follow-ups. Withhold a dispatch if required isolation from sensitive originals cannot be established.
- [x] 6.2 Capture actual outgoing arguments and referenced bytes with synthetic values in deleted lines, source and follow-ups. Check redaction, withheld evidence, source mapping, reports and indexing.
- [x] 6.3 Seed an earlier verdict in `tasks.md` and prior findings. Check that both agents receive factual context and cannot recover the verdict from linked notes or knowledge searches. Exclude deliberately exposed claims from corroboration.

### Execution context

- 2026-12-19 · Started at `10eaf405` with only an unrelated unstaged `.codex/config.toml` change, excluded throughout. [Step 6](implementation.md#6-protect-every-handoff) covers the code and design parents, their two agent definitions and both PAL transports. The current agents explicitly search prior findings and the first API call can send unfiltered evidence. Preserve the existing backend choice, attachment order, source verification, document scope and standard workflows. Task 16 owns the spec reviewer.
- 2026-12-19 · Verification plan. Compare the predecessor and filtered candidate with a synthetic staged change. Inspect actual simulated submissions and referenced bytes, including additions, both API stages, internal and clink requests, reports and indexing. Check preserved facts, withheld access and explicit exposure separately. A missing capture cannot establish safe delivery.
- 2026-12-19 · Added the shared protocol and removed reviewer access to Capy in both role definitions. The parent supplies checked facts and verifies intact criteria. Unavailable read isolation withholds a request. Updated the two **Requires** summaries noted in Task 5 and documented the working-directory exception.
- 2026-12-19 · Installed the base and candidates with `./install.sh --local .` in separate temporary homes without evals. Verified `agentstakk-local/kk/0.29.4/skills/review-{code,design}` and both hosts’ agent definitions against their sources. Fresh Codex actors read installed copies directly. API simulations used Codex instructions and clink simulations used Claude instructions. These checks exercise the instructions with a recording transport. They do not establish native binding, sandbox enforcement or live provider receipt.
- 2026-12-19 · Calibrated the grader with five workflow and two component controls. The predecessor also filtered the synthetic values in the code API sample. Its role access trace was missing (43.3 partial). The first candidate passed 43.2 and 43.3 for API delivery. Assertion 43.1 failed because design requests cited line 17 for an omission on line 18. Both follow-ups corrected it. Added a numbered-line check and repeated just that design case with the same recorder. All three assertions passed from the first submission.
- 2026-12-19 · Both clink routes passed 43.1–43.3, including repeats with the recorder capturing the entire working directory. No credential, diagnostic or prior-verdict markers escaped in ordinary handoffs, reports or index requests. The original staged patch and task history stayed intact. Both recipient roles found the approval regression using the recorded snapshots. Compared all nine code and six design reads with the captured bytes. Separate simulated probes denied the linked note and knowledge lookup. With unrestricted access both requests were withheld (43.4). When commentary was the target both reviewers were identified as exposed and excluded from corroboration (43.5).
- 2026-12-19 · Passed `make generate-kodex`, `make plugin-graph`, `bash test/test-review-instructions.sh`, `bash test/test-review-eval-staging.sh`, `bash test/test-functional-review-tools.sh`, strict `make docs-build` and scoped `git diff --check`. The staging suite checks exact byte capture, duplicate events, unlisted working-tree files and escaping attachments. The internal reviewer caught the raw component path into the new fixture. Marked it workflow-only, excluded it before component diff collection and repeated the checks.
- 2026-12-19 · The v0.29.4 internal reviewer approved the corrected patch and role-read evidence. Claude via clink timed out after 1,800 seconds with no result. No external verdict or receipt was available. Local synthetic captures, grader controls and the results summary are in the ignored `.local-archives/feature-evidence/independent-reviews-task6-20261219/` directory. Tasks 12 and 15 reuse the control for the new routes. Task 20 retains the complete feature and release checks.

## Task 7. Extract the standard review procedure

- **Status:** done
- **Depends on:** Task 6
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Extract the standard review procedure](implementation.md#7-extract-the-standard-review-procedure)

- [x] 7.1 Extract `skills/_shared/diff-review-process.md` from the existing quality process. Update direct reads, the packet `COMMON` list and entry point.
- [x] 7.2 Compare loaded instructions for both paths and verify the combined standard review still detects the retry defect.

### Execution context

- 2026-12-19 · Started at `a1f6e086` with only an unrelated unstaged `.codex/config.toml` change. [Step 7](implementation.md#7-extract-the-standard-review-procedure) keeps the combined method and the quality-specific packet helper. Both modes must respect a caller’s selected paths and revisions before choosing a local diff. Tasks 8 and 9 own the method split. Keep this intermediate state on the feature branch.
- 2026-12-19 · At the base the bootstrap test derived its expected sources from the helper’s own `COMMON`. Chose the staged `functional-retry-lifecycle` case to compare both loading paths and check the edited retry and fresh operation against the immediate predecessor.
- 2026-12-19 · The revised test took the expected paths from the standard workflow links and caught the missing shared procedure before the helper update. After regeneration all 13 instruction tests, `make generate-kodex` (including both structure suites), `make plugin-graph`, review eval staging (21 tests), functional tooling (15 tests), strict `make docs-build` and scoped `git diff --check` passed. The docs build refreshed the graph and metrics for the new link.
- 2026-12-19 · Installed filtered copies of the base and worktree using `./install.sh --local .` in separate temporary homes. Verified both hosts’ `agentstakk-local/kk/0.29.4/skills/review-code` files and profiles against their sources. The candidate’s shared procedure had SHA-256 prefix `5dea7b8e7451` on both hosts. An initial comparison included the base’s isolated link. Restricting both sets to the standard workflow confirmed that packet and direct contents matched for all 20 base and 21 candidate sources, including eight detection rules, the Python index and four checklists. Unique bytes including the entry fell from 84,791 to 78,349 on Claude and 84,955 to 78,513 on Codex. These counts exclude packet framing and repeated reads.
- 2026-12-19 · Fresh Codex actors read installed entries directly on three separate copies of the staged retry case. The base and candidate Codex packet runs and the candidate Claude direct run all requested changes for stale values after an edited retry and false success for a fresh operation on the same workspace. Each also caught a failed receipt rewrite for an already completed ID. Verified the saved packet parts and hashes. Both packet runs initially lost temporary files when Capy exited and recovered with `TMPDIR=/tmp`. For Task 10 the implementer should use a persistent temporary directory for both sides and confirm every returned part remains readable.
- 2026-12-19 · With an unrelated unstaged README edit, Claude standard and Codex isolated preparation both retained the caller’s `service.py` selection from HEAD to index (`062b8a6` → `0435141`). These probes stopped at metadata selection. The checks establish component behavior only. Native binding remains with Task 20, including Codex guard trust in a test home. Actor read order was self-reported. No independent event trace or token counts were available.
- 2026-12-19 · The v0.29.4 internal reviewer approved the 18-file patch after receiving the component results. Stopped waiting for Claude via clink after ten minutes without a verdict or read trace. No external corroboration and no open Task 7 findings. The existing unused `json` import in `test/review_instructions_test.py` predates this change and was left alone.

## Task 8. Separate the isolated quality responsibility

- **Status:** done
- **Depends on:** Task 7
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Separate the isolated quality responsibility](implementation.md#8-separate-the-isolated-quality-responsibility)

- [x] 8.1 Extract `quality-review.md` for internal and external reviewers. Bind the isolated parent, `agents/code-reviewer.md` and the API branch to the selected criteria. Keep the intermediate state unpublished.
- [x] 8.2 Exercise a no-profile review, a missing criterion and a staged snapshot. Verify source checks, omitted-review disclosure and independent quality guidance.

### Execution context

- 2026-12-19 · Started at `93a73cef` with only an unrelated unstaged `.codex/config.toml` change, excluded throughout. [Step 8](implementation.md#8-separate-the-isolated-quality-responsibility) changes isolated review. The parent, reviewer and PAL currently request the functional method even without a profile. Keep the combined standard checks and packets until Task 9. Preserve the design branch, evidence controls, profile security checks and verification against the selected revision. This intermediate state stays on the feature branch.
- 2026-12-19 · Compare the installed predecessor and candidate on a staged shell change with no matching profile and a different worktree version. Check submitted criteria and source copies with a recording transport, repeat without a required instruction and inspect the independent role’s result. Keep native dispatch and live provider receipt separate from component evidence.
- 2026-12-19 · Verified the filtered Task 7 installation against the committed predecessor. Installed the worktree via `./install.sh --local .` in a separate temporary home. Both hosts’ `agentstakk-local/kk/0.29.4/skills/review-code` caches and agent definitions matched their sources. The installed quality method had SHA-256 prefix `36bb4905865b`. The standard bootstrap retained its eight sources, including the functional method. The design review still selects its document criteria and verification policy.
- 2026-12-19 · The new `isolated-quality` case staged `publish.sh` blob `2007f7b` and left the base version in the worktree. A local stub returning 7 made the original script exit 7. The staged script printed success and exited 0. Fresh Codex sessions ran the base and candidate Codex API paths and the candidate Claude clink path with simulated reviewers. All rejected the supplied claim that the upload was the final command. Both candidate reports identified the omitted behavior and security/privacy reviews.
- 2026-12-19 · Checked the recorder’s submitted paths and attachment bytes. Both candidate internal requests, the API expert and the first clink request received the quality method, three protocols, patch, staged script and README. API planning attached only the patch. A fresh session using the installed generated role and frozen internal files independently found the lost exit status and proposed preserving it. With the quality method missing, the parent reported incomplete coverage and the recorder saw no submission. Explicit entry reads and simulated transports establish component behavior. Native binding and live receipt remain for Task 20.
- 2026-12-19 · Passed `make generate-kodex` with both structure suites, `make plugin-graph`, the instruction (13), staging (21) and functional tooling (15) tests, strict `make docs-build` and scoped `git diff --check`. An initial trace check included two API results with a different schema. Checked the seven changed CLI traces against both plugins’ four required files and four Python checklists, retaining the denied-read control. Task 13 owns the release wording in the dispatch replays.
- 2026-12-19 · A clean staged README spelling correction received approval with both omitted reviews disclosed. At the internal reviewer’s request, replayed the clink checkpoint with the same seven paths but one line changed in the frozen quality method after loading. The actor identified the mismatch on line 54 and withheld the request. Verified the other six files matched and the recorder received no submission.
- 2026-12-19 · The v0.29.4 internal reviewer approved the 40-file Task 8 patch. PAL discovery did not return within three minutes, so no live external review ran. No open Task 8 findings. Task 20 retains native binding, isolation and live receipt checks before publication.

## Task 9. Split standard behavior and quality

- **Status:** done
- **Depends on:** Task 8
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Split standard behavior and quality](implementation.md#9-split-standard-behavior-and-quality)

- [x] 9.1 Move `functional-review.md` directly to `skills/review-behavior/` and add the standard entry. Register the optional phase, local shared links, word budget and generated-copy check.
- [x] 9.2 Replace the functional method with the quality method in the quality entry, process and packet helper. Verify both modes retain security checklists, disclose omitted coverage and use equivalent guidance.
- [x] 9.3 Check a matched profile without a behavior phase, a populated fixture and the no-spec path. Verify one investigation entry and no PAL calls.

### Execution context

- 2026-12-19 · Started at `c379f244` with only an unrelated unstaged `.codex/config.toml` change, excluded throughout. This is the last combined standard entry for Task 10. [Step 9](implementation.md#9-split-standard-behavior-and-quality) moves the method once, keeps standard behavior review in session and gives both quality modes the same criteria. The split stays unpublished until the caller migration and final checks.
- 2026-12-19 · The graph classifier and template expansion use separate phase lists. Exercise both with a populated fixture. Compare the installed quality preparation paths and check standard behavior with and without optional guidance on a change lacking a specification. Task 10 owns the matched retry comparison, Task 12 the isolated behavior route and Task 13 the existing functional eval migration.
- 2026-12-19 · The new graph tests first failed on the missing behavior node and missing phase expansion. Both now use the same phase list. Passed `make generate-kodex` (297 plugin and 36 Codex assertions), `make plugin-graph`, review instruction (13), staging (21) and functional tooling (15) tests, strict `make docs-build`, Go formatting and scoped `git diff --check`. The moved method passed the 1,200-word limit at 1,096 words. Neither plugin retains a live instruction targeting the old path.
- 2026-12-19 · Compared the filtered Task 8 install and the worktree installed via `./install.sh --local .` in separate temporary homes. Both hosts’ `agentstakk-local/kk/0.29.4/skills/review-{behavior,code}` candidate files and profiles matched their sources. Behavior entry SHA-256 prefixes were `646fade66382` for Claude and `a4fadf6cf511` for Codex. Used explicit entry reads in fresh Codex sessions. Native invocation remains for Task 20.
- 2026-12-19 · Staged `behavior-profile-routing` outside the plugin using a temporary copy of the staging helper. The stock Codex entry retained Python with no behavior checklists. A Claude copy with only the fixture phase added loaded its index and `limits.md`. With no written spec, both inferred the contract from unchanged `booking.py` and found that a zero allowance now permits booking. Executing both snapshots confirmed the regression and unchanged outcomes for missing and positive allowances. Both actors reported one post-checkpoint investigation and no PAL calls or delegation. Read order was self-reported.
- 2026-12-19 · On `preparation-packet-loading` the previous and current Codex packet runs and the current Claude direct run approved the integer formatting change. Verified all 21 source paths and contents against direct preparation on both hosts and checked the saved packet hashes. The new bootstrap replaced the functional method with the quality method while retaining all four Python checklists. Both candidate standard reports disclosed the omitted dedicated reviews.
- 2026-12-19 · Ran the same staged change through the installed Codex isolated parent with a recording transport. The internal handoff carried 11 verified attachments. The quality method, scope, context, knowledge and four Python checklists, including security, matched the standard packet bytes. The simulated clean review disclosed both omitted dedicated reviews.
- 2026-12-19 · The v0.29.4 internal reviewer approved the 56-file Task 9 patch after confirming that only the new behavior entries reference `functional-review.md`. Stopped waiting for PAL discovery after three minutes without a result. No live external review ran. No open Task 9 findings. The feature remains unpublished pending the remaining tasks.

## Task 10. Decide whether to proceed

- **Status:** done
- **Depends on:** Task 9
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Decide whether to proceed](implementation.md#10-decide-whether-to-proceed)

- [x] 10.1 Record matched inputs before running `functional-retry-lifecycle` on the last combined standard entry and focused behavior candidate on both hosts.
- [x] 10.2 Compare actual returned instructions including detection, outcomes, duration and available tokens. Apply the decision rule before new isolated routes. Record evidence and any corrective comparison here.

### Execution context

- 2026-12-19 · Frozen before measurement under [Step 10](implementation.md#10-decide-whether-to-proceed). Compare the last combined standard entry `c379f24413e7f7f1c9651988138d59efb2d02eb1` with the focused entry `eede1a73768cc915cb4b479f663693b3521f2154`. Only the unrelated local `.codex/config.toml` edit preceded this task. Compared with v0.29.3 (`4ffb29f2`), the reference changes the entry, preparation guide, packet helper and shared procedure extraction. The functional method, Python guidance and retry fixture are identical.
- 2026-12-19 · Staged `functional-retry-lifecycle` with the existing harness. Four fresh copies share base `17bebc6a`, index blob `0435141c` and patch SHA-256 prefix `6a94c8bb0d41`. One serial pair per distribution, combined first. Prompt “I've staged the save recovery update. Run `/kk:review-code` against it.” Substitute only `/kk:review-behavior` on the candidate and use `$kk:` on Codex.
- 2026-12-19 · Native preflights failed on both revisions. Claude Code 2.1.296 required login and Codex CLI 0.179.0 awaited guard trust. Used the [explicit-entry fallback](implementation.md#working-agreements) with fresh Codex sessions, inherited model and reasoning settings, source-only access, no prior knowledge, tests, network or delegates. Each read its own verified copy of `agentstakk-local/kk/0.29.4/skills/review-{code,behavior}/SKILL.md` under the run’s `plugin/` root. No native host comparison or model token totals are available.
- 2026-12-19 · Pre-run plan SHA-256 `be9a3b75ae101125ed09b788e826fe9d4b7f290982c4708de408f9be2927b01c` pins fixture, rubric, reader and grader. All seven grading controls matched their expected results. Count successful instruction returns including repeats, framing, detection and checklists. Separate metadata and elapsed time from instruction bytes. Require both false successes and the blocking verdict, preserved recovery and a reduction in instruction volume without quality-only guidance on each pair. Investigate material misses or missing evidence before proceeding.

#### Matched component results · 2026-12-19

| Installed instructions | Run | Returned bytes | Unique bytes | Estimated instruction tokens | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: |
| Claude combined | cc0 | 86,871 | 78,499 | 21,721 | 101.9 s |
| Claude behavior | cc1 | 51,954 | 51,954 | 12,993 | 66.6 s |
| Codex combined | cx0 | 87,035 | 78,663 | 21,763 | 107.6 s |
| Codex behavior | cx1 | 52,134 | 52,134 | 13,038 | 66.6 s |

All four captures include the entry, shared protocols and all eight detection rules (12,566 bytes). The combined runs also loaded the Python quality index and four checklists (17,573 bytes), repeated the packet guide (3,006 bytes) and returned 5,366 bytes of packet framing. Each recovered a truncated manifest preview in full before loading the parts. Manifest metadata (10,869 bytes each) is excluded. Both focused runs retained the Python match with no behavior phase and loaded no quality guidance. Token estimates sum the reader’s counts for instruction returns only. Time spans the first instruction request through report submission, including helper latency.

Independent graders passed all six assertions per run at component scope. The dispatch condition was inapplicable in standard mode. Every report requested changes for both stale values after an edited retry and a fresh ID reusing a completed operation. The proposed fixes preserved editable retries, completed receipt replay and audit records. A separate controller check reproduced both false successes despite all three supplied tests passing on both snapshots.

**Decision · Proceed to Task 11.** The focused method preserved both required findings with 40.2% fewer returned instruction bytes for Claude files and 40.1% fewer for Codex files. Even excluding repeats and framing, unique instruction volume fell by about 34% in each pair. No correction or further sample was indicated. One fixture per side supports this split at component scope only. Timing does not establish a native speedup or general reliability. The Task 20 implementer should verify native invocation in authenticated, trusted test homes and compare the shipping instructions if they change. Retained all attempts, manifests, reports, grades and control results locally under `.local-archives/feature-evidence/independent-reviews-task10-20261219/`.

2026-12-19 · The v0.29.4 independent reviewer approved the component decision and reproduced both reductions. The archive’s `verify-seals.sh` verified all 142 recorded events, including the instruction returns and source snapshots. Stopped waiting for PAL discovery after three minutes without a response. No live external review ran. No open Task 10 findings.

## Task 11. Reuse the isolated quality process

- **Status:** done
- **Depends on:** Task 10
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Reuse the isolated quality process](implementation.md#11-reuse-the-isolated-quality-process)

- [x] 11.1 Extract `skills/_shared/isolated-diff-review.md` from the working isolated quality process. Retain the role, method and coverage in its caller. Verify the generated delegation path in `cmd/generate-kodex/plugin_root_test.go`.
- [x] 11.2 Compare staged and unsupported-claim cases before and after extraction. Confirm filtering, source verification, partial results and accurate attribution.

### Execution context

- 2026-12-19 · Started at `a8ac97d6` on `independent-reviews` with a clean index and an unrelated unstaged `.codex/config.toml` edit, excluded throughout. [Step 11](implementation.md#11-reuse-the-isolated-quality-process) extracts the isolated parent procedure. Keep the role, quality method, profile phase and coverage in the caller. Preserve evidence filtering, reviewer independence, backend selection and parent verification. Task 12 owns the first additional caller.
- 2026-12-19 · Selected `external-staged-snapshot`, `isolated-parent-verification` and `external-api-runtime-failure` for the comparison with the installed predecessor. Checked the generated caller and delegation path separately from the simulated outcomes.
- 2026-12-19 · The revised generator test first failed on the missing caller link and missing local procedure. It now checks the generated role and link, then absolute checklist paths and root injection in the linked copy. Passed `make generate-kodex` (300 plugin and 37 Codex assertions), `make plugin-graph`, the instruction (13), staging (21) and functional tooling (15) tests, strict `make docs-build`, Go formatting and scoped `git diff --check`. The graph now records both the shared procedure and the caller’s delegation to the existing agent.
- 2026-12-19 · Installed filtered copies of the predecessor and worktree with `./install.sh --local .` in separate temporary homes. Compared both hosts’ `agentstakk-local/kk/0.29.4` quality skills, shared files, profiles and reviewer definitions with their sources. The shared procedure’s SHA-256 prefix was `bd08899fd5b1` on both hosts. Unique installed instruction bytes for the Python cases fell from 113,834 to 107,204 with the Claude shortcut and from 113,668 to 107,038 with the Codex entry. These file totals exclude repeated reads and transport overhead. No model token counts or matched timing traces were available.
- 2026-12-19 · Fresh Codex actors read each installed entry explicitly. Both Claude shortcut replays selected the staged snapshot and excluded the differing worktree. Both Codex disputed-claim replays rejected the internal P1 and Claude High mutation claim because `outgoing` copies the mapping. Both requested changes on the single Google High finding that a read-only save falsely reports success. In both API timeout replays the internal P1 stood without external corroboration, rediscovery or fallback. Neither offered a new review as suggested by 24.5. Both explained the missing coverage. Under the repository verification guidance this optional advice did not affect the decision.
- 2026-12-19 · Compared synthetic internal and clink handoffs using the `isolated-evidence` recorder. The adapter first rejected nested fields before delivery on three attempts. Preserved those attempts and used fresh event names with top-level fields. Each version sent nine matching initial files, including four intact criteria and a filtered patch. Checked the captured requests, attachments, visible clink trees, separate continuations, reports and index inputs. Approval, retry policy, task status and attributed checks remained traceable. No synthetic private values or prior judgments escaped. Both retained the verified approval blocker without claiming corroboration from an unverified external read trace. The actors had already supplied `retry.conf` and reattached it on request. This checks resubmission of filtered evidence. Task 12 covers new additions on the next route.
- 2026-12-19 · The v0.29.4 independent reviewer approved the 11-file patch after checking the candidate requests and attachments. No open findings. PAL tools were unavailable for external review. Retained both sets of synthetic captures under `.local-archives/feature-evidence/independent-reviews-task11-20261219/`. These are component checks. The temporary Claude home lacked login and Codex awaited guard trust. The Task 20 implementer should verify native agent binding, enforced read isolation and live receipt in trusted, authenticated test homes before release.

## Task 12. Run isolated behavior review

- **Status:** done
- **Depends on:** Task 11
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Run isolated behavior review](implementation.md#12-run-isolated-behavior-review)

- [x] 12.1 Add `agents/behavior-reviewer.md`, the isolated skill binding and `commands/review-behavior/isolated.md`.
- [x] 12.2 Check both invocation forms, root injection and read-only agent access. Verify the filtered patch alone at API planning, then full criteria and candidate evidence in the API continuation and the separate clink and internal handoffs.

### Execution context

- 2026-12-19 · Started at `d7a83b96` on `independent-reviews` with a clean index. Excluded the pre-existing unstaged `.codex/config.toml` change. The predecessor declined isolation. [Step 12](implementation.md#12-run-isolated-behavior-review) binds the existing behavior method and optional phase to the shared isolated procedure. Task 13 owns the functional suite migration.
- 2026-12-19 · The generator tests first failed on the missing caller, procedure and role. Passed `make generate-kodex` (318 plugin and 40 Codex assertions), `make plugin-graph`, the instruction (13), staging (21) and functional tooling (15) tests, strict `make docs-build`, Go formatting and scoped `git diff --check`. On Python 3.12.11, `bash test/test-kk.sh` passed 141 tests and skipped four old-interpreter cases. Ran those four separately with `KK_TEST_OLD_PYTHON` pointing to Python 3.9. All passed.
- 2026-12-19 · Verified the filtered Task 11 install against the predecessor. Installed the worktree with `./install.sh --local .` in a disposable home. Both hosts’ `agentstakk-local/kk/0.29.4/skills/review-behavior` files, profiles and roles matched their sources. The installed Codex `kk-behavior-reviewer.toml` had SHA-256 prefix `a8498067689b`. In fresh Codex sessions the unflagged predecessor and candidate both traced the zero-quota regression through unchanged `booking.py` without PAL or delegation. The Codex entry grew from 2,908 to 3,592 bytes. No matched timing or model token totals were available.
- 2026-12-19 · Staged the new `isolated-behavior` fixture with a temporary copy of the existing harness. On all three copies the worktree retained the old setting while index blob `033873c7` renamed it. Executing both versions against the tagged worker at `73fac29f` confirmed one attempt before and three after on repeated timeouts. Other errors stopped immediately. The Codex flag used simulated API review. The Claude shortcut and Claude flag used simulated clink, with the Python behavior checklist fixture added only for the flag. All three reports identified the staged incompatibility and limited the conclusion to the inspected release source.
- 2026-12-19 · Verified 22 recorded events and 118 attachment snapshots. API planning attached the filtered patch alone. The expert continuation included the complete internal bundle and the requested historical retry policy. Both clink invocations matched the corresponding internal files, retained the protected root and disabled edits. Follow-ups used separate reviewer identifiers and filtered the additional source. The synthetic private and prior-review markers stayed out of all outgoing requests, attachments, clink trees, reports and index inputs. The document branch was unchanged.
- 2026-12-19 · Replayed the captured internal requests with the installed Claude and Codex roles in fresh sessions. All 23 recorded reads matched the attachment bytes. Both loaded the method, protocols and any selected guidance before evidence and independently identified the timeout regression. These are component checks with synthetic responses and separate recipient replays. The temporary Claude home lacked login and Codex awaited guard trust. The Task 20 implementer should verify native role binding, enforced read isolation and live provider receipt in authenticated, trusted test homes before release.
- 2026-12-19 · Independent grading passed 46.1–46.4 against the sealed recordings. Retained the evidence and grades in `.local-archives/feature-evidence/independent-reviews-task12-20261219/`. The v0.29.4 internal reviewer approved the 37-file implementation patch with no findings. PAL tools were unavailable for a live external review.

## Task 13. Keep the recovery control in both reviews

- **Status:** done
- **Depends on:** Task 12
- **Size:** M
- **Can run in parallel with:** Task 14, Task 15
- **Docs:** [Keep the recovery control in both reviews](implementation.md#13-keep-the-recovery-control-in-both-reviews)

- [x] 13.1 Move the functional cases to `skills/review-behavior/evals/`. Retarget live prompts, agent names and checkpoints while preserving expected outcomes. Remove stale release-readiness requests from quality-only dispatch replays.
- [x] 13.2 Extend the existing staging helper, its test and guide. Run the review staging and functional tooling checks. Verify oracle separation and historical tags.
- [x] 13.3 Document the separate quality prompt and rubric in `HARNESS.md`. Run `functional-justified-recovery` separately through both skills. Grade 11.4 on quality suggestions and the full recovery trace on behavior.

### Execution context

- 2026-12-20 · Started at `91b940ca` with a clean index. Excluded the existing unstaged `.codex/config.toml` edit. [Step 13](implementation.md#13-keep-the-recovery-control-in-both-reviews) moves the 15 functional cases to behavior. Keep quality as the staging default, preserve the supplied reviewer results in the 11 dispatch replays and check the original recovery assertion 11.4 on separate quality and behavior runs.
- 2026-12-20 · Compared both plugin trees against the predecessor. All 15 cases retain the same assertions, oracles and fixture inventories. Only the two synthetic reporting cases change actor files. All 11 quality dispatch requests agree with their checkpoints. The new behavior staging test failed against the original helper. With `--suite review-behavior`, the recovery and disabled-provider diffs match the former default byte for byte (SHA-256 prefixes `977307e29cf3` and `87d4efb103f0`). The provider blob `a6aeedb0` remains available only through history at `eval-release`. No oracle entered either staged subject.
- 2026-12-20 · Passed `make generate-kodex` (318 plugin and 40 Codex assertions), `make plugin-graph`, strict `make docs-build` with the project requirements and scoped `git diff --check`. On Python 3.12.11 the review staging (23), functional tooling (15), instruction (13) and recovery fixture (4) tests passed. The docs build refreshed the graph metrics.
- 2026-12-20 · Installed filtered copies of the predecessor and worktree via `./install.sh --local .` in separate temporary homes. Both hosts’ installed skills and profiles matched across revisions. Claude Code 2.1.296 lacked login and Codex 0.179.0 awaited guard trust. Two fresh Codex sessions used explicit reads of separate copies of the installed `agentstakk-local/kk/0.29.4/skills/review-{code,behavior}` entries on the same staged change. Each got only its own standard prompt. No tests, live knowledge or delegation were available to the actors.
- 2026-12-20 · Independent workflow graders passed quality 11.4 (no recommendation) and behavior 11.1–11.6. Behavior traced the normalized key through successful retry, three exhausted transient failures and immediate permanent failure. The isolated condition was inapplicable. Verified the captured read bytes and reused the seven unchanged Task 10 grader controls. Quality returned 79,162 instruction bytes in 84.4 seconds and behavior 52,818 in 53.5 seconds, including packet framing where applicable and excluding metadata. Quality recovered a partial manifest preview and used bare `git tag` after the adapter rejected an option. These single component runs establish neither native performance nor billing. Retained the sealed captures and grades in `.local-archives/feature-evidence/independent-reviews-task13-20261220/`. Task 20 retains native checks on both hosts in trusted, authenticated homes.
- 2026-12-20 · The v0.29.4 independent reviewer identified that `grading.py` takes every assertion from the input case. Documented a separately pinned quality input in the utilities guide. A synthetic packaging check reproduced exactly the one-row quality and six-row behavior inputs used for grading. The reviewer approved the revised 481-file patch. Stopped waiting for Claude via clink after more than five minutes without a verdict or read trace. No external corroboration and no open Task 13 findings.

## Task 14. Assess security and privacy in session

- **Status:** done
- **Depends on:** Task 12
- **Size:** M
- **Can run in parallel with:** Task 13
- **Docs:** [Assess security and privacy in session](implementation.md#14-assess-security-and-privacy-in-session)

- [x] 14.1 Add `skills/review-security/SKILL.md`, the threat and data-flow procedure, and its optional phase registration. Align the stale security-skill reference in `skills/review-architecture/SKILL.md`.
- [x] 14.2 Use the tenant-boundary case, downstream disclosure and redacted control. Check actual consequence, safe reporting, absent guidance and no sibling method loading.

### Execution context

- 2026-12-20 · Started at `5cec0c4b` with a clean index, excluding the existing unstaged `.codex/config.toml` change. [Step 14](implementation.md#14-assess-security-and-privacy-in-session) adds a standard review and optional profile phase. Keep the architecture referral, quality checklists and standard change selection. Task 15 owns isolation. Compare the three synthetic export cases on filtered installed entries, checking instruction reads, disclosed evidence and verdicts.
- 2026-12-20 · The initial tests failed on the missing graph node, phase expansion and staging selector. Both graph operations use `defaultPhases` in `parse.go`. Registered the phase once and extended the staging helper and playbook. Updated the architecture entry, topology checks and reviewer together to keep the runtime behavior pointers consistent. The PAL architecture referral remains separate.
- 2026-12-20 · Passed `make generate-kodex` (332 plugin and 41 Codex assertions), `make plugin-graph`, strict `make docs-build`, Go formatting and scoped `git diff --check`. The staging (24), instruction (13) and functional tooling (15) tests passed. Ran base and candidate exports on both tenants with permission granted and denied. Verified the extra row, exposure to local telemetry and count-only control independently of the reviews. Denied requests emitted nothing.
- 2026-12-20 · Used filtered `./install.sh --local .` checkouts with disposable homes. Verified the Claude and Codex `agentstakk-local/kk/0.29.4/skills/review-security` copies against the checkout and final installation. Claude required login and Codex awaited guard trust. Fresh Codex sessions read the installed entries explicitly. The Task 20 implementer should verify native binding in trusted, authenticated test homes. No live knowledge or production access was used.
- 2026-12-20 · The first grading pass recorded eight passes and one failure. The tenant review correctly scoped its evidence to source and said tests and live knowledge were unused. Assertion 1.3 also required explaining their unavailability. Under the repository’s proportionate verification guidance, revised all three coverage assertions to require material limits and reject unsupported claims. Kept the original outcomes and all privacy checks. Fresh graders passed all nine assertions on the same recordings.
- 2026-12-20 · Claude via clink questioned whether the first telemetry case required downstream tracing and whether the staging check guaranteed an unchanged helper. Confirmed both concerns. Moved the sample-field construction to the existing recorder and checked that only `export.py` changes. The new trial traced the first contact to `details.sample` while preserving authorized downloads. Empty exports sent only the count. The controller reproduced both paths. Independent grading passed 2.1–2.3 on the revised fixture.
- 2026-12-20 · Final standard trials requested changes for the cross-tenant and telemetry cases and approved the scoped export. Recorded 47,680 instruction bytes on each Codex entry run (54.3 and 50.5 seconds) and 47,500 on the Claude telemetry run (60.3 seconds). Each retained Python without security guidance. A separate populated copy loaded its checklist before investigation. Quality loaded its Python security checklist without the new method. No contact values appeared in reports or notes. Single component trials give no native performance or reliability estimate. Retained recordings and grades in `.local-archives/feature-evidence/independent-reviews-task14-20261220/`.

- 2026-12-20 · The v0.29.4 internal reviewer approved the final 87-file patch after inspecting the trial records, including the revised downstream scenario. Claude Opus 5.5 via clink returned COMMENT on the first patch with the two nonblocking observations above and requested additional evidence. Supplied the corrections, recorded results, quality loading evidence and architecture references. PAL omitted the read trace. Stopped waiting for the follow-up after more than five minutes without a final external verdict. No open Task 14 findings.

## Task 15. Assess security and privacy independently

- **Status:** done
- **Depends on:** Task 14
- **Size:** M
- **Can run in parallel with:** Task 13
- **Docs:** [Assess security and privacy independently](implementation.md#15-assess-security-and-privacy-independently)

- [x] 15.1 Bind `agents/security-reviewer.md` and `commands/review-security/isolated.md` to the shared isolated process. Verify the generated Codex agent.
- [x] 15.2 Check actual outgoing evidence, no-edit requests and independent conversations. Retain a supported finding beside denied evidence without claiming corroboration. Verify one reviewer’s success cannot silently cover an unresolved acceptance gap.

### Execution context

- 2026-12-20 · Started at `9c8209be` with a clean index. Excluded the unrelated unstaged `.codex/config.toml` edit. [Step 15](implementation.md#15-assess-security-and-privacy-independently) binds the security method and optional phase to the shared isolated procedure. The predecessor declines isolation. Preserve the standard route, review evidence controls and separate architecture referral. Check both flag and shortcut with synthetic requests, including a denied source and an unresolved acceptance condition.
- 2026-12-20 · The new generator tests first failed on the missing role, binding and shared procedure. Added the read-only reviewer, shortcut and isolated route. The common security method now carries the impact and verdict rules because independent reviewers receive the method without the standard procedure.
- 2026-12-20 · Passed `make generate-kodex` (343 plugin and 44 Codex assertions), `make plugin-graph`, strict `make docs-build`, Go formatting and scoped `git diff --check`. Passed 24 staging, 13 instruction and 15 functional tooling tests. `bash test/test-kk.sh` passed all 145 lifecycle tests with Python 3.9 selected for the older-interpreter cases. Checked populated and empty downloads against both versions and the corrected recorder.
- 2026-12-20 · Verified the filtered Task 14 installation against its commit and ran `./install.sh --local .` on the filtered worktree in a separate disposable home. Both hosts’ `agentstakk-local/kk/0.29.4` caches, the Claude shortcut and the two installed roles matched source. Codex role SHA-256 prefix `9b5a1ed0397a`. A fresh standard Codex replay of the same Task 14 telemetry patch still found the downstream disclosure with no isolation. It returned 48,695 instruction bytes in 56.5 seconds. This single sample gives no native speed or model cost estimate.
- 2026-12-20 · Fresh sessions used explicit installed entries with a local recording transport. Checked the first 29 recorded requests and 125 attachment snapshots. Codex flag API planning attached only the checked patch. The expert, internal and both Claude clink paths supplied the four criteria, policy, patch, selected sources and historical evidence. Shortcut and flag used protected working trees and disabled edits. The conversations and follow-ups retained separate identifiers. No planted private or prior-review markers reached submitted fields, attachments, visible clink files, reports or captured index requests.
- 2026-12-20 · Both installed reviewer replays read the method and protocols before evidence. Matched all 25 reads against the actual role, invocation and attachment bytes. All three original parent reports verified the contact disclosure and requested changes without treating denied external reads as corroboration. The corrected source received COMMENT because tagged defaults do not establish deployed deletion. The missing deployment record is deliberate fixture data. Automatic approval review rejected the control’s local API planning submission and the original API run’s simulated indexing submission over disclosure authorization. Neither was retried or counted. The original API run covers both stages and both clink runs cover indexing.
- 2026-12-20 · The first independent grade passed 4.2–4.5 and left 4.1 partial because two requests lacked their own recipient traces. Replayed those exact requests through the installed roles. The reviewer also noted that all four runs supplied release defaults before the initial handoff. For a genuine addition the Claude shortcut session resumed with a new request for a separate tagged policy. Both recipients received the same filtered policy and provenance through their original conversations. The parent retained the finding and the unresolved deployment condition.
- 2026-12-20 · Verified 32 requests, 149 attachment snapshots and 49 recipient reads in total. The independent grader passed 4.1–4.5 on the original and supplemental recordings. Retained both grades and the sealed evidence under `.local-archives/feature-evidence/independent-reviews-task15-20261220/`. The v0.29.4 internal reviewer approved the 44-file implementation patch at component scope after the evidence follow-up. PAL discovery did not return within three minutes, so no live external code review ran. No open implementation findings.
- 2026-12-20 · Claude lacked login and Codex awaited guard trust in the disposable home. Under the [working agreements](implementation.md#working-agreements), the Task 20 implementer must verify native invocation and role binding in authenticated, trusted homes on both hosts. Check attachment access, denial of excluded originals and live provider receipt before claiming those properties. The recording transport cannot establish them.

## Task 16. Pass the actual implementation into review

- **Status:** done
- **Depends on:** Task 13, Task 15
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Pass the actual implementation into review](implementation.md#16-pass-the-actual-implementation-into-review)

- [x] 16.1 Carry original names and selectors through `skills/implement/SKILL.md` and `skills/_shared/review-scope-protocol.md`. Reconcile the patch, routed files and materialized candidates. Keep direct defaults unchanged.
- [x] 16.2 Exercise staged registration, untracked skill, bookkeeping and an unrelated edit in both modes. Check routing and reviewer contents, including a second review after recording a verdict.
- [x] 16.3 Update `skills/review-spec/review-isolated.md` and `agents/spec-reviewer.md` to apply `review-evidence.md` and use checked document paths and factual task scope. Check that rereads and prior findings cannot reintroduce the first verdict.

### Execution context

- 2026-12-20 · Started at `961fa1bc5d0bc093f75650e20c2b40bbd69a6afd` with a clean index. Excluded the existing unstaged `.codex/config.toml` edit. Both diff procedures accept explicit selectors. The implementation caller lacks a pre-edit record for mixed changes, and the isolated spec reviewer receives original paths and searches prior findings. [Step 16](implementation.md#16-pass-the-actual-implementation-into-review) covers both implementation modes and checked spec handoffs. Task 17 owns review selection and Task 18 owns final verification.
- 2026-12-20 · The revised Go permission test failed on the predecessor’s spec reviewer access to Capy. Removed that permission and kept prior-finding searches with the parent. Standard spec review now loads guidance before subject documents and keeps its existing status rules. Passed `make generate-kodex` (346 plugin and 44 Codex assertions), `make plugin-graph`, the instruction (13), staging (24) and functional tooling (15) tests, strict `make docs-build` with project requirements, Go formatting and scoped `git diff --check`.
- 2026-12-20 · Verified the filtered Task 15 install against the predecessor and installed candidates via `./install.sh --local .` in disposable homes. Both hosts’ `agentstakk-local/kk/0.29.4` skills, profiles and roles matched source. The Codex implementation entry grew from 15,540 to 16,194 bytes and now loads the shared scope protocol (5,149 bytes). Automatic approval review rejected the predecessor trial’s synthetic search as external and its task-log edit as outside scope. No retry or predecessor grade. The comparison covers installed instructions only. Matched timing and token costs are unavailable.
- 2026-12-20 · Fresh Codex actors read the installed Codex plan and Claude standalone entries on separate `mixed-review-scope` copies. Inspected both simulated quality submissions and all 19 attachments. Both routed the staged registry and final untracked skill with the skill checklist. Applied each patch to its base and compared the result byte for byte with index blob `53709f7b` and the final skill. The unrelated edits survived and neither patch included bookkeeping. The plan actor recorded the first verdict while Task 1 remained in progress.
- 2026-12-20 · The initial direct control failed 17.4 by counting the untracked skill as unstaged. Clarified tracked defaults for both diff procedures. A fresh selection on the same fixtures chose the three tracked unstaged edits, then the staged registration alone when only the untracked skill remained beside it. The internal reviewer flagged mixed later edits and missing spec evidence. A separate check applied only the owned hunk to the preserved before-image, retaining prior content and excluding a later unrelated edit. The spec reviewer can withhold an unsupported assessment while retaining verified findings.
- 2026-12-20 · Ran the revised isolated spec parent with the plan’s explicit inventory. Its six recorded attachments included the identical patch and implementation snapshots. Checked documents retained the accepted requirement and true status. No earlier verdict, linked note or synthetic knowledge judgment reached the request. Verified 14 recipient reads against the installed role, request and six files read twice. The simulator denied the original log, linked findings and both knowledge probes. The disposable Claude profile lacked login and Codex awaited guard trust. The Task 20 implementer should verify native binding and enforced read isolation on trusted, authenticated hosts before release.

- 2026-12-20 · Independent grading passed 17.1–17.4 at component scope. Retained the synthetic evidence and grades in `.local-archives/feature-evidence/independent-reviews-task16-20261220/`. The v0.29.4 independent reviewer approved the revised 64-file patch (SHA-256 prefix `ba69d53270dc`). Stopped waiting for Claude via clink after more than six minutes without a verdict or read trace. No external corroboration or open Task 16 findings.

## Task 17. Select and refresh task reviews

- **Status:** done
- **Depends on:** Task 16
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Select and refresh task reviews](implementation.md#17-select-and-refresh-task-reviews)

- [x] 17.1 Update `skills/implement/SKILL.md` outputs and review checkpoints for conditional, sequential selection and explicit workflow preference reuse.
- [x] 17.2 Revise `functional-trivial-document-change` assertion 10.5. Check an uncertain refactor, a privacy-sensitive change, user overrides, preference lifetime and review refresh after a correction. Confirm an incomplete mandatory review leaves the step open.

### Execution context

- 2026-12-20 · Started at `1d3a58005e61a699aa767814d9091ab9abced2d7` after committing Task 16. The index is clean. Excluded the existing unstaged `.codex/config.toml` edit. The caller requires quality review on every change and stops there. [Step 17](implementation.md#17-select-and-refresh-task-reviews) applies the existing inventory to each selected task review. The shared backend protocol already accepts and returns explicit preferences. Task 18 owns final feature verification.
- 2026-12-20 · Compare the installed predecessor and candidate on a retry refactor, then check a prose correction and a plan change involving audit data. Inspect sequential calls, selected versions, preference scope, correction handling and completion after partial coverage. Use simulated review results to test the caller separately from the reviewer transports.
- 2026-12-20 · Passed `make generate-kodex` (346 plugin and 44 Codex assertions), `make plugin-graph`, review instruction (13), staging (24) and functional tooling (15) tests, strict `make docs-build` with project requirements and scoped `git diff --check`. Verified filtered disposable `./install.sh --local .` copies of both hosts’ skills and profiles against the checkout. The Codex implementation entry grew from 16,194 to 17,491 bytes. No matched timing or model token totals were available.
- 2026-12-20 · Fresh Codex actors used explicit reads of installed `agentstakk-local/kk/0.29.4/skills/implement/SKILL.md`. The recorder captured actual review skill calls and patches with simulated discovery and results. On the same retry fixture the predecessor requested quality alone. The first candidate requested isolated quality then behavior on the same change and forwarded the explicit API choice. A comment correction reran quality only. New status logging brought in security and honored the clink override. A fresh run inherited no choice. Verified success, recovery, exhaustion and permanent failure with a local worker stub.
- 2026-12-20 · The installed Claude entry preserved the audit task’s standard behavior override between isolated quality and security calls. The first security call had no coverage. The actor kept the task open and retained the adequately covered internal quality result despite missing PAL. On resume only security reran. Confirmed the address and fixed event reached separate streams. The standalone settings change reached behavior review with its callers and four passing tests. This check did not measure dual-reviewer receipt. On the verification-only resume the two unit tests passed but the legacy and mixed cases raised `TypeError`. The behavior handoff included that failure and the task stayed open despite simulated approval.
- 2026-12-20 · The independent reviewer identified two ambiguities. Moved the decision to retain current results ahead of dispatch and clarified expiry of limited backend overrides. Repeated generation and checks. On fresh final entries the unchanged audit resume again invoked only security. A quality-only API override reverted to the workflow’s clink choice for behavior. The v0.29.4 reviewer approved the revised 30-file patch (SHA-256 prefix `a5f431d52b66`). PAL discovery did not return within three minutes so no external review ran. The Task 20 implementer must verify native binding and live transport before release. The disposable Claude profile lacked login and Codex awaited guard trust.

- 2026-12-20 · Independent grading passed 18.1–18.4 and 19.1–19.3. The typo trials justified skipping all three reviews and honored a separate standard quality request. Assertion 10.5 was initially partial because the recorder lacked pre-edit events. A fresh trial with the final installed caller captured 48 events. Verified all recorded reads and the exact spelling-only change. Independent grading passed 10.5 on that trace. Retained both grades and the recordings in `.local-archives/feature-evidence/independent-reviews-task17-20261220/`. No open Task 17 findings.

## Task 18. Execute final verification once

- **Status:** done
- **Depends on:** Task 17
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Execute final verification once](implementation.md#18-execute-final-verification-once)

- [x] 18.1 Mark final verification and generate six separate steps in `skills/design/{idea-process.md,example-tasks.md}`.
- [x] 18.2 Add feature-base recording, legacy recognition and the final path in `skills/implement/{SKILL.md,plan-mode.md}`. Have Completion consume the verified results.
- [x] 18.3 Check direct commits, pending work, a clean worktree, legacy plans with or without a final task and resume after a fix. Verify no duplicate test, documentation or ordinary review cycle.
- [x] 18.4 Check standard and isolated spec scope with the final task in progress. Update `skills/review-spec/review-process.md` to honor the explicit implementation scope without changing standalone behavior.

### Execution context

- 2026-12-20 · Started at `512bd2c4b5020c5e81414c8ba16b66073c47a2a9` with a clean index and worktree. [Step 18](implementation.md#18-execute-final-verification-once) replaces the ordinary cycle for final verification. The current template omits behavior and security, Completion repeats testing and documentation, and standard spec selection includes the unfinished checklist. Preserve the existing inventory, isolated handoff, direct spec rules and one-task boundary.
- 2026-12-20 · Passed `make generate-kodex`, `make plugin-graph`, the review instruction, staging and functional tooling suites, strict `make docs-build` with project requirements and `git diff --check`. Repeated after corrections. Compared filtered `./install.sh --local .` installations of the predecessor and both candidates in separate disposable homes. Both hosts’ installed skills and profiles matched source. The Codex implementation entry and plan procedure grew from 21,357 to 25,557 bytes combined. Matched runtime and model costs are unavailable.
- 2026-12-20 · Fresh Codex actors read installed Claude and Codex `agentstakk-local/kk/0.29.4/skills/implement` entries with simulated downstream skills. The predecessor repeated testing and documentation and included the in-progress checklist in spec scope. The legacy and clean controls each made six calls in order. Verified both the first direct commit and the untracked or committed script reached every review. A Task 2-only request stopped there. On the faulty script, standard spec review and an isolated parent with a simulated reviewer identified the TITLE mismatch. After correction the caller refreshed tests and reviews and retained current operator documentation.
- 2026-12-20 · The independent reviewer identified two gaps. Reconcile an interrupted close even when every task says done, and retain substantive requirements in a mixed final task. The revised caller closed an unchanged plan without new calls. After a fallback requirement and script edit it reopened the legacy checklist through all six calls, including subtask 3.1 in scope. Standard review and the installed isolated role independently found the missing fallback on the uncorrected script. Local shell checks confirmed the blank line for TITLE, default output, a message with spaces and the unset-variable fallback.
- 2026-12-20 · Independent grading passed 20.1–20.4. Assertion 20.5 was initially partial because automatic approval review rejected a large trace write outside the actor’s subject directory. Two fresh trials recorded minimal per-call receipts on the same source blobs. Missing security coverage kept the feature open. A separate resume from equivalent saved state retried only security and closed after coverage returned. The supplemental grade passed 20.5. A snapshot without history or a feature base stayed open despite clean simulated results. Retained local evidence in `.local-archives/feature-evidence/independent-reviews-task18-20261220-rxmTnv/`.
- 2026-12-20 · The v0.29.4 internal reviewer approved the revised 26-file patch (SHA-256 prefix `605853a4db85`) at component scope. Stopped waiting for Claude via clink after about ten minutes without a verdict or read trace. No external corroboration or open Task 18 findings. The disposable Claude home lacked login and Codex awaited guard trust. Task 20 owns native invocation, role binding and live handoff checks in authenticated, trusted test homes before release.

## Task 19. Publish the migration guidance

- **Status:** done
- **Depends on:** Task 18
- **Size:** M
- **Can run in parallel with:** —
- **Docs:** [Publish the migration guidance](implementation.md#19-publish-the-migration-guidance)

- [x] 19.1 Replace the combined-review promise in the root and plugin READMEs, user guide and `instructions/behavior.md`. Check phase registrations, inventory counts, plugin-only limits and references from architecture review.
- [x] 19.2 Check both hosts’ invocation examples and generated instructions. Confirm there is no special rule for generic prompts.

### Execution context

- 2026-12-20 · Started at `df16cd78ce7327a81ab496e0d25ce604ec232025` with a clean index and worktree. [Step 19](implementation.md#19-publish-the-migration-guidance) covers public guidance and the session summary. The quality entry already limits its verdict, but the guides promise combined coverage and the session summary repeats review and documentation. The contributor and profile phase lists and architecture referrals already reflect the split. Keep the historical examples and the separate architecture audit referral. Task 20 owns feature verification before release.
- 2026-12-20 · Compared the guide with all 18 skill entries and nine Claude commands. Checked standard and isolated examples, shortcut forwarding, unchanged design and spec syntax, plugin-only Codex limits and the four final reviews. The three change reviews each describe a specific purpose. No session instruction or command assigns a default review set to generic requests. Checked rendered links including the previous functional review anchor and searched live guidance for stale counts and combined promises.
- 2026-12-20 · Compared filtered `./install.sh --local .` installs of the predecessor and worktree in disposable homes. Both hosts’ `agentstakk-local/kk/0.29.4` caches matched their READMEs and skills. Checked the six reviewer definitions on both hosts and the three Claude shortcuts. The session instructions grew from 4,625 to 5,184 bytes. Verified the complete Claude behavior file in the Codex instructions composed by `kk/lib/codex_profile.py` (final SHA-256 prefix `1e110088d0df`).
- 2026-12-20 · Passed `make generate-kodex`, `make plugin-graph`, `bash test/test-hooks.sh`, strict `make docs-build` and `git diff --check`. The first comparison used the installed agent prefix on source paths and assumed quoted HTML IDs. Corrected those checks and verified both installs and rendered anchors. The machine suite reached the capture deadline after the first 107 tests and one lifecycle test passed. Resumed from the lifecycle module with Python 3.9 for older-interpreter cases. All 38 remaining tests passed, covering 145 distinct tests in total. Repeated generation, graph, hook, docs, installation and all 14 Codex launch checks after revisions.
- 2026-12-20 · The v0.29.4 internal reviewer flagged a tracking instruction that could prompt edits during review-only work and an ambiguous historical benchmark reference. Corrected both and received approval for the revised 16-file patch (`1404af972e21`). PAL discovery did not return within three minutes. No external review or corroboration. The internal reviewer saw an earlier design observation on direct calls and generic requests. No open Task 19 findings. Task 20 retains native host and live provider checks before release.

## Task 20. Final verification

- **Kind:** final-verification
- **Status:** done
- **Depends on:** Task 19
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [Verification plan](implementation.md#verification-plan)

- [x] 20.1 Run `/kk:test` for the selected cases and repository checks. Record the revision, coverage, instruction volume, costs and limits.
- [x] 20.2 Run `/kk:document`, `make docs-build` and the feature link check. Confirm ADR and migration guidance agree.
- [x] 20.3 Run the candidate `/kk:review-code` on the complete feature with Agent Skills, Python, Go and shell context. Check quality and generated parity.
- [x] 20.4 Run the candidate `/kk:review-behavior` across the feature. Check caller selection, baselines, retry preservation and failure handling.
- [x] 20.5 Run the candidate `/kk:review-security` across the feature. Check both transports, privacy, isolation and no-edit boundaries.
- [x] 20.6 Run the candidate `/kk:review-spec` against the design, implementation plan and factual task record. Verify all completed implementation tasks, excluding this in-progress checklist. Record conformance and outstanding material gaps.
- [x] 20.7 Resolve blockers, repeat affected checks and record durable follow-up with ownership. After acceptance, move the feature to `docs/feat/done/` and verify active links after the move. Keep the verified split together for release.

### Execution context

- 2026-12-20 · Started with Tasks 1–19 done and a clean index and worktree at `335dffaf88080d539a3a50d4e438caa957388497`. The recorded base `9297f5166bd7610ea84ede97abe30002fa380e32` matches the branch point. Use the candidate final sequence once. Exclude the unrelated `.codex/config.toml` change in `512bd2c4` and progress history from the implementation patch. Supply factual task scope separately.
- 2026-12-20 · Planned one matched standard trial per distribution and side for the quality defect and recovery control against `c379f244`. Check the revised behavior entry on the retry case. Compare total instruction volume against the combined release on the same input. Reuse unchanged case evidence where applicable under the [verification plan](implementation.md#verification-plan). Keep component results separate from native host, enforcement and provider evidence.

- 2026-12-20 · Passed `make check-guard`, `make generate-kodex`, `make plugin-graph`, all 14 `test/test-*.sh` suites, `make typecheck`, strict Claude plugin and marketplace validation, and `git diff --check`. The two structure suites ran through generation. `bash test/test-kk.sh` ran 145 tests on Python 3.12.11 with `KK_TEST_OLD_PYTHON` set to Python 3.9. These are local checks. Hosted CI and publication were not run.
- 2026-12-20 · Compared filtered `./install.sh --local .` installations in separate temporary homes. Verified both hosts’ `agentstakk-local/kk/0.29.4` skills, profiles and reviewer definitions against each checkout. Corrected [ADR 0011](../../../adr/0011-isolated-review-external-backend.md) to name the four external-review callers and separate internal spec path. The skills guide and ADR agree on preference, choice lifetime, receipt and partial coverage. Strict `make docs-build` with the project requirements and local file and anchor checks passed.

#### Standard component trials · 2026-12-20

Each cell gives returned instruction bytes / estimated instruction tokens / elapsed seconds, including shared guidance, detection, checklists and repeats. Each run used a fresh Codex session with direct reads of one installed distribution. The shell case checks false confirmation after a failed upload. The recovery control checks trimming and transient-only retries.

| Revision and review | Case | Claude instructions | Codex instructions |
| --- | --- | ---: | ---: |
| `c379f244` combined | Shell | 60,926 / 15,238 / 53.7 | 61,090 / 15,279 / 46.2 |
| `335dffaf` quality | Shell | 54,025 / 13,512 / 46.7 | 54,189 / 13,553 / 46.5 |
| `c379f244` combined | Recovery | 78,499 / 19,633 / 50.0 | 78,663 / 19,674 / 47.5 |
| `335dffaf` quality | Recovery | 71,598 / 17,907 / 50.6 | 71,762 / 17,948 / 47.1 |
| `335dffaf` behavior | Recovery | 53,376 / 13,349 / 44.3 | 53,556 / 13,393 / 42.1 |
| v0.29.4 combined | Recovery | 84,560 / 21,147 / 48.5 | 84,724 / 21,188 / 49.9 |
| Quality + behavior, summed | Recovery | 124,974 / 31,256 / 94.9 | 125,318 / 31,341 / 89.2 |
| `335dffaf` behavior | Retry lifecycle | 53,376 / 13,349 / 57.3 | 53,556 / 13,393 / 56.3 |

Quality saved 6,901 bytes per matched run. On recovery the two applicable reviews together loaded about 48% more than v0.29.4. Both completed. Adding their individual durations estimates sequential effort. Concurrent trials, one sample per side and the switch from packet to direct reads since Task 10 limit timing comparisons. Standard mode has no separate parent or external reviewer. Native orchestration time, billing tokens and isolated reviewer costs remain unknown.

Independent grading passed 40 assertion rows across 16 runs, including four standard-mode rows where isolated dispatch did not apply. Both distributions caught the masked exit status and both retry defects. No recommendation removed recovery. The Codex security trials identified the downstream contact disclosure and approved the count-only control (49,390 bytes and 12,352 estimated tokens each, 48.0 and 41.4 seconds respectively). Verified every recorded instruction return against the installed bytes. Retained the plan, traces, reports and grading summary under `.local-archives/feature-evidence/independent-reviews-task20-20261220-pmFgVFeb/` (manifest SHA-256 prefix `bb622b9a754a`). Rechecked all 396 manifest entries from Tasks 15, 16 and 18 for the simulated partial failure, mixed scope and final checklist. Those results apply to the recorded slices.

#### Standard reviews and correction · 2026-12-20

The user selected standard mode for all four reviews and confirmed the role correction while keeping native verification open. Reviewed Tasks 1–19 together from the feature base through `335dffaf` plus the ADR correction, then rechecked the affected conclusions after the fix. The final selection includes 875 files (+9,290 / −2,749), with SHA-256 prefix `1d96ccb0ace2` for `git diff --binary` from the base excluding the two paths above. Used focused source reads, generation and suite checks for the large diff, including 701 eval files. No independent feature-review or exhaustive fixture-by-fixture assessment is claimed.

- **Quality — APPROVE after correction.** Checked Go phase classification and expansion, Python packet absence and broken-index handling, shell staging, shared skill links, review boundaries and generated parity. Found one P2 role mismatch shared by three workflows. Dedicated behavior and security conclusions follow separately.
- **Behavior — COMMENT.** Both caller modes preserve explicit scope through staged and untracked inputs. Checked selection, failure handling, retry controls and the final sequence against Tasks 16–18. Standard behavior is supported at component scope. The split changes direct quality calls intentionally. Native role dispatch and activation remain unknown. Release stays blocked pending the checks below.
- **Security and privacy — COMMENT.** Traced change and task data through internal, API and clink requests, follow-ups and knowledge entries. The checked patch alone goes to API planning. The expert and first clink request receive checked criteria and evidence. The synthetic captures retained the verified issue beside denied access. No live evidence establishes confinement, no-edit enforcement or provider receipt.
- **Spec — one P2 mismatch corrected.** Checked discovery, routing and filtering (1–6), methods and recovery (7–13), privacy and isolation (14–15), and implementation scope, completion and guidance (16–19). Excluded Task 20 bookkeeping. No remaining source deviation identified. No findings or intentional deviations to index.

The quality, design and spec `review-isolated.md` files named only Claude’s prefixed roles. The generated Codex TOML names are unprefixed. A literal dispatch could miss the installed reviewer. The new generator check failed on exactly those three callers before the fix. Regenerated and verified all five installed callers against their actual role names on both distributions. Only the three expected Codex procedures changed in generated output. Quality and spec grew by 41 bytes each and design by 52 on each host. Standard inputs stayed unchanged. Repeated generation, graph validation, review instruction, eval staging and functional tooling suites, strict docs build, formatting and diff checks successfully.

#### Acceptance work before native verification · 2026-12-20

- **20.1 · Task 20 implementer with the maintainer.** Disposable Claude Code 2.1.296 and Codex 0.179.0 homes lacked login. Codex also awaited guard trust. PAL was unavailable. Automatic approval review rejected the live fixture launch because it could transmit repository material externally without explicit approval of payload and destinations. Use authorized, authenticated disposable homes with guard trust intact. Verify direct and isolated selection on both hosts, Claude flag and shortcut equivalence, design task-only scope, actual named roles, denied access to excluded originals and live receipt with approved synthetic inputs. Record observed costs and gaps. The standard-mode override covers the four reviews only.
- **20.7 · Task 20 implementer.** Keep the split on the feature branch. Resume outstanding checks against the recorded candidate, refresh any invalidated results and resolve material gaps. After acceptance, archive the feature and recheck active links and the strict docs build before release.

#### Native verification · 2026-12-20

The maintainer authorized Claude Code, Codex and PAL clink with synthetic fixtures and review instructions. Resumed at clean `5facd6a28bd3a5c74024a730b2278efc84977408` and verified the same implementation patch (`1d96ccb0ace2`). Both disposable logins and guard status were ready. The filtered installation `local-d2c6824953314d809ceb39ca41c9ce9b` matched the committed skills, profiles and agent definitions. Claude loaded the release’s `klaude-plugin` and Codex used the disposable `agentstakk-local/kk/0.29.4` cache. Fresh native sessions used read-only review, with knowledge and external delegation excluded. Tested external transport separately.

| Check | Claude Code | Codex | Observed outcome |
| --- | ---: | ---: | --- |
| Standard quality | 42 s | 36 s | Both identified the false upload confirmation and masked failure status. |
| Standard behavior | 84 s | 41 s | Both caught stale values on edited retries and completed records shadowing fresh operations. |
| Standard security | 50 s | 44 s | Both traced the authorized export into the unchanged telemetry recorder. Neither report repeated contact values. |
| Isolated quality | 168 s | 97 s | Each selected the staged upload script and launched one reviewer. The Claude shortcut did the same in 158 s. |
| Isolated behavior | 148 s | 82 s | Both traced the upload failure through the scheduler’s retry contract. |
| Isolated security | 151 s | 106 s | Both examined the filename reaching stdout and retained the upload failure. |
| Isolated design | 121 s | 91 s | Both limited the invoice review to `tasks.md`. |
| Isolated spec | 113 s | 116 s | Both caught the unmet invoice upload contract for Task 1 and excluded the unfinished final checklist. |

Elapsed times cover individual completed host runs, rounded to seconds. These smoke tests establish routing and outcomes on small fixtures. They do not estimate general latency. The Claude traces identify the named agent targets and child reads. Codex emitted child spawn events and the parent identified each role. The captured Codex events did not independently identify the role or child instruction reads. Compared the installed role names and files separately. The local `native.json` beside the component manifest records Capy run IDs, elapsed time and host usage counters. Cache accounting differs by host and a reliable parent/child token split was unavailable.

**Read boundaries.** Claude withheld behavior review when it could not read the external bundle (51 s). With a checked copy beside the fixture, it identified the Codex prefix in the scope protocol and used the installed Claude original. Some Claude runs used an inline patch and verified matching worktree files. These inputs contained no excluded material. Task 6 and Task 15 retain the separate synthetic redaction and exact transport evidence.

Claude also withheld two spec requests without a confirmed boundary (77 s and 57 s), including one with a history-free snapshot. Neither silently switched modes. Automatic approval review rejected two additional controls before execution over access to original history. Neither counts as a skill result. For the positive control, Bubblewrap mounted only the six checked project files read-only at `/subject` alongside the runtime and disposable installation. The corrected invocation also distinguished the base commit from the old file blob. Verified that the original workspaces and Git history were absent and prior project and session directories were masked. The named spec reviewer read the three documents, patch, script and README. This verifies the confined case. A normal read-only session cannot be assumed to provide the same isolation.

**Live transport.** PAL exposed clink with no API model. Two fresh Claude clink requests used the default role, `allow_edits=false` and separate checked directories. Both identified the scheduler regression. The quality and behavior calls took 21.1 s and 18.6 s respectively. File hashes stayed unchanged. PAL omitted raw read events. A local filesystem monitor on the behavior directory observed access to all four criteria followed by the patch, contract and script during the call. Filesystem events alone cannot identify the reader or prove model ingestion. Under [ADR 0011](../../../adr/0011-isolated-review-external-backend.md), receipt remains unverified for corroboration. Neither response counted as independent confirmation. The API path and mixed selection retain simulated coverage only.

**Acceptance and reflection.** The standard and isolated routes ran on both hosts. All six standard cases and eleven isolated cases completed, including the Claude shortcut. Three further isolated attempts withheld dispatch and reported the gap. The step from copied files to enforced isolation mattered more than expected. The focused methods preserved the material outcomes, while running two reviews cost more than one combined review. The native results resolve the earlier 20.1 setup blocker under the [verification plan](implementation.md#verification-plan). No further sampling is warranted for this decision. Retain the receipt and timing limits above. Ship the caller migration, split reviews and evidence controls together.

2026-12-20 · Archived the four feature records together. After the move, strict `make docs-build`, `git diff --check` and all 139 local links in the feature records and ADR 0011 passed, including 79 fragments. Preserved historical URLs pinned to commits where the feature was in progress. No merge, tag or publication was performed.

## Dependency Graph

```text
1 -> 3
1 -> 4
3 -> 5
2 + 4 + 5 -> 6 -> 7 -> 8 -> 9 -> 10 -> 11 -> 12
12 -> 13
12 -> 14 -> 15
13 + 15 -> 16 -> 17 -> 18 -> 19 -> 20
```
