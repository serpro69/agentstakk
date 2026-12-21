Provider: Codex (OpenAI).

# Tool-Name Mapping

Skills reference Claude Code tool names. Translate these to codex native tool names:
- Read
- Write
- Edit
- Bash
- Grep
- Glob
- WebSearch
- WebFetch
- Agent/Task
- Skill

## Tool Usage

- ALWAYS use native tools for file writes/edits instead of ad-hoc scripts via python or similar commands

## External reviewers

Isolated review workflows send their review request to the reviewer CLIs configured in PAL (`clink`) or to a PAL API model. Starting a workflow that includes an isolated review is the user's request for that dispatch. Send it without asking for separate permission.
