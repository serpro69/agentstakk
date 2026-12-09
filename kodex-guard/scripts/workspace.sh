#!/usr/bin/env bash
# Shared by the three Codex adapters: where their utilities come from and
# which workspace's policy applies.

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

# The tool's requested directory can belong to a different repository. Only
# the hook's own working directory selects a workspace policy.
guard_workspace() (
    # Each failure here is handled where it happens. Bash 3.2, macOS's /bin/bash,
    # runs a caller's ERR trap inside the command substitution of the `if` below,
    # so outside a repository the adapter said it could not run and then ran.
    trap - ERR
    unset GIT_DIR GIT_COMMON_DIR GIT_WORK_TREE GIT_CEILING_DIRECTORIES
    local launch diagnostic
    launch=$(pwd -P) || return 1
    # A git that PATH finds first could name another workspace, and so another
    # policy. On macOS /usr/bin/git is a stub until the Command Line Tools are
    # installed; it fails, and the workspace then counts as undetermined.
    utility_resolve git || { printf '%s\n' 'kk guard: unable to determine workspace: git is missing' >&2; return 1; }
    # Send Git's absolute top level to our caller; capture stderr separately
    # so a Git warning cannot become part of the workspace path.
    exec 4>&1
    if diagnostic=$(LC_ALL=C "$utility" -C "$launch" rev-parse --show-toplevel 2>&1 >&4); then
        return 0
    elif [[ "$diagnostic" == "fatal: "[Nn]"ot a git repository (or any"* ]]; then
        printf '%s\n' "$launch"
    else
        # A failed Git executable, invalid worktree or unsafe ownership
        # cannot establish which repository's policy should apply.
        printf 'kk guard: unable to determine workspace: %s\n' "$diagnostic" >&2
        return 1
    fi
)
