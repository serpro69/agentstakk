"""Read Codex's effective guard handlers for one workspace without changing trust."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
from collections.abc import Iterable, Sequence

from . import claude, codex_app, codex_plugins, mixed, notice, payload
from .codex_plugins import GUARD_ID
from .payload import JSONObject
from .state import ReleaseRecord


REVIEW_UI = "/hooks in plain codex (no named profile)"
BLOCK_ON_FAILURE_VERSION = "0.173.0"
NoTrustMethod = codex_app.NoMethod  # hooks/list is the only method the trust read requests.


def failure_warning(executable: str = "codex") -> str | None:
    """Check the installed CLI each time. A guard trust receipt outlives a Codex upgrade or downgrade."""
    try:
        result = subprocess.run([executable, "--version"], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, check=True, timeout=5)
        version = result.stdout.strip().removeprefix("codex-cli ")
        if notice.newer("v" + BLOCK_ON_FAILURE_VERSION, "v" + version):
            return (f"Codex {version} runs the tool call if a guard handler fails or times out. "
                    f"Upgrade Codex to {BLOCK_ON_FAILURE_VERSION} or later to block the call.")
    except (OSError, ValueError, subprocess.SubprocessError):
        return ("Could not determine the Codex version. Blocking tool calls when a guard handler fails "
                f"requires Codex {BLOCK_ON_FAILURE_VERSION} or later. Check codex --version.")
    return None


def hooks(directory: Path, workspace: Path, flags: Sequence[str], executable: str) -> list[JSONObject]:
    result, = codex_app.session(directory, workspace, flags, executable,
                                [("hooks/list", {"cwds": [str(workspace)]})], 10)
    rows = result["data"]
    if len(rows) != 1 or rows[0]["cwd"] != str(workspace) or rows[0]["errors"]:
        raise ValueError("Codex could not list hooks for " + str(workspace))
    return rows[0]["hooks"]


def check(release: Path, directory: Path, workspace: Path, flags: Sequence[str] = (), *, acknowledged: bool = False,
          prompt: bool = False, executable: str | None = None) -> tuple[str, list[str]]:
    groups = payload.read_json(release / "kodex-guard/hooks/hooks.json")["hooks"]["PreToolUse"]
    try:
        rows = hooks(directory, workspace, flags, executable or codex_plugins.executable())
    except NoTrustMethod:
        _, issues = mixed.inspect("codex", workspace, directory)
        if issues:
            return "awaiting review", issues
        if not acknowledged and prompt and sys.stdin.isatty():
            print("Codex cannot report hook trust. Have you reviewed and enabled all kk-guard hooks "
                  "in {}? [y/N] ".format(REVIEW_UI), end="", file=sys.stderr, flush=True)
            acknowledged = sys.stdin.readline().strip().lower() in ("y", "yes")
        if acknowledged:
            return "unverified", ["this Codex has no hooks/list method"]
        return "awaiting review", ["review the guard in {}, then run kk apply to acknowledge".format(REVIEW_UI)]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return "awaiting review", ["could not verify Codex guard: " + str(exc)]
    listed = {h["key"]: h for h in rows if h.get("pluginId") == GUARD_ID and h.get("source") == "plugin"}
    issues: list[str] = []
    if any(h.get("source") == "plugin" and h.get("enabled") is True
           and h.get("pluginId") in (*claude.OTHER_PLUGINS, *mixed.OTHER_GUARDS) for h in rows):
        issues.append("other marketplace hooks also apply in this workspace")
    for i, group in enumerate(groups):
        for j, handler in enumerate(group["hooks"]):
            key = "{}:hooks/hooks.json:pre_tool_use:{}:{}".format(GUARD_ID, i, j)
            hook = listed.get(key)
            if hook is None:
                issue = "absent; check features.hooks, features.plugins and plugins.{}.enabled".format(GUARD_ID)
            elif hook.get("matcher") != group["matcher"] or hook.get("command") != handler["command"]:
                issue = "registration differs from the release; repair the installed guard"
            elif hook.get("enabled") is not True:
                issue = "disabled; enable it in " + REVIEW_UI
            elif hook.get("trustStatus") != "trusted":
                issue = "{}; review it in {}".format(hook.get("trustStatus", "unknown"), REVIEW_UI)
            else:
                continue
            issues.append("{}: {}".format(group["matcher"], issue))
    return ("awaiting review" if issues else "ready"), issues


def machine(release: Path, saved: ReleaseRecord, *, prompt: bool = False, inventory_issues: list[str] | None = None,
            workspace: Path = Path("/")) -> tuple[str, list[str]]:
    assert "codex_snapshot" in saved  # Callers checked that Codex is configured for this release.
    # A caller's cwd and TMPDIR can both be inside a trusted repository.
    directory = Path(saved["codex_snapshot"]["directory"])
    if inventory_issues is None:
        _, inventory_issues = mixed.inspect("codex", workspace, directory)
    phase, details = check(release, directory, workspace,
                           acknowledged=saved.get("tools", {}).get("codex") == "unverified",
                           prompt=prompt and not inventory_issues)
    if inventory_issues:
        return "awaiting review", list(dict.fromkeys([*inventory_issues, *details]))
    return phase, details


def report(phase: str, issues: Iterable[str]) -> None:
    print("codex: " + phase)
    for issue in issues:
        print("  " + issue)
    warning = failure_warning()
    if warning:
        print("  Warning: " + warning)
