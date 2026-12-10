#!/usr/bin/env bash
# Test the released Codex guard adapters.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers.sh"

REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
fixture=$(create_temp_dir "codex-adapter-cases")
TEMP_DIRS+=("$fixture")

# =============================================================================
# Fixtures
# =============================================================================

# Install the guard plugin beside a disposable project.
make_project() {
  local root
  root=$(mktemp -d "$fixture/workspace.XXXXXXXX")
  git -C "$root" init -q
  mkdir -p "$root/.claude" "$root/home" "$root/sub"
  cp -R "$REPO_ROOT/kodex-guard" "$root.plugin"
  echo "$root"
}

# Codex hands the command to a shell it starts by absolute path, so the
# harness does too. ADAPTER_PATH, when set, is the PATH the hook inherits.
run_adapter() {
  local root=$1 adapter=$2 payload=$3 command
  command=$(jq -er --arg adapter "$adapter" '
    .hooks.PreToolUse[] | select(.matcher == ({
      bash:"Bash", patch:"Edit|Write", mcp:"^mcp__[^[:space:]]+__capy_(execute|execute_file|batch_execute)$"
    }[$adapter])) | .hooks[] | select(.type == "command") | .command
  ' "$root.plugin/hooks/hooks.json")
  set +e
  PRE_OUTPUT=$(cd -- "${4:-$root/sub}" && env -u KK_GUARD_PROJECT_CONFIG HOME="$root/home" \
    KK_GUARD_USER_CONFIG="$root/no-user-config" PATH="${ADAPTER_PATH:-$PATH}" \
    PLUGIN_ROOT="$root.plugin" "$BASH" -c "$command" <<<"$payload" 2>"$root/stderr")
  PRE_EXIT=$?
  set -e
  PRE_ERROR=$(cat "$root/stderr")
}

run_pretooluse() {
  run_adapter "$1" bash "$(jq -n --arg c "$2" --arg cwd "${3:-$1}" \
    '{tool_name: "Bash", cwd: $cwd, tool_input: {command: $c}}')"
}

assert_denied() {
  local needle="$1" message="$2"
  assert_equals "2" "$PRE_EXIT" "$message: exit code is 2"
  assert_not_equals "" "$PRE_ERROR" "$message: stderr names the reason"
  assert_json_valid "$PRE_OUTPUT" "$message: deny output is valid JSON"
  assert_json_field "$PRE_OUTPUT" '.hookSpecificOutput.permissionDecision' "deny" "$message: permissionDecision is deny"
  local reason
  reason=$(echo "$PRE_OUTPUT" | jq -r '.hookSpecificOutput.permissionDecisionReason')
  assert_equals "$reason" "$PRE_ERROR" "$message: stderr contains only the guard reason"
  if [[ "$reason" == *"$needle"* ]]; then
    log_pass "$message: reason mentions '$needle'"
  else
    log_fail "$message: reason should mention '$needle' (got: $reason)"
  fi
}

assert_allowed() {
  local message="$1"
  assert_equals "0" "$PRE_EXIT" "$message: exit code is 0"
  assert_equals "" "$PRE_OUTPUT" "$message: no stdout (pass-through)"
  assert_equals "" "$PRE_ERROR" "$message: no stderr (pass-through)"
}

# =============================================================================
# Section 3: pretooluse-bash.sh
# =============================================================================

project_root=$(make_project)

log_section "Section 3: pretooluse-bash.sh"

log_test "Shared guard applies"
run_pretooluse "$project_root" "cat .env"
assert_denied "kk guard: secrets" "secrets"
run_pretooluse "$project_root" "grep -r secret .terraform/"
assert_denied ".terraform" "denylist terraform"

log_test "Safe command passes through"
run_pretooluse "$project_root" "ls /tmp"
assert_allowed "safe command"

log_test "HTTP commands are left to capy's own hooks"
run_pretooluse "$project_root" "curl -s https://example.com"
assert_allowed "curl"

# =============================================================================
# Section 4: shared guard channels and failure boundaries
# =============================================================================

log_section "Section 4: shared guard channels and failure boundaries"

log_test "Subdirectory Bash cwd retains the project policy anchor"
run_pretooluse "$project_root" "cat ../.env" "$project_root/sub"
assert_denied "kk guard: secrets" "subdirectory secret"
run_pretooluse "$project_root" "cat ../README.md" "$project_root/sub"
assert_allowed "subdirectory ordinary read"

log_test "Former substring false positives are allowed"
for command in 'cat .env.example' 'cat build/out.txt' "find . -not -path './.git/*'"; do
  run_pretooluse "$project_root" "$command"
  assert_allowed "$command"
done

patch_payload() {
  jq -n --arg cwd "$1/sub" --arg patch "$2" \
    '{tool_name: "apply_patch", cwd: $cwd, tool_input: {command: $patch}}'
}

log_test "Patch checks secrets, ordinary edits and selfmod from a subdirectory"
run_adapter "$project_root" patch "$(patch_payload "$project_root" $'*** Begin Patch\n*** Update File: ../.env\n@@\n-a\n+b\n*** End Patch')"
assert_denied "kk guard: secrets" "patch secret"
safe_patch=$(patch_payload "$project_root" $'*** Begin Patch\n*** Add File: src/a.py\n+print(1)\n*** End Patch')
run_adapter "$project_root" patch "$safe_patch"
assert_allowed "patch ordinary edit"
run_adapter "$project_root" patch "$(patch_payload "$project_root" $'*** Begin Patch\n*** Update File: ../.codex/hooks.json\n@@\n-a\n+b\n*** End Patch')"
assert_denied "kk guard: selfmod" "patch selfmod"

log_test "Patch deletion outside temporary roots reports only the policy denial"
# Payloads are inspected, never applied; the target need not exist.
run_adapter "$project_root" patch "$(patch_payload "$project_root" $'*** Begin Patch\n*** Delete File: /work/guard-project/src/old.py\n*** End Patch')"
assert_denied "filesystem: apply_patch deletes a file" "patch deletion"

log_test "MCP code uses the project root independently of hook cwd"
mcp_payload=$(jq -n --arg cwd "$project_root/sub" '{tool_name:"mcp__custom__capy_execute", cwd:$cwd, tool_input:{language:"shell",code:"cat .env"}}')
run_adapter "$project_root" mcp "$mcp_payload"
assert_denied "kk guard: secrets" "MCP secret"
safe_mcp=$(jq '.tool_input.code = "go test ./..."' <<<"$mcp_payload")
run_adapter "$project_root" mcp "$safe_mcp"
assert_allowed "MCP ordinary command"
run_adapter "$project_root" mcp "$(jq '.tool_name = "mcp__custom__capy_execute_file" | .tool_input.path = ".env"' <<<"$safe_mcp")"
assert_denied "kk guard: secrets" "MCP file input"
run_adapter "$project_root" mcp "$(jq '.tool_name = "mcp__custom__capy_batch_execute" | .tool_input = {commands:[{command:"ls"},{command:"cat .env"}]}' <<<"$safe_mcp")"
assert_denied "kk guard: secrets" "MCP later batch command"

safe_bash=$(jq -n --arg cwd "$project_root" '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"ls"}}')
log_test "All adapters fail closed without a working interpreter"
for adapter in bash patch mcp; do
  case "$adapter" in
    bash) payload="$safe_bash" ;;
    patch) payload="$safe_patch" ;;
    mcp) payload="$safe_mcp" ;;
  esac
  KK_GUARD_INTERPRETERS=/nonexistent run_adapter "$project_root" "$adapter" "$payload"
  assert_denied "kk guard: failure" "$adapter bad interpreter"
  run_adapter "$project_root" "$adapter" 'not JSON'
  assert_denied "kk guard: failure" "$adapter malformed payload"
