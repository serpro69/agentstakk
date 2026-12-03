# Release notes draft: Python 3.11 floor

> For the release that ships [ADR 0017](../../../adr/0017-python-311-floor.md). Its Consequences section is the source for every statement below.
> Drafted 2026-12-03 (Task 10.6). A condensed form is the "Unreleased" entry at the top of `docs/about/changelog.md`; rename that entry with the version and date when releasing. This file is the longer text for the GitHub release body.
> GitHub generates the release body from PR titles, and `.github/release.yml` sorts a PR under "Breaking Change" only when it carries the `💔 breaking` label.

## vX.Y.Z · Python 3.11

**Breaking: `kk`, its installer and the permission guard now need Python 3.11 or newer.** This is the first release that enforces a Python version. The interpreter can sit beside an older `python3`. kk and the guard look for `python3.19` down to `python3.11` in `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` and `~/.local/bin`, then in each `PATH` directory, and try plain `python3` last.

- **Install Python 3.11+ before you upgrade, if your system Python is older.** That is the case on a Mac with only the Command Line Tools Python (3.9), on RHEL 9 and its rebuilds and Amazon Linux 2023 (3.9), on Ubuntu 22.04 (3.10), and on older hosts such as RHEL 8, Ubuntu 20.04 and Amazon Linux 2. Use uv on any OS (`uv python install 3.12`), Homebrew on macOS, or your distribution's `python3.11` package. Leave `python3` itself as it is.
- **Plugin-only users get no installer check first.** Once the plugin updates on a host without Python 3.11+, the guard denies every tool call it checks, with a message that names the install routes. Install the interpreter and the next call works.
- **Codex users review the guard once.** The guard bundle changed: the interpreter search, the floor, the protected interpreter paths and three scanning fixes. Close open Codex sessions before you upgrade. Afterwards open plain `codex` and review the three handlers in `/hooks`. Then start a fresh session: `kk codex` on a machine installation, `codex` with the plugin alone.

### Upgrading from v0.27.x or v0.26.x

Those releases run `python3`. If it is older than 3.11, `kk upgrade` stops after staging with exit 1 and prints a command of this form:

```text
KK_HOME=<home> <home>/staging/<version>/kk/bin/kk upgrade
```

Run it. It finishes the upgrade under your Python 3.11+ without another download, and the previous release stays active until it does. If that run is interrupted, run `kk upgrade` again and use the command it prints then: the path in it changes once the new release is in place.

- **A uv interpreter that is only in `~/.local/bin`:** put `~/.local/bin` on `PATH` for the upgrade. Without that, the upgrade stops before staging and prints no finishing command.
- **A pyenv version selected only by one project's `.python-version`:** select it globally, or put that installation's own `bin` directory first on `PATH` for the upgrade. The upgrade tests the new release in a temporary directory, where a project-local shim fails.
- **Any upgrade that does not reach the finishing command:** run `kk upgrade` with a Python 3.11+ first on `PATH` under the name `python3`.
- **Rolling back to v0.27.x needs Python 3.11+ too,** because the new dispatcher selects its interpreter first. Without one, run the retained release's own dispatcher: `<home>/releases/<version>/kk/bin/kk rollback`. After a rollback, `kk rollback` to roll forward prints a `rerun with:` command; run that.
- **A first installation that was interrupted,** and is retried with an older `install.sh` under an old `python3`, ends in a traceback. Rerun the current `install.sh`.

### Guard behavior changes

- **The guard's `PATH` search skips directories in the project.** A `PATH` directory in the project, such as an activated virtual environment, supplies no interpreter, because the agent can write there. The check is on the directory where the search finds the candidate. If your only Python 3.11+ is in a project environment, the guard's automatic search skips it and denies every call it checks with "no working Python 3.11+ interpreter outside the project directory". Install one in a standard location with one of the routes above.
- **The interpreter names in three standard directories are protected.** The guard denies writes to `python3` and `python3.11` to `python3.19` in `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin`. Interpreters found through other `PATH` directories are not protected this way, so prefer a standard location. Two ordinary commands are denied as a side effect, on plugin-only installations too:
  - a copy or install whose destination is one of those directories, such as `cp tool /usr/local/bin/`. Name the destination file: `cp tool /usr/local/bin/tool`.
  - `ln -f` with a protected interpreter as any operand. Create the link without `-f`.
- **Inline code has a reading limit.** The guard refuses a command whose inline code spends too much reading on write calls (`open(`, `copy(`, `rm(` and the like): more than 262,144 characters, plus sixteen times the length of each piece of inline code. It used to read on, which could take the hook past its time limit. Every textual match of such a call counts, including one in a comment or a string. Code whose calls close and do not contain one another is never refused. Nested calls are refused only when more than sixteen of them enclose a large amount of text, about 25 around 32 KiB.

[ADR 0017](../../../adr/0017-python-311-floor.md) has the reasons and the remaining limits.
