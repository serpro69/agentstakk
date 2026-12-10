# Changelog

## Unreleased · Codex guard failures block

Not released yet. On Codex 0.173.0 and later, a call is refused when its guard handler fails or times out. Until now Codex ran such a call. [Hook failures](../user-guide/configuration.md#hooks)

- **Codex users** review the guard once, because its handlers changed. Close open Codex sessions before upgrading, review the three handlers in `/hooks` in plain `codex`, then start a fresh session. On Codex 0.173.0 and later, every call the guard checks is refused until that review. [Codex guard](../providers/codex.md#permission-guard)
- **Codex before 0.173.0** still runs a call whose guard handler fails or times out. Update Codex.
- **The guard no longer runs `bash`, `git`, `jq`, `cat`, `grep`, `mktemp` or `rm` from `PATH`** while a standard directory has them. Until now the Codex adapters took all of them from `PATH`, and the wrapper took `jq`. A file of one of those names in a `PATH` directory the agent can write, such as an activated virtual environment in the project, ran in the hook: a `bash` there replaced the Codex guard, and a `cat` there chose what it read. [Hooks](../user-guide/configuration.md#hooks) · [ADR 0017](../adr/0017-python-311-floor.md)
- **Guard behavior:** a heredoc inside `$(…)` or `<(…)` is checked as code when the command around it runs the substitution's output, as in `bash -c "$(cat <<'EOF' … )"`, `eval`, `bash <(…)` or `printf %s "$(…)" | bash`. Until now such a body was kept as data. `git commit -m "$(cat <<'EOF' … )"` and the `gh` message options keep their text. [Guard configuration](../user-guide/configuration.md#guard-configuration)
- **Guard behavior:** words that `xargs` reads from a heredoc, a here-string or a piped `echo` or `printf` in the same call are checked as operands of the command it runs. `echo .claude/settings.json | xargs tee` used to empty the protected file. [Guard configuration](../user-guide/configuration.md#guard-configuration)
- **NixOS** loses the Codex guard, which Codex now starts with `/bin/bash`. The Claude hook already needed `/bin/bash`.
- **macOS needs a working `/usr/bin/git`** for the Codex guard, which now runs it before any `git` on `PATH`. Without the Command Line Tools or Xcode, or after a macOS upgrade has invalidated them, the guard refuses every call it checks; `xcode-select --install` is one remedy. On any host, the same holds for a repository in a format the standard `git` is too old to read.
- **Guard behavior:** the name `jq` in `/opt/homebrew/bin` and `/usr/local/bin` is a protected path, as the interpreter names there are. [Protected configuration](../user-guide/configuration.md#protected-configuration)
- **Codex projects without capy's hooks** no longer have `curl`, `wget` or inline HTTP in shell commands denied. The Codex guard stood in for capy's HTTP routing while a project had not registered capy's own hooks; it no longer does. Capy v0.17.1 or later supplies that routing: run `capy setup --platform codex` in the project and review its hooks in `/hooks`. [Capy hooks](../providers/codex.md#capy-hooks)

## v0.28.0 · Python 3.11

Released December 3, 2026. `kk`, its installer and the permission guard need Python 3.11 or newer. This is the first release that enforces a Python version, and it is a breaking change. The interpreter can sit beside an older `python3`: kk and the guard look for `python3.19` down to `python3.11` in the standard Homebrew, system and uv locations, then on `PATH`, and try `python3` last. [ADR 0017](../adr/0017-python-311-floor.md) · [Release notes](https://github.com/serpro69/agentstakk/releases/tag/v0.28.0)

- **Everyone whose system Python is older** installs a Python 3.11+ first: uv on any OS (`uv python install 3.12`), Homebrew on macOS, or the distribution's `python3.11` package. That covers a Mac with only the Command Line Tools Python, RHEL 9 and its rebuilds, Amazon Linux 2023, Ubuntu 22.04 and older hosts. `python3` itself can stay as it is. The guard's search skips interpreters whose directory is in the project, such as a project's virtual environment. [Install](../getting-started/install.md#install)
- **Plugin-only users** get no installer check first. Once the plugin updates on a host without Python 3.11+, the guard denies every call it checks and names the install routes. [Plugin-only setup](../getting-started/plugin-only.md)
- **Codex users** review the guard once, because its bundle changed. Close open Codex sessions before upgrading, review the three handlers in `/hooks` in plain `codex`, then start a fresh session. [Codex guard](../providers/codex.md#permission-guard)
- **Upgrading from v0.27.x or v0.26.x under an older `python3`:** `kk upgrade` stops after staging and prints a command of the form `KK_HOME=<home> <home>/staging/<version>/kk/bin/kk upgrade`. Run it; it finishes the upgrade under your Python 3.11+. Two setups stop before staging instead, with no such command: if your only Python 3.11+ is uv's in `~/.local/bin`, put that directory on `PATH` for the upgrade; if it is a pyenv version selected only by one project's `.python-version`, select it globally. Rolling back to v0.27.x needs Python 3.11+ too, or the retained release's own dispatcher: `<home>/releases/<version>/kk/bin/kk rollback`.
- **Guard behavior:** the interpreter names in `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin` are protected paths, so a copy into one of those directories must name its destination file, and `ln -f` with a protected interpreter is refused. Inline code whose write calls take too much reading is refused instead of being read up to the hook's time limit. [Guard configuration](../user-guide/configuration.md#guard-configuration)

## v0.26.0 · Agentstakk

Released November 23, 2026. The project moved from `serpro69/claude-toolbox` to `serpro69/agentstakk`. The workflow plugin and skill prefix keep the name `kk`. This release adds the `kk` command for installation-wide upgrades, provider launchers and offline rollback. [Release notes](https://github.com/serpro69/agentstakk/releases/tag/v0.26.0)

- **Template users** install kk on each machine. In each repository with `.github/template-state.json`, `kk migrate` previews a sync to the last full template and then previews removal of the template files. Repositories still using a sync script older than v0.21.0 must pin ordinary sync to `v0.26.0-rc.4` until migration. [Migration guide](../user-guide/template-sync.md)
- **Plugin-only users** switch from `kk@claude-toolbox` to `kk@agentstakk` in their provider’s marketplace. Machine installs register their own plugins under `agentstakk-local`. [Plugin-only switch](../getting-started/plugin-only.md#switch-an-existing-git-marketplace-installation)
- **Upstream clones and bookmarks** can use the new repository and Pages URLs. [Rename details](../getting-started/install.md#move-an-existing-installation-to-agentstakk)

See [all releases](https://github.com/serpro69/agentstakk/releases) for the full history.
