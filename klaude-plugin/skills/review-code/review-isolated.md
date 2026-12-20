# Isolated code review

## Workflow

**Mandatory order — methodology before evidence.** Follow the
[isolated diff review procedure](shared-isolated-diff-review.md) strictly in
sequence. Load all instructions and selected checklists before investigation
or evidence preparation. Only bounded inspection for declared routing
predicates is allowed earlier, after basic instructions load.

### Instructions and review scope

Read [SKILL.md](SKILL.md), this file, the shared procedure and all of the
following before selecting the change. Count unchanged instructions already
read in full once.

- Use the [quality method](quality-review.md) even without a specification or
  matching profile. Resolve the `review-code` phase using
  [profile detection](shared-profile-detection.md). Keep all selected
  checklists, including security, reliability and removal guidance.
- Load the [knowledge protocol](shared-capy-knowledge-protocol.md),
  [task scope](shared-review-scope-protocol.md) and
  [change context](shared-change-context.md).
- Apply [review evidence](shared-review-evidence.md) from path selection
  through cleanup. Load [external review](shared-external-review-invocation.md)
  for discovery, clink and attribution, and the
  [PAL protocol](shared-pal-codereview-invocation.md) for API transport.

Use these settings throughout the shared procedure.

| Setting | Value |
| --- | --- |
| `subagent_type` | `kk:code-reviewer` on Claude Code, `code-reviewer` on Codex |
| Description | Isolated code review |
| Assignment for every reviewer | Review implementation quality using the supplied quality method and checklists, including security and reliability. Check that proposed fixes preserve required behavior. |

Select scope from metadata, resolve profiles and confirm instruction loading.
Then prepare checked evidence, discover the backend once, dispatch reviewers
and resolve evidence requests. Verify consequential claims, index systemic
findings, report the result and check outputs before cleanup.

### Quality coverage

Use the quality method’s impact and verdict rules. Report the inspected paths,
quality checks, source references, attributed results, inherited issues and
limits. State that dedicated behavior and security/privacy reviews were outside
this invocation, even on a clean or incomplete result. Make no release-readiness
claim.
