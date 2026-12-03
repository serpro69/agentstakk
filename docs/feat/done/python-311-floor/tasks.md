# Tasks: Python 3.11 floor

> Design: [./design.md](./design.md)
> Implementation: [./implementation.md](./implementation.md)
> Issue: [#213](https://github.com/serpro69/agentstakk/issues/213)
> Status: done
> Created: 2026-11-27
> Not Doing: production tomllib use, `KK_PYTHON` override, possessive quantifiers or `(?>…)` in guard.py, hand-written modernization sweeps, floor for cpr.py/prepare_instructions.py, changing v0.27.x or making install.sh upgrade, recording the interpreter in state.json

## Task 1: Guard latency baseline
- **Status:** done
- **Depends on:** —
- **Size:** S
- **Can run in parallel with:** —
- **Docs:** [implementation.md#task-1-guard-latency-baseline](./implementation.md#task-1-guard-latency-baseline)

### Subtasks
- [x] 1.1 At current HEAD, run the Read/Bash p95 probes in `test/test-hooks.sh` with `CI` unset and `KK_GUARD_INTERPRETERS` pinned to a 3.11+ interpreter; record host, OS, Python version and both p95 values in this task's execution context
- [x] 1.2 Record which interpreter the unpinned default list selects on this host

### Execution context

**2026-11-30, observed. Baseline revision:** `87887924` (master, clean tree).

**Host:** Apple M4 Pro (arm64, 14 cores, 48 GiB), macOS 27.2.1 (26B131). Probe `bash` = `/opt/local/bin/bash` 5.3.15 (first on `PATH`; `guard.sh` is run as `bash <guard.sh>`). Timing harness (`TEST_PYTHON`) = `/opt/homebrew/bin/python3` 3.15.2. `CI` unset. Load average at start: 1.73 / 2.06 / 2.80 (desktop session, not idle).

**Interpreters on this host:** `/opt/homebrew/bin/python3` → Homebrew `python@3.15` 3.15.2. `/opt/homebrew/bin/python3.13` 3.13.18, `python3.14` 3.14.10 and `python3.15` 3.15.2 are also present. `/usr/bin/python3` is the Command Line Tools 3.9.6. There is no `/usr/local/bin/python3*` and no `~/.local/bin/python3*`.

**Pin:** `/opt/homebrew/bin/python3.15` (3.15.2). It resolves to the same Cellar binary that the default list selects today. After Task 2, newest-first discovery should select `/opt/homebrew/bin/python3.15` on this host too, so Task 10's pinned run and default run compare the same interpreter, and any difference is the cost of the candidate list.

**Pinning gap (observed):** `test/test-hooks.sh:18` builds `guard_env` with `env -u KK_GUARD_INTERPRETERS`. Both probes run under it, and the Bash probe's subprocesses inherit its environment. So exporting `KK_GUARD_INTERPRETERS` before `bash test/test-hooks.sh` is silently stripped, and the probes measure the default list. To pin, the baseline ran a scratch copy of the script that differs in two lines only:
```bash
sed -e 's|^SCRIPT_DIR=.*|SCRIPT_DIR=<repo>/test|' \
    -e 's|^guard_env=(env -u KK_GUARD_INTERPRETERS|guard_env=(env KK_GUARD_INTERPRETERS=/opt/homebrew/bin/python3.15|' \
    test/test-hooks.sh > /tmp/<scratch>/test-hooks-pinned.sh
env -u CI bash /tmp/<scratch>/test-hooks-pinned.sh
```
The default run used the unmodified `bash test/test-hooks.sh`, with `CI` and `KK_GUARD_INTERPRETERS` unset. Captured as capy run `59daa157-1f7b-49ae-875d-3fec581baf3d`. That log expires 2026-12-01, so the numbers below are the durable record.

**Results (ms; three consecutive runs each; Read = 100 samples, Bash = 106 corpus rows):**

| Run | Read p95 | Bash p95 |
| --- | --- | --- |
| Pinned `python3.15`, run 1 | 43.75 | 49.12 |
| Pinned `python3.15`, run 2 | 39.42 | 49.23 |
| Pinned `python3.15`, run 3 | 44.97 | 58.08 |
| **Pinned median** | **43.75** | **49.23** |
| Default list, run 1 | 43.93 | 48.11 |
| Default list, run 2 | 45.34 | 54.78 |
| Default list, run 3 | 44.77 | 47.92 |
| **Default median** | **44.77** | **48.11** |

All runs passed the local 60 ms Read and 100 ms Bash limits. Run-to-run noise on this host is about ±3 ms for Read and up to about 10 ms for Bash (one outlier run each), so Task 10 should compare medians over at least three runs, not single values.

**1.2, default selection (observed):** today's macOS list is `/opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3 python3` (`guard.sh:55`). Its first candidate exists and runs (3.15.2 ≥ the current 3.9 floor), so the loop stops there. The default list therefore selects `/opt/homebrew/bin/python3` → 3.15.2, never `/usr/bin/python3` 3.9.6.

**Deferred (unassigned): pinning in Task 10.** *Reason:* Task 1 was measurement only, and changing the test was out of scope. *Next action:* Task 10 repeats the scratch-copy recipe above with the same pin. If Task 2 or later changes `test/test-hooks.sh:18`, or adds a supported pin knob, use that instead and state the method change next to the comparison. *Verification:* the Task 10 record names the pin method, and its pinned run selects `/opt/homebrew/bin/python3.15`.

**Review:** no `/kk:review-code` or `/kk:test` cycle was run. The task changes no code or tests; the only diff is this record.

## Task 2: Guard discovery and floor
- **Status:** done
- **Depends on:** Task 1
- **Size:** M
- **Slicing:** Risk-First — the guard runs on every tool call, for plugin-only installs too, and fails closed
- **Can run in parallel with:** Task 8
- **Docs:** [implementation.md#task-2-guard-discovery-and-floor](./implementation.md#task-2-guard-discovery-and-floor), [design.md#1-interpreter-discovery](./design.md#1-interpreter-discovery)

### Subtasks
- [x] 2.1 In `klaude-plugin/scripts/guard/guard.sh`, replace `default_interpreters` with the marked interpreter search block (versioned `python3.19`…`python3.11` across Homebrew, `/usr/bin`, `$HOME/.local/bin`, then `PATH`, then the existing bare-`python3` list); keep the candidate loop and `KK_GUARD_INTERPRETERS` semantics unchanged; no forks
- [x] 2.2 Update the final denial to name 3.11 and the uv / Homebrew / distribution install routes
- [x] 2.3 `run-guard.py`: `FLOOR = (3, 11)` and new stderr text, still 3.6-parseable
- [x] 2.4 Update the `too-old` fixture text in `test/fixtures/guard/interpreter.sh` and its assertions in `test/test-hooks.sh` and `test/guard/test_guard.py`
- [x] 2.5 Wrapper discovery tests with private stand-ins and controlled `PATH`/`HOME`: versioned name beats a too-old `python3`, `$HOME/.local/bin/python3.11` found off-`PATH`, bare too-old only → new denial → verify: `bash test/test-hooks.sh`
- [x] 2.6 Keep `guard.py` at the 3.9 AST check, reworded as the v0.27 self-test requirement; add pyright `executionEnvironments` (guard 3.9, `kk/lib` 3.9 for now) → verify: `make typecheck`
- [x] 2.7 CI matrix in `.github/workflows/machine-delivery.yml` → `['3.11', '3.x']`
- [x] 2.8 `make generate-guard` → verify: `make check-guard`, `bash test/test-guard.sh`, `bash test/test-codex-hooks.sh`
- [x] 2.9 (added 2026-11-30, user decision after review) Two-pass order with absolute `PATH` directories only; `selfmod` entries for interpreter candidates in `guard-rules.json` → verify: corpus rows, `bash test/test-hooks.sh`, `make check-guard`

### Execution context

**2026-11-30, observed. Base:** `4769125b` (branch `python-311-floor`). Candidate: staged index.

**Accepted decisions (user, 2026-11-30, after the isolated review of the first draft):**
- **Two-pass search order** replaces design §1's per-version interleaving. Source: both reviewers. The `code-reviewer` found that putting `PATH` names first starts pyenv, asdf and mise shims and walks slow `PATH` entries on every call. The user chose "Two passes" over "Keep design order". Accepted cost: an interpreter found only on `PATH` loses to a qualifying one in a standard location. design.md §1 and implementation.md §Interpreter search list were updated to match.
- **`selfmod` protection for interpreter candidates.** Source: both reviewers. An agent could replace `~/.local/bin/python3.N` (or a Homebrew one) with `/usr/bin/true` and disable the guard. The user chose "Add selfmod rules" over "Record residual risk" and "Drop ~/.local/bin". Engine `selfmod` entries accept only exact paths or a trailing `/**`. The fix therefore adds 30 exact entries: `python3` and `python3.11`…`python3.19` under `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin`. `guard.py` is unchanged.

**Fixes within the task (no requirement change):**
- `PATH` lookups use absolute `PATH` directories only, and every candidate is an absolute path. Both reviewers found the defect. With `command -v python3.19`, an empty, `.` or relative `PATH` entry resolved against the hook's working directory, which is the project. Observed: with `PATH="::<tools>"` and an executable `python3.19` in the working directory, the first draft ran it and allowed the call. The fixed wrapper does not. The regression test is in test-hooks.sh, "Empty and relative PATH entries never run an interpreter from the working directory".
- The candidate list is built one pass at a time, through `kk_python_candidates_fill PASS`. Building the whole list cost 3.7 ms per call under `/bin/bash` 3.2 with this host's 41-entry `PATH`. Pass 1 alone costs 0.17 ms under Bash 3.2 and 0.11 ms under Bash 5.3. The `PATH` pass (3.4 ms here) runs only when no standard location has a working interpreter.
- test-hooks.sh honours `KK_GUARD_TEST_PYTHON` and refuses an interpreter older than 3.11 with a clear message. Source: Codex P2; a bare `python3` older than 3.11 made the suite fail even though production discovery worked.

**Verification (author-run; macOS 27.2.1 arm64; `python3` = Homebrew 3.15.2):** `test-guard.sh` ran 114 tests, OK. `test-hooks.sh`: 282 passed, 0 failed, 2 skipped. `test-codex-hooks.sh`: 231 passed, 0 failed. `make typecheck`: 0 errors. `make check-guard`: clean once staged. `shellcheck`: clean. Under `/bin/bash` 3.2.57: default discovery allows; with `HOME` unset it allows; with `KK_GUARD_INTERPRETERS=""` it denies with the new message. One latency run gave Read p95 44.37 ms and Bash p95 52.97 ms, inside Task 1's noise. Not run: CI (3.11 / 3.x on ubuntu-24.04), any Linux, WSL, pyenv or RHEL host.

**Review round 2 (Codex via clink, COMMENT):** It confirmed that the round-1 findings are resolved, or acceptably deferred in the case of validation `HOME`. It found no loop-control or trap defect.
- **P3, fixed:** a relative `KK_GUARD_TEST_PYTHON` produced a dangling fixture link. It is now made absolute, and the suite passes with a relative override.
- **P2, accepted as a known cost of the `selfmod` decision; no engine change in Task 2.** Observed against both HEAD and candidate rules:
  - A copy or install whose destination is a directory, such as `cp tool /usr/local/bin/` or `/opt/homebrew/bin/`, is now denied. On machine installs, `~/.local/bin/` already behaved this way at HEAD because of the recorded `kk` launcher. Plugin-only installs have no `state.json`, so for them `~/.local/bin/` is newly affected too; the `code-reviewer` corrected this in round 2. The workaround is unchanged: name the destination file. Corpus rows now pin both accepted denials and both ways through, so an engine fix changes them deliberately.
  - `ln -sf /opt/homebrew/bin/python3 ./link` is denied because the engine treats every `ln -f` operand as a target (`guard.py` `mutation_operands`). `ln -s` without `-f` is allowed.
  - *Next action (Task 9, unassigned):* document both in the configuration guide's `selfmod` section.
  - *Possible follow-up (unassigned):* make the engine's `ln -f` handling precise. That is an engine parser change that would need its own corpus.
- **Evidence the reviewer requested, supplied by the author:** a probe copy of `guard.sh`, with the standard locations pointed at nonexistent directories (3 changed lines), was run under `/bin/bash` 3.2.57 and Bash 5.3.15 with `PATH="::rel:<dir>:<tools>"`. Pass 2 ran only `<dir>/python3.12` and allowed. With only an old bare `python3`, pass 3 ran it, then denied with the install hint. Relative entries were ignored. A Linux lifecycle result is still unavailable; see the deferred items.
- `test-kk.sh` after round 2: 128 tests, OK.

**Review round 2 (`code-reviewer`, APPROVE scoped to Task 2 code, no P0–P2):** it confirmed both round-1 P2s are resolved, or reduced to residuals the user accepted. Its P3s were handled as follows:
- **Pass-2/3 coverage:** `list_candidates` now evaluates the block under guard.sh's shell contract (`set -Eeuo pipefail`, `set -f`, ERR trap). The relative-PATH end-to-end test passes vacuously wherever pass 1 succeeds. The `/*` filter is checked by the list test, and the uncommitted probe above covered passes 2 and 3 end to end.
- **Other P3s** (false positives, interpreter-prefix residuals, generated docs rendering): recorded above and in the deferred list.
- **Task 3 note:** `kk/bin/kk` must loop passes 1→3 the same way. With "exec the first existing candidate", an unselected pyenv shim reached in pass 2 would break `kk`, so the dispatcher needs a cheap viability rule or the broken-shim fallback. Decide in Task 3.

**Skipped tests (evidence limit):** two discovery cases skip on any host with a standard-location `python3.N` or bare `python3`, which includes this Mac and ubuntu-24.04 CI: "A versioned interpreter on PATH wins over an older python3" and "Only an older bare python3 denies with the install hint". Their logic is covered by the pure candidate-list tests and the `KK_GUARD_INTERPRETERS` too-old denial test.

**Deferred:**
- **(Owner: Task 3, unassigned)** `kk/lib/validation.py:71` sets `HOME` to a temporary workspace for the candidate's hook self-tests, so `~/.local/bin/python3.N` is invisible there. A host whose only 3.11+ interpreter is an off-`PATH` uv install passes at runtime but fails validation, and `kk install`/`upgrade` refuses the candidate before staging. This fails safe, but it's a false refusal. Source: Codex round-1 P1. *Next action:* in Task 3, give validation's subprocesses the caller's `~/.local/bin` (for example, prepend it to `PATH` when it exists), together with the dispatcher's discovery under the same environment. *Verify:* a kk test with a private `HOME/.local/bin/python3.N` that isn't on `PATH` and an old `python3`.
- **(Owner: Task 4 / Task 9, unassigned)** For upgrades from v0.27.x, v0.27's own `validation.py` runs, so the gap above can't be fixed in the candidate. Users whose only 3.11+ interpreter is off-`PATH` must put `~/.local/bin` on `PATH` before `kk upgrade`. *Next action:* Task 4 records the outcome, and the release notes (Task 9 / 10.6) state the workaround.
- **(Owner: Task 9, unassigned)** ADR 0017 must cover these residuals:
  - the residual trust in arbitrary absolute `PATH` directories (pass 2 and pass 3), which a static `selfmod` baseline can't enumerate and which predates this design;
  - pre-release interpreters being preferred because the search is newest first;
  - the interpreter's standard library under its prefix (uv `~/.local/share/uv/python/…`, the Homebrew Cellar, pyenv). `-I -S` doesn't protect it, and only the `bin/` realpath chain is in `selfmod`. Not added: `~/.local/share/uv/python/**` was suggested as one cheap entry, but it is beyond the user's decision. Don't protect the whole Cellar; it would catch every Homebrew package.
  - writers the guard doesn't parse (`pip install --user` console scripts, `uv tool install`, `curl -o`, `tar -C`, `go build -o`), which can still create a protected name;
  - `PATH` entries with a literal `~` (a misquoted export) are now skipped as non-absolute; bash's `command -v` would have searched them.

  Source: `code-reviewer` round 2, P3.

  configuration.md (generated) problems:
  - It renders absolute entries as rule syntax (`//opt/homebrew/bin/python3`).
  - It lists 30 near-identical lines.
  - Its note on directory destinations still names only the `kk` launcher. It should also name the `ln -sf` and directory-destination ways through, and say plugin-only users are now affected.

  *Next action:* in Task 9, have `scripts/generate-guard.sh` render `//x` as `/x`, or group the entries, and update that note. *Verify:* ADR 0017 review; `make check-guard`.
- **(Unassigned)** `test/test-hooks.sh` isn't run by any CI workflow (pre-existing), so the new discovery tests run only locally. *Next action:* decide whether `machine-delivery.yml` should run it. *Verify:* a CI job log showing test-hooks.sh.
- **(Owner: Task 4)** With the 3.9 CI leg removed, nothing in CI runs `guard.py` on 3.9 (design Rule 2) until Task 4's transition job lands. Task 8 can run in parallel with Task 2, so its regex changes are checked only by the 3.9 AST test and pyright until then.

## Task 3: kk discovery and floor
- **Status:** done
- **Depends on:** Task 2
- **Size:** M
- **Can run in parallel with:** Task 8
- **Docs:** [implementation.md#task-3-kk-discovery-and-floor](./implementation.md#task-3-kk-discovery-and-floor)

### Subtasks
- [x] 3.1 `kk/bin/kk`: add the identical search block; use the selected interpreter for self-location and both exec lines; explicit "no Python 3.11+ interpreter found" error; leave the `jq` release selection byte-for-byte unchanged
- [x] 3.2 `install.sh`: add the identical block, run the heredoc under the selected interpreter; bootstrap floor `(3, 11)` with install hint, still 3.6-parseable
- [x] 3.3 `kk/lib/run.py`: `FLOOR = (3, 11)` plus install hint; remove the pre-3.10 `exec_module` pyright ignore
- [x] 3.4 Move the `kk/lib` pyright environment to 3.11 → verify: `make typecheck`
- [x] 3.5 `test/kk/test_install.py`: floor-message test at 3.10; non-entry grammar checks at 3.11; entry points stay at 3.6 with the no-`__future__` assertion
- [x] 3.6 Dispatcher discovery test: private `python3.12` link plus a too-old `python3` → `kk status` from a checkout succeeds
- [x] 3.7 Parity test asserting the marked block is identical in `guard.sh`, `kk/bin/kk` and `install.sh` → verify: `bash test/test-kk.sh`; editing one block by hand makes it fail
- [x] 3.8 (from Task 2's deferred list) `validation.py`: keep the caller's `~/.local/bin` reachable for the candidate's self-tests, whose `HOME` is a temporary workspace

### Execution context

**2026-11-30, observed. Base:** `1c3d2fb0` (branch `python-311-floor`, clean tree).

**Accepted decision (user, 2026-11-30): probe passes 2 and 3.** Source: Task 2's note "decide in Task 3". Design §1 says the dispatcher "executes the first candidate that exists". That breaks in two cases. An unselected pyenv/asdf shim found in pass 2 (`~/.pyenv/shims/python3.12` when 3.11 is selected) would break every `kk` command. In pass 3, an old `/usr/bin/python3` would hide a working `python3` later on `PATH`. The user chose "Probe pass 2/3" over "Probe runs only" and "Keep design as is". `kk/bin/kk` and `install.sh` behave as follows:
- Pass 1: run the first existing candidate with no extra process. A versioned name in a standard location proves its version.
- Passes 2 and 3: start each existing candidate once with `-I -c` (stdin from `/dev/null`, because `install.sh` may be piped to bash). Use it only if it runs and reports ≥ 3.11. Otherwise try the next one.
- No qualifying candidate: the dispatcher or installer prints `kk: no Python 3.11+ interpreter found; install Python 3.11 or newer (uv, Homebrew, or your distribution's python3.11 package)` and exits 1.
- The floor checks in `run.py` and the bootstrap remain as backstops for direct invocation.
design.md §1 is updated to match.

**Observed:** `kk status` from a checkout with no state needs only `bash`, `dirname` and the interpreter on `PATH`, so dispatcher tests can control `PATH` completely. Pass 1 checks newest first, so a `python3.19` stand-in in a private `$HOME/.local/bin` wins over any real interpreter on the host (Task 2's technique). Pass 2 and 3 tests need the standard locations hidden. They run a copy of the dispatcher with those paths rewritten, and the test asserts that every rewrite matched.

**Observed, pyright (3.4 fix within the task; no requirement change).** Moving the `kk/lib` execution environment to 3.11 was not enough: `make typecheck` still failed on `run.py`'s `exec_module` once the ignore was removed. pyright 1.1.414 applies an execution environment's `pythonVersion` to syntax only. It evaluates the standard-library stubs' `sys.version_info` checks at the **top-level** `pythonVersion`.
- Probes on this host: a `match` statement in the guard was flagged at 3.9. But with the top level at 3.9, `kk/lib` could not see `typing.Self`, `NotRequired` or `hashlib.file_digest`, and `run.py`'s `Loader` lacked `exec_module`, because `importlib._abc` is 3.10+ in typeshed VERSIONS. Design §4's reason for the ignore (stubs before 3.10) was right in substance; the 3.11 environment simply didn't reach the stubs.
- Raising the top level to 3.11 in one config fixes kk. It also stops pyright from flagging 3.11-only stdlib use in the guard; observed with a `hashlib.file_digest` probe in the guard.
- **Fix:** `pyrightconfig.json` now has top-level 3.11 and keeps the guard's 3.9 environment for syntax and editors. The new `pyrightconfig.guard.json` checks the guard alone at 3.9. `make typecheck` (and so CI's `typecheck` job) runs both. Verified with probes: the guard run flags `file_digest`, and kk accepts `Self` and `NotRequired`.
- **Evidence limit (Rule 2):** the bundled typeshed no longer models 3.9; `itertools.pairwise` and `typing.TypeAlias` are unguarded. So pyright cannot catch 3.10-only stdlib use in the guard, before or after this change. Rule 2's stdlib enforcement for 3.10 APIs rests on Task 4's transition job, which runs `guard.py` on a real 3.9. *Next action (Task 9, unassigned):* say so in ADR 0017's Rule 2 consequences. *Verify:* ADR review.

**Test fixture change:** `standalone_downloads` injected its download stub as `python3` on `PATH`. Pass 1 now selects a standard interpreter first, so both standalone tests failed: they never reached the stub. The stub is now `$HOME/.local/bin/python3.19`, which pass 1 selects on any host. This is the same skip-if-host-has-3.19 rule as the discovery tests.

**Validation `HOME` (3.8), superseded during review:** the first version appended the caller's `$HOME/.local/bin` to the self-tests' `PATH`. Codex showed that this breaks when `HOME` contains `:`, and it moved uv interpreters from pass 1 to pass 2, so the self-test could select a different interpreter than production. `validation.validate` now symlinks the caller's exact `python3.11`…`python3.19`, when they are executable regular files, into the private workspace's `.local/bin`. It touches nothing else and lists no directory; an unreadable entry (`OSError`) is skipped. Pass 1 then sees the same versioned names, in the same order, as at runtime. The parity test ties `range(11, 20)` to the block's minor list. `test_selftest_selects_the_callers_uv_interpreter` runs a real `install.sh --local` with a logging `python3.19` that is only in a caller `HOME` containing `:`. It asserts that every interpreter start in the self-test workspace used the private link.

**Assumption 1 (jammy `python3.11` 3.11.0~rc1):** unverified. No Ubuntu 22.04 image is cached on this host, and pulling one was out of proportion for the task.

**Review fixes (2026-11-30, isolated review; no requirement changes):**
- **CI matrix fidelity (P2, both reviewers).** Pass 1 prefers ubuntu-24.04's `/usr/bin/python3.12` to setup-python's interpreter on `PATH`. So dispatched kk and guard calls would no longer run on the 3.11 or 3.x matrix Python. `machine-delivery.yml`'s test job now links the matrix interpreter as `/usr/local/bin/python3.18` and prints its version. That name outranks 3.12 but stays below the tests' `python3.19` stand-ins, which therefore don't skip.
- **Probe each pass-2/3 candidate once (Codex P3).** Pass 3 repeats `/usr/bin/python3` when `/usr/bin` is on `PATH`. The loops keep an exact-match `probed` array; an earlier newline-delimited string mismatched on a newline in a `PATH` entry (Codex P3, round 2).
- **Tests.**
  - The "old" stand-in starts but reports 3.10 to `-c` code, so a startup-only probe fails the tests (Codex P3).
  - The discovery class now sits above the `__main__` guard (`code-reviewer` P3).
  - The parity test also compares the dispatcher's and installer's selection loops, and ties validation's `range(11, 20)` to the block.
- **`test/test-template-sync.sh`** runs `migrate --help` through `kk/bin/kk` with a private `KK_HOME` instead of bare `python3 run.py`. Bare `python3` would be refused on a host whose `python3` is older (`code-reviewer` P3).
- **design.md "Not Doing"**: the `KK_PYTHON` bullet no longer claims that `PATH` steers kk (`code-reviewer` P3).

**Verification (author-run on the final revision, 2026-11-30; macOS 27.2.1 arm64; test interpreter Homebrew 3.15.2):**
- `bash test/test-kk.sh`: 134 tests, OK.
- `make typecheck`: both runs 0 errors.
- `shellcheck kk/bin/kk install.sh test/test-template-sync.sh`: clean.
- `bash test/test-template-sync.sh`: exit 0.
- Guard checks, unchanged code: `test-hooks.sh` 282 passed, 0 failed, 2 skipped (the same skips as Task 2); `test-guard.sh` OK; `make check-guard` exit 0.
- The block hashes identically in guard.sh, kk/bin/kk and install.sh.
- `/bin/bash` 3.2.57:
  - the dispatcher with `KK_HOME` unset and `PATH=/usr/bin:/bin` ran `status` with exit 0;
  - in round 1, `install.sh` piped to `bash -s` installed with exit 0.
- Mutations, each reverted and compared byte for byte; each fails at least one test:
  - an edit to one block;
  - skipping the pass-2/3 probe;
  - a startup-only probe;
  - no dedupe;
  - installer-loop drift;
  - no interpreter links in validation;
  - a validation range that drifts from the block.
- Not run: CI, Linux, WSL, a real pyenv shim, a real uv interpreter reached through two symlinks (the self-test link pointing to a uv link).

**Review outcome (`/kk:review-code` isolated, four rounds, 2026-11-30):**
- `code-reviewer` (Claude) final verdict: COMMENT, pending this record and the full run, then APPROVE for the code. No open code findings.
- Codex via clink (OpenAI, provider assumed from PAL's shipped manifest) final verdict: no findings in round 4; all of its earlier findings resolved.
- The authoring provider, Anthropic, was excluded from the clink roster. `agy` and `gemini` were unavailable or retired.

**Deferred:**
- **(Unassigned) CI confirmation.** *Reason:* CI can't run locally. *Next action:* run machine-delivery's `test` job on this branch. *Verify:* on both legs, the "Make interpreter discovery select the matrix Python" step prints the matrix version and `ln -s` succeeds, and `test-kk.sh` passes with `test_selftest_selects_the_callers_uv_interpreter` not skipped.
- **(Owner: Task 4) Rollback without a 3.11+ interpreter.** The new dispatcher refuses before it selects a release, so `kk rollback` to v0.27 also needs a 3.11+ interpreter, even though v0.27 itself runs on 3.9. *Next action:* Task 4 records it, and Task 9's release notes name the workaround: run the retained release's own dispatcher. *Verify:* the transition test's rollback step, and the release notes.
- **(Owner: Tasks 5 and 9) Bare-`python3` consumers.** After Tasks 5–7 make kk/lib need 3.11, these still load kk/lib under bare `python3`: `test/test-kk.sh` (`${KK_TEST_PYTHON:-python3}`), `.github/workflows/generated-check.yml` (`python3 -B -m unittest test_migrate…`) and `.github/scripts/release-guard-version.sh` (which imports `guard_identity`). CI runners have 3.12+, so only contributor hosts are affected. *Next action:* Task 5 checks each one, and Task 9's testing docs state the requirement. *Verify:* each runs on a host whose `python3` is older.
- **(Residual, accepted decision) Pass 1 is never probed.** A broken versioned interpreter in a standard location makes every `kk` command fail. One example is a stale x86 `/usr/local/bin/python3.13` on Apple Silicon without Rosetta, if it is newer than the native one. The guard would keep working through its broken-shim retry. *Next action (Task 9):* list it in ADR 0017's residuals. *Verify:* ADR review.
- **(Optional, unassigned)** `KK_GUARD_INTERPRETERS` on the Codex-adapters CI step is redundant with the `python3.18` link. Remove it only after CI confirms the link step.

## Task 4: Upgrade from v0.27.x
- **Status:** done
- **Depends on:** Task 3
- **Size:** M
- **Slicing:** Risk-First — the only path that runs fixed, released code against the new floor
- **Can run in parallel with:** Task 5, Task 8
- **Docs:** [implementation.md#task-4-upgrade-from-v027x](./implementation.md#task-4-upgrade-from-v027x), [design.md#3-upgrading-from-v027x](./design.md#3-upgrading-from-v027x)

### Subtasks
- [x] 4.1 Floor check as the first statements of `kk/lib/cli.py`, before any sibling import, raising `ValueError`; staged-location message names `KK_HOME=<home> <home>/staging/<v>/kk/bin/kk upgrade` (shell-quoted), otherwise the plain floor message; comment explains why the check exists
- [x] 4.2 Test that the `cli.py` floor constant equals `run.FLOOR`
- [x] 4.3 Transition test (`test/kk/test_transition.py` or similar): install a real `git archive v0.27.0` tree under `KK_TEST_OLD_PYTHON` as `python3`, `kk upgrade --local <checkout>` → exit 1 with the command, state still `staged`, previous release active, staging present; run the printed command → new release active; `kk status` ready; `kk rollback` restores v0.27.0 → verify: passes locally; fails with 4.1 temporarily removed
- [x] 4.4 Check v0.26.x the same way if the tag is reachable; record the result and update design.md Assumption 3
- [x] 4.5 CI `transition` job: setup-python 3.9 and 3.12, export `KK_TEST_OLD_PYTHON`, run the transition test

### Execution context

**2026-11-30, observed. Base:** `e06b2433` (branch `python-311-floor`, clean tree). Old interpreters on this host: `/usr/bin/python3` 3.9.6 (Command Line Tools) and `/opt/local/bin/python3.10` 3.10.19. Tags `v0.27.0` and `v0.26.1` are reachable.

**Observed, released v0.27.0 enforces no floor.** ADR 0016's 3.9 floor landed on 2026-11-27, after the v0.27.0 release on 2026-11-26, and is unreleased.
- v0.27.0's `kk/lib`, `install.sh` bootstrap and guard parse at the 3.6 grammar and don't use `from __future__ import annotations`. A search found no 3.9-only standard-library calls. So v0.27.0 likely runs under a `python3` as old as 3.6: RHEL 8 ships 3.6, Amazon Linux 2 ships 3.7 and Ubuntu 20.04 ships 3.8.
- Design §3 and Rule 2 assume v0.27's interpreter is at least 3.9. Success criterion 3 covers "a 3.9 `python3`" only, so no requirement conflicts. Below 3.9, behavior is safe but less helpful:
  - The candidate `guard.py` parses at the 3.7 and 3.8 grammar, and a search found no 3.9-only calls. So 3.7 and 3.8 probably reach Rule 1's command, but only because the guard happens to stay compatible. Not run with a real 3.7 or 3.8: no such interpreter is on this host, and installing one with uv would also add executables to `~/.local/bin`. *Deferred (unassigned):* run the transition test with `KK_TEST_OLD_PYTHON` set to a 3.8 interpreter, for example `uv python install 3.8` on a scratch machine; if it fails, Task 9's release notes cover 3.7 and 3.8 with the `PATH` workaround.
  - On 3.6, `guard.py`'s `from __future__ import annotations` is a SyntaxError. v0.27's pre-staging self-test then fails with a traceback. Nothing is staged and Rule 1's command never appears.
- *Deferred (owner Task 9, unassigned):* the release notes and ADR 0017 must give a workaround that works for any old `python3`: run `kk upgrade` with a 3.11+ interpreter named `python3` first on `PATH`. ADR 0017 must also state the real compatibility range of v0.27.0. *Verify:* release-note and ADR review.

**Correction (2026-12-01, Task 9 review; Codex P2, confirmed against both tags).** The range above is too wide. Released kk needs Python 3.8:
- `kk/lib/cli.py:479` at v0.27.0 and v0.26.1 calls `add_subparsers(dest="command", required=True)`, and `required` is new in 3.7. Under 3.6 every `kk` command fails there, before `main`'s handler.
- `kk/lib/state.py:36` at both tags calls `temporary.unlink(missing_ok=True)` in `atomic_write`'s `finally`, and `missing_ok` is new in 3.8. Under 3.7 every journal write raises `TypeError`, including the first one of an installation and the trial journal of the upgrade self-test.

So an installed kk runs under 3.8 or newer, and the "3.6" and "3.7" lines above describe hosts that cannot have kk at all. Only 3.8 remains below the guard's 3.9: the candidate's `guard.py` and `cli.py` pass a 3.8 grammar check (`ast.parse(feature_version=(3, 8))`, run 2026-12-01), so the upgrade probably reaches Rule 1's command there. Still not run on a real 3.8. The plugin-only guard is a different matter: earlier guards ran on 3.6 (ADR 0016), so those hosts are newly refused. ADR 0017 states both.

**Observed, cli.py grammar.** Rule 1 works only if the whole candidate `cli.py` compiles under the old interpreter. A SyntaxError happens before the floor check and isn't caught by v0.27's `main`. So `cli.py` joins the guard at the 3.9 grammar check, instead of the 3.11 that Task 3 gave non-entry modules. Below the guard's floor, v0.27 never imports `cli.py`, because the self-test fails first.

**Accepted decision (user, 2026-11-30): narrow success criterion 3 for interpreters found only through `HOME`.** Source: Codex P1 in the Task 4 review, which confirms Task 2's deferred item against the released validator.
- v0.27.0's and v0.26.1's `validation.validate` run the candidate's dispatcher and hooks with `HOME` set to a temporary workspace. A host whose only 3.11+ interpreter is uv's `~/.local/bin/python3.N`, with `~/.local/bin` off `PATH`, fails that self-test.
- Nothing is staged or activated, which is safe, but Rule 1's command never appears.
- The user chose "Narrow + document" over "Fix via passwd home". The rejected fix would have added an `eval`-based `~$USER` lookup to the shared search block, which runs in the guard's hot path and would widen the guard's trusted paths.
- design.md criterion 3 now states the assumption.
- *Next action (Task 9, unassigned):* the release notes give the workaround: put `~/.local/bin` on `PATH` for the upgrade. *Verify:* release-note review.

**Review fixes (2026-11-30, isolated review round 1; no requirement change beyond the decision above):**
- **Rule 1 also covers `releases/<v>` (both reviewers, P2).** Older releases import the candidate from `releases/<v>` in two cases: resuming an activation interrupted after `place`, and reusing a retained release. Before this fix those users got the plain floor message although a 3.11+ was installed, and the earlier printed `staging/` path no longer existed. `cli.py` now prints `…; finish it with: KK_HOME=<home> <home>/<staging|releases>/<v>/kk/bin/kk upgrade`, and design §3 Rule 1 is updated to match.
- **Transition test:**
  - It asserts exit 1 and runs the exact printed command (Codex P3).
  - The fake vendor CLIs run on the test interpreter through shims, and the old-`python3` wrapper logs only kk entry points, so "the restored dispatcher runs the old python3" can't pass vacuously. That also keeps Task 5's `tomllib` change to the fake Codex from breaking this test (`code-reviewer` P3).
  - `KK_TEST_OLD_PYTHON` is resolved to an absolute path, so a bare name like `python3.10` works (`code-reviewer` P3).
  - It now also interrupts the printed command's activation after `place`, using a stop-at checkpoint appended to the candidate's `state.py` the way `test_lifecycle.py` does. It then resumes through the released dispatcher, which must print the `releases/<v>` command.
  - Reuse of a retained release is not exercised: `--local` upgrades get fresh ids, and reuse by tag needs a network fetch. The same code branch is covered by the unit test's "placed" case.
- **design.md:** Rule 2's enforcement list now names `cli.py`'s 3.9 grammar check.

**Recorded from earlier tasks' deferred items:**
- **(Task 2) No CI job ran `guard.py` on 3.9.** Now covered: the `transition` job runs it under 3.9 through v0.27's validation. Pending CI.
- **(Task 3) Rollback without a 3.11+ interpreter.** The new dispatcher refuses before selecting a release. The released dispatcher self-locates its home from `releases/`, so `<home>/releases/<v0.27 id>/kk/bin/kk rollback` works under the old `python3`. Observed by comparing v0.27.0's `kk/bin/kk`; not exercised by a test. *Next action (Task 9, unassigned):* the release notes state it. *Verify:* release-note review.
- **Review round 2 fixes (2026-11-30):**
  - **Roll forward from the restored release** (Codex P2; also `code-reviewer`, as a P3 inherited from Task 3). After a rollback to v0.27 the new release is the rollback target. A second `kk rollback` through the restored dispatcher ran the new release's `run.py` under the old `python3`, which refused with a dead-end message.
    - `run.py`'s refusal now detects `<home>/releases/<v>/kk/lib` with `<home>/state.json` present. It prints `…; rerun with: KK_HOME=<home> <home>/releases/<v>/kk/bin/kk <arguments>`.
    - The same message covers a crash after `state.promote` and before `complete_publication`, which earlier rounds had recorded as a residual: the old dispatcher's next command gets the rerun command.
    - The transition test now rolls forward with the printed command.
    - `run.py` still parses on 3.6.
  - **Test tightening (Codex P3s):**
    - The interruption leg requires exit 79 and journal step `marketplace`.
    - The private bin exposes the test interpreter as `python3.<minor>`, as implementation.md specifies. Pass 2 can find it where no standard location has a qualifying interpreter; where one exists, pass 1 still selects it, for example CI's `/usr/bin/python3.12`.

**Review round 3 (2026-11-30):**
- Codex raised a P2 on the `run.py` rerun hint: with a publication pending, replaying `kk upgrade --local <checkout>` finishes the publication and then stages another copy, replacing the rollback target. A first fix rewrote any `upgrade …` to a bare `upgrade`.
- `code-reviewer` (P3) showed that the rewrite turned the read-only `upgrade --check` and `--help` into a mutating upgrade and silently dropped a named source. It also showed that "finish publication, then continue with the named source" is `install_locked`'s existing contract (`cli.py`, `pending_entry` branch); the same command through the new dispatcher behaves identically.
- The rewrite was reverted. The hint passes the user's arguments through unchanged, so the old-dispatcher path matches normal behavior. Codex's concern applies to any second upgrade, not to this hint.
- design.md §1 and §3 (Rollback) now describe the rerun command.

**Verification (author-run on the final revision, 2026-11-30; macOS 27.2.1 arm64; test interpreter Homebrew 3.15.2):**
- `bash test/test-kk.sh`: 138 tests OK, 2 skipped (the transition tests, without `KK_TEST_OLD_PYTHON`).
- `make typecheck`: both runs 0 errors.
- Transition test with `KK_TEST_OLD_PYTHON=python3.10` (MacPorts 3.10.19, given as a bare name) and with `/usr/bin/python3` (Command Line Tools 3.9.6): both tags (v0.27.0, v0.26.1) pass. Each run covers four steps:
  - a staged stop, then finishing with the printed command;
  - an activation interrupted after `place`, then the `releases/` command;
  - rollback to the release, which restores its dispatcher running the old `python3`;
  - rolling forward again with `run.py`'s rerun command.
- Mutations, each reverted and compared byte for byte:
  - with the floor check disabled, both transition tests and the unit test fail;
  - with the staging-only location check, both transition tests and the unit test's "placed" case fail;
  - without `run.py`'s rerun hint, both transition tests and the unit test fail.
- Not run: the CI `transition` job, Linux, and a real 3.6, 3.7 or 3.8 interpreter (deferred above).

**Review outcome (`/kk:review-code` isolated, four rounds, 2026-11-30):**
- `code-reviewer` (Claude): APPROVE for the code at the final revision, no open findings.
- Codex via clink (OpenAI, provider assumed from PAL's shipped manifest): COMMENT, no open findings. Its round-3 P2 was withdrawn after the resolution above.
- Both name the CI job as the remaining evidence.
- The authoring provider, Anthropic, was excluded from the clink roster; `agy` and `gemini` were unavailable or retired.

**Deferred:**
- **(Unassigned) CI confirmation.** *Next action:* run machine-delivery's `transition` job on this branch. *Verify:* setup-python provides 3.9 on ubuntu-24.04 (design Assumption 6), and both tags pass without skipping, including the stop-at and roll-forward steps. The job gates `release.yml` and `pre-release.yml`.
- **(Task 9, unassigned) Retirement set for ADR 0017.** These retire together with Rule 2, through a separate decision to drop direct upgrades from v0.26.x and v0.27.x:
  - `cli.py`'s floor check and its 3.9 grammar check;
  - `run.py`'s `releases/` rerun branch;
  - `test_transition.py`;
  - the CI `transition` job.

## Task 5: `file_digest` and tomllib in tests
- **Status:** done
- **Depends on:** Task 3
- **Size:** S
- **Can run in parallel with:** Task 4, Task 6, Task 8
- **Docs:** [implementation.md#task-5-file_digest-and-tomllib-in-tests](./implementation.md#task-5-file_digest-and-tomllib-in-tests)

### Subtasks
- [x] 5.1 `kk/lib/payload.py` `fingerprint` and `kk/lib/guard_identity.py` (regular files except `MANIFEST`): `hashlib.file_digest` → verify: digests unchanged against a pinned expected value
- [x] 5.2 `test/kk/codex`: replace the hand TOML value reader with `tomllib`, keeping the raw-string fallback
- [x] 5.3 `test/test-codex-structure.sh`: single `tomllib` validation that fails loudly when unavailable; `test/kk/test_codex.py`: drop the `skipTest` → verify: `bash test/test-kk.sh`, `bash test/test-codex-structure.sh`

### Execution context

**2026-11-30, observed. Base:** `38b59788` (branch `python-311-floor`, clean tree).

- **No digest was pinned.** `test_guard_identity.py` compares identities with each other and `test_lifecycle.py` compares a fingerprint with itself, so neither catches a changed digest. A new fixture test pins both values, computed with the pre-change code.
- **The fake Codex ran under the host's `python3`, not the test interpreter.** `InstallFixture` puts `test/kk` on `PATH`, and the fake's shebang is `#!/usr/bin/env python3`. On CI (setup-python's `python3`) and this Mac (3.15) that is 3.11+. On a host whose `python3` is older, with `KK_TEST_PYTHON` naming a newer one, a `tomllib` fake would fail. Task 4's transition test already runs the fakes through shims on `sys.executable`; that moves into `InstallFixture`.
- **Task 3's bare-`python3` consumers, checked:**
  - `test/test-kk.sh` (`${KK_TEST_PYTHON:-python3}`): an older interpreter fails somewhere inside the suite. It gets the same up-front 3.11 check and message as `test-hooks.sh`.
  - `.github/scripts/release-guard-version.sh` imports `guard_identity` under bare `python3`. It runs in `release.yml` and `pre-release.yml` on `ubuntu-latest` (`python3` 3.12), so no change. Its test, `test_release_guard_version.py`, runs it from a contributor's `PATH` and gets a private `python3` pointing at the test interpreter.
  - `.github/workflows/generated-check.yml` runs `test_migrate` under bare `python3` on `ubuntu-latest`: no change.
- **The fake Codex had two more direct consumers.** `test_codex_app.py` started it by path (`FAKE`), and `test_codex_activation.py`'s relative-vendor test linked to it from `relative-bin` with `PATH=relative-bin:/usr/bin:/bin`. On macOS, that `/usr/bin/python3` is 3.9. Both now go through the shared `fake_vendors` shims. Found by running the suite with a 3.10 `python3` first on `PATH`: 21 errors in `test_codex_app.py` before the fix.
- **Pre-existing since Task 3, fixed here (test fixtures only).** Two `test_codex_activation.py` tests restrict `PATH` to `defpath`-like directories. On a host whose only 3.11+ interpreters are in the real `~/.local/bin` (uv), which the test `HOME` hides, the candidate dispatcher refuses with "no Python 3.11+ interpreter found". Affected: `test_adding_codex_to_an_already_active_tag` and `test_relative_vendor_path_and_previously_reviewed_rollback_target`. Both failed identically at `38b59788` in a scratch worktree on this host. macOS has Homebrew in pass 1 and CI has `/usr/bin/python3.12`, so neither had seen it. Each test now puts a versioned link to the test interpreter in an absolute directory on its `PATH`.
- **Residual, released installer (observed in `v0.27.0:install.sh`, `intact`).** With no active release and a pending candidate, the released installer runs the candidate's `payload.py` through `runpy` under its own `python3`. After this task, that `fingerprint` call raises `AttributeError` under 3.10 or older. Neither `intact` nor the bootstrap catches it (released `install.sh:57`, `:174`), so the run ends in a traceback. Before, `fingerprint` passed and `package()` imported the candidate's `cli.py`. Rule 1 then raised the floor `ValueError` with `finish it with: KK_HOME=<home> <home>/staging/<v>/kk/bin/kk upgrade`, and the bootstrap printed it as `kk: …`. `run.py`'s own check runs only as `__main__` and doesn't apply here. (Corrected 2026-11-30 after review; the first version said `run.py` refused.) So the change loses Rule 1's finishing command on this path; both outcomes stop before anything is activated. It takes an interrupted first install by this release, retried with a v0.27 or older installer under an old `python3`. The first attempt through that installer still gets Rule 1's message; only the retry is affected. Recovery: rerun the current `install.sh`. It selects a 3.11+ interpreter and resumes the pending candidate through its own `intact()`.

  *Decision (author, 2026-11-30, within the accepted design; the user may override):* keep `hashlib.file_digest` in `payload.fingerprint`. Codex (P2) proposed keeping the chunked loop as a fallback for interpreters without `file_digest`. The `code-reviewer` (P3) recommended keeping the code and correcting this record. A fallback keeps a second hashing path alive for one rare, already fail-safe path. Success criterion 3 covers upgrades from v0.27, not a retried first install through a released installer. Design §4's note "the new `install.sh` guarantees 3.11 there" overlooked released installers; this entry records the gap. *Next action (Task 9, unassigned):* name the residual and the recovery ("rerun the current `install.sh`") in ADR 0017's transition residuals and the release notes. *Verify:* ADR and release-note review.

**Verification (author-run, 2026-11-30; Linux x86_64, jammy-based; `/usr/bin/python3` 3.10.12; uv 3.8, 3.9, 3.11.13, 3.12.11 and 3.14.10 in `~/.local/bin`):**
- Digests: the fixture and the real `kodex-guard` identity, `kodex-guard` fingerprint and `kodex-plugin` fingerprint are byte-identical before and after the change. The pins in `test_digests.py` were computed with the pre-change code. Mutation: hashing only the first 256 KiB fails the fingerprint pin; reverted.
- `bash test/test-kk.sh` with a 3.10 `python3` first on `PATH`, `KK_TEST_PYTHON` = uv 3.11.13 and `KK_TEST_OLD_PYTHON` = uv 3.9: 140 tests, OK, none skipped. Both transition tests (v0.27.0, v0.26.1) passed, the first Linux run of them.
- Default `PATH` (`python3` = 3.12.11): `test_digests`, `test_codex_app`, `test_codex_activation`, `test_claude_launch`, `test_release_guard_version`, `test_guard_identity` and `test_codex` pass. An earlier full run in this environment failed only the two Task 3 fixture tests above.
- `bash test/test-codex-structure.sh`: 34 assertions passed (7 TOML files: `.codex/config.toml` and the six agent files) under 3.12 and under `KK_TEST_PYTHON` = 3.11. With a 3.10 `python3` it exits 1 with the `tomllib` message. `test-kk.sh` with `KK_TEST_PYTHON=/usr/bin/python3` exits 1 with its 3.11 message.
- `make typecheck`: both configurations 0 errors. `shellcheck test/test-kk.sh test/test-codex-structure.sh`: only the existing SC1091 note.
- Not run: macOS, CI. The guard is untouched, so its suites weren't rerun.

**Review outcome (`/kk:review-code` isolated, one round, 2026-11-30):**
- `code-reviewer` (Claude): COMMENT, no P0–P2, no code changes requested. It found digest stability, cross-version consumers, the fake Codex's parse equivalence and the shims Supported from source. Its P3 (the record's wrong "before" state for the released-installer residual) is fixed above.
- Codex via clink (OpenAI, provider assumed from PAL's shipped manifest): REQUEST_CHANGES. It read the criteria, the diff and the sources; receipt was observed in its command log.
  - P2: the released-installer residual. The author decided to keep the code, recorded above. Codex's argument and the alternative it proposed are preserved there.
  - P3: the TOML-date fidelity of the fake Codex. Not changed: `tomllib` returns `date`/`time` objects for TOML datetime literals, which the fake's `json.dumps` reply can't serialize, but no test passes a datetime flag and kk's emitter never produces one. The `code-reviewer` listed the same point as hypothetical. *If a test ever needs it:* serialize the reply with `default=str`.
  - P3: the TOML file count in this record (10 → 7). Fixed.
- The authoring provider, Anthropic, was excluded from the clink roster; `agy` was missing and `gemini` is retired.
- **Observation (pre-existing, optional, unassigned):** the fake Claude still runs on the host `python3` in `test_codex_activation.py` (`claude_only`, the test at line ~293) and in `test_claude_launch.py`'s relative `bin` test. It parses on 3.6, so this works anywhere a `/usr/bin/python3` exists. *Next action if needed:* link to the `vendor-bin/claude` shim. *Verify:* those tests on a host without `/usr/bin/python3`.

## Task 6: Typing pass for kk
- **Status:** done
- **Depends on:** Task 3
- **Size:** S
- **Can run in parallel with:** Task 4, Task 5, Task 8
- **Docs:** [implementation.md#task-6-typing-pass-for-kk](./implementation.md#task-6-typing-pass-for-kk)

### Subtasks
- [x] 6.1 Run `pyupgrade --py311-plus` (or ruff `UP`, target py311) from a scratch environment over `kk/lib/*.py` except `run.py`, and `test/kk/*.py`; never the guard
- [x] 6.2 Review the diff for non-mechanical changes; remove now-unused `typing` imports; keep `from __future__ import annotations` → verify: `make typecheck`, `bash test/test-kk.sh`

### Execution context

**2026-12-01, observed. Base:** `2e9061da` (branch `python-311-floor`, clean tree).

- **Tool:** ruff 0.15.15, the existing local binary (`~/.local/share/nvim/mason/bin/ruff`), run with `--isolated --target-version py311`. It is not a project dependency, and the repo has no ruff configuration. An attempt to fetch ruff through `uvx` was denied by the session's permission policy, so the local binary was used instead.
- **Scope:** 29 files: `kk/lib/*.py` except `run.py`, and `test/kk/*.py`. The guard is not touched.
- **Baseline:** `F401` (unused imports) is clean, so any unused import after the rewrite was orphaned by it. `test/kk/*.py` has no `typing` imports. No `TypeVar`-bound self pattern exists, so nothing converts to `Self`.
- **Decision (author, within the task; the user may override): typing rules only.** All `UP` rules at py311 report 349 sites. 140 of them are not typing: `UP032` (134 `.format` → f-string), `UP017` (5 `timezone.utc` → `datetime.UTC`) and `UP031` (1 `%` format). Design §4 describes this pass as converting "to builtin generics, `X | Y` and `Self`", and the task is a typing pass. So it applies `UP006`, `UP007`, `UP035`, `UP045` and `UP037`, then `F401` to drop orphaned imports. The other rules would rewrite string formatting in nearly every module, which is outside this task.
- **Runtime aliases (not annotations), checked:** `payload.JSONObject`, `state.Checkpoint`, `codex_launch.Protected`, `codex_profile.Leaf` and `codex_profile.Plan` are evaluated at import. After the rewrite, `Protected` and `Plan` contain `X | None`, which needs 3.10 at runtime. Both modules only run under kk's 3.11 interpreter. `payload.py`, which a released installer may import under an older `python3` (Task 5 residual), keeps `JSONObject = dict[str, Any]`, which is valid on 3.9. `cli.py` must still compile at 3.9 (Task 4); annotation-only `X | Y` does.
- **Result:** 16 `kk/lib` modules changed. 175 typing rewrites, plus 51 orphaned `typing` names removed by `F401`. Afterwards, no typing-rule or `F401` findings remain. `test/kk/*.py` is unchanged, because only non-typing rules applied there. `from __future__ import annotations` is kept everywhere.

**Verification (author-run, 2026-12-01; macOS 27.2.1 arm64; test interpreter Homebrew 3.15.2):**
- `make typecheck`: both pyright configurations report 0 errors (capy run `bb0e12a3`).
- `KK_TEST_OLD_PYTHON=/usr/bin/python3 bash test/test-kk.sh`: 140 tests, OK, none skipped. Both transition tests (v0.27.0, v0.26.1) ran under the Command Line Tools 3.9.6, so the rewritten `cli.py` was imported by released kk under 3.9 (capy run `a67fa42d`).
- Under `/usr/bin/python3` 3.9.6, `runpy` of `kk/lib/payload.py` imports, giving `JSONObject = dict[str, typing.Any]`, and `cli.py` compiles.
- Not run: CI, Linux.

**Review outcome (`/kk:review-code` isolated, one round, 2026-12-01):**
- **Backend:** clink. PAL has no API providers. Claude (Anthropic, the authoring provider) was excluded from the clink roster. `gemini` is retired and `agy` is missing.
- **`code-reviewer` (Claude):** APPROVE for the code, with two P3s.
- **Codex via clink:** COMMENT, with one P3. Its provider, OpenAI, is assumed from PAL's shipped manifest. Its command log shows reads of the criteria and source, and an AST comparison of the candidate against HEAD blobs.
- **Corroborated P3, fixed in this record (both reviewers):** a released installer below 3.9 now fails earlier.
  - Under 3.7 or 3.8, the released v0.27 or older `install.sh` `intact()` path (Task 5 residual) now fails while importing `payload.py`: `JSONObject = dict[str, Any]` raises `TypeError`, because builtin generics need 3.9 (PEP 585). Before this change, the import succeeded and `fingerprint` raised `AttributeError`.
  - Neither exception is caught (released `install.sh:57`, `:174`). The outcome is the same: a traceback with nothing activated, and the same recovery, rerunning the current `install.sh`.
  - 3.9 and 3.10 still reach Task 5's `AttributeError`. 3.6 already failed at `from __future__ import annotations`.
  - Source reasoning only; no 3.7 or 3.8 interpreter is on this host.
  - *Next action (Task 9, unassigned):* ADR 0017's transition residual for the released installer names both failure points. *Verify:* ADR review.
- **P3, not changed (`code-reviewer`, optional):** in 12 modules, the new `from collections.abc import …` lines sit where the `typing` import was, not in sorted position. No linter enforces import order here, and design §4 asks for tool output without hand-written refactoring, so the lines stay as ruff placed them.
- **Both reviewers on the rule-set decision:** neither objects to the typing-only rule set. Both note it narrows implementation.md step 1's literal `--select UP`, so it stays marked as user-overridable above.
- **Not re-reviewed:** this record entry. It applies the wording both reviewers proposed, and no code changed after the review.

## Task 7: TypedDict state records
- **Status:** done
- **Depends on:** Task 6
- **Size:** M
- **Can run in parallel with:** Task 4, Task 8
- **Docs:** [implementation.md#task-7-typeddict-state-records](./implementation.md#task-7-typeddict-state-records)

### Subtasks
- [x] 7.1 Derive the record's key set from all read/write sites; define `StateRecord`, `Candidate` and `ReleaseRecord` in `kk/lib/state.py` with `NotRequired` for optional keys
- [x] 7.2 `state.load` returns `StateRecord` via `cast` after the existing format check; no new validation
- [x] 7.3 Switch record-typed signatures in `cli.py` and the `codex_*`, `migrate`, `notice`, `mixed`, `claude_launch` modules; record any inconsistency pyright exposes; fix only local, behavior-preserving ones → verify: `make typecheck`, `bash test/test-kk.sh` (including rollback compatibility in `test_lifecycle.py`)

### Execution context

**2026-12-01, observed. Base:** `b514c3ca` (branch `python-311-floor`, clean tree).

**Key set (7.1).** Derived from every read and write of the record in `kk/lib`, plus the two shell readers (`kk/bin/kk`'s `jq` selection and the `install.sh` bootstrap).
- `StateRecord`:
  - required: `format_version`, `active`, `rollback_target`, `candidate`, `releases`, `installed_paths`;
  - optional: the six keys the plan names, plus four found in the code: `codex_plugin_pending`, `codex_marketplaces`, `codex_write_pending` and `codex_rules_announced`.
- `Candidate`:
  - required: `version` and `phase`. All three places that create a candidate write both;
  - optional: `operation`, `step`, `source`, `digest`, `digest_format`, `reader_sha256`, `codex_guard_staged`, `codex_inputs`, `confirmed_guard_change`, `restore_absent_codex`, `abandoned`. A rollback candidate has only `operation`, `phase` and `version`.
- `ReleaseRecord`: every key is optional (`tools`, `superseded_at`, `source`, `digest`, `digest_format`, `codex_snapshot`, `codex_rollback_eligible`). `promote`, `publish`, `remember_candidate` and `remember_placed` all create an entry as `{}`, and the last two can leave it without `tools`.
- `reader_sha256` is written by `cli.prepare` and read only by the `install.sh` bootstrap. No key is written and never read, and no key is read with two different types.

**Decision (author, within the plan's "opaque values stay `JSONObject`" rule; the user may override): nested values keep their dynamic type.** That covers sources, the Codex snapshot (`codex_snapshot`, `codex_inputs` and the fourth element of `codex_profile.Plan`), plugin receipts and `codex_claim`. The code uses `{}` to mean "absent" for them (`codex_plugins.receipt` returns `{}`; `existing.get("codex_snapshot") or {}`), so a `TypedDict` with required keys would need rewrites well beyond signatures. `pending_entry_sha256` is `Any`, because `complete_publication` validates it with `isinstance` and pyright would call that check unnecessary on a `str`.

**`payload.py` is unchanged at runtime.** `verify_saved` takes `Candidate | ReleaseRecord`, imported under `TYPE_CHECKING`. A released installer can still import the module under an older `python3` exactly as before (Task 5 and Task 6 residuals).

**Pyright fallout (7.3): 81 findings** after the signatures changed, 0 at the end. By cause:
- **`record["candidate"] or {}` (10 sites).** `{}` is not a `Candidate`. Each site now reads `candidate = record["candidate"]` and tests `candidate and candidate.get(…)`. `codex_launch` keeps its `record.get("candidate")`; it is the only reader that tolerates a journal without the key.
- **A candidate or active release that pyright sees as possibly `None` (37 findings, 12 functions).** Ten functions get one `assert … is not None  # reason`, the idiom `kk/lib` already uses. Before, a `None` there raised `TypeError` or `AttributeError`, which `main` does not catch, so the outcome is a traceback either way. Two functions needed no assert:
  - `notice.on_launch` returns when nothing is active. Before, the `KeyError` from the lookup was caught by its own handler, which also returned.
  - `cli.rollback_locked` keeps the short-circuit: the active release's snapshot is read only when the candidate has no `codex_inputs`.
- **Optional keys, narrowed without any change in behavior (12 findings).**
  - `payload.verify_saved` and `cli.status` bind the value of `.get` once.
  - `cli.prepare` binds the retained release's source once.
  - `codex_plugins.restore_absent` binds the `codex_plugins` table once.
  - `state.remember_candidate` copies its three keys with literal names, because a loop variable can't index a `TypedDict`.
  - `state.promote` collects each qualifying release with its `superseded_at` in a dict. The old `max(…, key=…)` re-read the key by subscript and compared `str | None`.
- **Optional keys that are always present by an invariant pyright can't see (20 findings, 13 functions).** See the accepted decision below.
- **Two one-offs.** The rollback candidate built in `cli.rollback_locked` is annotated `Candidate`, and `pending_entry_sha256` is `Any` (see the decision above).

**Accepted decision (user, 2026-12-01): assert the invariant.** The 20 findings were unguarded subscripts: `tools` on the active release (11), `codex_snapshot` (3), `codex_paths` (2), a candidate's `source` (2), and `pending_entry` with `pending_entry_sha256` (2). The user chose "Assert the invariant" over "Per-line pyright ignores" and "Switch the rule off in kk/lib".
- Each function asserts `"key" in record  # reason` where its first subscript was. After the review fixes below there are 14 asserts in 12 functions: `cli.status` has one per branch, `cli.complete_publication` has one per key, and `codex_launch.require_applied_home` refuses instead. The question put to the user said 11 functions; the 20 findings sit in 13 functions, and the sites are the same.
- **This deviates from step 3's "behavior-preserving only".** On a journal that lacks one of these keys, the subscript used to raise `KeyError`, which `main` prints as `kk: 'tools'` with exit 1. It now ends in an `AssertionError` traceback, also with exit 1. Nothing more is written in either case. Journals written by kk are unaffected: `pending_entry` and its digest were introduced together (`eebe38be`), and v0.26.1 and v0.27.0 write `source` on every candidate except a rollback.

**Inconsistencies pyright exposed (step 3), none of them a defect:**
- `tools` is subscripted on the active release at 11 sites and read with `.get("tools", {})` at 5 others (the rollback target, `promote`, the Codex launch). Both are right: only a promoted release can be active, and a release that was only placed has no `tools`. The asserts now state it.
- `active` and `candidate` are `None` before the first install and between activations, and the functions that run during an activation assume otherwise. The asserts state that too.

**Review fixes (2026-12-01, isolated review; one accepted exception):**
- **`cli.complete_publication` (Codex P3, fixed).** The first version asserted both keys at the top, which hid the existing "journaled dispatcher does not belong to the active release" error on a journal with the wrong owner and no digest. The digest assert now sits after that check, so failures come in the old order.
- **`codex_launch.require_applied_home` (Codex P3, fixed).** `live.run` reports a failed launcher by its last `kk:` stderr line (`live.py`), and `kk status --live` and `kk migrate` print that. An `AssertionError` traceback there was reported as "check codex authentication and guard settings". The function now raises `ValueError("kk's saved Codex settings are missing; run kk apply")`, and `session_flags` keeps its assert behind it. Before this task the same journal printed `kk: 'codex_snapshot'`.
  - **Accepted exception (user, 2026-12-01):** the user chose "Keep the refusal" over "Revert to the assert". It is the one site of the 20 that does not assert.
  - The message is a fixed single line (Codex P3, round 2). The first fix reused `activation_hint`, which spans lines when a local checkout path contains a newline. `kk apply` is the remedy: it rebuilds the saved settings from the current overrides.
  - `test_codex.py`'s launch test deletes `codex_snapshot` from the active release and requires that line last on stderr. With the assert put back temporarily the test fails (`'AssertionError' != 'kk: …'`); the file was restored byte for byte.

**Verification (author-run, 2026-12-01; macOS 27.2.1 arm64; test interpreter Homebrew 3.15.2):**
- `make typecheck` on the final revision: both pyright configurations report 0 errors (capy run `2830e179`).
- `KK_TEST_OLD_PYTHON=/usr/bin/python3 bash test/test-kk.sh`: 140 tests, OK, none skipped, twice:
  - on the first reviewed revision (capy run `805c4a9a`);
  - after both review fixes, while the refusal still used `activation_hint` (capy run `2f39de35`).

  Both runs include `test_lifecycle.py` and both transition tests (v0.27.0, v0.26.1) under the Command Line Tools 3.9.6, so released kk imported the changed `cli.py`, activated through it and read the journal it wrote on rollback.
- After the refusal's text changed, only the affected tests were rerun: the `CodexFiles` class, the `test_live_*` tests and `test_migrate`, 32 tests, OK (capy run `2830e179`). No other test matches the old or the new text.
- One-off differential, not committed: `state.promote`, `state.rollback_version` and `state.remember_candidate` from `b514c3ca` and from the candidate gave identical results, records and exceptions on 20,000 random journals (releases with and without `tools` and `superseded_at`, candidates with and without the optional keys, clock fixed).
- Under `/usr/bin/python3` 3.9.6, `runpy` of `kk/lib/payload.py` imports and `cli.py` parses.
- Not run: CI, Linux, an interpreter at exactly 3.11, and any test of the asserts' failure paths (none exists).

**Review outcome (`/kk:review-code` isolated, two rounds, 2026-12-01):**
- **Backend:** clink. PAL has no API providers. Claude (Anthropic, the authoring provider) was excluded from the clink roster. `agy` is missing and `gemini` is retired.
- **`code-reviewer` (Claude):** round 1 APPROVE for the code with no findings, after a resume: its first attempt stopped on a network error before reporting. Round 2 found both fixes correct and gave COMMENT only until the full suite passed on that revision, which it then did. Its one P3 was that this record did not yet describe the fixes or the exception; this entry and the user's answer resolve it.
- **Codex via clink:** COMMENT in both rounds; its provider, OpenAI, is assumed from PAL's shipped manifest. Its command log shows reads of all eight criteria files, the context record, the patch and the snapshots. Round 1 raised the two P3s fixed above. Round 2 confirmed both and raised the single-line P3, also fixed.
- No finding was raised by both reviewers. In round 2 the `code-reviewer` checked the `live.run` chain itself and agreed with the second fix.
- **Not re-reviewed:** the refusal's final text and the matching test assertion, which changed after round 2 as Codex proposed. Neither reviewer saw that last revision.

**Deferred:**
- **(Owner: Task 9, unassigned) ADR 0017 and the typing note.** ADR 0016's consequences say that parsed JSON stays `Any` until existing validation narrows it. `state.json` is now narrowed by a `cast` with no validation, as design §4 asks. *Next action:* ADR 0017 says so in one sentence. *Verify:* ADR review.
- **(Owner: Task 10) An interpreter at exactly 3.11.** `state.py` now imports `NotRequired` and `TypedDict` at runtime; the suite ran under 3.15.2 only. *Next action:* the 3.11 leg of the CI matrix. *Verify:* `test-kk.sh` green on that leg.
- **(Optional, unassigned) Multi-line launcher refusals (inherited).** Three older `kk codex` refusals in `codex_launch.launch_checked` and `require_applied_home` append `activation_hint`, which spans lines when a local checkout path contains a newline. `live.run` then loses the reason, as in the round-2 finding. This predates the task. *Next action if wanted:* have `live.run` take the last line that starts with `kk: `, or keep the hint on one line. *Verify:* a `test_status.py` case with a multi-line refusal.
- **(Optional, unassigned) No end-to-end `kk status --live` test uses a journal without `codex_snapshot`.** The refusal is tested on the interactive path; the batch path calls the same function first. *Next action if wanted:* a `test_status.py` case. *Verify:* it reports the refusal's text.

## Task 8: Guard regex timing
- **Status:** done
- **Depends on:** Task 1
- **Size:** M
- **Can run in parallel with:** Task 2, Task 3, Task 4, Task 5, Task 6, Task 7
- **Docs:** [implementation.md#task-8-guard-regex-timing](./implementation.md#task-8-guard-regex-timing)

### Subtasks
- [x] 8.1 In `test/guard/test_guard.py`, add timed growth probes at two or more input sizes for `CODE_STRING`, `ARGV_GAP`, `ARGV_END`, `LINE_END`, `CLOSER`, `ARGUMENT_END`, `COMMAND_LITERAL` and `PROSE`, using each pattern's real call site
- [x] 8.2 Only for superlinear patterns: rewrite in `guard.py` with lookahead+backreference atomic emulation (unique names) or restructuring; check consumers for numbered-group, `findall` and `lastindex` shifts
- [x] 8.3 Record per pattern: sizes, ratio, changed or not → verify: `bash test/test-guard.sh`, `bash test/test-hooks.sh`, pyright clean in the guard's 3.9 environment
- [x] 8.4 If `guard.py` changed: `make generate-guard` → verify: `make check-guard`

### Execution context

**2026-12-01, observed. Base:** `b480d3f2` (branch `python-311-floor`, clean tree). Host: Apple M4 Pro, macOS 27.2.1; Homebrew Python 3.15.2 unless a line says otherwise.

**Finding: one class of input is quadratic, and it is not backtracking.** The three literal scanners (`CODE_STRING`, `COMMAND_LITERAL`, `PROSE`) ran through `finditer` in `check_inline_code` and `split_prose`. On a string that never closes and holds escaped quotes (`'\'\'\'…`, `"\"\"…`, or `` `\`\`… ``), `finditer` tries each escaped quote as a new opening quote, and each try reads to the end of the line again. Measured with the raw patterns at `b480d3f2`:

| Scan | 4 KB | 16 KB | 64 KB |
| --- | --- | --- | --- |
| `CODE_STRING.finditer`, `'` then `\'` repeated | 51 ms | 822 ms | 13.4 s |
| `COMMAND_LITERAL.finditer`, `` ` `` then `` \` `` repeated | 47 ms | 730 ms | 11.6 s |
| `PROSE.finditer`, either chain | 55 ms | 865 ms | 14.1 s |

- **End to end** (`guard.py` as a process, a Bash heredoc whose Python holds one such string): 0.19 s at 4 KB, 2.64 s at 16 KB, 10.58 s at 32 KB. The three scans add up, so about 38 KB reaches the 15-second hook timeout.
- **Consequence.** Claude registers the hook with `onFailure: "block"` (`klaude-plugin/hooks/hooks.json`), so the call stalls and is then refused; it is not let through. What Codex does with a hook that slow was not checked.
- **The same cost needs no malice.** `CODE_STRING` runs on the raw code, so a long line of escaped quotes outside any string it knows (a comment, a JavaScript template literal) behaves the same way.
- **An atomic group cannot fix it.** On 16 KB of the single-quote chain, the plain body took 0.44 s, a native possessive body 0.31 s and the lookahead-and-backreference form of design §4 0.47 s; all three still grow sixteenfold for four times the input. The cost is the restart, not backtracking inside one match.
- **All other shapes are linear:** every shape tried for the five gap and terminator patterns (`ARGV_GAP`, `ARGV_END`, `LINE_END`, `CLOSER`, `ARGUMENT_END`), `CODE_STRING.fullmatch`, and the three scanners on strings left open on each line, open triple-quoted strings, comment banners, comment lines and prefix letters.

**Fix (8.2, the "restructuring" branch; no pattern changed).** `guard.literal_matches(pattern, code)` yields what `pattern.finditer(code)` yields and replaces it at the three call sites. It walks the places where a literal or comment can start and asks the unchanged pattern to match there.
- When a plain string fails to close, that quote character is skipped up to the end of its line, read with the same escapes.
- When a backtick string fails to close, backticks are skipped for the rest of the code, because that string may span lines.
- This is exact, not a heuristic. A try from a later quote of the same kind reads the same escapes as the first try, so it fails too. A string of another kind, or a triple-quoted one, can still start inside the stretch and is still tried.
- Because the eight patterns are unchanged, no numbered group, `findall` or `lastindex` moves for any consumer (the check 8.2 asks for).
- The new code is plain 3.9 Python, as design §3 Rule 2 requires.

**Tests (8.1), in `test/guard/test_guard.py`:**
- `test_literal_patterns_grow_linearly`: 35 cases over the eight patterns. Each calls the pattern the way the engine does: `literal_matches`, `CODE_STRING.fullmatch`, `ARGV_GAP.fullmatch(code, start, end)`, or `.match(code, pos)` after a literal. A case first doubles its input until one run takes a millisecond, then times eight times that size, taking the best of five runs each. It fails when the time grows 24-fold or more; linear is 8 and quadratic is 64.
- `test_literal_scan_finds_what_finditer_finds`: 20,000 random texts over five alphabets of quotes, backslashes, line breaks, comment markers and prefix letters. For each of the three patterns, the spans and groups must equal `finditer`'s.

**Per pattern (8.3), on the final code:**

| Pattern | Call measured | Cases | Sizes (1× … 8×) | Time for 8× the input | Changed |
| --- | --- | --- | --- | --- | --- |
| `CODE_STRING` | `fullmatch` | 3 | 16,000–32,000 … 128,000–256,000 | 8.3–8.4× | no |
| `CODE_STRING` | `literal_matches` | 7 | 1,000–16,000 … 8,000–128,000 | 7.9–8.5× | pattern no; call site yes |
| `COMMAND_LITERAL` | `literal_matches` | 4 | 2,000–8,000 … 16,000–64,000 | 8.2–8.6× | pattern no; call site yes |
| `PROSE` | `literal_matches` | 5 | 2,000–32,000 … 16,000–256,000 | 8.0–8.4× | pattern no; call site yes |
| `ARGV_GAP` | `fullmatch(code, start, end)` | 4 | 8,000–32,000 … 64,000–256,000 | 7.9–8.8× | no |
| `CLOSER` | `match(code, pos)` | 2 | 64,000 … 512,000 | 8.0–8.1× | no |
| `ARGUMENT_END` | `match(code, pos)` | 2 | 128,000–256,000 … 1,024,000–2,048,000 | 8.0× | no |
| `ARGV_END` | `match(code, pos)` | 4 | 16,000–64,000 … 128,000–512,000 | 8.0–9.6× | no |
| `LINE_END` | `match(code, pos)` | 4 | 32,000–64,000 … 256,000–512,000 | 8.0–8.9× | no |

Sizes count repetitions of the case's unit, not bytes. Before the fix, the escaped-quote cases through `finditer` took about 250 to 260 times as long for 16 times the input.

**Verification (author-run, 2026-12-01, on the final bytes):**
- The end-to-end command above now takes 0.04 s at 4, 16 and 32 KB (it took 10.58 s at 32 KB).
- A scratch differential run, not committed: `literal_matches` equals `finditer` on 1,200,000 pattern and text pairs.
- Mutations, each restored byte for byte; each fails one of the two new tests:
  - the scan replaced by plain `finditer` (growth test);
  - one failure ruling out both quote kinds (differential test);
  - a quote ruled out to the end of the code instead of the line (differential test);
  - tries inside the previous match (differential test);
  - a backtick ruled out only to the end of its line (growth test). This one was missed at first: it is equivalent in result and slow only on escaped backticks spread over lines, so a growth case for that shape was added.
- `bash test/test-guard.sh`: 116 tests, OK. The corpus replay is among them and unchanged.
- Under `/usr/bin/python3` 3.9.6, the two new tests, the banner test and the corpus replay pass. The whole file run there fails five `LauncherTests`: they start `run-guard.py`, which refuses 3.9 by design since Task 2.
- `env -u CI bash test/test-hooks.sh`: 282 passed, 0 failed, 2 skipped (the same two as Task 2).
- **Latency.** Five runs of the wrapper probes, one before the review fixes and four after, gave Read p95 43.53, 50.75, 51.49, 44.34 and 44.64 ms (median 44.64) and Bash p95 52.24, 57.56, 54.92, 51.44 and 52.22 ms (median 52.24), with a load average near 5. Task 1's medians were 43.75 and 49.23 ms pinned, at a load average near 2. The Bash corpus has grown from 106 to 115 rows since then, so Task 10 makes the comparison. To isolate this task, the engine process alone was timed against `b480d3f2`, 150 interleaved runs per payload: +0.39 ms for a Read, +0.07 ms for a plain Bash command and +0.25 ms for a Bash heredoc of Python.
- `bash test/test-codex-hooks.sh`: 231 passed. `bash test/test-generate-guard.sh`: passed.
- `make typecheck`: 0 errors on both configurations, the guard's 3.9 one included.
- **8.4:** `make generate-guard` copied `guard.py` to `kodex-guard/`, the two files are identical, and a second run changed nothing. `make check-guard` compares with the last commit, so it only passes once this is committed.
- `KK_TEST_OLD_PYTHON=/usr/bin/python3 bash test/test-kk.sh`: 140 tests, OK, none skipped (capy run `a2f24324`). Both transition tests ran, so released v0.27.0 and v0.26.1 executed this `guard.py` under 3.9.6 in their upgrade self-test. This run predates the review fixes below, which change comments, a docstring and how one pattern's text is assembled; the guard, wrapper, Codex-hook and generator suites, pyright and the five mutations were rerun after them.
- Not run: CI, Linux, Codex's behavior on a slow hook.

**Review fixes (2026-12-01, isolated review; no requirement change):**
- **Docstring (Codex P3).** `literal_matches` returns matches with the same spans and groups as `finditer`'s, but `Match.pos` is the try's start, not 0. No consumer reads `pos`. The docstring now promises spans and groups, which is what the differential test compares.
- **One source for the prefix (`code-reviewer` P3).** `OPENER` repeated `CODE_STRING`'s prefix rule, and nothing said the two belong together. A new opener added to one pattern only would silently never be tried. `STRING_PREFIX` now builds both, and a comment at the patterns says to change `OPENER` and `LINE_REST` with them. The text and flags of all eight patterns are identical to `b480d3f2`'s, checked by loading both modules.

**Review outcome (`/kk:review-code` isolated, one round, 2026-12-01):**
- **Backend:** clink. PAL has no API providers. Claude (Anthropic, the authoring provider) was excluded from the clink roster. `agy` is missing and `gemini` is retired.
- **`code-reviewer` (Claude):** APPROVE for the code, with two P3s. It derived the equivalence and the linear bound from the source and found no counterexample. One P3 is fixed above; the other is the inherited item under Deferred.
- **Codex via clink:** COMMENT, with one P3, fixed above. Its provider, OpenAI, is assumed from PAL's shipped manifest. Its command log shows reads of all eight criteria files, the context record, the patch, both base copies and the scratch scripts. It reached the same equivalence argument on its own.
- No finding was raised by both. Both name the commit and `make check-guard` as the open step for 8.4.
- **Not re-reviewed:** the two review fixes. Each applies what the reviewer who raised it proposed.

**Deferred:**
- **(Closed 2026-12-01 by subtask 9.5; see Task 9's Execution context) `check_inline_code` has a second quadratic path, outside the eight patterns.** Source: `code-reviewer` P3, inherited; confirmed by measurement. Each `WRITE_CALL` match calls `call_arguments`, a character loop that runs to the end of the code when no closing parenthesis follows. On a Bash heredoc of `open(` repeated, `guard.py` took 0.11 s at 4 KB, 0.35 s at 8 KB, 1.30 s at 16 KB and 5.10 s at 32 KB, the same at `b480d3f2` and after this task. About 55 KB would reach the 15-second timeout. It fails closed on Claude, like the finding above. *Reason deferred:* Task 8 covers the eight named patterns, and this is a loop, not one of them. *Next action:* find each call's end in one bracket-matching pass, or stop `call_arguments` at the end of the statement; add a growth case through `check_inline_code`. *Verify:* that case, and the corpus replay.
- **(Owner: Task 9, unassigned) Design §4 names only the atomic rewrite.** It says a superlinear pattern is rewritten in the lookahead-and-backreference form. This task found that form useless for the one superlinear case and changed the call site instead, which subtask 8.2 allows. *Next action:* ADR 0017 or a dated note in design §4 says so in a sentence, and the testing guide mentions the two new tests. *Verify:* `/kk:review-spec` in Task 10.
- **(Closed 2026-12-01) `make check-guard`.** It compares with the last commit, so it was run after this task was committed as `6b4870d9`: exit 0, no tracked or untracked differences (capy run `4fd8127e`). Task 10 runs it again with the other gates.
- **(Owner: Task 10) The timing test on CI.** It has run only on this Mac. The bound leaves a factor of three, and each time is the best of five. *Next action:* watch `test_literal_patterns_grow_linearly` on both CI legs. *Verify:* green there; if it flakes, raise the repeat count before loosening the bound.
- **(Unassigned) Codex and a slow hook.** Whether Codex blocks or allows a call when its guard hook exceeds the time limit was not checked. *Next action:* check Codex's hook documentation or try a deliberately slow hook. *Verify:* the result is noted in the configuration guide's hook section.

## Task 9: Documentation and ADR 0017
- **Status:** done
- **Depends on:** Task 2, Task 3, Task 4
- **Size:** M
- **Can run in parallel with:** Task 5, Task 6, Task 7, Task 8
- **Docs:** [implementation.md#task-9-documentation-and-adr-0017](./implementation.md#task-9-documentation-and-adr-0017), [design.md#5-documentation-and-decision-record](./design.md#5-documentation-and-decision-record)

### Subtasks
- [x] 9.1 Write `docs/adr/0017-python-311-floor.md` (floor, versioned discovery, separate Python on macOS / RHEL family / 22.04, transition rules including the 3.9-runnable guard and when it may be retired, why tomllib does not replace `config/read`, one Codex review, reopening condition)
- [x] 9.2 ADR 0016 status line and `docs/contributing/adrs.md` row: floor superseded by 0017
- [x] 9.3 Prerequisite pages: `docs/getting-started/install.md`, `plugin-only.md`, `README.md`, `docs/user-guide/configuration.md` (including the wrapper's candidate order), `docs/providers/claude-code.md`, `klaude-plugin/README.md`
- [x] 9.4 `docs/contributing/testing.md`: `KK_TEST_OLD_PYTHON` and the transition test (and its CI job), Task 1 baseline numbers, the guard floor paragraph (the 3.11/3.x matrix, the `python3.18` link, the two pyright configs and the `python3.19` stand-in rule were documented 2026-11-30 after Task 3); `test/guard/test_guard.py` module docstring → verify: `make docs-build`, `bash test/test-plugin-structure.sh`
- [x] 9.5 (added 2026-12-01, user decision) Fix Task 8's deferred quadratic path in `check_inline_code` (`call_arguments` on write calls that never close) in this release, so that it stays inside the one Codex guard review; add a growth test; `make generate-guard` → verify: `bash test/test-guard.sh` including the corpus replay, `make typecheck`, `bash test/test-hooks.sh`, `bash test/test-codex-hooks.sh`

### Execution context

**2026-12-01, observed. Base:** `6b4870d9` (branch `python-311-floor`). Candidate: the working tree.

**Scope.** The ten files of implementation.md Task 9, plus three that earlier tasks' deferred items add:
- `test/guard/test_guard.py`: the module docstring only (subtask 9.4).
- `scripts/generate-guard.sh`: Task 2 deferred the rendering of the generated "Protected configuration" list to this task. That list is generated, so `configuration.md` can only change there through the generator.
- `test/test-generate-guard.sh`: one new test case for that rendering.

No file under `klaude-plugin/scripts/guard/` or `kodex-guard/` changed, so this task adds nothing to the Codex guard review.

**Observed: ADR 0016's 3.9 floor was never released.** `git tag --contains ea143442` (the ADR 0016 commit) prints nothing, and the newest tag is v0.27.0. The release that ships ADR 0017 is therefore the first one to enforce any floor, and it carries ADR 0016's guard annotations too. ADR 0017 says so in Context and in Consequences.

**Observed: `testing.md` still described a `tomli` fallback.** Task 5 removed it from `test-codex-structure.sh`. The opening paragraph now names the three suites that refuse an interpreter older than 3.11 and the two variables that select another one.

**Observed with the working-tree guard, scratch `HOME` without kk state (the plugin-only condition):** `cp mytool ~/.local/bin/`, `cp mytool /opt/homebrew/bin/` and `install -m 755 mytool /usr/local/bin/` are denied (`selfmod`); `cp mytool ~/.local/bin/mytool` and `cp mytool /usr/bin/` are allowed; `ln -sf` and `ln -f` with a protected interpreter as an operand are denied; `ln -s` is allowed. The generated note in the configuration guide describes exactly these.

**Decisions (author, within the plan; the user may override):**
- **Generated list: both options of Task 2's deferred item.** The 30 interpreter entries are grouped into one line per directory, and an absolute entry is shown as `/x`, not in rule syntax as `//x`. The engine accepts both spellings in a `selfmod` entry (`guard.py`, the `startswith("//")` branch and `resolve`), so the displayed form is still valid in a project config. The grouping is derived from `guard-rules.json`; nothing about 3.11 to 3.19 is written into the generator.
- **ADR 0017 status is "Accepted, 2026-12-01"**, the day it was written. ADR 0015 and 0016 were dated the same way.
- **The reopening condition is the author's wording.** Design §5 asks for "an updated reopening condition" without giving one. ADR 0017 says: revisit when 3.11 leaves upstream security support (October 2027) or when kk or the guard needs a newer runtime, and repeat the transition analysis then. ADR 0016's condition for leaving Python is kept.
- **Task 8's note went into ADR 0017, not design §4.** Task 8 allowed either. design.md is unchanged by this task.
- **The ADR links the design record at `docs/feat/done/python-311-floor/`**, as ADR 0015 does for its feature. The link resolves once subtask 10.8 has moved the directory and the branch is merged.
- **The prerequisite sentence names no command except on the install page**, which gives `uv python install 3.12` (verified in design §Problem). Homebrew and distribution packages are named without a command.

**Where each inherited item landed:**

| From | Item | Where |
| --- | --- | --- |
| Task 2 | `selfmod` false positives (directory destination, `ln -f`) | configuration guide, generated note; ADR Consequences |
| Task 2 | Trust in `PATH` directories; pre-release interpreters; the interpreter's prefix; writers the guard doesn't parse; `PATH` entries with a literal `~` | ADR Consequences, "What the search trusts" |
| Task 2 | Generated list: `//x`, 30 lines, the note | `scripts/generate-guard.sh` |
| Task 3 | pyright cannot see 3.10-only library calls in the guard | ADR Consequences, Rule 2; already in the testing guide |
| Task 3 | Pass 1 is never probed by kk | ADR Consequences |
| Task 3, Task 5 | Plain-`python3` consumers | testing guide, Machine delivery tests |
| Task 3, Task 4 | Rollback without a 3.11+ interpreter | ADR Consequences |
| Task 4 | v0.27.0's real compatibility range; the `python3`-first workaround; the `~/.local/bin` workaround | ADR Context and Consequences |
| Task 4 | Retirement set | ADR Consequences, Rule 2 |
| Task 5, Task 6 | Released installer retry, both failure points, the recovery | ADR Consequences |
| Task 7 | `state.json` is narrowed by a cast | ADR Consequences, Typing |
| Task 8 | The call site changed, not a pattern; the two new tests | ADR Consequences; testing guide |

**Verification (author-run, 2026-12-01; macOS 27.2.1 arm64; `python3` = Homebrew 3.15.2):**
- `bash test/test-generate-guard.sh`: 6 cases, 22 assertions passed, 0 failed (capy run `4511e904`). The new case counts the interpreter names in the rendered list against the declaration and rejects `//` in the protected list. Mutation: with the `//` rewrite removed from the generator, that case fails (21 passed, 1 failed; capy run `11d91915`); restored, and the regenerated `configuration.md` is byte-identical to the reviewed render.
- A second `make generate-guard` changes nothing, and `kodex-guard/` and `kk/baseline/` are untouched. `make check-guard` compares with the last commit, so it passes only once this task is committed.
- `shellcheck scripts/generate-guard.sh test/test-generate-guard.sh`: only the existing SC1091 note.
- `bash test/test-guard.sh`: 116 tests, OK (the docstring edit; capy run `82cc15af`).
- `bash test/test-plugin-structure.sh`: 47 cases, 266 assertions passed, 0 failed (same run).
- `make docs-build`, through `uv run --no-project --with-requirements requirements.txt` because mkdocs is not installed on this host: exit 0 under `--strict` (capy run `4511e904`). The three anchors the new links use exist in the built pages (`protected-configuration`, `permission-guard-verification`, `machine-delivery-tests`).
- `grep -rnE "3\.(8|9|10)\b"` over the published pages, `README.md` and `klaude-plugin/README.md`: every remaining hit is history, Rule 2 or a distribution fact, in ADR 0016, ADR 0017, `adrs.md` and the testing guide.
- Not run: CI. Nothing here executes on another platform.

**Accepted decision (user, 2026-12-01): fix Task 8's deferred quadratic path now (subtask 9.5).** The author re-measured it on `6b4870d9` (a Bash heredoc of repeated `open(`: 0.11 s at 4 KiB, 0.34 s at 8 KiB, 1.27 s at 16 KiB) and pointed out that a later fix would cost Codex adopters a second guard review. The user answered "Yes, fix it together with any current reviews' findings".

**9.5, what changed in `guard.py`.** `check_inline_code` called `call_arguments` for every `WRITE_CALL` match, and `call_arguments` reads to the call's closing bracket, or to the end of the code when there is none.
- **The bracket-matching pass Task 8 suggested is not behavior-preserving, so it was not built.** `call_arguments` starts each call with no quote open, wherever the call sits. A single pass from the top of the code carries its quote state along, so it reads a call that starts inside a string or after an apostrophe in a comment differently. In the guard that can change an allow or a deny. An exact shared scan is possible (at most four quote states are live at one position), but the argument strings it must still hand back are quadratic in the nested case, so it would not bound the work either.
- **Decision (author, following the engine's existing `shell nesting exceeds the inspection limit`; the user may override): a reading limit that refuses.** `check_inline_code` allows `ARGUMENT_SCAN_ALLOWANCE` (262,144 characters) plus `ARGUMENT_SCAN_PASSES` (16) times the code's length of argument reading. Past that it raises `UnknownWrite`, a `failure` denial that `check_literal_command`'s lenient retry does not excuse. `call_arguments` now also returns where it stopped; its splitting is unchanged, so every decision for code within the allowance is the same as before.
- **What the limit means in practice.** Code that closes its calls spends about its own length. A script shorter than 1,300 characters cannot reach the limit at all: the shortest all-unclosed input that does is `rm(` repeated 435 times (computed 2026-12-01 from the engine's own pattern and scan). The 16 KiB case above is now refused in 0.06 s as a process, most of it interpreter start. The new behavior is a refusal where the engine used to allow after a long wait: the 4 to 16 KiB cases above were allowed before and are denied now.
- **Evidence limit, closed in round 2.** At first no real code was measured against the allowance; the measurement is under "Review round 2" below.

**Review round 1 (`/kk:review-code` isolated, 2026-12-01) and its fixes.** Backend: clink; PAL has no API providers. Roster: `codex` (OpenAI, assumed from PAL's shipped manifest). Claude (Anthropic, the authoring provider) was excluded; `agy` is missing and `gemini` is retired. Codex's command log shows reads of the eight criteria files, the context record, the patch and the candidate files.
- **Verdicts:** Codex REQUEST_CHANGES (three P2, three P3); `code-reviewer` (Claude) COMMENT (one P2, six P3). No P0 or P1.
- **Raised by both, fixed:**
  - The Codex guard's prerequisite was missing from `plugin-only.md` (P2, both). The Codex paragraph there, the Codex provider page and the configuration guide's Hooks section now state it. The author had recorded this as optional; both reviewers disagreed, and design §5 names the page.
  - ADR Rule 1 showed only the `staging/` command (Codex P2, `code-reviewer` P3). It now gives both forms and says when each is printed.
  - The new generator test compared a count (P3, both). It now rebuilds every path from the rendered lines and compares them with the declaration.
- **Codex only, fixed:**
  - **P2, released compatibility.** Confirmed against both tags; see the correction in Task 4's Execution context. ADR Context and Consequences now say that released kk needs 3.8, and only the 3.8 case remains.
  - **P2, the self-test.** The released validator runs the candidate's `kk status` first, and a failed guard self-test is a `kk: …` message that contains the traceback, not a bare traceback. ADR Context step 1 and Rule 2 say so.
  - **P3:** pass 1 and 2 go by version first, and the guard's launcher checks every interpreter (ADR, configuration guide); a `//python3.N` entry at the root would have produced an empty directory label (the generator now groups only entries with a directory); `prepare_instructions.py` needs 3.9, so the ADR no longer says "any `python3`"; the guard test's docstring no longer lists parenthesised context managers, which `ast.parse(feature_version=(3, 9))` accepts (checked on 3.15.2).
- **`code-reviewer` only, fixed (all P3):**
  - The ADR's affected hosts now include those ADR 0016 listed for the floor that never shipped.
  - The x86 example has its qualifier back.
  - The testing guide and the ADR no longer say the staged command completes the upgrade in the test; the test interrupts it after `place` and finishes with the `releases/` form.
  - The testing guide names `test-guard.sh` and `test-functional-review-tools.sh` among the suites that need 3.11, and puts the Apple 3.9.6 sentence in the past.
  - The parity test in `test/kk/test_install.py` now requires every searched name to be a protected path in `guard-rules.json` for the three writable directories. This was an untested manual step inherited from Task 2.
  - The four short prerequisite sentences say "Homebrew on macOS".

**Review round 2 (2026-12-01; same backend and roster; the `code-reviewer` was resumed and Codex continued its own conversation).**
- **Verdicts:** `code-reviewer` APPROVE for Task 9's code and documentation, no P0 to P2, three optional P3s. Codex REQUEST_CHANGES: one P2 and two P3s on the reading limit; of its six round-1 findings four resolved and two partly.
- **Both confirmed from source** that `call_arguments` builds the same argument list as before, that decisions within the allowance are unchanged, and that `UnknownWrite` reaches the caller from every entry into `check_inline_code`. Total reading per piece of inline code is at most 262,144 + 17 times its length (`code-reviewer`).
- **Codex P2, the limit can refuse code whose calls all close; fixed in text, threshold kept on evidence.** Calls nested inside one another are each read through the same inner text, so more than sixteen nested around a large literal reach the limit. The denial and the documentation said "unclosed". Now:
  - the denial reads "the write calls in this inline code take more reading than the guard allows";
  - the engine comment, the ADR and the configuration guide describe nested calls and give the fixed allowance (the `code-reviewer` raised the missing allowance figure too, as a P3);
  - **measured (the evidence limit recorded above is closed):** with every file treated as one piece of inline code, none of 10,510 source files is refused: 491 in this repository, 2,036 in the Python 3.15 standard library and 7,983 JavaScript files under an installed `node_modules` tree. The most any file used was 5.9% of its allowance, and that file is `test/guard/test_guard.py`, which is full of adversarial strings; the next highest was 0.5%. No file needed more than 1.07 passes over itself, against the 16 allowed. Thirty flat writes of a 32 KiB literal use 6% (JavaScript) or less; 16 calls nested around a 32 KiB literal use 67%, and 32 are refused. Not measured: real payloads from agent sessions, and R or other languages.
- **Codex P3s, fixed:**
  - `test_the_reading_limit_is_not_excused_as_prose` reaches the limit inside `check_literal_command`, through a command that only appears once an outer string is decoded. The allow test now covers eight nested calls and the exact boundary (`rm(` repeated 434 and 435 times). The testing guide calls the timing test a two-size check.
  - The configuration guide no longer says inspection is bounded; it names the two limits.
  - **`_ansi_escape` (a third quadratic step, found by Codex; fixed here because `guard.py` already changes in this release).** It sliced the rest of the text for every numeric escape: decoding 16, 64 and 256 KiB of `\x41` escapes took 0.003, 0.017 and 0.146 s, about eight times as long for four times the input. It now matches in place with compiled patterns; what it decodes is unchanged. It also serves Bash's `$'...'`. `test_escape_decoding_grows_with_its_input` is its two-size check.
- **Codex's two partly resolved findings, fixed:** ADR Rule 2 says the self-test message carries whatever the engine wrote to its error stream; the generator test filters the same way the generator does and requires one line per directory.
- **`code-reviewer` P3s:**
  - Fixed: the ADR's retried-install bullet names 3.6 (`SyntaxError`) and 3.7 (`TypeError`) again, because that path needs no installed kk; ADR 0016 is credited only with RHEL 8 and Ubuntu 20.04.
  - Recorded as a known limit, not fixed: see "Per-piece allowance" under Deferred.

**Review round 3 (2026-12-01; narrow: the changes since round 2).**
- **Verdicts:** `code-reviewer` APPROVE, no P0 to P2, one optional P3. Codex APPROVE, two non-blocking P3s. Codex's command log again shows reads of the context record, the interdiff and both engine copies; it matched all 18 candidate blob hashes against the supplied patch.
- **Both confirmed from source** that `_ansi_escape` decodes the same text and returns the same index as before, in both callers and at the end of the text, and that it stays within Python 3.9. Both judged that the growth test catches a return to slicing; its limits are that it times only the `\x` path and checks only the decoded length (decoded values are covered by older tests for `\x` and `\u`, not for octal or `\U`).
- **Raised by both (P3), fixed in the ADR:** the 55 KB and 1.3 MB timeout sizes are estimates and are now labelled so.
- **Codex P3, fixed:** the ADR no longer says "ordinary code does not come near it"; it reports the sample and what was not measured. The ADR and the configuration guide say that every textual match of a write call counts, including one in a comment or a string.
- **`code-reviewer` P3, fixed:** "more than sixteen nested" is necessary, not sufficient, so both texts add "about 25 around a 32 KiB literal".
- **Not re-reviewed:** these three wording fixes. Each applies what the reviewer who raised it proposed, and no code changed after round 3. `make docs-build` was rerun after them: exit 0.
- **Both reviewers name one open decision before release:** the per-piece allowance under Deferred.
- No finding met the bar for indexing as a systemic P0 or P1. The convention behind 9.5 (prefer a refusing inspection limit to a shared scan that is not provably decision-preserving; raise `UnknownWrite`) is indexed as `kk:project-conventions:guard-inspection-limits-over-shared-scans`, and the Task 4 correction replaces `kk:arch-decisions:released-kk-has-no-python-floor`.

**Completion (2026-12-01).** Subtasks 9.1 to 9.5 are done and reviewed. Code and documentation are complete for this task. Release readiness is a separate matter and depends on Task 10: CI on both legs with the three timing tests, `make check-guard` after the commit, the latency comparison, the release notes, and the user's decision on the per-piece allowance. Nothing in this task is committed yet.

**Verification on the final revision (author-run, 2026-12-01; macOS 27.2.1 arm64; `python3` = Homebrew 3.15.2). It supersedes the first list above where both name a suite.**
- `bash test/test-guard.sh`: 120 tests, OK, the corpus replay among them (capy run `e2a278d8`). Four are new in this task:
  - `test_write_calls_are_refused_after_a_bounded_reading`: scripts of 1,000 and 8,000 unclosed `open(` calls must be refused as `UnknownWrite`, the larger in at most 24 times the time; a heredoc of them is a `failure` denial; 32 nested calls around a 32 KiB literal are refused.
  - `test_the_reading_limit_is_not_excused_as_prose`: see round 2.
  - `test_ordinary_write_calls_stay_within_the_reading_allowance`: 20,000 closed calls, 200 unclosed ones, `rm(` 434 times and 8 nested calls are allowed; `rm(` 435 times is refused.
  - `test_escape_decoding_grows_with_its_input`: 32,000 and 256,000 `\x41` escapes, the larger in at most 24 times the time.
- Under `/usr/bin/python3` 3.9.6: those four, the literal-scan test and the corpus replay pass (same run).
- `make typecheck`: 0 errors in both configurations, the guard's 3.9 one included (same run).
- `env -u CI bash test/test-hooks.sh`: 282 passed, 0 failed, 2 skipped (the same two as Task 2). Read p95 37.24 ms and Bash p95 43.65 ms over 115 corpus rows; the run before the round-2 changes gave 36.71 and 44.08 ms. Single runs; Task 10.1 makes the comparison with Task 1.
- `bash test/test-codex-hooks.sh`: 231 passed. `bash test/test-generate-guard.sh`: 23 assertions passed. `shellcheck` on the generator and its test: only the existing SC1091 note (same run).
- `make generate-guard` copied `guard.py` to `kodex-guard/`; the two files are identical and a second run changed nothing. `kodex-guard/scripts/guard/guard.py` is the only generated file that changed besides `configuration.md`.
- `KK_TEST_OLD_PYTHON=/usr/bin/python3 bash test/test-kk.sh`: 140 tests, OK, none skipped, on the revision before the round-2 changes (capy run `f3467fd5`). After them, only what they touch was rerun: both transition tests (released v0.27.0 and v0.26.1 run the final `guard.py` under 3.9.6 in their upgrade self-test) and the parity test, OK (capy run `ebd74fed`). The round-2 changes touch no file under `kk/`.
- `bash test/test-plugin-structure.sh`: 266 assertions passed. `make docs-build` (through `uv run`, as above): exit 0 under `--strict`, rerun after the last documentation edit.
- The pathological input of subtask 9.5 as a process: 0.04, 0.05 and 0.06 s at 4, 8 and 16 KiB, exit 2 (it took 0.11, 0.34 and 1.27 s and was allowed).
- Mutations, each restored byte for byte; each fails its test (capy run `ebd74fed`):
  - the allowance never runs out;
  - the refusal raised as a plain `failure` (the retry-path test then sees an allow);
  - the escape decoder slices again;
  - one protected interpreter path removed from `guard-rules.json`;
  - the generator lists every name under one directory;
  - the generator splits one directory over two lines.
- Not run: CI, Linux, an interpreter at exactly 3.11, the latency comparison of subtask 10.1, and `make check-guard`, which passes only once this task is committed.

**Deferred:**
- **(Owner: Task 10.6) Release-note inputs.** Several earlier items name "Task 9's release notes"; subtask 10.6 drafts them. ADR 0017's Consequences is the source. *Next action:* 10.6 covers, beyond the four items of design §5: the `~/.local/bin`-on-`PATH` workaround for uv-only hosts, the `python3`-first workaround for a 3.8 `python3`, the older hosts (RHEL 8 and Ubuntu 20.04, which ADR 0016 listed, and Amazon Linux 2), rollback through the retained release's own dispatcher, "rerun the current `install.sh`" for an interrupted first install, the denied directory-destination copies and `ln -f`, the new refusal of inline code past the reading limit, and that this is the first release to enforce any floor. *Verify:* release-note review against ADR 0017.
- **(Closed 2026-12-03 in Task 10, by the user's decision: the fixed part is now shared by the whole invocation) Per-piece allowance.** Source: `code-reviewer` round 2, P3, inherited. Every `check_inline_code` call gets its own fixed 262,144 characters, and the limit only applies above about 1.3 KB. A command made of very many pieces just under that size (many `python3 -c '…'` segments, or a capy batch) therefore still reads about 200 characters per character of input, as it did before this task. By the reviewer's arithmetic from the timings above, about 1.3 MB of such input reaches the 15-second hook timeout, where 55 KB did; not measured. *Reason deferred:* the fix is one budget shared across a whole `decide` call, which threads state through `check_command`'s recursion and the derived contexts: a wider engine change than 9.5. The measurements above would also support a smaller fixed part. *Next action:* the user decides whether it belongs in this release, since any later `guard.py` change costs a second Codex review; raised with the user on 2026-12-01, and subtask 10.7 asks again if it is still open. *Verify:* a growth case built from many small pieces, and the corpus replay.
- **(Owner: Task 10.1) The after-change latency figures.** The testing guide holds Task 1's baseline and says the matching runs are not recorded yet. *Next action:* 10.1 adds both runs beside the baseline and removes that sentence. *Verify:* the sentence is gone and the table has the two new rows.
- **(Closed 2026-12-03 in Task 10, by the user's decision) The denial text still shows rule syntax.** A `selfmod` denial names the matched entry as written, for example `affects //opt/homebrew/bin/python3`. Changing it means a `guard.py` change. *Reason deferred:* outside this task, which changes no guard bytes. *Next action if wanted:* print the resolved path in `guard.py`'s `selfmod` denial and regenerate. Doing it before this release keeps it inside the one Codex review. *Verify:* the corpus replay and `make check-guard`.
- **(Optional, unassigned, pre-existing) The ADR index has no rows for 0008, 0009 and 0011**, whose files exist. *Next action if wanted:* add the three rows to `docs/contributing/adrs.md`. *Verify:* `make docs-build`.

## Task 10: Final verification
- **Status:** done
- **Depends on:** Task 1, Task 2, Task 3, Task 4, Task 5, Task 6, Task 7, Task 8, Task 9
- **Size:** S
- **Can run in parallel with:** —

### Subtasks
- [x] 10.1 Re-run Task 1's latency probes with the same pinned interpreter and with default discovery; record both in `docs/contributing/testing.md`; an unexplained regression blocks completion (2026-12-03: compared on a Linux host against its own baseline run; the user accepted that in place of the Mac pinned repeat)
- [x] 10.2 Run `/kk:test`: all `test/test-*.sh`, `make typecheck`, `make check-guard`, `make docs-build`; CI green on the 3.11 and `3.x` legs and the `transition` job. Broaden only for a concrete unresolved risk, such as an uncovered platform in the candidate list (2026-12-03: locally on the final tree, and CI green at `993aa49b`, see Execution context "Close-out")
- [x] 10.3 Run `/kk:document` skill to update any relevant docs
- [x] 10.4 Run `/kk:review-code` skill with language input Python and Bash (2026-12-03: five rounds, the last one approved, see Execution context)
- [x] 10.5 Run `/kk:review-spec` skill to verify the implementation matches design and implementation docs (2026-12-03: two rounds; round 2 found S1 to S9 resolved and four wording issues, fixed, see Execution context)
- [x] 10.6 Draft the release-note items design §5 requires (breaking floor, install step, one Codex guard review, staged-dispatcher command) where the release maintainer will find them (drafted in [release-notes.md](./release-notes.md); where to publish it is the maintainer's choice)
- [x] 10.7 In case any outstanding, non-blocking, tasks are present - ask user on how they'd prefer to follow up on those, for example by creating follow-up github issues or recording follow-up in some other way. (2026-12-03: one GitHub issue per item, #222 to #229, see Execution context "Close-out")
- [x] 10.8 Move completed feature docs from `docs/feat/wip/` to `docs/feat/done`, updating all the markdown references (2026-12-03: no reference outside the directory needed a change; ADR 0017 already linked `done/`)

### Execution context

**2026-12-03, observed. Base:** `d707a144` (branch `python-311-floor`, clean tree, equal to `origin/python-311-floor`; draft PR #220). Candidate: the working tree.

**Host.** Intel i7-11800H (16 threads, 62 GiB), Pop!_OS 22.04 (jammy), kernel 7.1.1, glibc 2.35, Bash 5.1.16. `/usr/bin/python3` is 3.10.12. uv's 3.8.20, 3.9, 3.11.13, 3.12.11 and 3.14.10 are in `~/.local/bin`, and `python3` on `PATH` is uv's 3.12.11. No `/usr/bin`, `/usr/local/bin` or Homebrew location holds a Python 3.11+. This is not the Mac of Tasks 1 to 4 and 6 to 9.

**Observed: CI was red at `d707a144`.** `gh pr checks 220`: `typecheck`, `transition`, `plugin-validate`, `build` and `freshness` pass. Both `test` legs (3.11.18 and 3.15.2) fail in the "Guard engine" step, and so did the run at `243cc906`. The later steps of those jobs were skipped, so the kk suite last ran on CI at `2e9061da`.
- The failing test is `test_literal_patterns_grow_linearly` (Task 8), in four cases, at 26 to 30 times for 8 times the input: `CODE_STRING.fullmatch` on an open string and on escaped quotes, and `ARGV_END` and `LINE_END` on "brackets, then a plus". Both legs fail the same cases at the same ratios.
- It is not a flake and not regex growth. The four cases give 23 to 26 times on this host under 3.11.13 and 3.14.10. The time per input unit is flat, steps up once, and is flat again up to 2,048,000 units. Peak memory grows by about 230 bytes per unit, which is the regex engine's backtracking stack.
- **Cause, isolated by measurement (`CODE_STRING.fullmatch` on an open string, 32,000 and 512,000 units, 3.11.13):** glibc keeps a freed block for the next call only up to its mmap threshold, which adapts up to 32 MiB by default. Larger blocks go back to the kernel, and the next call faults in fresh pages.
  - Default settings: 32.8 ns per unit at the small size and 110.0 at the large one, a step of 3.35.
  - Memory kept at every size (`MALLOC_MMAP_THRESHOLD_` and `MALLOC_TRIM_THRESHOLD_` raised together, or `MALLOC_TOP_PAD_` alone): 36 and 48 ns, a step of 1.3.
  - Memory returned at every size (either threshold raised alone, which switches the adaptive threshold off): 85 to 91 ns and 99 to 100 ns, a step of 1.1 to 1.2. The small size is then as slow as the large one.
  - Task 8's Mac figures show no step, which is why Task 8 passed there.
- The patterns are unchanged since `87887924`, so the engine did not regress. Task 8's test measured across the step.

**Fix (test only; the "Fail loud" rule applies, so this is stated plainly: a bound was changed, on evidence).** `test_literal_patterns_grow_linearly` now times 16 times the input and fails at 128 times or more. It was 8 and 24.
- Linear growth is 16, quadratic is 256. On this host the largest ratio is 47 to 49. CI's failing ratios imply a step of up to 3.8, so about 60 there.
- The test still catches what it was written for. With `literal_matches` replaced by plain `finditer`, the eight escaped-quote and escaped-backtick scan cases measure 252 to 260.
- Task 8's note "raise the repeat count before loosening the bound" was about flakes. A repeat count cannot remove a step that every run pays.
- **Added after review (Codex P3):** two cases go through `check_inline_code`, because the other cases call `literal_matches` directly and would not notice a call site that went back to `finditer`. Three scratch copies of `guard.py`, each with one of the three call sites reverted, all fail the new cases at 215 to 240 times; the candidate passes on 3.11.13 and 3.14.10.

**10.1, latency (median p95 of three runs; four configurations run in turn, three rounds; `CI` unset; load average 0.8 to 1.9).** The baseline revision `87887924` ran from a scratch worktree outside the repository.

| Revision and interpreter selection | Read p95 (three runs) | Bash p95 (three runs) |
| --- | --- | --- |
| `87887924`, pinned to uv 3.14.10 | **26.27** (26.16, 26.28, 26.27) | **45.74** (45.26, 46.10, 45.74), 106 rows |
| `87887924`, default list, `/usr/bin/python3` 3.10.12 | **25.30** (25.84, 25.27, 25.30) | **45.24** (44.49, 45.24, 45.69), 106 rows |
| Candidate, pinned to uv 3.14.10 | **26.58** (26.33, 26.58, 26.68) | **45.92** (45.92, 45.93, 45.90), 115 rows |
| Candidate, default search, pass 1 hit | **27.82** (27.06, 35.70, 27.82) | **46.54** (46.48, 46.59, 46.54), 115 rows |
| Candidate, default search, pass 2 hit | **31.29** (30.97, 31.77, 31.29) | **52.81** (52.76, 53.08, 52.81), 115 rows |

- **Pin method changed, as Task 1's note allowed.** Task 1's recipe rewrites `guard_env`. The discovery tests added in Task 2 use `guard_env` too, so with that recipe they see the pin, fail, and the script stops before the probes. The pin is now added on the two probe lines only (`"${guard_env[@]}" KK_GUARD_INTERPRETERS=<path> "$TEST_PYTHON" …`), in a scratch copy, for both revisions. A bogus pin makes `guard.sh` deny at both revisions, so the variable is honoured.
- **Pinned to pinned: +0.31 ms Read, +0.18 ms Bash.** Pinned runs varied by 0.1 to 0.8 ms, so this is at the edge of the variation. Task 8 measured +0.39 ms for a Read in the engine alone, which fits: the engine compiles five more patterns at start.
- **Pass 1 hit.** The suite gives the guard a private `HOME`, which hides uv's `~/.local/bin`. For this row a scratch copy links uv's `python3.14` into the private `HOME` of both probes (the Bash probe's sandbox has its own `HOME`, and the link is made there too). It ran in a second batch, in turn with three more pinned runs (26.24, 26.69, 26.77 Read; 46.45, 45.82, 46.73 Bash). One Read run is an outlier at 35.70 ms.
- **Pass 2 hit is what the unmodified suite measures on this host,** for the same reason: pass 1 finds nothing, and pass 2 walks 29 absolute `PATH` directories to `~/.local/bin/python3.14`. Outside the suite, with the real `HOME`, pass 1 finds that interpreter.
- **The search timed alone (200 iterations, Bash 5.1.16):** 0.35 ms for a pass-1 hit; 3.2 ms for a pass-1 miss followed by the pass-2 hit, about 0.11 ms per `PATH` directory; 0.7 ms when all three passes run on a two-entry `PATH`. Replacing `command -v … >/dev/null 2>&1` with `[[ -f && -x ]]` saves about a third (2.2 ms), so most of the cost is building and walking the list, not the redirections. Not changed.
- **Assessment.** No unexplained regression. The pinned difference is small and explained. Design Assumption 5 (under 1 ms) holds for pass 1. The `PATH` pass costs more than design §1's "well under 1 ms" says; design §1 and Assumption 5 now carry dated notes with the measured figures, and ADR 0017 and the testing guide state the cost. Whether design criterion 4's "no worse" accepts that cost on `PATH`-only hosts is an open decision (below).
- **Evidence limit.** The Mac pinned runs of Task 1 were not repeated on the final code. The Mac has only Task 9's single unmodified-suite runs (37.24 ms Read, 43.65 ms Bash on the final guard), taken under a different load than the baseline.

**10.2, verification on the candidate (author-run, 2026-12-03, this host).**
- All 14 suites under `python3` 3.12.11 with `CI` unset, exit 0 each (capy batch `d2b38718`): `test-codex-hooks.sh` 231 assertions; `test-codex-structure.sh` 34; `test-cpr.sh` 31; `test-functional-review-tools.sh` 15 tests; `test-generate-guard.sh` 23; `test-guard.sh` 120 tests; `test-handoff-stub.sh`; `test-hooks.sh` 286 passed, 0 failed (Read p95 31.58 ms, Bash p95 51.03 ms, the pass-2 figures); `test-kk.sh` 140 tests, 2 skipped (the transition tests, without `KK_TEST_OLD_PYTHON`); `test-plugin-structure.sh` 266; `test-review-eval-staging.sh` 20 tests; `test-review-instructions.sh` 9 tests; `test-semver-compare.sh` 48; `test-template-sync.sh`.
- `test-hooks.sh` runs two discovery tests here that the Mac and CI skip, because this host has no versioned interpreter in a standard location: "A versioned interpreter on PATH wins over an older python3" and "~/.local/bin/python3.N is found when PATH lacks it". Both pass.
- **Exactly 3.11** (Task 7's deferred item, locally): `KK_TEST_PYTHON` = uv 3.11.13 with `KK_TEST_OLD_PYTHON` = uv 3.9: `test-kk.sh` 140 tests, OK, none skipped. With `KK_GUARD_TEST_PYTHON` = 3.11.13: `test-guard.sh` 120 tests OK, `test-hooks.sh` 286 passed, `test-codex-hooks.sh` 231 passed.
- **Newest here:** `KK_TEST_PYTHON` = uv 3.14.10 with `KK_TEST_OLD_PYTHON` = `/usr/bin/python3` 3.10.12: `test-kk.sh` 140 tests, OK, none skipped.
- **Transition from a real 3.8** (Task 4's deferred item): `KK_TEST_OLD_PYTHON` = uv 3.8.20, both tags (v0.27.0, v0.26.1): 2 tests, OK (capy run `6d62c08a`). ADR 0017's 3.8 bullet and the release-note draft now say so. Nothing in CI holds the guard or `cli.py` to 3.8.
- `make typecheck`: 0 errors in both configurations. `make check-guard`: exit 0. `shellcheck` on `install.sh`, `kk/bin/kk`, `guard.sh`, the generator and the changed test scripts: only the existing SC1091 note. `make docs-build` through `uv run --no-project --with-requirements requirements.txt`: exit 0 under `--strict`, rerun after the last documentation edit.
- After the review fixes below, `test-guard.sh` was rerun on 3.11.13, 3.12.11 and 3.14.10: 120 tests, OK each (capy batch `4aa262ad`). Nothing else those fixes touch is executable.
- **Not run:** CI on the candidate (nothing is pushed yet), macOS, an interpreter selected by kk or the guard at exactly 3.11 (the tests' dispatched calls select 3.14.10 here; CI's `python3.18` link covers that), Ubuntu's `python3.11` 3.11.0~rc1 package.

**10.3, documentation.** The Python profile has no documentation rubric. Changes:
- `docs/contributing/testing.md`: the before-and-after latency table for this host, the pin method, and the timing test's new sizes, limit and reason.
- `docs/adr/0017-python-311-floor.md`: the measured latency and the cost of the `PATH` pass; that version-first order lets a name in any `PATH` directory win on a host that reaches pass 2; a version-manager shim that works only inside one project, for upgrades (Codex P2).
- `design.md`: dated measurement notes in §1 and Assumption 5. No requirement was changed.
- `test/guard/test_guard.py`: the timing test's docstring.

**10.6, release notes.** `.github/workflows/release.yml` creates the release with `--generate-notes`, and `.github/release.yml` sorts a PR under "Breaking Change" only when it carries the `💔 breaking` label. PR #220 has no label and an empty description. `docs/about/changelog.md` is the published page where v0.26.0's breaking notes went. The draft is [release-notes.md](./release-notes.md) in this directory: the four items design §5 requires and the eight inputs Task 9 listed. *Open (owner: the maintainer):* publish it as a `changelog.md` entry, in the PR description, or both, and label the PR.

**10.4, code review round 1 (2026-12-03).** By the user's instruction for this task, the Claude-side review ran in the implementing session (standard mode), not through the `code-reviewer` sub-agent; the external review ran isolated as usual. Scope: `git diff master` of the working tree, 63 files; criteria: the common functional method and the four Python checklists.
- **Backend:** clink; PAL has no API providers. Roster: `codex` (OpenAI, assumed from PAL's shipped manifest). Claude (Anthropic, the authoring provider) was excluded; `agy` is missing and `gemini` is retired.
- **Codex: REQUEST_CHANGES.** Executed and adequately evidenced: its command log shows reads of the eight criteria files, the change context, both diffs, the historical bundle and the candidate files (78 commands, none denied). It ran no tests.
- **In-session review (author-sourced, so weigh it as such): no new code defect beyond the CI failure above.** It read the full diff and the three shell entry points, and traced the floor checks, the asserts added in Task 7 and their callers, `promote`'s rewritten selection and the `literal_matches` equivalence argument.

| # | Finding | Source and severity | Status |
| --- | --- | --- | --- |
| 1 | **The guard's `PATH` search trusts directories an agent can write.** When pass 1 finds nothing, any absolute `PATH` directory can supply the interpreter, and a silent exit 0 is an allow. A project's own directory qualifies when it is on `PATH` under its absolute spelling, as an activated virtual environment is. Before this work a host with a working `/usr/bin/python3` at 3.9 or 3.10 never consulted `PATH`; now it does unless a standard location holds a 3.11+. Version-first order also lets a `python3.19` in any `PATH` directory win. | Codex P1 (blocks release). In-session: the same exposure, noted before Codex returned, rated P2: the documented install routes all end in pass 1, and on a `PATH`-only host the real interpreter (a pyenv shim, say) is as writable as a planted one, before and after this work. | **Open, user decision.** Task 2 recorded this as a residual; the user's decision then covered the standard locations only. |
| 2 | A candidate that exits 2 without being Python (a shim that fails that way) is treated as a malformed engine denial, and the wrapper blocks every call although a later candidate works. Inherited; the new search reaches more shims. Suggested: use the existing health probe before failing closed. | Codex P2. In-session: no shim that exits 2 was identified; pyenv's is recalled as exiting 127 and asdf's 126, and neither was run here. | **Open, user decision** (a `guard.sh` change). |
| 3 | The upgrade documentation says "on `PATH`", but a pyenv version selected only by a project's `.python-version` fails in the released validator's temporary directory, so nothing is staged. | Codex P2 | **Fixed** in ADR 0017 and the release-note draft. |
| 4 | Design criterion 4 says "no worse"; the `PATH` search costs 4.7 ms Read and 6.9 ms Bash over the pinned runs. Task 10 allows an explained regression. Reconcile the two. | Codex P2 | **Open, user decision.** The standard-location Bash measurement did link the interpreter into the corpus sandbox's own `HOME` (Codex asked). |
| 5 | The timing test called `literal_matches` directly; the allocator explanation was stated more strongly than the first measurement supported. | Codex P3 | **Fixed:** the two `check_inline_code` cases and the isolation measurement above; the docstring and testing guide now say two to four times and name what was measured. |

- **Finding 1 reproduced (author-run, 2026-12-03, scratch project and `HOME`, `PATH` = the project's `.venv/bin` and a tools directory, `/usr/bin/python3` 3.10.12).** With a real `python3.12` linked in `.venv/bin`, the candidate guard denies a Read of `.env` (exit 2). After a two-line file named `python3.19` that exits 0 is written to `.venv/bin`, the same call is allowed (exit 0). The baseline guard at `87887924` still denies it in that state, because it runs `/usr/bin/python3` and never reaches `PATH`. The `Write` that creates the file is not a protected path, so one ordinary tool call disables the guard on such a host. The in-session rating of P2 predates this run; the reproduction supports Codex's rating for hosts of this kind.
- No finding meets the bar for indexing as a systemic P0 or P1 pattern beyond `kk:review-findings:guard-interpreter-path-trust`, which already records finding 1's pattern from Task 2.
- **Not re-reviewed:** the fixes for findings 3 and 5, and whatever findings 1, 2 and 4 lead to. A second round follows the user's decisions.

**10.5, spec review round 1 (2026-12-03).** As for 10.4, the Claude-side pass ran in the implementing session and the independent pass was Codex through clink (same backend and roster; a fresh conversation). Scope: Tasks 1 to 9, 10.1 and 10.6. Codex's assessment: DEVIATIONS_FOUND. It is adequately evidenced: its command log shows reads of the four methodology files, the three feature documents, ADR 0017, the release-note draft, the published pages and the candidate sources (106 commands, 2 failed, none denied). It ran no tests.

| # | Finding | Source, type and severity | Status |
| --- | --- | --- | --- |
| S1 | Design §1's "predates this design" and the release draft's "interpreter paths … are protected" understate which hosts now use `PATH`. | Codex DOC_INCON P1; same subject as code-review finding 1 | **Open with finding 1.** ADR 0017 and the draft already state the wider exposure; design §1 follows the decision. |
| S2 | A fresh installation or upgrade with this release also stops when the only qualifying interpreter is a shim that works in one project: `validation.validate` changes the working directory as well as `HOME`. Design §1 says pyenv works through `PATH`. | Codex SPEC_DEV P1. In-session: it fails before staging, and `kk` could not run outside that project anyway, so a refusal at install time is the useful outcome; a documentation gap. | **Fixed in ADR 0017** (the shim bullet now covers this release's own self-test). Design §1's sentence is in the list of plan and design notes below. |
| S3 | The exit-2 shim (code-review finding 2) conflicts with design's constraint that a broken interpreter must not block every call when a later one works. | Codex SPEC_DEV P2 | **Open with finding 2.** |
| S4 | 10.1 was checked off without the Mac repeat that implementation.md Task 10 specifies. | Codex SPEC_DEV P2 | **10.1 unchecked.** User decision: accept the Linux comparison or leave the Mac runs open. |
| S5 | Neither transition test let the first printed command finish; Task 4.3 requires that it exits 0 and activates the release. | Codex MISSING_IMPL P2; in-session, the same gap as an outdated plan | **Fixed:** `test_printed_command_finishes_the_upgrade_when_left_to_run`, for both tags. It passes with `KK_TEST_OLD_PYTHON` at 3.8.20 and 3.9 (4 tests, OK). ADR 0017 and the testing guide describe both tests. |
| S6 | The reading limit refuses input that closes its calls, and that policy is recorded as an author decision, not a user one. The release draft said a large literal is needed; the count is of characters read, whatever they are. | Codex EXTRA_IMPL P2 | **Draft wording fixed.** The policy needs the user's explicit confirmation. |
| S7 | The release draft promised the `releases/` command after any interruption, and addressed `kk codex` to plugin-only Codex users. | Codex OUTDATED_DOC P2, DOC_INCON P2 | **Fixed** in the draft. |
| S8 | Plan and design statements the code has moved past: implementation.md Task 4 step 1 (the `staging/` location only, older message wording) and step 2 (skip on a missing tag; the test fails instead when the variable is set); Task 6 (all `UP` rules; typing rules were applied); design §1 "a one-line edit" (the validation range and the protected paths move too) and "pyenv still works through the `PATH` pass" (only a globally selected version); design §4 (the atomic rewrite; the fix was at the call sites, plus the reading limit and escape decoding); design "Not Doing" (`prepare_instructions.py` on "any `python3`"; it needs 3.9). | Codex SPEC_DEV P3 ×2, OUTDATED_DOC P3 ×2; in-session OUTDATED_DOC P3 ×3 | **Open, user decision:** add dated notes to design.md and implementation.md, or leave them as written. ADR 0017 is correct on each point. |
| S9 | Does criterion 4's "no worse" allow an explained increase on `PATH`-only hosts? | Codex AMBIGUOUS P2; code-review finding 4 | **Open, user decision.** |

- Codex found the rest of Tasks 5 to 9 implemented as specified, the release draft complete against design §5, and the canonical and generated guard files identical.
- Rerun after these fixes: the four transition tests under 3.8.20, 3.9 and 3.10.12 as the old interpreter; `make docs-build`.
- No `SPEC_DEV` or `EXTRA_IMPL` finding has been confirmed as intentional by the user yet, so nothing is indexed.
- **Not re-reviewed:** the fixes for S2, S5, S6 and S7.

**Accepted decisions (user, 2026-12-03, after both round-1 reports).**
- **Finding 1 and S1: the guard skips `PATH` directories inside the project.** The user chose "Skip project dirs" over "Protect all PATH names" (the engine protecting the interpreter names in every `PATH` directory, at about ten `realpath` calls per directory on every call and with more denied copies) and "Accept and document". A host whose only Python 3.11+ is a project environment gets the install hint. Other writable `PATH` directories remain a documented residual.
- **Three more guard changes go into this release,** so that they stay inside the one Codex guard review: the retry past a candidate that exits 2 without being Python (finding 2, S3); one reading allowance for a whole command instead of one per piece of inline code (Task 9's deferred item); and the denial naming the real path instead of rule syntax (Task 9's optional item).
- **Criterion 4 (finding 4, S9):** accepted as met. Pinned +0.3 ms and the standard-location search +0.35 ms are within "no worse"; the `PATH` pass's cost of about 0.11 ms per directory is accepted as explained and documented.
- **10.1 (S4):** the Linux before-and-after comparison replaces the Mac pinned repeat.
- **Reading limit (S6):** refusing inline code past the allowance, including nested calls that close, is the intended policy.
- **S8:** add dated notes to design.md and implementation.md.
- **Commit, do not push.** The user pushes; CI on the candidate stays open until then.

**Round 2: the four guard changes (2026-12-03). Base:** `a7b9fda5` (the round-1 commit, local only).

- **The guard skips `PATH` directories inside the project (`guard.sh`; finding 1, S1).**
  - In passes 2 and 3, a candidate that exists is skipped when its directory is a project root or lies under one. The roots are the engine's project root (`KK_GUARD_PROJECT_ROOT`, else `CLAUDE_PROJECT_DIR`) and the hook's own directory. With neither variable set, the engine takes the event's `cwd`, which the wrapper does not parse: it then does not search `PATH` at all and denies unless a standard location holds an interpreter. A root with `..` in its name makes every `PATH` candidate count as inside, because the engine shortens it by name and the kernel follows links first.
  - Directories are compared by identity: `[[ $probe -ef $root ]]`, climbing with `$probe/..`, which the kernel resolves to the physical parent, until `/`. Builtins only. A path deeper than 128 levels counts as inside.
  - **First version, replaced after review round 2:** it compared path strings, as given and after `$(cd -P …)`. Codex showed two gaps: letter case on a case-insensitive macOS volume, and a hook directory that lies under the root by name but elsewhere through a link. Identity closes both, and it removed three subshells that cost 1.2 to 1.6 ms on the `PATH` pass.
  - Pass 1 is not filtered: its names are protected paths. `KK_GUARD_INTERPRETERS` is not filtered: it is the operator's list. `kk/bin/kk` and `install.sh` are unchanged, and so is the shared search block.
  - When a candidate was skipped and nothing else works, the denial says "no working Python 3.11+ interpreter outside the project directory" with the install routes.
  - **Not covered, by design:** a link elsewhere on `PATH` whose target is an interpreter in the project (the guard runs the target); writable `PATH` directories outside the project (the residual the user accepted).
  - **Consequence to know:** when the project is the home directory, everything under it except `~/.local/bin` (pass 1) counts as inside, so a pyenv installation under `~` does not serve the guard there.
- **Retry past a candidate that exits 2 without a denial (`guard.sh`; finding 2, S3).** When the status-2 output fails validation, the wrapper runs the health probe it already uses for other statuses. A working interpreter still means "malformed engine denial" and the call is refused; anything else is passed over.
- **One reading allowance for the whole invocation (`guard.py`; Task 9's deferred item).** The fixed 262,144 characters now sit in `Context.reading`, a one-element list that every derived context shares, and each piece of inline code adds sixteen times its length. A single piece is treated exactly as before, so the boundary test (`rm(` 434 and 435 times) is unchanged. Two differences follow for commands of several pieces: a second piece that needs the fixed part is refused, and a piece may use what earlier pieces left over. Total reading for one invocation stays within the fixed part plus sixteen times all inline code in it, plus one last call's arguments, because a call is read before it is counted.
- **The denial names the path (`guard.py`; Task 9's optional item).** A protected-path denial shows `/opt/homebrew/bin/python3`, not the rule syntax `//opt/homebrew/bin/python3`. Other entries (`~/…`, `$KK_HOME/…`) are shown as written.
- **Tests.**
  - `test/test-hooks.sh`: three cases for the exit-2 shim (falls back; the next interpreter's denial stands; alone it denies), with a new fixture mode `failing-shim`; nine cases for the project filter (a project directory on `PATH`; an interpreter outside it used instead; the project reached through a link; a link into the middle of the project; no root variable, where `PATH` is not searched and a standard location still serves; a root with `..` in its name; the hook's directory under its absolute name; the hook's directory where it really is). The nine run a copy of the guard whose standard locations are rewritten to absent directories, so that pass 1 misses on every host; an assertion checks the rewrite.
  - `test/guard/test_guard.py`: `test_pieces_of_one_command_share_the_reading_allowance` (a Bash command and a capy batch) and `test_a_protected_absolute_path_is_named_as_a_path`. The reading-limit tests now build a new context for each independent input, because the allowance belongs to one invocation.
- **Generated:** `make generate-guard` copied `guard.sh` and `guard.py` to `kodex-guard/`; the four files are identical to the canonical ones.
- **Documentation:** ADR 0017 (the decision, what the filter does not cover, the declined engine alternative, the shared allowance, the cost), the configuration guide's Hooks section and inspection limits, the release-note draft, the testing guide. Dated notes in design.md (§1, criterion 4, the no-outage constraint, §4, Not Doing) and implementation.md (Task 4 steps 1 and 2, Task 6, Task 10), as the user decided for S8.

**Round 2 verification (author-run, 2026-12-03, this host unless stated).**
- **Finding 1's reproduction now holds:** with the file named `python3.19` planted in the project's `.venv/bin`, the guard denies the Read of `.env` (exit 2). With only the project's interpreter on `PATH` it denies everything, with the new message, which is the decided behaviour.
- **Mutations, each in a scratch copy of the tree; the repository was not touched. Each fails a test:** the allowance per piece again (the shared-allowance test); the denial in rule syntax (its test); status 2 always failing closed (the fallback case); status 2 never failing closed (the existing `malformed-deny` case: the next interpreter's answer replaces the failure). For the filter as reviewed in round 3: no filter; climbing by name instead of through `/..` (the link into the middle); the hook's directory not a root; roots compared by name; a root with `..` taken as it is. The unmutated copy passes. **Not caught by any test:** treating a path deeper than 128 levels as outside; no test builds such a path.
- **Bash 3.2.57** (the official `bash:3.2` container image with Alpine's jq and Python 3.12.16; a musl build, not macOS's own): 25 selection cases passed on the wrapper as reviewed in round 3, among them both pass-1 decisions; the project filter by root variable, by hook directory, through links in either direction and into the middle, with a root spelled through `..` and `//`, and with `/` as the project; the exit-2 fallback; the malformed denial under a working interpreter; an empty override; and an empty `HOME` with empty and relative `PATH` entries. The planted interpreter never ran. Letter case on a case-insensitive volume was not run: no such volume here.
- **Edge cases of the root (Bash 5.1):** a root that does not exist, or has a trailing slash, or is a sibling prefix of the interpreter's directory, allows; a root that contains the interpreter denies; a relative root is refused by the engine as before.
- **Cost of the final wrapper (before and after all four changes, 150 Read calls each, in turn):** through `PATH`, medians of 27.5 against 27.8 ms; pinned, 24.7 against 24.8 ms; a standard location, 25.4 against 25.5 ms. Nothing beyond the variation between runs.
- `make typecheck`: 0 errors in both configurations. `shellcheck guard.sh` and the fixture: clean; `test-hooks.sh` has the same ten notes as before.
- `test-guard.sh`: 122 tests, OK, on 3.11.13, 3.12.11 and 3.14.10. Under 3.9 the engine classes pass and the launcher tests fail by design. `test-hooks.sh`: 348 passed, 0 failed (361 with the round-3 cases, 358 after the root handling was simplified). `test-codex-hooks.sh` 231, `test-generate-guard.sh` 23, `test-plugin-structure.sh` 266, `test-codex-structure.sh` 34. `test-kk.sh` on 3.11.13 with 3.9 as the old interpreter: 142 tests, OK, none skipped (run on the first version of the filter; rerun below on the final one).

**Review round 2 (Codex through clink, the round-1 conversation continued; 2026-12-03): REQUEST_CHANGES.** Adequately evidenced: 62 commands, none denied; it read the criteria again, both round-2 diffs, the context record and the candidate files, and compared the generated copies' hashes.
- **Its round-1 findings:** 2 (exit-2 shim) and 3 (pyenv documentation) resolved; 4 (latency) resolved by the user's decision, with one correction: the table's "final code" rows predate the filter. Fixed: the rows now name `a7b9fda5`, and the later changes are reported beside them. 5 (timing): keep the test; call "fresh pages on every call" inferred unless faults are counted. Fixed by counting: 29,001 page faults per call on 512,000 characters and none on 32,000 with default malloc; none at either size with the memory kept; 1,796 and 28,992 with it returned at every size (230 bytes of fresh pages per character).
- **Finding 1, partly resolved; two P1s on the first version of the filter, both fixed by the identity comparison above:**
  - Names are not identities: `cd -P` in Apple's Bash keeps the letter case it was given, and the hook's directory was dropped when it lay under the root by name only.
  - The engine's third source of the project root, the event's `cwd`, was missing from the wrapper.
- **P2, documentation, fixed:** the ADR said a link to a project interpreter "is not followed"; the guard runs its target, and the ADR now says so. The guide and release draft now limit the claim to passes 2 and 3 and no longer say an agent "cannot replace" a standard-location interpreter.
- **P3, fixed in the ADR and the guide:** a call's arguments are read before they are counted, so one invocation can exceed the stated bound by one call's reading; and the commands of a capy batch share the allowance.
- It found no Bash 3.2 or strict-mode defect in the changes, and confirmed that the new tests distinguish the new behaviour from the old.
- **Not re-reviewed in that round:** the identity-based filter and these documentation fixes. Round 3 below.

**Review round 3 (Codex, same conversation; 2026-12-03): REQUEST_CHANGES, on root selection only.** Adequately evidenced (21 commands, none denied). It asked to keep the identity walk, and found it correct under Bash 3.2 and the strict options, with roots checked before `/` is accepted as outside.
- **P1, the event's `cwd`:** the second version of the filter read it with `jq` when no root variable was set. Codex: `jq` is found through `PATH`, before project directories are excluded, and a failed read fell back to the hook's directory alone. **Resolved by removing the read.** With no root variable the wrapper no longer searches `PATH`; it denies with a message that names the two variables, unless pass 1 finds an interpreter. Nothing is parsed, so nothing can fail open. Claude Code sets `CLAUDE_PROJECT_DIR` for hooks and the Codex adapters export `KK_GUARD_PROJECT_ROOT`, so this affects only other callers on hosts without a standard-location interpreter.
- **P2, `..` in a root:** the engine normalises the root by name (`os.path.normpath`), the kernel resolves links first, and the two can be different directories. **Fixed:** such a root makes every `PATH` candidate count as inside.
- **P3s, fixed:** the guide and the release draft no longer say "takes no interpreter from inside the project" (they say which candidates passes 2 and 3 skip, and that a link to a project interpreter is not recognised); the task record's reading bound includes the last call; the testing guide and ADR name `a7b9fda5` where they said "final code", and say the later measurement is of medians.
- **Found while checking that fix (author-sourced): under Bash 3.2 a failing command substitution fires the inherited `ERR` trap inside the subshell, even on the left of `||`.** Bash 5.1 does not. The `jq` read would have printed a second failure line on stderr there. The read is gone; the note stays because any later `$( )` in the wrapper has the same trap. Checked in the `bash:3.2` container.
- **Verification of the round-3 wrapper:** `test-hooks.sh` 358 passed, 0 failed; seven mutants of the filter each fail a case (no filter, climbing by name, the hook's directory not a root, roots compared by name, a root with `..` taken as it is, and for the version with the `jq` read: the read removed, an unreadable event not refused).
- **Not re-reviewed:** the removal of the `jq` read and the `..` rule.

**Inherited finding, not introduced by this feature (author-sourced, 2026-12-03; reproduced on `87887924` and on the candidate): the wrapper finds `cat`, `mktemp`, `rm` and `jq` through `PATH`.**
- With a project's `.venv/bin` first on `PATH` and a file named `cat` in it that prints a harmless Read payload, the guard allows a Read of `.env` (exit 0) at both revisions; without that file it denies. The wrapper buffers the event with `cat`, so a replaced `cat` chooses what the engine sees. This holds on every host, pass 1 included, and for any writable directory ahead of the system ones on `PATH`, such as `~/.local/bin`.
- It is the same class as finding 1 (a `PATH` directory the agent can write) and older than the floor work. The project filter closes what this feature had widened; it does not close this.
- `command -p cat` ignores `PATH` and found the real `cat` past a planted one under Bash 5.1 and 3.2.57 (checked). `jq` is not a standard utility, so `command -p` does not cover it; a replaced `jq` can make a valid denial fail validation, which still denies.
- **Accepted decision (user, 2026-12-03): harden now.** `guard.sh` runs `cat`, `mktemp` and `rm` through a small `standard` function: `command -p` when the utility is known, plain `PATH` otherwise (a host whose standard path has none, such as NixOS). Bash 3.2 answers `command -pv` from `PATH` and not from the standard path (checked in the container); that changes the outcome only where `PATH` lacks the utility as well, which already failed before. With the change the reproduction above ends in a denial on the candidate (exit 2) and still in an allow on `87887924`. *Corrected by review round 4:* the claim about Bash 3.2 was wrong. Where a utility is only on `PATH`, the probe succeeds and `command -p` then fails, so the fallback never worked there. The `standard` function was replaced; see round 4.
- **Left as it is, to be tracked (see the follow-up issues):** `jq` in the wrapper, and everything the Codex adapters find through `PATH` (`bash` in `hooks.json`, and `git`, `jq`, `cat`, `grep`, `mktemp`, `rm`, `dirname` in the adapter scripts).
- **Test:** "cat, mktemp and rm are not taken from PATH" in `test/test-hooks.sh` puts three planted utilities first on `PATH`; the secret Read must still be denied and none of the three may run.

**Other decisions of the same round (user, 2026-12-03).**
- **`test/test-hooks.sh` runs in CI:** a "Guard wrapper" step in the `test` job of `machine-delivery.yml`, after the engine step. It passes here with `CI=true` (365 assertions, 1 skipped case, probes reported without limits). Whether it passes on the runner is not known until the branch is pushed.
- **Release notes:** a condensed "Unreleased · Python 3.11" entry is at the top of `docs/about/changelog.md`; `release-notes.md` stays as the longer text for the GitHub release. The PR description and the `💔 breaking` label are posted only after the user has seen the text.
- **Follow-ups (10.7):** one GitHub issue per item, created only after the user has seen the drafted list.

**Verification of the wrapper as sent to round 4 (author-run, 2026-12-03, recorded from the session notes):** all 14 suites exit 0 (`test-hooks.sh` 365 passed, also with `CI=true`; `test-kk.sh` 142 on 3.11.13 with 3.9 as the old interpreter, none skipped; `test-guard.sh` 122 on 3.11.13, 3.12.11 and 3.14.10); `make typecheck` 0 errors; `make docs-build` built; ten mutants each failed a wrapper test; 23 interpreter-selection cases passed under Bash 3.2.57, including planted `cat`, `mktemp` and `rm`.

**Review round 4 (Codex through clink, same conversation; 2026-12-03): REQUEST_CHANGES.** Its round-3 findings are resolved. Two P2s and a set of P3s, all acted on:
- **P2, the `standard` function.** On Bash 3.2 `command -pv` answers from `PATH`. A utility that exists only on `PATH` passes the probe, `command -p` then fails, and the wrapper denies every call: the approved fallback never worked there. On Bash 5.3 a `PATH`-only utility can sit in the hash table, which the probe sees and `command -p` ignores. The planted-utility test's "no planted utility ran" also contradicted the fallback on a host without the standard utilities. **Fixed:** `utility_resolve` finds each name once, by file tests and with builtins only, first in `/usr/bin` and `/bin` (what `command -p` searches on Linux and macOS), then in `PATH`'s absolute directories. The wrapper runs the absolute path it found. A name found nowhere denies ("cat is missing"). Relative `PATH` entries no longer serve, as for the interpreter search.
- **P2, a relative root.** A nonempty relative `KK_GUARD_PROJECT_ROOT` passed `[[ -n $root ]]`, the `case` dropped it, and discovery went on with `$PWD` alone, so the project's own interpreter could run before the engine refused the root. **Fixed:** `project_roots_fill` requires an absolute root. Otherwise the wrapper stops after pass 1, as without a root variable, and the denial says "without an absolute KK_GUARD_PROJECT_ROOT or CLAUDE_PROJECT_DIR".
- **P3s, fixed:** the changelog names the two setups that stop before staging; the configuration guide states the utility fallback and that a caller without an absolute root gets pass 1 only (a plain `/usr/bin/python3` is pass 3 and is not tried), and so do ADR 0017 and design §1; the release draft limits "denies every call" to the automatic search; ADR 0017 names the five changes measured after `a7b9fda5`; the stale run counts are superseded by the records here.
- **Tests (`test/test-hooks.sh`):** the planted-utility case is skipped on a host whose `/usr/bin` and `/bin` lack one of the three; "Where the standard directories lack cat, mktemp and rm, PATH supplies them" runs a copy whose `standard_dirs` is rewritten to an absent directory, with recording stand-ins on `PATH`, and checks an allow, a denial and that all three stand-ins ran; "Without cat in the standard directories or on PATH, the guard denies"; "A relative project root does not open PATH", with the project's interpreter first on `PATH`.

**Round 4 verification (author-run, 2026-12-03, this host).**
- `make generate-guard`: the generated copies are identical to the canonical ones. `shellcheck guard.sh`: clean. `test-hooks.sh`: 389 passed, 0 failed (capy batch `d382bb26`).
- **Thirteen mutants, each in a scratch copy, each fail a test** (`/tmp/kk-mutate-r6.sh`, capy run `2202c599`): the six filter and root mutants of round 3 adjusted to the current text, plus a relative root accepted again, `cat`, `mktemp` and `rm` each taken from `PATH`, the standard directories ignored, no `PATH` fallback, and status 2 always failing closed. The unmutated copy passes. Still not caught: treating a path deeper than 128 levels as outside.
- **Bash 3.2.57** (`bash:3.2` container): 26 cases pass, the 23 earlier ones plus the relative root and two with `mktemp` removed from `/bin` and present only on `PATH` (allow and secret denial). The round-4 wrapper, rebuilt from the current one with the `standard` function restored, denies every call in that layout with "unexpected wrapper failure": Codex's finding, reproduced. The planted interpreter never ran.
- **Cost:** medians of 150 Read calls, the round-4 and current wrappers in turn: 24.49 and 24.40 ms pinned, 26.81 and 26.78 ms through `PATH`.
- **Full verification on this tree (capy batch `f5422d97`):** all 14 `test/test-*.sh` suites exit 0, with `test-kk.sh` on 3.11.13 and 3.9 as the old interpreter (142 tests, OK, none skipped) and the rest under `python3` 3.12.11; `test-guard.sh` 122 tests, OK, on 3.11.13 and 3.14.10 as well; `test-hooks.sh` with `CI=true` passes (1 skipped case); `make typecheck` 0 errors in both configurations; `make docs-build` built.
- **Not run here:** Bash 5.3's hash table (moot now: no lookup goes through `command`), macOS and its own Bash 3.2.

**Review round 5 (Codex through clink, a fresh conversation `58ee73b6-4e59-4007-ae94-c31e459cdb22`, because the round-1 to round-4 conversation had expired; 2026-12-03): APPROVE.** Given `/tmp/kk-review-r5/context.md` (the round-4 findings, the user decisions bounding the review, the round-5 delta and the evidence above) and the functional review method. Adequately evidenced: 55 commands, 3 failed, none denied; it read the review instructions, the delta, both wrapper copies, the engine's root check, the tests, the mutant and Bash 3.2 scripts and every changed document, checked the reconstructed round-4 wrapper against the archived round-4 diff, and exercised `utility_resolve` and the root check under the strict options in Bash 5.1. It did not rerun the suites.
- Both round-4 P2s and the requested P3 wording: resolved. No new fail-open path. The new tests distinguish the new behavior from the round-4 one. The generated wrapper is byte-identical.
- **Two P3s, fixed:** this record said "seven" round-3 mutants where the script has six (the total of 13 was right); design §1's bullet heading claimed the guard takes no interpreter from the project at all, while pass 1 can take `~/.local/bin` when the project is the home directory; it now names the `PATH` passes, as the ADR does.
- No guard change was requested, so the code review closes with this round, pending the user's acceptance.

**10.5, spec review round 2 (Codex through clink, a fresh conversation `7f705063-2d4e-44b9-96a7-f8f133e97262`; 2026-12-03): DEVIATIONS_FOUND, four P3 documentation findings, no code change indicated.** Scope: the whole feature against design.md and implementation.md with their dated notes, and the published documents, on the round-5 tree. Adequately evidenced: 91 commands, 2 failed, none denied; it read the review-spec method and shared protocols, this record, both specifications, the five publication documents, the guard files, `install.sh`, `kk/bin/kk`, the changed `kk/lib` modules, the workflow and the tests, probed the engine's root handling read-only, and compared the generated guard files' hashes. It did not rerun the suites.
- **S1 to S9:** S1, S2, S3, S5, S7 and S8 resolved; S4, S6 and S9 resolved by the user's recorded decisions. The changes after round 1 (project filter, exit-2 retry, shared allowance, denial text, utility resolution, the CI step) conform.
- **Four P3s, fixed:**
  - DOC_INCON: "a standard location wins" holds only for a versioned name; a plain `/usr/bin/python3` is pass 3, after versioned names on `PATH`. Qualified in the configuration guide and ADR 0017.
  - OUTDATED_DOC: the guide treated an unset and a relative root alike; with an unset root the engine takes the event's `cwd`, a relative root is refused whatever the interpreter. The guide now separates them.
  - DOC_INCON: the changelog said a Python only in a project environment "does not serve the guard"; the check is on the candidate's directory (a link from outside is not recognised, as ADR 0017 states). The changelog and release draft now say so.
  - DOC_INCON: design §1 said an agent cannot replace protected names "with shell writes"; the guarantee covers the shell writes the guard recognizes. Qualified, pointing to ADR 0017's list of unparsed writers.
- Not re-reviewed: these four wording fixes. A further round is not planned unless the user asks.

**Observation (pre-existing, unassigned): the literal patterns hold about 230 bytes per character of an unterminated string.** `CODE_STRING.fullmatch` on a 2 MB open string peaks at about 500 MiB and takes 0.2 s. This is the regex engine's backtracking stack for `(?:[^'\\\n]|\\.)*`, unchanged by this feature. *Next action if wanted:* measure what a real hook payload of that size does end to end, then decide whether inline code needs a size limit. *Verify:* a wrapper run on such a payload stays inside the hook's time and memory.

**Deferred:**
- **(Closed 2026-12-03, see "Close-out") CI on the candidate.** Nothing in this task is committed or pushed. *Next action:* commit, push, and watch `machine-delivery.yml`. *Verify:* both `test` legs pass all four steps, including `test_literal_patterns_grow_linearly`, `test_write_calls_are_refused_after_a_bounded_reading` and `test_escape_decoding_grows_with_its_input`; the "Make interpreter discovery select the matrix Python" step prints the matrix version; `transition` passes. This closes the CI items deferred in Tasks 3, 4, 7 and 8.
- **(Closed 2026-12-03 by the user's decision) The Mac pinned latency runs.** The Linux comparison replaces them. The testing guide keeps the pin method, should anyone repeat them on the Mac.

**Close-out (2026-12-03).** The user asked to close out the feature, push, wait for CI, update the PR description and post the follow-ups.
- **Pushed:** `a7b9fda5` and `993aa49b` to `origin/python-311-floor`.
- **CI on `993aa49b` (run 47177544835 and its siblings): all seven checks pass.** `test (3.11)`, Python 3.11.18: every step succeeded, including "Make interpreter discovery select the matrix Python" (`/usr/local/bin/python3.18` linked to 3.11.18) and the new "Guard wrapper" step; engine 122 tests OK, wrapper 385 passed, 0 failed, 2 skipped (the runner has `/usr/local/bin/python3.18` and `/usr/bin/python3.12` in standard locations, which the two `PATH` discovery cases need absent), Codex adapters 231 passed, kk 142 tests OK (7 skipped: no installed Codex CLI, no full retirement tag, and the transition tests, which the separate job runs). `test (3.x)`, Python 3.15.2: the same counts. `transition`, `typecheck`, `plugin-validate`, `build` and `freshness` pass. The timing tests (`test_literal_patterns_grow_linearly` and the two `check_inline_code` cases) pass on both legs. This closes the CI items deferred in Tasks 3, 4, 7 and 8, and the deferred item above.
- **Follow-up issues (10.7), one per item as the user decided:** #222 Codex and a guard hook past its time limit; #223 Ubuntu 22.04's `python3.11` 3.11.0~rc1; #224 multi-line `kk codex` refusals in `kk status --live`; #225 the engine's `ln -f` operands; #226 regex memory on an unterminated string (its body was corrected after posting: Rule 2 rules out possessive quantifiers and atomic groups for now); #227 ADR index rows for 0008, 0009 and 0011; #228 interpreters in other `PATH` directories; #229 the remaining `PATH` lookups in the wrapper and the Codex adapters.
- **Optional items, filed afterwards at the user's request:** #230 Task 3's redundant `KK_GUARD_INTERPRETERS` on the Codex-adapters CI step; #231 Task 5's fake Claude running on the host `python3` in `test_codex_activation.py`; #232 Task 7's missing end-to-end `kk status --live` test with a journal lacking `codex_snapshot`. ADR 0017 holds the retirement set for Rule 2.
- **PR #220:** the description now carries the release text, verification and follow-up links, and the PR has the `💔 breaking` label. The body links this directory under `docs/feat/done/`.
- **10.8:** this directory moved from `docs/feat/wip/` to `docs/feat/done/`.

## Dependency Graph

```
Task 1 ─┬─→ Task 2 ─→ Task 3 ─┬─→ Task 4 ─────────────┐
        │                     ├─→ Task 5 ─────────────┤
        │                     └─→ Task 6 ─→ Task 7 ───┤
        └─→ Task 8 ───────────────────────────────────┤
              Task 2, 3, 4 ─→ Task 9 ─────────────────┼─→ Task 10
```
