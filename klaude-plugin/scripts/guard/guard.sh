#!/bin/bash
# Fail-closed entry point, adapted from safe-claude-code's hooks/guard.sh.
# Dispatch belongs to guard.py: even a read without config must reach it.
# Python runs isolated from PYTHON*, site packages and startup customizations.
# Versioned interpreters in standard locations come first, then versioned names
# in PATH's absolute directories (pyenv, custom uv locations), then bare python3.
set -Eeuo pipefail
set -f

fail_closed() {
    trap - ERR
    set +e
    # Causes are controlled strings, never payloads, paths or engine output;
    # this JSON remains valid even when Python and jq cannot run.
    local reason="kk guard: failure — the guard could not evaluate this call. Way through: the guard could not run ($1); nothing was executed; fix the guard or run the command yourself"
    printf '%s\n' "$reason" >&2
    printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' "$reason"
    exit 2
}

trap 'fail_closed "unexpected wrapper failure"' ERR
trap 'fail_closed "wrapper interrupted"' HUP INT TERM

# Save stdin before command substitutions allocate pipes: when fd 0 is closed,
# Bash can reuse it for a substitution's pipe and cat would wait on itself.
exec 3<&0 || fail_closed "cannot read hook payload"

guard_source=${BASH_SOURCE[0]}
case "$guard_source" in
    */*) guard_parent=${guard_source%/*}; guard_parent=${guard_parent:-/} ;;
    *) guard_parent=. ;;
esac
GUARD_DIR=$(cd -- "$guard_parent" && pwd)
GUARD_PY="$GUARD_DIR/guard.py"
[[ -f "$GUARD_PY" ]] || fail_closed "guard.py is missing"
GUARD_RUNNER="$GUARD_DIR/run-guard.py"
[[ -f "$GUARD_RUNNER" ]] || fail_closed "run-guard.py is missing"

# A private directory keeps stdout/stderr separate until the exit status and
# output contract have been checked. Never forward a crashed engine's output.
scratch=$(mktemp -d "${TMPDIR:-/tmp}/kk-guard.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT

# Buffer once without interpreting bytes. Unlike a Bash variable, a private
# file preserves NULs too, so malformed JSON stays malformed in the engine.
cat <&3 >"$scratch/payload" || fail_closed "cannot read hook payload"
exec 3<&-

# BEGIN kk-python-candidates
# Kept byte-identical in guard.sh, kk/bin/kk and install.sh by a test.
# kk_python_candidates_fill PASS fills kk_python_candidates with absolute paths.
# Callers try pass 1, then 2, then 3, building each only when the previous
# one found nothing usable, so a standard installation never walks PATH.
# 1. python3.19…python3.11 in the default Homebrew, system and uv locations,
#    which hooks may lack on PATH. A versioned name proves its own version.
# 2. The same names in PATH's absolute directories (pyenv, custom uv bin).
#    Coming second keeps version-manager shims and slow PATH entries off the
#    normal path wherever a standard location has a qualifying interpreter.
# 3. Bare python3, whose version is unknown; callers check it against the floor.
# Empty or relative PATH entries (and a relative HOME) would resolve against
# the working directory, which is the project, so they are skipped.
# Builtins only: this runs on every guarded call, so it must never fork.
kk_python_candidates_fill() {
    local minor dir rest dirs=()
    kk_python_candidates=()
    if [[ $1 == 1 ]]; then
        dirs=(/opt/homebrew/bin /usr/local/bin /usr/bin)
        case ${HOME:-} in /*) dirs+=("$HOME/.local/bin") ;; esac
    else
        rest=${PATH:-}:
        while [[ $rest == *:* ]]; do
            dir=${rest%%:*}
            rest=${rest#*:}
            case $dir in /*) dirs+=("$dir") ;; esac
        done
    fi
    if [[ $1 == 3 ]]; then
        case ${OSTYPE:-} in
            # Native Homebrew before the Command Line Tools interpreter.
            darwin*) kk_python_candidates+=(/opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3) ;;
            *) kk_python_candidates+=(/usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3) ;;
        esac
        for dir in ${dirs[@]+"${dirs[@]}"}; do kk_python_candidates+=("$dir/python3"); done
        return 0
    fi
    for minor in 19 18 17 16 15 14 13 12 11; do
        for dir in ${dirs[@]+"${dirs[@]}"}; do kk_python_candidates+=("$dir/python3.$minor"); done
    done
}
# END kk-python-candidates

# Override is a whitespace-separated list of executable names/paths, not shell
# code. An explicitly empty list means no candidates (useful in failure tests).
IFS=$' \t\n'
if [[ ${KK_GUARD_INTERPRETERS+set} ]]; then passes=(override); else passes=(1 2 3); fi
python_flags=(-I -S)
# The Codex plugin must leave its reviewed bundle byte-identical across calls.
if [[ ${1:-} == --no-bytecode ]]; then python_flags+=(-B); fi
for pass in "${passes[@]}"; do
    if [[ $pass == override ]]; then
        # Word splitting without globbing (set -f above).
        # shellcheck disable=SC2206
        kk_python_candidates=($KK_GUARD_INTERPRETERS)
    else
        kk_python_candidates_fill "$pass"
    fi
    # The guarded expansion keeps an empty list valid under set -u in Bash < 4.4.
    for candidate in ${kk_python_candidates[@]+"${kk_python_candidates[@]}"}; do
        command -v -- "$candidate" >/dev/null 2>&1 || continue
        # The engine uses only the standard library; site initialization is unused.
        if { "$candidate" "${python_flags[@]}" "$GUARD_RUNNER" <"$scratch/payload"; } >"$scratch/out" 2>"$scratch/err"; then
            rc=0
        else
            rc=$?
        fi
        case "$rc" in
            0)
                # Silence is the normal allow. A config warning may contain only
                # systemMessage; an allow decision is never part of the contract.
                if [[ -s "$scratch/out" ]]; then
                    jq -e -s 'length == 1 and (.[0] | type == "object" and
                        keys == ["systemMessage"] and (.systemMessage | type == "string"))' \
                        "$scratch/out" >/dev/null 2>&1 || fail_closed "malformed engine output"
                fi
                ;;
            2)
                jq -e -s --rawfile diagnostics "$scratch/err" '
                    length == 1 and (.[0].hookSpecificOutput |
                        .hookEventName == "PreToolUse" and .permissionDecision == "deny" and
                        (.permissionDecisionReason | type == "string" and test("\\S"))) and
                    ($diagnostics | test("\\S"))' "$scratch/out" >/dev/null 2>&1 ||
                    fail_closed "malformed engine denial or missing stderr reason"
                ;;
            3)
                # run-guard.py found this interpreter older than the engine's floor.
                continue
                ;;
            *)
                # A macOS interpreter shim can exist without working. Retry only
                # when the interpreter itself fails; an engine crash must block.
                if "$candidate" -I -S -c 'import sys' >/dev/null 2>&1; then
                    fail_closed "guard.py exited unexpectedly with status $rc"
                fi
                continue
                ;;
        esac
        # Missing/unreadable captures must still fail closed. Empty captures need
        # no subprocess, which is the ordinary allow path for both streams.
        [[ -f "$scratch/err" && -r "$scratch/err" && -f "$scratch/out" && -r "$scratch/out" ]] ||
            fail_closed "cannot read engine output"
        if [[ -s "$scratch/err" ]]; then cat "$scratch/err" >&2; fi
        if [[ -s "$scratch/out" ]]; then cat "$scratch/out"; fi
        exit "$rc"
    done
done
fail_closed "no working Python 3.11+ interpreter; install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)"
