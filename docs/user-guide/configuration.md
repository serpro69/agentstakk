# Configuration

The machine installation supplies a Claude launch layer and Codex launch settings. Repositories can keep their own settings, instructions and project guard policy.

## How Configuration Works

Edit `${XDG_CONFIG_HOME:-$HOME/.config}/kk/config.json` for personal toolbox preferences. All keys are optional. Merge the keys you need into an existing file.

```json
{
  "launchNotice": false,
  "claude": {
    "defaults": {"skills": false},
    "optIn": {"webSearch": true},
    "settings": {"effortLevel": "medium"}
  },
  "codex": {
    "defaults": {"tui": false},
    "settings": {"model_reasoning_effort": "high"}
  }
}
```

**Claude.** Each `kk claude` launch builds a settings layer. The default effort is `high`. Baseline preferences yield to explicit user, project and local values, including individual environment variables. The baseline leaves model selection to Claude or the adopter. You can supply `claude.settings` and a `claude.settingsFile` path (relative to the override file or absolute). The file takes precedence over `claude.settings` for scalar preferences. A caller’s own `--settings` is composed too. The launcher appends the generated native secret denies to the final layer. Inspect it with `kk claude --print-layer`.

| Claude permission or preference | Machine default |
| --- | --- |
| `Skill(kk:*)` | Standing authorization for model-initiated calls to every matching skill, **including skills added by future releases**. Set `claude.defaults.skills` to `false` to review skill use individually. |
| Read access to the active release | Lets skills and reviewers read their bundled criteria. Set `claude.defaults.readRelease` to `false` to opt out. PAL needs a separate grant for its temporary review files. |
| `Bash(mkdir:*)` and `WebSearch` | Opt in separately with `claude.optIn.mkdir` and `claude.optIn.webSearch`. The legacy grants for `cat`, `grep`, `ls` and `sort` are dropped. |
| Statusline and instructions | The launcher supplies the statusline in trusted interactive wrapped sessions with hooks enabled. Set `claude.defaults.statusLine` to `false` to opt out. The plugin supplies behavioral instructions at session start and supports `claude.instructions`. |

