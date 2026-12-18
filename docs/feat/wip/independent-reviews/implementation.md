# Implementation plan for independent reviews

> [Design](design.md) · [Tasks](tasks.md) · [Issue #169](https://github.com/serpro69/agentstakk/issues/169)
> Reference checkout `4ffb29f2` (v0.29.3). This plan describes future changes.

## Working agreements

Use [AGENTS.md](../../../../AGENTS.md), the [contributor guide](../../../contributing/plugin-development.md) and the [testing guide](../../../contributing/testing.md). Paths starting with `skills/`, `agents/`, `commands/`, `instructions/` and `profiles/` below are relative to `klaude-plugin/`. Other paths start at the repository root.

- Keep the existing combined method available to current callers until the replacements and callers are ready. Ship the cutover as one coherent change. During development use the candidate skills explicitly for verification. An installed older plugin cannot demonstrate the new workflow.
- For every slice, update a representative fixture or existing assertion before changing behavior. Keep grader answers outside `test-files/`. Use new eval IDs within each skill, preserve historical records and credit valid equivalent results. Do not repair intentionally missing links in fixtures.
- Put shared instructions in `skills/_shared/` once. Add relative `shared-*.md` symlinks only to actual consumers. Pass the resolved absolute plugin root to internal agents. Construct runtime file paths from it. Keep the plugin self-contained and repository ADR references in repository docs.
- For each new skill use a focused trigger, check [description limits](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short), and keep the full procedure out of the description. Match the entry-point ordering to the detailed workflow. Check for duplicated investigation steps after extraction. Update the relevant user and contributor documentation with each public change.
- Register new skills, command directories, shared links and agents as they become executable in `test/test-plugin-structure.sh` and `test/test-codex-structure.sh`. Regenerate via `make generate-kodex` after canonical edits. This runs generator tests and both structure checks. Inspect generated `kodex-plugin/` and `kk/baseline/codex/agents/`, including untracked files. Never hand-edit projections. The [generator manifest](../../../../scripts/kodex-generate-manifest.yml) already includes all skills and copies profiles. Claude command wrappers do not become Codex commands.

## 1. Choose the external backend for existing isolated reviews

Start with [the current protocol](../../../../klaude-plugin/skills/_shared/external-review-invocation.md) and [ADR 0011](../../../adr/0011-isolated-review-external-backend.md). Both code and design reviews use it. Amend the ADR's preference decision, with rationale and consequences, while retaining the historical decision. Preserve one discovery per invocation, model selection, CLI identity and failure rules.

1. Change `skills/review-code/evals/external-api-available` to exercise both choices. Give the API-runtime-failure fixtures in both skills an explicit API choice where both paths exist. Include a CLI-only control, API-only control, failed discovery and standard mode without PAL. → Verify an eligible API no longer silently suppresses eligible clients.
2. Update `skills/_shared/external-review-invocation.md` to resolve eligibility from advertised tools and one `listmodels` result. Apply the [decision table](design.md#external-review-policy). Preserve explicit identity overrides, exclusion of the authoring provider, the retired client rule, client deduplication and the unresolved-roster question. Build no roster from guessed metadata. → Verify one fresh call per eligible provider on clink or one complete API review, never a mixture.
3. Replace contradictory policy copies in `skills/{review-code,review-design}/{SKILL.md,review-isolated.md}` and `commands/review-code/isolated.md` with references to the shared decision. Keep the design branch document-only. Add the portable `--isolated` route to code review and preserve scope forwarding. → Verify the API continuation failure retains attributed findings and triggers no clink recovery. Design review still receives document criteria.
4. Update both plugin READMEs and `docs/user-guide/{skills,mcp-servers}.md` for this change. → Verify availability, user choice and execution failure are distinguished. Keep the existing PAL minimum, [c73dab7d](https://github.com/serpro69/pal-mcp-server/commit/c73dab7d8cf9d791961b84614a0e082b74ee5569), whose discovery covers both modes. No new PAL tool, setting or dependency is needed.

## 2. Handle an active profile without review guidance

Use the existing `k8s-operator` profile, which can activate on `PROJECT` but has no review phase. This gives the optional-phase rule a real caller before adding skills.

1. Exercise missing directory, present directory with no index and missing selected content in `test/review_instructions_test.py`. Update `skills/review-code/scripts/prepare_instructions.py` in both index collection and checklist decision validation. → Verify a missing phase is recorded and contributes zero decisions. A missing index inside a phase, unreadable content or broken link remains visible and blocks investigation. Preserve path boundaries and complete decision checks.
2. Align `skills/review-code/packet-preparation.md`, direct reads in the standard and isolated processes, `agents/profile-resolver.md` and `skills/_shared/profile-detection.md`. → Verify a mixed profile still loads the populated phase, and a profile without guidance still runs the general method. Run `bash test/test-review-instructions.sh`.
3. Register the two optional phase names in `cmd/plugin-graph/{graph,parse}.go`, `test/test-plugin-structure.sh` and the repository phase conventions as each consumer lands. Cover recognition with a small graph fixture. → Verify `make plugin-graph` recognizes populated phases and ignores absent ones. Keep the existing quality path and Go manifest. No new vendored phase is requested.

## 3. Run behavior review in session

1. Create `skills/review-behavior/SKILL.md` and its standard procedure. Introduce `skills/_shared/diff-review-process.md` by extracting the reusable standard steps from `skills/review-code/review-process.md`. Keep one source for scope selection, loading, evidence limits, self-checking, severity, indexing and closure. Each skill supplies its own method, phase name and expected coverage. → Verify a standard behavior review runs in session with no agent or PAL call.
2. Reuse the existing `functional-review.md` text through a temporary shared source and consumer symlinks while the combined review still exists. Track its 1,200-word check and generated copy at the actual source and consumer locations in the structure test. Update the helper's `COMMON` list and the agent and PAL criteria paths in the same change. Keep links in the shared source resolvable from the shared directory and its consumers. → Verify the old combined entry still loads the method and the new entry traces the same retry failure independently. Remove the transitional link in [step 10](#10-complete-the-quality-cutover).
3. Use the shared detection procedure and direct reads of `review-behavior/index.md` where present. Keep the optimized packet helper specific to quality. Do not route a behavior review through its quality bootstrap. → Verify a missing phase uses the generic method and a no-spec review still checks unchanged consumers.

## 4. Run behavior review in isolation

1. Extract the common steps from `skills/review-code/review-isolated.md` into `skills/_shared/isolated-diff-review.md`. Both callers supply the internal role, required criteria, assessment goal and lens-specific coverage. Keep the existing combined criteria in the old caller until cutover. Replace the fixed four-file calculation with exact reconciliation against the caller's declared common and method files plus resolved checklists. → Verify omission of an applicable criterion remains visible.
2. Adapt the code branch of `skills/_shared/pal-codereview-invocation.md` and the clink framing in the shared isolated procedure to describe the selected review. Preserve the initial diff-only API planning request, full expert continuation, complete first clink manifest and per-reviewer follow-ups. Keep document review unchanged. → Verify each reviewer receives the same relevant historical source and candidate bytes for a staged change with conflicting worktree edits.
3. Add `agents/behavior-reviewer.md`, the isolated skill route and `commands/review-behavior/isolated.md`. Extract reusable read-only agent instructions from `agents/code-reviewer.md` as needed. Each agent loads its own method and supplied checklist paths before reading evidence. → Verify the parent checks consequential findings against the selected source, marks unsupported or unchecked claims and retains a supported blocker when another reviewer fails.

## 5. Preserve behavior evaluations under their new owner

Move the operative `skills/review-code/evals/functional-*/` cases to `skills/review-behavior/evals/`. Retarget skill names, prompts, checkpoint instructions and grader references to the behavior entry and agent. Keep inputs and expected material outcomes stable. Leave quality routing cases at their existing paths. Inspect other external fixtures for explicit functional criteria and assign them to the skill whose outcome they actually exercise.

The current `skills/review-code/evals/_harness/setup.sh` stages its parent directory. Extend that existing harness to select a sibling suite explicitly, keeping the original default and checks against unsafe paths and oracle leakage. Update `test/test-review-eval-staging.sh` and `scripts/functional-review-evals/README.md`. → Verify both suites stage separately, preserve the staged diff and release tags and keep grader files out of the actor workspace. Run the staging and functional-review tool tests. Do not edit archived evidence.

## 6. Run security and privacy review in session

Add `skills/review-security/SKILL.md`, its methodology and focused evals. Use the shared standard procedure and direct phase reads as in behavior review. Register `review-security/` for optional profile content. Keep the threat and data-flow reasoning in this skill so it can evolve without changing quality guidance.

Exercise a synthetic multi-tenant export with an access boundary and a downstream personal-data disclosure. Include a control with correctly scoped access and redacted telemetry. → Verify the report distinguishes the access decision from the downstream disclosure, names actual consequences without reproducing sensitive data, and accepts the protected control. A generic checklist recital is insufficient. No external security scanner or production access is necessary.

## 7. Run security and privacy review in isolation

Add `agents/security-reviewer.md` and `commands/review-security/isolated.md`. Bind the skill's isolated route to the shared isolated process with its own criteria. Pass relevant policy evidence, trust boundaries and source paths without author conclusions. Keep the no-edit contract and normal evidence restrictions.

Exercise a supported privacy concern alongside a reviewer with denied evidence. → Verify equivalent scope, separate conversations, retained findings, explicit missing coverage and no unsupported corroboration. Compare the shortcut and argument forms. Verify generated Codex references resolve to the security agent.

## 8. Select reviews for an implementation task

Update `skills/implement/SKILL.md` required outputs, modes, Step 3 and closing instructions. Use `plan-mode.md` and `standalone-mode.md` for mode-specific recording only. Keep the applicability rules in one place. Carry the user's explicit backend choice through ordinary caller context. A later review still discovers its own available backends. Never share reviewer conversation IDs.

Update `skills/implement/evals/functional-trivial-document-change` assertion 10.5 to allow a justified review skip while preserving pre-write and scope checks. Add an uncertain runtime refactor and a dependency or privacy-sensitive change. → Verify the [selection rules](design.md#individual-tasks-and-standalone-implementation), a single backend decision prompt when both remain available, explicit overrides and no duplicate review indexing. Apply a correction that changes the data path and verify affected reviews receive refreshed evidence.

## 9. Run all final feature reviews

Update `skills/design/{idea-process.md,example-tasks.md}` and the final verification handling in `skills/implement/{SKILL.md,plan-mode.md}`. Include distinct test, documentation, quality, behavior, security and spec steps. Respect existing explicit final steps and supply missing coverage when executing an older plan. Leave frozen plans untouched. Do not run the ordinary task selector a second time over final verification.

Exercise a feature whose first task is committed and whose last task changes an interacting consumer. → Verify each code-related review covers the complete feature, spec review covers all feature documents, and a clean worktree does not suppress earlier committed changes. A prior task result cannot substitute for final review. Update the workflow summary in `instructions/behavior.md`, also consumed by `kk/lib/codex_profile.py`.

## 10. Complete the quality cutover

Move the functional method from temporary sharing into `skills/review-behavior/functional-review.md`. Remove only the transitional links and update live links, structure assertions and agent references. Preserve the original word budget. Retain shared change context and scope where needed. Pin the quality bootstrap in `skills/review-code/scripts/prepare_instructions.py` to the complete quality procedure and applicable shared instructions. Ensure the direct path loads equivalent content.

Narrow `skills/review-code/{SKILL.md,review-process.md,review-isolated.md}`, `agents/code-reviewer.md` and its shortcut together. Retain existing quality, security and reliability checklists, evidence verification and incidental finding reporting. Remove mandatory behavior tracing and release verdicts from quality-only templates and PAL payloads. → Verify an existing quality fixture and a realistic maintainability defect, then compare loaded files for all three skills. No skill invokes a sibling or loads its methodology. A report identifies its scope even when clean.

## Verification plan

Use the [final task](tasks.md#task-11-final-verification) to verify the feature. Update `docs/user-guide/{skills,profiles,mcp-servers}.md`, `docs/contributing/{index,plugin-development}.md`, both plugin READMEs and repository instructions for the new entry points, selection, preference lifetime, changed quality scope and optional phases. Keep [ADR 0004](../../../adr/0004-skill-workflow-ordering.md) intact. Preserve historical results in `docs/feat/done/`.

**Deterministic checks.** Run `make generate-kodex`, `make plugin-graph`, `bash test/test-review-instructions.sh`, `bash test/test-review-eval-staging.sh`, `bash test/test-functional-review-tools.sh` and `make docs-build`. Inspect generated diffs and new files. Run the repository's required `test/test-*.sh` suites, including `test/test-kk.sh` for delivery of the new agents. Reuse matching current results. Preserve applicable CI and release checks. The docs build excludes feature records, so check their relative links separately.

**Bounded comparison.** Before measuring, record the actual predecessor and candidate, host, model, mode, fixture revision, capabilities and knowledge setup. Start with one matched run per side and host on a quality issue, retry regression and benign change. Compare the old combined entry to the responsible new skills on the same input. For new privacy coverage use the defect and control in step 6. Include a multi-task workflow and one isolated partial-failure scenario. Reuse the targeted slice results. Record instruction bytes or words actually returned, elapsed time and available token counts separately for parent and reviewers, with workflow totals where observable. Identify mock results, missing counters, tool failures and model variation. Keep all attempts.

**Decision.** Require correct material findings, preserved controls, coverage of the agreed paths and honest limitations. Compare approved behavior, including new skip and backend-choice semantics, against the appropriate expectation. Do not grade old selection rules as current requirements. Check the grader and fixture before attributing a discrepancy to the skill. Broaden only for a named uncertainty, such as a missed boundary, host-specific dispatch gap or reproducible false blocker. A synthetic replay can establish decision logic, never live provider support. Missing evidence remains an explicit limit. See [ADR 0010](../../../adr/0010-proportionate-verification.md).
