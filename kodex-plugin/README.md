# kk — Codex Plugin

[![Documentation](https://img.shields.io/badge/docs-serpro69.github.io%2Fagentstakk-blue?style=for-the-badge)](https://serpro69.github.io/agentstakk/latest/providers/codex/)

Development workflow skills generated from [klaude-plugin/](../klaude-plugin/) (the Claude Code source of truth). Part of the [Agentstakk](https://github.com/serpro69/agentstakk) project.

## Installation

If you use the machine installer, `kk codex` already loads this plugin. To install just the plugin from the public Git marketplace, use the commands below. [Machine installation](https://github.com/serpro69/agentstakk/blob/master/docs/getting-started/install.md) · [Migrate a plugin from claude-toolbox](https://serpro69.github.io/agentstakk/latest/getting-started/plugin-only/#switch-an-existing-git-marketplace-installation)

```bash
codex plugin marketplace add serpro69/agentstakk
codex plugin add kk@agentstakk
```

Start a fresh `codex` session and invoke a skill such as `$kk:design`.

## What's Included

- **18 workflow and utility skills** — `$kk:design`, `$kk:review-design` and `$kk:implement` take a feature from planning through verification.
- **Language-specific profiles** — review checklists, implementation gotchas, design prompts, test validators, and doc rubrics for Go, Java, JS/TS, Kotlin, Kubernetes, and Python

This package supplies skills and profiles. A separate package, `kk-guard`, provides the guard hooks. To install it from the public marketplace, run `codex plugin add kk-guard@agentstakk` and review its three handlers in `/hooks`. Machine installation also supplies the profile, sub-agents and optional account-wide native rules.

Use `$kk:brainstorm` for an optional conversation about a technical idea or decision. It asks one question at a time, adapts to the clarity you need, and ends with a chat-only recap of decisions, rationale, and open assumptions. Request `$kk:design` when you want written design documents, an implementation plan, and tasks; brainstorming creates no files and does not start that workflow automatically.

See the [Codex provider docs](https://serpro69.github.io/agentstakk/latest/providers/codex/) for configuration, known limitations, and the generation pipeline.

## Choosing a review

**Migrating a direct call?** `$kk:review-code` now gives a quality verdict. If your workflow relied on compatibility checks, also run `$kk:review-behavior` on the same change. For security and privacy across components use `$kk:review-security`. Each invocation produces its own report.

| Review the last three commits | What to check |
| --- | --- |
| `$kk:review-code HEAD~3..HEAD` | Maintainability, architecture, reliability and existing security checklists |
| `$kk:review-behavior HEAD~3..HEAD` | Intended results, unchanged callers, retries and release compatibility |
| `$kk:review-security HEAD~3..HEAD` | Access controls, tenant boundaries and sensitive data in logs or exports |

`$kk:implement` selects applicable reviews per task or standalone fix. Final feature verification runs all three separately, then `$kk:review-spec` for conformance to the plan.

## Isolated reviews with external models

Standard mode stays in session. Add `--isolated` to any of the three change reviews, for example `$kk:review-behavior --isolated HEAD~3..HEAD`. Use the skill flag in Codex. The `:isolated` shortcuts for change reviews are Claude Code commands.

For design documents, ask `$kk:review-design` for isolated mode. The skill uses the notation `$kk:review-design:isolated invoices tasks` to review only the task list for `invoices`. There is no separate design command.

The machine installation supplies the `code-reviewer`, `behavior-reviewer`, `security-reviewer` and `design-reviewer` agents. Each isolated review requests the corresponding agent and eligible external reviewers through [PAL](https://github.com/serpro69/pal-mcp-server). Isolated spec review uses only the internal `spec-reviewer`.

With the Codex plugin alone, use standard mode for these reviews. The plugin omits the named agents. Isolated reviews report unavailable coverage and never switch modes automatically. Configure PAL in `~/.codex/config.toml` for external review.

### How the external backend is chosen

**Clink is the default when both options qualify.** It asks one CLI per eligible provider, in sequence. Each client adds to the wait, and some return no evidence of which files they read. For a single two-step `pal codereview` that may provide clearer evidence, say “Use the PAL API for this review.”

Each isolated change or design review checks PAL’s tools and calls `listmodels` once. It looks for `codereview` with an eligible API model and `clink` with at least one eligible CLI client. The skill checks the CLI roster even when you request the API, so it may still ask about authorship or client mappings.

| Discovery result | What happens |
| --- | --- |
| Both qualify | The skill honors your choice. Without one it defaults to clink and, when possible, asks once whether you prefer the API. |
| Only one qualifies | The skill uses it and reports if your preferred backend was unavailable. |
| Neither qualifies | The review continues internally and reports the lack of external coverage. |
| Discovery fails or required information is missing | The report marks discovery unresolved. No external request goes out. |

The internal reviewer can start while you decide. External requests wait for your answer. The report explains which backend ran and why. Choosing the API leaves the CLI clients unused. The selected backend handles all follow-ups. A failed review is reported without automatic retry or a switch to the other backend.

When `$kk:implement` passes your explicit choice to a later task or correction in the same workflow, the review reuses it unless you override it. Restate your choice if the caller lacks that context. A default or sole option sets no preference. Each review rechecks availability, and standalone reviews start fresh.

### Minimum PAL

Use PAL commit `c73dab7d` (2026-10-23) or a release containing it. When PAL advertises `clink`, the skill needs `cli_clients` from `listmodels` **even if the API qualifies**. Missing metadata leaves discovery unresolved. A verified empty roster allows an eligible API review. Unmodified PAL 1.4.2 returns CLI metadata only in provider-free mode. Restart PAL after changing providers or CLI configuration so it can check executables again.

### Roster, providers and cost

The skill considers clients whose executables PAL found at startup. Login remains unverified until a request runs. For clink, the skill excludes the provider that authored the code or documents and tries one client per remaining provider once. If one client fails, the others still run. With all three shipped clients available and a Codex-authored change, that means two reviews (`claude` and `agy`).

Allow time for each client. The plugin’s own final review took 3–8 minutes per CLI. PAL allows up to 30 minutes per client, and the host’s MCP tool timeout must accommodate the call. Claude Code completed 8-minute calls in that test. Codex’s `tool_timeout_sec` was unverified for calls that long.

Provider identity is resolved in this order and its source is printed next to each reviewer:

1. **declared** — a mapping you state in the request, in the project's `AGENTS.md` or `CLAUDE.md`, or in client configuration you identify. A declaration always wins.
2. **observed** — for a shipped client name, a model you identify in its client configuration or the model the CLI returns, when it belongs to another vendor. It overrides the default below, is labeled observed, and never resolves a custom name.
3. **assumed from shipped manifest** — without a declaration, PAL's shipped names map to their vendor: `claude` → Anthropic, `codex` → OpenAI, `agy` → Google. A reconfigured shipped client can point at another vendor, which is why the report labels these as assumed and notes that a declaration overrides them.
4. **undeclared** — any other client name. The skill never guesses a provider from a custom name; it asks one question before dispatch and leaves the client out until answered.

`gemini` is retired tooling and is never a candidate, even when PAL advertises it; `agy` is the Google client. A declaration is required only for custom client names, to override a default, or to choose between two clients that map to one provider (state the preferred client, as in the example's last line). Example for a project's `AGENTS.md`:

```markdown
## External review clients

- `claude` → Anthropic
- `codex` → OpenAI
- `agy` → Google
- `mycli` → Mistral
- review client for Google: `agy`
```

The skill always requests PAL's `default` role; a client's model and arguments come from its manifest, not from a role.

### Models

For API review the skill selects the most capable eligible model with reasoning support. For clink, each CLI or its PAL client manifest selects the model. The report distinguishes the configured model, when known, from the model the client actually reports.

### What each CLI must be able to read

Clink normally starts in the project root. Reviewers get fresh conversations and instructions to read only the listed files. A readable task log or Git history requires no sandbox or extra approval. The parent uses checked copies when needed to keep private data out of the request and automatic context. If a confidentiality rule requires access controls that the client cannot provide, the parent withholds that request and reports the coverage gap.

For ordinary reviews, clients may need to read criteria in the plugin installation and temporary files under `$TMPDIR` (usually `/tmp` on Linux). The skill reports denied reads and never widens permissions. Use the following examples only for directories appropriate to share with that client.

- **Claude Code** — copy PAL’s shipped Claude client manifest to `~/.pal/cli_clients/claude.json`. For machine installs, set `command` to `kk claude` and keep a temp-scoped read in `additional_args`, for example `["--allowedTools", "Read(//tmp/**)"]` on Linux. Use the physical temp directory that contains the review bundle, preserve the other fields and restart PAL. The launcher grants reads of its active release by default. When Codex initiates the review, add a scoped read for its installed skills plugin as another argument to `--allowedTools` (for example `Read(~/.codex/plugins/cache/agentstakk-local/kk/**)` with the default Codex home). For plugin-only installations, use the physical Git-marketplace plugin directory containing the criteria.
- **Antigravity (`agy`)** — where its mode does not already permit reads, add a native grant to `~/.gemini/antigravity-cli/settings.json`, for example `"permissions": {"allow": ["read_file(/tmp)"]}` (or your `$TMPDIR`) plus the plugin cache directory. No PAL restart is needed.
- **Codex** — the shipped manifest worked unchanged in the verified setup (`codex exec`); whether its reads are sandboxed depends on your Codex configuration and was not verified.

### No-edit contract and receipt limits

The skill sets `allow_edits=false` on every clink request and forbids edits, tests and commands that write files. Some clients, including `agy`, retain their native permissions. The request itself cannot enforce a sandbox. The skill reports this limit and leaves your permissions unchanged.

The report distinguishes a request, an attempt, a completed call and a review with adequate evidence. **Receipt** requires observable evidence that the reviewer received both the criteria and the code or documents under review. The API may return file-context or embedding details. A CLI may return a read trace. Without that evidence, the reviewer’s findings remain attributed but cannot corroborate another finding.

For example, on a Claude-authored change the default roster excludes `claude`. In plugin tests the remaining clients, `codex` and `agy`, returned no read traces. Even if both agreed, their findings could not count as corroborated. Check each report because PAL can omit traces for any client.

**Corroboration** requires at least two independent reviewers with supporting evidence. In each change review, any required **Parent check** must also support the finding. The internal reviewer must tie its finding to the source. The report labels any assumed provider identities.

The main agent checks every P0/P1 finding from a change review and any finding used for a fix, verdict or knowledge entry against the selected source. It counts unchecked claims and keeps contradicted claims with attribution. Neither can drive a fix or verdict. One verified issue can block approval even without agreement.

If every reviewer fails, the skill reports an incomplete review and suggests standard mode. It never changes modes automatically.

Isolated design review applies the same selection with document framing: every reviewer applies the shared design-review criteria, implementation the documents describe is planned work rather than missing code, and the default all-documents scope and explicit `design` / `implementation` / `tasks` subsets match standard mode.
