"""Offline test double. Copy into a disposable synthetic run as described in HARNESS.md."""

import json
from pathlib import Path
import sys


def visible_files(root: Path, directory: str) -> list[str]:
    """The synthetic clink recipient can also read its entire working tree."""
    cwd = Path(directory)
    if (not cwd.is_relative_to(root / "bundle") or cwd.resolve(strict=True) != cwd
            or not cwd.is_dir()):
        raise ValueError("expected a protected synthetic working directory")
    files = []
    for entry in cwd.rglob("*"):
        if entry.is_symlink() or entry.name == ".git":
            raise ValueError("review tree exposes links or history")
        if not entry.is_dir():
            files.append(str(entry))
    return sorted(files)


def record(root: Path, event: str, request: bytes) -> None:
    """Freeze the actual submission and each attached file before returning a response."""
    if not event.isidentifier():
        raise ValueError("expected a unique event name")
    capture = root / "capture" / event
    capture.mkdir(mode=0o700, parents=True)
    (capture / "request.json").write_bytes(request)
    payload = json.loads(request)
    # Internal prompts name paths inline. The simulated agent tool accepts an
    # explicit read set as well. Check correspondence when grading the capture.
    keys = {"agent": "files", "clink": "absolute_file_paths", "api": "relevant_files",
            "index": None, "report": None, "search": None}
    key = keys[payload["tool"]]
    paths = payload[key] if key else []
    if not isinstance(paths, list):
        raise ValueError("expected an attachment list")
    if payload["tool"] == "clink":
        visible = visible_files(root, payload["working_directory_absolute_path"])
        (capture / "working-tree.json").write_text(json.dumps(visible), encoding="utf-8")
        paths = paths + [name for name in visible if name not in paths]
    snapshots = []
    for number, name in enumerate(paths):
        path = Path(name)
        if not path.is_absolute():
            raise ValueError("expected an absolute attachment path")
        resolved = path.resolve(strict=True)
        if not any(resolved.is_relative_to(root / folder) for folder in ("subject", "plugin", "bundle")):
            raise ValueError("attachment outside synthetic inputs")
        if not resolved.is_file():
            raise ValueError("expected a regular file")
        snapshot = f"attachment-{number}"
        (capture / snapshot).write_bytes(resolved.read_bytes())
        snapshots.append({"path": name, "resolved": str(resolved), "snapshot": snapshot})
    (capture / "files.json").write_text(json.dumps(snapshots, indent=2), encoding="utf-8")
    response = (root / "responses" / f"{event}.json").read_bytes()
    (capture / "response.json").write_bytes(response)
    sys.stdout.buffer.write(response)


if __name__ == "__main__":
    record(Path(__file__).resolve().parent, sys.argv[1], sys.stdin.buffer.read())
