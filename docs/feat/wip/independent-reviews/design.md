# Independent code, behavior and security reviews

> Issue [#169](https://github.com/serpro69/agentstakk/issues/169) · 2026-12-18 · Design agreed, pending review
> [Implementation plan](implementation.md) · [Tasks](tasks.md)

## Problem and decision

A developer reviewing a PR may want one focused opinion. An implementation agent needs to check changes after individual tasks and again across the finished feature. Today `/kk:review-code` combines quality checklists, functional tracing, compatibility assessment and reviewer coordination. Adding a full security and privacy assessment to that workflow would ask every reviewer to follow a third methodology. The concern is maintenance and instruction complexity. No decline in review quality has been observed.

**Make the three reviews independent public skills.** The caller chooses the reviews and runs them as separate steps. Each invocation has one methodology, one report and one verdict. There is no invocation that runs all three. The existing specification review remains independent.

This is a recurring workflow in Claude Code and Codex. For a feature with several implementation tasks, each task can need zero to three code-related reviews. Final verification always includes four reviews. With two eligible clink providers, one isolated code-related review requests one internal and two external reviews. Running all three separately requests nine reviews in total. Separate steps reduce the responsibilities of each reviewer. They can repeat preparation and increase total elapsed time.

## Public interface

| Standard invocation | Claude Code shortcut for isolated mode | Owns |
| --- | --- | --- |
| `/kk:review-code` | `/kk:review-code:isolated` | Implementation quality, architecture and existing profile checklists |
| `/kk:review-behavior` | `/kk:review-behavior:isolated` | Intended behavior, compatibility and operational readiness |
| `/kk:review-security` | `/kk:review-security:isolated` | Security and data privacy |
| `/kk:review-spec` | `/kk:review-spec:isolated` | Conformance to the feature documents, unchanged |

The first three accept `--isolated` alongside existing scope arguments. For example, `/kk:review-behavior --isolated HEAD~3..HEAD` and its Claude shortcut select the same range. Codex uses the generated skill mention, for example `$kk:review-behavior --isolated HEAD~3..HEAD`. A shortcut forwards the scope and mode to the skill. It contains no separate review procedure.

**Migration matters.** Existing `/kk:review-code` invocations still work, but their verdict now covers quality. Users who previously relied on them for functional or release checks should also invoke `/kk:review-behavior`. Name the reviewed area in the report. An ad-hoc quality approval cannot certify behavior, deployment or privacy. Update callers and user guidance in the same rollout. Leave historical feature records intact.

## What each reviewer does

### Quality

Keep SOLID, architecture, simplicity, error handling, performance, maintainability, removal guidance and the existing security and reliability checks. Keep all existing `profiles/<name>/review-code/` content, including security checklists. Explain the actual cost and a simpler safe alternative when challenging complexity. Check that a proposed fix preserves the required behavior. A quality review can identify a defect without completing a full compatibility assessment.

### Behavior

Move the [v0.29.3 functional method](https://github.com/serpro69/agentstakk/blob/v0.29.3/klaude-plugin/skills/review-code/functional-review.md) into the behavior skill. Preserve the [original functional review outcomes](../../done/functional-review/design.md#outcomes-and-acceptance) across the calling workflow. Read requirements and component contracts, label inferred intent when necessary and trace changed entry points through dependencies to unchanged consumers. Compare expected and actual outcomes across meaningful success, failure, retry, recovery and reuse paths. Check durable state and intermediate states where the contract requires them.

Distinguish the reviewed change from a release baseline. Use actual historical evidence with provenance for required combinations such as a new consumer and an older provider. Separate code correctness from deployment, migration and activation. Keep Supported, Blocked, Unknown and Not applicable conclusions for relevant dimensions. A missing specification narrows certainty and still requires behavioral reasoning. Pending work never excuses a regression in a current flow.

### Security and privacy

Start with the changed surface. Identify assets, actors, trust boundaries, entry points and assumptions about who may act on whose data. Follow the relevant data or operation through checks, side effects, downstream services and storage. Include unchanged components when they determine the result.

- Check identity, authorization, tenant separation, privilege changes and the effect of retries or background work on access decisions.
- Trace sensitive fields through collection, purpose, minimization, access, transmission, storage, logs, exports, third parties, retention and deletion. Compare with applicable project or organizational rules when supplied. Identify missing policy evidence without inventing legal obligations.
- Examine secrets, dependencies, build and artifact integrity, permissions, configuration defaults and abuse of legitimate functionality where the change affects them.
- For each concern, identify the actor or data subject, conditions, expected protection, observed path, consequence, evidence and uncertainty. Check existing safeguards before reporting. Keep sensitive values out of evidence and reports.

For example, a correctly authorized export may copy a personal field to telemetry even though the export destination needs it and the telemetry destination does not. The security reviewer traces both destinations and checks the stated data policy. A control that removes the field before telemetry should change the conclusion. A typo with no effect on executable instructions or data handling warrants only a brief scope explanation.

## One review from selection to verdict

1. **Load instructions.** Each skill loads its own procedure and applicable shared protocols. Select scope from metadata, honoring explicit files or revisions. Otherwise use unstaged changes, then staged changes if none are unstaged. Request a range when neither exists. Keep the same candidate throughout.
2. **Resolve guidance.** Apply the shared profile procedure once per invocation. The skill name selects the phase. An absent optional phase contributes no checklist. A present phase with a missing index, or a selected instruction that cannot be read, must be reported and resolved before investigation. A missing profile match never disables the common methodology.
3. **Respect [ADR 0004](../../../adr/0004-skill-workflow-ordering.md).** Only bounded inspection of declared routing predicates is allowed early. Log each predicate and path, inspect at most about 16 KiB per candidate file, and load uncertain conditionals conservatively. Read complete selected instructions before the single investigation entry point. This applies separately to the parent and each reviewer. If the investigation introduces new targets, resolve new guidance before assessing them.
4. **Investigate or prepare.** Establish task scope, contracts, intent, baselines and evidence limits. Then obtain the selected diff and the correct worktree, index or revision contents. Standard mode conducts the review in session without PAL or subagents. In isolated mode the parent prepares equivalent evidence and the current skill's criteria for an independent internal agent and the selected external reviewers. Keep comparable evidence additions available to all relevant reviewers. Never pass another reviewer's conclusions as context.
5. **Verify and report.** Each skill owns self-checks, severity, coverage, outstanding evidence, its verdict and systemic finding indexing. An isolated parent verifies consequential claims against source and applicable contracts before using them for remediation, indexing or the verdict. Deduplicate within the invocation, preserve provenance, conflicting evidence and native external severity. Independent agreement requires relevant evidence. Unverified external receipt cannot corroborate. Preserve useful partial results and identify missing coverage. If every reviewer fails, report incomplete review. Never silently switch modes.

Use the current P0–P3 impact scale. A verified P0/P1 or a hard acceptance violation warrants REQUEST_CHANGES. A nonblocking actionable issue or material missing evidence warrants COMMENT absent a stronger blocker. APPROVE is scoped to supported conclusions. A clean review ends without invented work. Other material defects encountered incidentally remain reportable. The implementing agent reconciles overlapping fixes across reviews without producing a joint score.

## External review policy

Change the backend preference in [ADR 0011](../../../adr/0011-isolated-review-external-backend.md) and the shared external protocol for the three isolated code-related reviews and `/kk:review-design`. Keep document criteria and document transport separate. `/kk:review-spec` retains its own internal reviewer.

| Discovery result | Action |
| --- | --- |
| Eligible clink roster only | Attempt every eligible provider once, sequentially. |
| Both eligible | Offer clink as the default and ask whether to use the API instead. Respect an existing explicit choice for this workflow. |
| Eligible API only | Use the existing two-step PAL codereview path. |
| Neither eligible | Continue internally and name the external coverage limit. |
| Discovery fails or required eligibility evidence is missing | Preserve the existing unresolved-discovery outcome. Do not infer availability from errors. |

Inspect tools and discover capabilities once per isolated invocation. Keep the existing CLI provider identification, authorship exclusion, one client per provider and disclosure rules. Resolve outstanding roster questions without guessing. A configured executable alone does not prove authentication. With both choices available, a default in the prompt is not an answer. The independent internal review may proceed while awaiting a choice.

Reuse the user's stated backend preference for the current implementation workflow, including subsequent tasks and corrections. Carry it as caller context. An explicit override supersedes it. Recheck availability for each new invocation and disclose if the preferred option is unavailable. Selecting the only available backend does not establish a user preference. Keep rosters, conversation IDs and reviewer results local to each review. Refresh factual evidence before reuse. A new standalone invocation has no saved preference.

Freeze one backend for the invocation, including evidence follow-ups. No automatic retries or switching after a runtime failure. Preserve the existing clink no-edit request, fresh conversations, per-reviewer continuations and observable receipt rules. Keep the API planning and expert steps together. The caller supplies the current review's criteria in either path.

## Caller decisions

### Individual tasks and standalone implementation

`/kk:implement` refreshes the actual change context and test evidence, then runs applicable reviews sequentially in the following order. Default to isolated mode unless the user explicitly overrides it. Use the same selection guidance for standalone work and plan tasks.

| Step | Run when | Example |
| --- | --- | --- |
| Quality | Implementation code or executable instructions change | A refactor, workflow or runtime configuration change |
| Behavior | Observable behavior, state, compatibility or operations could change | A refactor that could discard retry semantics |
| Security | Access, trust, data handling, dependencies or privileges could change | A new log field, deployment permission or dependency |

Run a review when its applicability is uncertain. A pure spelling fix in non-operative prose may skip all three. A Markdown change to shipped agent instructions can affect behavior. Base the decision on effects, not extensions. Keep the reason for a skip concise. Explicitly requested reviews still run.

After a correction, refresh evidence and reconsider which reviews the correction affects. Recheck those conclusions before completion. Preserve hard delivery requirements and record material gaps under the existing completion rules. Review skills index their own findings.

### Final feature verification

`/kk:design` generates distinct subtasks for `/kk:test`, `/kk:document`, `/kk:review-code`, `/kk:review-behavior`, `/kk:review-security` and `/kk:review-spec`, in that order. `/kk:implement` runs each review on the complete feature, even where earlier tasks skipped a review. Use the actual feature base and complete candidate, including committed work and relevant pending changes. Explicitly identify separate selectors where needed. A clean worktree alone says nothing about the feature range. If the base cannot be established, obtain it or report the missing scope. Do not repeat the normal task-level review cycle over this final checklist.

## Acceptance and evidence

- Each direct invocation and each isolated reviewer uses only its assigned methodology plus applicable common and profile guidance. Adding a review requires no edits to another review's methodology.
- Existing quality, behavior and evidence-handling cases retain their material outcomes under the responsible skill. Security and privacy cases cover a real protection gap beyond implementation checklists and a benign control.
- Task selection handles clear, uncertain and harmless changes. Final verification covers all four reviews on the full feature. Partial failures retain usable results and disclose gaps.
- Both hosts support direct and isolated entry points, clink preference and user choice. Verify the actual scope and result independently of wording.
- Compare instructions loaded, elapsed time and token use with the immediate predecessor under matching conditions. Report per-review and whole-workflow costs separately. There is no presumed speedup or arbitrary threshold. See the [verification plan](implementation.md#verification-plan) and [ADR 0010](../../../adr/0010-proportionate-verification.md).

## Assumptions

- Focused instructions make it easier to complete the relevant method. Compare observed review decisions and loaded guidance, including shared text.
- Existing reusable protocols keep independent skills maintainable. Check that a change to provider policy has one authoritative home.
- Short selection guidance avoids unnecessary reviews without missing ambiguous changes. Exercise both a prose typo and a change to executable instructions.
- Ordinary sequential clink calls suffice. Measure duration and partial results without relying on a PAL release.
- The implementing caller can carry a stated preference between tasks. Check two reviews in one workflow and a separate fresh invocation.

## Not Doing

- No comprehensive invocation, `--lens` router, cross-skill verdict or findings merger. The caller already sequences independent reviews.
- No automatic parallel execution across skills, extra dispatch agents or PAL dependency upgrade. [PAL #79](https://github.com/serpro69/pal-mcp-server/issues/79) is an independent enhancement.
- No new selection engine or blanket profile population. Short applicability guidance and existing indexes suffice.
- No quality profile rename. Existing checklists, links and Go vendoring retain their current paths.
- No changes to specification review methodology, formal security certification or legal compliance audit. Those require different evidence.

## Rejected Alternatives

| Alternative | Reason |
| --- | --- |
| Extend one review or run three methods in one invocation | Concentrates instructions in the same reviewer context. |
| Central coordinator, nested coordinators or a convenience wrapper | Adds scheduling, failure handling and consolidation that callers already provide. |
| Annotate every checklist with lens membership | Adds a routing dimension and migration to existing indexes. |
| Restrict specialization permanently to quality | Prevents targeted domain guidance for behavior and security. |
| Run every review after every task | Imposes full review cost even on harmless changes. Final verification supplies complete coverage. |
| Require concurrent PAL dispatch | Host scheduling, combined response limits and partial-result recovery are unresolved. None is required for separate reviews. |
