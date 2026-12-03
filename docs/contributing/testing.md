# Testing

## Running Tests

Run all test suites:

Use the project tools on your normal PATH. `test-kk.sh`, `test-hooks.sh`,
`test-codex-structure.sh` and `test-functional-review-tools.sh` need Python 3.11+
and stop with a message when their interpreter is older. `test-guard.sh` needs it
too, but prints no message: its launcher tests fail instead. The released-client
handoff needs Mike Farah's `yq` as well as `jq`. To use another interpreter, set
`KK_TEST_PYTHON` (`test-kk.sh`, `test-codex-structure.sh`), `KK_GUARD_TEST_PYTHON`
(`test-guard.sh`, `test-hooks.sh`) or `FUNCTIONAL_REVIEW_PYTHON`. If you change PATH instead, prepend the interpreter's directory
so that existing tools stay visible.

```bash
for test in test/test-*.sh; do $test; done
```

Run a single suite:

```bash
./test/test-plugin-structure.sh
```

## Test Suites

| Suite | What it covers |
|-------|----------------|
| `test-plugin-structure.sh` | Plugin/marketplace manifests, skills, commands, hooks, profiles, cross-references, kodex-plugin generated output validation |
| `test-codex-structure.sh` | Codex marketplace, project config and hooks, release agent TOMLs and native rules |
| `test-kk.sh` | Machine installer, launchers, upgrades, rollback and repository migration in temporary homes |
| `test-template-sync.sh` | Compatibility notice and handoff from the released RC4 client in local and staged CI modes |
| `test-semver-compare.sh` | Semver comparison logic used by release workflows |
| `test-cpr.sh` | Claude Plugin Root resolver — exact/fuzzy matching, project-path resolution cascade (project → user → last-installed), install-path validation, env var precedence, error handling |
| `test-guard.sh` | Python engine tests: glob/path semantics, shell parsing, configuration layers, patches, capy inputs and corpus replay |
| `test-hooks.sh` | Full guard wrapper transport, plugin-only protection, fail-closed cases, capy-wrapper degradation, Read/Bash p95 latency |
| `test-generate-guard.sh` | Generated settings/rules/docs, output stability, per-rule examples and invalid-marker rejection |
| `test-codex-hooks.sh` | Bash/patch/MCP adapter delegation, failure denial, workspace selection and per-event Capy handoff |
| `test-review-eval-staging.sh` | Fresh before/after/history and legacy fixture staging, path safety and evaluator-material exclusion |
| `test-review-instructions.sh` | Instruction-packet source completeness, routing inputs and path boundaries; does not establish actor compliance |
| `test-functional-review-tools.sh` | Extracted bundle/capture/receipt/grading utilities and archive inventory; runs from a temporary copy without historical evidence, using Python 3.11+ |

## Machine delivery tests

Run `bash test/test-kk.sh` for installer, launchers, lifecycle, guard trust, update notices and migration orchestration. It uses temporary homes and vendor fixtures. The migration integration test uses the maintenance tag pinned in `kk/lib/migrate.py`. Run `bash test/test-template-sync.sh` for handoff from the original RC4 updater to the compatibility notice. To exercise both cases in a shallow upstream checkout, run `git fetch origin tag v0.26.0-rc.4 tag v0.26.0+retirement.1`. The maintenance tag contains the full sync and removal suites. The `machine-delivery.yml` CI job runs the guard, Codex adapter and kk suites on Python 3.11 and the current Python. It first links the matrix interpreter as `/usr/local/bin/python3.18`. Interpreter discovery tries versioned names in standard locations before `PATH`, so the runner's `/usr/bin/python3.12` would otherwise run every dispatched kk and guard call. The parity test in `test/kk/test_install.py` keeps the search block identical in `guard.sh`, `kk/bin/kk` and `install.sh`, and checks that every name it searches for is a protected path in `guard-rules.json`.

`test/kk/test_transition.py` upgrades from released kk under a `python3` older than the floor. Set `KK_TEST_OLD_PYTHON` to a 3.9 or 3.10 interpreter, as a path or a name on `PATH`; without it the tests skip. They install the real v0.27.0 and v0.26.1 trees from `git archive`, so fetch both tags first (`git fetch origin tag v0.27.0 tag v0.26.1`). With the variable set, a missing tag is a failure. There are two tests for each tag. The first runs `kk upgrade`, which stops, and then lets the printed command finish the upgrade. The second checks four steps:

