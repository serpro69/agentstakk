# Try It

Open a terminal in your project. With a machine installation, run `kk claude` or `kk codex`. With a plugin-only installation, run `claude` or `codex` directly. The examples below use Claude Code’s `/kk:` syntax. In Codex, use `$kk:design`, `$kk:implement` and so on.

For an optional conversation first, use `/kk:brainstorm` to explore a technical idea or decision. The interview adapts to what you need to decide and ends with a chat-only recap of decisions, rationale, and open assumptions. It creates no files and does not start another workflow automatically. Request `/kk:design` when you want written planning.

1. **Write a plan.** Type `/kk:design` and describe a feature you want to build. Claude will ask refinement questions and confirm decisions, then produce design docs, an implementation plan, and a task list in `docs/feat/wip/`.

2. **Review the design.** Run `/kk:review-design your-feature` to catch gaps before writing code.

3. **Build it.** Ask `/kk:implement` to work on the next task or finish the feature. It tests each change and selects the relevant reviews. At the end of the plan it verifies the whole feature.

## Review a change on demand

You can start here if you already have a Git change. Choose the question you need answered.

- `/kk:review-code` checks implementation quality, including reliability and security patterns.
- `/kk:review-behavior` traces outcomes and compatibility through callers.
- `/kk:review-security` checks access controls and how sensitive data moves between components.

For independent review of the last three commits, try `/kk:review-behavior --isolated HEAD~3..HEAD` in Claude Code or `$kk:review-behavior --isolated HEAD~3..HEAD` in Codex. With [plugin-only Codex](plugin-only.md#codex), omit the flag to review in session. The [skills guide](../user-guide/skills.md#choose-a-review) explains how to migrate a combined review.

## What Just Happened?

The planning and implementation loop passes artifacts between skills. Optional brainstorming supplies conversation context:

| Skill | Input | Output |
|-------|-------|--------|
| `/kk:brainstorm` (optional) | A technical idea or decision | Chat recap; no files |
| `/kk:design` | Your idea, optionally with a brainstorm recap | `design.md`, `implementation.md`, `tasks.md` |
| `/kk:review-design` | Design docs | Review findings, gap analysis |
| `/kk:implement` | Task list | Code changes, review checkpoints |
| `/kk:review-code` | Git change | Quality findings |
| `/kk:review-behavior` | Git change and relevant contracts | Behavior and compatibility findings |
| `/kk:review-security` | Git change and relevant policies | Security and privacy findings |
| `/kk:review-spec` | Implementation and feature plan | Conformance findings |
| `/kk:test` | Code changes | Test files, coverage report |
| `/kk:document` | All of the above | Updated `architecture.md`, ADRs |

## Next Steps

- [Skills](../user-guide/skills.md) — learn what each skill does in detail
- [Profiles](../user-guide/profiles.md) — understand language-specific behavior
- [Configuration](../user-guide/configuration.md) — customize for your workflow
