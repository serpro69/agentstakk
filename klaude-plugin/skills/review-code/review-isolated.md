### Workflow

**Mandatory ordering — methodology before evidence.** Follow this workflow strictly in sequence. Load basic instructions and every resolved profile checklist before investigating source, searching knowledge, forming findings or preparing evidence. The sole early-content exception is bounded routing for declared detection/conditional-load predicates: approximately 16 KiB per candidate file, predicate/path logged, conservative loading when undecidable. Routing permits no behavioral analysis, full-diff investigation, edits or tests.

```
Isolated Code Review Progress:
- [ ] Step 1: Load basic instructions
- [ ] Step 2: Resolve scope from filenames/metadata only
- [ ] Step 3: Detect profiles and route all checklists
- [ ] Step 4: Read every checklist and confirm the loading gate
- [ ] Step 5: Investigate and prepare equivalent evidence for every reviewer
- [ ] Step 6: Discover the external backend once, spawn reviewers and resolve evidence requests
- [ ] Step 7: Verify consequential findings and annotate reviewer results
- [ ] Step 8: Index systemic findings
- [ ] Step 9: Present findings, coverage and qualified verdict; confirm next steps
- [ ] Step 10: Verify outputs and clean up temporary evidence
```

## Step 1: Load Basic Instructions

Read [SKILL.md](SKILL.md), this workflow, [shared-capy-knowledge-protocol.md](shared-capy-knowledge-protocol.md), [shared-profile-detection.md](shared-profile-detection.md), [shared-review-scope-protocol.md](shared-review-scope-protocol.md), [shared-change-context.md](shared-change-context.md), [functional-review.md](functional-review.md), [shared-review-evidence.md](shared-review-evidence.md) (path exclusions, independence and handoff checks), [shared-pal-codereview-invocation.md](shared-pal-codereview-invocation.md) (API transport), and [shared-external-review-invocation.md](shared-external-review-invocation.md) (one-time backend discovery, clink roster and reviewer bookkeeping). Already loaded, unchanged instructions need not be read twice. The common method applies even without profiles or specification documents.

## Step 2: Resolve Scope from Filenames/Metadata

Use caller-selected paths and revision metadata first, retaining original names and before/after selectors. For a direct request honor explicit files or a range. Only without an explicit selection use status and filenames to choose unstaged changes, falling back to staged changes. If both are empty, report that and request a range. Keep the selection throughout preparation without silently combining scopes.

Check old and new names under the evidence protocol before diff statistics, routing reads or any content access. Record exclusions safely and carry only the permitted selection forward. Use the selected revision for filename adjacency and bounded predicates, including the pre-change version for deletions. Defer full diffs and feature-document reads until investigation.

## Step 3: Detect Profiles and Route All Checklists

Run the shared detection procedure on scoped filenames. Read each entry in its **Known profiles** list and record the returned rule paths; do not discover names by listing directories or infer unread rules from profile names. An obvious extension match does not end enumeration. Resolve the plugin root from the loaded skill location (parent of `skills/`); construct absolute instruction paths rather than forwarding unresolved root tokens.

For each active profile, read `profiles/<profile>/review-code/index.md` when the phase exists. If the installed profile directory has no `review-code` entry, including links, record the active match with zero checklists in the checkpoint and continue routing the others. Stop if absence is uncertain, a link dangles, the phase is unreadable or a present phase lacks a valid index.

Select always-load, matching conditional and conservatively selected entries. Evaluate metadata predicates first; use only the bounded routing exception for content predicates. Do not defer conditionals until investigation.

Batch the Known-profile reads together when supported, then reconcile expected versus returned rule paths before resolving profiles. An unread rule keeps routing incomplete; do not substitute a remembered extension rule for its returned contents.

The size bound alone does not authorize a read. Before any routing content read, name the unresolved predicate from an already returned detection rule/index and the candidate path it applies to. Extension/filename-only decisions require no source bytes. **Never run a full `git diff` for routing, even for a tiny diff:** inspect only a bounded candidate-file view needed by that declared predicate. With no unresolved content predicate, proceed directly to checklist loading.

Collect `(profile, checklist, triggered_by)` records with absolute checklist paths and conservative-load notes.

## Step 4: Read Every Checklist and Confirm Loading

