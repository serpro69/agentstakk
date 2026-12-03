# ADR 0017: Raise the Python floor to 3.11 and find the interpreter by versioned name

## Status

Accepted, 2026-12-01. Supersedes the 3.9 floor in [ADR 0016](0016-python-runtime.md). The rest of ADR 0016 stands: `kk`, its installer and the guard stay in standard-library Python. [Issue #213](https://github.com/serpro69/agentstakk/issues/213)

## Context

ADR 0016 raised the floor for `kk`, its installer and the permission guard from 3.8 to 3.9. It left 3.11 to this decision, because 3.11 needs a separately installed Python on macOS. Python 3.9 and 3.10 are past upstream end of life. 3.11 is the oldest version that still receives security fixes (until October 2027), and it adds `tomllib`, `hashlib.file_digest`, `typing.Self` and `NotRequired`.

The version checks already existed. Since ADR 0016 the entry points refuse an interpreter below a `FLOOR` constant, and `guard.sh` tries its next candidate when the guard launcher refuses. What was missing was **finding** a 3.11 interpreter: `install.sh` and `kk` ran plain `python3`, and `guard.sh` tried only names spelled `python3`. Where the default Python is older, a newer one usually has a versioned name only:

| Host | `python3` | Newer Python |
| --- | --- | --- |
| RHEL 9 and its rebuilds, Amazon Linux 2023 | 3.9 for the distribution's life | `dnf install python3.11` or `python3.12` adds `/usr/bin/python3.N` only. Red Hat (BZ 2211019) and AWS say not to repoint `/usr/bin/python3`, because dnf breaks. |
| Ubuntu 22.04 | 3.10 | The distribution's `python3.11` package is 3.11.0~rc1. The deadsnakes archive adds `/usr/bin/python3.N`. |
| Any OS, uv | — | `uv python install 3.12` adds only `~/.local/bin/python3.12`. A plain `python3` needs the experimental `--default`. |
| macOS | 3.9.6 from the Command Line Tools | Homebrew links `python3.N` into its `bin` directory. |

These facts were checked on 2026-11-27 against Red Hat BZ 2211019, the AWS AL2023 user guide, Launchpad (jammy `python3.11`), formulae.brew.sh and the uv documentation. Raising the constant alone would have left each of these adopters with a guard that denies every matched call and a `kk` that refuses to run.

**Released code cannot change.** `kk upgrade` runs the installed release's code under that release's `python3`. Checked against the v0.27.0 tag, it does three things in order:

1. It self-tests the candidate before anything is staged: the candidate's own `kk status`, then the candidate's `guard.py` run directly under the release's interpreter, then both vendors' hook handlers. `HOME` is a temporary directory for all of it.
2. It stages the candidate.
3. It imports the candidate's `cli.py` in its own process, before activation starts. A `ValueError` raised there is printed as `kk: …` and leaves the candidate staged. A `SyntaxError` or `ImportError` is an uncaught traceback.

v0.26.1 does the same. Neither release enforces a floor: ADR 0016's 3.9 check was merged after v0.27.0 and has not shipped in a release. In practice both releases need Python 3.8: every command builds its parser with `add_subparsers(required=True)` (3.7), and every journal write calls `Path.unlink(missing_ok=True)` (3.8). An installed kk may therefore be running under 3.8, below the 3.9 that ADR 0016 named.

## Decision

**The floor is 3.11** for `kk`, its installer and the guard: `FLOOR` in `kk/lib/run.py` and in the guard's `run-guard.py`, the `install.sh` bootstrap check, and the `guard.sh` denial text. Those entry points stay loadable by Python 3.6 so that they can refuse it, as ADR 0016 decided. `cpr.py` and `prepare_instructions.py` get no floor check and keep running under plain `python3`; nothing there needs 3.11.

**Interpreters are found by versioned name.** `install.sh`, `kk/bin/kk` and `guard.sh` carry one bash function, kept byte-identical by a test. It lists absolute candidate paths in three passes, and a caller builds a pass only when the one before it found nothing usable. [Search block](https://github.com/serpro69/agentstakk/blob/master/klaude-plugin/scripts/guard/guard.sh)

1. `python3.19` down to `python3.11` in `/opt/homebrew/bin`, `/usr/local/bin`, `/usr/bin` and `$HOME/.local/bin`. These are the defaults of Homebrew on both architectures, distribution packages and uv.
2. The same names in each absolute `PATH` directory. This finds pyenv and a custom uv directory.
3. Plain `python3`: the Homebrew locations first on macOS and `/usr/bin` first elsewhere, then each absolute `PATH` directory.

Passes 1 and 2 go by version first: every directory is asked for `python3.19` before any is asked for `python3.18`, and directories are tried in the order given for one version. Pass 3 goes by location.

The shape follows from five constraints:

- **A versioned name in a standard location states its version.** `kk` and the installer take it at its word, so pass 1 costs them no extra process. A plain `python3` says nothing about its version and comes last. The guard's launcher still checks every interpreter it is started under, which costs nothing extra.
- **Hooks inherit the agent's environment.** An agent launched from the desktop may lack `~/.local/bin` or Homebrew's `bin` on `PATH`, so the standard locations are listed by absolute path.
- **Standard locations come before `PATH`.** pyenv, asdf and mise create `python3.N` shims for versions that are not selected, and those shims fail. Searching `PATH` first would start them, and walk slow entries such as WSL's `/mnt/c`, on every guarded call. The cost is that an interpreter chosen only through `PATH` loses to a qualifying one in a standard location, for example pyenv's 3.13 to `/usr/bin/python3.12`.
- **Only absolute `PATH` directories count.** The search asks for names that exist on no host yet, such as `python3.19`. With an empty or `.` entry on `PATH`, a file of that name in the project would run on the first hook.
- **Builtins only.** The search runs on every guarded call. Pass 1 is 36 existence checks and took 0.17 ms under Bash 3.2 on an Apple M4, against about 7 ms for one Python start.

On macOS the Command Line Tools Python is 3.9 and never qualifies, so Homebrew wins without a special case.

The three scripts use the list differently:

- **`guard.sh`** tries each candidate as before. A launcher that reports an interpreter below the floor means "try the next one", and `KK_GUARD_INTERPRETERS` still replaces the whole list. The final denial names 3.11 and the install routes.
- **`kk/bin/kk` and `install.sh`** take the first pass-1 candidate that exists. In passes 2 and 3 they start each existing candidate once and take the first that runs and reports 3.11 or newer, because those passes can hold failing shims and a `python3` of unknown version. If nothing qualifies they print `kk: no Python 3.11+ interpreter found` with the install routes. The floor checks in `run.py` and the bootstrap remain for direct invocation.

**The candidate paths an agent can write are protected.** The guard trusts the interpreter it runs: a silent exit 0 is an allow. The names `python3` and `python3.11` to `python3.19` under `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin` are therefore in the guard's protected-configuration baseline. `/usr/bin` is owned by root.

**Upgrades from released kk follow two rules.**

- **Rule 1: the candidate refuses an old interpreter with the command that finishes the upgrade.** The first statements of `cli.py`, before any sibling import, compare the interpreter with the floor and raise `ValueError`. When the module is loaded from an installation's `staging/` or `releases/` directory, the message ends with `finish it with: KK_HOME=<home> <home>/staging/<version>/kk/bin/kk upgrade`, or with the same command under `releases/<version>`. The second form is printed once the candidate has been placed: when an interrupted activation is resumed, or a retained release is reused. That dispatcher selects a qualifying interpreter and runs the active release under it, and the upgrade resumes from the candidate without another download. `run.py` refuses the same way when an older release's dispatcher runs this release, as happens when rolling forward after a rollback: `rerun with: KK_HOME=<home> <home>/releases/<version>/kk/bin/kk <arguments>`. `cli.py` must therefore still compile under the 3.9 grammar.
- **Rule 2: the guard engine stays runnable on 3.9.** That covers its syntax, its standard-library calls and its regular expressions, which use neither possessive quantifiers nor atomic groups. Step 1 above runs `guard.py` under the released interpreter before anything is staged. A failure there is reported as a failed guard self-test, and the message carries whatever the engine wrote to its error stream: a traceback when it cannot run on that interpreter. Nothing is staged, and Rule 1's command never appears. Production still refuses 3.9 through `run-guard.py`; only a released self-test runs the engine there. The guard needs nothing from 3.10 or later.

Three checks enforce the rules: a pyright configuration that checks the guard alone at 3.9, grammar checks that hold `guard.py` and `cli.py` to 3.9, and a CI job that upgrades from the real v0.27.0 and v0.26.1 trees under a 3.9 `python3`. [Transition test](https://github.com/serpro69/agentstakk/blob/master/test/kk/test_transition.py)

**`tomllib` is used in tests only.** `kk codex` keeps reading setting origins through `config/read` (ADR 0015). Parsing Codex's TOML would mean reimplementing its layers (user, trusted project, managed, session flags), which ADR 0015 already declined for the trust read. Only the argument "the floor has no TOML parser" goes away.

**Static checking follows both versions.** pyright checks `kk/lib` at 3.11 and the guard at 3.9. The guard needs its own configuration, because pyright applies a per-directory `pythonVersion` to syntax only and reads the standard-library stubs at the top-level version. The `state.json` record is described by `TypedDict` types.

Rejected:

- **Keep `python3` as the only name and ask adopters to make it 3.11 or newer.** Red Hat and AWS forbid repointing `/usr/bin/python3`, and uv users normally have no `python3`. Every hook on a RHEL-family host would also pay for a wasted 3.9 start.
- **Have `run.py` start itself again under a versioned interpreter.** The guard and the installer's heredoc still need the search in bash, so nothing is saved. Rule 1's command would also become an interpreter path typed by hand, because the staged dispatcher would pick `python3` again.
- **Record the selected interpreter at install time.** The published dispatcher's bytes are checked against the release. A new `state.json` field would have to be tolerated by every older release on rollback. Plugin-only guards have no state to read.
- **A `KK_PYTHON` override for kk.** A versioned name in a standard location already steers the selection, and the guard keeps `KK_GUARD_INTERPRETERS`.
- **Possessive quantifiers or atomic groups in the guard.** They would break Rule 2, and measurement found no pattern that needs them (see Consequences).

[Design record](https://github.com/serpro69/agentstakk/blob/master/docs/feat/done/python-311-floor/design.md)

## Consequences

**Adopters need a Python 3.11 or newer, which may sit beside an older `python3`.**

- Affected hosts: a Mac with only the Command Line Tools Python, RHEL 9 and its rebuilds, Amazon Linux 2023, and Ubuntu 22.04. So is every host whose `python3` is older still: RHEL 8 and Ubuntu 20.04, which ADR 0016 listed for a floor that never shipped, and Amazon Linux 2. The routes are uv on any OS, Homebrew on macOS, or the distribution's `python3.11` package. `python3` itself can stay as it is. On a Mac with both, `kk` and the guard pick Homebrew's.
- Ubuntu 22.04's own `python3.11` package is a release candidate. It passes the version check, and what kk uses landed before the 3.11 feature freeze, but kk was not run on it.
- The release that ships this decision is breaking, and it is the first release to enforce any floor, because ADR 0016's has not shipped. Once the plugin updates on a host without a qualifying interpreter, the guard blocks every matched tool call with a message that names 3.11 and the install routes. Plugin-only adopters get no installer check first.
- The release notes for that release must state the breaking floor, the install step, the one-time Codex guard review, and the finishing command for upgrades run under an old `python3`.

**Codex adopters review the guard once.** The search in `guard.sh`, the floor in `run-guard.py`, the protected interpreter paths in `guard-rules.json` and three scanning fixes in `guard.py` all change the `kodex-guard` bundle. They ship in one release, together with the annotations from ADR 0016.

**Upgrading from v0.27.x or v0.26.x under an old `python3`.** When a qualifying interpreter is in a system or Homebrew location or on `PATH`, `kk upgrade` stops after staging with exit 1 and the finishing command. The previous release stays active, and the command carries the upgrade on under the qualifying interpreter. The transition tests ran this from both tags under 3.9 and 3.10. One lets the staged command finish the upgrade. The other interrupts it after placement and finishes with the `releases/` form. In the other cases nothing is activated under the old interpreter either:

- **A `python3` at 3.8.** Released kk does not run on anything older. The upgrade reaches the finishing command there too: the transition test passed from both tags under 3.8.20 when run by hand on 2026-12-03. CI runs it under 3.9 only, and nothing holds the guard or `cli.py` to 3.8.
- **A uv interpreter that is only in `~/.local/bin`, with that directory off `PATH`.** The released self-test replaces `HOME` with a temporary directory and does not find it. Nothing is staged. Put `~/.local/bin` on `PATH` for the upgrade. Extending the search to find the real home was declined on 2026-11-30: it would add an `eval` to the guard's hot path and widen what the guard trusts.
- **A version-manager shim that works only inside one project,** such as a pyenv version selected by that project's `.python-version`. The self-test runs in a temporary directory, where the shim fails, so nothing is staged. This holds for the released self-test and for this release's own: a first installation or a later upgrade stops the same way, and `kk` would not run outside that project in any case. Select the version globally, or put that installation's own `bin` directory first on `PATH`. This follows from how pyenv selects a version and was not run.
- **Any of these cases** is avoided by running `kk upgrade` with a 3.11 or newer interpreter first on `PATH` under the name `python3`.
- **A first installation that was interrupted and is retried with a v0.27 or older `install.sh`** under an old `python3` ends in a traceback. This path needs no installed kk, so any old `python3` can reach it: a `SyntaxError` under 3.6 or a `TypeError` under 3.7 or 3.8 while importing `payload.py`, and an `AttributeError` for `hashlib.file_digest` under 3.9 or 3.10. Rerun the current `install.sh`.

**Rollback to v0.27 needs a qualifying interpreter too.** The new dispatcher refuses before it selects a release. Without one, run the retained release's own dispatcher, `<home>/releases/<version>/kk/bin/kk rollback`, which runs under `python3`. This follows from v0.27.0's dispatcher source and is not covered by a test. After a rollback the restored dispatcher uses `python3` again, and rolling forward prints Rule 1's rerun command.

**Rule 2 holds the guard at 3.9 for as long as direct upgrades from v0.26.x and v0.27.x are supported.**

- pyright cannot catch a 3.10-only standard-library call in the guard, because its bundled stubs no longer describe 3.9. Only the CI transition job, which runs `guard.py` on a real 3.9, does.
- Retiring the rule needs a separate decision to drop those direct upgrades. These retire with it: the guard's 3.9 pyright configuration and grammar check, `cli.py`'s floor check and its 3.9 grammar check, `run.py`'s rerun message, the transition test and its CI job.

**What the search trusts, and what its protection costs.**

- Any absolute `PATH` directory can supply the interpreter in passes 2 and 3. A fixed baseline cannot list those directories. This trust predates the decision: the old list ended with `python3` from `PATH`. It is wider in one respect. Pass 2 goes by version first, so on a host that reaches it, a `python3.19` in any `PATH` directory wins, wherever that directory comes in `PATH`.
- Only the names in the three `bin` directories are protected. The interpreter's standard library under its own prefix (uv's `~/.local/share/uv/python`, the Homebrew Cellar, pyenv) is not, and `-I -S` does not isolate it. Writers the guard does not parse, such as `pip install --user`, `uv tool install`, `curl -o`, `tar -C` and `go build -o`, can still create a protected name.
- Copying or installing into `~/.local/bin`, `/opt/homebrew/bin` or `/usr/local/bin` with a directory as the destination is now denied, on plugin-only installs too. So is `ln -f` with a protected interpreter as any operand. Naming the destination file, or linking without `-f`, works. [Protected configuration](../user-guide/configuration.md#protected-configuration)
- Newest first means a pre-release interpreter installed under a versioned name is preferred.
- `kk` does not start pass-1 candidates to check them. A broken versioned interpreter in a standard location breaks every `kk` command until it is removed, if it is the first candidate: for example a stale x86 `/usr/local/bin/python3.13` on Apple Silicon without Rosetta, where no native interpreter is as new. The guard keeps working, because it tries the next candidate.
- Once a standard location holds a qualifying interpreter, `PATH` does not steer `kk`. Add or remove a versioned name in a standard location instead, as CI does with `/usr/local/bin/python3.18`.
- A `PATH` entry with a literal `~`, from a misquoted export, is skipped as not absolute.

**Latency.** Selection adds no process on a host with an interpreter in a standard location; the search costs about 0.35 ms there. With the interpreter pinned, the guard's Read and Bash p95 moved by 0.3 ms or less between the revision before this work and the final code, measured on one Linux host; the [testing guide](../contributing/testing.md#permission-guard-verification) records the figures. A host whose only qualifying interpreter is on `PATH` pays for pass 2 on every guarded call: about 0.11 ms per `PATH` directory, or 3.2 ms for the 29 directories of that host. The 30 ms Read target stays a separate open item.

**Typing.** ADR 0016 said that parsed JSON stays `Any` until existing validation narrows it. `state.json` is now narrowed to its `TypedDict` by a cast after the existing format check, with no added validation. The annotations describe the program, not the data.

**No guard pattern needed atomic grouping.** Timed growth tests now cover the guard's eight literal and terminator patterns. One input was quadratic: an unterminated string full of escaped quotes. The cause was `finditer` starting again at every quote, which an atomic group cannot fix. The fix is in how the engine calls the patterns; no pattern changed.

**Inline code has a reading limit.** A second quadratic input was a script of write calls that never close, each of which the engine read to the end of the code. Reading every call once from a shared pass would not preserve today's decisions, because each call's quotes are read afresh from where it starts. The engine now stops after a fixed allowance of 262,144 characters plus sixteen passes over the code and refuses the call as a guard failure, as it already does for shell nesting beyond its limit. Decisions for code within the allowance are unchanged. Calls that close can reach the limit too, but only when more than sixteen of them are nested around one large literal: about 25 around a 32 KiB one. The reading is counted for every textual match of a write call's name, including one inside a comment or a string. In a sample of 10,510 source files (this repository, the Python standard library and a set of installed JavaScript packages), each treated as one piece of inline code, none was refused and the most any file used was 6% of its allowance. Inline code from real agent sessions, and code in other languages, were not measured. A third, smaller quadratic step, one copy of the remaining text per numeric escape, was removed from escape decoding. One known limit remains: the allowance is per piece of inline code, so a command made of very many small pieces, each just under the point where the limit applies, still costs about 200 characters of reading per character of input, as it did before. By estimate, not measurement, about 1.3 MB of such input would reach the hook timeout, where about 55 KB would have before.

**Extending the list.** `python3.19` is the newest name the search asks for. A newer `python3` is still found by pass 3. Before CPython 3.20 is worth preferring, add the name to the search block in all three scripts, to the protected paths in `guard-rules.json`, and to the range in `kk/lib/validation.py`. Tests tie the three copies of the block, that range and the protected paths together. The `python3.19` stand-ins in the tests and CI's `python3.18` link move up with it.

**Reopening condition.** Revisit the floor when Python 3.11 leaves upstream security support (October 2027), or earlier if `kk` or the guard needs a newer runtime. A later floor changes the same constants and drops names from the bottom of the list. It also needs this ADR's transition analysis again for the releases then in use, because they will run the candidate under whatever `python3` they have. ADR 0016's condition for leaving Python is unchanged.
