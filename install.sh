#!/usr/bin/env bash
# Run from a checkout or pipe this standalone installer to bash.
set -euo pipefail

root=${KK_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/kk}
link=$HOME/.local/bin/kk
found=$(command -v kk || true)
if [[ -n "$found" && "$found" != "$link" && ! "$found" -ef "$link" ]]; then
    printf 'kk: PATH selects %s ahead of the installer link %s\n' "$found" "$link" >&2
fi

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

# Pass 1 names prove their version. PATH and bare python3 may be shims for
# unselected versions or older interpreters, so each is started once to check;
# pass 3 lists /usr/bin/python3 and the like again when PATH contains them.
kk_python=
probed=()
for pass in 1 2 3; do
    kk_python_candidates_fill "$pass"
    for candidate in ${kk_python_candidates[@]+"${kk_python_candidates[@]}"}; do
        command -v -- "$candidate" >/dev/null 2>&1 || continue
        if [[ $pass == 1 ]]; then
            kk_python=$candidate
            break 2
        fi
        for seen in ${probed[@]+"${probed[@]}"}; do
            if [[ $seen == "$candidate" ]]; then continue 2; fi
        done
        probed+=("$candidate")
        if "$candidate" -I -c 'import sys; sys.exit(sys.version_info < (3, 11))' </dev/null >/dev/null 2>&1; then
            kk_python=$candidate
            break 2
        fi
    done
done
if [[ -z $kk_python ]]; then
    printf '%s\n' "kk: no Python 3.11+ interpreter found; install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)" >&2
    exit 1
fi

# Hold the same writer lock while resolving the journal,
# downloading the pinned archive, and handing it to the release's install code.
exec "$kk_python" -I -B - "$root" "$@" <<'PY'
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlopen

# Keep this bootstrap parseable by older interpreters so it can say why it stops.
if sys.version_info < (3, 11):
    sys.exit("kk: Python 3.11 or newer is required; {} found; install it with uv, Homebrew, "
             "or your distribution's python3.11 package".format(".".join(map(str, sys.version_info[:3]))))


UPSTREAM = "serpro69/agentstakk"


def canonical_repository(repo):
    # The standalone installer runs before kk/lib is available.
    if not isinstance(repo, str):
        raise ValueError("KK_REPOSITORY must be a GitHub owner/repository")
    if repo.lower() in ("serpro69/claude-toolbox", "serpro69/claude-starter-kit", UPSTREAM):
        return UPSTREAM
    return repo


def package(root):
    lib = root / "kk/lib"
    return runpy.run_path(str(lib / "run.py"))["load_cli"](lib, "_kk_bootstrap")


def intact(directory, candidate):
    reader = directory / "kk/lib/payload.py"
    try:
        if directory.is_symlink() or directory not in reader.resolve().parents or not reader.is_file():
            return False
        if hashlib.sha256(reader.read_bytes()).hexdigest() != candidate["reader_sha256"]:
            return False
        fingerprint = runpy.run_path(str(reader))["fingerprint"]
        return fingerprint(directory) == candidate["digest"]
    except (OSError, ValueError, RuntimeError) as error:
        print("kk: cannot verify pending candidate {}: {}".format(directory, error), file=sys.stderr)
        return False


