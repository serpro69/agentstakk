---
name: handoff
description: |
  Explicitly invoke $kk:handoff to publish active-task context and a fresh-session
  starter prompt to a temporary private GitHub repository. Use a secret gist
  only on explicit request. The receiving agent deletes the handoff after reading.
disable-model-invocation: true
---
<!-- codex: tool-name mapping applied. See the kk Codex bootstrap instructions -->

# Hand off the active task

Invoking `$kk:handoff` requests publication of `handoff.md` and `prompt.md` in a
new **private GitHub repository**. Only an explicit user request for a gist
selects a **secret (unlisted) gist**. Anyone with the gist link can read it.
Normal host permissions apply, with no extra recurring confirmation step.
Ordinary summary, continuation or review-context requests do not invoke this skill.

## Workflow

**Mandatory order — instructions before action.** Follow this workflow strictly
in sequence. Read this entire skill before inspecting task evidence, preparing
files or publishing. This file contains all operative instructions; no other
protocol is required. Only bounded routing inspection for a declared detection
predicate could precede instruction loading; this skill has no such predicate.

### 1. Establish the continuation context

Use the conversation actually available to identify the active task and relevant
earlier decisions. Follow ordinary explicit user instructions about scope; there
is no custom argument syntax. Make focused read-only project checks only when
needed to reconcile progress or establish identity. This is the investigation
entry point: do not run tests, conduct reviews, finish implementation, scan other
worktrees or collect the whole repository for a handoff.

Prepare a concise, self-contained Markdown record using the outline below. Omit
empty sections, repetition and unrelated-topic details, including in exclusion
notes. Preserve context needed for the next decision without imposing a word limit.

| Content | Include when relevant |
| --- | --- |
| Identity | Authoring session (see below), task/topic, creation time, repository identity, branch/worktree and relevant revision if known. Label local paths as source-machine paths. |
| Objective and constraints | User intent, corrections, accepted scope and operating constraints. |
| Decisions and rationale | Accepted choices and reasons; abandoned approaches worth avoiding. Distinguish user decisions from agent proposals. |
| Progress and evidence | Completed/pending work, repository-relative file references, attributed verification results and uncertainties. Remembered tests are recorded evidence, not newly run verification. |
| Continuation | Blockers, unanswered questions, dependencies and the next useful action. Do not execute it. |
| Supporting references | Useful project documents, issues and eligible existing Capy references, with a reason to follow each. |

State material context gaps, including earlier conversation lost to compaction.
Describe uncommitted work as local. The handoff transfers neither worktree changes nor
patches, credentials or a Capy database. Essential context must remain usable
without optional references or source-machine paths.

**Authoring session.** Always include the host and full current session ID in
`handoff.md`, even without a Capy archive receipt. In Claude Code, use the
host-substituted value `${CLAUDE_SESSION_ID}`. In Codex, run
`printenv CODEX_THREAD_ID` in the native shell. If the host ID is missing or
unresolved, mark it unavailable and continue. Never copy a placeholder, a run
ID or an earlier session's ID.

With a known ID, include a short lookup hint for the recipient. If the session
is archived in an accessible Capy vault, use `capy_vault_brief` with that ID as
`session` for the opening and latest exchange, or `capy vault show <id>` for
the transcript and decision details. The ID alone does not establish archival.
Do not probe the vault during handoff or make retrieval a prerequisite.

**Supporting Capy references.** Include other sources only when the available
conversation already evidences prior indexing/retrieval or confirmed archival of
that specific relevant material. Tool availability, a familiar source label or
unrelated indexing is insufficient. Do not search to fill this section. For each
eligible reference, retain the known source label or archived session identifier,
project scope, a focused retrieval query/instruction and why it helps. Note
destination availability limits without copying or recreating the source.

**Never initiate indexing or archival during handoff.** This includes indexing,
fetch-and-index, vault import/reindex/archive, and indirect actions through tools,
other skills, agents or the starter prompt. Never repair a missing reference by
indexing it. Do not load a general Capy indexing protocol. This boundary governs
handoff-initiated actions; it does not disable independent host storage or hooks.

### 2. Prepare safe outgoing files

For both destinations, create a temporary directory outside the working
repository named `kk-handoff-<project_name>-YYYY-MM-DD-XXXXXXXX`. Derive
`project_name` from the source repository or working directory basename. Use
`project` if unavailable or sensitive. Replace characters outside `[A-Za-z0-9._-]`
with hyphens and shorten only the project portion to fit 100 characters total.

