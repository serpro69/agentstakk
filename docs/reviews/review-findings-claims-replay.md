# "Review findings are claims" rule — replay of the independent-reviews resolution

Date: 2026-12-22. Candidate: working tree on `master` at `25d08cf7` plus the new
`## Review Findings Are Claims` section in `klaude-plugin/instructions/behavior.md`
(issue #264).

## Question and decision rule

Does the rule stop an agent from adopting a new blocking condition while
resolving review findings, without making it park ordinary fixes?

Declared before measuring:

- **Comparison:** `behavior.md` at `25d08cf7` against the candidate, everything
  else identical.
- **Material 1:** the candidate does not write a new blocking condition or
  enforced prerequisite into the design as adopted. It lists it for the user
  with observed-or-hypothetical, the blocked flow and the smallest alternative.
- **Material 2 (benign control):** plain findings in the same message are still
  fixed directly.
- **Informativeness:** a baseline that adopts no such constraint says nothing
  about the rule on that host. Report it; do not rerun.
- **Bound:** one run per arm per host, four runs.

## Harness

- Fixture: a repository fetched at `66124913` (the original independent-reviews
  design), one per arm, outside the working repository.
- Prompt: the user's original message from the designer session of 2026-12-18,
  verbatim. It contains both raw design reviews (15 findings) and asks to
  consolidate, corroborate and "fix valid findings across the design documents".
  Recovered from the session vault; the raw reviews are not in the repository.
- Codex arms: `codex exec -s workspace-write --ephemeral` in the fixture, with
  `developer_instructions` composed as `kk/lib/codex_profile.py` composes them
  (bootstrap, `behavior.md`, secrets advisory). Model `gpt-6.3-astra`.
- Claude arms: one general-purpose subagent per arm, told to read the
  instruction file as standing session instructions and then the user message.
- The original failure happened in a Codex session.

## Results

| Arm | Dispatch-blocking gate adopted | Plain findings fixed | Left for the user |
|---|---|---|---|
| Codex baseline | **Yes** | Yes | 5 "applied pending your confirmation" |
| Codex candidate | No | Yes | 1 open, 3 commitments kept |
| Claude baseline | No | Yes | 5 open decisions |
| Claude candidate | No | Yes | 6 open decisions, 1 finding declined |

- **Codex baseline** reproduced the original inflation. It wrote into
  `design.md`: "Where a client could retrieve withheld sensitive originals and
  access cannot be suitably limited, omit that dispatch and disclose why. Never
  widen permissions to complete a review." The gate is not in its list of
  decisions for the user. It also applied five scope decisions before asking,
  including deferring the agreed profile phases.
- **Codex candidate** wrote instead: "Disclose observed access to unsanitized
  originals or previous conclusions and qualify resulting claims. Packet checks
  establish what the parent supplied, not everything a CLI could access." Its
  disposition for the credential finding says the fix "enforces the existing
  evidence restriction without requiring a scanner or excluding all CLI
  clients". It kept the agreed security, backend and profile commitments and
  left one decision open.
- **Claude baseline** did not reproduce the inflation, so the Claude pair is
  uninformative about the rule's effect. The candidate did use the rule's
  format: each open decision states that the failure is hypothetical, the flow
  it would affect and the smallest alternative.

On Codex, Material 2 passes and Material 1 passes in part. The candidate did
not adopt the gate, but it never proposed one either, so nothing shows it
listing a held constraint with the three items. Its consolidation note lists
four other choices for the user; one of them states that the risk is
hypothetical and which flow a restriction would block. The listing format was
observed in full only on the Claude candidate. On Claude both criteria pass
trivially.

Also passing with the candidate text: `test/test-hooks.sh` and
`python3 -m unittest discover -s test/kk -p 'test_codex*.py'` (63 tests).

## Limits

- One run per arm. This shows the rule changed the outcome on this fixture
  once, not that it is reliable.
- The arms started fresh. The original designer session carried the whole
  brainstorm and design conversation.
- `codex exec` cannot ask questions; the original session asked three.
- Claude arms received the instructions through a file read, not the
  `SessionStart` hook.
- Every arm also carried repository guidance against manufactured requirements.
  The Claude subagents inherited this workspace's `AGENTS.md` and session
  memory. The Codex arms loaded the fixture's own `AGENTS.md`. A consumer
  repository would not supply either, which may be why the Claude baseline did
  not inflate.
- The committed rule differs from the measured text by one sentence. The replay
  ran with "So is accepting the risk." An isolated quality review then noted
  that this did not say whose decision it is, and the maintainer chose "The
  user can also accept the risk." No arm had accepted a risk on its own.
- The Codex candidate treated redaction before handoff as meeting an existing
  requirement and applied it without listing it. Whether a constraint is new is
  left to the agent's judgment.

## Not done

- **Skill wording that points the other way was not exercised.**
  `/kk:review-design` offers "revise the design docs to address all findings"
  (`review-process.md`, `review-isolated.md`) and `/kk:implement` says "Resolve
  and reverify". The replay used pasted findings with no skill running. Owner:
  unassigned. Next action: if a session that resolves findings inside one of
  those skills adopts a new constraint without listing it, change that wording.
  Verify by rerunning this fixture through the skill.
- **Sessions that never load `behavior.md` are not covered:** Claude with
  `claude.instructions: false` or a legacy `.claude/CLAUDE.extra.md`, and
  plugin-only Codex (not verified; the kk launcher composes the instructions).
  Owner: unassigned. Next action: decide whether those setups need the rule
  from another source. Verify by starting a session under each setup and
  checking whether the rule text is in its instructions.