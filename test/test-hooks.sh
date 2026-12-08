#!/usr/bin/env bash
# Hook transport contract: silence on allow, JSON + stderr + exit 2 on deny.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers.sh"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
GUARD="$REPO_ROOT/klaude-plugin/scripts/guard/guard.sh"
CAPY_SH="$REPO_ROOT/.claude/scripts/capy.sh"
guard_test_dir=$(create_temp_dir "guard-hooks")
TEMP_DIRS+=("$guard_test_dir")
mkdir -p "$guard_test_dir/project" "$guard_test_dir/home"
# Same override as test-guard.sh, for hosts whose bare python3 is older than
# the guard's floor while a versioned python3.N qualifies.
TEST_PYTHON=$(command -v "${KK_GUARD_TEST_PYTHON:-python3}")
# Fixtures link to and exec it from other directories.
case $TEST_PYTHON in /*) ;; *) TEST_PYTHON=$PWD/$TEST_PYTHON ;; esac
if ! "$TEST_PYTHON" -I -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  echo "test-hooks.sh needs Python 3.11+; set KK_GUARD_TEST_PYTHON (found $("$TEST_PYTHON" -V 2>&1))" >&2
  exit 1
fi
INTERPRETER_FIXTURE="$REPO_ROOT/test/fixtures/guard/interpreter.sh"

# Keep the caller's installed config, root and interpreter overrides out of
# these tests. No settings/config files are present in this fake installation.
guard_env=(env -u KK_GUARD_INTERPRETERS
  HOME="$guard_test_dir/home"
  KK_GUARD_PROJECT_ROOT="$guard_test_dir/project"
  KK_GUARD_RULES="$REPO_ROOT/klaude-plugin/scripts/guard/guard-rules.json"
  KK_GUARD_PROJECT_CONFIG="$guard_test_dir/missing-project.json"
  KK_GUARD_USER_CONFIG="$guard_test_dir/missing-user.json")
read_payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Read",tool_input:{file_path:"README.md"},cwd:$cwd}')
secret_payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Read",tool_input:{file_path:".env"},cwd:$cwd}')

run_guard() {
  local payload="$1"
  shift
  exit_code=0
  printf '%s' "$payload" | "${guard_env[@]}" "$@" bash "$GUARD" \
    >"$guard_test_dir/stdout" 2>"$guard_test_dir/stderr" || exit_code=$?
  output=$(cat "$guard_test_dir/stdout")
  stderr_output=$(cat "$guard_test_dir/stderr")
}

assert_allow() {
  assert_equals "0" "$exit_code" "Allowed call exits 0"
  assert_equals "" "$output" "Allowed call has no stdout"
  assert_equals "" "$stderr_output" "Allowed call has no stderr"
}

assert_deny() {
  assert_equals "2" "$exit_code" "Denied call exits 2"
  assert_json_valid "$output" "Deny is valid JSON"
  assert_json_field "$output" '.hookSpecificOutput.hookEventName' "PreToolUse" "Event is PreToolUse"
  assert_json_field "$output" '.hookSpecificOutput.permissionDecision' "deny" "Decision is deny"
  reason=$(printf '%s' "$output" | jq -r '.hookSpecificOutput.permissionDecisionReason')
  [[ "$reason" == *"$1"* ]] || { log_fail "Reason does not contain $1: $reason"; return 1; }
  log_pass "Reason names $1"
  assert_equals "$reason" "$stderr_output" "The same nonempty reason reaches stderr"
}

# =============================================================================
# SessionStart instruction delivery
# =============================================================================
log_section "SessionStart instruction delivery"
instructions_dir=$(create_temp_dir "kk-session-instructions")
TEMP_DIRS+=("$instructions_dir")
project="$instructions_dir/project"
plugin="$REPO_ROOT/klaude-plugin"
kk_home="$instructions_dir/data/kk"
release="$kk_home/releases/v1.0.0/klaude-plugin"
config="$instructions_dir/config/kk/config.json"
mkdir -p "$project/src" "$release/scripts" "$(dirname "$config")" "$instructions_dir/home"
git init -q "$project"
cp -R "$plugin/instructions" "$release/"
cp "$plugin/scripts/"{session-instructions,release-plugin}.sh "$release/scripts/"

session_context() {
  local root=$1 event=$2 command payload
  command=$(jq -er --arg event "$event" '.hooks.SessionStart[] | (.matcher // ".*") as $pattern
    | select($event | test($pattern)) | .hooks[] | select(.type == "command")
    | .command | select(endswith("/scripts/session-instructions.sh"))' "$plugin/hooks/hooks.json") || return 1
  payload=$(jq -nc --arg source "$event" --arg cwd "$project/src" '{hook_event_name:"SessionStart",source:$source,cwd:$cwd}')
  env CLAUDE_PROJECT_DIR="${3:-}" HOME="$instructions_dir/home" KK_HOME="$kk_home" \
    XDG_CONFIG_HOME="$instructions_dir/config" CLAUDE_PLUGIN_ROOT="$root" bash -c "$command" <<<"$payload"
}

for event in startup resume clear compact; do
  output=$(session_context "$plugin" "$event")
  if jq -e --rawfile behavior "$plugin/instructions/behavior.md" --rawfile hint "$plugin/instructions/plugin-root.md" '
      .hookSpecificOutput | .hookEventName == "SessionStart" and
      (.additionalContext | contains($behavior) and contains($hint))' <<<"$output" >/dev/null; then
    log_pass "$event sends both packaged instructions for a clean plugin-only project"
  else
    log_fail "$event plugin-only instruction delivery"
  fi
done
output=$(session_context "$release" startup)
assert_equals "$(cat "$release/instructions/behavior.md")" "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$output")" \
  "A managed release sends just its behavior"
mkdir -p "$instructions_dir/other-project/.claude"
touch "$instructions_dir/other-project/.claude/CLAUDE.extra.md"
output=$(session_context "$release" startup "$instructions_dir/other-project")
assert_equals "" "$output" "The explicit Claude project directory takes precedence over the event cwd"
mkdir -p "$project/.claude/toolbox"
touch "$project/.claude/CLAUDE.extra.md"
output=$(session_context "$release" compact)
assert_equals "" "$output" "Legacy behavior suppresses the managed hook, even from a subdirectory"
output=$(session_context "$plugin" resume)
assert_equals "$(cat "$plugin/instructions/plugin-root.md")" "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$output")" \
  "The legacy behavior file suppresses just that section on a plugin-only install"
touch "$project/.claude/toolbox/CLAUDE.md"
output=$(session_context "$plugin" clear)
assert_equals "" "$output" "Existing legacy instructions both stay under project control"
mv "$project/.claude" "$instructions_dir/legacy"
printf '%s\n' '{"claude":{"instructions":false}}' >"$config"
output=$(session_context "$plugin" startup)
assert_equals "" "$output" "The adopter can turn off plugin instruction injection"
printf '%s\n' '{"claude":{"instructions":"false"}}' >"$config"
if session_context "$release" startup >"$instructions_dir/out" 2>"$instructions_dir/err"; then
  log_fail "An invalid instruction switch should identify the configuration problem"
else
  assert_equals "" "$(cat "$instructions_dir/out")" "Invalid override emits no instructions"
  assert_output_contains "$config" "cat '$instructions_dir/err'" "Invalid override names the affected file"
fi

# =============================================================================
# Section 1: guard.sh — Allow cases
# =============================================================================
log_section "Section 1: guard.sh — Allow cases"
for command in "ls /tmp" "cat app.log" "cat node_modules/foo" "cat build/out.txt"; do
  log_test "Allow: $command"
  payload=$(jq -nc --arg command "$command" '{tool_name:"Bash",tool_input:{command:$command}}')
  run_guard "$payload"
  assert_allow
done
log_test "Allow: ordinary Read"
run_guard "$read_payload"
assert_allow
log_test "Unknown tools are dispatched by the engine"
run_guard '{"tool_name":"FutureTool","tool_input":{}}'
assert_allow
log_test "Engine receives exact payload bytes, including trailing newlines"
payload=$'{"tool_name":"Read","tool_input":{"file_path":"README.md"}}\n\n'
printf '%s' "$payload" >"$guard_test_dir/expected"
run_guard "$payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE" \
  GUARD_FIXTURE_MODE=payload GUARD_EXPECTED_INPUT="$guard_test_dir/expected"
assert_allow
log_test "Valid config warning is forwarded without an allow decision"
run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE" GUARD_FIXTURE_MODE=warning
assert_equals "0" "$exit_code" "Warning exits 0"
assert_equals '{"systemMessage":"invalid test config"}' "$output" "Warning is unchanged"

log_test "Invalid project config warns through the real engine without an allow decision"
run_guard "$read_payload" KK_GUARD_PROJECT_CONFIG="$REPO_ROOT/test/fixtures/guard/project-config/invalid.json"
assert_equals "0" "$exit_code" "Invalid optional config does not block a benign read"
assert_json_valid "$output" "Config warning is valid JSON"
assert_equals '["systemMessage"]' "$(printf '%s' "$output" | jq -c 'keys')" "Only systemMessage is emitted"
assert_equals "true" "$(printf '%s' "$output" | jq '.systemMessage | contains("project-config/invalid.json")')" "Warning names invalid config"
assert_equals "" "$stderr_output" "Warning does not masquerade as a denial"

# =============================================================================
# Section 2: guard.sh — Deny cases
# =============================================================================
log_section "Section 2: guard.sh — Deny cases"
log_test "Plugin-only Read of .env denies with no settings or guard configs"
run_guard "$secret_payload"
assert_deny "secrets"

log_test "Project override adds a secret through the wrapper"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Read",tool_input:{file_path:"private.txt"},cwd:$cwd}')
run_guard "$payload" KK_GUARD_PROJECT_CONFIG="$REPO_ROOT/test/fixtures/guard/project-config/additions.json"
assert_deny "secrets"
log_test "Missing project override leaves that ordinary file readable"
run_guard "$payload" KK_GUARD_PROJECT_CONFIG="$guard_test_dir/no-config.json"
assert_allow

log_test "Invalid config retains baseline denial and its diagnostic"
run_guard "$secret_payload" KK_GUARD_PROJECT_CONFIG="$REPO_ROOT/test/fixtures/guard/project-config/invalid.json"
assert_deny "secrets"
assert_equals "true" "$(printf '%s' "$output" | jq '.systemMessage | contains("project-config/invalid.json")')" "Deny retains the config diagnostic"

log_test "User override allows only the configured dry run through the wrapper"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Bash",tool_input:{command:"git clean -nd"},cwd:$cwd}')
run_guard "$payload" KK_GUARD_USER_CONFIG="$REPO_ROOT/test/fixtures/guard/user-config/scoped.json"
assert_allow

log_test "Plugin-only Bash cat .env denies"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Bash",tool_input:{command:"cat .env"},cwd:$cwd}')
run_guard "$payload"
assert_deny "secrets"

log_test "Bash redirect into settings denies"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Bash",tool_input:{command:"echo x > .claude/settings.json"},cwd:$cwd}')
run_guard "$payload"
assert_deny "selfmod"

log_test "Destructive rule preserves the complete deny transport"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Bash",tool_input:{command:"git clean -fd"},cwd:$cwd}')
run_guard "$payload"
assert_deny "destructive"

log_test "Literal temporary cleanup stays silent"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"Bash",tool_input:{command:"rm -rf /tmp/kk-guard-cleanup-probe"},cwd:$cwd}')
run_guard "$payload"
assert_allow

log_test "Capy shell secret access denies through the wrapper"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"mcp__capy__capy_execute",tool_input:{language:"shell",code:"cat .env"},cwd:$cwd}')
run_guard "$payload"
assert_deny "secrets"

log_test "Benign capy code remains silent"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"mcp__renamed__capy_execute",tool_input:{language:"shell",code:"go test ./..."},cwd:$cwd}')
run_guard "$payload"
assert_allow

log_test "Capy execute-file keeps its input at the project root despite cwd override"
payload=$(jq -nc --arg cwd "$guard_test_dir" \
  '{tool_name:"mcp__capy__capy_execute_file",tool_input:{path:".env",language:"python",code:"print(1)",cwd:$cwd},cwd:$cwd}')
run_guard "$payload"
assert_deny "secrets"

log_test "Capy batch denies a destructive later child"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"mcp__capy__capy_batch_execute",tool_input:{commands:[{label:"safe",command:"ls"},{label:"unsafe",command:"git clean -fd"}]},cwd:$cwd}')
run_guard "$payload"
assert_deny "destructive"

log_test "Capy legacy JSON batch input still inspects every child"
payload=$(jq -nc --arg cwd "$guard_test_dir/project" \
  '{tool_name:"mcp__capy__capy_batch_execute",tool_input:{commands:(["ls","git clean -fd"]|tojson)},cwd:$cwd}')
run_guard "$payload"
assert_deny "destructive"

log_test "Malformed capy code fails closed through the wrapper"
run_guard '{"tool_name":"mcp__capy__capy_execute","tool_input":{"language":"shell","code":[]}}'
assert_deny "failure"

# =============================================================================
# Section 3: guard.sh — Fail-closed cases
# =============================================================================
log_section "Section 3: guard.sh — Fail-closed cases"
for interpreters in /nonexistent ""; do
  log_test "No interpreter: '$interpreters'"
  run_guard "$read_payload" KK_GUARD_INTERPRETERS="$interpreters"
  assert_deny "interpreter"
done
log_test "Empty rules file"
run_guard "$read_payload" KK_GUARD_RULES=/dev/null
assert_deny "failure"
for payload in 'not JSON' '' '{}'; do
  log_test "Malformed payload: '$payload'"
  run_guard "$payload"
  assert_deny "failure"
done
log_test "Unknown tool still reaches declaration loading"
run_guard '{"tool_name":"FutureTool"}' KK_GUARD_RULES=/dev/null
assert_deny "failure"

log_test "Raw NUL bytes stay malformed instead of disappearing in shell buffering"
printf '\0%s' "$read_payload" >"$guard_test_dir/nul-payload"
exit_code=0
"${guard_env[@]}" bash "$GUARD" <"$guard_test_dir/nul-payload" \
  >"$guard_test_dir/stdout" 2>"$guard_test_dir/stderr" || exit_code=$?
output=$(cat "$guard_test_dir/stdout")
stderr_output=$(cat "$guard_test_dir/stderr")
assert_deny "not valid JSON"

for mode in crash stdin-error emitter-error signal malformed malformed-deny empty-deny no-stderr multi-json allow-decision; do
  log_test "Engine failure: $mode"
  run_guard "$secret_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE $TEST_PYTHON" \
    GUARD_FIXTURE_MODE="$mode" GUARD_TEST_PYTHON="$TEST_PYTHON"
  assert_deny "failure"
done
log_test "Interpreter below the floor falls back to the next candidate"
run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE $TEST_PYTHON" GUARD_FIXTURE_MODE=too-old
assert_allow
log_test "Only interpreters below the floor deny with the required version"
run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE" GUARD_FIXTURE_MODE=too-old
assert_deny "install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)"
log_test "Broken interpreter shim falls back to a working interpreter"
run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE $TEST_PYTHON" GUARD_FIXTURE_MODE=broken
assert_allow
# Status 2 is the engine's denial status. A candidate that is not a working
# interpreter can exit 2 as well, and must not answer for the engine.
log_test "A shim that exits 2 without a denial falls back to a working interpreter"
run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE $TEST_PYTHON" GUARD_FIXTURE_MODE=failing-shim
assert_allow
log_test "After a shim that exits 2, the working interpreter's denial still stands"
run_guard "$secret_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE $TEST_PYTHON" GUARD_FIXTURE_MODE=failing-shim
assert_deny "secrets"
log_test "Only a shim that exits 2 denies with the install hint"
run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE" GUARD_FIXTURE_MODE=failing-shim
assert_deny "no working Python 3.11+ interpreter; install Python 3.11 or newer"
# The wrapper buffers the event with cat. A cat that PATH finds first, in a
# directory the agent can write, would choose what the engine reads. jq checks
# the denial, and whatever runs in its place runs with the hook's rights.
log_test "cat, mktemp, rm and jq are not taken from PATH"
mkdir "$guard_test_dir/planted" "$guard_test_dir/planted-scratch"
for utility in cat mktemp rm jq; do
  case $utility in
    cat) body="printf '%s' '$read_payload'" ;;
    mktemp) body="printf '%s\\n' '$guard_test_dir/planted-scratch'" ;;
    rm | jq) body=":" ;;
  esac
  printf '#!/bin/sh\necho %s >>%q\n%s\n' "$utility" "$guard_test_dir/planted.log" "$body" >"$guard_test_dir/planted/$utility"
  chmod +x "$guard_test_dir/planted/$utility"
done
: >"$guard_test_dir/planted.log"
host_utilities=yes
for utility in cat mktemp rm; do
  if [[ ! -x /usr/bin/$utility && ! -x /bin/$utility ]]; then host_utilities=; fi
done
# jq is also taken from the Homebrew directories, where macOS before 15 has it.
host_jq=
for directory in /usr/bin /bin /opt/homebrew/bin /usr/local/bin; do
  if [[ -x $directory/jq ]]; then host_jq=yes; fi
done
if [[ -z $host_utilities || -z $host_jq ]]; then
  log_skip "host lacks cat, mktemp, rm or jq in the directories searched before PATH, so PATH supplies them"
else
  run_guard "$secret_payload" PATH="$guard_test_dir/planted:$PATH"
  assert_deny "secrets"
  assert_equals "" "$(cat "$guard_test_dir/planted.log")" "No planted utility ran"
fi
# A host whose searched directories lack them takes them from PATH.
# The copy's standard and package directories are absent, and stand-ins on
# PATH record their own runs before handing over to the real utility.
log_test "Where the searched directories lack cat, mktemp, rm and jq, PATH supplies them"
utility_guard="$guard_test_dir/utility-guard"
cp -R "$(dirname "$GUARD")" "$utility_guard"
sed -e "s|^standard_dirs=.*|standard_dirs=($guard_test_dir/absent)|" \
  -e "s|^package_dirs=.*|package_dirs=($guard_test_dir/absent)|" "$GUARD" >"$utility_guard/guard.sh"
assert_equals "2" "$(grep -cE "^(standard|package)_dirs=\($guard_test_dir/absent\)$" "$utility_guard/guard.sh" || true)" \
  "The copy's standard and package directories are rewritten"
mkdir "$guard_test_dir/path-utilities"
for utility in cat mktemp rm jq; do
  printf '#!/bin/sh\necho %s >>%q\nexec %q "$@"\n' "$utility" "$guard_test_dir/path-utilities.log" \
    "$(command -v "$utility")" >"$guard_test_dir/path-utilities/$utility"
  chmod +x "$guard_test_dir/path-utilities/$utility"
done
: >"$guard_test_dir/path-utilities.log"
GUARD="$utility_guard/guard.sh" run_guard "$secret_payload" PATH="$guard_test_dir/path-utilities:$PATH"
assert_deny "secrets"
GUARD="$utility_guard/guard.sh" run_guard "$read_payload" PATH="$guard_test_dir/path-utilities:$PATH"
assert_allow
assert_equals "cat jq mktemp rm" "$(sort -u "$guard_test_dir/path-utilities.log" | paste -sd ' ' -)" \
  "The PATH utilities ran"
# macOS before 15 has jq only in a Homebrew directory, which is searched
# before PATH. Both stand-ins record their run and hand over to the real jq.
log_test "jq in a package directory is used before one on PATH"
package_guard="$guard_test_dir/package-guard"
cp -R "$(dirname "$GUARD")" "$package_guard"
mkdir "$guard_test_dir/package-bin" "$guard_test_dir/path-jq"
sed -e "s|^standard_dirs=.*|standard_dirs=($guard_test_dir/absent)|" \
  -e "s|^package_dirs=.*|package_dirs=($guard_test_dir/package-bin)|" "$GUARD" >"$package_guard/guard.sh"
assert_equals "1" "$(grep -c "^package_dirs=($guard_test_dir/package-bin)$" "$package_guard/guard.sh" || true)" \
  "The copy searches the test package directory"
for directory in package-bin path-jq; do
  printf '#!/bin/sh\necho %s >>%q\nexec %q "$@"\n' "$directory" "$guard_test_dir/jq-order.log" \
    "$(command -v jq)" >"$guard_test_dir/$directory/jq"
  chmod +x "$guard_test_dir/$directory/jq"
done
: >"$guard_test_dir/jq-order.log"
GUARD="$package_guard/guard.sh" run_guard "$secret_payload" PATH="$guard_test_dir/path-jq:$PATH"
assert_deny "secrets"
assert_equals "package-bin" "$(sort -u "$guard_test_dir/jq-order.log")" "Only the package directory's jq ran"
log_test "Without cat in the standard directories or on PATH, the guard denies"
mkdir "$guard_test_dir/bash-only"
ln -s "$(command -v bash)" "$guard_test_dir/bash-only/bash"
GUARD="$utility_guard/guard.sh" run_guard "$read_payload" PATH="$guard_test_dir/bash-only"
assert_deny "cat is missing"
mkdir "$guard_test_dir/capture-loss"
for stream in out err; do
  log_test "Missing engine capture $stream must not look like silent allow"
  run_guard "$read_payload" KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE" \
    GUARD_FIXTURE_MODE=missing-capture GUARD_CAPTURE_STREAM="$stream" \
    GUARD_CAPTURE_DIR="$guard_test_dir/capture-loss" TMPDIR="$guard_test_dir/capture-loss"
  # A failed forwarding command may add its own OS diagnostic before the deny.
  stderr_output=$(tail -n 1 "$guard_test_dir/stderr")
  assert_deny "failure"
done
log_test "Interpreter available only through PATH works"
mkdir "$guard_test_dir/path-python"
ln -s "$TEST_PYTHON" "$guard_test_dir/path-python/python3"
run_guard "$read_payload" KK_GUARD_INTERPRETERS=python3 PATH="$guard_test_dir/path-python:$PATH"
assert_allow

# Default discovery, without KK_GUARD_INTERPRETERS. The block is evaluated in
# a subshell so HOME, PATH and OSTYPE can be controlled.
candidates_block=$(sed -n '/^# BEGIN kk-python-candidates$/,/^# END kk-python-candidates$/p' "$GUARD")
list_candidates() {  # OSTYPE, HOME or "-" for unset, PATH; prints passes 1-3 in order
  # Same shell contract as guard.sh: a failing command in the block must surface.
  ( set -Eeuo pipefail; set -f; trap 'echo "candidate block failed" >&2; exit 99' ERR
    OSTYPE=$1; PATH=$3; if [[ $2 == - ]]; then unset HOME; else HOME=$2; fi
    eval "$candidates_block"
    for pass in 1 2 3; do
      kk_python_candidates_fill "$pass"
      if (( ${#kk_python_candidates[@]} )); then printf '%s\n' "${kk_python_candidates[@]}"; fi
    done )
}
count_lines() { printf '%s\n' "$1" | wc -l | tr -d ' '; }
log_test "Discovery lists standard locations, then absolute PATH entries, then bare python3"
candidates=$(list_candidates linux-gnu "/home/a b" "/p a:relative::/q:.")
assert_equals "59" "$(count_lines "$candidates")" "9 versions x (4 standard + 2 PATH) + 3 + 2 bare"
assert_equals "/opt/homebrew/bin/python3.19
/usr/local/bin/python3.19
/usr/bin/python3.19
/home/a b/.local/bin/python3.19
/opt/homebrew/bin/python3.18" "$(printf '%s\n' "$candidates" | head -n 5)" \
  "Standard locations newest first; HOME with a space stays one entry"
assert_equals "/home/a b/.local/bin/python3.11
/p a/python3.19
/q/python3.19" "$(printf '%s\n' "$candidates" | sed -n '36,38p')" \
  "PATH directories follow every standard location, in PATH order"
assert_equals "/usr/bin/python3
/opt/homebrew/bin/python3
/usr/local/bin/python3
/p a/python3
/q/python3" "$(printf '%s\n' "$candidates" | tail -n 5)" "Linux bare python3 order, PATH last"
assert_equals "0" "$(printf '%s\n' "$candidates" | grep -cv '^/' || true)" \
  "Empty and relative PATH entries are skipped"
candidates=$(list_candidates darwin25 - "/q")
assert_equals "40" "$(count_lines "$candidates")" "Unset HOME adds no ~/.local/bin entries"
assert_equals "/opt/homebrew/bin/python3
/usr/local/bin/python3
/usr/bin/python3
/q/python3" "$(printf '%s\n' "$candidates" | tail -n 4)" "macOS prefers Homebrew over Command Line Tools"
candidates=$(list_candidates linux-gnu "relative/home" "")
assert_equals "30" "$(count_lines "$candidates")" \
  "A relative HOME and an empty PATH add nothing resolved against the working directory"

# Stand-ins record their own path, then run the real engine or report too-old.
# The guard also probes the standard locations, which this test cannot hide;
# python3.19 is newer than any released interpreter there.
discovery_dir="$guard_test_dir/discovery"
mkdir -p "$discovery_dir/tools" "$discovery_dir/versioned" "$discovery_dir/old" \
  "$discovery_dir/home/.local/bin" "$discovery_dir/empty-home" "$discovery_dir/project/bin"
for utility in bash dirname mktemp cat rm jq; do
  ln -s "$(command -v "$utility")" "$discovery_dir/tools/$utility"
done
discovery_log="$discovery_dir/invocations"
make_standin() {  # path, real|too-old
  if [[ $2 == real ]]; then
    printf '#!/bin/bash\nprintf "%%s\\n" "$0" >>%q\nexec %q "$@"\n' "$discovery_log" "$TEST_PYTHON" >"$1"
  else
    printf '#!/bin/bash\nprintf "%%s\\n" "$0" >>%q\nGUARD_FIXTURE_MODE=too-old exec %q "$@"\n' \
      "$discovery_log" "$INTERPRETER_FIXTURE" >"$1"
  fi
  chmod +x "$1"
}
make_standin "$discovery_dir/versioned/python3.19" real
make_standin "$discovery_dir/versioned/python3" too-old
make_standin "$discovery_dir/old/python3" too-old
make_standin "$discovery_dir/home/.local/bin/python3.19" real
for name in python3.19 python3 bin/python3.19; do
  make_standin "$discovery_dir/project/$name" too-old
done
host_newest="" host_versioned=""
for dir in /opt/homebrew/bin /usr/local/bin /usr/bin; do
  if [[ -e $dir/python3.19 ]]; then host_newest+=" $dir/python3.19"; fi
  for minor in 19 18 17 16 15 14 13 12 11; do
    if [[ -e $dir/python3.$minor ]]; then host_versioned+=" $dir/python3.$minor"; fi
  done
done
run_discovery() {  # PATH, HOME
  : >"$discovery_log"
  run_guard "$read_payload" PATH="$1" HOME="$2"
  invocations=$(cat "$discovery_log")
}

log_test "A versioned interpreter on PATH wins over an older python3"
if [[ -n $host_versioned ]]; then
  log_skip "host has$host_versioned in standard locations, which come before PATH"
else
  run_discovery "$discovery_dir/versioned:$discovery_dir/tools" "$discovery_dir/empty-home"
  assert_allow
  assert_equals "$discovery_dir/versioned/python3.19" "$invocations" "Only python3.19 ran"
fi

log_test "~/.local/bin/python3.N is found when PATH lacks it"
if [[ -n $host_newest ]]; then
  log_skip "host has$host_newest, which the guard would probe first"
else
  run_discovery "$discovery_dir/old:$discovery_dir/tools" "$discovery_dir/home"
  assert_allow
  assert_equals "$discovery_dir/home/.local/bin/python3.19" "$invocations" "Only the uv location ran"
fi

log_test "Empty and relative PATH entries never run an interpreter from the working directory"
pushd "$discovery_dir/project" >/dev/null
run_discovery "::.:bin:$discovery_dir/tools" "$discovery_dir/empty-home"
popd >/dev/null
assert_equals "" "$invocations" "No stand-in in the working directory ran"

# The project is the agent's to write, so its directories never supply the
# guard's interpreter, however PATH spells them. These cases run a copy of the
# guard whose standard locations are private: pass 1 then finds nothing on any
# host, and the PATH passes decide.
isolated_guard="$discovery_dir/guard"
cp -R "$(dirname "$GUARD")" "$isolated_guard"
sed -e "s|/opt/homebrew/bin|$discovery_dir/absent/homebrew|g" -e "s|/usr/local/bin|$discovery_dir/absent/local|g" \
  -e "s|/usr/bin|$discovery_dir/absent/usr|g" "$GUARD" >"$isolated_guard/guard.sh"
assert_equals "0" "$(sed -n '/^# BEGIN kk-python-candidates$/,/^# END kk-python-candidates$/p' "$isolated_guard/guard.sh" |
  grep -c -E '(/opt/homebrew|/usr/local|/usr)/bin' || true)" "The copy's search block names no standard location"
project_bin="$guard_test_dir/project/.venv/bin"
mkdir -p "$project_bin"
make_standin "$project_bin/python3.19" real
make_standin "$project_bin/python3" real
ln -s "$guard_test_dir/project" "$discovery_dir/project-alias"
outside_project="no working Python 3.11+ interpreter outside the project directory; install Python 3.11 or newer"

log_test "A PATH directory inside the project never supplies the interpreter"
GUARD="$isolated_guard/guard.sh" run_discovery "$project_bin:$discovery_dir/tools" "$discovery_dir/empty-home"
assert_deny "$outside_project"
assert_equals "" "$invocations" "No interpreter in the project ran"

log_test "An interpreter outside the project is used when the project's comes first on PATH"
GUARD="$isolated_guard/guard.sh" run_discovery "$project_bin:$discovery_dir/versioned:$discovery_dir/tools" \
  "$discovery_dir/empty-home"
assert_allow
assert_equals "$discovery_dir/versioned/python3.19" "$invocations" "Only the interpreter outside the project ran"

log_test "A PATH entry that reaches the project through a symbolic link is skipped too"
GUARD="$isolated_guard/guard.sh" run_discovery "$discovery_dir/project-alias/.venv/bin:$discovery_dir/tools" \
  "$discovery_dir/empty-home"
assert_deny "$outside_project"
assert_equals "" "$invocations" "No interpreter behind the link ran"

log_test "A link that leads into the middle of the project is skipped as well"
ln -s "$project_bin" "$discovery_dir/bin-alias"
GUARD="$isolated_guard/guard.sh" run_discovery "$discovery_dir/bin-alias:$discovery_dir/tools" "$discovery_dir/empty-home"
assert_deny "$outside_project"
assert_equals "" "$invocations" "No interpreter behind the link ran"

log_test "Without a project root variable, PATH is not searched"
: >"$discovery_log"
GUARD="$isolated_guard/guard.sh" run_guard "$read_payload" PATH="$discovery_dir/versioned:$discovery_dir/tools" \
  HOME="$discovery_dir/empty-home" KK_GUARD_PROJECT_ROOT= CLAUDE_PROJECT_DIR=
assert_deny "PATH is not searched without an absolute KK_GUARD_PROJECT_ROOT or CLAUDE_PROJECT_DIR"
assert_equals "" "$(cat "$discovery_log")" "No interpreter on PATH ran"

# A relative root names no directory to the wrapper. Taking the working
# directory alone in its place would let the project's own interpreter run.
log_test "A relative project root does not open PATH"
: >"$discovery_log"
GUARD="$isolated_guard/guard.sh" run_guard "$read_payload" PATH="$project_bin:$discovery_dir/tools" \
  HOME="$discovery_dir/empty-home" KK_GUARD_PROJECT_ROOT=project
assert_deny "PATH is not searched without an absolute KK_GUARD_PROJECT_ROOT or CLAUDE_PROJECT_DIR"
assert_equals "" "$(cat "$discovery_log")" "No interpreter in the project ran"

log_test "Without a project root variable, a standard location still serves"
: >"$discovery_log"
GUARD="$isolated_guard/guard.sh" run_guard "$read_payload" PATH="$discovery_dir/versioned:$discovery_dir/tools" \
  HOME="$discovery_dir/home" KK_GUARD_PROJECT_ROOT= CLAUDE_PROJECT_DIR=
assert_allow
assert_equals "$discovery_dir/home/.local/bin/python3.19" "$(cat "$discovery_log")" "Only the uv location ran"

log_test "A root with .. in its name can mean two directories, so no PATH interpreter is taken"
GUARD="$isolated_guard/guard.sh" run_guard "$read_payload" PATH="$discovery_dir/versioned:$discovery_dir/tools" \
  HOME="$discovery_dir/empty-home" KK_GUARD_PROJECT_ROOT="$guard_test_dir/project/../project"
assert_deny "$outside_project"

log_test "The hook's own directory counts as the project, under its absolute spelling"
pushd "$discovery_dir/project" >/dev/null
GUARD="$isolated_guard/guard.sh" run_discovery "$discovery_dir/project:$discovery_dir/project/bin:$discovery_dir/tools" \
  "$discovery_dir/empty-home"
popd >/dev/null
assert_deny "$outside_project"
assert_equals "" "$invocations" "No stand-in in the working directory ran"

log_test "The hook's directory counts where it really is, not where its name says"
mkdir -p "$discovery_dir/elsewhere/bin"
make_standin "$discovery_dir/elsewhere/bin/python3.19" real
ln -s "$discovery_dir/elsewhere" "$guard_test_dir/project/elsewhere-link"
pushd "$guard_test_dir/project/elsewhere-link" >/dev/null
GUARD="$isolated_guard/guard.sh" run_discovery "$discovery_dir/elsewhere/bin:$discovery_dir/tools" "$discovery_dir/empty-home"
popd >/dev/null
assert_deny "$outside_project"
assert_equals "" "$invocations" "No interpreter beside the hook's real directory ran"

log_test "Only an older bare python3 denies with the install hint"
host_pythons=""
while IFS= read -r candidate; do
  if [[ -e $candidate ]]; then host_pythons+=" $candidate"; fi
done < <(list_candidates "$OSTYPE" - "")
if [[ -n $host_pythons ]]; then
  log_skip "host interpreters precede the PATH stand-in:$host_pythons"
else
  run_discovery "$discovery_dir/old:$discovery_dir/tools" "$discovery_dir/empty-home"
  assert_deny "install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)"
  assert_equals "$discovery_dir/old/python3" "$invocations" "The too-old python3 was tried"
fi
log_test "Wrapper stdin read failure cannot allow a partial payload"
exit_code=0
"${guard_env[@]}" bash "$GUARD" <&- >"$guard_test_dir/stdout" 2>"$guard_test_dir/stderr" || exit_code=$?
output=$(cat "$guard_test_dir/stdout")
# cat's OS error is also present; require the blocking reason itself.
stderr_output=$(tail -n 1 "$guard_test_dir/stderr")
assert_deny "cannot read hook payload"
log_test "Missing jq cannot turn a malformed engine response into allow"
mkdir "$guard_test_dir/path"
for utility in bash dirname mktemp cat rm; do
  ln -s "$(command -v "$utility")" "$guard_test_dir/path/$utility"
done
# The copy searches no directory before PATH, and this PATH has no jq.
GUARD="$utility_guard/guard.sh" run_guard "$read_payload" PATH="$guard_test_dir/path" \
  KK_GUARD_INTERPRETERS="$INTERPRETER_FIXTURE" GUARD_FIXTURE_MODE=malformed
assert_deny "malformed engine output"
log_test "Missing jq denies a call the engine denied"
GUARD="$utility_guard/guard.sh" run_guard "$secret_payload" PATH="$guard_test_dir/path" \
  KK_GUARD_INTERPRETERS="$TEST_PYTHON"
assert_deny "malformed engine denial or missing stderr reason"
log_test "Missing jq leaves a silent allow alone"
GUARD="$utility_guard/guard.sh" run_guard "$read_payload" PATH="$guard_test_dir/path" \
  KK_GUARD_INTERPRETERS="$TEST_PYTHON"
assert_allow

# =============================================================================
# Section 4: capy.sh — Graceful degradation
# =============================================================================

log_section "Section 4: capy.sh — Graceful degradation"

log_test "capy.sh exits 0 when capy binary is not found"
# Use a temporary empty dir as PATH so capy can't be found.
# Must use full path to bash since PATH is restricted.
capy_test_dir=$(create_temp_dir "capy-path")
bash_bin=$(command -v bash)
set +e
output=$(env PATH="$capy_test_dir" HOME="/nonexistent" "$bash_bin" "$CAPY_SH" hook pretooluse 2>/dev/null </dev/null)
exit_code=$?
set -e
assert_equals "0" "$exit_code" "Exit code is 0 when capy not found"

# =============================================================================
# Section 5: file-tool latency
# =============================================================================
log_section "Section 5: file-tool latency"
log_test "100 Read calls: always report p95, enforce <60 ms only outside CI"
# A single timing process works on macOS too (BSD date has no %N). The timing
# includes the complete wrapper and engine, with no interpreter startup per tick.
# Linux, 2026-10-25: p95 25.72 ms (100 Read calls, system Python 3.10.12).
if "${guard_env[@]}" "$TEST_PYTHON" -I - "$GUARD" "$read_payload" <<'PY'
import os
import subprocess
import sys
import time

samples = []
for _ in range(100):
    start = time.perf_counter()
    result = subprocess.run(["bash", sys.argv[1]], input=sys.argv[2].encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    samples.append((time.perf_counter() - start) * 1000)
    if result.returncode != 0 or result.stdout or result.stderr:
        sys.exit("Read latency probe failed the allow contract: %r" % (result,))
p95 = sorted(samples)[94]
print("Read wrapper p95 (100 samples): %.2f ms" % p95, flush=True)
if "CI" not in os.environ and p95 >= 60:
    sys.exit("Read p95 exceeds the local 60 ms limit")
PY
then
  log_pass "Read latency probe passed"
else
  # Retain the failure while still measuring/reporting the Bash path below.
  log_fail "Read latency probe failed"
fi

# =============================================================================
# Section 6: Bash corpus latency
# =============================================================================
log_section "Section 6: Bash corpus latency"
log_test "Bash corpus: always report p95, enforce <100 ms only outside CI"
# Reuse the corpus sandbox/substitution contract, including per-row configs.
# Only guard.sh executes: the commands in the payloads are never run. Timing
# includes process startup, wrapper validation and cleanup for each active row.
if "${guard_env[@]}" "$TEST_PYTHON" -I - "$GUARD" "$REPO_ROOT/test/guard/test_guard.py" <<'PY'
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("guard_tests", sys.argv[2])
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)
sandbox = fixtures.Sandbox()
samples = []
try:
    for row in fixtures.read_jsonl(fixtures.CORPUS):
        if row["tool_name"] != "Bash" or row.get("pending_task") in fixtures.PENDING_TASKS:
            continue
        row = fixtures.substitute(row, sandbox.mapping)
        project_root = row.get("project_root") or sandbox.root
        env = dict(os.environ)
        env.update(sandbox.env(
            project_root=project_root,
            project_config=os.path.join(fixtures.FIXTURES, row["project_config"]) if row.get("project_config") else None,
            user_config=os.path.join(fixtures.FIXTURES, row["user_config"]) if row.get("user_config") else None,
        ))
        # The shell suite exports this higher-priority root override. It must
        # follow each corpus row, not shadow CLAUDE_PROJECT_DIR from Sandbox.
        env["KK_GUARD_PROJECT_ROOT"] = project_root
        payload = json.dumps({"tool_name": "Bash", "tool_input": row["tool_input"],
                              "cwd": row.get("cwd") or project_root}).encode()
        start = time.perf_counter()
        result = subprocess.run(["bash", sys.argv[1]], input=payload, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        samples.append((time.perf_counter() - start) * 1000)
        label = "Bash corpus line %d: %s" % (row["_line"], row.get("note", ""))
        if row["expect"] == "allow":
            if result.returncode != 0 or result.stdout or result.stderr:
                sys.exit("%s failed the allow contract: %r" % (label, result))
        elif row["expect"] == "deny":
            if result.returncode != 2:
                sys.exit("%s expected exit 2: %r" % (label, result))
            decision = json.loads(result.stdout)["hookSpecificOutput"]
            reason = decision["permissionDecisionReason"]
            if (decision["hookEventName"] != "PreToolUse" or
                    decision["permissionDecision"] != "deny" or
                    not reason.startswith("kk guard: %s — " % row["category"]) or
                    result.stderr.decode().strip() != reason):
                sys.exit("%s failed the deny contract: %r" % (label, result))
        else:
            sys.exit("%s has an invalid expectation" % label)
finally:
    shutil.rmtree(sandbox.base)
if not samples:
    sys.exit("Bash latency probe found no active corpus rows")
p95 = sorted(samples)[math.ceil(len(samples) * 0.95) - 1]
print("Bash wrapper p95 (%d corpus samples): %.2f ms" % (len(samples), p95), flush=True)
if "CI" not in os.environ and p95 >= 100:
    sys.exit("Bash p95 exceeds the local 100 ms limit")
PY
then
  log_pass "Bash corpus latency probe passed"
else
  log_fail "Bash corpus latency probe failed"
fi

print_summary
