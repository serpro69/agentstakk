#!/usr/bin/env bash
# Test suite for codex configuration structure validation
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers.sh"

REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

EXPECTED_AGENTS=(architecture-reviewer behavior-reviewer code-reviewer design-reviewer eval-grader profile-resolver spec-reviewer)

# TOML is validated with the standard library's tomllib (Python 3.11+).
TOML_PYTHON=${KK_TEST_PYTHON:-python3}
if ! "$TOML_PYTHON" -I -c 'import tomllib' 2>/dev/null; then
  echo "test-codex-structure.sh needs Python 3.11+ for tomllib; set KK_TEST_PYTHON (found $("$TOML_PYTHON" -V 2>&1))" >&2
  exit 1
fi

validate_toml() {
  "$TOML_PYTHON" -I -c 'import sys, tomllib; tomllib.load(open(sys.argv[1], "rb"))' "$1"
}

# =============================================================================
# Section 1: Codex marketplace
# =============================================================================

log_section "Section 1: Codex marketplace"

log_test ".agents/plugins/marketplace.json exists and is valid JSON"
assert_file_exists "$REPO_ROOT/.agents/plugins/marketplace.json" "Codex marketplace exists"
codex_mp_json=$(cat "$REPO_ROOT/.agents/plugins/marketplace.json")
assert_json_valid "$codex_mp_json" "Codex marketplace is valid JSON"
assert_json_field "$codex_mp_json" '.name' "agentstakk" "Codex public marketplace ID"

log_test "marketplace.json has kk plugin pointing at kodex-plugin"
mp_path=$(echo "$codex_mp_json" | jq -r '.plugins[0].source.path')
assert_equals "./kodex-plugin" "$mp_path" "Codex marketplace plugin path"

log_test "The Codex skills plugin ships the standard security review"
assert_file_exists "$REPO_ROOT/kodex-plugin/skills/review-security/SKILL.md" "Codex entry for review-security"

log_test "The Codex skills plugin ships separate diff reviews with the isolated procedure"
for skill in review-code review-behavior; do
  assert_file_exists "$REPO_ROOT/kodex-plugin/skills/$skill/SKILL.md" "Codex entry for $skill"
  assert_file_exists "$REPO_ROOT/kodex-plugin/skills/$skill/shared-isolated-diff-review.md" \
    "Codex isolated procedure for $skill"
done

log_test "The standalone guard is installable beside the skills plugin"
jq -e '[.plugins[] | select(.name == "kk-guard")] | length == 1 and
  .[0].source == {source:"local",path:"./kodex-guard"} and .[0].policy.installation == "AVAILABLE"' \
  "$REPO_ROOT/.agents/plugins/marketplace.json" >/dev/null
jq -e '.name == "kk-guard" and (.version | type == "string")' \
  "$REPO_ROOT/kodex-guard/.codex-plugin/plugin.json" >/dev/null
# The handlers set no timeout. Codex before 0.173.0 ignores onFailure, so there a
# limit shorter than Codex's 600 seconds would only run a slow call sooner. Add
# one, as Claude's registration has, once kk requires Codex 0.173.0 or later.
# The interpreter is named by path: a bare bash would be whatever PATH finds first.
jq -e '
  (.hooks | keys) == ["PreToolUse"] and
  all(.hooks.PreToolUse[]; (.hooks | length) == 1 and .hooks[0].type == "command" and
    .hooks[0].onFailure == "block" and (.hooks[0] | has("timeout") | not) and
    (.hooks[0].command | startswith("/bin/bash \"$PLUGIN_ROOT/scripts/pretooluse-"))) and
  ([.hooks.PreToolUse[].matcher] | sort) ==
    (["Bash", "Edit|Write", "^mcp__[^[:space:]]+__capy_(execute|execute_file|batch_execute)$"] | sort)
' "$REPO_ROOT/kodex-guard/hooks/hooks.json" >/dev/null
log_pass "Guard ships only the three toolbox PreToolUse matchers, each run by /bin/bash and blocking on failure"

# =============================================================================
# Section 2: Codex config
# =============================================================================

log_section "Section 2: Codex config"

log_test "config.toml exists"
assert_file_exists "$REPO_ROOT/.codex/config.toml" "config.toml exists"