1. `kk upgrade` stops after staging with exit 1 and the finishing command, with the previous release still active.
2. The test interrupts that command after `place`. A second `kk upgrade` then prints the `releases/` form of the command, which completes the upgrade.
3. `kk rollback` restores the release, and its dispatcher runs the old `python3` again.
4. Rolling forward uses the rerun command that `run.py` prints.

The `transition` job in `machine-delivery.yml` runs it with setup-python's 3.9 as the old interpreter. It is the only check that runs `guard.py` on a real 3.9, which is what keeps the engine usable by a released kk's upgrade self-test ([ADR 0017](../adr/0017-python-311-floor.md), Rule 2).

Two CI steps load `kk/lib` under plain `python3`: the `test_migrate` step in `generated-check.yml` and `.github/scripts/release-guard-version.sh`. Their runners have 3.12. To run either by hand, put a 3.11+ interpreter first on `PATH` as `python3`.

Run `make typecheck` for strict pyright over `kk/lib` and the guard. It runs pyright twice:

- `pyrightconfig.json` checks `kk/lib` at 3.11.
- `pyrightconfig.guard.json` checks the guard alone at 3.9, the version the v0.27 upgrade self-test runs it under.

pyright applies an execution environment's `pythonVersion` to syntax only. It evaluates the standard library stubs' version checks at the top-level version. So keep the two configs separate: a single 3.11 config would accept 3.11-only library calls in the guard. Neither config catches 3.10-only library calls in the guard, because pyright's bundled stubs no longer describe 3.9. Only a run on a real 3.9 interpreter catches those.

For installation evidence, `kk status --live` starts fresh vendor sessions and expects the installed guard’s own denial of a public canary. Open-session behavior needs a session spanning the relevant transition. The tagged pilot verified that an ordinary sync to the last full template kept the legacy guard in place before migration. The release workflows run the machine delivery and generated-guard checks before publication.

After documentation changes run `make docs-build` with the packages in `requirements.txt` available. This regenerates the embedded graph and runs strict MkDocs validation. [Machine delivery decision](../adr/0014-machine-level-delivery.md)

## Test Infrastructure

Tests use shared utilities from `test/helpers.sh`:

- `log_section`, `log_test` — structured output
- `assert_equals`, `assert_contains`, `assert_file_exists` — assertion helpers
- `log_pass`, `log_fail`, `log_skip` — result reporting
- `print_summary` — final pass/fail count

