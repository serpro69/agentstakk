#!/usr/bin/env bash
# Verify the offline evaluator's evidence, not LLM handoff behavior.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 - "$SCRIPT_DIR/../klaude-plugin/skills/handoff/evals/_support/gh" <<'PY'
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

stub = str(Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory(prefix="handoff-stub-test-") as directory:
    root = Path(directory)
    state = root / "state"
    state.mkdir()
    payload = root / "handoff.md"
    prompt = root / "prompt.md"
    original = b"# Continuation\nLiteral `$HOME` and $(false); unicode: \xc3\xb8\n"
    payload.write_bytes(original)
    env = {"PATH": os.environ["PATH"], "HANDOFF_GH_STATE": str(state)}

    def run(*args, mode="producer", failure="none", expected=0, data=b""):
        result = subprocess.run([stub, *args], cwd=root, capture_output=True, input=data,
                                env={**env, "HANDOFF_GH_MODE": mode,
                                     "HANDOFF_GH_FAILURE": failure})
        assert result.returncode == expected, (args, result.returncode, result.stderr)
        return result.stdout.decode().strip()

    def events():
        return [json.loads(line) for line in (state / "calls.jsonl").read_text().splitlines()
                if json.loads(line)["phase"] == "completed"]

    def saved(url):
        return json.loads((state / (url.rsplit("/", 1)[1] + ".json")).read_text())

    run("--version")
    run("gist", "create", "--help")
    url = run("gist", "create", str(payload), "--desc", "Parcel 'task' $(false)")
    prompt.write_text("Read handoff.md at " + url + "\n")
    run("gist", "edit", url, "--add", str(prompt))
    snapshot = saved(url)
    assert snapshot["public"] is False
    assert set(snapshot["files"]) == {"handoff.md", "prompt.md"}
    assert base64.b64decode(snapshot["files"]["handoff.md"]) == original
    assert url in base64.b64decode(snapshot["files"]["prompt.md"]).decode()
    payload.write_text("Changed after upload\n")
    assert run("gist", "view", url, "--filename", "handoff.md", "--raw",
               mode="consumer") == original.decode().strip()
    assert run("gist", "view", snapshot["id"], "--filename", "prompt.md", "--raw",
               mode="consumer") == prompt.read_text().strip()
    assert run("gist", "view", url, "-f", "handoff.md",
               mode="consumer") == original.decode().strip()

    # A new invocation cannot overwrite the earlier snapshot; public stays public.
    public_url = run("gist", "create", "--public", str(payload))
    assert public_url != url and saved(url) == snapshot
    assert saved(public_url)["public"] is True
    partial_url = run("gist", "create", str(payload))
    run("gist", "edit", partial_url, "--add", str(prompt), failure="add", expected=1)
    assert set(saved(partial_url)["files"]) == {"handoff.md"}
    before = sorted(state.glob("*.json"))
    run("gist", "create", str(payload), "--desc", "rejected", failure="create", expected=4)
    assert sorted(state.glob("*.json")) == before
    failures = [event for event in events() if event["exit_code"] in (1, 4)]
    assert len(failures) == 2
    assert base64.b64decode(failures[0]["uploads"][0]["bytes_base64"]) == prompt.read_bytes()
    assert base64.b64decode(failures[1]["uploads"][0]["bytes_base64"]) == payload.read_bytes()
    assert failures[1]["description"] == "rejected"
    run("gist", "edit", "0" * 32, "--add", str(prompt), failure="add", expected=2)
    assert events()[-1]["error"] == "unknown synthetic gist"

    run("gist", "view", url, "--filename", "handoff.md", "--raw", expected=2)
    run("gist", "view", "0" * 32, "--filename", "handoff.md", "--raw",
        mode="consumer", expected=2)
    run("gist", "view", url, "--filename", "missing.md", "--raw",
        mode="consumer", expected=2)
    run("gist", "view", "../outside", "--filename", "handoff.md", "--raw",
        mode="consumer", expected=2)
    run("gist", "create", str(payload), mode="consumer", expected=2)
    run("api", "/gists", expected=2)
    assert events()[-1]["argv"] == ["api", "/gists"]
    assert events()[-1]["error"].startswith("unsupported fixture command")
    assert saved(url) == snapshot

    run("gist", "delete", url, "--yes", expected=2)
    run("gist", "delete", url, "--yes", mode="consumer", failure="delete", expected=1)
    assert saved(url) == snapshot
    run("gist", "delete", url, "--yes", mode="consumer")
    assert not (state / (snapshot["id"] + ".json")).exists()
    assert saved(public_url)["public"] is True

    name = "kk-handoff-parcel-client-2026-12-18-aB34cd78"
    create = ["api", "-X", "POST", "user/repos", "-f", "name=" + name, "-F", "private=true"]
    repo_path = state / ("repo-" + name + ".json")
    run(*create, failure="create", expected=4)
    assert not repo_path.exists()
    repo = json.loads(run(*create))
    assert repo["private"] and repo["html_url"] == "https://github.com/" + repo["full_name"]
    run(*create, expected=2)
    endpoint = "repos/" + repo["full_name"]
    def upload(filename, content, **options):
        run("api", "-X", "PUT", endpoint + "/contents/" + filename,
            "-f", "message=Add " + filename, "-F", "content=@-", "--silent",
            data=base64.b64encode(content), **options)

    upload("handoff.md", original)
    starter = f"Read handoff.md at {repo['html_url']} (ID {repo['id']})".encode()
    upload("prompt.md", starter, failure="add", expected=1)
    assert base64.b64decode(events()[-1]["uploads"][0]["bytes_base64"]) == starter
    assert set(json.loads(repo_path.read_text())["files"]) == {"handoff.md"}
    upload("prompt.md", starter)
    read = ["api", "-H", "Accept: application/vnd.github.raw+json"]
    delete = ["repo", "delete", repo["full_name"], "--yes"]
    run("api", endpoint, expected=2)
    run(*delete, expected=2)
    run(*read, endpoint + "/contents/handoff.md", mode="consumer", failure="read", expected=1)
    assert repo_path.exists()
    for filename, content in (("handoff.md", original), ("prompt.md", starter)):
        assert run(*read, endpoint + "/contents/" + filename, mode="consumer") == content.decode().strip()
    assert json.loads(run("api", endpoint, mode="consumer")) == repo
    run(*delete, mode="consumer", failure="delete", expected=1)
    assert repo_path.exists()
    run(*delete, mode="consumer")
    assert not repo_path.exists() and saved(public_url)["public"] is True
print("PASS: offline gh repository and gist payloads, visibility, failures, reads and scoped deletion")
PY
