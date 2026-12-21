# ADR 0011: External Review Backend for Isolated Reviews

## Status

Accepted (design confirmed 2026-10-11; corrections authorized 2026-10-21 and
2026-10-24 during implementation of
[clink isolated reviews](../feat/done/clink-isolated-reviews/design.md)).

Amended 2026-12-18 for [independent reviews](https://github.com/serpro69/agentstakk/blob/34a2c8b6299f741cf1336a9e9b3bd867148026a5/docs/feat/wip/independent-reviews/design.md#external-review-policy).
The amendment changes the preference when both backends qualify. Release of
that default depends on updated guidance and verified evidence protections.

Amended 2026-12-21 ([issue #265](https://github.com/serpro69/agentstakk/issues/265)).
An explicit API choice no longer resolves the clink roster, and the default
to clink no longer comes with an offer of the API. Both had added questions
and discovery work for reviewers that would not be used.

## Context

`/kk:review-code:isolated` and `/kk:review-design:isolated` paired one internal
reviewer sub-agent with one external review through PAL's `codereview` tool.
That tool needs an API-backed model. Operators who run PAL provider-free (no API
key, only installed CLIs such as Claude Code, Codex and Antigravity) lost
external coverage entirely, although PAL's `clink` tool could drive those CLIs.

PAL returns no model-provider identity for CLI clients: `cli_name` echoes the
client, not the vendor behind it. Independence from the authoring provider
therefore cannot be read from discovery alone. Requiring every consumer
repository to declare the vendor of PAL's shipped clients proved to be opt-in
ceremony for the common case.

The October decision gave an eligible API model priority. Clink supplied
external review only when API review was unavailable. On installations with
both, configuring one API model bypassed every configured CLI reviewer.
The maintainer wants the breadth of the eligible CLI roster by default.

## Decision

1. **One backend decision per isolated review.** Inspect PAL's tools and call
   `listmodels` once. If the user explicitly chose the API and it is eligible,
   use it without resolving the clink roster. Otherwise resolve the eligible
   clink roster before choosing, even when API review is available. Failed
   discovery or missing required evidence leaves discovery unresolved. A
   verified absence of both options leaves no external reviewer. In either
   case proceed internally and disclose the limit. Use a sole eligible option.
   When both qualify, honor the user's choice or default to clink without
   asking. External dispatch waits only for a pending roster question. Keep
   the chosen backend for follow-ups. A runtime failure never triggers
   rediscovery or a switch.
2. **Every eligible non-authoring provider when clink is selected.** The roster is
   every discovered client with a found executable, minus the authoring
   provider, one client per provider, attempted sequentially and exactly once
   with no retry or substitute. PAL and the CLI configuration own CLI model selection.
3. **Provider identity by declaration, then shipped defaults.** An operator
   declaration (request, project `CLAUDE.md`/`AGENTS.md`, identified client
   configuration) always wins. A configured or returned model that shows another vendor for a shipped
   name is recorded as *observed* and overrides the default. Without either, PAL's shipped client names map to
   their vendor (`claude` → Anthropic, `codex` → OpenAI, `agy` → Google) and the
   report labels the source as *assumed from shipped manifest*. Custom names are
   never guessed; one focused question covers every unresolved item before
   dispatch. `gemini` is retired and never a candidate.
4. **Contract verified before authoring.** A dedicated Task 0 verified the PAL
   contract (discovery states, roles, no-edit controls, continuation, failure
   semantics, receipt reporting) against a specific PAL revision before any
   plugin instruction was written. The minimum PAL revision is
   `c73dab7d8cf9d791961b84614a0e082b74ee5569`.
5. **Honest coverage over telemetry.** `allow_edits=false` plus a no-edit prompt
   is a behavior contract, not an enforced sandbox. Receipt counts only with
   observable read evidence; findings from clients that return none are kept
   with receipt unverified and cannot corroborate. Missing telemetry limits the
   claim and is not a prerequisite.
6. **Explicit preferences last for one implementation workflow.** Reuse the
   user's choice across tasks and corrections until overridden. Check current
   eligibility every time and report any unavailable preference. Defaults and
   sole options create no preference. Standalone invocations start fresh.

The isolated quality, behavior, security and design workflows share
`klaude-plugin/skills/_shared/external-review-invocation.md` for discovery,
roster selection and result handling. In that directory, `review-evidence.md`
governs each handoff and `pal-codereview-invocation.md` defines the API
transport. The three diff reviews share `isolated-diff-review.md` and supply
their own criteria. Design review uses `design-review-criteria.md`.
Isolated specification review uses only its internal reviewer.

## Consequences

- Mixed installations can spend more time on sequential CLI reviews and
  receive less evidence of file access than a single API review supplies.
  We accept that trade-off for broader coverage. The same receipt threshold
  applies whichever backend the user chooses.
- Provider-free PAL installations regain external review; reviewer count and
  cost now vary with the roster (two CLI reviews for a Claude-authored change
  with the three shipped clients).
- Operators must grant each CLI read access outside the project root (plugin
  installation and OS temp directory) or accept reduced coverage; the plugin
  never bypasses permissions. The plugin README documents the verified setups.
- A wrong shipped default weakens, rather than breaks, the independence claim,
  and the report makes it visible; a declaration restores certainty.
- Corroboration is rarely reachable on the clink path: only Claude returns read
  traces, and for an Anthropic-authored change the `claude` client is excluded,
  so with the shipped clients external findings stay attributed but
  uncorroborated. The internal reviewer supports a finding through its
  source-tied report and can corroborate only with an external reviewer that
  returned receipt.
- Review policy stays in the plugin and execution in PAL: no toolbox CLI
  registry, launcher, model catalog or orchestration service was added, and
  older PAL builds are unsupported rather than shimmed.
