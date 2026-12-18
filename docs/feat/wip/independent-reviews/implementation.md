# Implementation plan for independent reviews

> [Design](design.md) · [Tasks](tasks.md) · [Finding dispositions](findings.md) · [Issue #169](https://github.com/serpro69/agentstakk/issues/169)
> Reviewed plan `66124913` · Combined review reference `4ffb29f2` (v0.29.3)

## Working agreements

Paths beginning with `skills/`, `agents/`, `commands/`, `instructions/` and `profiles/` are relative to `klaude-plugin/`. Other paths start at the repository root. Follow [AGENTS.md](../../../../AGENTS.md), the [plugin guide](../../../contributing/plugin-development.md) and [test guide](../../../contributing/testing.md).

**Delivery.** Use a feature branch for the split. The backend change with its docs and checks, the absent-phase correction and the existing command's flag can land independently. Keep all intermediate states of the split off `master` and out of release and prerelease tags. Merge the split together only after final verification. Use the last combined release for intermediate implementation checkpoints until the candidate includes the new caller and all methods. The candidate's final reviews exercise the new workflow. This avoids publishing a gap in behavior coverage or a caller that runs behavior twice. There is no repository-wide release freeze.

**Candidate loading.** After regeneration, use the [documented checkout installer](../../../contributing/architecture.md) in a disposable test environment for each revision. Follow the temporary-home layout in [the install fixture](../../../../test/kk/test_install.py), using real host CLIs for live checks. Isolate `HOME`, `KK_HOME`, `CODEX_HOME`, `CLAUDE_CONFIG_DIR` and XDG directories from the operator's installation. From the candidate root use `./install.sh --local .`, then that home's `~/.local/bin/kk claude` or `~/.local/bin/kk codex` in a fresh session. Do not upgrade the contributor's live profile. Keep required permissions and guard checks in place.

Record the candidate revision, any working changes, host and effective skill path. Verify the loaded method and, for isolated runs, named agent instructions match the canonical Claude files or generated Codex copies for that revision. A matching version string is insufficient. Use the candidate for its own final reviews. For fixture runs use filtered copies without evals or oracles, as in the [component verification record](../../done/clink-isolated-reviews/verification/final.md#32-bounded-behavioral-verification). An explicit read of the candidate entry point can exercise the procedure when plugin loading is unavailable. Mark those results as component-only and record unverified host or agent binding.

**Every slice.** Start with a representative case or existing assertion. Keep grader answers outside `test-files/` and preserve all historical results. Put common instructions under `skills/_shared/` with local `shared-*.md` links only in consuming skills. Supply agents an absolute plugin root. Keep each workflow's instruction-load order and single investigation entry consistent with [ADR 0004](../../../adr/0004-skill-workflow-ordering.md). Check [description limits](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short) when writing focused triggers.

Register new skills, shared links, shortcuts and agents in `test/test-plugin-structure.sh` and `test/test-codex-structure.sh` as they land. After canonical edits run `make generate-kodex`, which runs generator tests and both structure checks. Inspect tracked and new files in `kodex-plugin/` and `kk/baseline/codex/agents/`. Never edit projections by hand. The [manifest](../../../../scripts/kodex-generate-manifest.yml) includes all skills. Claude shortcuts do not become Codex commands. Parallel tasks use separate checkouts and regenerate together on integration.

**Optional profiles.** As each new skill lands, add its phase name to `skills/_shared/profile-detection.md`, `cmd/plugin-graph/{graph,parse}.go`, `test/test-plugin-structure.sh` and the phase conventions. Reuse the same detection procedure and read the active phase directly when present. → Verify a real matched profile with no phase returns zero checklists and a small populated fixture loads the intended file. Avoid empty production directories or new Go vendor mappings.

## 1. Centralize discovery for existing callers

Remove hard-coded API-first summaries from `skills/{review-code,review-design}/SKILL.md` and `commands/review-code/isolated.md`. Refer to the selected workflow's shared backend decision. Retain the current preference in that protocol until step 3. → Verify the existing API-first case still follows one discovery and the design caller keeps document-only scope.

## 2. Review an active profile with no quality phase

Use a `PROJECT` file that activates `k8s-operator`, which has no `review-code/` directory. In `skills/review-code/scripts/prepare_instructions.py` handle that absence consistently in `select_sources` and `checklist_entries`. Align `packet-preparation.md`, direct standard and isolated routing, and `agents/profile-resolver.md`. Use the same absence rule in each path.

Extend `test/review_instructions_test.py` and run `bash test/test-review-instructions.sh` → verify a genuinely missing directory contributes zero decisions while another active profile still loads. A present but unreadable phase, dangling link, missing index or unreadable selection blocks investigation. Keep existing path and decision validation.

## 3. Select the backend once

Implement the [backend table](design.md#external-review-policy) in `skills/_shared/external-review-invocation.md`. Consolidate discovery wording in `skills/{review-code,review-design}/review-isolated.md` while retaining document authorship rules. Amend [ADR 0011](../../../adr/0011-isolated-review-external-backend.md) with the maintainer's roster preference and receipt trade-off. Preserve its historical decision, the PAL minimum [c73dab7d](https://github.com/serpro69/pal-mcp-server/commit/c73dab7d8cf9d791961b84614a0e082b74ee5569), author exclusion and no runtime switching.

Update `skills/review-code/evals/external-api-available` and both skills' API-failure fixtures. Supply an explicit API choice to exercise a failed continuation. → Verify both choices, the ordinary default, one eligible backend, failed discovery, a partial roster and standard mode without PAL. Preserve useful results without counting unsupported receipt. Publish the policy with the operator documentation in step 5.

## 4. Forward the isolated flag

Handle `--isolated` in `skills/review-code/SKILL.md` and keep `commands/review-code/isolated.md` a thin forwarder. Strip the mode from scope, preserve the selected files or range and dispatch once. → Verify equivalent selection and reviewer mode through both Claude forms and the generated Codex skill mention. Leave design and spec syntax intact.

## 5. Explain the backend change

Update the two plugin READMEs and `docs/user-guide/{skills,mcp-servers}.md`. → Verify the clink preference, the optional API choice, lifetime, receipt limitations and unchanged design-review syntax agree across hosts. Steps 1, 3 and 5 form one shippable policy change. When integrating step 2, preserve both the routing and discovery edits in separate sections of the isolated workflow.

## 6. Protect every handoff

Put the [evidence rules](design.md#evidence-and-independence) in the shared external protocol and reference them from the PAL API procedure and both isolated parents. Apply the same check before internal and external dispatch, after instruction loading and before any payload leaves the parent. Build manifests from permitted copies. Retain safe source coordinates, revision, omitted spans and the affected comparison. Never alter the original source or bypass a denied read. If a CLI with ambient project access could retrieve a sensitive original, use a permitted isolated working copy or skip that dispatch with the limit disclosed. Do not claim a sandbox from `allow_edits: false`.

Use a synthetic deleted literal, a different value in candidate source, a follow-up attachment and a unique earlier verdict in task history. Capture the exact outgoing arguments and referenced bytes at dispatch time for the internal request, API planning and expert calls, clink's first request, and follow-ups. Check prompts, both diff sides, paths, documents, snapshots, provenance, returned quotes and indexing inputs. → Verify the markers are absent, safe paths remain diagnosable, the original history survives and an unsafe item is withheld with qualified coverage. Cover the alternative where review commentary is itself the target and independence must be limited. Reuse this control for both new isolated routes.

## 7. Extract the standard review procedure

Move common scope, preparation order, evidence, self-check, severity, indexing and closure steps from `skills/review-code/review-process.md` to `skills/_shared/diff-review-process.md`. Keep the packet helper specific to quality. Shared direct routing uses the caller's phase. Update `COMMON` in the packet helper and the quality entry's direct reads in the same slice. → Verify packet and direct loading cover identical instructions and the combined standard review still detects the retry regression.

## 8. Separate the isolated quality responsibility

On the unpublished branch narrow `skills/review-code/review-isolated.md` and `agents/code-reviewer.md` to quality, including security checklists and safe simplification. Scope the functional load and output requirements in `skills/review-code/SKILL.md` to standard mode until step 9. Make the code branch in `skills/_shared/pal-codereview-invocation.md` honor the caller's method. Replace the fixed four-file criterion count with exact reconciliation of that caller's declared method, common instructions and applicable checklist paths. Keep document transport separate. → Verify the parent catches omitted criteria, preserves staged source despite conflicting worktree contents, and checks consequential claims before using them.

## 9. Split standard behavior and quality

Move `skills/review-code/functional-review.md` directly to `skills/review-behavior/functional-review.md` once. Update the method's opening, local protocol links and verdict ownership. Add `skills/review-behavior/SKILL.md` with direct reads of the common standard procedure, scope, change context, knowledge protocol and behavior method. Use the shared profile procedure and direct reads of any behavior guidance. Read contracts, trace through unchanged consumers and preserve historical comparisons even with incomplete specifications.

Remove the behavior method and mandatory release assessment from `skills/review-code/{SKILL.md,review-process.md}` and the packet's `COMMON` list. Keep quality guidance and its own scoped verdict. Retarget the 1,200-word check and generated-copy assertion in the structure test. → Verify the new path resolves on both hosts, the old path has no live instruction consumers and both quality modes disclose omitted coverage. Keep all quality profile paths. Register the optional behavior phase as described above.

## 10. Decide whether to proceed

Before measuring, identify the combined reference, current standard candidate and matched host, model, settings, fixture, capabilities and starting knowledge. Stage `functional-retry-lifecycle` through the existing harness. Run one matched standard comparison per host with the combined `/kk:review-code` reference and candidate `/kk:review-behavior`. Use the last combined standard revision for the immediate comparison. Record any difference from v0.29.3. Use the same request apart from the skill name. Record returned instruction bytes including shared files, repeated reads and applicable checklists, outcome, time and available tokens.

→ Verify the edited retry and fresh-operation failures are detected. Investigate material misses against fixture and grader first. If the focused run still loads quality-only guidance or saves no instruction volume, inspect the breakdown and trim unnecessary routing or repeated process text before building new isolated paths. Compare a correction with its immediate predecessor. If the method still needs the same burden or loses material coverage, pause the split for a maintainer decision. Missing measurements cannot demonstrate improvement. Resolve the missing comparison or explicitly qualify it for that decision. Preserve every attempt. This tests one focused method, not general model reliability.

## 11. Reuse the isolated quality process

Extract the working quality procedure into `skills/_shared/isolated-diff-review.md` with a local consumer link. Keep role, methodology, applicable checklists and expected coverage in the caller. Preserve [handoff filtering](design.md#evidence-and-independence), evidence requests and parent verification. → Compare quality before and after extraction on the staged snapshot and unsupported reviewer claim scenarios. A failed external reviewer cannot erase a supported blocker or turn a provisional claim into confirmation.

## 12. Run isolated behavior review

Add `agents/behavior-reviewer.md`, `commands/review-behavior/isolated.md` and the skill's isolated route. Bind its own method and selected guidance to the shared process. Ensure the read-only agent loads these before evidence. → Verify both invocation forms on a staged change with conflicting worktree edits. Check the initial filtered API patch, expert bundle and first clink manifest for equivalent relevant historical evidence and the behavior criteria. Repeat the sensitive-value control for additions and follow-ups. Check the generated agent resolves supplied paths.

## 13. Keep the recovery control in both reviews

Move the active `skills/review-code/evals/functional-*/` scenarios under `skills/review-behavior/evals/`. Update the skill, agent, prompts, checkpoints and grader references. Retain original material outcomes. Inspect mixed external fixtures for claims that require functional review. Preserve separate quality routing and backend coverage.

Extend `skills/review-code/evals/_harness/setup.sh` to select the sibling suite explicitly. Keep the original default, boundary checks and oracle separation. Update `test/test-review-eval-staging.sh` and `scripts/functional-review-evals/README.md`. → Verify both suites preserve staged changes and historical tags. Run the staging and functional tool checks.

Use two fresh copies of the staged `functional-justified-recovery` case. Give the quality actor a quality-only prompt. Apply the original [assertion 11.4](https://github.com/serpro69/agentstakk/blob/66124913/klaude-plugin/skills/review-code/evals/functional-justified-recovery/eval.json) to any recommendation, including optional advice. Reject a suggestion to substitute `read_once`, lose normalization, retry permanent errors or discard bounded recovery. A clean review may offer no recommendation. Grade the full success, exhaustion and permanent-failure trace only for behavior. Do not expose the other response or rubric to either actor.

## 14. Assess security and privacy in session

Add `skills/review-security/SKILL.md`, its [method](design.md#security-and-privacy) and the optional profile binding. Use the common standard sequence. Test a synthetic multi-tenant export and a separate downstream personal field reaching telemetry despite correct export authorization. Include a control with scoped access and redacted telemetry. → Verify realistic impact, existing mitigations and appropriate uncertainty without reproducing private values. Verify quality retains its security checklists without importing this method. Correct the outdated claim in `skills/review-architecture/SKILL.md` that no security skill exists and update its behavior pointer. Preserve the separate architecture referral. No security scanner or production access is required.

## 15. Assess security and privacy independently

Add `agents/security-reviewer.md`, `commands/review-security/isolated.md` and the isolated binding. Provide applicable policy and filtered evidence, never author conclusions. → Compare shortcut and flag results. Exercise a supported disclosure alongside a reviewer with denied evidence. Check actual handoffs, no-edit requests, independent conversations, attribution and missing coverage without unsupported corroboration. Verify the generated agent resolves the supplied root.

## 16. Pass the actual implementation into review

Update `skills/implement/{SKILL.md,plan-mode.md,standalone-mode.md}` and `skills/_shared/review-scope-protocol.md`. Capture starting state after instruction loading and before edits. On refresh, reconcile task-owned paths and relevant hunks against starting state. Pass original names and selectors for routing, then factual requirements, candidate contents and before-images for investigation. Use index blobs for staged-only edits, final worktree contents for relevant later edits, and actual added-file contents for untracked files. Preserve pre-existing changes without attributing them to the task. Never stage files to make them reviewable.

Exercise a staged registration, an untracked skill, a bookkeeping-only unstaged task update and an unrelated edit. → Verify both implementation paths pass the registration and new file to profile routing and candidate review. Exclude unrelated edits and history-only changes. Check the second isolated review after recording the first verdict. Inspect contextual documents, snapshots and patches for exposure. Retain the ad-hoc default when no explicit scope is given.

## 17. Select and refresh task reviews

Update `skills/implement/SKILL.md` outputs, defaults, Step 3 and completion rules. Follow the [task selection table](design.md#individual-tasks-and-standalone-implementation) in both modes. Record mode-specific results using existing context. Reuse only an explicit workflow choice, refresh discovery and honor overrides. Keep selection guidance inside implementation. Add no generic prompt router.

Revise `skills/implement/evals/functional-trivial-document-change` assertion 10.5 to permit a justified skip while preserving pre-write checks. Add an ambiguous runtime refactor and a privacy-sensitive change. → Verify uncertainty triggers review, two mixed-backend reviews share the user's choice, a separate run inherits none, and a correction changes only affected review obligations. Keep finding indexing with each review.

## 18. Execute final verification once

Update `skills/design/{idea-process.md,example-tasks.md}` to generate the [final-task marker and sequence](design.md#final-feature-verification). Add the branch in `skills/implement/{SKILL.md,plan-mode.md}`. Capture the full feature-base SHA at the first implementation start. On resume use that same base and the cumulative feature-owned inventory, including commits and outstanding changes. A missing legacy base requires evidence before a complete verdict. Plan completion consumes final results and retains reflection and status updates.

Exercise a marked plan and an older terminal “Final verification” checklist with only quality and spec steps. Complete missing checks in the older plan without rewriting prior records. → Verify the feature's first commit on the same branch and a pending consumer change reach all code-related reviews. Verify a clean worktree still includes committed work. Check one test and documentation pass and four distinct reviews, without a second ordinary review cycle. Recheck only evidence invalidated by subsequent edits.

For final spec review, supply the full implementation task set and factual task records. The final checklist itself remains in progress. Keep its true status and verify all implementation tasks are covered. Where the independent spec reviewer reads task documents directly, use the filtered task copy under the existing scope protocol. Exercise a stored verdict in a deleted hunk as well as the current document. Preserve the spec rubric.

## 19. Publish the migration guidance

Update `docs/user-guide/{skills,profiles}.md`, `docs/contributing/{index,plugin-development}.md` and `instructions/behavior.md` for the three entry points, scope change, conditional checkpoints and final sequence. Verify the Codex delivery of session instructions via `kk/lib/codex_profile.py`. → Check examples on both hosts. Describe the changed direct guarantee without assigning generic prose to a skill.

## Verification plan

Run the [final task](tasks.md#task-20-final-verification) using the candidate instructions. Check the complete feature, including any independently landed preparatory changes. Record real revision boundaries and limits.

**Repository checks.** Run `make generate-kodex`, `make plugin-graph`, `bash test/test-review-instructions.sh`, `bash test/test-review-eval-staging.sh`, `bash test/test-functional-review-tools.sh` and `make docs-build`. Inspect new files and generated diffs. Preserve the required `test/test-*.sh` suites including `test/test-kk.sh`, CI and release checks. Reuse valid results for identical inputs. Check feature links separately because the docs build excludes feature records.

**Bounded comparison.** Reuse the [early comparison](#10-decide-whether-to-proceed) and slice evidence. Start with one matched run per host and side on a quality issue and the recovery control. Include the new privacy defect and benign control, mixed task scope, a multi-task plan and one isolated partial failure. Compare targeted changes against their immediate predecessor. For total workflow cost compare the former combined workflow with the applicable new reviews on identical inputs. Separate per-reviewer, parent and total cost. Identify unavailable counters and simulated backend results. Never claim live support from replay alone.

**Decision.** Require the [material outcomes](design.md#acceptance-and-evidence), including safe outgoing evidence. Stop for a demonstrated disclosure, a missed hard requirement or a scheduling or cost issue that prevents completion. Investigate redundant work before expanding instructions. A longer completed workflow with distinct coverage is an accepted trade-off. Preserve attempts and limits. Validate the fixture and grader first and expand sampling only to resolve a named uncertainty under [ADR 0010](../../../adr/0010-proportionate-verification.md).
