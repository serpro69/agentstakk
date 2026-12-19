# Isolated behavior review

## Workflow

**Mandatory order — methodology before evidence.** Follow the
[isolated diff review procedure](shared-isolated-diff-review.md) strictly in
sequence. Load all instructions and resolved guidance before investigation
or handoff. After basic instructions load, only the procedure’s bounded
inspection for declared routing predicates may precede checklist loading.

Read [SKILL.md](SKILL.md), this file, the shared procedure and the following
instructions before selecting scope. Count complete, unchanged reads once.

- Apply the [behavior method](functional-review.md) even without a
  specification or active profile. Use [profile detection](shared-profile-detection.md)
  with the `review-behavior` phase only. Keep matches with an absent phase
  and zero checklists. Never substitute quality guidance or packets.
- Load [task scope](shared-review-scope-protocol.md),
  [change context](shared-change-context.md) and the
  [knowledge protocol](shared-capy-knowledge-protocol.md).
- Apply [review evidence](shared-review-evidence.md) from path selection
  through cleanup. Load [external review](shared-external-review-invocation.md)
  for discovery, clink and attribution, and the
  [PAL protocol](shared-pal-codereview-invocation.md) for API transport.

| Setting | Value |
| --- | --- |
| `subagent_type` | `kk:behavior-reviewer` on Claude Code, `behavior-reviewer` on Codex |
| Description | Isolated behavior review |
| Assignment for every reviewer | Apply the supplied behavior method and selected guidance. Trace intended outcomes through unchanged consumers, including failure and recovery. Check required compatibility combinations against the supplied baselines. |

Select scope from metadata, resolve guidance and confirm loading. Then prepare
checked evidence, discover the backend once, dispatch independent reviews and
resolve evidence requests. If the named role is unavailable, disclose the
gap and apply the shared partial failure rules. Verify consequential claims,
index systemic findings, report the result and check outputs before cleanup.

## Behavior coverage

Use the behavior method’s verdict mapping. Include the scenarios traced,
observed outcomes and evidence limits even for a clean result. Distinguish
the increment’s behavior from deployment, migration and activation. Identify
each required combination, baseline, conclusion and outstanding prerequisite.
Missing historical source leaves the affected comparison open.
