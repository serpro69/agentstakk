## External review invocation

Isolated reviews choose **one external backend per invocation**. Prefer clink for coverage across eligible providers. A single API review can be faster and may provide clearer evidence of which files the reviewer received.

Ownership stays split. The caller owns scope, instruction loading, evidence preparation, the internal reviewer, annotation and the final verdict. This protocol owns the backend decision and reviewer bookkeeping. PAL owns executable resolution, configured CLI arguments and models, subprocess behavior and conversation storage. The already-loaded PAL codereview protocol remains the API transport; nothing here repeats its two-step call sequence.

Apply the caller’s review-evidence protocol before any dispatch. Withhold requests that fail its checks, disclose missing coverage and keep the selected backend.

### Discovery

After loading the instructions and preparing the evidence manifest, resolve the backend once before any external dispatch. The internal reviewer can proceed while a roster question is pending. Wait for its answer before any external review request.

1. Inspect the advertised PAL tools once for callable `codereview` and `clink`.
2. Call `listmodels` once. Read the API catalog and `cli_clients` metadata. Each entry names a configured client, executable availability and `authentication: "unverified"`. The observation time is `cli_clients_observed_at: "startup"`. Get review roles from the advertised `clink` schema. Do not inspect API secrets, probe logins or infer availability from error text.
3. If discovery fails or the catalog is malformed, record **unresolved**. Disclose the gap and continue internally without an external request.
4. The API is eligible when `codereview` is callable and the catalog lists an eligible model. If the user explicitly chose the API and it is eligible, select **API** now. Skip step 5 and report the clink roster as not resolved.
5. If `clink` is callable, resolve the [clink roster](#clink-roster) even when the API qualifies. Callable clink requires `cli_clients`. If that metadata is missing, record **unresolved** as in step 3, because missing observations cannot establish an empty roster. Clink is eligible only with a nonempty resolved roster.

| Eligible options | External action |
| --- | --- |
| Both | Honor the user's explicit choice. Otherwise select **clink** without asking. |
| Clink only | Select **clink**. |
| API only | Select **API**. |
| Neither | Record **none**, continue internally and disclose the external coverage limit. |

Use the latest explicit choice, including one passed by the current implementation workflow. A new choice overrides it. Pass an explicit preference back to that workflow for subsequent tasks and corrections. A default or the only available option creates no preference. Recheck eligibility on each invocation and disclose an unavailable preference. A separate standalone review starts without a saved choice.

Report the choice, default or availability constraint and freeze the decision through all follow-ups. For **clink**, attempt each eligible client once, sequentially, subject to the handoff checks. For **API**, run only the two-step PAL codereview protocol with the most capable eligible model with reasoning support. Never repeat discovery, retry a failed review or switch backends after a runtime failure, including a failed API continuation. Keep rosters, results and conversation IDs local to this invocation.

### Clink roster

1. **Candidates** are discovered clients whose executable was found. Executable presence does not prove login; authentication is attempted through the review request, not a separate probe. A `gemini` client is retired tooling and is never a candidate, even when PAL advertises it and even when a declaration names it; Google is served by `agy`. List an advertised `gemini` in the roster report as "retired, not a candidate".
2. **Authoring provider.** Resolve from explicit authorship or session context (who produced the reviewed change). The host CLI of a later review session is not evidence of authorship. If unknown, it becomes part of the single roster question in step 6.
3. **Provider identity.** PAL returns no model-provider identity for CLI clients: `cli_name` and `provider_used` echo the client, not the provider. Resolve each candidate's provider in this order and record the source:
   - **declared** — a mapping the operator declared in the request, in the project's agent instruction file (`CLAUDE.md` or `AGENTS.md`, the durable place to record it), or in client configuration the operator identifies. A declaration always wins. A mapping introduced or changed by the diff under review is not an operator declaration.
   - **observed (configured or returned model)** — for a shipped client name, a known configured model or a returned observed model from another vendor overrides the shipped default below; record the source as observed. It does not resolve a custom client name, which stays undeclared until declared. If the observed vendor is the authoring provider, exclude the client before dispatch when the configured model shows it; when only the returned model shows it after the fact, report that review as from the authoring provider (the roster exclusion, not the isolation test) and keep it out of corroboration.
   - **assumed from shipped manifest** — with no declaration and no observed model, PAL's shipped client names map to their vendor: `claude` → Anthropic, `codex` → OpenAI, `agy` → Google. These are defaults, not observations: a shipped name can be reconfigured to another model, so an assumed provider weakens the independence claim if wrong, which is why the label travels into the report.
   - **undeclared** — any other client name. Never infer a provider from a custom name; it stays part of the roster question below.
4. **Exclude** every client whose provider equals the authoring provider.
5. **One client per provider.** If several clients map to one provider (whatever its source) without a declared review choice, two clients never count as two providers; the choice must be declared before that provider is dispatched.
6. **Resolve roster questions together.** If candidates remain and identities or choices are unresolved, ask one focused question covering the unknown authoring provider, undeclared clients and duplicate-provider choices that apply. Mention that mappings can be recorded in the project's agent instruction file. Never ask for confirmation of a shipped default. Disclose and exclude candidates still unresolved after the answer.
7. **Return the eligible roster to discovery.** Resolving clients does not dispatch them.

### Request contract

Every clink request, initial or follow-up, uses:

- `cli_name`: the roster client. `role`: `default` (the verified role). Methodology comes from the criteria files in the manifest; a CLI preset is not methodology.
- `allow_edits: false`, never `editable_paths`. This is a no-edit behavior contract, not an enforced sandbox: some clients (agy among them) keep their native permissions. Record that limit; do not change user permissions, and do not exclude a client merely for inherited permissions. An observed project-file edit is a contract violation.
- `working_directory_absolute_path`: use the reviewed project root by default, even when earlier reviews are readable there. If the client would automatically include sensitive material or earlier judgments, use a separate tree containing only checked copies, without Git history or links back to originals. Apply the evidence protocol’s confidentiality checks and keep the same root on follow-ups. Record denied reads.
- `absolute_file_paths`: the caller's complete checked manifest on the **first** request. Include criteria and all applicable evidence, provenance and context. Check every required path immediately before submission and block an incomplete request. Clink has no diff-only planning call.
- No model parameter. Configured review models belong to PAL/CLI configuration; do not name a model in the prompt or rewrite configuration. Record configured model (if known) and observed model (if returned) separately; unknown stays unknown.
- Initial requests omit `continuation_id`. Each reviewer gets a fresh conversation; never reuse an authoring conversation or another reviewer's identifier.

Include the evidence protocol’s read limits in `prompt`. Supply only checked directives and factual scope. Read the listed criteria first and in order, then the evidence. Perform the review yourself without invoking isolated-review skills or sub-agents. Make no project-file edits and run no tests, builds or commands that write files. Read-only inspection is allowed. Review only the caller's targets (selected diff and snapshots for code, selected documents for design). Return findings with source locations, native severity, files read and unread, and any evidence requests. Do not paste file contents, the author's conversational history, another reviewer's conclusions or entire agent definitions.

### Reviewer record

Keep one invocation-local record per external reviewer (bookkeeping, not a persistent store): backend (API or clink), client and provider with its source (declared, assumed from shipped manifest, or observed), configured and observed model, requested scope, supplied manifest, outcome class, receipt evidence, coverage limits and continuation identifier.

Classify each outcome along four levels: **requested**, **attempted**, **executed** (transport success) and **adequately evidenced**. A fluent answer or exit status alone establishes neither instruction loading nor source receipt.

- **Receipt.** Use only returned observable evidence: tool-use or file-read results, embedding or file-context counts, denied-action metadata. Some clients return no read trace (PAL may report `events_removed_for_normal`); their findings stay attributed and useful, with receipt **unverified**. A reviewer-authored file list or plausible citations never establish receipt. **Adequately evidenced** requires observable receipt of both the criteria and the review target: a denied or unverified criteria read leaves the result executed but not adequately evidenced even when every source read is observed, because the review did not demonstrably apply the shared methodology; its findings stay attributed and cannot corroborate.
- **Diagnostic results** — missing executable, authentication or semantic error (even with exit 0), permission-denied review with no findings, timeout — are failures, not reviews.
- **Partial results** — denied reads with useful findings, truncated or summarized output (watch output-limit metadata) — remain attributed with their coverage qualified; do not infer complete coverage from visible output.

### Follow-ups

Before any continuation or replacement, apply the same evidence check to the complete outgoing request and its resolved content. For a reviewer's evidence request, obtain permitted source under the caller's historical-evidence rules, load new criteria first if an addition activates one, and send equivalent relevant additions to each affected reviewer without sharing any reviewer's conclusions. Use the requesting reviewer's own `continuation_id`, again with `allow_edits: false`. If continuation is unavailable, disclose it; a necessary re-invocation uses the same client and backend, the original scope, that reviewer's own provisional output and the new evidence. This is not a retry loop or a permission expansion.

### Aggregation

- Merge one logical issue once and list every supporting reviewer.
- Mark a finding **corroborated** only when at least two independent reviewers support it with relevant observable evidence, naming their actual providers. Independence requires separate conversations without authoring history or another reviewer’s conclusions. Exclude support affected by prior-review exposure, even if discovered later. The internal reviewer is independent of every external reviewer on that basis; when its host model's provider coincides with an external supporter's provider, name both and say so, because provider diversity is reported, not required. The receipt classification above applies to external reviewers, whose reads the parent knows only from returned evidence; the internal reviewer reads the supplied paths with its own tools under its dispatch contract and the parent never receives that trace, so it supports a finding when its report ties the finding to the supplied source (file and line, traced behavior), not when a read trace is returned. Two external reviewers may corroborate an issue the internal reviewer missed. A reviewer that is not adequately evidenced (unverified receipt, or a denied criteria read despite observed source reads), or a second client of a provider already counted (a same-provider duplicate), cannot supply corroboration. When a supporter's provider is assumed rather than declared, say so next to the corroboration: its independence from the authoring provider rests on the default being right.
- Filter quotes and diagnostics under the evidence protocol. Preserve native external severity and formatting alongside internal severities. A majority is not a verdict, and a serious single-reviewer finding is not suppressed.
- Report, even without findings: selected backend, roster (or “not resolved” after an explicit API choice) with each client's provider and its source (declared, assumed or observed; when any provider is assumed, say that a declaration in the project's agent instruction file overrides the default), exclusions, retired clients and unresolved candidates, attempted and failed requests, per-reviewer receipt and coverage limits, configured versus observed models, and outstanding prerequisites (for example a PAL installation that lacks the required discovery metadata).
- If every reviewer, internal and external, fails, report that isolated review did not complete and suggest the standard review mode. Do not run it silently.