Read every selected file: an index or requested path is not returned instruction content. Do not batch these reads with investigation. Emit a compact loading checkpoint naming completed common-instruction reads and loaded checklists (or no active profiles). A failed or omitted instruction read keeps the gate closed; surface unreadable paths. Explicitly reconcile every resolved path with returned contents before proceeding. Loading the common files alone does not satisfy this gate. Do not read the diff, source or specifications in the same call as detection, index or checklist reads.

## Step 5: Investigate and Prepare Evidence

This is the single entry point for subject-matter investigation. Locate and read available component README/contract documentation and relevant design/task contracts first; establish explicit intent and preserved invariants, labeling inference when no contract exists. Then read the full permitted diff and changed files at the reviewed candidate, accounting for deletions. For staged review use index blobs; for a commit range use the selected candidate revision. Materialize those candidate sources outside the worktree when its current files differ; never pass unrelated worktree bytes as reviewed source. Large diffs (>500 lines) may be batched by module; report any context limit.

Keep the original diff local. Prepare a checked patch outside the reviewed worktree using the same permitted selector, including deletions. Keep evidence through follow-ups.

### Context and affected paths

- Build the Task Scope block from those contracts with the shared scope protocol, including the invoking implementation task even if still in progress. Without a related feature, use its no-task-scope variant.
- Establish or refresh the shared change context: intent/authority, task boundary, preserved behavior, delivery constraints, review base/candidate, separate compatibility baselines, scenarios and attributed verification results. Without a spec, infer provisional purpose from the request, diff, callers and tests; label it. Functional reasoning remains required.
- Trace affected behavior using the common method, including unchanged consumers and required compatibility combinations. Select source by the contract question it answers, not directory proximity. Search `kk:review-findings` and, for active programming-language profiles, `kk:lang-idioms`.
- Include concrete rejected-approach facts if useful, with their source; omit implementation-session narrative. Author explanations and test claims remain attributed evidence that reviewers may challenge.
- If exploration adds a target with another profile or conditional, pause its analysis and return to routing/loading before proceeding.

### Historical source and evidence manifest

When a comparison depends on source absent from candidate files or diff hunks, obtain the actual local Git blob or bounded excerpt. Materialize it in a read-only evidence bundle outside the reviewed worktree. For each item record repository identity, full revision, original path, blob/content hash, original line span and omitted/redacted extent. Distinguish source-level tag comparisons from verified deployment state. A missing source stays explicitly Unknown; a parent summary cannot replace it.

Before declaring a named baseline unavailable, inspect relevant repository documentation for its location and attempt to resolve the stated local ref/tag and source path in Git. If only a symbol/component is named, use a bounded history/tree lookup to locate it. Record the attempted ref/path and result. A separate-repository description or absence from the checkout does not prove absence from local history. Review-base mocks establish test assumptions, not the named provider's implementation; do not substitute them for available historical source.

Apply [review evidence](shared-review-evidence.md) to the following roles. Keep the source record private. Build the allowed manifest with checked absolute paths and safe source mappings for each reviewer.

1. **Instructions:** shared change context, common functional method, scope/knowledge protocols and all resolved profile checklists. These are criteria, not review targets.
2. **Review evidence:** selected diff, changed candidate source (mark deletions), unchanged entry points, dependencies, consumers, state contracts and relevant delivery configuration. Ten surrounding files is an initial selection budget only. Follow identified contract questions through focused additions or name the uncovered boundary; do not scan the whole repository.
3. **Historical evidence:** actual source files plus provenance manifest, distinct from candidate source.
4. **Intent/context:** applicable specification files, Task Scope and factual change-context record. The record may be inlined into every reviewer's prompt or placed in a readable file provided to every reviewer; a filename alone is insufficient evidence of receipt.

Use these same material facts and source artifacts for every reviewer. The external backend is not chosen here; Step 6 discovers it once.

Compare original instruction paths with the loading ledger, then verify their exact contents at the mapped paths. Every resolved checklist (including always-load templates), common method, shared context, scope and knowledge protocol must appear in every reviewer's instruction set. Do not drop an always-load file as irrelevant or rebuild a smaller list from memory. Reconcile missing paths now; carry this checked manifest unchanged into the agent payload, PAL's expert continuation or each clink reviewer's first request, adding focused evidence only when needed.

