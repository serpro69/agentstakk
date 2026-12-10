#!/bin/bash
# Fail-closed entry point, adapted from safe-claude-code's hooks/guard.sh.
# Dispatch belongs to guard.py: even a read without config must reach it.
# Python runs isolated from PYTHON*, site packages and startup customizations.
# Versioned interpreters in standard locations come first, then versioned names
# in PATH's absolute directories (pyenv, custom uv locations), then bare python3.
# PATH directories inside the project supply none of them.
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

# BEGIN kk-utility-resolve
# Kept byte-identical in guard.sh and the Codex adapters' workspace.sh by a test.
# The guard's utilities run by absolute path from the standard directories,
# which are what command -p searches on Linux and macOS. A file of one of those
# names in a PATH directory the agent can write would otherwise run here, and
# cat is what hands the event to the engine. A caller may name further
# directories to search next: jq has no standard location before macOS 15, and
# its name in package_dirs is a protected path. PATH's absolute directories
# serve only where all of those lack the utility, as for a jq installed
# elsewhere. Each name is resolved by file tests: Bash 3.2 answers command -pv
# from PATH, and the hash table can hold a PATH answer that command -p then
# ignores.
standard_dirs=(/usr/bin /bin)
# shellcheck disable=SC2034  # read by the callers, which may be another file
package_dirs=(/opt/homebrew/bin /usr/local/bin)
utility_resolve() {  # NAME [DIRECTORY...]; sets utility
    local name=$1 dir rest=${PATH:-}:
    shift
    for dir in "${standard_dirs[@]}" ${@+"$@"}; do
        if [[ -f $dir/$name && -x $dir/$name ]]; then utility=$dir/$name; return 0; fi
    done
    while [[ $rest == *:* ]]; do
        dir=${rest%%:*}
        rest=${rest#*:}
        case $dir in /*) if [[ -f $dir/$name && -x $dir/$name ]]; then utility=$dir/$name; return 0; fi ;; esac
    done
    return 1
}
# END kk-utility-resolve
utility_resolve cat || fail_closed "cat is missing"
cat_bin=$utility
utility_resolve mktemp || fail_closed "mktemp is missing"
mktemp_bin=$utility
utility_resolve rm || fail_closed "rm is missing"
rm_bin=$utility
# jq checks the engine's output, so a silent allow never needs it: it is
# resolved at the first warning or denial. Without jq the check fails, and
# jq_missing names the cause instead of the engine's output.
jq_bin=
jq_missing=
engine_output_is() {  # jq arguments
    if [[ -z $jq_bin ]]; then
        utility_resolve jq "${package_dirs[@]}" || { jq_missing="jq is missing; install jq"; return 1; }
        jq_bin=$utility
    fi
    "$jq_bin" "$@" >/dev/null 2>&1
}

# A private directory keeps stdout/stderr separate until the exit status and
# output contract have been checked. Never forward a crashed engine's output.
scratch=$("$mktemp_bin" -d "${TMPDIR:-/tmp}/kk-guard.XXXXXXXX")
trap '"$rm_bin" -rf -- "$scratch"' EXIT

# Buffer once without interpreting bytes. Unlike a Bash variable, a private
# file preserves NULs too, so malformed JSON stays malformed in the engine.
"$cat_bin" <&3 >"$scratch/payload" || fail_closed "cannot read hook payload"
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

# The project is the agent's to write, so passes 2 and 3 take no interpreter
# from a PATH directory inside it: a virtual environment, node_modules/.bin.
# The filter that skips relative PATH entries has the same reason. The roots
# are the engine's project root (KK_GUARD_PROJECT_ROOT, else CLAUDE_PROJECT_DIR)
# and the hook's own directory. With neither variable the engine takes the
# event's cwd, which this wrapper does not parse, so PATH is not searched at
# all. Claude Code and the Codex adapters always set one. A relative root is
# not searched either: it names no directory here, and the engine refuses it.
project_roots=()
project_roots_fill() {  # fails when the project root is not known
    local root=${KK_GUARD_PROJECT_ROOT:-${CLAUDE_PROJECT_DIR:-}}
    [[ $root == /* ]] || return 1
    for root in "$root" "$PWD"; do
        case $root in
            # The engine removes .. by name and the kernel follows links first, so
            # such a root can name two directories. Count every candidate as inside.
            */../*|*/..) project_roots+=(/) ;;
            /*) project_roots+=("$root") ;;
        esac
    done
}
# A candidate is inside when its directory, or a parent of that directory, is
# the same directory as a root. -ef compares device and inode, and /.. climbs
# to the physical parent, so neither a symbolic link nor another spelling of
# the name (letter case on macOS, a trailing slash, ..) hides a directory.
# Builtins only. A link elsewhere on PATH whose target is an interpreter in
# the project is not detected: the link's own directory is outside.
in_project() {  # CANDIDATE, an existing absolute path
    local probe=${1%/*} root depth
    probe=${probe:-/}
    for ((depth = 0; depth < 128; depth++)); do
        for root in ${project_roots[@]+"${project_roots[@]}"}; do
            if [[ $probe -ef $root ]]; then return 0; fi
        done
        if [[ $probe -ef / ]]; then return 1; fi
        probe=$probe/..
    done
    return 0  # No way up to / was found, so nothing shows that it is outside.
}

# Override is a whitespace-separated list of executable names/paths, not shell
# code. An explicitly empty list means no candidates (useful in failure tests).
IFS=$' \t\n'
if [[ ${KK_GUARD_INTERPRETERS+set} ]]; then passes=(override); else passes=(1 2 3); fi
python_flags=(-I -S)
# The Codex plugin must leave its reviewed bundle byte-identical across calls.
if [[ ${1:-} == --no-bytecode ]]; then python_flags+=(-B); fi
skipped_in_project=
for pass in "${passes[@]}"; do
    if [[ $pass == override ]]; then
        # Word splitting without globbing (set -f above).
        # shellcheck disable=SC2206
        kk_python_candidates=($KK_GUARD_INTERPRETERS)
    else
        kk_python_candidates_fill "$pass"
        if [[ $pass == 2 ]] && ! project_roots_fill; then
            fail_closed "no working Python 3.11+ interpreter in a standard location, and PATH is not searched without an absolute KK_GUARD_PROJECT_ROOT or CLAUDE_PROJECT_DIR; install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)"
        fi
    fi
    # The guarded expansion keeps an empty list valid under set -u in Bash < 4.4.
    for candidate in ${kk_python_candidates[@]+"${kk_python_candidates[@]}"}; do
        command -v -- "$candidate" >/dev/null 2>&1 || continue
        if [[ $pass == [23] ]] && in_project "$candidate"; then
            skipped_in_project=1
            continue
        fi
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
                    engine_output_is -e -s 'length == 1 and (.[0] | type == "object" and
                        keys == ["systemMessage"] and (.systemMessage | type == "string"))' \
                        "$scratch/out" || fail_closed "${jq_missing:-malformed engine output}"
                fi
                ;;
            2)
                # shellcheck disable=SC2016  # a jq program, with jq's variable
                if ! engine_output_is -e -s --rawfile diagnostics "$scratch/err" '
                    length == 1 and (.[0].hookSpecificOutput |
                        .hookEventName == "PreToolUse" and .permissionDecision == "deny" and
                        (.permissionDecisionReason | type == "string" and test("\\S"))) and
                    ($diagnostics | test("\\S"))' "$scratch/out"; then
                    # Status 2 without a denial did not come from the engine unless
                    # the interpreter works. A shim that fails this way must not
                    # block every call when a later interpreter works.
                    if "$candidate" -I -S -c 'import sys' >/dev/null 2>&1; then
                        fail_closed "${jq_missing:-malformed engine denial or missing stderr reason}"
                    fi
                    continue
                fi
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
        if [[ -s "$scratch/err" ]]; then "$cat_bin" "$scratch/err" >&2; fi
        if [[ -s "$scratch/out" ]]; then "$cat_bin" "$scratch/out"; fi
        exit "$rc"
    done
done
if [[ -n $skipped_in_project ]]; then
    fail_closed "no working Python 3.11+ interpreter outside the project directory; install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)"
fi
fail_closed "no working Python 3.11+ interpreter; install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)"