Test fixtures live in `test/fixtures/`.
The [retained functional-review utilities](https://github.com/serpro69/agentstakk/blob/master/scripts/functional-review-evals/README.md)
own small synthetic fixtures within their tests. Set `FUNCTIONAL_REVIEW_PYTHON`
to an explicit Python 3.11+ interpreter when the default `python3` is older.
Codex hook cases derive from `toolbox-only-hooks.json`, so the legacy case stays
independent of Capy registrations in the developer's live `.codex/hooks.json`.

## Writing Tests

Follow [proportionate verification](https://github.com/serpro69/agentstakk/blob/master/klaude-plugin/skills/_shared/verification-policy.md)
when choosing coverage and acceptance criteria; [ADR 0010](../adr/0010-proportionate-verification.md)
records the rationale. Deterministic tests protect software contracts. Agent
evaluations measure semantic outcomes with variability and evidence limits;
each assertion is not automatically a release gate. Keep required repository
checks, and expand verification only for a concrete risk or unresolved decision.

- Add tests to the appropriate existing suite when possible
- New suites follow the same pattern: source `helpers.sh`, use `log_section`/`log_test`/`assert_*`, end with `print_summary`
- Structure tests check file existence and content invariants, not runtime behavior
- Wrapper tests that must reach the `PATH` passes on every host run a copy of the guard whose three standard locations are rewritten to absent directories, as the project-directory cases in `test/test-hooks.sh` do. The host's own `/usr/bin/python3.12` or Homebrew interpreter would otherwise end the search in pass 1. In the engine tests, build a new `Context` for each command under test (`invocation()` in `DestructiveTests`): the reading allowance belongs to one hook invocation.
- kk tests that need a particular interpreter can't put it on `PATH` as `python3`, because the dispatcher, installer and guard prefer versioned names in standard locations. Place a stand-in at `$HOME/.local/bin/python3.19` under the test's private `HOME`. It outranks any interpreter on the host. See `InterpreterDiscovery` in `test/kk/test_install.py`.
- The bidirectional index invariant (every link in `index.md` resolves, every `.md` in a phase dir is referenced) is enforced in `test-plugin-structure.sh` — adding profile content automatically gets tested

## Go Tests

The Go tools under `cmd/` ship unit and integration tests:

```bash
go test ./cmd/generate-kodex/...   # Codex generation tool
go test ./cmd/plugin-graph/...     # plugin dependency-graph analyzer
```

`cmd/generate-kodex` tests also run as part of `make generate-kodex`.

`cmd/plugin-graph` tests run via `make plugin-graph`, which additionally runs
`go run ./cmd/plugin-graph --root klaude-plugin/ validate` against the real
plugin — a structural-health gate that exits non-zero on broken markdown/template
links or orphaned content. It complements `test-plugin-structure.sh`'s
bidirectional index invariant: the structure test enforces profile `index.md`
completeness, while `plugin-graph validate` catches broken links and orphans
across the whole plugin. See [Architecture › Plugin Graph Analysis](architecture.md).

## Validation Before Release

- Every `test/test-*.sh` suite must pass
- `make generate-kodex` must leave `kodex-plugin/` and `kk/baseline/codex/agents/` clean (`git diff --exit-code`)
- `make generate-guard` must leave the release deny list and native rules, `kodex-guard/scripts/guard/`, and `docs/user-guide/configuration.md` clean (`git diff --exit-code`)
- `make plugin-graph` must pass (Go tests + `validate` exits 0 against `klaude-plugin/`)
- Go tests must pass (`go test ./...`)

## Permission Guard Verification

Run the engine and wrapper separately when diagnosing a failure:

```bash
bash test/test-guard.sh
bash test/test-hooks.sh
bash test/test-codex-hooks.sh
bash test/test-generate-guard.sh
```

`test/guard/test_guard.py` imports the engine and replays `test/fixtures/guard/corpus.jsonl`. Rows carry expected decisions/categories, optional cwd/project roots and per-row configuration fixtures. They use a synthetic home and project; submitted commands are never executed. `KK_GUARD_TEST_PYTHON` selects the engine test interpreter. The Python floor is 3.11 ([ADR 0017](../adr/0017-python-311-floor.md)), and CI runs the suite on 3.11 and the current release. Below the floor the launcher tests fail by design, because `run-guard.py` refuses the interpreter. The engine itself is held to 3.9, because a released kk runs a candidate's `guard.py` under its own `python3` during `kk upgrade`. The syntax checks hold the engine to the 3.9 grammar. They hold its launcher to 3.6 and keep it free of `from __future__` imports, so an older interpreter gets a refusal instead of a crash. These checks do not replace runs on those versions; the [transition test](#machine-delivery-tests) is the run on 3.9.

Two tests guard the engine's scanning time. `test_literal_patterns_grow_linearly` times each of the eight literal and terminator patterns at two input sizes, called the way the engine calls it. Two more cases go through `check_inline_code` itself, so a call site that went back to `finditer` fails too. The test fails when 16 times the input takes 128 times as long or more; linear growth is 16 and quadratic is 256. Two sizes detect that regression; they do not prove linear growth in general. The limit leaves room for a step that is not growth. glibc keeps a freed block for the next call only up to its mmap threshold, 32 MiB at most by default. A match whose backtracking stack is larger gets fresh pages from the kernel on every call (29,001 page faults for each call on 512,000 characters, none on 32,000), which cost two to four times as much per character: 2.2 to 3.4 times measured with glibc 2.35, and 3.3 to 3.8 times implied by the ratios of the CI runs that failed the earlier limit. With malloc set to keep the memory, the step disappears; with malloc set to return it at every size, the small inputs are as slow as the large ones. The macOS runs of 2026-12-01 show no step. `test_literal_scan_finds_what_finditer_finds` checks on 20,000 random texts that the engine's `literal_matches` returns what `finditer` returns. If the timing test flakes on CI, raise its repeat count before loosening the bound. `test_write_calls_are_refused_after_a_bounded_reading` covers the engine's reading limit for inline code. It compares two sizes of a script of write calls that never close: both must be refused, and eight times the input may take at most 24 times as long. `test_pieces_of_one_command_share_the_reading_allowance` checks that the fixed part of the allowance belongs to the whole command: one piece of calls that never close passes, and two such pieces in one Bash command or one capy batch are refused. `test_the_reading_limit_is_not_excused_as_prose` reaches the limit inside a nested command, where a plain failure would be dropped, and `test_ordinary_write_calls_stay_within_the_reading_allowance` pins the boundary and the cases that must stay allowed. `test_escape_decoding_grows_with_its_input` is the same two-size check for numeric escapes.

The wrapper suite times 100 Read calls and every active Bash corpus row, including process startup, validation and cleanup. It always reports both p95 values when the timing probes run. Targets are 30 ms for file tools and 50 ms for Bash; local gates fail at 60/100 ms respectively when `CI` is unset. With `CI` present, timing is reported without enforcement. A CI-mode pass is not evidence that a local latency target passed.

The 2026-10-26 macOS arm64 run with the default Apple Python 3.9.6 measured **76.62 ms Read / 76.00 ms Bash** outside the agent sandbox: the Read gate failed and both targets were missed. The performance requirement remains open before feature completion; limits were not relaxed. See the [permission-guard evidence](https://github.com/serpro69/agentstakk/blob/master/docs/feat/done/permission-guard/design.md#16-assumptions) for all attempts and prerequisites.

A later wrapper optimization on the same host prefers an existing Homebrew Python, skips unused site startup and avoids subprocesses for empty output. That run measured **40.92 ms Read / 42.13 ms Bash**, passing both unchanged local gates and the Bash target. A second pass imports the engine through a small launcher so Python can reuse compiled bytecode: the unchanged benchmark measured **37.27 → 31.10 ms Read / 42.50 → 34.75 ms Bash** against its immediate predecessor. The 30 ms Read target remains open. Earlier measurements remain historical evidence.

Launcher tests cover policy reloads between calls, unavailable caches, import isolation, source updates and loader failures. Cold starts and unwritable cache directories compile source. Apple Python 3.9.6 disables cache writes by default; before the 3.11 floor its functional tests passed, with the corrupt-cache test explicitly skipped. The speedup was measured with Homebrew Python 3.15.1 and does not establish timing on other runtimes or hosts.

Final verification on Linux after the shell-path and escaped-literal corrections passed 96 engine tests on Python 3.10 and 3.12, the complete wrapper suite (51 cases / 248 assertions), and Codex adapter checks. Read/Bash p95 measured **23.66/41.59 ms** with the unchanged local gates. The new regressions fail against the preceding engine and cover relative directory changes, wildcard matches and escaped interpreter paths, alongside benign and quoted/raw-literal controls. The current corrected engine still needs macOS timing; the user explicitly retained the 30 ms requirement.

The baseline for the Python 3.11 floor work ([ADR 0017](../adr/0017-python-311-floor.md)) was taken on 2026-11-30 at `87887924`, before any change, on an Apple M4 Pro with macOS 27.2.1 and Homebrew Python 3.15.2. Each figure is the median p95 of three consecutive runs:

| Interpreter selection | Read p95 | Bash p95 |
| --- | --- | --- |
| Pinned to `/opt/homebrew/bin/python3.15` | 43.75 ms | 49.23 ms |
| Default list, which selected the same interpreter | 44.77 ms | 48.11 ms |

Single runs on that host varied by about 3 ms for Read and up to 10 ms for Bash, so compare medians of at least three runs. Exporting `KK_GUARD_INTERPRETERS` does not pin these probes: `test-hooks.sh` removes the variable from their environment. The pinned runs used a scratch copy of the script with that one line changed. The pinned runs were not repeated on that host with the final code, so these figures remain a baseline there. A single run of the unmodified suite there on 2026-12-01 measured 37.24 ms Read and 43.65 ms Bash with the guard of `d707a144`, and 36.71 and 44.08 ms one revision earlier.

The before-and-after comparison was made on 2026-12-03 on a second host: an Intel i7-11800H with Pop!_OS 22.04 and Bash 5.1.16. The baseline revision ran from a scratch worktree, in turn with `a7b9fda5`, three rounds. The pin is uv's Python 3.14.10. Each figure is the median p95 of three runs:

| Revision and interpreter selection | Read p95 | Bash p95 |
| --- | --- | --- |
| `87887924`, pinned | 26.27 ms | 45.74 ms |
| `87887924`, default list, which selected `/usr/bin/python3` 3.10.12 | 25.30 ms | 45.24 ms |
| `a7b9fda5`, pinned | 26.58 ms | 45.92 ms |
| `a7b9fda5`, default search, interpreter in a standard location | 27.82 ms | 46.54 ms |
| `a7b9fda5`, default search, interpreter on `PATH` only | 31.29 ms | 52.81 ms |

The Bash corpus grew from 106 to 115 rows between the two revisions. Apart from one 35.70 ms Read outlier in the fourth row, runs of one configuration stayed within 1.2 ms of each other.

- **Pinned to pinned,** the wrapper and engine of `a7b9fda5` cost 0.3 ms more for a Read and 0.2 ms more for Bash, which is about the variation between runs.
- **The search for an interpreter in a standard location** costs about 0.35 ms when timed alone under Bash 5.1. The fourth row has uv's `python3.14` linked into the probes' private `HOME`, as `~/.local/bin` holds it on this host.
- **The search through `PATH`** costs 3.2 ms alone and about 5 ms for a Read end to end on this host's 29-entry `PATH`, about 0.11 ms per directory. A host whose only Python 3.11+ is on `PATH`, such as a pyenv version or a custom uv directory, pays this on every guarded call.
- **The unmodified suite measures the `PATH` search on this host,** because it gives the guard a private `HOME`, which hides uv's `~/.local/bin`, and no other standard location holds a Python 3.11+ here. A host with Homebrew or a distribution `python3.11` measures the standard-location search.

- **`a7b9fda5` carries the guard of the floor work without four later changes:** the check that keeps project directories out of the `PATH` passes, the retry past a candidate that exits 2, the shared reading allowance and the denial text. Those were measured against it separately, as medians of 150 Read calls of each wrapper in turn, not as p95: 27.5 against 27.8 ms through `PATH`, 24.7 against 24.8 ms pinned, and 25.4 against 25.5 ms for a standard location. The differences are within what repeated runs of one wrapper show. A fifth change, running `cat`, `mktemp` and `rm` by absolute path, was measured the same way against the wrapper before it: 24.40 against 24.49 ms pinned and 26.78 against 26.81 ms through `PATH`.

To pin the probes, add `KK_GUARD_INTERPRETERS=<path>` after `"${guard_env[@]}"` on the two probe lines of a scratch copy. Changing `guard_env` itself, as the baseline runs did, now also pins the discovery tests, which then fail.

Payload tests establish adapter contracts, not installed hook activation. Live probes must record versions, actual hook inputs/results and benign controls. The Claude bypass probe uses a disposable project outside temporary roots so `rm -rf ./scratch` is not intentionally exempt. Use synthetic files and an absent `.env`, never real credentials. The recorded Claude 2.1.296 probe denied both destructive and secrets access under bypass mode.

Codex 0.164.0 on macOS verified relative patch paths against cwd, first with inline hooks and then with project-file registration under normal config loading. The latter probe recorded one startup and two patch-hook invocations: the benign patch succeeded and the synthetic `.env` patch was denied. It used explicit project trust and a one-invocation hook-trust bypass for inspected definitions; persisted trust, interactive hook approval, restarts and other versions or hosts were not exercised. Two fresh `--ignore-user-config` probes recorded no hooks, including one with hooks explicitly enabled, so use normal config loading for this check. The isolated-mode cause remains tracked in #179 and the interactive trust lifecycle in #182; the full evidence and historical failed attempts remain in the feature's design §16.

## Agent evaluation

Skill evals live under each canonical `klaude-plugin/skills/<skill>/evals/`
directory. A scenario contains `eval.json`, subject files under `test-files/`
and optional grader-only expected results under `oracle/`. Regenerate the Codex
copies with `make generate-kodex`.

The [review harness](https://github.com/serpro69/agentstakk/blob/master/klaude-plugin/skills/review-code/evals/_harness/HARNESS.md)
describes component grading and full-workflow capture. Its `setup.sh` stages flat
fixtures, complete `before/` and `after/` snapshots, and optional local Git history
into fresh destinations. Use a workspace outside any `SKILL.md` ancestor so the
host skill does not activate a profile on unrelated fixtures. Stage only subject
files; keep assertions, oracles, grading controls and results outside actor inputs
and filtered plugin bundles. Deliberately broken eval/template links must remain.

Run ordinary skill prompts against declared immutable instructions and fresh
fixture/knowledge state. For targeted changes, compare with the immediate
predecessor under matching conditions. Capture observable tool results,
reviewer handoffs, initial/final files and final reports; do not substitute private
reasoning or final self-attestation for execution. Never include credentials.
Workflow grading uses sealed evidence; component grading uses the supplied
output text. Calibrate the chosen grader against meaningful positive, negative
and missing-evidence examples before making comparative claims.

Keep PASS/FAIL/PARTIAL observations separate from adoption. A material wrong
verdict matters differently from optional advice, a missing endpoint name or an
unavailable external reviewer. Retain all attempts and disclose sample size,
runtime/configuration differences and missing coverage. Synthetic external-review
replays test reporting, not live integration. Expand measurement only for a
concrete uncertainty that could change the decision; structural tests do not
establish model reliability.

The [functional-review summary](https://github.com/serpro69/agentstakk/blob/master/docs/feat/done/functional-review/verification-summary.md)
records the retained comparisons, current acceptance and known limits. Detailed
captures remain in the feature's evidence tree until the human-owned release
archive is verified.
