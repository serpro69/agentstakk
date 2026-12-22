# Skills

The kk plugin ships 18 skills. Use `/kk:` in Claude Code and `$kk:` in Codex.

## The Pipeline

1. **Plan.** Start with `/kk:brainstorm` for an optional conversation or go straight to `/kk:design` for a written design, implementation plan and task list.
2. **Review the plan.** Run `/kk:review-design` to check completeness and technical soundness.
3. **Implement.** `/kk:implement` runs tests and selects reviews for each task. At [final verification](#how-implementation-selects-reviews) it checks the complete feature.

You can also [review a change directly](#choose-a-review) without a feature plan.

## Skill Reference

| Skill | What it does |
|-------|-------------|
| **/kk:brainstorm** | Interviews anyone exploring a technical idea or decision, adapting depth to the next decision. Asks one question at a time and closes with decisions, rationale, and open assumptions in chat; creates no files. |
| **/kk:design** | Turns an idea into design docs, an implementation plan, and a task list in `docs/feat/wip/`. Asks refinement questions, then documents everything a developer needs to start coding. |
| **/kk:implement** | Executes a feature plan or standalone fix after establishing intended behavior, affected callers and delivery constraints. Refreshes evidence for independent review and distinguishes code completion from external release prerequisites. |
| **/kk:test** | Reuses or adds meaningful coverage, runs relevant checks and required repository/release suites, and reports actual results and limits. Chooses testing techniques to suit the requirement. |
| **/kk:document**  | Updates project documentation and records ADRs for non-obvious decisions made during implementation.                                                                     |
| **/kk:review-code** | Checks implementation quality, including SOLID, maintainability, architecture, reliability and security checklists. |
| **/kk:review-behavior** | Traces outcomes through unchanged callers, retries and recovery. Assesses compatibility and release readiness. |
| **/kk:review-security** | Follows actors and data across trust boundaries to assess authorization, tenant isolation and privacy. |
| **/kk:review-design** | Pre-implementation review gate. Evaluates design docs for completeness, internal consistency, and technical soundness before code is written. Standard and isolated modes. |
| **/kk:review-spec** | Compares implemented code against design/implementation docs. Finds spec deviations, missing implementations, and outdated docs — in both directions. |
| **/kk:model** | Produces or updates a domain-reference kit — a durable glossary + divergences/traps page pair per bounded context, with concept-to-code bindings. Its primary output is a decision queue of precise, role-tagged questions only a human can close. Runs upstream of `/kk:design` as the first producer of the architecture flow. |
| **/kk:review-architecture** | Reviews a written architecture artifact (ADR, architecture doc, a design doc's architecture section, or a domain-reference kit — glossary + traps pages reviewed as one composite artifact) against the system it describes. Claim-driven: extracts an inspectable claim-set, verifies mechanism existence/topology across seven dimensions, and grades decision soundness, reversibility, and provenance (self-certification of reverse-engineered claims). Security architecture is delegated to PAL `secaudit`. |
| **/kk:dependency-handling** | Fires before calling a library/SDK/API or adding a dependency. Forces a capy/context7 lookup instead of guessing signatures or behavior. |
| **/kk:diff-skill** | Compares two versions of a skill's markdown instructions to detect degradations and complexity increases. Asymmetric — only regressions count. |
| **/kk:merge-docs** | Merges two competing design docs for the same feature into one unified document, resolving conflicts and preserving the best of both. |
| **/kk:clarify-docs** | Improves selected documentation, PR drafts and issue descriptions after understanding requirements and source. Produces local edits, preserves meaning and respects the intended audience's access. |
| **/kk:handoff** | Publishes task context and a starter prompt to a temporary private GitHub repository, or a secret gist on explicit request. The receiving agent deletes it after reading. |
| **/kk:chain-of-verification** | Makes Claude fact-check its own answers. Standard mode (prompt-based) or isolated mode (independent sub-agents). For high-stakes accuracy. |

## Commands

These Claude Code commands select a workflow mode or run a utility.

| Command | Invocation | Description |
|---------|-----------|-------------|
| Quality review (isolated) | `/kk:review-code:isolated` | Check implementation quality with independent reviewers |
| Behavior review (isolated) | `/kk:review-behavior:isolated` | Trace outcomes and compatibility with independent reviewers |
| Security review (isolated) | `/kk:review-security:isolated` | Check security and privacy with independent reviewers |
| CoVe (standard) | `/kk:chain-of-verification:default [question]` | Chain-of-Verification with prompt-based isolation |
| CoVe (isolated) | `/kk:chain-of-verification:isolated [--explore] [--haiku] [question]` | CoVe with true sub-agent isolation |
| Spec Review | `/kk:review-spec:default [feature]` | Verify code matches design/implementation docs |
| Spec Review (isolated) | `/kk:review-spec:isolated [feature]` | Spec conformance review with independent sub-agent |
| Template Sync | `/kk:template:sync [--version vX.Y.Z] [--dry-run]` | Sync a legacy template repository to the last full template. To retire the files, use [`kk migrate`](template-sync.md). |
| Task Master migration | `/kk:migrate-from-taskmaster:migrate` | Move a project’s Task Master tasks into Markdown task files. |

<a id="functional-review-and-implementation"></a>

## Choose a review

**Migrating from the combined review?** A direct `/kk:review-code` call now
covers quality. If your prompt or automation relied on it for functional
or compatibility checks, add a separate `/kk:review-behavior` call with the
same files or revisions. For a dedicated security and privacy assessment,
run `/kk:review-security`. This applies in both standard and isolated modes.

For example, suppose a change lets customers retry an export.

| Question | Claude Code | Codex |
| --- | --- | --- |
| Does the retry loop handle errors clearly? | `/kk:review-code` | `$kk:review-code` |
| Can a retry duplicate the export or return stale data? | `/kk:review-behavior` | `$kk:review-behavior` |
| Can a retry expose another tenant’s data or copy private fields into logs? | `/kk:review-security` | `$kk:review-security` |

Each invocation has a separate report and verdict. Quality still checks
security and reliability patterns. Even a clean quality report identifies
the dedicated reviews outside its scope. An unqualified request such as
“review my changes” leaves the choice to the host agent.

Supply a file or range to choose the change. Without a selection, the three
skills look for tracked unstaged changes first, then staged changes. They
ask for a range if both are empty. Name untracked files explicitly.

### Reading a behavior review

`/kk:review-behavior` traces the change through relevant unchanged callers
and checks success, boundary and failure scenarios. Without a written spec,
the reviewer uses repository contracts and labels inferred intent.

For example, consider an export that now retries after a timeout. An older
worker may have saved the file before the timeout. A behavior review checks
whether the next attempt returns the existing file or creates a duplicate.
It can compare the change with a released worker even if the deployed version
is unknown.

Compatibility can be **Supported**, **Blocked**, **Unknown** or **Not applicable**
for the named baseline and scenarios. Local tests and released source can
support a code verdict while deployment readiness remains unknown.

### How implementation selects reviews

Name a feature task or request a standalone fix such as
`/kk:implement Fix the empty-note update while preserving omitted settings`.
After `/kk:test`, the caller runs applicable reviews in order, isolated by
default. It also runs any review you request or whose relevance is uncertain.

1. **Quality** for implementation code, executable instructions or runtime configuration.
2. **Behavior** when outcomes, state, compatibility or operations could change.
3. **Security and privacy** when access, trust, data handling, dependencies or privileges could change.

A spelling fix in ordinary prose can skip all three. An edit to a Markdown
skill can change what the agent does. Each selected review receives the same
change, including relevant commits, staged edits and untracked files. Missing
required coverage or an unmet hard requirement keeps the task open.

**Final verification** covers the whole feature from its recorded starting
commit through pending work. It runs `/kk:test`, `/kk:document`, then
`/kk:review-code`, `/kk:review-behavior`, `/kk:review-security` and
`/kk:review-spec` separately, even when individual tasks skipped reviews.
Spec review checks implementation across tasks while the verification
checklist stays open. A request for one ordinary task stops after that task.

**After review**, the implementer normally verifies fixes directly with
inspection and focused checks. A serious finding can have a simple fix.
The original verdict stays on record alongside the evidence that resolves it.
This applies to individual tasks and final verification, including on resume.

The implementer completes missing or newly applicable reviews and honors
explicit requests to review again. Otherwise, a repeat needs a material change
in approach, a consequential risk outside prior coverage or a material question
that direct checks cannot settle. Only the affected review types run again.
Each still receives the full task or feature context.

Testing focuses on agreed outcomes and consequential risks. Required checks
need actual execution. If a command is blocked, try an authorized direct
check or report the specific gap. Optional advice and minor differences in
report wording alone do not make a check fail. External activation work can
remain separate when the delivery contract permits it.

## Isolated reviews and external models

Standard change and design reviews run in session without PAL or delegation.
In isolated mode the host requests the corresponding `code-reviewer`,
`behavior-reviewer`, `security-reviewer` or `design-reviewer` and, when
available, external reviewers through [PAL](mcp-servers.md#pal).
[Plugin-only Codex](../getting-started/plugin-only.md#codex) lacks the named
agents. The report identifies missing coverage.

| Review | Claude Code skill notation | Codex skill notation |
| --- | --- | --- |
| Quality | `/kk:review-code --isolated HEAD~3..HEAD` | `$kk:review-code --isolated HEAD~3..HEAD` |
| Behavior | `/kk:review-behavior --isolated HEAD~3..HEAD` | `$kk:review-behavior --isolated HEAD~3..HEAD` |
| Security and privacy | `/kk:review-security --isolated HEAD~3..HEAD` | `$kk:review-security --isolated HEAD~3..HEAD` |
| Only the task list for `invoices` | `/kk:review-design:isolated invoices tasks` | `$kk:review-design:isolated invoices tasks` |

Only the three change reviews take `--isolated`. Claude Code also accepts the
[command shortcuts](#commands) with the same scope. For example,
`/kk:review-behavior:isolated HEAD~3..HEAD` selects the same three commits.
For design review, invoke `/kk:review-design` or `$kk:review-design` and ask
for isolated mode. The `:isolated` suffix in the design example names that mode.
There is no separate design command. Omit the scope to review all three
documents, or select `design`, `implementation` or `tasks`.

For isolated spec review, use `/kk:review-spec:isolated invoices` in Claude
Code or ask `$kk:review-spec invoices` for isolated mode in Codex. It uses
the internal `spec-reviewer` alone. The PAL rules below apply only to
isolated change and design reviews.

### Choosing an external reviewer

**Clink is the default when both backends qualify.** Clink asks one CLI per
eligible provider, one at a time. This gives you more perspectives when several
providers qualify, but the wait adds up and some clients provide no evidence
of which files they read. If you want one external review, say “Use the PAL
API for this review.” PAL’s two-step `codereview` can be faster and may give
clearer evidence of which files reached the model.

Each isolated review checks PAL’s tools and calls `listmodels` once. If PAL
offers `clink`, the skill needs its `cli_clients` metadata even when an API
model is available. A verified empty roster still allows an eligible API review.
If you request the API and it qualifies, the skill uses it and skips the CLI
roster.

| Available options | External review |
| --- | --- |
| Both | Your explicit choice wins. Otherwise the skill uses clink and does not ask. |
| Clink only | All eligible providers get one attempt each. |
| API only | One API review, with a planning step and an expert response. |
| Neither | The internal reviewer proceeds and the report discloses the lack of external coverage. |
| Discovery failed or required information is missing | The skill reports unresolved discovery and continues internally without an external request. |

The only question the skill may ask concerns the clink roster, described
below. The internal reviewer can proceed while it is pending, and external
review waits for your reply. The report explains the choice and any unavailable
preference. The backend stays fixed through follow-ups. A failure, including a
failed API continuation, triggers no automatic retry or switch. If a CLI fails,
the remaining eligible clients still get their turn.

**How long your choice lasts.** When `/kk:implement` passes your explicit
preference to a later task or correction in the same workflow, the review
reuses it unless you override it. Restate your choice if the caller lacks
that context. Automatic choices set no preference, even when only one option
qualifies. Each review checks availability again and starts fresh reviewer
conversations. A standalone review starts without a saved choice.

### Who reviews the change

Clink considers configured clients whose executables PAL found at startup.
It excludes the provider that authored the code or documents. For example,
with all three shipped clients available, a Claude-authored change goes to
`codex` and `agy`. The `gemini` client is retired.

You can declare a provider in the request, in `CLAUDE.md` or `AGENTS.md`, or
in client configuration you identify. A declaration takes priority. For shipped
clients the skill otherwise uses an observed model vendor or labels the default
as assumed (`claude` → Anthropic, `codex` → OpenAI, `agy` → Google). When it
uses clink, the skill asks about unresolved authorship, custom clients and
duplicate providers together before dispatch.
It excludes and reports any clients still unresolved.

The skill selects the most capable eligible reasoning model for API review.
Each CLI or its PAL client manifest sets the model for clink. The skill sets
`allow_edits=false` on clink requests and forbids edits in the prompt. Clients
can retain their native permissions. The skill reports denied reads as lost coverage. See
[PAL setup and minimum version](mcp-servers.md#pal) for client access to the
plugin and temporary review files.

### What reviewers receive

For an isolated change review, the parent prepares the selected diff, task
scope, review criteria and relevant current or historical source. It checks
prompts and file contents before each handoff, including follow-ups.
It removes sensitive values and earlier review conclusions from
context, keeps source references where safe and reports withheld evidence.

Internal, clink and API reviewers start fresh and receive instructions to
read only the listed inputs. A readable checkout does not require a sandbox
or extra approval. If a reviewer sees an earlier judgment, the report
identifies the exposure and excludes affected claims from independent
corroboration. The parent withholds requests that would disclose private
data or violate a required access restriction.

### Reading the report

A completed call can still have **unverified receipt**. The report distinguishes
requested, attempted, executed and adequately evidenced reviews. External
reviewers need observable evidence that they received both the review criteria
and the selected source or documents. Look for CLI read traces or API file
context. A list of files in the reviewer’s answer alone proves neither.
Findings without verified receipt keep their attribution and cannot corroborate
another reviewer’s findings.

For example, a Claude-authored change excludes `claude` from the default
roster. In plugin tests neither `codex` nor `agy` returned a read trace.
Even when both agreed, neither could corroborate the other’s finding.

A **corroborated** finding needs evidence from at least two independent
reviewers. In each change review, any required **Parent check** must also support
the finding. The internal reviewer must tie its finding to the source.
The report labels assumed provider identities. A reviewer exposed to an earlier
judgment cannot corroborate the affected claim.

For all three change reviews the main agent checks every P0/P1 finding and
any finding used for a fix, verdict or knowledge entry against the selected
source. It retains contradicted claims with attribution and counts unchecked
claims separately. Neither can drive a fix
or verdict. One verified issue can block approval on its own.

If every reviewer fails, the report says the review is incomplete and suggests
standard mode. Switching modes requires a separate request.

## Utility Skills

### Explore a technical idea

Use `/kk:brainstorm Help me think through whether a local cache is worth adding to our developer tool` to explore alternatives, challenge assumptions, and decide whether to pursue, discard, narrow, or investigate an idea. The audience includes developers, architects, and anyone considering technical products, infrastructure, tools, operations, or engineering workflows.

The interview asks one question at a time and adapts its depth to your next decision. It reads relevant project files or web sources when evidence could change the advice, so a repository is optional. When a premise changes, it revisits affected decisions while preserving unrelated ones. Missing evidence stays explicit.

The result is a chat recap of settled decisions and their rationale, open assumptions, details that can wait, and the next decision or investigation. If you stop early, it recaps the partial discussion without claiming the idea is validated. The skill creates no files or saved interview state and performs no knowledge-store or session-vault searches, indexing, or implementation.

When written planning would help, the skill may suggest `/kk:design`. You choose whether to invoke it; the recap supplies context for its existing confirmations. Brainstorming does not invoke another workflow automatically and is not required before design. For a durable domain glossary and traps pages, use `/kk:model`; for a build or fix, use `/kk:implement`. Nontechnical brainstorming is outside this skill's scope.

### Continue in a fresh session

Invoke `/kk:handoff` in Claude Code or `$kk:handoff` in Codex when you want to
restart a conversation or move to another provider or machine. **Invocation
requests publication to GitHub**, using an already installed and authenticated
`gh` CLI. Both hosts disable implicit selection: an ordinary summary or request
to refresh review context does not invoke this skill.

By default the agent creates a **private repository** under the authenticated
account, named `kk-handoff-<project_name>-YYYY-MM-DD-XXXXXXXX` with the UTC date
and eight random alphanumeric characters. For example,
`kk-handoff-parcel-client-2026-12-18-aB34cd78`. To use a **secret gist**,
explicitly ask for one, e.g. `/kk:handoff Use a gist for this one.`
Anyone with the gist link can read it.

The agent uploads only `handoff.md` (intent, decisions, progress, evidence limits
and next action) and `prompt.md` (the starter prompt with the actual URL).
It checks outgoing content for credentials and unrelated private information,
but can miss sensitive details. Uncommitted changes, credentials and your Capy
database stay on the source machine.

Paste the returned prompt into the destination session. The receiving agent
reads the full handoff, deletes that temporary repository or gist, then reconciles
the current project state and continues. The destination needs read and delete
access. [GitHub CLI repository deletion](https://cli.github.com/manual/gh_repo_delete)
requires `delete_repo` authorization. The agent checks the repository ID, name
and private visibility before deleting. An incomplete read leaves the handoff
in place. If cleanup fails, the agent reports the URL and reason and continues
with the context it read. **Unused handoffs do not expire automatically.**

`handoff.md` identifies the authoring host and its full session ID when available.
If the destination has access to a Capy vault containing that session, the
receiving agent can pass the ID as `session` to `capy_vault_brief` for the opening
request and latest indexed exchange, or use `capy vault show <id>` to review
the transcript for earlier decisions. A missing ID or archive does not block
continuation.

The ID alone does not confirm archival. Other Capy references require prior
evidence of indexing or archival. The handoff never initiates indexing,
fetch-and-index or archival, directly or through another tool, skill, agent
or the starter prompt.

Both destinations use a temporary directory named
`/tmp/kk-handoff-<project_name>-YYYY-MM-DD-XXXXXXXX`. The private repository
reuses the directory's exact name, including the date and random suffix. After
success, the publisher removes those files where host policy permits and reports
any local cleanup failure separately. Failed or uncertain publication preserves
local recovery files and reports their absolute paths and any known remote URL.
The publisher never retries automatically, inspects the remote after publication,
changes authentication or falls back to another destination.

### Other utilities

**/kk:dependency-handling** is pulled in automatically during implementation whenever you touch an external library, SDK, or API — it routes through capy/context7 instead of guessing.

**/kk:review-spec** verifies code matches design/spec and detects deviations — use during or after implementation.

**/kk:model** produces the domain-reference kit (glossary + traps pages) and a role-tagged decision queue for a bounded context — use before feature design when the domain's concepts, code bindings, or open questions need mapping.

**/kk:review-architecture** reviews an ADR, architecture doc, or domain-reference kit against the codebase it claims to describe — use after an architecture artifact is written, before or during implementation.

**/kk:merge-docs** reconciles competing design docs into one unified document.

**/kk:chain-of-verification** adds self-verification for high-stakes accuracy at any stage.

### Clarify an existing document

Use `/kk:clarify-docs docs/configuration.md for service owners; use src/config/`
to improve an existing guide, or select a design document or implementation plan
for the developer who needs to resume the work. Supply the target paths and any
known audience, purpose, requirements or source references. A directory helps find
the target; it does not authorize rewriting every document inside it.

The skill first understands the requirements and relevant implementation, then edits
the selected document in place. It explains purpose and behavior before reference
detail while preserving requirements, exceptions, decisions, task state and links.
Source disagreements and missing context remain explicit with a next step. No
additional summary file is produced, and a document that already meets the
requirements stays unchanged. Clear prose can still receive a source-backed factual
correction.

This utility improves existing documentation, PR drafts and issue descriptions,
saving results locally. It does not change code or configuration, publish externally, or edit
agent/skill instructions. An explicit `AGENTS.md`, `CLAUDE.md` or `SKILL.md` target receives a suggestion to use
`/kk:implement`, with no edit or invocation of implementation. Generic requests for shorter
chat answers do not activate it.

The final comprehension and fidelity check runs in the editing session. Normal
project review remains the caller's responsibility; the skill does not provide
independent runtime verification or a guarantee of improved human comprehension.

### Optional clarification after drafting

`/kk:design` and `/kk:document` suggest `/kk:clarify-docs` after creating or materially
revising documents, naming the relevant paths. You decide whether to run it. Neither
writing skill loads the clarification procedure or applies a separate editorial
pass automatically. Both remain responsible for clear, accurate drafts and their
required content.

| Entry point | Recommendation and review boundary |
| --- | --- |
| `/kk:design` for a fresh idea | Suggests clarification of all created design, implementation and task documents, including split parts, before recommending `/kk:review-design`. Neither follow-up runs automatically. |
| `/kk:design` resuming WIP | Suggests clarification of only materially refined documents before recommending review and handing off. An unchanged resume does not rewrite documents or suggest clarification. |
| `/kk:document` | Suggests clarification of created or materially revised outputs; no suggestion when there are none. Project-prescribed review remains separate. |
| `/kk:implement` plan mode | Calls `/kk:document` during final verification before the four reviews. Documentation may suggest clarification. Individual tasks do not trigger this call. |
| `/kk:implement` standalone mode | No automatic documentation completion call. Invoke `/kk:document` to update documentation or `/kk:clarify-docs` to edit existing prose explicitly. |

For example, `/kk:design` refining only `implementation.md` suggests clarification
of that path, leaving the linked design outside the suggested edit scope. Clarification
improves the explanation; `/kk:review-design` evaluates the design. If you choose both,
clarify first so the review assesses the final wording. The standalone clarification
skill's fidelity check remains in-session, not independent verification.

### Clarify a PR draft

Use `/kk:clarify-docs pr-draft.md for repository reviewers` to edit a local draft
in place. Supply the PR or base/head context and any relevant requirements. The
skill checks the actual review diff and source before explaining what this increment
delivers, which files deserve attention and what validation supports it. A contract
change is described separately from future runtime integration.
The draft identifies newly added tests and records validation outcomes and limits;
those details belong in the draft, even when the completion message reports them.

Use `/kk:clarify-docs <PR URL>; save to docs/feat/wip/import/pr-draft.md` to obtain
a PR body through read-only tools and produce a local draft. Pasted bodies work
the same way. Without a supplied destination, the skill names a draft under the
clearly established current feature directory; if neither is clear, it asks before
writing. Unrelated existing files are never overwritten. Missing source access
stays explicit and limits what the draft claims. No PR update, comment or message
is sent by this workflow.

Declare the intended audience and any private sources. Explicit restrictions take
precedence even for tracked files. Otherwise, files tracked at the PR head can be
referenced for that repository's review audience, including shared task documents.
External references need evidence that the audience can access them; the editor's
credentials alone are insufficient. Private context may help explain the work,
but removing its citation does not make its facts shareable. The skill uses an
accessible source or an explicitly authorized explanation, or retains a limitation.

Destination drafts, shared reports and gap notes exclude absolute workspace paths
and private source pointers. A completion message visible only to you may use an
absolute link to the selected local output so you can open it. That exception does
not authorize sharing private source paths or facts.

### Clarify an issue description

Use `/kk:clarify-docs` to explain an existing bug report, feature request or other
issue for its intended readers. Select the description and any known audience,
requirements or source references:

- Local draft: `/kk:clarify-docs issue-draft.md; preserve the reported reproduction details`.
- Issue URL: `/kk:clarify-docs <GitHub or Linear issue URL>; save to docs/feat/wip/import/issue-draft.md`.
- Pasted description: `/kk:clarify-docs the issue description pasted below; save to drafts/import-issue.md`, followed by the body.

The selected local draft is edited in place. Remote and pasted bodies become one
local draft at your destination, or an unused path within a clearly established
feature directory. Without either, the skill inspects available context and asks
where to save before writing. A captured body is input, not permission to overwrite
that file; unrelated existing drafts are protected. GitHub and Linear are examples:
the skill uses available read-only tools or supplied text and requires no particular
tracker integration. It sends no issue updates, comments or messages.

Bug reports retain reproduction steps, commands, environment/version details and
expected versus observed results. Reported behavior stays distinct from verified
behavior, including differences between the reported version and inspected source.
Feature requests preserve accepted intent, proposals, existing acceptance criteria
and open decisions. Future implementation and a PR diff are not prerequisites.
Missing decisions or criteria remain unknown with a next step and a known or
explicitly unknown owner where relevant. The skill neither invents criteria nor
executes reproduction commands. Tracker titles and types are read-only context;
supplied titles stay unchanged, with no replacement-title suggestions.

If the body is inaccessible, the skill requests its text or an accessible source
without writing a purported revision. If only supporting evidence is unavailable,
it can still clarify the supplied body while preserving verification limits.
Conflicting requirements and source remain explicit with a next action.

For a GitHub issue in repository R, the default readers are R's issue audience
unless you specify another audience. Files tracked in R at the inspected revision
are presumed accessible to those readers, including in a private repository;
the default branch supplies the revision when none is established. This does not
verify behavior in an older reported version. Explicit restrictions override that
presumption, even for tracked files. Another audience, repository or tracker needs
evidence of sharing; a Linear link or the editor's credentials alone does not prove
access. Restricted facts and pointers stay out of both the draft and shared report,
including uncited paraphrases. The caller-only output-link exception described
above applies only to the selected local draft.

Requests to implement, fix or work on an issue use `/kk:implement`; an issue URL
alone does not request description editing. Clarification remains a separate,
optional action after drafting, with the same in-session fidelity check and normal
project review described above.
