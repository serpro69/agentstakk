---
description: Run implementation review in isolated mode with an independent spec-reviewer sub-agent that has zero authorship bias.
---

Run implementation review in isolated mode with an independent spec-reviewer sub-agent that has zero authorship bias.

The parent prepares checked evidence for one independent `spec-reviewer` and annotates the returned findings.

Arguments: $ARGUMENTS

## Invocation

**If $ARGUMENTS is provided:**
Treat `$ARGUMENTS` as the feature name. Look for documentation in `/docs/feat/wip/$ARGUMENTS/` and run the isolated review against it.

**If $ARGUMENTS is empty:**
List the contents of `/docs/feat/wip/` and ask the user which feature to review. If only one feature exists, use it automatically.

## Process

Invoke the `kk:review-spec` skill using the `review-isolated.md` workflow:

1. **Prepare Artifacts** — Load instructions and guidance, then prepare checked documents, implementation evidence and factual task scope
2. **Spawn Spec Reviewer** — Check isolation and delegate only the permitted files
3. **Annotate Findings** — Parse findings, apply type-specific annotation guidance, add author-sourced observations
4. **Present Report** — Organized by finding type. With findings, ask user how to proceed (or feed back into implement if mid-feature). A completed review with no findings closes without asking

## Examples

Review a specific feature:
```
/kk:review-spec:isolated jwt-auth
```

Review when only one WIP feature exists:
```
/kk:review-spec:isolated
```