**Codex.** Each `kk codex` launch passes its settings to plain `codex` as `-c` flags. The release defaults yield to a value set anywhere else: `config.toml`, trusted project configuration or your command line. Your `codex.optIn` and `codex.settings` values take precedence over `config.toml` and yield to trusted project configuration and to your own CLI flags. [Launch settings](../providers/codex.md#launch-settings)

- `codex.defaults` switches a release default off, so that Codex uses its own value. Its keys are `model`, `model_reasoning_effort`, `model_context_window`, `model_auto_compact_token_limit`, `project_doc_max_bytes`, `agents` and `tui`; set one to `false`.
- `codex.settings` sets Codex values, including your own value for a release default. Use the names Codex reports. Two release defaults have aliases that stop `kk apply`: write `agents.max_concurrent_threads_per_session` and `tui.effects.starfield`, not `agents.max_threads` and `tui.whimsy`. Top-level keys are plain names, with nested tables written as JSON objects.
- These values appear in the Codex command line. Keep `mcp_servers`, `model_providers`, `shell_environment_policy` and `otel` in `config.toml`; kk rejects them here. Write path values as absolute paths: Codex resolves a relative path in a flag from the directory it starts in. Configure hook and plugin enablement in native Codex settings too.

After editing overrides, run `kk apply`. It checks the values with your Codex CLI and updates the active release’s owned files offline. `kk status` and `kk codex` report pending edits.

There are two independent opt-ins:

1. **Approval and sandbox defaults.** Enable the values you want under `codex.optIn`: `"approval_policy": true` supplies `on-request`, `"approvals_reviewer": true` supplies `user`, and `"sandbox_mode": true` supplies `read-only`. Otherwise the machine owner’s native settings govern. With a sandbox or approval flag on the command line (`-s`/`--sandbox`, `-a`/`--ask-for-approval`, `--approve-for-me`, `--dangerously-bypass-approvals-and-sandbox` or `--yolo`), kk passes none of these three values for that launch. Migrated repositories keep their existing three project values until someone removes them.
2. **Account-wide native forbids.** Set `"nativeForbids": true` under `codex.optIn` and run `kk apply` to install `$CODEX_HOME/rules/kk.rules`. Those rules apply to **bare Codex and unrelated repositories** using that Codex home. Project settings and guard exceptions cannot loosen a native forbid. Switch it off and run `kk apply` to remove the toolbox-owned file.

Machine updates replace the previous per-repository sync PRs. Review the chosen release before upgrading. A local user install covers sessions that load its plugin. Hosts without it, including fresh CI runners and cloud sessions, need separate provisioning if migration removes committed plugin enablement. See the [migration guide](template-sync.md) for team-wide effects.

## Permission Baselines

The permission guard separates secrets, destructive operations and changes to its own configuration. Its baseline allows ordinary logs, dependencies, build output and `.env.example`; projects can add their own restrictions. A settings allow entry cannot override a secrets deny.

The tables below are generated from `klaude-plugin/scripts/guard/guard-rules.json` with `make generate-guard`. The hook enforces the shared declaration. Wrapped Claude sessions also receive the native deny list. Project additions belong in `.claude/kk-guard.json`. Keep per-repository MCP tool permissions in `.claude/settings.local.json`.

Self-modification protection also blocks an agent from adding an allow entry to `.claude/settings.json` or `.claude/settings.local.json`. The `disable_selfmod` example below lets the user authorize those edits for a chosen project; it does not loosen secrets.

<!-- BEGIN GUARD-RULES -->
### Secrets

These globs generate the Claude settings deny list and apply in the guard. Add project globs in `.claude/kk-guard.json` under `secrets`; user exceptions never loosen secrets.

| Scope | Glob |
|-------|------|
| Project | `./**/*.kubeconfig` |
| Project | `./**/*.pem` |
| Project | `./**/*.tfstate` |
| Project | `./**/*.tfstate.backup` |
| Project | `./**/.env` |
| Project | `./**/.env.*.local` |
| Project | `./**/.env.local` |
| Project | `./**/.kube/**` |
| Project | `./**/.terraform/**` |
| Project | `./**/id_ecdsa` |
| Project | `./**/id_ed25519` |
| Project | `./**/id_rsa` |
| Project | `./**/kubeconfig` |
| Project | `./**/kubeconfig.yaml` |
| Project | `./**/kubeconfig.yml` |
| Project | `./**/service-account*.json` |
| Home | `~/.aws/**` |
| Home | `~/.claude/.credentials.json` |
| Home | `~/.config/gcloud/**` |
| Home | `~/.config/sops/age/**` |
| Home | `~/.docker/config.json` |
| Home | `~/.gnupg/**` |
| Home | `~/.kube/**` |
| Home | `~/.netrc` |
| Home | `~/.pypirc` |
| Home | `~/.ssh/**` |
| Home | `~/Library/Application Support/sops/age/**` |

### Destructive commands

Add rules in project config under `destructive`. User config at `~/.claude/kk-guard.json` can disable categories or exempt individual commands with `allow_patterns`. Native Codex forbids take precedence over those exceptions.

| Category | Command | Denied operation | Codex forbid |
|----------|---------|------------------|--------------|
| filesystem | `rm` | rm deletes files and directories with no undo | Yes |
| filesystem | `shred` | shred overwrites file contents before deleting them | Yes |
| filesystem | `find` | find -delete removes every file the search matches | No |
| filesystem | `rsync` | rsync --delete (and its --del alias) removes destination files missing from the source | No |
| git | `git clean` | git clean deletes untracked files, which are not recoverable from git | No |
| git | `git reset` | git reset --hard discards every uncommitted change | No |
| git | `git checkout` | git checkout -- &lt;path&gt; and git checkout . discard uncommitted edits | No |
| git | `git restore` | git restore without --staged discards uncommitted edits in the working tree | No |
| git | `git restore` | git restore --worktree discards uncommitted edits in the working tree even alongside --staged | No |
| git | `git branch` | git branch -D deletes a branch even when it is not merged | No |
| git | `git branch` | git branch --delete --force (also -d -f and -df) deletes a branch even when it is not merged | No |
| git | `git push` | force pushes and remote deletes rewrite or remove history that may exist only on the remote | No |
| git | `git stash drop` | git stash drop discards stashed work that git cannot recover | No |
| git | `git stash clear` | git stash clear discards every stash entry | No |
| infra | `terraform destroy` | terraform destroy tears down live infrastructure | No |
| infra | `terraform apply` | terraform apply -destroy tears down live infrastructure | No |
| infra | `kubectl delete` | kubectl delete removes live cluster resources | No |
| infra | `helm uninstall` | helm uninstall removes a live release and its resources | No |
| infra | `helm delete` | helm delete removes a live release and its resources | No |
| infra | `docker rm` | docker rm removes containers and their writable layers | No |
| infra | `docker rmi` | docker rmi removes images | No |
| infra | `docker container rm` | docker container rm removes containers and their writable layers | No |
| infra | `docker image rm` | docker image rm removes images | No |
| infra | `docker system prune` | docker system prune removes every unused container, network and image | No |
| infra | `docker volume rm` | docker volume rm deletes persistent data volumes | No |
| infra | `docker volume prune` | docker volume prune deletes every unused data volume | No |
| decryption | `sops` | sops -d (--decrypt) outputs the plaintext of an encrypted secrets file | No |
| decryption | `sops decrypt` | sops decrypt outputs the plaintext of an encrypted secrets file | No |
| decryption | `sops exec-env` | sops exec-env hands decrypted secrets to a command through its environment | No |
| decryption | `sops exec-file` | sops exec-file hands decrypted secrets to a command through a temporary file | No |
| decryption | `sops edit` | sops edit opens the plaintext of an encrypted secrets file in $EDITOR | No |
| privilege | `sudo` | sudo runs a command as the administrator | Yes |
| privilege | `su` | su switches to another user account | Yes |
| privilege | `doas` | doas runs a command as another user | Yes |

The hook exempts literal `rm` targets strictly beneath its temporary roots: `/tmp`, `/private/tmp`, `/var/folders`, `/private/var/folders`, `$TMPDIR`. Secrets and protected configuration still apply. Codex native rules forbid `rm` even for temporary targets.

### Protected configuration

The guard blocks mutations of these paths, including moving their parent directories:

- `.claude/settings.json`
- `.claude/settings.local.json`
- `.claude/kk-guard.json`
- `~/.claude/settings.json`
- `~/.claude/settings.local.json`
- `~/.claude/kk-guard.json`
- `.codex/hooks.json`
- `.codex/rules/**`
- `.codex/scripts/**`
- `~/.claude/plugins/**`
- `$KK_HOME/**`
- `$XDG_CONFIG_HOME/kk/config.json`
- Each path recorded in `$KK_HOME/state.json` under `installed_paths`, including the `~/.local/bin/kk` launcher, the opt-in Codex rules file and toolbox sub-agents.
- `$CODEX_HOME/plugins/cache/**`
- `~/.zshenv`
- `$ZDOTDIR/.zshenv`
- `/opt/homebrew/bin/jq`
- `/usr/local/bin/jq`
- In `/opt/homebrew/bin`, the interpreter names the guard may run: `python3`, `python3.11`, `python3.12`, `python3.13`, `python3.14`, `python3.15`, `python3.16`, `python3.17`, `python3.18`, `python3.19`
- In `/usr/local/bin`, the interpreter names the guard may run: `python3`, `python3.11`, `python3.12`, `python3.13`, `python3.14`, `python3.15`, `python3.16`, `python3.17`, `python3.18`, `python3.19`
- In `~/.local/bin`, the interpreter names the guard may run: `python3`, `python3.11`, `python3.12`, `python3.13`, `python3.14`, `python3.15`, `python3.16`, `python3.17`, `python3.18`, `python3.19`

The toolbox home defaults to `${XDG_DATA_HOME:-~/.local/share}/kk`. The configuration and Codex homes default to `~/.config` and `~/.codex`, and `$ZDOTDIR` to the home directory. Codex runs each hook through the shell of the user account (`zsh -c` for a zsh user), and zsh reads `.zshenv` before the guard starts, so an agent that could write that file could end the hook first. `~/.zshenv` stays protected when that file sets `ZDOTDIR` itself. A file in a shared directory becomes protected when the installer records its exact path. Reads still follow the secrets policy.

When copying or installing an unrelated executable into a directory that holds a protected name, such as `~/.local/bin/` or `/usr/local/bin/`, name its destination file explicitly. A directory-only destination is checked as a parent of every protected path inside it: the interpreter names and `jq` above and, on a machine installation, the `kk` launcher. `ln -f` checks each of its operands as a target, so a forced link that points to a protected interpreter or `jq` is refused; create the link without `-f`. Both rules apply to plugin-only installations too.

Project config may add paths under `selfmod`. To let an agent edit settings or guard files for one checkout, the user can add this entry to `~/.claude/kk-guard.json` (substitute the absolute project path):

```json
{"version":1,"projects":{"/absolute/path/to/repo":{"disable_selfmod":true}}}
```

This exception does not allow reading or writing secrets.
<!-- END GUARD-RULES -->

## Guard Configuration

The baseline ships inside the Claude plugin and runs even when neither configuration file exists. The standalone Codex guard plugin carries the same engine and declaration. These files are independent of provider permission settings:

| File | Owner and purpose |
|------|-------------------|
| `<project>/.claude/kk-guard.json` | Committed project restrictions; adds secrets globs, destructive rules or protected paths |
| `~/.claude/kk-guard.json` | Machine owner's exceptions; loosens destructive categories or self-modification protection for selected projects |

### Project restrictions

Project configuration only adds protection. For example:

```json
{
  "version": 1,
  "secrets": ["./**/local-secrets.json"],
  "selfmod": [".project-policy.json"],
  "destructive": {
    "deployment": [
      {"program": "deploy", "subcommand": "prod", "reason": "deploy prod changes production"}
    ]
  }
}
```

Secrets globs use `./**/` for project paths, `~/` for home paths, or `//` for absolute paths. They match requested and resolved paths. Project-relative policy stays anchored to the project root even when a shell runs in a subdirectory. Destructive rules use `program`, optional ordered `subcommand`, argument regex lists `flags_any`/`flags_all`/`flags_none`, and a `reason`; use the shipped declaration as the complete rule reference. The only supported named exemption is `targets_under_tmp`. Project config cannot disable categories or remove baseline rules. Template sync leaves this project-owned file alone.

### User exceptions

The user edits this file directly; the guard protects it from agent writes. Merge entries into an existing `projects` object rather than replacing other project entries. For example:

```json
{
  "version": 1,
  "projects": {
    "*": {"allow_patterns": ["^git clean -n"]},
    "/absolute/path/to/ops": {"disable_categories": ["infra"]},
    "/absolute/path/to/agentstakk": {"disable_selfmod": true}
  }
}
```

Use physical absolute project paths (`pwd -P`). The engine combines `*` with the single longest matching directory prefix; shorter matching prefixes contribute nothing. Lists are combined, and `disable_selfmod` is enabled if either selected entry enables it. A parent path covers nested repositories and worktrees.

`allow_patterns` applies separately to each normalized simple command, including extracted shell bodies. Thus `^git clean -n` can exempt `git clean -nd`, but not the `rm` in `git clean -nd; rm -rf ./work`. These patterns never exempt secrets or protected configuration. For sessions in the selected project, `disable_selfmod` permits edits to every path listed under **Protected configuration**, including the machine installation and plugin cache. The secrets policy still applies. On Codex, installed native forbids for `rm`, `shred`, `sudo`, `su` and `doas` still win over guard exceptions.

Missing config files leave the baseline active. Invalid JSON or invalid supported values produce a visible `systemMessage` and skip that file's changes; the other valid layer still applies. Unknown keys are reported and ignored. Secrets are never loosened by user configuration.

## Hooks

The Claude plugin ships three hook handlers. It needs Bash, `jq`, Python 3.11+ and Claude Code 2.1.295+ for the declared [`onFailure: "block"` behavior](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails).

| Hook | Trigger | Description |
|------|---------|-------------|
| Plugin root export | `SessionStart` | Exports `TOOLBOX_PLUGIN_ROOT` into the session environment so every Bash call has a reliable path to the plugin installation directory |
| Session instructions | `SessionStart` on startup, resume, clear and compaction | Supplies the plugin’s behavioral instructions. Git-marketplace installs also supply plugin-root guidance. Each legacy project instruction file takes precedence over the corresponding hook text. |
| Permission guard | `PreToolUse` on `Bash`, `Read`, `Grep`, `Glob`, `Edit`, `Write`, `NotebookEdit`, and capy execution tools | Enforces secrets, destructive-command rules, and protected configuration paths; denies on guard failures |

Ordinary allowed calls produce no output and exit 0; invalid-config warnings may emit `systemMessage`. Denials emit JSON, a reason on stderr, and exit 2. Missing/broken interpreters, a corrupt declaration, crashes and malformed engine output deny the call. Claude also blocks hook failures/timeouts through `onFailure: "block"`. A machine without a working Python 3.11+ interpreter blocks every matched tool, including reads, until one is installed: with uv, Homebrew on macOS or the distribution's `python3.11` package. The Codex guard plugin runs the same wrapper and has the same requirement.

Codex adapters preserve the guard's denial reason and exit status. A normal policy denial does not mean the hook needs repair; the separate "adapter could not run" diagnostic indicates an adapter failure, such as a missing guard wrapper or unreadable hook input.

The Codex guard plugin registers its three handlers with `onFailure: "block"` too. Codex 0.173.0 and later refuse the call when a guard handler runs past Codex's time limit, cannot start, is killed or exits with a status other than 0 or 2. If a previously reviewed handler has this setting and its plugin changes, Codex can report `plugin contents changed; hook approval required`. Review the handlers in `/hooks` and start a fresh session. Codex before 0.173.0 reports a failed handler and runs the call. The handlers keep Codex's default limit of 600 seconds. Claude's 15 seconds would make an older Codex run a slow call sooner, where today it waits for the guard's answer.

On 2026-12-11, Codex 0.177.1 on Linux prompted for folder trust, then for review of the installed guard and a project `SessionStart` hook. After approval and restart, the project hook logged the new session ID, a benign shell command printed its marker, and the plugin denied a read of a synthetic canary with the matching project rule. A reviewed plugin handler that recorded exit 1 blocked the same benign command. The TUI displayed `hook exited with code 1`.

Changing an installed hook definition and replacing `kk-guard@agentstakk-local` with a new versioned cache both blocked the benign command in sessions opened before and after the change. The TUI displayed `plugin contents changed; hook approval required` alongside the failure message. After reviewing the versioned replacement and restarting, its handler recorded the allowed command and the canary read was denied again. These checks used separate Codex processes (`--no-daemon`), disposable homes, normal hook review, and a local provider that requested fixed commands.

An earlier timeout check on Codex 0.174.0 used a command-line handler. The timed-out call ran without `onFailure: "block"` and was refused with the setting. Codex 0.172.0 loaded the setting, but its behavior on handler failure was checked only in source.

The wrapper runs the standard-library-only engine with `-I -S`, isolating Python environment/user-site settings and skipping unused site startup. It runs `cat`, `mktemp`, `rm` and `jq` from `/usr/bin` or `/bin`, and from `PATH` only where neither has them. For `jq`, which macOS before 15 does not ship, it also tries `/opt/homebrew/bin` and `/usr/local/bin` before `PATH`, and the name `jq` in those two directories is a [protected path](#protected-configuration). A file of one of these names in a `PATH` directory the agent can write, such as an activated virtual environment in the project, therefore does not run in the hook. `jq` is needed only for a warning or a denial; without it those calls are denied.

The Codex adapters find `git`, `cat`, `mktemp`, `rm`, `jq` and `grep` the same way, and Codex starts them with `/bin/bash`. These hosts and repositories are affected:

- **NixOS** has no `/bin/bash`, so the Codex guard cannot start there. On Codex 0.173.0 and later every call it checks is refused; earlier versions run the call unguarded. The Claude hook has the same requirement.
- **macOS needs a working `/usr/bin/git`**, which the Command Line Tools or Xcode supply. The adapters run it before any `git` on `PATH`. Without the tools it is a stub that fails, and after a macOS upgrade it can fail with `xcrun: error: invalid active developer path` until they are reinstalled. The adapters then refuse every call with "unable to determine workspace" and Git's message. `xcode-select --install` is one remedy.
- **A repository the standard `git` cannot read** is refused the same way on any host: for example one created by a newer `git` with the reftable or SHA-256 format. A newer `git` on `PATH` no longer serves it.
- **A `core.worktree` setting that moves the top level** is refused too. Git reports the directory that setting names, and the repository's configuration is the agent's to write, so the adapters accept Git's top level only when it is the directory holding the `.git` of the repository Git found. A plain checkout, a linked worktree and a submodule pass. A repository whose `.git` directory sets `core.worktree` to another directory needs that setting removed before a Codex session in it: `git config --unset core.worktree`, or from the `config.worktree` or included file that sets it.

The `PATH` fallback is not filtered: on a host that lacks one of these utilities in every directory searched first, a file of that name in any absolute `PATH` directory serves, including one inside the project.

The wrapper looks for an interpreter in three passes and runs the first one that works:

1. `python3.19` down to `python3.11` in `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` and `~/.local/bin`, the default locations of Homebrew, distribution packages and uv.
2. The same names in each directory on `PATH`. Passes 1 and 2 go by version first: every directory is tried for `python3.19` before any is tried for `python3.18`.
3. Plain `python3`: the Homebrew locations first on macOS and `/usr/bin` first elsewhere, then each directory on `PATH`. A `python3` older than 3.11 is skipped.

`python3` itself can therefore stay older than 3.11, and Homebrew is not required. A versioned interpreter (`python3.11` or newer) in one of the four standard locations wins over one that is only on `PATH`, such as a pyenv version. A plain `/usr/bin/python3` does not: it is tried in pass 3, after the versioned names on `PATH`. `kk` and the installer search in the same order.

Passes 2 and 3 skip a candidate whose directory is in the project, because the agent can write there. Empty and relative `PATH` entries are ignored, and so is a `PATH` directory that is the project root or the hook's working directory, or lies under either, however `PATH` spells it. A link in another `PATH` directory that points to an interpreter in the project is not recognised. The wrapper knows the project root from `KK_GUARD_PROJECT_ROOT` or `CLAUDE_PROJECT_DIR`, which Claude Code and the Codex adapters set. Without either, it does not search `PATH` at all and stops after pass 1: only a versioned interpreter in a standard location serves, and a plain `/usr/bin/python3` is not tried. The engine then takes the event's working directory as the project. A relative root also stops the search after pass 1, but the engine refuses every call with a relative root whatever the interpreter, so set it to an absolute path. An activated virtual environment in the project is the usual case. A Python 3.11+ that exists only in a project environment therefore does not serve the guard: it denies with "no working Python 3.11+ interpreter outside the project directory" until one is installed in a standard location. Other `PATH` directories are used as they are, and the guard does not protect the interpreters in them; it protects the names in the standard locations ([Protected configuration](#protected-configuration)). `KK_GUARD_INTERPRETERS` is used as given. [Why the search is shaped this way](../adr/0017-python-311-floor.md)

Destructive operations are denied in every permission mode, including bypass mode. The reason names the matched category and the way through: the user runs the operation directly or configures an applicable exception. Disabling Claude hooks removes destructive and self-modification protection. Wrapped Claude sessions also carry the native secret denies. Bare Claude, the IDE extension and desktop sessions rely on the loaded plugin hook for the toolbox guard after migration.

The guard checks `capy_execute`, `capy_execute_file`, and `capy_batch_execute` even when capy is registered under a different MCP server name. Shell code uses the same checks as Bash; other languages use the literal-path, write-call and spawned-command scans described below. Every batch command is checked on its own, except that the commands of one batch share the reading allowance for inline code described below, and one denied command blocks the entire batch before execution.

For capy code, omitted `cwd` means the project root. Relative cwd overrides resolve from that root; absolute overrides select that directory. Each batch command starts in the selected directory. The `capy_execute_file.path` input stays project-root-relative regardless of where its processing code runs. These path parameters are literal paths, without shell-variable or tilde expansion.

A heredoc or here-string in Bash is checked as shell code unless the command that receives it, and every command it is piped to on the same line, is known to keep it as data. `cat`, `tee` and `printf` do. `git commit -F -` does too, and so do `gh pr create`, `edit`, `comment`, `review` and `merge` and `gh issue create`, `edit` and `comment` with `--body-file -` (or `-F -`): they store it as message text.

For every command above, the body stays checked as shell, and prose with an apostrophe is then refused as an open quote, in these cases:

- The command is given as a path, such as `./cat` or `./git`, or has `xargs` or `env -S` before it. With `xargs` the body is also read as the words `xargs` passes on, as described below.
- The redirect is on a `( … )` or `{ … }` group, or on no command at all, as in `exec 3<<EOF`.
- The pipeline has a `{ … }` group in it or a `( … )` group that runs more than one pipeline, such as `| (cat; sh)`, writes to a process substitution `>(…)`, or ends the line with an open pipe. For `git` and `gh`, any group on the line counts.
- The command sits in a group, an `if`, a loop or a `case`, and the end of that block is piped to something other than these commands: `if …; then cat <<EOF … fi | sh`. The guard does not pair an end with its opening. Once any group or block opens before the heredoc, a piped end after it counts, even when the heredoc is outside that block.

For `git` and `gh`, only the plain spelling counts, so three more cases keep the body checked: a variable assignment or any wrapper such as `env` before the command, an option before the subcommand such as `git -C dir`, and `git commit -p`. `cat`, `tee` and `printf` may follow an assignment or another wrapper, as in `env LC_ALL=C cat`. The guard does not read git or gh configuration. A repository already set up to run a program that reads standard input during `git commit`, for example through `core.fsmonitor`, is outside what it sees. The shell expands `$(…)` and backticks in a heredoc whose delimiter is not quoted, so those are checked whatever reads the body.

`xargs` adds the words it reads to the command it runs. When the call spells those words out, the guard checks that command as if they were written after it, so the write-target, secret and destructive rules see them: `echo .claude/settings.json | xargs tee` is refused like `tee .claude/settings.json`. The words are spelled out in a here-string or heredoc on `xargs`, or in what `echo`, `printf`, or `cat` or `tee` given a heredoc, prints straight into it. The guard follows `-I` and `-i`, `-n`, `-L`, `-0` and `-d` to place the words, and splits them at blanks with quotes as `xargs` does. Words that `xargs` reads from a file (`-a`, a redirect) or from another program's output are outside what the guard sees.

A heredoc or here-string inside `$(…)`, backticks or `<(…)` reaches what the substitution prints. When the command around the substitution runs that output, a body that only `cat`, `tee` or `printf` reads is checked as shell code, or as interpreter code for an interpreter. The output runs when the substitution is in command position, is the code of `eval`, `bash -c` or `python3 -c`, or is a `<(…)` that a shell, `source` or an interpreter reads as its script or its standard input. It also runs when `cat`, `tee`, `printf`, `echo`, a shell or an interpreter prints it into a pipeline to a shell: `printf %s "$(cat <<'EOF' … )" | bash`. Any other command is taken to keep its arguments, so `git commit -m "$(cat <<'EOF' … )"` and `gh pr create --body "$(cat <<'EOF' … )"` keep their message as text, also when piped to `tail`.

The guard follows a body only as far as the command that reads it. These routes to a shell are outside what it sees:

- A function, an alias or a `PATH` entry that gives the name `cat`, `tee` or `printf` to another program, as in `cat() { sh; }; cat <<EOF`.
- A function that prints a heredoc and is then called in a pipeline to a shell: `f() { cat <<EOF … }` followed by `f | sh`.
- A substitution's output kept in a variable that a later command runs: `x=$(cat <<'EOF' … )` followed by `bash -c "$x"`.
- A program other than those above that prints an argument holding a substitution into a pipeline to a shell, such as `awk` or a script.
- Output that an earlier command in the same call sent to a shell, as in `exec > >(sh)` or a `coproc`.
- A body written to a file that a later command runs.

Code in other languages, whether sent to capy or passed inline to an interpreter in Bash (`python3 -c`, `node -e`, a heredoc), is also checked for the commands it starts. The check is lexical. It runs when the code, with its line comments removed, names a process-starting call (`subprocess`, `os.system`, `child_process`, `exec(`, `spawn`, `popen`, `exec.Command` and similar) or contains a backtick string. Only the code counts here: a call that is merely named inside a string or a comment does not, except that a string which is exactly a spawn module's name (`"child_process"`, `"subprocess"`, `"os/exec"`) is taken for an import. Every string literal is then read as a possible command and the destructive rules apply: a command string such as `os.system("git reset --hard")`, or adjacent literals forming an argument list such as `["kubectl", "-n", ns, "delete", "pod", name]`. Category exceptions and `allow_patterns` apply as in Bash, where an exception matches a whole command: one that the code is still building, such as `"rm -rf build " + extra`, is matched with its unknown operand, as `rm -rf build $extra` would be. This is stricter than Bash in one respect: while a command is still being built, no exception applies to anything in it, including a complete command chained before the continuation or nested in a shell body, and a string passed through `.split()` counts as still being built. Code that names no such call keeps its literals as data. A literal that merely looks like a destructive command, in code that does name one, is denied.

The temporary-cleanup exemption is narrower here than in Bash. It applies only when the whole command is handed directly to a recognised spawn call, as a closed literal list or a single string, and every target is an absolute path under a temporary root: `subprocess.run(["rm", "-rf", "/tmp/build"])`. A command that is kept in a variable, concatenated, formatted or given a relative target does not earn it, because the guard cannot see what finally runs. Nor does one whose call takes further operands, as in `exec.Command("rm", "-rf", "/tmp/build", extra)`. One known gap remains: a Node shell line followed by a variable argument list, `spawnSync("rm -rf /tmp/build", args, {shell: true})`, is treated as whole although Node appends `args`.

Deleting through a library call is treated as `rm`, whether or not the code starts a process. The recognised calls are Python's `shutil.rmtree` (also as `rmtree` imported by name), `os.remove` and `os.unlink`; Node's `fs.rm`, `fs.rmdir` and `fs.unlink` with their `Sync` forms, also when `rmSync`, `rmdirSync` or `unlinkSync` is imported by name; an `unlink(...)` function, whose target counts as unknown when it is given several; and an `.unlink()` method called without a positional argument, as on a `pathlib` path. A bare `rm(...)` or `rmdir(...)` is not one of them, and a call named in a comment or a string is ignored. The `rm` rule decides the rest, so the `filesystem` category, its exceptions and the temporary-cleanup exemption apply: `shutil.rmtree("/tmp/build")` is allowed, while a relative target or one that is not a single literal is denied, as `rm "$dir"` is in Bash.

This scan is a floor for ordinary code, not containment. It does not see a script that is written to a file and then run, a command assembled at runtime or across separate calls (`cmd.append("delete")`, a builder chain), a destructive library call other than those deletions (an API client, `fs.promises`, a deletion call in another language), or a spawn mechanism outside the recognized set. Code inside a string is scanned only where it is plainly run: after `-c`, `-e` or `--eval` in an argument list whose program is a known interpreter, or directly after a variable program such as `sys.executable`, not as the argument of `exec(...)` or `eval(...)`. With a variable program, another option before the flag (`[sys.executable, "-u", "-c", code]`) hides the code, and the code is always read as interpreter code, so a shell body there (`[shell, "-c", "rm -rf build"]`) is not checked as a command. Inline code for `php -r`, `Rscript -e` and `deno eval` in Bash is not inspected at all.

The guard uses the capy language or the interpreter reading shell input to recognise line comments. Python, Ruby, Perl, R and Elixir use `#`. JavaScript, TypeScript, Go and Rust use `//`. Lua uses `--`. PHP and unclassified interpreters use both `#` and `//`. A marker counts only at the start of a line or after whitespace, outside a recognised string. The command and deletion checks skip the rest of that line. If Lua input contains a long-bracket opener such as `[[` or `[=[`, the guard keeps comments in the scan because executable code can follow the closing bracket on the same line.

A command handed directly to a recognised spawn call as its first argument also gets the secrets and protected-configuration rules, as it would in Bash: `subprocess.run("cat .env", shell=True)` and `subprocess.run(["cp", "payload", ".claude/settings.json"])` are denied. Every other literal gets the destructive rules only, so prose that mentions a secret path is not mistaken for a read. A command string that reaches the call through a variable is therefore checked for destructive commands but not for the secret paths inside it; a secret path that is a literal of its own is always checked.

Inspection is static: the guard does not execute submitted code or read the contents of an execute-file input. Two limits make the guard refuse a call as a guard failure instead of reading on. One is shell nested more than 32 levels deep. The other is inline code whose write calls (`open(`, `copy(`, `rm(` and the like) take too much reading: a command may spend 262,144 characters on them, plus sixteen times the length of each piece of inline code in it. Every textual match of such a call counts, including one inside a comment or a string. Calls that close and do not contain one another cost one pass over the code in total. The limit can be reached by many write calls that never close, or by more than sixteen nested inside one another around a large amount of text (about 25 around 32 KiB). Paths assembled dynamically are outside its detection coverage, and non-shell mutation checks cover recognized literal write-call forms. Grep/Glob checks cover the search root, not every result's contents. Other execution tools need their own payload mapping. The Codex guard plugin supplies Bash, patch and capy adapters; see [Codex limitations](../providers/codex.md#known-limitations).

For shell paths, the guard retains possible directories after literal relative changes and checks existing matches of unquoted filename wildcards. Quoted or escaped wildcard characters remain literal. Interpreter checks decode common character escapes in literal paths while preserving raw strings. These checks inspect filenames and submitted text, without executing code or reading matched file contents.

Within a chain of commands joined by `&&`, a literal `cd` leaves only its target, because a failed `cd` ends the chain: `cd /tmp/work && cd repo && cp file .` is checked in `/tmp/work/repo`, not in the session's directory. After a `;`, `||`, newline or the end of a `( … )` subshell, every directory the shell was in before a `cd` counts again. A redirection after `)` or the closing `}` of a group, as in `(cd build && make) > log`, is checked in every directory the group may have started in. A `cd` inside a `case` arm or a function body is not followed: the commands after it are checked in the directory before it. A relative target counts this way only while no earlier `cd` might have failed (one before `;`, `||` or a pipe), and never earns the temporary-cleanup exemption, so `cd /tmp/work && cd repo && rm -rf out` is denied. A command spelled with a path, such as `./cd`, is a program and leaves the directory as it was. The old checks apply when the command may replace the builtin: it defines a `cd` function or alias, or names `cd` after `enable` or zsh's `disable`. They also apply to a relative target when `CDPATH` is set in the guard's environment, or when the command names `CDPATH`, zsh's `cdpath` or `cdable_vars` (in any case, with or without underscores). These are text checks: a definition spelled another way, such as one assembled from variables, is not recognised. The guard does not see shell settings it is not given: a `CDPATH` or `cdpath` set without export in a startup file, `cdable_vars` turned on there, or a `cd` function from the shell's own setup, such as zoxide's `--cmd cd`, can still move `cd name` elsewhere.

## Statusline

Rich statusline with model and effort level, context %, git branch, session duration, thinking mode, prompt cache state, and usage limits.

- **Usage limits.** Five-hour and weekly bars come from the data Claude Code passes to the statusline. Per-model weekly limits, such as Fable, and extra usage come from the account usage endpoint, cached for 60 seconds. Bars turn yellow with ⚠ at the account's warning threshold and red at its critical threshold (75% and 90% unless the endpoint reports others). Above 20%, a `↗ 100% by …` note appears when the average rate since the window opened would exhaust the limit before it resets.
- **Prompt cache.** Shows the session's cache hit ratio and when the cache expires. Once it goes cold, the line turns red with the number of tokens the next message re-caches. Cache misses show with their likely cause.

**Themes:** Set `CLAUDE_STATUSLINE_THEME` to `darcula`, `nord`, or `catppuccin`, and `CLAUDE_STATUSLINE_MODE` to `dark` (default) or `light` to match your terminal background.

## Recommended Settings

!!! tip
    Configure via `claude /config`. The config file is usually at `~/.claude.json`.

**I can't recommend enough disabling auto-compact** — I've seen many a time claude starting to compact conversations in the middle of a task, which produces very poor results for the remaining work it does after compacting.

??? example "Full `/config` settings"

    ```
    > /config
    ────────────────────────────────────────────────────────────
     Configure Claude Code preferences

        Auto-compact                              false
        Show tips                                 true
        Reduce motion                             false
        Thinking mode                             true
        Prompt suggestions                        true
        Rewind code (checkpoints)                 true
        Verbose output                            false
        Terminal progress bar                     true
        Default permission mode                   Default
        Respect .gitignore in file picker         true
        Auto-update channel                       latest
        Theme                                     Dark mode
        Notifications                             Auto
        Output style                              default
        Language                                  Default (English)
        Editor mode                               vim
        Show code diff footer                     true
        Show PR status footer                     true
        Model                                     opus
        Auto-connect to IDE (external terminal)   false
        Claude in Chrome enabled by default       false
    ```

## Project Instructions

To turn off the Claude plugin’s instruction hook, set `claude.instructions` to `false` in `${XDG_CONFIG_HOME:-~/.config}/kk/config.json`.

```json
{"claude": {"instructions": false}}
```

The default is `true`. Plugin-only projects receive the toolbox’s behavioral guidance, including its task-tracking and commit-message conventions. The hook reads the switch at each matching session event. An invalid value fails the instruction hook with a diagnostic naming the configuration file. Claude still loads any instruction files that your project imports.

- `CLAUDE.md` — project-specific instructions for Claude Code (checked into the repo)
- `.claude/CLAUDE.extra.md` — legacy project instructions retained in some repositories. The machine plugin supplies behavioral instructions when the legacy file is absent.
- `AGENTS.md` — equivalent instructions for Codex