log_test "config.toml is valid TOML"
if validate_toml "$REPO_ROOT/.codex/config.toml"; then
  log_pass "config.toml parses as valid TOML"
else
  log_fail "config.toml is not valid TOML"
fi

# =============================================================================
# Section 3: Codex hooks
# =============================================================================

log_section "Section 3: Codex hooks"

log_test "hooks.json exists and is valid JSON"
assert_file_exists "$REPO_ROOT/.codex/hooks.json" "hooks.json exists"
hooks_json=$(cat "$REPO_ROOT/.codex/hooks.json")
assert_json_valid "$hooks_json" "hooks.json is valid JSON"

log_test "hooks.json has SessionStart and PreToolUse entries"
if echo "$hooks_json" | jq -e '.hooks.SessionStart' &>/dev/null; then
  log_pass "hooks.json has SessionStart"
else
  log_fail "hooks.json missing SessionStart"
fi
if echo "$hooks_json" | jq -e '.hooks.PreToolUse' &>/dev/null; then
  log_pass "hooks.json has PreToolUse"
else
  log_fail "hooks.json missing PreToolUse"
fi

capy_count=$(jq '[.hooks.PreToolUse[].hooks[] | select(.command | contains("capy codex-launch"))] | length' <<<"$hooks_json")
assert_equals "1" "$capy_count" "capy's existing PreToolUse entry is preserved"

# =============================================================================
# Section 4: Codex agents
# =============================================================================

log_section "Section 4: Codex agents"

log_test "All ${#EXPECTED_AGENTS[@]} agent TOML files exist"
for agent in "${EXPECTED_AGENTS[@]}"; do
  assert_file_exists "$REPO_ROOT/kk/baseline/codex/agents/$agent.toml" "Agent $agent.toml exists"
done

log_test "Agent TOML files parse cleanly"
for agent in "${EXPECTED_AGENTS[@]}"; do
  toml_file="$REPO_ROOT/kk/baseline/codex/agents/$agent.toml"
  if validate_toml "$toml_file"; then
    log_pass "Agent $agent.toml parses as valid TOML"
  else
    log_fail "Agent $agent.toml is not valid TOML"
  fi
done

log_test "No \${CLAUDE_PLUGIN_ROOT} literals in agent files"
if grep -r 'CLAUDE_PLUGIN_ROOT' "$REPO_ROOT/kk/baseline/codex/agents/" &>/dev/null; then
  log_fail "Found CLAUDE_PLUGIN_ROOT literals in kk/baseline/codex/agents/"
else
  log_pass "No CLAUDE_PLUGIN_ROOT literals in agent files"
fi

# =============================================================================
# Section 5: Codex rules
# =============================================================================

log_section "Section 5: Codex rules"

log_test "default.rules exists"
assert_file_exists "$REPO_ROOT/kk/baseline/codex/kk.rules" "default.rules exists"

log_test "default.rules identifies its generator and declaration"
rules_header=$(head -n 1 "$REPO_ROOT/kk/baseline/codex/kk.rules")
assert_equals '# GENERATED by scripts/generate-guard.sh from klaude-plugin/scripts/guard/guard-rules.json — do not edit.' \
  "$rules_header" "Rules have the generated-file header"

log_test "Generated native rules load in the available Codex CLI"
if command -v codex >/dev/null 2>&1; then
  log_info "$(codex --version)"
  for program in rm shred sudo su doas; do
    decision=$(codex execpolicy check --rules "$REPO_ROOT/kk/baseline/codex/kk.rules" -- "$program" -rf x)
    assert_json_field "$decision" '.decision' "forbidden" "$program is forbidden"
  done
  decision=$(codex execpolicy check --rules "$REPO_ROOT/kk/baseline/codex/kk.rules" -- ls -la)
  assert_json_field "$decision" '.matchedRules | length' "0" "ls has no rule match"
else
  log_skip "codex CLI unavailable; native rule parsing was not exercised"
fi

# =============================================================================
# Section 7: Root-level files
# =============================================================================

log_section "Section 7: Root-level files"

log_test "AGENTS.md exists at repo root"
assert_file_exists "$REPO_ROOT/AGENTS.md" "AGENTS.md exists"

# =============================================================================
# Summary
# =============================================================================

print_summary