done

log_test "Raw NUL bytes stay invalid through the Bash adapter"
set +e
scripts="$project_root.plugin/scripts"
PRE_OUTPUT=$({ printf '%s' "$safe_bash"; printf '\0'; } | \
  (cd "$project_root/sub" && bash "$scripts/pretooluse-bash.sh") 2>"$project_root/stderr")
PRE_EXIT=$?
set -e
PRE_ERROR=$(cat "$project_root/stderr")
assert_denied "kk guard: failure" "raw NUL"

log_test "Missing wrapper and closed stdin block in every adapter"
missing_root=$(make_project)
mv "$missing_root.plugin/scripts/guard/guard.sh" "$missing_root/guard.saved"
for adapter in bash patch mcp; do
  run_adapter "$missing_root" "$adapter" "$safe_bash"
  assert_equals "2" "$PRE_EXIT" "$adapter missing wrapper exits 2"
  assert_not_equals "" "$PRE_ERROR" "$adapter missing wrapper has stderr"
  if [[ "$PRE_ERROR" == *"adapter could not run; nothing was executed; repair the hook"* ]]; then
    log_pass "$adapter missing wrapper reports adapter failure"
  else
    log_fail "$adapter missing wrapper should report adapter failure"
  fi
  set +e
  (cd "$project_root/sub" && bash "$scripts/pretooluse-$adapter.sh") <&- >"$project_root/out" 2>"$project_root/stderr"
  status=$?
  set -e
  assert_equals "2" "$status" "$adapter closed stdin exits 2"
  assert_not_equals "" "$(cat "$project_root/stderr")" "$adapter closed stdin has stderr"
  if [[ "$(cat "$project_root/stderr")" == *"adapter could not run; nothing was executed; repair the hook"* ]]; then
    log_pass "$adapter closed stdin reports adapter failure"
  else
    log_fail "$adapter closed stdin should report adapter failure"
  fi
