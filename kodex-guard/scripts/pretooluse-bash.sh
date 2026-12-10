#!/usr/bin/env bash
# Codex shell calls go to the shared permission guard. HTTP routing belongs to
# capy's own Codex hooks, registered by `capy setup --platform codex`.
set -Eeuo pipefail

fail_closed() {
  trap - ERR
  printf '%s\n' 'kk guard: failure — Codex Bash adapter could not run; nothing was executed; repair the hook' >&2
  exit 2
}
trap fail_closed ERR HUP INT TERM
exec 3<&0 || fail_closed

# Builtins only up to workspace.sh, which says where the utilities come from.
case ${BASH_SOURCE[0]} in
  */*) SCRIPT_DIR=$(cd -- "${BASH_SOURCE[0]%/*}/" && pwd) ;;
  *) SCRIPT_DIR=$(pwd) ;;
esac
# shellcheck source=kodex-guard/scripts/workspace.sh
source "$SCRIPT_DIR/workspace.sh"
REPO_ROOT=$(guard_workspace) || fail_closed
export KK_GUARD_PROJECT_ROOT="$REPO_ROOT"
# $BASH is the path this shell was started by, /bin/bash in hooks.json; a bare
# bash would be looked up on PATH.
if "$BASH" "$SCRIPT_DIR/guard/guard.sh" --no-bytecode <&3; then
  exit 0
else
  status=$?
  # Exit 2 is a guard denial, already explained on stdout and stderr.
  if [[ "$status" == 2 ]]; then
    exit 2
  fi
  fail_closed
fi
