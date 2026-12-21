# Isolated spec review

## Workflow

**Mandatory order — instructions before evidence.** Follow the steps in order. Load all instructions and selected checklists before investigation. Only metadata and bounded routing under Step 1 may precede the loading checkpoint. Delegate to one independent spec reviewer, annotate its findings, present the report, index confirmed deviations and verify outputs. No PAL review.

## Step 1: Prepare Artifacts

### Load instructions and route from metadata

Read the skill entry, this procedure and all four protocols in full.

- [Evidence and independence](shared-review-evidence.md)
- [Review scope](shared-review-scope-protocol.md)
- [Profile detection](shared-profile-detection.md)
- [Knowledge conventions](shared-capy-knowledge-protocol.md)

Locate the caller’s feature or the requested directory under `/docs/feat/wip/`. Check for `design.md`, `implementation.md` and `tasks.md` by name. Stop if any is missing. Apply evidence permissions before any content access.

Use the caller’s implementation inventory exclusively when supplied. Otherwise use the direct spec profile inputs. Resolve the plugin root from the installed skill location. Read every Known profile’s detection rule. Use original names and selected versions for adjacency and predicates, including before-images for deletions. Log each routing predicate and path before inspecting up to about 16 KiB per file solely to decide it. Load uncertain conditionals conservatively.

For each match load its `review-spec/index.md` and all always-load and selected instructions. An absent phase retains the match with zero checklists. Stop on broken or unreadable required guidance. Confirm completed reads, matches and selections before proceeding.

### Investigate and prepare checked evidence

Read the three documents locally. Build the factual Task Scope using the caller’s explicit task set and true statuses. Without one, review completed tasks only. The parent alone searches `kk:arch-decisions` and `kk:review-findings`. Retain accepted requirements, decisions and attributable facts. Exclude earlier judgments and links to them.

Reconcile the selected implementation with the scope protocol. Include relevant unchanged sources and tests as context. For a direct invocation locate the implementation of the in-scope tasks across the feature, even in a clean worktree. Resolve and load guidance for new targets before assessing them.

Apply the evidence protocol to all material, including document links, patch context and both versions of any changed task log. Prepare a checked feature directory containing only the three checked documents. Map all sources to checked absolute paths with safe logical names, selectors, line references and omissions. Verify required checklists against the loaded originals. Keep the original directory and private mappings local.

## Step 2: Spawn Spec Reviewer

Check the exact prompt, allowed paths, resolved contents and confidentiality requirements under the evidence protocol before every request. Withhold unsafe dispatches. Spawn one fresh `spec-reviewer` using the Agent tool without inherited conversation history.

| Parameter | Value |
|---|---|
| `subagent_type` | `kk:spec-reviewer` on Claude Code, `spec-reviewer` on Codex |
| `description` | `Isolated spec conformance review` |
| `prompt` | See prompt template below |

**Sub-agent prompt template:**

```
Review "{feature_name}" for spec conformance using only the listed files.

## Plugin Root
{checked absolute plugin root or protected copy}

## Profile Context
{active profiles and signals, including IaC where applicable}
{all checked absolute review-spec checklist paths, or none}

## Feature Directory
{checked directory only}

## Documents
- Design: {checked absolute design.md path}
- Implementation plan: {checked absolute implementation.md path}
- Tasks: {checked absolute tasks.md path}

{factual Task Scope block and attributed decisions}

## Evidence Manifest
{checked implementation, patch where applicable, tests and supporting paths with safe mappings and gaps}

Load all checklists, then the checked documents before examining implementation.
Restrict every read, search and self-check to the manifest and listed instructions and documents.
Never reopen originals, follow unlisted links or search knowledge, sessions or history.
Ask the parent for missing evidence. Return findings in your agent format.
```

Wait for the reviewer. Handle requests for specific missing evidence through the same selection, loading and filtering steps. Resume with checked additions only, or replace the request with a fresh checked package if needed. Filter responses before annotation, display, storage or indexing. Report withheld material and unresolved comparisons. Missing evidence cannot establish conformance or prove an implementation absent. Clean up temporary copies after follow-ups.

### Error handling

- **Unavailable role, withheld request, timeout or failure**: Report incomplete coverage. Suggest standard `$kk:review-spec` without switching automatically.
- **Malformed output**: Attempt best-effort parsing. If completely unparseable, treat as failure and abort with the fallback suggestion above.

---

## Step 3: Annotate Findings

The main agent annotates findings using type-specific guidance — providing context, not judgment. Do NOT assign dispositions (Confirmed, Disputed, etc.). The user is the final arbiter.

### 3a) Parse findings

Parse the `spec-reviewer` sub-agent's structured output (finding type, severity, confidence, spec-vs-code evidence).

### 3b) Apply type-specific annotation guidance

Each finding type has different relevance for author context annotations:

