# Independent code, behavior and security reviews

> Issue [#169](https://github.com/serpro69/agentstakk/issues/169) · 2026-12-18 · Revised after two design reviews
> [Implementation plan](implementation.md) · [Tasks](tasks.md) · [Consolidated findings](findings.md)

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

**Intentional change to direct calls.** This decision supersedes [functional review outcome 1](../../done/functional-review/design.md#outcomes-and-acceptance) and its [exclusion of a separate skill](../../done/functional-review/design.md#not-doing). A named `/kk:review-code` request runs one focused quality review. Requiring that reviewer to perform functional tracing too would undo the split. Both modes must identify the scope and say that dedicated behavior and security/privacy reviews were outside this invocation, even on a clean result. Request `/kk:review-behavior` for compatibility and release questions. Migrate callers and publish this change together. Keep prior results intact.

An unqualified request such as “review my changes” stays with the host agent. It can infer intent or ask for clarification. Skill descriptions explain each purpose. No session instruction, skill trigger or command assigns a default set of reviews to generic prose. The selection table below belongs to `/kk:implement` only.

The new `--isolated` argument covers the three diff reviews only. This feature changes backend choice for `/kk:review-design` but leaves its [existing mode syntax](../../../user-guide/skills.md#isolated-reviews-and-external-models) alone. It has no registered isolated command file. Specification review keeps its existing invocation, internal agent and rubric. Its final-task input changes as described below.

Claude Code and machine-installed Codex provide the named reviewers. A [plugin-only Codex installation](../../../getting-started/plugin-only.md) provides skills without the bundled agents. Standard mode works without them. In isolated mode disclose any unavailable role and apply the existing partial-failure rules. Do not substitute an in-session review or claim a named agent ran.

## What each reviewer does

### Quality

Keep SOLID, architecture, simplicity, error handling, performance, maintainability, removal guidance and the existing security and reliability checks. Keep all existing `profiles/<name>/review-code/` content, including security checklists. Explain the actual cost and a simpler safe alternative when challenging complexity. Check that a proposed fix preserves the required behavior. A quality review can identify a defect without completing a full compatibility assessment.

### Behavior

Move the [v0.29.3 functional method](https://github.com/serpro69/agentstakk/blob/v0.29.3/klaude-plugin/skills/review-code/functional-review.md) into the behavior skill. Keep outcomes 2–5 in implementation and behavior review. Read requirements and component contracts, label inferred intent when necessary and trace changed entry points through dependencies to unchanged consumers. Compare expected and actual outcomes across meaningful success, failure, retry, recovery and reuse paths. Check durable state and intermediate states where the contract requires them.

Distinguish the reviewed change from a release baseline. Use actual historical evidence with provenance for required combinations such as a new consumer and an older provider. Separate code correctness from deployment, migration and activation. Keep Supported, Blocked, Unknown and Not applicable conclusions for relevant dimensions. A missing specification narrows certainty and still requires behavioral reasoning. Pending work never excuses a regression in a current flow.

### Security and privacy

Issue #169 proposed the quality and behavior split. During design the maintainer explicitly requested a third review for developers who need a security and privacy assessment across components on both hosts. This is a preventive requirement. **Quality owns known implementation patterns in changed code. Security owns actors and data flows across trust boundaries.** Both may surface the same defect. Existing security checklists remain with quality.

Start with the changed surface. Identify assets, actors, trust boundaries, entry points and assumptions about who may act on whose data. Follow the relevant data or operation through checks, side effects, downstream services and storage. Include unchanged components when they determine the result.

- Check identity, authorization, tenant separation, privilege changes and the effect of retries or background work on access decisions.
- Trace sensitive fields through collection, purpose, minimization, access, transmission, storage, logs, exports, third parties, retention and deletion. Compare with applicable project or organizational rules when supplied. Identify missing policy evidence without inventing legal obligations.
- Examine secrets, dependencies, build and artifact integrity, permissions, configuration defaults and abuse of legitimate functionality where the change affects them.
- For each concern, identify the actor or data subject, conditions, expected protection, observed path, consequence, evidence and uncertainty. Check existing safeguards before reporting. Keep sensitive values out of evidence and reports.

For example, a correctly authorized export may copy a personal field to telemetry even though the export destination needs it and the telemetry destination does not. The security reviewer traces both destinations and checks the stated data policy. A control that removes the field before telemetry should change the conclusion. A typo with no effect on executable instructions or data handling warrants only a brief scope explanation.

## One review from selection to verdict

1. **Load instructions.** Each diff review loads its own procedure and applicable shared protocols. Use the caller's explicit task or feature inventory when supplied. For a direct request honor explicit files or revisions, otherwise choose unstaged changes and fall back to staged changes. Request a range when neither exists. Select from metadata and keep the same candidate throughout.
2. **Resolve guidance.** The main agent resolves profiles for the selected scope. Use the selected revision for filename adjacency and bounded predicates, including the pre-change version for deletions. Pass original logical paths to detection even when evidence is materialized elsewhere. The invoking skill selects the phase. A Python change can match Python while contributing zero behavior or security checklists. Those optional phases initially have no content. Keep the [spec review](../../../../klaude-plugin/skills/review-spec/review-process.md) lookup convention. An absent phase directory contributes no checklist. A broken index or unreadable selected instruction blocks investigation. Always apply the skill's own methodology.
3. **Respect [ADR 0004](../../../adr/0004-skill-workflow-ordering.md).** Only bounded inspection of declared routing predicates is allowed early. Log each predicate and path, inspect at most about 16 KiB per candidate file, and load uncertain conditionals conservatively. Read complete selected instructions before the single investigation entry point. This applies separately to the parent and each reviewer. If the investigation introduces new targets, resolve new guidance before assessing them.
4. **Investigate or prepare.** Establish task scope, contracts, intent, baselines and evidence limits. Then obtain the selected diff and the correct worktree, index or revision contents. Standard mode conducts the review in session without PAL or subagents. In isolated mode the parent prepares equivalent permitted evidence and the current skill's criteria for each reviewer under the [handoff rules](#evidence-and-independence). Keep relevant additions equivalent.
5. **Verify and report.** The isolated parent checks every P0/P1 equivalent and any other claim used for a fix, verdict or indexing against the selected source and contract. Attribute disagreements and native severities. Count unchecked claims and exclude them from decisions. Deduplicate within this review. Corroboration requires two independent, evidenced supporters and a supporting parent check where required. A single verified issue can block. Each review owns its systemic finding indexing.

**Completion depends on coverage.** A successful internal review can stand when PAL is unavailable. An evidenced external review can still be useful if the agent fails. Disclose failed, withheld and unverified attempts. A response without evidence of relevant review cannot establish a clean result. If every reviewer fails, report incomplete review and leave the required step open. Never silently switch modes. A required review with unresolved acceptance evidence stays open even if other reviews passed.

Use the current P0–P3 impact scale. A verified P0/P1 or a hard acceptance violation warrants REQUEST_CHANGES. A nonblocking actionable issue or material missing evidence warrants COMMENT absent a stronger blocker. APPROVE is scoped to supported conclusions. A clean review ends without invented work. Other material defects encountered incidentally remain reportable. The implementing agent reconciles overlapping fixes across reviews without producing a joint score.

### Evidence and independence

The parent applies these rules before the first handoff of every isolated review and again for additions, continuations and replacement requests. A later security review cannot undo an earlier disclosure. All modes keep sensitive values out of reports and indexing.

- Inspect permitted material locally. Never open prohibited paths to filter them. Check outgoing text, filenames, attachments and what each attachment resolves to, including deleted lines, historical blobs, test output and task documents. Replace sensitive values with marked omissions in separate copies. Retain safe paths, revision, line mapping and the reason for omissions. Never substitute an unchecked original when a copy is inaccessible.
- Map each supplied item back to the selected source and classification (unchanged, redacted or withheld). For filtered material pass only the checked snapshot. Verify required criteria against the original selection and actual submitted paths against the safe manifest. Redaction cannot silently remove a required instruction. Withhold the affected dispatch if the method cannot be supplied intact or access to sensitive originals cannot be constrained where necessary. Keep the worktree unchanged. A no-edit instruction cannot enforce read isolation.
- Send requirements, accepted decisions, task status and observed verification facts with attribution. Remove verdicts, reviewer advice and prior findings from contextual excerpts, diff hunks and snapshots, including both sides of changes to `tasks.md`. Keep the durable record intact. If earlier commentary is itself an explicit target, identify exposed reviewers and exclude affected claims from independent corroboration. Use the same rule if exposure is discovered later. An in-session review makes no independence claim.
- Isolation also covers indirect inputs. A later reviewer must not retrieve conclusions on this change from the knowledge store, a linked findings file or the original task log. Keep searches for earlier review conclusions with the parent. Pass only relevant facts that can be checked against source. Request missing evidence through the parent rather than reopening an excluded original.
- Filter returned quotes and diagnostics before display, indexing or forwarding. Retain attribution and mark omissions. Remove temporary copies after required follow-ups. Where filtering hides evidence material to acceptance, leave the conclusion open.

## External review policy

Change the backend preference in [ADR 0011](../../../adr/0011-isolated-review-external-backend.md) and the shared external protocol for the three isolated code-related reviews and `/kk:review-design`. Keep document criteria and document transport separate. `/kk:review-spec` retains its own internal reviewer.

The maintainer primarily uses clink and wants coverage from every eligible configured provider. API-first discovery bypasses that roster whenever one API model is available. Prefer clink for breadth, accepting sequential latency and potentially weaker receipt evidence. A CLI response without observable criteria and source receipt remains attributable but cannot corroborate a finding. A user may prefer the single API review instead.

| Discovery result | Action |
| --- | --- |
| Eligible clink roster only | Attempt every eligible provider once, sequentially. |
| Both eligible | Honor an explicit choice. Otherwise default to clink and, when possible, ask whether to use the API instead. Report the choice or default used. |
| Eligible API only | Use the existing two-step PAL codereview path. |
| Neither eligible | Continue internally and name the external coverage limit. |
| Discovery fails or required eligibility evidence is missing | Preserve the existing unresolved-discovery outcome. Do not infer availability from errors. |

Inspect tools and discover capabilities once per isolated invocation. Resolve the eligible roster before applying the table. Distinguish missing discovery evidence from a verified empty roster. Keep the existing CLI provider identification, authorship exclusion, one client per provider and disclosure rules. A configured executable alone does not prove authentication. When clink is selected, attempt each eligible client once, sequentially, subject to the evidence rules. When the API is selected use its two-step protocol only. While a question is pending, the internal review can proceed and external dispatch waits for the answer.

Reuse the user's stated backend preference for the current implementation workflow, including subsequent tasks and corrections. Carry it as caller context. An explicit override supersedes it. Recheck availability for each new invocation and disclose if the preferred option is unavailable. Selecting the only available backend does not establish a user preference. Keep rosters, conversation IDs and reviewer results local to each review. Refresh factual evidence before reuse. A new standalone invocation has no saved preference.

Freeze one backend for the invocation, including evidence follow-ups. No automatic retries or switching after a runtime failure. Preserve the existing clink no-edit request, fresh conversations, per-reviewer continuations and observable receipt rules. Keep the API planning and expert steps together. The caller supplies the current review's criteria in either path.

## Caller decisions

### Individual tasks and standalone implementation

Before edits, record the task's starting revision and relevant pre-existing staged, unstaged and untracked state. After edits, supply each review an **explicit task scope** in both plan and standalone modes. Include relevant commits, index changes, worktree changes, new files and deletions. Exclude unrelated edits and bookkeeping-only changes. If a file contains unrelated hunks, use the actual before/after evidence to isolate the task. Where ownership is uncertain, resolve it or identify the missing coverage before claiming completion.

Use one inventory of original paths, change kinds and candidate selectors for routing and review. Supply contents only after instruction loading. Derive the review patch and file snapshots from the same before and after states. For a path changed in several layers, show the net task change once and retain its provenance. Include new file contents as additions even when Git has no diff for them. Represent deletions with the old path and before-image. Reconcile the patch, routed paths and reviewed versions before dispatch. If source changed during preparation, refresh the affected scope and guidance.

`/kk:implement` refreshes the actual change context and test evidence, then runs applicable reviews sequentially in the following order. Default to isolated mode unless the user explicitly overrides it. Use the same selection guidance for standalone work and plan tasks.

| Step | Run when | Example |
| --- | --- | --- |
| Quality | Implementation code or executable instructions change | A refactor, workflow or runtime configuration change |
| Behavior | Observable behavior, state, compatibility or operations could change | A refactor that could discard retry semantics |
| Security | Access, trust, data handling, dependencies or privileges could change | A new log field, deployment permission or dependency |

Run a review when its applicability is uncertain. A pure spelling fix in non-operative prose may skip all three. A Markdown change to shipped agent instructions can affect behavior. Base the decision on effects, not extensions. Keep the reason for a skip concise. Explicitly requested reviews still run.

Run the selected reviews on the same candidate before remediation. After a correction, refresh evidence and reconsider which reviews the correction affects. Recheck those conclusions before completion. Preserve hard delivery requirements and record material gaps under the existing completion rules. Review skills index their own findings.

### Final feature verification

New plans mark the final task with `**Kind:** final-verification`. For an older active plan, recognize a unique terminal verification task by its heading and feature-wide checklist after loading the plan. Preserve additional promised steps. If none exists, run the sequence once at feature completion. Resolve ambiguous scope before treating a task as final. A request limited to one ordinary task never authorizes the rest of the plan.

Record the full starting commit in `tasks.md` as **Feature base** before the first implementation edit. Keep it across resumes and direct commits to `master`. Account separately for any existing feature edits or unrelated changes at the start. For work already underway, use a verified pre-feature revision from the plan, history or author. Never guess from current HEAD or the last task.

`/kk:design` generates distinct subtasks for `/kk:test`, `/kk:document`, `/kk:review-code`, `/kk:review-behavior`, `/kk:review-security` and `/kk:review-spec`, in that order. `/kk:implement` runs each review on the complete feature, even where earlier tasks skipped a review. Use the actual feature base and complete candidate, including committed work and relevant pending changes. Explicitly identify separate selectors where needed. A clean worktree alone says nothing about the feature range. If the base cannot be established, obtain it or report the missing scope. Do not repeat the normal task-level review cycle over this final checklist.

The final task replaces the ordinary execution/test/review cycle. For spec review, all implementation tasks must be complete. Pass them as the verification scope and identify the in-progress final checklist as bookkeeping. Keep its true status. Both modes check the whole implementation and its cross-task contracts without grading the unfinished checklist as missing work. Do not close a plan with blocked implementation tasks.

Plan completion consumes current test and documentation evidence, records reflection and closes the plan. Record the reviewed candidate and outstanding steps in the existing execution context. Refresh checks affected by later changes. A resume continues at the first outstanding or invalidated step. Updating the review log alone does not invalidate a review.

## Delivery and early decision

Keep transitional skills on a feature branch and publish the split only after verifying the complete caller migration. Ship the broader clink default only with the evidence protections in place. Test candidate skills in fresh sessions from the checkout on both hosts. The installed combined workflow remains available to users throughout development.

Before adding the new isolated paths, compare focused standard behavior with the last combined standard review on the same retry fixture. Include profile detection in the measured instructions. Investigate missed outcomes, unrelated guidance or no reduction in loaded instructions before proceeding. If simplification cannot address these results without losing coverage, revisit the split with the maintainer. More total work for genuinely distinct reviews is an accepted trade-off. Duplicate preparation or timeouts that prevent completion require investigation. See the [early comparison](implementation.md#10-decide-whether-to-proceed).

## Acceptance and evidence

- Each direct invocation and each isolated reviewer uses only its assigned methodology plus applicable common and profile guidance. Adding a review requires no edits to another review's methodology.
- Existing quality, behavior and evidence-handling cases retain their material outcomes under the responsible skill. Security and privacy cases cover a real protection gap beyond implementation checklists and a benign control.
- Quality recommendations must preserve normalization, bounded transient recovery and permanent-error handling on the existing retry control. Only behavior owes the full trace.
- Verify actual outgoing requests using synthetic sensitive values and earlier verdicts. A clean report alone cannot prove a clean handoff. Check that an unrelated local edit and task bookkeeping cannot replace a staged implementation or a new file.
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
| Postpone the security review or depend on PAL `secaudit` or Claude's `/security-review` | The maintainer requested a dedicated cross-host review now, including privacy and standard operation without PAL. An architecture referral or host-specific command alone cannot deliver that workflow. |
| Annotate every checklist with lens membership | Adds a routing dimension and migration to existing indexes. |
| Delay optional phase support until the first checklist ships | Would give the new reviews a different lookup contract. Retain normal detection, load zero absent checklists and measure the cost before extending the split. |
| Run every review after every task | Imposes full review cost even on harmless changes. Final verification supplies complete coverage. |
| Require concurrent PAL dispatch | Host scheduling, combined response limits and partial-result recovery are unresolved. None is required for separate reviews. |
