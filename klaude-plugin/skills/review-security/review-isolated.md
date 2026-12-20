# Isolated security and privacy review

## Workflow

**Mandatory order — instructions before evidence.** Follow the
[isolated diff review procedure](shared-isolated-diff-review.md) strictly in
sequence. Load all instructions and resolved guidance before investigation,
findings or handoff. After basic instructions load, only the procedure’s
bounded inspection for declared routing predicates may precede checklist loading.

Read [SKILL.md](SKILL.md), this file, the shared procedure and the following
instructions before selecting scope. Count complete, unchanged reads once.

- Apply the [security and privacy method](security-review.md) even without
  written policy or a matching profile. Use [profile detection](shared-profile-detection.md)
  with the `review-security` phase only. Keep matches with an absent phase
  and zero checklists. Do not load sibling methods, packets or checklists.
- Load [task scope](shared-review-scope-protocol.md),
  [change context](shared-change-context.md) and the
  [knowledge protocol](shared-capy-knowledge-protocol.md).
- Apply [review evidence](shared-review-evidence.md) from path selection
  through cleanup. Load [external review](shared-external-review-invocation.md)
  for discovery, clink and attribution and the
  [PAL protocol](shared-pal-codereview-invocation.md) for API transport.

| Setting | Value |
| --- | --- |
| `subagent_type` | `kk:security-reviewer` on Claude Code, `security-reviewer` on Codex |
| Description | Isolated security and privacy review |
| Assignment for every reviewer | Apply the supplied security method and selected guidance. Trace authority and sensitive data across affected boundaries, including unchanged recipients. Check safeguards against applicable policy. Cite safe locations, omit sensitive values and identify unresolved protections. |

Select scope from metadata, resolve guidance and confirm loading. Then prepare
checked evidence, discover the backend once, dispatch independent reviews
and resolve evidence requests. Include relevant policy, affected consumers
and safe mappings for omitted fields. Disclose a missing role and apply the
shared partial failure rules. Verify consequential claims, index systemic
findings, report the result and check outputs before cleanup.

## Security and privacy coverage

Use the security method’s verdict rules. For each material protection,
distinguish evidence supplied from evidence actually inspected. Name affected
actors, data flows, effective safeguards and remaining risks. Retain verified
findings even when another reviewer cannot inspect the source. Do not count
a denied or unverified read as corroboration. Check whether any required
comparison remains unresolved across the available evidence and state the
next safe action, even when the review already requests changes.