The required criteria set has **four common files plus every resolved profile file**: `functional-review.md`, `shared-change-context.md`, `shared-review-scope-protocol.md`, `shared-capy-knowledge-protocol.md`, and the resolved checklist paths. Verify both count and exact path sets through the checked mapping. Only the parent searches knowledge. The knowledge protocol grants reviewers no search access. Keep criteria and source paths in the prepared manifest so submission does not depend on reconstructing either list from memory.

## Step 6: Discover the Backend, Spawn Reviewers and Resolve Evidence Requests

### External backend discovery

Run [shared discovery](shared-external-review-invocation.md#discovery) once. Record the decision and its basis.

Check each actual submission under [review evidence](shared-review-evidence.md), including internal dispatch, both API stages and every continuation or replacement. Withhold unsafe requests and disclose the affected coverage. Launch the independent `code-reviewer` when safe while awaiting any answers. Otherwise launch it alongside the first selected external request when supported. No reviewer receives implementation conversation history or another reviewer's conclusions.

### Reviewer A — code-reviewer

Use the Agent tool with `subagent_type: kk:code-reviewer`, description `Isolated code review`, and this payload. Expand plugin-relative checklist paths to absolute paths before dispatch; the reviewer requires resolved paths rather than environment variables.

```
Review the selected changes using your full workflow. Load instructions before evidence.

## Plugin Root
{checked absolute plugin root or isolated copy containing the intact criteria}

## Instructions
{absolute paths to shared change context, functional method, scope/knowledge protocols}

## Active Profiles and Resolved Checklists
{all active profiles and their detection signals, including profiles with no review-code phase}
{selected (profile, absolute checklist path, triggered_by) records and conservative selections, or an empty list}

## Change Context and Spec Context
{factual record with provenance, assumptions, attributed execution results and spec paths;
or explicitly inferred intent when no spec exists}

{Task Scope block}

## Evidence Manifest
{allowed patch, source and provenance paths, safe source coordinates, selector and candidate identity, omissions, coverage limits and any prior exposure}

## Rejected Approaches
{concrete attributed facts only, or none}

Read only the listed paths. Do not follow other links, open originals or search knowledge or history.
Independently inspect the evidence and challenge inferences. Request specific missing source
by repository, revision, path/symbol and comparison needed. Report provisional findings and
limits in your agent output format; do not claim test execution from source-only access.
```

### Reviewer B — external review (API branch)

When discovery selected API, use the shared PAL protocol's two-step external review with the resolved model. Keep `step` lean: functional/correctness, security, architecture and design-intent framing; the same Task Scope and change-context facts; spec summary (or inferred purpose); categorized absolute file manifest. Identify the common method and profiles as criteria, historical source as baseline evidence and candidate source as the review target. The initial planning call's `relevant_files` contains only the checked patch; the expert continuation must attach the complete source/context/criteria bundle. Pass actual files through `relevant_files`, not pasted contents in `step`.

After the initial response, complete the continuation; do not mistake the planning response for external findings. Filter the response and preserve native severity and actual source-coverage evidence. Supplying paths does not prove the external reviewer read them.

Immediately before the expert call, verify its `relevant_files` matches the complete allowed manifest exactly. The diff-only planning payload is not the expert payload. A nonempty set of missing instruction/evidence paths blocks submission until those paths are added.

### Reviewers B… — external review (clink branch)

When discovery selects clink, follow the [shared request contract](shared-external-review-invocation.md#request-contract) for each roster client, including the working directory and evidence paths. Supply the complete checked manifest from Step 5, including the historical evidence and provenance when applicable.

Build the `prompt` from this template, with facts only:

```
Independent code review of intended behavior, preserved contracts, security, architecture and
code quality under the listed criteria. Read the criteria first, in order, then the evidence. Perform the
review yourself: do not invoke isolated-review skills or sub-agents. Make no edits to project
files and run no tests, builds or commands that write files; read-only inspection commands
are acceptable where you need them to read files. The listed diff and candidate snapshot
paths are the review target: do not run your own `git diff` and do not substitute
working-tree copies for listed candidate files. Read only listed paths. Never follow other
links, reopen originals or search knowledge, Git history or previous reviews. Return findings with file:line, your native
severity, the files you actually read and those you could not read, and any evidence requests.

## Criteria (apply, do not review)
{absolute paths: common method, shared change context, scope/knowledge protocols, resolved checklists}

## Review target
{selected diff path; candidate source paths with revision/index identity, deletions marked}

## Affected behavior
{unchanged entry points, consumers, contracts, delivery configuration}

## Historical evidence
{historical source paths and provenance manifest, or none}

## Intent and context
{spec paths, Task Scope block, factual change-context record}
```

Record configured and observed model identity separately from the response. Filter returned material before use and preserve native severity.

### Outcome records and receipt

Before annotation, record each external reviewer's outcome class (requested, attempted, executed, adequately evidenced) and observed source receipt under the shared protocol's reviewer record. For the API path inspect PAL's returned file-context/embedding metadata; for clink inspect returned tool-use/read results and denied-action metadata. Zero or unspecified coverage without other observable receipt evidence stays unverified. Final findings, the parent's `files_checked` list and correct-looking citations cannot establish receipt. Carry that limitation into the report before deciding whether any finding is corroborated.

### Additional evidence and continuation

For any reviewer's evidence request, retain its origin and requested repository/revision/path or symbol and comparison. Obtain permitted local source using the historical-bundle rules. Reapply the evidence protocol to every addition and resumed or replacement payload, including the reviewer’s own provisional findings. Resume the requesting code-reviewer with the original scope/context, its provisional findings and new source; if resume is unavailable, re-invoke it with that same package. Send equivalent relevant additions to each external reviewer through its own continuation (API `continuation_id`, or that clink reviewer's `continuation_id` with `allow_edits: false`), and to every other reviewer whose assessment depends on them. Include new guidance first if an addition activates a profile/conditional.

Before final reporting, reconcile every request with either supplied source or an actual failed/bounded lookup. Do not merely defer a locally answerable request because an earlier handoff assumed the source was unavailable. A request essential to acceptance that remains unanswered keeps its conclusion Unknown under the common verdict mapping.

Do not pass one reviewer's findings to another as evidence. Track what was supplied and which questions remain unanswered. Stop collecting once the identified comparison is settled or bounded investigation reaches an unavailable boundary. Unavailable source remains Unknown with a specific next action; do not expand reviewer permissions or seek production/network access automatically.

### Failure and coverage limits

- If discovery is unresolved, or an external backend/call fails, retain useful available findings and proceed with the remaining reviewers; disclose the failure. An API failure never triggers clink; a failed clink client is not retried or replaced.
- If one clink client fails while others succeed, keep every attempted request in the record with its own outcome and attribution.
- If the code-reviewer fails, retain usable external findings and suggest standard review as a supplement.
- If every reviewer fails, stop isolated review and suggest standard review. Do not imply a completed review or run standard review silently.
- Attempt best-effort parsing of malformed output; wholly unusable output is a failure.
- A successful response with zero or unverified source coverage cannot establish corroboration or broad approval. An adequately sourced clean result is not a failure merely because it found no defect.

## Step 7: Verify Consequential Findings and Annotate Reviewer Results

First group duplicate claims by logical issue and keep each reviewer's attribution and native severity. Before indexing, recommending fixes or deciding the verdict, the parent must verify each issue reported as P0/P1 or equivalent, plus any other issue it would use to recommend a fix or affect the verdict.

Rate demonstrated impact. P0 is critical security, integrity or availability impact requiring immediate mitigation. P1 covers high-impact logic, design or performance defects to fix before merge. P2 covers medium-impact concerns to fix or track. P3 covers minor optional improvements.

- Re-read the cited source at the selected candidate and trace the claimed behavior and impact through the relevant contract, caller or baseline. Use the prepared snapshots whenever Step 5 created them. Include a brief **Parent check** annotation for each checked issue, stating whether the evidence supports the claim, contradicts it or leaves it unresolved. Cite the decisive source or name the specific gap.
- Preserve the original attributed findings and disagreements. If the evidence contradicts a claim, explain the contradiction. If the check is inconclusive, name the missing evidence and apply the common verdict mapping for material Unknowns. Only supported claims can justify a fix, a defect-based verdict or indexing as an established defect. One source-supported finding can justify a blocker on its own.
- Exclude affected support from reviewers exposed to earlier conclusions, even if discovered later. Mark a finding **corroborated** only when at least two independent reviewers support it with relevant observable evidence and any required parent check supports the claim. Name their actual providers and mark assumed ones under the shared protocol's independence rule. Two external reviewers may corroborate an issue the code-reviewer missed. A reviewer with unverified receipt or a denied criteria read, or a same-provider duplicate, cannot corroborate. Show differing severities side by side in the reviewers' native formats.
- Use **Author context** for implementation rationale. Retain unchecked claims as attributed reviewer observations: label them unchecked, count them next to the overall assessment, and keep them out of the verdict and fix recommendations.
- Label new parent observations **author-sourced**, distinct from independent findings.
- Use the reviewer's own continuation to clarify ambiguous external findings if needed. Preserve disagreements and provisional findings while awaiting source.

## Step 8: Index Findings

Filter all returned material, report text and index inputs under the evidence protocol. Keep omissions and unresolved comparisons visible. Index source-supported systemic P0/P1 patterns as `kk:review-findings` on first encounter, from any attributed source, under the shared knowledge protocol. Do not index one-off mistakes. When none qualify, explicitly state “No findings to index.”

## Step 9: Present Report and Confirm Next Steps

Apply the common method's verdict mapping; keep code correctness, increment compatibility and release/activation readiness distinct. A hard acceptance/delivery violation cannot receive approval. Material Unknown evidence receives COMMENT absent a demonstrated blocker; an unrelated operational unknown need not downgrade a supported, explicitly scoped code verdict.

```markdown
## Review Summary (Isolated Mode)

**Reviewers**: code-reviewer ([actual model]), external backend [API / clink / unresolved / none] and reason —
  per external reviewer: client/provider, configured vs observed model, outcome class, receipt
**Roster**: eligible providers attempted and exclusions (authoring provider, duplicates, unknown identity), each with its provider source (declared / assumed from shipped manifest / observed) and any retired client; failures
**Files reviewed**: actual inspected coverage per reviewer, distinct from files supplied
**Overall assessment**: APPROVE / REQUEST_CHANGES / COMMENT, with scope and the number of reviewer claims left unchecked
**Intent and scope**: requirement source, task/request, diff selector and candidate state
**Baselines**: review base/candidate; separate named compatibility baseline

### Behavior and Compatibility
Inspected paths/scenarios, Supported / Blocked / Unknown / Not applicable conclusions,
source references and limits. Attribute author results and inherited issues.

### Corroborated Findings
- **[file:line]** Title ⟨corroborated: {supporting reviewers with providers, marking assumed ones}⟩
  - Profile: {profile} · Checklist: {checklist} · Triggered by: {signal}
  - code-reviewer: [P0–P3, confidence/reasoning, trigger/path, expected/actual, consequence, correction]
  - {external reviewer, client/provider}: [native finding]
  - Parent check: [decisive evidence or gap, when checked]
  - Author context: [optional]

### Code Reviewer Findings
{same evidence fields, code-reviewer attribution and Parent check when checked}

### External Review Findings
{one subsection per external reviewer: native output with attribution, receipt/coverage limits,
Parent check when checked and optional author context}

### Author-Sourced Findings
{explicit author-sourced label; generic profile labels when appropriate}

### Outstanding Evidence and Prerequisites
{missing evidence, release/migration/activation conditions, owner, next action and durable
tracking location when deferred; separate them from demonstrated code defects}
```

Omit empty finding sections, but always report behavior/compatibility coverage and limits, even with defects, and always report the backend decision, roster and per-reviewer outcomes, even with no findings. Preserve useful findings during external failure or undercoverage without claiming corroboration or release safety from that external response.

When neither actionable findings nor outstanding evidence/prerequisites required
by the reviewed task remain,
finish with the scoped verdict and coverage; state that no changes are recommended.
Do not append a remediation menu or offer hypothetical future work. Otherwise,
offer only supported actions. For review-only work, obtain authorization before
editing; when the invoking implementation request already authorizes fixes,
follow that scope without asking again, except that a correction removing
design-requested behavior changes an accepted requirement and needs user
authorization. Unverified hard requirements still follow
the common method's conditional verdict rules.

## Step 10: Verify Outputs

- [ ] Findings, required parent-check evidence or gaps, actual scope/baselines, behavior/compatibility and evidence limits presented
- [ ] Backend decision, roster and every reviewer's outcome and coverage disclosed; additional evidence supplied or gaps named
- [ ] Systemic findings indexed, or “No findings to index” noted
- [ ] Required next steps agreed/authorized, or clean review closed without new work

Retain evidence needed for unresolved requests or a durable deferred review record. Once follow-ups and any required retention are complete, remove only temporary files/bundles created for this review.