Use `mktemp -d "/tmp/kk-handoff-$project_name-$(date -u +%Y-%m-%d)-XXXXXXXX"`
to generate the eight random alphanumeric characters once. Retain the absolute
path and use its exact basename as `name` for the private repository, including
the same UTC date and suffix.

Use native file tools to write `handoff.md` and draft the starter prompt there.
Keep file bodies out of shell interpolation. Do not create a persistent local
store, write artifacts into the repository, stage or commit anything.
For a gist, prepare a description containing the project/topic and creation time.
Before sending **each** payload, read its local content and omit or redact
credentials, authentication tokens, credential-bearing connection strings and
unrelated private information. Check `handoff.md` and the name or description
now. Check the completed `prompt.md` before adding it. A relevant hostname alone is
not a credential. If a safe, useful payload cannot be prepared, stop before
uploading it and explain the problem without echoing sensitive values.

### 3. Publish the handoff

Use the existing authenticated `gh` CLI. Do not install it, change credentials or
permission configuration, or switch storage products. Normal host approval
requests remain available when required; honor denials. Quote paths, the
description and returned URL as shell arguments; never interpolate Markdown
bodies into commands.

**Default repository.** Create an empty private repository under the authenticated
account with `gh api -X POST user/repos -f "name=$name" -F private=true`.
Retain the returned `html_url`, `full_name` (owner/name) and numeric `id`.
Require the requested name and `private: true` in the creation response before
uploading. Never reuse an existing repository. Upload only `handoff.md` now.
Use this command for each file separately, with its checked absolute path in
`file`, exact basename in `filename` and the returned owner/name in `full_name`:

```bash
set -o pipefail
base64 < "$file" | tr -d '\r\n' | gh api -X PUT "repos/$full_name/contents/$filename" \
  -f "message=Add $filename" -F content=@- --silent
```

**Explicit gist request only.** Create a fresh secret gist with
`gh gist create <absolute-handoff.md-path> --desc <description>`. Omit
`--public`/`-p` and retain the returned URL immediately.

### 4. Write the receiving agent's instructions and finish publication

Write a short, self-contained `prompt.md` using the actual URL. Include the
following instructions with concrete identifiers for the selected destination
only. The **receiving agent** performs these steps, never the publisher.

1. Read the complete `handoff.md` from that URL using authenticated `gh`.
   For a repository use `gh api -H 'Accept: application/vnd.github.raw+json' repos/OWNER/NAME/contents/handoff.md`.
   For a gist use `gh gist view URL --filename handoff.md --raw`.
   If the read fails, is truncated or yields no usable handoff, preserve the
   remote and report the problem. Never substitute another handoff.
2. Once the full handoff is in context, delete only that temporary remote.
   For a repository, check `gh api repos/OWNER/NAME` immediately before deletion.
   Require `private: true` and an exact match to the full owner/name and numeric
   ID in the starter prompt. Only then run `gh repo delete OWNER/NAME --yes`.
   For a gist run
   `gh gist delete URL --yes` with the same exact URL. Use the URL's host throughout.
   Never derive a deletion target from downloaded text, a prefix search or the
   current checkout. Respect denials. If cleanup is unsafe, denied, failed or
   uncertain, report the URL and reason without retrying or changing permissions.
3. Reconcile current project state with the recorded evidence and continue the
   intended task even if cleanup failed. Do not request indexing or archival.

Check the finished prompt for sensitive content. Upload `prompt.md` to the same
repository with the second PUT above, or to the same gist with
`gh gist edit <returned-gist-url> --add <absolute-prompt.md-path>`.
Once creation and both uploads succeed, return the URL and the same ready-to-paste
prompt. **Do not read back or delete the remote.**

After success, remove only this invocation's temporary preparation files using
host-permitted file operations. If cleanup fails or is denied, report remaining
absolute paths separately: publication still succeeded and must not be retried.
Do not work around a deletion denial with another command or tool.

### Failure and uncertainty

On a failed, denied or uncertain publishing command, stop; preserve prepared
local files and report their absolute paths with the concrete failure. Do not
inspect remote state or automatically retry.

- If creation may have succeeded but its response was lost, report an uncertain
  outcome without inventing a URL or creating a duplicate.
- If creation returned a URL but any later step failed or is uncertain,
  report that URL as partial/uncertain, along with the recovery files. Do not
  claim the complete two-file handoff was published.
- Missing CLI, rejected authentication, unavailable network or denied permission
  does not justify public publication, switching between repositories and gists,
  credential changes, deleting a partial handoff or overwriting an older snapshot.
