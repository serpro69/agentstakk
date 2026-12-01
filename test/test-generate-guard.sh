#!/usr/bin/env bash
# Exercise generator behavior independently of committed generated snapshots.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers.sh"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
fixture=$(create_temp_dir "guard-generator")
TEMP_DIRS+=("$fixture")
mkdir -p "$fixture/scripts" "$fixture/klaude-plugin/scripts/guard" "$fixture/docs/user-guide"
cp "$REPO_ROOT/scripts/generate-guard.sh" "$fixture/scripts/"
for file in guard.sh run-guard.py guard.py guard-rules.json LICENSE.md; do
  cp -p "$REPO_ROOT/klaude-plugin/scripts/guard/$file" "$fixture/klaude-plugin/scripts/guard/"
done
cp "$REPO_ROOT/docs/user-guide/configuration.md" "$fixture/docs/user-guide/configuration.md"

log_test "The release deny list is unique and sorted"
bash "$fixture/scripts/generate-guard.sh"
assert_equals "$(jq -c '.secrets | unique | map("Read(" + . + ")")' "$fixture/klaude-plugin/scripts/guard/guard-rules.json")" \
  "$(jq -c '.' "$fixture/kk/baseline/claude/deny.json")" "Deny is the sorted secrets projection"

log_test "Generation is idempotent and alternate output leaves inputs alone"
bash "$fixture/scripts/generate-guard.sh" "$fixture/second"
for file in guard.sh run-guard.py guard.py guard-rules.json LICENSE.md; do
  cmp "$fixture/klaude-plugin/scripts/guard/$file" "$fixture/kodex-guard/scripts/guard/$file"
done
log_pass "Release rules, engine and license match the canonical projections"
for file in docs/user-guide/configuration.md kk/baseline/claude/deny.json kk/baseline/codex/kk.rules \
  kodex-guard/scripts/guard/{guard.sh,run-guard.py,guard.py,guard-rules.json,LICENSE.md}; do
  cmp "$fixture/$file" "$fixture/second/$file"
  log_pass "Identical second render: $file"
done

log_test "Docs generation preserves text outside the markers"
awk '/^<!-- BEGIN GUARD-RULES -->$/ { inside=1; next } /^<!-- END GUARD-RULES -->$/ { inside=0; next } !inside' \
  "$REPO_ROOT/docs/user-guide/configuration.md" >"$fixture/docs-before"
awk '/^<!-- BEGIN GUARD-RULES -->$/ { inside=1; next } /^<!-- END GUARD-RULES -->$/ { inside=0; next } !inside' \
  "$fixture/docs/user-guide/configuration.md" >"$fixture/docs-after"
cmp "$fixture/docs-before" "$fixture/docs-after"
log_pass "Unmarked prose is preserved"

log_test "Interpreter candidates are grouped by directory and shown as paths"
protected=$(awk '/^### Protected configuration$/ { inside=1; next } /^<!-- END GUARD-RULES -->$/ { inside=0 } inside' \
  "$fixture/docs/user-guide/configuration.md")
declared=$(jq -r '.selfmod[] | sub("^//"; "/") | select(test("^.+/python3(\\.[0-9]+)?$"))' \
  "$fixture/klaude-plugin/scripts/guard/guard-rules.json" | sort)
# Rebuild each path from its line: "- In `DIR`, the interpreter names the guard may run: `a`, `b`".
# shellcheck disable=SC2016  # the backticks are markdown, not a command substitution
listed=$(printf '%s\n' "$protected" | sed -n 's/^- In `\(.*\)`, the interpreter names the guard may run: /\1 /p' |
  while read -r directory names; do
    for name in $(printf '%s' "$names" | tr -d '`,'); do printf '%s/%s\n' "$directory" "$name"; done
  done | sort)
assert_equals "$declared" "$listed" "Every declared interpreter path is listed once, under its directory"
rows=$(printf '%s\n' "$protected" | { grep -c 'the interpreter names the guard may run' || true; })
directories=$(printf '%s\n' "$declared" | sed 's|/[^/]*$||' | sort -u | wc -l)
assert_equals "$((directories))" "$rows" "One line per directory"
if printf '%s\n' "$protected" | grep -q '`//'; then
  log_fail "Protected paths must not be shown in // rule syntax"
else
  log_pass "Absolute protected paths are shown as paths"
fi

log_test "Union tokens and multiple records keep their own examples"
rules="$fixture/klaude-plugin/scripts/guard/guard-rules.json"
jq '.destructive.filesystem[0].codex = [
  {pattern:["rm",["-r","-rf"]], match:["rm -r x","rm -rf x"], not_match:["rm -f x"]},
  {pattern:["rm","-f"], match:["rm -f x"], not_match:["rm -r x"]}
]' "$rules" >"$fixture/variant.json"
cp "$fixture/variant.json" "$rules"
bash "$fixture/scripts/generate-guard.sh" "$fixture/variant"
if command -v codex >/dev/null 2>&1; then
  log_info "$(codex --version)"
  for option in -r -rf -f; do
    decision=$(codex execpolicy check --rules "$fixture/variant/kk/baseline/codex/kk.rules" -- rm "$option" x)
    assert_json_field "$decision" '.decision' "forbidden" "Union/record variant $option loads and matches"
  done
else
  log_skip "codex unavailable; union-token rule parsing not exercised"
fi

log_test "Invalid documentation markers fail before any destination changes"
cp "$fixture/docs/user-guide/configuration.md" "$fixture/valid-docs"
for mode in missing duplicate reversed; do
  case "$mode" in
    missing) sed '/<!-- END GUARD-RULES -->/d' "$fixture/valid-docs" >"$fixture/docs/user-guide/configuration.md" ;;
    duplicate) cat "$fixture/valid-docs" "$fixture/valid-docs" >"$fixture/docs/user-guide/configuration.md" ;;
    reversed) printf '%s\n' '<!-- END GUARD-RULES -->' '<!-- BEGIN GUARD-RULES -->' >"$fixture/docs/user-guide/configuration.md" ;;
  esac
  cp "$fixture/kk/baseline/claude/deny.json" "$fixture/settings-saved"
  if bash "$fixture/scripts/generate-guard.sh"; then
    log_fail "$mode markers must reject generation"
  else
    log_pass "$mode markers rejected"
  fi
  cmp "$fixture/settings-saved" "$fixture/kk/baseline/claude/deny.json"
  log_pass "Release denies untouched on $mode markers"
done

print_summary