**Low author-context-relevance types** (MISSING_IMPL, DOC_INCON, OUTDATED_DOC, AMBIGUOUS):
- These are objective or spec-clarity issues. The main agent's session context is less relevant.
- Keep annotations **brief**: point to implementing code if it exists, confirm/deny inconsistencies, clarify intent if known.

**High author-context-relevance types** (SPEC_DEV, EXTRA_IMPL):
- These may be intentional deviations. The main agent's session context IS relevant.
- Annotations should **explain the decision** and suggest a spec update if the deviation was deliberate.

For each finding:
- Add a clearly-labeled **"Author context"** annotation where the main agent's session context is relevant.
- Leave findings as-is when the annotation would not add useful information.
- Annotations are context, not judgments. "I chose X because Y" is correct. "This finding is invalid" is **not**.

### 3c) Author-sourced findings

If the close re-reading during annotation triggers new observations, add them:

- Tag as **"author-sourced"** — clearly distinct from sub-agent findings.
- The user knows these come from the author and can weight accordingly.

---

## Step 4: Present Report

Use this report template, organized by finding type:

```markdown
## Spec Conformance Review (Isolated Mode)

**Reviewer**: spec-reviewer (independent sub-agent)
**Scope**: [tasks reviewed and actual versions]
**Coverage**: [assessment or incomplete, unresolved requirements and evidence needed]

---

### Findings by Type

#### MISSING_IMPL
- **[description]** — P[0-3]
  - Evidence: [spec reference vs implementation state]
  - Author context: [optional brief annotation]

#### SPEC_DEV
- **[description]** — P[0-3]
  - Evidence: [spec says X, implementation does Y]
  - Author context: [explain decision, suggest spec update if intentional]

#### EXTRA_IMPL
- **[description]** — P[0-3]
  - Evidence: [implementation has X, spec does not document it]
  - Author context: [explain why added, suggest spec update if intentional]

#### DOC_INCON
- **[description]** — P[0-3]
  - Evidence: [section A says X, section B says Y]
  - Author context: [optional brief annotation]

#### OUTDATED_DOC
- **[description]** — P[0-3]
  - Evidence: [doc says X, current state is Y]
  - Author context: [optional — note what changed and when]

#### AMBIGUOUS
- **[description]** — P[0-3]
  - Evidence: [ambiguous spec language]
  - Author context: [optional — clarify intent if known]

### Author-Sourced Findings

- **[description]** ⟨author-sourced⟩
  - [description]
```

**Section rules:**
- Omit any finding type section that has no findings.
- Each finding shows: type, severity, the finding, evidence, and author context annotation where relevant.

### No findings

A completed review with no findings says so, notes “No deviations to index” and closes without asking the user, standalone or within `$kk:implement`. An incomplete review is not a clean one: report the gap instead.

### Integration with implement

If this review is happening within `$kk:implement` and has findings:
- Feed `MISSING_IMPL` and `SPEC_DEV` findings back as implementation tasks
- Feed `DOC_INCON`, `OUTDATED_DOC`, and `AMBIGUOUS` findings back as doc-update tasks
- Present the combined list for user confirmation before proceeding

### Standalone mode

If invoked standalone with findings, present the report and ask the user how to proceed:

```markdown
---

## Next Steps

I found X findings (MISSING_IMPL: ..., SPEC_DEV: ..., DOC_INCON: ..., etc.).

**How would you like to proceed?**

1. **Fix all** — I'll address all findings (code fixes + doc updates)
2. **Fix high severity only** — Address P0/P1 issues
3. **Fix specific items** — Tell me which findings to address
4. **Update docs only** — Apply spec update suggestions without code changes
5. **No changes** — Review complete, no changes needed

Please choose an option or provide specific instructions.
```

**Important**: Do NOT implement any changes until the user explicitly confirms.

---

## Step 5: Index Confirmed Deviations

After the user responds to the next steps prompt, index any `SPEC_DEV` or `EXTRA_IMPL` findings that the user confirms as intentional as `kk:arch-decisions`. This prevents the same deviation from being flagged in future reviews. This applies to findings from any source — sub-agent or author-sourced.

- For each confirmed intentional deviation: call `capy_index` with source `kk:arch-decisions` and a concise summary of the decision and rationale.
- If the user confirms no deviations as intentional, or there are no `SPEC_DEV`/`EXTRA_IMPL` findings, explicitly note "No deviations to index" and move on.
- This step is mandatory — do not skip it even if all findings are rejected.

---

## Step 6: Verify Outputs

Before declaring the review complete, check each item in the **Required Outputs** section of SKILL.md:

- [ ] Review report presented to user
- [ ] User-confirmed intentional `SPEC_DEV`/`EXTRA_IMPL` findings indexed as `kk:arch-decisions` (or explicitly noted "No deviations to index")
- [ ] Next steps confirmed by the user when there are findings (nothing to confirm on a clean review)

If any item is unchecked, go back and complete it before proceeding.
