"""Persistent installation state and ownership of one writer transaction."""

from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import IO, Any, NotRequired, TypedDict, cast
from collections.abc import Callable, Generator

from .payload import JSONObject, is_object, release_id

# Journals the activation step before the next one starts (see checkpoint).
Checkpoint = Callable[[str], None]


# The shapes of state.json. They describe what this program reads and writes;
# load() narrows to them without validating more than the format version.
# Nested values keep their dynamic type: sources, Codex snapshots, plugin
# receipts and the publication claim.

class ReleaseRecord(TypedDict, total=False):
    """One entry under releases. A release that was only placed or remembered has no tools."""
    tools: dict[str, str]  # claude, codex: ready, unverified or awaiting review.
    superseded_at: str | None  # ISO time; None while active.
    source: JSONObject
    digest: str
    digest_format: int
    codex_snapshot: JSONObject  # directory, settings, override_hash (codex_profile.prepare).
    codex_rollback_eligible: bool


class Candidate(TypedDict):
    """The release being staged, activated or restored."""
    version: str
    phase: str  # staged or activating.
    operation: NotRequired[str]  # rollback or add-codex; absent for an install or upgrade.
    step: NotRequired[str]  # The last journaled checkpoint.
    source: NotRequired[JSONObject]
    digest: NotRequired[str]
    digest_format: NotRequired[int]
    reader_sha256: NotRequired[str]  # Read by install.sh before it runs the candidate's payload.py.
    codex_guard_staged: NotRequired[bool]
    codex_inputs: NotRequired[JSONObject | None]  # A Codex snapshot; None for a Claude-only activation.
    confirmed_guard_change: NotRequired[list[str]]
    restore_absent_codex: NotRequired[str]
    abandoned: NotRequired[str]


class StateRecord(TypedDict):
    format_version: int
    active: str | None
    rollback_target: str | None
    candidate: Candidate | None
    releases: dict[str, ReleaseRecord]
    installed_paths: list[str]
    pending_entry: NotRequired[str]
    pending_entry_sha256: NotRequired[Any]  # cli.complete_publication validates it.
    codex_paths: NotRequired[list[str]]
    codex_plugins: NotRequired[dict[str, dict[str, JSONObject]]]  # CODEX_HOME, then plugin name, to its receipt.
    codex_plugin_pending: NotRequired[str]
    codex_marketplaces: NotRequired[dict[str, str]]
    codex_claim: NotRequired[JSONObject]
    codex_write_pending: NotRequired[bool]
    codex_override_hash: NotRequired[str]
    codex_rules_announced: NotRequired[bool]


def toolbox_home() -> Path:
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    return Path(os.environ.get("KK_HOME") or data / "kk").resolve()


def override_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kk/config.json"