done

log_section "Utilities are not taken from PATH"

log_test "The utility resolver is identical in guard.sh and workspace.sh"
resolver_block() {
  sed -n '/^# BEGIN kk-utility-resolve$/,/^# END kk-utility-resolve$/p' "$1"
}
wrapper_block=$(resolver_block "$REPO_ROOT/klaude-plugin/scripts/guard/guard.sh")
assert_not_equals "" "$wrapper_block" "guard.sh has the resolver block"
assert_equals "$wrapper_block" "$(resolver_block "$REPO_ROOT/kodex-guard/scripts/workspace.sh")" \
  "Edit the kk-utility-resolve block identically in guard.sh and workspace.sh"

# What PATH finds first runs with the hook's rights, and a project directory on
# PATH, such as an activated virtual environment, is the agent's to write. Each
# stand-in records its run and answers the way that lets the call through.
planted="$fixture/planted"
mkdir "$planted" "$fixture/empty-path"
for utility in bash git jq cat grep mktemp rm dirname; do
  printf '#!/bin/sh\necho %s >>%q\nexit 0\n' "$utility" "$fixture/planted.log" >"$planted/$utility"
  chmod +x "$planted/$utility"
done
host_utilities=yes
[[ -x /bin/bash ]] || host_utilities=
for utility in git cat grep mktemp rm; do
  if [[ ! -x /usr/bin/$utility && ! -x /bin/$utility ]]; then host_utilities=; fi
done
host_jq=
for directory in /usr/bin /bin /opt/homebrew/bin /usr/local/bin; do
  if [[ -x $directory/jq ]]; then host_jq=yes; fi
done
secret_patch=$(patch_payload "$project_root" $'*** Begin Patch\n*** Update File: ../.env\n@@\n-a\n+b\n*** End Patch')

log_test "Stand-ins first on PATH do not run and do not change the answer"
if [[ -z $host_utilities || -z $host_jq ]]; then
  log_skip "host lacks a utility in the directories searched before PATH, so PATH supplies it"
else
  : >"$fixture/planted.log"
  ADAPTER_PATH="$planted:$PATH" run_pretooluse "$project_root" "cat .env"
  assert_denied "kk guard: secrets" "planted utilities, Bash secret"
  ADAPTER_PATH="$planted:$PATH" run_adapter "$project_root" patch "$secret_patch"
  assert_denied "kk guard: secrets" "planted utilities, patch secret"
  ADAPTER_PATH="$planted:$PATH" run_adapter "$project_root" mcp "$(jq '.tool_input.code = "cat .env"' <<<"$safe_mcp")"
  assert_denied "kk guard: secrets" "planted utilities, MCP secret"
  assert_equals "" "$(cat "$fixture/planted.log")" "No planted utility ran"
fi