def install(home, args):
    journal = home / "state.json"
    try:
        record = json.loads(journal.read_bytes())
    except FileNotFoundError:
        record = {}
    else:
        if not isinstance(record, dict) or type(record.get("format_version")) is not int or record["format_version"] != 1:
            raise ValueError("unsupported kk state format")
    if record.get("active"):
        if record.get("pending_entry"):
            raise ValueError("dispatcher publication pending; run kk upgrade to finish or kk rollback to restore")
        if record.get("candidate"):
            raise ValueError("mixed installation; run kk status for recovery commands")
        print("Already installed:", record["active"])
        return

    candidate = record.get("candidate")
    if args.local and (not candidate or {"local": str(args.local.resolve())} != candidate["source"]):
        package(args.local.resolve()).install_locked(home, args)
        return
    repo = canonical_repository(os.environ.get("KK_REPOSITORY", UPSTREAM))
    if candidate and args.version:
        saved = candidate["source"]
        if saved.get("tag") != args.version or canonical_repository(saved.get("repository", "")) != repo:
            candidate = None
    if candidate:
        # Older installers compare the saved spelling literally when resuming.
        if "repository" in candidate["source"]:
            os.environ["KK_REPOSITORY"] = candidate["source"]["repository"]
            repo = canonical_repository(candidate["source"]["repository"])
        version = candidate["version"]
        if not re.fullmatch(r"(v[0-9][0-9A-Za-z.+-]*|local-[0-9a-f]{32})", version):
            raise ValueError("invalid candidate in state.json")
        for directory in (home / "staging" / version, home / "releases" / version):
            if intact(directory, candidate):
                package(directory).install_locked(home, args)
                return
        if args.local:
            package(args.local.resolve()).install_locked(home, args)
            return
        if not args.version and not args.local:
            source = candidate["source"]
            if "local" in source:
                args.local = Path(source["local"])
                package(args.local).install_locked(home, args)
                return
            args.version = source["tag"]

    if not candidate:
        os.environ["KK_REPOSITORY"] = repo
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or any(
            part in (".", "..") for part in repo.split("/")):
        raise ValueError("KK_REPOSITORY must be a GitHub owner/repository")
    api = "https://api.github.com/repos/" + repo
    if not args.version:
        with urlopen(api + "/releases/latest", timeout=30) as response:
            args.version = json.load(response)["tag_name"]
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", args.version):
        raise ValueError("invalid release tag")

    with tempfile.TemporaryDirectory(prefix="kk-bootstrap-") as scratch:
        work = Path(scratch)
        archive = work / "release.tar.gz"
        with urlopen(api + "/tarball/" + args.version, timeout=60) as response, archive.open("wb") as output:
            shutil.copyfileobj(response, output)
        # Bootstrap only ordinary installer source files from the same archive.
        # Destination ancestors are created here and archive links are never followed.
        with tarfile.open(archive, "r:*") as tar:
            prefix = None
            for member in tar:
                name = PurePosixPath(member.name)
                parts = name.parts
                if not parts or name.is_absolute() or ".." in parts:
                    raise ValueError("unsafe archive member: " + member.name)
                if prefix is None:
                    prefix = parts[0]
                elif parts[0] != prefix:
                    raise ValueError("multiple roots in release archive")
                name = parts[1:]
                if name != ("kk", "payload.json") and not (
                        len(name) == 3 and name[:2] == ("kk", "lib") and re.fullmatch(r"[A-Za-z_]+\.py", name[2])):
                    continue
                if not member.isreg():
                    raise ValueError("bootstrap source must be a regular file: " + member.name)
                destination = work.joinpath(*name)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source, destination.open("xb") as output:
                    shutil.copyfileobj(source, output)
        package(work).install_locked(home, args, archive_file=archive)


parser = argparse.ArgumentParser(prog="install.sh")
source = parser.add_mutually_exclusive_group()
source.add_argument("--version", metavar="TAG")
source.add_argument("--local", type=Path, metavar="CHECKOUT")
args = parser.parse_args(sys.argv[2:])
args.command = "install"
home = Path(sys.argv[1]).resolve()
try:
    home.mkdir(parents=True, exist_ok=True)
    with (home / "lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            raise SystemExit("kk: another kk writer holds {} (PID {})".format(lock.name, lock.read().strip()))
        lock.seek(0)
        lock.truncate()
        lock.write(str(os.getpid()))
        lock.flush()
        install(home, args)
except (OSError, ValueError, KeyError, tarfile.TarError, subprocess.SubprocessError) as error:
    sys.exit("kk: " + str(error))
PY