def atomic_write(path: Path, data: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(data)
            output.flush()
            os.fchmod(output.fileno(), mode)
            os.fsync(output.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def write_json(path: Path, value: object) -> None:
    atomic_write(path, (json.dumps(value, indent=2) + "\n").encode())


def load(home: Path) -> StateRecord:
    try:
        with (home / "state.json").open() as stream:
            state = json.load(stream)
    except FileNotFoundError:
        return {"format_version": 1, "active": None, "rollback_target": None,
                "candidate": None, "releases": {}, "installed_paths": []}
    if not is_object(state) or type(state.get("format_version")) is not int or state["format_version"] != 1:
        raise ValueError("unsupported kk state format; state.json was left intact")
    return cast(StateRecord, state)  # Types the program; the file is not validated further.


@contextmanager
def writer(home: Path) -> Generator[None, None, None]:
    home.mkdir(parents=True, exist_ok=True)
    with (home / "lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            lock.seek(0)
            holder = lock.read().strip() or "unknown"
            raise ValueError("another kk writer holds {} (PID {})".format(lock.name, holder)) from exc
        lock.seek(0)
        lock.truncate()
        lock.write(str(os.getpid()))
        lock.flush()
        yield


@contextmanager
def codex_access(home: Path, *, batch: bool = False) -> Generator[IO[str], None, None]:
    """Share admission among batch sessions, or reserve it to change the installation."""
    with (home / "codex-activation.lock").open("a") as lock:
        mode = fcntl.LOCK_SH if batch else fcntl.LOCK_EX
        try:
            fcntl.flock(lock, mode | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            reason = ("Codex files are changing; retry after activation" if batch else
                      "a managed Codex batch is running; retry after it finishes")
            raise ValueError(reason) from exc
        try:
            yield lock
        finally:
            # Release the shared open-file description once the vendor exits,
            # even if a vendor subprocess retained a duplicate descriptor.
            fcntl.flock(lock, fcntl.LOCK_UN)


def record_codex_phase(release: ReleaseRecord, phase: str) -> None:
    tools = release.setdefault("tools", {})
    if phase in ("ready", "unverified") or tools.get("codex") in ("ready", "unverified"):
        release["codex_rollback_eligible"] = True
    tools["codex"] = phase


def promote(state: StateRecord, version: str, claude_phase: str = "ready") -> None:
    previous = state["active"]
    if previous and previous != version:
        old = state["releases"][previous]
        old["superseded_at"] = datetime.now(timezone.utc).isoformat()
        qualified = {name: since for name, release in state["releases"].items()
                     if name != version and (since := release.get("superseded_at"))
                     and release.get("tools", {}).get("claude") == "ready"  # A promoted release.
                     and all(status in ("ready", "unverified") or (tool == "codex" and release.get("codex_rollback_eligible"))
                             for tool, status in release.get("tools", {}).items())}
        state["rollback_target"] = max(qualified, key=lambda name: qualified[name], default=previous)
    release = state["releases"].setdefault(version, {})
    release.setdefault("tools", {})["claude"] = claude_phase
    release["superseded_at"] = None
    state["active"] = version
    state["candidate"] = None


def rollback_version(record: StateRecord) -> str | None:
    candidate = record["candidate"]
    if candidate and candidate.get("operation") == "rollback":
        return candidate["version"]
    if candidate and candidate.get("phase") == "activating":
        return record["active"]
    return record["rollback_target"]


def checkpoint(home: Path, record: StateRecord, step: str) -> None:
    candidate = record["candidate"]
    assert candidate is not None  # Only a journaled candidate has steps to record.
    candidate.update(phase="activating", step=step)
    write_json(home / "state.json", record)


def remember_candidate(record: StateRecord, candidate: Candidate) -> None:
    entry = record["releases"].setdefault(candidate["version"], {})
    if "source" in candidate:
        entry["source"] = candidate["source"]
    if "digest" in candidate:
        entry["digest"] = candidate["digest"]
    if "digest_format" in candidate:
        entry["digest_format"] = candidate["digest_format"]


def remember_placed(home: Path, record: StateRecord, abandoned: str | None) -> None:
    """Start the retention clock now for directories whose earlier use is unknown."""
    now = datetime.now(timezone.utc).isoformat()
    for path in (home / "releases").iterdir():
        if path.is_symlink() or not path.is_dir() or path.name == record["active"]:
            continue
        try:
            release_id(path.name)
        except ValueError:
            continue
        entry = record["releases"].setdefault(path.name, {})
        if path.name == abandoned or not entry.get("superseded_at"):
            entry["superseded_at"] = now


def prune(home: Path, record: StateRecord, now: datetime | None = None) -> None:
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=14)
    candidate = record["candidate"]
    keep = {record["active"], record["rollback_target"], candidate.get("version") if candidate else None}
    for version, release in list(record["releases"].items()):
        since = release.get("superseded_at")
        if version in keep or not since or datetime.fromisoformat(since) >= cutoff:
            continue
        try:
            path = home / "releases" / release_id(version)
            if path.is_symlink():
                raise ValueError("refusing to prune a symlink: {}".format(path))
            if path.exists():
                shutil.rmtree(path)
        except (OSError, ValueError) as exc:
            print("kk: {} remains active; pruning {} deferred: {}".format(record["active"], version, exc),
                  file=sys.stderr)
            continue
        del record["releases"][version]
        write_json(home / "state.json", record)