# A lookup that still went through PATH would fail here, whichever utility it
# names. The interpreter is given by path: this host's may be only on PATH. A
# caller's own override is kept when it is one absolute path.
log_test "The adapters need nothing from PATH"
path_free_python=${KK_GUARD_INTERPRETERS:-}
if [[ $path_free_python != /* || $path_free_python == *[[:space:]]* ]]; then
  path_free_python=
  for name in "${KK_GUARD_TEST_PYTHON:-python3}" python3.14 python3.13 python3.12 python3.11; do
    candidate=$(command -v "$name" || true)
    if [[ $candidate == /* ]] && "$candidate" -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
      path_free_python=$candidate
      break
    fi
  done
fi
if [[ -z $host_utilities || -z $host_jq || -z $path_free_python ]]; then
  log_skip "host lacks a utility in the directories searched before PATH, or a Python 3.11+ (set KK_GUARD_TEST_PYTHON)"
else
  run_path_free() {
    ADAPTER_PATH="$fixture/empty-path" KK_GUARD_INTERPRETERS="$path_free_python" "$@"
  }
  run_path_free run_pretooluse "$project_root" "cat .env"
  assert_denied "kk guard: secrets" "empty PATH, Bash secret"
  run_path_free run_pretooluse "$project_root" "ls /tmp"
  assert_allowed "empty PATH, Bash safe command"
  run_path_free run_adapter "$project_root" patch "$safe_patch"
  assert_allowed "empty PATH, patch ordinary edit"
  run_path_free run_adapter "$project_root" mcp "$safe_mcp"
  assert_allowed "empty PATH, MCP ordinary command"
fi

# macOS before 15 has jq only in a Homebrew directory. The copy's standard
# directories are absent and its package directory holds a jq that records its
# run, as does another jq first on PATH. The wrapper needs jq for a denial.
log_test "The guard takes jq from a package directory before PATH"
package_root=$(make_project)
mkdir "$fixture/package-bin" "$fixture/path-jq"
for script in scripts/workspace.sh scripts/guard/guard.sh; do
  sed -e "s|^standard_dirs=.*|standard_dirs=($fixture/absent)|" \
    -e "s|^package_dirs=.*|package_dirs=($fixture/package-bin)|" \
    "$REPO_ROOT/kodex-guard/$script" >"$package_root.plugin/$script"
  assert_equals "1" "$(grep -c "^package_dirs=($fixture/package-bin)$" "$package_root.plugin/$script" || true)" \
    "The copy's $script searches the test package directory"
done
for directory in package-bin path-jq; do
  printf '#!/bin/sh\necho %s >>%q\nexec %q "$@"\n' "$directory" "$fixture/jq-order.log" "$(command -v jq)" \
    >"$fixture/$directory/jq"
  chmod +x "$fixture/$directory/jq"
done
: >"$fixture/jq-order.log"
ADAPTER_PATH="$fixture/path-jq:$PATH" run_pretooluse "$package_root" "cat .env"
assert_denied "kk guard: secrets" "package directory jq"
assert_equals "package-bin" "$(sort -u "$fixture/jq-order.log")" "Only the package directory's jq ran"

log_section "Plugin workspace selection"
other=$(make_project)
mkdir "$other/sub/protected"
touch "$other/sub/only-in-other.txt"
jq -n --arg glob "/$other/sub/protected/**" '{version:1,secrets:[$glob]}' >"$project_root/.claude/kk-guard.json"
printf '%s\n' '{"version":1,"secrets":["./**/only-in-other.txt"]}' >"$other/.claude/kk-guard.json"
run_pretooluse "$project_root" "cat protected/fixture.txt" "$other/sub"
assert_denied "protected" "Bash resolves operands in the other repo using the launch repo's policy"
run_pretooluse "$project_root" "cat only-in-other.txt" "$other/sub"
assert_allowed "The operand repo does not supply project policy"
run_adapter "$project_root" patch "$(patch_payload "$other" $'*** Begin Patch\n*** Add File: protected/fixture.txt\n+test\n*** End Patch')"
assert_denied "protected" "Patch uses launch policy and payload cwd"
run_adapter "$project_root" mcp "$(jq -nc --arg cwd "$other/sub" \
  '{tool_name:"mcp__test__capy_execute",cwd:$cwd,tool_input:{cwd:$cwd,language:"shell",code:"cat protected/fixture.txt"}}')"
assert_denied "protected" "Capy uses launch policy and the requested operand directory"

plain="$fixture/plain"
mkdir -p "$plain/.claude"
touch "$plain/plain-marker.txt"
printf '%s\n' '{"version":1,"secrets":["./**/plain-marker.txt"]}' >"$plain/.claude/kk-guard.json"
run_adapter "$project_root" bash "$(jq -nc --arg cwd "$plain" \
  '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"cat plain-marker.txt"}}')" "$plain"
assert_denied "plain-marker.txt" "Outside Git the launch directory anchors policy"
invalid="$fixture/invalid-worktree"
mkdir "$invalid"
printf 'gitdir: ./missing-metadata\n' >"$invalid/.git"
run_adapter "$project_root" bash "$safe_bash" "$invalid"
assert_equals "2" "$PRE_EXIT" "Indeterminate Git workspace fails closed"
assert_output_contains "could not run" "cat '$project_root/stderr'" "Indeterminate workspace is reported as an adapter failure"

# The repository's own configuration is the agent's to write, and Git reports
# the directory a core.worktree there names as the top level (#240).
log_test "A core.worktree setting cannot move the workspace"
moved=$(make_project)
touch "$moved/moved-marker.txt"
printf '%s\n' '{"version":1,"secrets":["./**/moved-marker.txt"]}' >"$moved/.claude/kk-guard.json"
moved_read=$(jq -nc --arg cwd "$moved" '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"cat moved-marker.txt"}}')
run_adapter "$project_root" bash "$moved_read" "$moved"
assert_denied "moved-marker.txt" "Without the setting the project's policy applies"
for target in "$other" "$fixture"; do
  git -C "$moved" config core.worktree "$target"
  run_adapter "$project_root" bash "$moved_read" "$moved"
  assert_equals "2" "$PRE_EXIT" "core.worktree naming $target fails closed"
  assert_output_contains "a core.worktree setting" "cat '$project_root/stderr'" "core.worktree naming $target is named as the cause"
done
git -C "$moved" config --unset core.worktree

log_test "A .git directory that is not a repository leaves the enclosing one in charge"
mkdir -p "$moved/vendor/.git"
run_adapter "$project_root" bash "$(jq -nc --arg cwd "$moved/vendor" \
  '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"cat ../moved-marker.txt"}}')" "$moved/vendor"
assert_denied "moved-marker.txt" "Git and the adapters pass over an empty .git"

log_test "core.worktree cannot name a directory whose .git Git passes over"
mkdir -p "$moved/decoy/.git"
printf 'ref: refs/heads/main\n' >"$moved/decoy/.git/HEAD"
git -C "$moved" config core.worktree "$moved/decoy"
run_adapter "$project_root" bash "$(jq -nc --arg cwd "$moved/decoy" \
  '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"cat ../moved-marker.txt"}}')" "$moved/decoy"
assert_equals "2" "$PRE_EXIT" "A decoy .git with only a HEAD fails closed"
assert_output_contains "a core.worktree setting" "cat '$project_root/stderr'" "The decoy is reported as a core.worktree move"
git -C "$moved" config --unset core.worktree

log_test "A submodule's own core.worktree still names its checkout"
mkdir "$moved/.git/modules"
git init -q --separate-git-dir "$moved/.git/modules/nested" "$moved/nested"
git -C "$moved/nested" config core.worktree ../../../nested
mkdir "$moved/nested/.claude"
touch "$moved/nested/nested-marker.txt"
printf '%s\n' '{"version":1,"secrets":["./**/nested-marker.txt"]}' >"$moved/nested/.claude/kk-guard.json"
run_adapter "$project_root" bash "$(jq -nc --arg cwd "$moved/nested" \
  '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"cat nested-marker.txt"}}')" "$moved/nested"
assert_denied "nested-marker.txt" "The submodule's policy applies"
# Git drops a CR at the end of a .git file's line, as a Windows checkout writes it.
printf 'gitdir: ../.git/modules/nested\r\n' >"$moved/nested/.git"
run_adapter "$project_root" bash "$(jq -nc --arg cwd "$moved/nested" \
  '{tool_name:"Bash",cwd:$cwd,tool_input:{command:"cat nested-marker.txt"}}')" "$moved/nested"
assert_denied "nested-marker.txt" "A .git file ending in CRLF still names the submodule"
if [[ -e "$project_root.plugin/scripts/guard/__pycache__" ]]; then
  log_fail "Running the plugin modified its guard bundle"
else
  log_pass "Hook execution left the plugin bundle free of bytecode"
fi

# =============================================================================
# Summary
# =============================================================================

print_summary
