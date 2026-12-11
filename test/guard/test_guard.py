#!/usr/bin/env python3
"""
Tests for klaude-plugin/scripts/guard/guard.py, the kk guard engine.

Run:  python3 -I test/guard/test_guard.py        (or bash test/test-guard.sh)

Most cases call the engine in-process: a check that raises `Denied` refuses
the call, a check that returns allows it. A small set runs `guard.py` as a
real process to pin the stdout/stderr/exit-code contract.

Python floor is 3.11 (ADR 0017); CI runs this suite on 3.11 and the current
release. The engine itself is held to 3.9, below the floor: a released kk runs
a candidate's guard.py under its own python3 during `kk upgrade`.
`test_engine_parses_on_3_9_for_the_v0_27_upgrade_self_test` therefore parses
the engine with `ast.parse(feature_version=(3, 9))`, which rejects newer syntax
that the parser knows about, such as `match`. The launcher is held to 3.6
syntax so it can refuse an older interpreter instead of crashing. These are
drift guards, not runs on those versions; the run on 3.9 is
test/kk/test_transition.py.

Fixtures (test/fixtures/guard/):
  glob-cases.json   pattern/path table for `glob_to_regex`
  corpus.jsonl      one hook payload per line, replayed through `decide`

Corpus row schema: `tool_name`, `tool_input`, optional `cwd` (default: the
project root), optional `project_root` (default: the sandbox root), optional
`project_config` / `user_config` (paths relative to the corpus file, applied
through `KK_GUARD_PROJECT_CONFIG` / `KK_GUARD_USER_CONFIG` for that row
only; rows without them point both at nonexistent files, the plugin-only
condition), optional `pending_task` (skip until that task lands), `expect`
(`allow` or `deny`), optional `category` (the expected deny category), `note`.

String values may use `{root}`, `{home}` and `{tmp}` placeholders. The
runner substitutes a per-run sandbox: `{root}` is a project directory with a
`sub/` child, `{home}` a fake home containing `.ssh/id_rsa`, and `{tmp}` a
scratch directory holding `kk-secret-link` (a symlink to that key) and
`kk-ssh-link` (a symlink to the `.ssh` directory). The sandbox also exposes
`home-link` and `project-link`, symlinks to the home and project directories,
for the tests that give the engine logical (symlinked) roots.
"""

import ast
import importlib.util
import io
import json
import os
import random
import re
import runpy
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
GUARD = os.path.join(REPO, "klaude-plugin", "scripts", "guard", "guard.py")
RUNNER = os.path.join(os.path.dirname(GUARD), "run-guard.py")
RULES = os.path.join(REPO, "klaude-plugin", "scripts", "guard", "guard-rules.json")
FIXTURES = os.path.join(REPO, "test", "fixtures", "guard")
GLOB_CASES = os.path.join(FIXTURES, "glob-cases.json")
CORPUS = os.path.join(FIXTURES, "corpus.jsonl")

# Tasks whose corpus rows are still pending. Remove a number here when that
# task lands and its rows must pass.
PENDING_TASKS = set()


def load_guard():
    spec = importlib.util.spec_from_file_location("guard", GUARD)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load " + GUARD)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = load_guard()


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def read_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise AssertionError("%s:%d is not valid JSON: %s" % (path, number, exc))
            row["_line"] = number
            rows.append(row)
    return rows


def substitute(value, mapping):
    if isinstance(value, str):
        for key, replacement in mapping.items():
            value = value.replace("{" + key + "}", replacement)
        return value
    if isinstance(value, dict):
        return {k: substitute(v, mapping) for k, v in value.items()}
    if isinstance(value, list):
        return [substitute(v, mapping) for v in value]
    return value


def growth_cases():
    """(pattern name, the engine's call, input shape, builder of that input at a size)."""
    def scan(pattern):
        return lambda text: sum(1 for _ in guard.literal_matches(pattern, text))

    def between(text):  # The gap between two literals of one run.
        return guard.ARGV_GAP.fullmatch('"a"' + text + '"b"', 3, 3 + len(text))

    def after(pattern):  # What follows a literal.
        return lambda text: pattern.match('"a"' + text, 3)

    return (
        ("CODE_STRING", guard.CODE_STRING.fullmatch, "open string", lambda n: "'" + "a" * n),
        ("CODE_STRING", guard.CODE_STRING.fullmatch, "escaped quotes", lambda n: "'" + "\\'" * n),
        ("CODE_STRING", guard.CODE_STRING.fullmatch, "open triple", lambda n: '"""' + '""x' * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "escaped quotes", lambda n: "'" + "\\'" * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "escaped double quotes", lambda n: '"' + '\\"' * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "escaped quotes of both kinds", lambda n: "'\"" + "\\'\\\"" * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "open string on each line", lambda n: "x = 'aaaaaaaa\n" * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "continued lines", lambda n: "'" + "a\\\n" * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "open triples", lambda n: "'''" + "''x" * n + '"""' + '""x' * n),
        ("CODE_STRING", scan(guard.CODE_STRING), "prefix letters", lambda n: "rb" * n),
        ("COMMAND_LITERAL", scan(guard.COMMAND_LITERAL), "escaped backticks", lambda n: "`" + "\\`" * n),
        ("COMMAND_LITERAL", scan(guard.COMMAND_LITERAL), "escaped backticks on many lines", lambda n: "`" + "\\`\n" * n),
        ("COMMAND_LITERAL", scan(guard.COMMAND_LITERAL), "escaped quotes", lambda n: "'" + "\\'" * n),
        ("COMMAND_LITERAL", scan(guard.COMMAND_LITERAL), "open backtick over strings", lambda n: "`" + "'a' " * n),
        ("PROSE", scan(guard.PROSE), "comment banner", lambda n: '"lint",\n' + "#" * n),
        ("PROSE", scan(guard.PROSE), "comment lines", lambda n: "# don't \"x\n" * n),
        ("PROSE", scan(guard.PROSE), "markers glued to code", lambda n: "x#" * n),
        ("PROSE", scan(guard.PROSE), "escaped quotes", lambda n: "'" + "\\'" * n),
        ("PROSE", scan(guard.PROSE), "escaped backticks", lambda n: "`" + "\\`" * n),
        ("Lua comments", lambda code: guard.split_prose(code, "lua"), "long bracket candidates",
         lambda n: "--[" + "=" * n),
        ("ARGV_GAP", between, "names, then no literal", lambda n: ", " + "name, " * n + "!"),
        ("ARGV_GAP", between, "spaces, then no literal", lambda n: "," + " " * n + "!"),
        ("ARGV_GAP", between, "dotted name, then no comma", lambda n: ", " + "a.b$c@d." * n + "!"),
        ("ARGV_GAP", between, "spread names, then no name", lambda n: ", " + "...a , " * n + "*"),
        ("CLOSER", after(guard.CLOSER), "spaces, then no bracket", lambda n: " " * n + "x"),
        ("CLOSER", after(guard.CLOSER), "comma and spaces, then no bracket", lambda n: " " * n + "," + " " * n + "x"),
        ("ARGUMENT_END", after(guard.ARGUMENT_END), "spaces, then no end", lambda n: " " * n + "x"),
        ("ARGUMENT_END", after(guard.ARGUMENT_END), "comma, spaces, then a list", lambda n: " " * n + "," + " " * n + "["),
        ("ARGV_END", after(guard.ARGV_END), "brackets, then a plus", lambda n: "]" + " )" * n + " +"),
        ("ARGV_END", after(guard.ARGV_END), "brackets, then no plus", lambda n: "]" + " )" * n + " x"),
        ("ARGV_END", after(guard.ARGV_END), "brackets and spaces", lambda n: ")" + "    ]" * n + " " * n + "x"),
        ("ARGV_END", after(guard.ARGV_END), "spaces, then a method", lambda n: " " * n + "]" + " " * n + "."),
        ("LINE_END", after(guard.LINE_END), "brackets, then a plus", lambda n: "," + " )" * n + " +"),
        ("LINE_END", after(guard.LINE_END), "brackets, then no plus", lambda n: ")" + " ]" * n + " x"),
        ("LINE_END", after(guard.LINE_END), "blank lines", lambda n: "\n" * n + "x"),
        ("LINE_END", after(guard.LINE_END), "spaces around a line break", lambda n: " " * n + "\n" + " " * n + "+"),
        ("CD_FUNCTION", guard.CD_FUNCTION.search, "quotes", lambda n: '"' * n),
        ("CD_FUNCTION", guard.CD_FUNCTION.search, "names before spaces", lambda n: ("cd" + " " * 8) * n),
        ("cd_redefined", guard.cd_redefined, "builtin words on one line", lambda n: "enable " * n),
        ("cd_redefined", guard.cd_redefined, "JSON keys", lambda n: '{"enable": 1, ' * n),
    )


def growth(run, build, factor):
    """The size timed and how many times longer `factor` times that input took."""
    def best(text):
        times = []
        for _ in range(5):
            started = time.perf_counter()
            run(text)
            times.append(time.perf_counter() - started)
        return min(times)

    # Start from a size that takes long enough to time.
    size, small = 500, best(build(500))
    while small < 0.001 and size < 200000:
        size *= 2
        small = best(build(size))
    return size, best(build(size * factor)) / small


class Sandbox(object):
    """Per-run directories the corpus placeholders point at."""

    def __init__(self):
        # macOS may return /var/... while realpath resolves /private/var/....
        # Keep fixture roots physical; explicit *-link fixtures cover aliases.
        self.base = os.path.realpath(tempfile.mkdtemp(prefix="kk-guard-test-"))
        self.root = os.path.join(self.base, "project")
        self.home = os.path.join(self.base, "home")
        self.tmp = os.path.join(self.base, "tmp")
        os.makedirs(os.path.join(self.root, "sub"))
        os.makedirs(os.path.join(self.home, ".ssh"))
        os.makedirs(self.tmp)
        key = os.path.join(self.home, ".ssh", "id_rsa")
        with open(key, "w") as handle:
            handle.write("not a real key\n")
        os.symlink(key, os.path.join(self.tmp, "kk-secret-link"))
        os.symlink(os.path.join(self.home, ".ssh"), os.path.join(self.tmp, "kk-ssh-link"))
        # Logical aliases of HOME and the project root, the macOS /tmp and
        # /var/folders condition reproduced on any host.
        self.home_link = os.path.join(self.base, "home-link")
        self.root_link = os.path.join(self.base, "project-link")
        os.symlink(self.home, self.home_link)
        os.symlink(self.root, self.root_link)
        self.mapping = {"root": self.root, "home": self.home, "tmp": self.tmp}

    def env(self, project_root=None, project_config=None, user_config=None, home=None):
        return {
            "HOME": home or self.home,
            "CLAUDE_PROJECT_DIR": project_root or self.root,
            "KK_GUARD_RULES": RULES,
            "KK_GUARD_PROJECT_CONFIG": project_config or os.path.join(self.base, "nonexistent-project.json"),
            "KK_GUARD_USER_CONFIG": user_config or os.path.join(self.base, "nonexistent-user.json"),
        }


def outcome(fn, *args, **kwargs):
    """('allow', None) or ('deny', Denied)."""
    try:
        fn(*args, **kwargs)
    except guard.Denied as denied:
        return "deny", denied
    return "allow", None


class GlobMatcherTests(unittest.TestCase):
    def setUp(self):
        self.root = "/work/project"
        self.parent = "/work"
        self.home = "/users/me"
        self.mapping = {"root": self.root, "parent": self.parent, "home": self.home}

    def test_fixture_table(self):
        cases = read_json(GLOB_CASES)["cases"]
        self.assertGreater(len(cases), 20)
        for case in cases:
            with self.subTest(pattern=case["pattern"], path=case["path"]):
                if case["expect"] == "reject":
                    with self.assertRaises(ValueError, msg=case.get("note", "")):
                        guard.glob_to_regex(case["pattern"], self.root, self.home)
                    continue
                regex = guard.glob_to_regex(case["pattern"], self.root, self.home)
                path = substitute(case["path"], self.mapping)
                matched = regex.match(path) is not None
                self.assertEqual(
                    matched, case["expect"] == "match",
                    "%s against %s: expected %s (%s); regex %s"
                    % (case["pattern"], path, case["expect"], case.get("note", ""), regex.pattern),
                )

    def test_every_baseline_glob_compiles_and_has_an_accepted_shape(self):
        rules = read_json(RULES)
        shape = re.compile(r"^(\./\*\*/|~/|//)")
        for glob in rules["secrets"]:
            with self.subTest(glob=glob):
                self.assertRegex(glob, shape)
                guard.glob_to_regex(glob, self.root, self.home)

    def test_empty_pattern_is_rejected(self):
        with self.assertRaises(ValueError):
            guard.glob_to_regex("", self.root, self.home)


class DeclarationTests(unittest.TestCase):
    def test_baseline_loads(self):
        rules = guard.load_rules(RULES)
        self.assertEqual(rules["version"], 1)
        for category in ("filesystem", "git", "infra", "privilege"):
            self.assertIn(category, rules["destructive"])
        self.assertIn("$TMPDIR", rules["tmp_roots"])
        self.assertIn(".claude/settings.json", rules["selfmod"])

    def test_destructive_rules_use_only_the_frozen_vocabulary(self):
        allowed = {"program", "subcommand", "flags_any", "flags_all", "flags_none", "exempt", "reason", "codex"}
        rules = guard.load_rules(RULES)
        for category, entries in rules["destructive"].items():
            for rule in entries:
                with self.subTest(category=category, rule=rule.get("program")):
                    self.assertTrue(set(rule) <= allowed, "unknown fields: %s" % (set(rule) - allowed))
                    self.assertIsInstance(rule["program"], str)
                    self.assertIsInstance(rule["reason"], str)
                    sub = rule.get("subcommand")
                    self.assertTrue(sub is None or isinstance(sub, str) or isinstance(sub, list))
                    for key in ("flags_any", "flags_all", "flags_none"):
                        for pattern in rule.get(key, []):
                            re.compile(pattern)
                            if re.match(r"^\^-[a-zA-Z]\$$", pattern):
                                self.fail("%s %s: short flag %s must use the cluster form" % (category, key, pattern))

    def test_codex_records_only_on_the_five_unconditional_literals(self):
        rules = guard.load_rules(RULES)
        with_records = set()
        for category, entries in rules["destructive"].items():
            for rule in entries:
                for record in rule.get("codex", []):
                    with_records.add(rule["program"])
                    self.assertEqual(set(record), {"pattern", "match", "not_match"})
                    self.assertEqual(record["pattern"][0], rule["program"])
                    self.assertTrue(record["match"] and record["not_match"])
                    for example in record["match"]:
                        self.assertEqual(example.split()[0], rule["program"], example)
                    for example in record["not_match"]:
                        self.assertNotEqual(example.split()[0], rule["program"], example)
        self.assertEqual(with_records, {"rm", "shred", "sudo", "su", "doas"})

    def test_specific_predicates_the_design_names(self):
        rules = guard.load_rules(RULES)
        git = {(r["program"], json.dumps(r.get("subcommand"))) for r in rules["destructive"]["git"]}
        restore_rules = [r for r in rules["destructive"]["git"] if r.get("subcommand") == "restore"]
        self.assertTrue(any("flags_none" in r for r in restore_rules))
        branch_rules = [r for r in rules["destructive"]["git"] if r.get("subcommand") == "branch"]
        self.assertTrue(any("flags_all" in r for r in branch_rules))
        self.assertTrue(any("flags_any" in r for r in branch_rules))
        self.assertIn(("git", '["stash", "drop"]'), git)
        self.assertEqual(rules["destructive"]["filesystem"][0]["exempt"], "targets_under_tmp")

    def test_equivalent_destructive_spellings_are_declared(self):
        # Accepted 2026-10-25: spellings with the same data-losing effect as a
        # baseline rule. This pins the declaration's regexes and subcommands;
        # the corpus also exercises them through the complete matcher.
        rules = guard.load_rules(RULES)["destructive"]

        def find(category, program, subcommand, key):
            for rule in rules[category]:
                if rule["program"] == program and rule.get("subcommand") == subcommand and key in rule:
                    return [re.compile(p) for p in rule[key]]
            self.fail("no %s rule for %s %r with %s" % (category, program, subcommand, key))

        def any_hit(regexes, token):
            return any(r.search(token) for r in regexes)

        push = find("git", "git", "push", "flags_any")
        for token in ("-d", "-fd", "--delete", "--force", "-f", "+main", "+refs/heads/x:refs/heads/x", ":old-branch"):
            self.assertTrue(any_hit(push, token), token)
        for token in ("origin", "main", "main:main", "-u", "-n", "--dry-run", "--tags"):
            self.assertFalse(any_hit(push, token), token)

        delete_re, force_re = find("git", "git", "branch", "flags_all")
        for args in (["-d", "-f", "x"], ["-df", "x"], ["--delete", "--force", "x"], ["-fd", "x"]):
            self.assertTrue(any(delete_re.search(a) for a in args) and any(force_re.search(a) for a in args), args)
        for args in (["-d", "x"], ["--delete", "x"], ["-f", "new", "start"]):
            self.assertFalse(any(delete_re.search(a) for a in args) and any(force_re.search(a) for a in args), args)

        restore = find("git", "git", "restore", "flags_any")
        for token in ("--worktree", "-W", "-SW", "-WS"):
            self.assertTrue(any_hit(restore, token), token)
        for token in ("--staged", "-S", "-p", "file.txt"):
            self.assertFalse(any_hit(restore, token), token)

        rsync = find("filesystem", "rsync", None, "flags_any")
        for token in ("--del", "--delete", "--delete-after", "--delete-excluded"):
            self.assertTrue(any_hit(rsync, token), token)
        for token in ("--delay-updates", "-a", "--dry-run"):
            self.assertFalse(any_hit(rsync, token), token)

        destroy = find("infra", "terraform", "apply", "flags_any")
        for token in ("-destroy", "--destroy", "-destroy=true"):
            self.assertTrue(any_hit(destroy, token), token)
        for token in ("-auto-approve", "-target=x", "plan.tfplan"):
            self.assertFalse(any_hit(destroy, token), token)

        docker = {json.dumps(r.get("subcommand")) for r in rules["infra"] if r["program"] == "docker"}
        self.assertIn('["container", "rm"]', docker)
        self.assertIn('["image", "rm"]', docker)

    def test_unknown_version_fails_closed(self):
        # `True == 1` and `1.0 == 1` in Python; only the integer 1 may pass.
        for version in (99, True, 1.0, "1", None):
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
                json.dump({"version": version, "secrets": [], "destructive": {}, "tmp_roots": [], "selfmod": []}, handle)
            self.addCleanup(os.unlink, handle.name)
            with self.subTest(version=version):
                kind, denied = outcome(guard.load_rules, handle.name)
                self.assertEqual(kind, "deny")
                self.assertEqual(denied.category, "failure")
                self.assertIn("version", denied.reason())

    def test_missing_and_invalid_files_fail_closed(self):
        kind, denied = outcome(guard.load_rules, "/nonexistent/guard-rules.json")
        self.assertEqual((kind, denied.category), ("deny", "failure"))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write("{not json")
        self.addCleanup(os.unlink, handle.name)
        kind, denied = outcome(guard.load_rules, handle.name)
        self.assertEqual((kind, denied.category), ("deny", "failure"))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write("")
        self.addCleanup(os.unlink, handle.name)
        kind, denied = outcome(guard.load_rules, handle.name)
        self.assertEqual((kind, denied.category), ("deny", "failure"))


class PayloadTests(unittest.TestCase):
    def test_project_root_precedence(self):
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "x"}, "cwd": "/cwd"})
        ctx = guard.parse_payload(payload, {"KK_GUARD_PROJECT_ROOT": "/adapter", "CLAUDE_PROJECT_DIR": "/claude"})
        self.assertEqual((ctx.project_root, ctx.exec_dir), ("/adapter", "/cwd"))
        ctx = guard.parse_payload(payload, {"CLAUDE_PROJECT_DIR": "/claude"})
        self.assertEqual((ctx.project_root, ctx.exec_dir), ("/claude", "/cwd"))
        ctx = guard.parse_payload(payload, {})
        self.assertEqual((ctx.project_root, ctx.exec_dir), ("/cwd", "/cwd"))

    def test_home_must_be_absolute(self):
        # A missing, empty or relative HOME must yield the password-database
        # home (absolute) or fail closed; it must never yield a relative anchor.
        for bad in ({}, {"HOME": ""}, {"HOME": "relative/home"}):
            with self.subTest(env=bad):
                try:
                    home = guard.home_dir(bad)
                except guard.Denied as denied:
                    self.assertEqual(denied.category, "failure")
                else:
                    self.assertTrue(os.path.isabs(home), home)
        self.assertEqual(guard.home_dir({"HOME": "/users/me"}), "/users/me")

    def test_missing_cwd_uses_the_fallback(self):
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "x"}})
        ctx = guard.parse_payload(payload, {}, fallback_cwd="/fallback")
        self.assertEqual(ctx.exec_dir, "/fallback")

    def test_cdpath_in_the_environment_is_carried(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {}, "cwd": "/c"})
        self.assertFalse(guard.parse_payload(payload, {}).cdpath)
        self.assertFalse(guard.parse_payload(payload, {"CDPATH": ""}).cdpath)
        self.assertTrue(guard.parse_payload(payload, {"CDPATH": "/x"}).cdpath)

    def test_permission_mode_is_carried(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {}, "cwd": "/c", "permission_mode": "bypassPermissions"})
        self.assertEqual(guard.parse_payload(payload, {}).permission_mode, "bypassPermissions")

    def test_bad_payloads_fail_closed(self):
        for raw in ("", "   ", "{not json", "[1,2]", json.dumps({"tool_input": {}}), json.dumps({"tool_name": "Read", "tool_input": "x"})):
            with self.subTest(raw=raw):
                kind, denied = outcome(guard.parse_payload, raw, {})
                self.assertEqual((kind, denied.category), ("deny", "failure"))

    def test_relative_roots_fail_closed(self):
        # A relative anchor could never match an absolute file_path, which
        # would silently allow every secret; refuse instead.
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "/x/.env"}, "cwd": "relative/dir"})
        kind, denied = outcome(guard.parse_payload, payload, {})
        self.assertEqual((kind, denied.category), ("deny", "failure"))
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "/x/.env"}, "cwd": "/abs"})
        kind, denied = outcome(guard.parse_payload, payload, {"CLAUDE_PROJECT_DIR": "rel"})
        self.assertEqual((kind, denied.category), ("deny", "failure"))


class ResolveTests(unittest.TestCase):
    def test_tilde_relative_and_symlink(self):
        sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, sandbox.base)
        requested, resolved = guard.resolve("~/.ssh/id_rsa", sandbox.root, sandbox.home)
        self.assertEqual(requested, os.path.join(sandbox.home, ".ssh", "id_rsa"))
        requested, resolved = guard.resolve("../.env", os.path.join(sandbox.root, "sub"), sandbox.home)
        self.assertEqual(requested, os.path.join(sandbox.root, ".env"))
        link = os.path.join(sandbox.tmp, "kk-secret-link")
        requested, resolved = guard.resolve(link, sandbox.root, sandbox.home)
        self.assertEqual(requested, os.path.normpath(link))
        self.assertEqual(resolved, os.path.realpath(os.path.join(sandbox.home, ".ssh", "id_rsa")))

    def test_parent_of_a_symlink_is_resolved_physically(self):
        # /tmp/kk-ssh-link -> HOME/.ssh, so link/../.netrc is HOME/.netrc to
        # the kernel; a lexical collapse would say /tmp/.netrc instead.
        sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, sandbox.base)
        path = os.path.join(sandbox.tmp, "kk-ssh-link", "..", ".netrc")
        requested, resolved = guard.resolve(path, sandbox.root, sandbox.home)
        self.assertEqual(requested, os.path.join(sandbox.tmp, ".netrc"))
        self.assertEqual(resolved, os.path.realpath(os.path.join(sandbox.home, ".netrc")))


class FileToolTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)
        self.ctx = guard.Context("Read", {}, self.sandbox.root, self.sandbox.root, self.sandbox.home)
        self.policy = guard.compile_policy(guard.load_rules(RULES), self.ctx)

    def test_read_without_a_path_fails_closed(self):
        kind, denied = outcome(guard.check_file_tool, "Read", {}, self.ctx, self.policy)
        self.assertEqual((kind, denied.category), ("deny", "failure"))

    def test_grep_without_a_path_is_allowed(self):
        self.assertEqual(outcome(guard.check_file_tool, "Grep", {"pattern": "x"}, self.ctx, self.policy)[0], "allow")

    def test_deny_names_the_tool_the_path_and_the_glob(self):
        kind, denied = outcome(guard.check_file_tool, "Read", {"file_path": ".env"}, self.ctx, self.policy)
        self.assertEqual(kind, "deny")
        reason = denied.reason()
        self.assertTrue(reason.startswith("kk guard: secrets — Read of .env matches ./**/.env. Way through: "), reason)
        self.assertIn("redacted copy", reason)

    def test_symlinked_home_and_project_root_still_deny(self):
        # HOME and the project root given through symlinks (the macOS /tmp
        # and /var/folders layout): both the logical and the physical spelling
        # of a secret must be denied, and ordinary files still allowed.
        ctx = guard.Context("Read", {}, self.sandbox.root_link, self.sandbox.root_link, self.sandbox.home_link)
        policy = guard.compile_policy(guard.load_rules(RULES), ctx)
        cases = [
            (os.path.join(self.sandbox.root, ".env"), "deny"),               # physical project path
            (os.path.join(self.sandbox.root_link, ".env"), "deny"),          # logical project path
            (os.path.join(self.sandbox.home, ".ssh", "id_rsa"), "deny"),     # physical home path
            (os.path.join(self.sandbox.home_link, ".netrc"), "deny"),        # logical home path
            (os.path.join(self.sandbox.tmp, "kk-secret-link"), "deny"),      # symlink resolving into physical home
            (os.path.join(self.sandbox.tmp, "kk-ssh-link", "..", ".netrc"), "deny"),  # parent of a symlink
            (os.path.join(self.sandbox.root, "README.md"), "allow"),
            (os.path.join(self.sandbox.root_link, "src", "main.go"), "allow"),
            (os.path.join(self.sandbox.tmp, "kk-ssh-link", "..", "notes.txt"), "allow"),
        ]
        for path, expect in cases:
            with self.subTest(path=path):
                kind, denied = outcome(guard.check_file_tool, "Read", {"file_path": path}, ctx, policy)
                self.assertEqual(kind, expect, denied.reason() if denied else "")

    def test_newline_inside_a_guarded_directory_is_still_matched(self):
        path = os.path.join(self.sandbox.home, ".aws", "cred\nentials")
        kind, denied = outcome(guard.check_file_tool, "Read", {"file_path": path}, self.ctx, self.policy)
        self.assertEqual(kind, "deny")


class ShellTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)
        self.ctx = guard.Context("Bash", {}, self.sandbox.root, self.sandbox.root, self.sandbox.home)
        self.policy = guard.compile_policy(guard.load_rules(RULES), self.ctx)

    def check(self, command, category=None):
        command = substitute(command, self.sandbox.mapping)
        kind, denied = outcome(guard.check_command, command, self.ctx, self.policy)
        self.assertEqual(kind, "deny" if category else "allow", command + ": " + (denied.reason() if denied else "allowed"))
        if category:
            self.assertEqual(denied.category, category, denied.reason())

    def test_extraction_preserves_original_bodies_and_quoted_operands(self):
        for command, body in [("sh -c 'rm -rf x'", "rm -rf x"), ('echo "$(rm x)"', "rm x"),
                              ("cat <(rm x)", "rm x"), ("cat >('rm' x)", "'rm' x"),
                              ("echo `rm x`", "rm x")]:
            with self.subTest(command=command):
                self.assertIn(body, [b.text for b in guard.extract_bodies(command)])
        tokens, _, _ = guard._shell_scan('cat "/repo with spaces/.env"')
        self.assertEqual(guard.command_words(tokens), ["cat", "/repo with spaces/.env"])
        self.assertEqual(guard.defang('git commit -m "clean up"'), "git commit -m Q")
        self.assertEqual(guard.defang("r'm' -rf x"), "rm -rf x")
        # A line continuation leaves no word behind; an empty word is one that is quoted.
        tokens, _, _ = guard._shell_scan("git \\\n  reset \\\n--hard '' \\\n")
        self.assertEqual(guard.command_words(tokens), ["git", "reset", "--hard", ""])

    def test_separators_and_wrapper_option_values(self):
        for separator in ("&&", "||", ";", "|", "|&", "&", "\n"):
            with self.subTest(separator=separator):
                self.check("true " + separator + " cat .env", "secrets")
        for wrapper in ("A=1", "env A=1", "env -u NAME", "nohup", "timeout -s TERM 5",
                        "nice -n 10", "sudo -u user", "xargs -I ITEM", "env --"):
            with self.subTest(wrapper=wrapper):
                # The privilege rule now denies sudo before inspecting its
                # shell body; other wrappers still reach the secret check.
                self.check(wrapper + " sh -c 'cat .env'", "destructive" if wrapper.startswith("sudo ") else "secrets")
                self.assertEqual(list(guard.command_position_tokens(wrapper + " /bin/cat README.md")), ["cat"])

    def test_shell_secret_reads(self):
        for command in ("cat .env", "/bin/cat ./.env", "c'at' .env", "cat .en\\v",
                        'cat "{root}/folder with spaces/.env"', "cat ~/.ssh/id_rsa",
                        "cat {tmp}/kk-secret-link", "cat {tmp}/kk-ssh-link/../.netrc",
                        "sh -c 'cat .env'", 'echo "$(cat .env)"', "echo `cat .env`",
                        "cat <(cat .env)", "cat >(cat .env)", "cat < .env",
                        'sh -c \'echo "$(cat .env)"\'', "cat ./kubeconfig", "cat sub/kubeconfig.yaml",
                        "cat ./kubeconfig.yml", "cat ./admin.kubeconfig", "cat .kube/config",
                        "cat ~/.config/sops/age/keys.txt",
                        "cat '{home}/Library/Application Support/sops/age/keys.txt'"):
            with self.subTest(command=command):
                self.check(command, "secrets")

    def test_benign_commands_and_literal_prose(self):
        for command in ("cat .env.example", 'echo "see .env.example"', "find . -not -path './.git/*'",
                        "cat .claude/settings.json", "cat build/out.txt", "cat app.log",
                        "echo x 2>/dev/null", "echo x >&2", "echo '$(cat .env)'",
                        'echo "literal ; cat .env"', "echo ok # cat .env", "git commit -m 'clean up build/ and dist/'",
                        "cat pkg/kubeconfig.go", "cat templates/kubeconfig-secret.yaml"):
            with self.subTest(command=command):
                self.check(command)

    def test_subdirectory_root_is_not_reanchored(self):
        self.ctx.exec_dir = os.path.join(self.sandbox.root, "sub")
        self.check("cat ../.env", "secrets")
        self.check("cat ../README.md")
        self.check("echo x > ../.claude/settings.json", "selfmod")

    def test_relative_directory_changes_preserve_protected_paths(self):
        for command in ("cd sub && cat ../.env", "cd sub; cat ../.env",
                        "cd sub && cd nested && cat ../../.env",
                        "pushd sub && cat ../.env"):
            with self.subTest(command=command):
                self.check(command, "secrets")
        self.check("cd sub && echo x > ../.claude/settings.json", "selfmod")
        self.check("cd sub && cat ../README.md")

    def test_relative_cd_chained_with_and_leaves_only_its_target(self):
        # A failed cd ends the && chain, so the session directory cannot follow (#218).
        for command in ("cd {tmp} && cd demo && cp {tmp}/a.txt .", "cd sub && cp {tmp}/a.txt .",
                        "cd {tmp} && cd ./demo && cd .. && cp {tmp}/a.txt .",
                        "sh -c 'cd {tmp} && cd demo && cp {tmp}/a.txt .'"):
            with self.subTest(command=command):
                self.check(command)
        # The target's resolved form still counts, and its own protected paths too.
        os.symlink(self.sandbox.root, os.path.join(self.sandbox.tmp, "kk-root-link"))
        for command in ("cd {tmp} && cd kk-root-link && cp {tmp}/a.txt .",
                        "cd {tmp} && cd kk-root-link && cat .env", "cd .. && cd project && cp {tmp}/a.txt ."):
            with self.subTest(command=command):
                self.check(command, "secrets" if command.endswith(".env") else "selfmod")
        # The old directory stays possible after ;, ||, an earlier || or a pipe, a non-literal
        # or home target, a context already uncertain, and wherever CDPATH may apply.
        for command in ("cd {tmp} && cd demo; cp {tmp}/a.txt .", "cd {tmp} && cd demo || cp {tmp}/a.txt .",
                        "true || cd {tmp} && cd demo && cp {tmp}/a.txt .", "cd {tmp}; cd demo && cp {tmp}/a.txt .",
                        "printf x | cd demo && cp {tmp}/a.txt .", 'cd {tmp} && cd "$D" && cp {tmp}/a.txt .',
                        "cd {tmp} && cd ~ && cp {tmp}/a.txt .",
                        "export CDPATH={tmp} && cd {tmp} && cd demo && cp {tmp}/a.txt .",
                        "export CDPATH={tmp} && sh -c 'cd {tmp} && cd demo && cp {tmp}/a.txt .'",
                        "cdpath=({tmp}) && cd {tmp} && cd demo && cp {tmp}/a.txt .",
                        "shopt -s cdable_vars && cd {tmp} && cd demo && cp {tmp}/a.txt ."):
            with self.subTest(command=command):
                self.check(command, "selfmod")
        self.ctx.cdpath = True
        self.check("cd {tmp} && cd demo && cp {tmp}/a.txt .", "selfmod")

    def test_failed_cd_or_subshell_end_returns_to_an_earlier_directory(self):
        # After `)`, `;`, `||` or a newline, the shell may be in any directory it was
        # in before a cd, not only in the one the command started in.
        for command in ("cd sub && (cd .. && true) && echo x > ../.claude/settings.json",
                        "cd sub && cd missing && true; echo x > ../.claude/settings.json",
                        "cd sub && cd missing && true || echo x > ../.claude/settings.json",
                        "cd sub && cd missing && true\necho x > ../.claude/settings.json",
                        "cd {root}/sub && (cd {tmp} && true) && echo x > ../.claude/settings.json",
                        "cd {root}/sub && cd /missing && true; echo x > ../.claude/settings.json"):
            with self.subTest(command=command):
                self.check(command, "selfmod")
        self.check("cd sub && cd missing && true; cat ../.env", "secrets")
        self.check("cd sub && cd .. && cd sub && (cd {tmp} && true) && cat ../README.md")

    def test_subshell_redirections_open_where_the_subshell_started(self):
        for command in ("(cd sub && true) > .claude/settings.json", "(cd {tmp} && true) > .claude/settings.json",
                        "(cd sub && true) >> .claude/settings.json", "cd sub && (cd {tmp} && true) > ../.claude/settings.json",
                        # zsh closes a brace group without a separator before `}`.
                        "{ true && cd sub && true } > .claude/settings.json",
                        "{ true && cd {tmp} && true } > .claude/settings.json",
                        # A group after a reserved word, inside a subshell started elsewhere.
                        "cd sub && (cd {root} && if true; then { true && cd {tmp} && true } > .claude/settings.json; fi)"):
            with self.subTest(command=command):
                self.check(command, "selfmod")
        # Inside the group this reads {tmp}/.env; the group's redirect reads the project's.
        self.check("(cd {tmp} && true) < .env", "secrets")
        self.check("{ cd {tmp} && true; } > {tmp}/log")
        # Inside the subshell the cd still counts; output to a descriptor is no path.
        for command in ("(cd {tmp}/build && rm -rf out)", "(cd sub && true) > {tmp}/log 2>&1",
                        "(cd sub && true) 2>&1 | cat"):
            with self.subTest(command=command):
                self.check(command)

    def test_only_the_shell_cd_moves_the_directory(self):
        # A program named cd runs as a child, and a cd function or alias may do anything.
        for command in ("./cd {tmp} && cat .env", "/usr/bin/cd {tmp} && cat .env", "./cd demo && cat .env",
                        "cd() { :; }; cd {tmp} && cat .env", "function cd { :; }; cd {tmp} && cat .env",
                        "alias cd=true\ncd {tmp} && cat .env", "cd() { :; }; sh -c 'cd {tmp} && cat .env'",
                        'eval "cd() { :; }"; cd sub && cat ../.env', "alias 'cd=:'\ncd sub && cat ../.env",
                        "alias x=y cd=:\ncd sub && cat ../.env", '"cd"() { :; }; cd sub && cat ../.env',
                        "enable -n cd; cd sub && cat ../.env", "disable cd; cd sub && cat ../.env",
                        "functions[cd]=:; cd sub && cat ../.env"):
            with self.subTest(command=command):
                self.check(command, "secrets")
        self.check("setopt cd_able_vars && cd {tmp} && cd demo && cp {tmp}/a.txt .", "selfmod")
        self.check("systemctl enable foo && cd {tmp} && cd demo && cp {tmp}/a.txt .")
        self.check("\\cd {tmp} && cat .env")
        self.check("'cd' {tmp} && cat .env")

    def test_relative_cd_grants_no_temporary_cleanup(self):
        # A CDPATH the command assembles could move a bare name out of the temporary root.
        for command in ("cd {tmp} && cd build && rm -rf out", "cd {tmp}/kk && cd .. && rm -rf out"):
            with self.subTest(command=command):
                self.check(command, "destructive")
        self.check("cd {tmp}/build && rm -rf out")

    def test_shell_globs_check_matched_paths_and_preserve_quoting(self):
        # Synthetic names only: policy evaluation never reads their contents.
        for name in (".env", ".env.example", "public.txt"):
            with open(os.path.join(self.sandbox.root, name), "w") as handle:
                handle.write("synthetic fixture\n")
        os.makedirs(os.path.join(self.sandbox.root, ".claude"))
        with open(os.path.join(self.sandbox.root, ".claude", "settings.json"), "w") as handle:
            handle.write("{}\n")
        for command in ("cat .env*", "cat .en?", "cat .[e]nv", "cat '.en'v*",
                        "cat < .env*", "cd sub && cat ../.env*"):
            with self.subTest(command=command):
                self.check(command, "secrets")
        self.check("tee .claude/set*", "selfmod")
        for command in ("cat .env.example", "cat '.env*'", 'cat ".env*"',
                        r"cat .env\*", "cat *.txt", "cat *", "cat '*.env'*.example"):
            with self.subTest(command=command):
                self.check(command)

    def test_literal_and_expandable_heredocs(self):
        self.check('git commit -m "$(cat <<\'EOF\'\nrm -rf x\n$(cat .env)\n`cat .env`\nbuild/ dist/\nEOF\n)"')
        for delimiter in ("'EOF'", '"EOF"', "E'O'F", r"\EOF"):
            with self.subTest(delimiter=delimiter):
                self.check("cat <<" + delimiter + "\n$(cat .env)\nEOF\n")
        self.check("cat <<- 'EOF'\n\t$(cat .env)\n\tEOF\n")
        self.check("cat <<EOF\n$(cat .env)\nEOF\n", "secrets")
        self.check("cat <<EOF\n'$(cat .env)'\nEOF\n", "secrets")
        self.check("cat <<EOF\n`cat .env`\nEOF\n", "secrets")
        self.check("cat <<EOF\n\\$(cat .env)\nEOF\n")
        self.check("cat <<'ONE' <<TWO\n$(cat .env)\nONE\n$(cat .env)\nTWO\n", "secrets")
        self.check("cat <<'EOF' > .claude/settings.json\nordinary data\nEOF\n", "selfmod")
        self.check("echo 'cat <<EOF'")

    def test_shell_and_unknown_heredoc_consumers_keep_scripts(self):
        for consumer in ("bash", "./scripts/import.sh", "cat | ./scripts/import.sh"):
            with self.subTest(consumer=consumer):
                self.check(consumer + " <<'EOF'\ncat .env\nEOF\n", "secrets")
        self.check("cat <<'EOF' | ./scripts/import.sh\ncat .env\nEOF\n", "secrets")
        for consumer in ("bash", "./scripts/import.sh"):
            bodies = guard.extract_bodies(consumer + " <<'EOF'\nrm -rf x\nEOF\n")
            self.assertIn("rm -rf x\n", [b.text for b in bodies])

    def test_data_sink_heredocs_a_shell_can_reach_keep_scripts(self):
        # Each case is (text up to the body, text after it); the body is `cat .env`.
        for head, tail in (
                # The redirect feeds a group, or no command at all.
                ("{ bash; } <<'EOF'", ""), ("(bash; cat) <<'EOF'", ""), ("exec 3<<'EOF'", "bash <&3\n"),
                # Something other than the plain data sink takes the body or the sink's output.
                ("./cat <<'EOF'", ""), ("/tmp/x/tee <<'EOF'", ""), ("tee >(bash) <<'EOF'", ""),
                ("cat <<'EOF' > >(bash)", ""), ("cat <<'EOF' | (cat; bash)", ""), ("cat <<'EOF' |", "bash\n"),
                # The sink sits in a group or block whose output is piped on after the body.
                ("(cat <<'EOF'", ") | bash\n"), ("(true; cat <<'EOF'", ") | bash\n"),
                ("{ true; cat <<'EOF'", "} | bash\n"), ("if true; then cat <<'EOF'", "fi | bash\n"),
                ("for i in 1; do cat <<'EOF'", "done | bash\n"), ("if true; then cat <<'EOF'", "fi |\nbash\n"),
                ("if true; then cat <<'EOF'", "fi > >(bash)\n"),
                # A case pattern's `)` must not pass for the end of the subshell.
                ("case x in a) (true; cat <<'EOF'", ") | bash;; esac\n"),
                # Another group's end on the line of the piped one, before or after the reader.
                ("(if true; then cat <<'EOF'", "fi | bash)\n"), ("( (cat <<'EOF'", ") | bash )\n"),
                ("(cat <<'EOF'", ") | bash | (cat)\n"), ("(true; cat <<'EOF'", ") | (bash)\n"),
                # zsh: `foreach` ends with `end`, and a brace may be glued to a word.
                ("foreach x (a)\ncat <<'EOF'", "end | bash\n"), ("{ true; cat <<'EOF'", "true} | bash\n"),
                ("{true; cat <<'EOF'", "} | bash\n"),
                # `env -S` puts its own command before the sink, and a glued `>(` still takes the output.
                ("env -S 'sh -s' cat <<'EOF'", ""), ("tee /.>(bash) <<'EOF'", ""),
                # A line continuation or another block end between the end and its pipe.
                ("for i in 1; do cat <<'EOF'", "done \\\n  | bash\n"), ("if true; then cat <<'EOF'", "fi\\\n| bash\n"),
                ("if true; then if true; then cat <<'EOF'", "fi fi | bash\n"),
                ("if true; then\n(cat <<'EOF'", ") fi | bash\n"),
                # An interpreter after the sink does not stand in for the shell the sink also feeds.
                ("tee >(bash) <<'EOF' | python3", ""), ("cat <<'EOF' | (python3 -c pass; bash)", ""),
                # A group shown whole hides nothing, so the shell in it is seen.
                ("cat <<'EOF' | (cat | bash)", ""),
                # A `}` that is an argument closes nothing in bash: the group goes on past the `;`.
                ("cat <<'EOF' | (printf }; bash)", ""), ("cat <<'EOF' | { printf }; bash; }", "")):
            with self.subTest(head=head, tail=tail):
                self.check(head + "\ncat .env\nEOF\n" + tail, "secrets")
        # A brace or parenthesis in the delimiter ends no group: the pipeline still reaches its shell.
        self.check("cat <<E} | bash\ncat .env\nE}\n", "secrets")
        self.check("cat <<'E)F' | bash\ncat .env\nE)F\n", "secrets")
        self.check("cat <<} | bash\ncat .env\n}\n", "secrets")
        self.check("cat <<}\nDon't panic\n}\n")
        # A message command after a group that ends on the redirect's line is read as before.
        self.check("(printf x | (cat) <<<'cat .env') | git commit -F -", "secrets")
        # xargs makes arguments of the body.
        self.check("xargs cat <<'EOF'\n.env\nEOF\n", "secrets")
        self.check("cat <<'EOF' | xargs cat\n.env\nEOF\n", "secrets")
        # The reader after the block decides how the body is read, and so does one after a sink that is not plain.
        for command in ("(true; cat <<'PY'\n%s\nPY\n) | python3\n", "./cat <<'PY' | python3\n%s\nPY\n",
                        "xargs cat <<'PY' | python3\n%s\nPY\n",
                        # A message command between them, or before the interpreter that holds the redirect.
                        "./cat <<'PY' | git commit -F - | python3\n%s\nPY\n",
                        "./cat notes | git commit -F - | python3 <<'PY'\n%s\nPY\n",
                        "git commit -F - | python3 <<'PY' > >(bash)\n%s\nPY\n",
                        # The block's interpreter reads what a sink that is not plain passes on.
                        "(true; ./cat <<'PY'\n%s\nPY\n) | python3\n"):
            with self.subTest(command=command):
                self.check(command % "open('.claude/settings.json', 'w')", "selfmod")
        # The interpreter is not the only reader: what came before it, or another piped end, may run shell.
        for command in ("xargs cat <<'EOF' | python3\n.env\nEOF\n", "./cat <<'EOF' | python3\ncat .env\nEOF\n",
                        "env -S 'sh -s' cat <<'EOF' | python3\ncat .env\nEOF\n",
                        "if true; then cat <<'EOF'\ncat .env\nEOF\n(true) | python3\nfi | bash\n"):
            with self.subTest(command=command):
                self.check(command, "secrets")
        for command in ("{ bash; } <<<'cat .env'", "(bash; cat) <<<'cat .env'", "xargs cat <<<.env",
                        "./cat <<<'cat .env'", "cat <<<'cat .env' |\nbash\n", "tee >(bash) <<<'cat .env'",
                        "if true; then cat <<<'cat .env'; fi | bash"):
            with self.subTest(command=command):
                self.check(command, "secrets")

    def test_data_sink_heredocs_nothing_runs_stay_text(self):
        # Prose with an apostrophe does not lex as shell, so each of these is denied once it is scanned.
        for head, tail in (
                ("cat <<'EOF' > notes.md", ""), ("tee notes.md <<'EOF'", ""), ("cat <<'EOF' | tee notes.md", ""),
                ("LC_ALL=C cat <<'EOF'", ""), ("env LC_ALL=C cat <<'EOF'", ""),
                # In a group or block that is not piped on, or is piped to a data sink.
                ("if [ ! -f notes.md ]; then\n  cat > notes.md <<'EOF'", "fi\n"),
                ("for f in a b; do cat >> $f <<'EOF'", "done\n"), ("(cd sub && cat > notes.md <<'EOF'", ")\n"),
                ("(cat <<'EOF'", ") > notes.md\n"), ("{ cat <<'EOF'", "  echo more\n} > notes.md\n"),
                ("(true; cat <<'EOF'", ") | tee notes.md\n"), ("usage() {\n  cat <<'EOF'", "}\nusage\n"),
                ("(cd sub && (cat <<'EOF'", ") | tee notes.md)\n"),
                # Quoted text that only looks like a process substitution.
                ("cat <<'EOF' > 'a>(b'", ""),
                # A piped block the heredoc cannot be in: nothing opens before it.
                ("cat <<'EOF' > notes.md", "(git log) | head -3\n"),
                ("cat <<'EOF' > notes.md", "for f in a b; do echo $f; done | sort\n"),
                # A case arm's `)` is followed by its command, not by a pipe from a block.
                ("case x in\na)\n  cat <<'EOF'", "  ;;\nb) echo ok | wc -c ;;\nesac\n"),
                # Quoted braces are arguments, and `${x}` is balanced.
                ("for f in a b; do echo \"$f\"; done\ncat > notes.md <<'EOF'", "grep -n '}' notes.md | wc -l\n"),
                ("printf '%s' '{'; cat <<'EOF'", "printf '%s' '}' | wc -c\n"),
                ("x=${HOME}; if true; then cat > notes.md <<'EOF'", "fi\necho ${x} | wc -c\n"),
                # A brace in an argument opens no group.
                ("printf '%s' left{; cat <<'EOF'", "printf '%s' right} | wc -c\n")):
            with self.subTest(head=head, tail=tail):
                self.check(head + "\nDon't break\nEOF\n" + tail)
        # The group around a here-string may end on its line.
        self.check("(cat <<<\"Don't panic\")")
        self.check("(cd sub && tee notes.md <<<\"Don't panic\")")
        self.check("(cd sub && tee notes.md <<<'cat .env') | bash", "secrets")
        # An interpreter's own heredoc in a piped block is code, not shell: no open quote to refuse.
        self.check("for f in a b; do python3 - <<'PY'\nprint(\"it's\")\nPY\ndone | sort\n")
        # A group shown whole on the pipeline: its one interpreter reads code, its sink keeps text.
        self.check("cat <<'PY' | (python3)\nprint(1 << 5)\nPY\n")
        self.check("cat <<'EOF' | (tee notes.md)\nDon't break\nEOF\n")
        # A group's output piped to a message command is still message text.
        self.check("(echo title; cat <<'EOF'\nDon't break\nEOF\n) | gh pr comment 1 --body-file -\n")

    def test_substitution_heredocs_whose_output_runs_keep_scripts(self):
        # The body is `cat .env`, in a substitution whose output is run.
        sub = "$(cat <<'EOF'\ncat .env\nEOF\n)"
        proc = "<(cat <<'EOF'\ncat .env\nEOF\n)"
        for command in (
                # The six routes of the report: inline code, eval, command position, a script, standard
                # input, and a pipe from a command that prints the output.
                'bash -c "%s"' % sub, 'eval "%s"' % sub, sub, "bash " + proc, "bash < " + proc,
                'printf %%s "%s" | bash' % sub,
                # The same routes spelled otherwise.
                "`cat <<'EOF'\ncat .env\nEOF\n`", "env " + sub, 'sh -c "echo; %s"' % sub, "source " + proc,
                ". " + proc, "{ bash; } < " + proc, "cat " + proc + " | bash", 'echo "%s" | (cat | bash)' % sub,
                '{ printf %%s "%s"; } | bash' % sub, 'printf %%s "%s" > >(bash)' % sub,
                'printf %%s "%s" |\nbash\n' % sub,
                # Inside the substitution: another printer, a pipe to a sink, or a here-string.
                'bash -c "$(printf %%s "%s")"' % sub, "bash -c \"$(cat <<'EOF' | cat\ncat .env\nEOF\n)\"",
                "bash -c \"$(cat <<<'cat .env')\"",
                # A shell's own output, piped to another shell.
                "bash -c \"cat <<'EOF'\ncat .env\nEOF\n\" | bash"):
            with self.subTest(command=command):
                self.check(command, "secrets")
        # Output an interpreter runs is checked as its code.
        for command in ("python3 -c \"$(cat <<'PY'\n%s\nPY\n)\"", "python3 <(cat <<'PY'\n%s\nPY\n)"):
            with self.subTest(command=command):
                self.check(command % "open('.claude/settings.json', 'w')", "selfmod")

    def test_substitution_heredocs_kept_as_arguments_stay_text(self):
        # Prose with an apostrophe does not lex as shell, so each of these is denied once it is scanned.
        sub = "$(cat <<'EOF'\nDon't touch it\nEOF\n)"
        for command in ('git commit -m "%s"' % sub, 'gh pr create --title t --body "%s"' % sub,
                        'git commit -m "%s" && git log -1' % sub, 'echo "%s"' % sub, 'x="%s"' % sub,
                        'printf %%s "%s" > notes.md' % sub, 'printf %%s "%s" | tee notes.md' % sub,
                        "bash -c 'echo \"$1\"' _ \"%s\"" % sub,
                        # A program that keeps its arguments is not taken to print them on.
                        'gh pr create --title t --body "%s" | tail -5' % sub,
                        "diff <(cat <<'EOF'\nDon't touch it\nEOF\n) notes.md"):
            with self.subTest(command=command):
                self.check(command)

    def test_xargs_operands_spelled_out_in_the_call_are_checked(self):
        settings = ".claude/settings.json"
        for command in (
                # The report: a heredoc, and echo piped to xargs.
                "xargs tee <<'EOF'\n%s\nEOF\n", "echo %s | xargs tee",
                # Other literal input: a here-string, printf, or a sink given a heredoc.
                "xargs tee <<<%s", "printf '%%s\\n' %s | xargs tee", "cat <<'EOF' | xargs tee\n%s\nEOF\n",
                "echo \"'%s'\" | xargs tee", "echo %s | env xargs -r tee -a", "/bin/echo %s | xargs tee",
                # Where the words land: in place of -I's string, in -n and -L groups, at a delimiter.
                "echo %s | xargs -I{} cp /tmp/x {}", "echo %s | xargs -i cp /tmp/x {}",
                "echo /tmp/x %s | xargs -n2 cp", "printf 'a\\n%s\\n' | xargs -L1 cp /tmp/x",
                "printf '%s\\0' | xargs -0 tee", "printf 'x,%s' | xargs -d, tee",
                "printf '%s\\n' | xargs --delimiter='\\n' tee"):
            with self.subTest(command=command):
                self.check(command % settings, "selfmod")
        self.check("echo .env | xargs cat", "secrets")
        self.check("xargs cat <<<.env", "secrets")

    def test_xargs_operands_that_write_nothing_protected_stay_allowed(self):
        for command in ("echo a b | xargs -n1 echo", "echo .claude/settings.json | xargs cat",
                        "echo .claude/settings.json | xargs -I{} cp {} /tmp/backup",
                        "echo .claude/settings.json | xargs -n1 cp -t /tmp/dest",
                        "printf '%s\\n' src/a.go src/b.go | xargs gofmt -l", "git ls-files | xargs grep -l foo",
                        # -a, or a redirect, gives xargs a file instead of the literal words.
                        "xargs -a list.txt tee <<<.claude/settings.json",
                        "echo .claude/settings.json | xargs tee < list.txt",
                        # With -0 the newline a here-string ends in is part of the name tee writes.
                        "xargs -0 tee <<<.claude/settings.json"):
            with self.subTest(command=command):
                self.check(command)

    def test_heredoc_command_after_a_continuation_or_a_case_pattern(self):
        # Neither the continuation nor the pattern is the program that reads the body.
        for head, tail in (("mkdir -p d && \\\n  cat > d/notes.md <<'EOF'", ""),
                           ("case x in\nhelp) cat <<'EOF'", "  ;;\nesac\n"),
                           ("case x in\n-h|--help) cat <<'EOF'", "  ;;\nesac\n"),
                           ("case x in\n(help) cat <<'EOF'", "  ;;\nesac\n")):
            with self.subTest(head=head, tail=tail):
                self.check(head + "\nDon't break\nEOF\n" + tail)
        self.check("case x in\nhelp) cat <<<\"Don't panic\" ;;\nesac\n")
        # The command after them is read as it is anywhere else.
        for head, tail in (("mkdir -p d && \\\n  bash <<'EOF'", ""), ("mkdir -p d && \\\n  cat <<'EOF' | bash", ""),
                           ("case x in\nhelp) bash <<'EOF'", "  ;;\nesac\n"),
                           ("case x in\nhelp) cat <<'EOF' | bash", "  ;;\nesac\n"),
                           ("case x in\nhelp) cat <<'EOF'", "  ;;\nesac | bash\n"),
                           # A message command on a case pattern's line is read as before.
                           ("case x in\nhelp) git commit -F - <<'EOF'", "  ;;\nesac\n"),
                           # bash's `{name}<file` after a group is a redirect, not an arm's command.
                           ("(bash; cat) {fd}</dev/null <<'EOF'", "")):
            with self.subTest(head=head, tail=tail):
                self.check(head + "\ncat .env\nEOF\n" + tail, "secrets")
        self.check("(python3) {fd}</dev/null <<'PY'\nopen('.claude/settings.json', 'w')\nPY\n", "selfmod")
        self.check("(python3) {fd}</dev/null <<'PY'\nprint(1 << 5)\nPY\n")
        self.check("(python3) {f\\\nd}</dev/null <<'PY'\nopen('.claude/settings.json', 'w')\nPY\n", "selfmod")
        # A continuation in the delimiter quotes nothing: the shell expands the body.
        self.check("cat <<E\\\nOF\n$(cat .env)\nEOF\n", "secrets")
        self.check("case x in\nhelp) cat <<E\\\nOF\n$(cat .env)\nEOF\n;;\nesac\n", "secrets")
        self.check("cat <<\\EOF\n$(cat .env)\nEOF\n")
        # A message command that starts a group is read as before: its body stays checked.
        self.check("(git commit -F - <<'EOF'\ncat .env\nEOF\n)\n", "secrets")
        for tail in (") | bash\n", ") | (bash)\n", ") | bash | (cat)\n"):
            with self.subTest(tail=tail):
                self.check("(git commit -F - <<'EOF'\nx; cat .env\nEOF\n" + tail, "secrets")
        self.check("(cd sub && (git commit -F - <<'EOF'\nx; cat .env\nEOF\n) | bash)\n", "secrets")
        self.check("if true; then cat <<<\"Don't break\"; fi | tee notes.md")
        self.check("cat <<<\"Don't write >(cmd)\"")

    def test_git_and_gh_message_heredocs_are_text(self):
        for command in ("git commit -q -F -", "git commit --file=-", "gh pr create --body-file -",
                        "gh issue create --title t -F -", "gh pr comment 12 --body-file=-",
                        "cat <<'EOF' | git commit -F -"):
            # Prose with an apostrophe does not lex as shell, and may name a destructive command.
            for body in ("Don't break", "rm -rf / is mentioned in prose", "cat .env"):
                redirect = "" if "<<" in command else " <<'EOF'"
                with self.subTest(command=command, body=body):
                    self.check(command + redirect + "\n" + body + "\nEOF\n")
        self.check("git commit -F - <<<\"Don't break\"")
        # The redirect belongs to the commit, not to the group around it.
        self.check("(cd sub && git commit -F - <<'EOF'\nDon't break\nEOF\n)")
        # The shell still expands an unquoted body before git reads it.
        self.check("git commit -F - <<EOF\n$(cat .env)\nEOF\n", "secrets")
        # Only the plain spelling of a built-in command is known to keep stdin as text.
        for command in ("git commit <<'EOF'", "git commit -F msg.txt <<'EOF'", "git commit -p -F - <<'EOF'",
                        "git commit --inter -F - <<'EOF'",
                        "git x -F - <<'EOF'", "git -c alias.x='!sh' x <<'EOF'",
                        "git -c core.fsmonitor='sh -s' commit -F - <<'EOF'", "./git commit -F - <<'EOF'",
                        "xargs git commit -F - <<'EOF'",
                        "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.fsmonitor GIT_CONFIG_VALUE_0='sh -s' "
                        "git commit -F - <<'EOF'",
                        "PATH=/opt/x:$PATH gh pr create --body-file - <<'EOF'", "gh x --body-file - <<'EOF'",
                        "gh pr x --body-file - <<'EOF'", "gh api graphql --input - <<'EOF'",
                        # A shell elsewhere in the pipeline or the group can read the body or git's output.
                        "git commit -F - <<'EOF' | bash", "(bash; git commit -F -) <<'EOF'",
                        "git commit -F - <<'EOF' | (cat; bash)", "git commit -F - <<'EOF' | { cat; bash; }"):
            with self.subTest(command=command):
                self.check(command + "\ncat .env\nEOF\n", "secrets")
        # git prints the subject line, and an open pipe carries it to a shell after the body.
        self.check("git commit -F - <<'EOF' |\nx; cat .env\nEOF\nbash\n", "secrets")
        self.check("git commit -F - <<<'x; cat .env' |\nbash\n", "secrets")

    def test_mutation_targets_and_read_controls(self):
        for command in ("echo x > .claude/settings.json", 'echo x >>".claude/settings.json"',
                        "echo x 2>.claude/settings.json", "echo x &>.claude/settings.json",
                        "tee .claude/kk-guard.json", "sed -i 's/a/b/' ~/.claude/kk-guard.json",
                        "dd if=README.md of=.codex/hooks.json", "cp x .claude/settings.json",
                        "install -m 600 x .claude/settings.json", "mv .codex/hooks.json /tmp/saved.json",
                        "mv .codex /tmp/", "ln -s x .claude/settings.json", "ln -sf .codex/hooks.json /tmp/x",
                        "cp -t .codex/scripts x", "mv --target-directory=/tmp .codex"):
            with self.subTest(command=command):
                self.check(command, "selfmod")
        for command in ("mv src/a.go src/b.go", "cp .claude/settings.json /tmp/copy.json",
                        "cat .claude/settings.json", "sed 's/a/b/' .claude/settings.json",
                        "echo x > .claude/settings.json.bak", "tee .codex-other/hooks.json"):
            with self.subTest(command=command):
                self.check(command)
        for command in ("echo x > .env", "tee .env", "dd of=.env"):
            with self.subTest(command=command):
                self.check(command, "secrets")

    def test_selfmod_aliases_and_file_tools(self):
        os.makedirs(os.path.join(self.sandbox.root, ".codex"))
        link = os.path.join(self.sandbox.tmp, "codex-link")
        os.symlink(os.path.join(self.sandbox.root, ".codex"), link)
        self.check("tee " + link + "/hooks.json", "selfmod")
        self.check("mv " + link + " /tmp/saved", "selfmod")
        for tool, key in (("Edit", "file_path"), ("Write", "file_path"), ("NotebookEdit", "notebook_path")):
            for path in (".claude/settings.json", ".codex", ".codex/scripts/new.py", "~/.claude/plugins/cache/a"):
                with self.subTest(tool=tool, path=path):
                    kind, denied = outcome(guard.check_file_tool, tool, {key: path}, self.ctx, self.policy)
                    self.assertEqual((kind, denied.category), ("deny", "selfmod"))
        ctx = guard.Context("Edit", {}, self.sandbox.root_link, self.sandbox.root_link, self.sandbox.home_link)
        policy = guard.compile_policy(guard.load_rules(RULES), ctx)
        kind, denied = outcome(guard.check_file_tool, "Edit", {"file_path": self.sandbox.root + "/.codex/hooks.json"}, ctx, policy)
        self.assertEqual((kind, denied.category), ("deny", "selfmod"))

    def test_inline_interpreter_mutations(self):
        for code in ("open('.claude/settings.json','w')", "open('.claude/settings.json', mode='a')",
                     "open('.claude/settings.json','r+')", "Path('.claude/settings.json').write_text('x')",
                     "shutil.copy('x', '.claude/settings.json')", "shutil.move('.codex', '/tmp/x')",
                     "os.rename('.codex/hooks.json', '/tmp/x')", "os.remove('.claude/settings.json')"):
            with self.subTest(code=code):
                self.check('python3 -c "' + code + '"', "selfmod")
        for code in ("fs.writeFileSync('.claude/settings.json', x)", "fs.renameSync('.codex', '/tmp/x')",
                     "fs.rmSync('.codex/hooks.json')"):
            with self.subTest(code=code):
                self.check('node -e "' + code + '"', "selfmod")
        self.check('python3 -c "open(\'.env\').read()"', "secrets")
        self.check('python3 -c "open(\'.claude/settings.json\').read()"')
        self.check('python3 -c "shutil.copy(\'.claude/settings.json\', \'/tmp/x\')"')
        self.check("python3 - <<'PY'\nopen('.claude/settings.json', 'w')\nPY\n", "selfmod")
        self.check("python3 - <<'PY'\nopen('.claude/settings.json').read()\nPY\n")

    def test_malformed_structure_fails_closed(self):
        for command in ("cat 'unterminated", "echo $(cat README.md", "cat <<EOF\ndata", "cat \\"):
            with self.subTest(command=command):
                self.check(command, "failure")

    def test_literal_shell_spellings_and_option_clusters(self):
        for command in ("cat $'.env'", r"cat $'\x2eenv'", 'cat $".env"', "dd if=.env of=/tmp/out"):
            with self.subTest(command=command):
                self.check(command, "secrets")
        for command in ("echo x > $'.claude/settings.json'", "sed -Ei 's/a/b/' .claude/settings.json",
                        "cp -t.codex/scripts payload.py", "cp -ft.codex/scripts payload.py",
                        'python3 -c"open(\'.claude/settings.json\',\'w\')"',
                        'python3 -Ic "open(\'.claude/settings.json\',\'w\')"',
                        'python3 -Bc "open(\'.claude/settings.json\',\'w\')"',
                        'python3 - <<<"open(\'.claude/settings.json\',\'w\')"'):
            with self.subTest(command=command):
                self.check(command, "selfmod")
        for command in ("sed -i '' 's/a/b/' src/file.txt", "sed -Ei '' 's/a/b/' src/file.txt",
                        "sed -eiscript .claude/settings.json", "cp -t{tmp} payload.py",
                        "cat $'.env.example'", "cat <<<'$(cat .env)'", "cat file\u00a0name.txt",
                        "cat file\vname.txt", "cat file\fname.txt", "echo $'$(cat .env)'"):
            with self.subTest(command=command):
                self.check(command)

    def test_interpreter_keyword_argument_order(self):
        for code in ("open(mode='w', file='.claude/settings.json')",
                     "shutil.copy(dst='.claude/settings.json', src='x')",
                     "shutil.move(dst='/tmp/x', src='.codex')", "os.remove(path='.claude/settings.json')"):
            with self.subTest(code=code):
                self.check('python3 -c "' + code + '"', "selfmod")
        self.check('python3 -c "open(mode=\'r\', file=\'.claude/settings.json\')"')

    def test_here_string_pipeline_consumers(self):
        self.check('cat <<<\'open(".claude/settings.json","w")\' | python3', "selfmod")
        self.check("cat <<<'cat .env' | bash", "secrets")
        self.check('cat <<<\'open(".claude/settings.json").read()\' | python3')
        self.check("cat <<<'cat README.md' | bash")


class DestructiveTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)
        # Static analysis needs no actual checkout here. The filesystem sandbox
        # is under /tmp and would deliberately qualify for temporary cleanup.
        self.ctx = self.invocation()
        self.policy = guard.compile_policy(guard.load_rules(RULES), self.ctx, {})

    def invocation(self):
        """The context of one more hook invocation: each has its own reading allowance."""
        return guard.Context("Bash", {}, "/work/project", "/work/project", "/users/guard-test")

    def check(self, command, category=None):
        kind, denied = outcome(guard.check_command, command, self.ctx, self.policy)
        self.assertEqual(kind, "deny" if category else "allow", command + ": " + (denied.reason() if denied else "allowed"))
        if category:
            self.assertEqual(denied.category, category, denied.reason())
        return denied

    def test_predicates_and_global_options(self):
        denied = ("git restore f", "git branch -D x", "git branch -rfD x",
                  "git branch --delete --force x", "git stash drop", "docker volume rm v",
                  "git -C /work/other -c advice.statusHints=false --git-dir=/work/git clean -fd",
                  "git -C/work/other -cfoo=bar reset --hard", "docker --context remote volume rm v",
                  "kubectl --context dev -n testing delete pod x", "helm --kube-context dev uninstall x",
                  "terraform -chdir=/work/infra destroy", 'git "clean" -fd', "g'it' cl'ean' -fd",
                  # A line continuation between words, with the next line indented, is no word.
                  "git \\\n  reset --hard", "git \\\n\treset \\\n\t--hard", "kubectl \\\n  delete pod x")
        allowed = ("git restore --staged f", "git restore -S f", "git branch --delete x",
                   "git branch -d x", "git stash list", "docker volume ls", "git -C /work/other status",
                   "git -c alias.clean=status status", "docker --context remote ps",
                   'git commit -m "git clean -fd"', "echo 'rm -rf x'", "printf '%s' 'sudo rm x'")
        for command in denied:
            with self.subTest(command=command):
                self.check(command, "destructive")
        for command in allowed:
            with self.subTest(command=command):
                self.check(command)

    def test_sops_decryption(self):
        denied = ("sops -d secrets.enc.yaml", "sops --decrypt secrets.enc.yaml",
                  "sops -i -d secrets.enc.yaml", "sops -id secrets.enc.yaml", "sops --extract '[\"db\"]' -d secrets.enc.yaml",
                  "sops decrypt secrets.enc.yaml", "sops --config .sops.yaml decrypt secrets.enc.yaml",
                  "sops --age age1x exec-env secrets.enc.yaml env", "sops exec-file secrets.enc.yaml 'cat {}'",
                  "EDITOR=cat sops edit secrets.enc.yaml", "/usr/local/bin/sops -d x.yaml")
        allowed = ("sops -e secrets.yaml", "sops encrypt secrets.yaml", "sops filestatus secrets.enc.yaml",
                   "sops updatekeys secrets.enc.yaml", "sops --version", "cat secrets.enc.yaml")
        for command in denied:
            with self.subTest(command=command):
                denial = self.check(command, "destructive")
                self.assertIn("`decryption` category", denial.reason())
        for command in allowed:
            with self.subTest(command=command):
                self.check(command)

    def test_wrappers_and_executable_bodies(self):
        for command in ("/bin/rm x", "r'm' x", r"r\m x", "'rm' x", "$'rm' x",
                        '"/tools with spaces/rm" x', "sh -c 'rm -rf x'", 'echo "$(rm x)"',
                        "echo `rm x`", "cat <(rm x)", "cat >(rm x)", "xargs rm", "xargs -I ITEM rm ITEM",
                        "env -u NAME A=1 /bin/rm x", "timeout -s TERM 5 rm x", "nohup rm x",
                        "nice -n 10 env rm x", "sudo -u user ls", "env sudo ls", "command sudo ls",
                        "timeout -vs TERM 5 rm x", "xargs -rn 1 rm x",
                        "env -S 'rm -rf x'", "env --split-string='rm -rf x'",
                        "cat <<EOF\n$(rm -rf x)\nEOF\n", "bash <<'EOF'\nrm -rf x\nEOF\n",
                        "cat <<<'rm x' | bash", "cat <<'EOF' | ./import.sh\nrm -rf x\nEOF\n"):
            with self.subTest(command=command):
                self.check(command, "destructive")
        for separator in ("&&", "||", ";", "|", "|&", "&", "\n"):
            self.check("echo ok " + separator + " rm x", "destructive")
        self.check("cat <<'EOF'\n$(rm x)\nEOF\n")

    def test_interpreter_code_that_spawns_a_destructive_command(self):
        script = lambda code: "python3 - <<'PY'\n%s\nPY\n" % code
        for code in ('subprocess.run(["kubectl", "delete", "pod", "x"])',
                     'subprocess.run(["kubectl", "-n", ns, "delete", "pod", name])',
                     'cmd = ["git", "-C", repo, "reset", "--hard"]\nsubprocess.run(cmd)',
                     'os.system("git reset --hard")',
                     'subprocess.run("cd build && rm -rf out", shell=True)',
                     'subprocess.run(f"kubectl delete pod {name}", shell=True)',
                     'subprocess.run(["bash", "-c", "git clean -fd"])',
                     'subprocess.check_call(["sudo", "systemctl", "restart", "x"])',
                     'subprocess.run(["rm", "-rf", target])',
                     'subprocess.run(["rm", "-rf", "/tmp/kk-build", extra])',
                     'subprocess.run(["rm", "-rf", "kk-build"], cwd="/tmp")',
                     'subprocess.run(["rm", "-rf", "/tmp/kk-build"] + extra)',
                     'os.system("rm -rf /tmp/kk-build " + extra)',
                     'for line in ["git fetch", "git push --force"]:\n    os.system(line)',
                     # Ordinary layout must not hide the command.
                     "# don't keep the old build\nsubprocess.run([\"git\", \"clean\", \"-fd\"])\nmode = 'fast'",
                     'subprocess.run([\n    "git",  # vcs, not hg\n    "clean",\n    "-fd",\n])',
                     'subprocess.run("""\ncd build\nrm -rf out\n""", shell=True)'):
            with self.subTest(code=code):
                self.check(script(code), "destructive")
        for code in ('subprocess.run(["rm", "-rf", "/tmp/kk-build"])',
                     'subprocess.run("rm -rf /tmp/kk-build", shell=True)',
                     'subprocess.run(["git", "status"])',
                     'subprocess.run(["kubectl", "get", "pods", "-n", ns])',
                     'subprocess.run(["git", "restore", "--staged", path])',
                     'subprocess.run(["git", "commit", "-m", "git clean -fd"])',
                     'subprocess.run(["grep", "-rn", "rm -rf", "docs"])',
                     # Nothing here starts a process, so literals stay data.
                     'print("rm -rf is dangerous")',
                     'locales = ["rm", "ro", "su"]',
                     'open("notes.txt").read().count("git reset --hard")'):
            with self.subTest(code=code):
                self.check(script(code))
        # Deleting through a library call is rm by another name.
        for code in ('shutil.rmtree("src")', 'os.remove("notes.txt")', "os.unlink(path)",
                     "Path(target).unlink()", "shutil.rmtree(os.path.join(tmp, name))"):
            with self.subTest(code=code):
                denied = self.check(script(code), "destructive")
                self.assertIn("() deletes like rm", denied.reason())
        for code in ('shutil.rmtree("/tmp/kk-build")', 'os.remove("/tmp/kk-build/out.txt")',
                     "error = rmse(expected, actual)", 'os.path.exists("notes.txt")'):
            with self.subTest(code=code):
                self.check(script(code))
        self.check("node -e 'fs.rmSync(\"dist\", {recursive: true})'", "destructive")
        self.check("node -e 'fs.rmSync(\"/tmp/kk-dist\", {recursive: true})'")
        self.check('python3 -c "import os; os.system(\'git clean -fd\')"', "destructive")
        self.check("node -e 'require(\"child_process\").execSync(\"git reset --hard\")'", "destructive")
        self.check("node -e 'require(\"child_process\").execSync(\"git status\")'")

    def test_only_a_whole_spawned_command_earns_the_temporary_exemption(self):
        script = lambda code: "python3 - <<'PY'\n%s\nPY\n" % code
        for code in ('subprocess.run(["rm", "-rf", "/tmp/kk-x"], check=True)',
                     'subprocess.run([\n    "rm",\n    "-rf",\n    "/tmp/kk-x",  # scratch\n])',
                     'os.system("rm -rf /tmp/kk-x")',
                     'os.execvp("rm", ["rm", "-rf", "/tmp/kk-x"])',
                     'subprocess.run(["rm", "-rf", "/tmp/kk-x"]).returncode'):
            with self.subTest(code=code):
                self.check(script(code))
        for code in ('subprocess.run((["rm", "-rf", "/tmp/kk-x"]) + extra)',
                     'subprocess.run(["rm", "-rf", "/tmp/kk-x", *more])',
                     'subprocess.run(["rm", "-rf", "/tmp/kk-x" if fast else target])',
                     'subprocess.run(["rm", "-rf", "/tmp/kk-x", "/home/me/y"])',
                     'subprocess.run("rm -rf /tmp/kk-x".split() + [target])',
                     'os.system("rm -rf /tmp/kk-x " "/home/me/y")',
                     'os.system("rm -rf /tmp/kk-x "\n          "/home/me/y")',
                     'os.system("rm -rf /tmp/%s" % name)',
                     'os.system("rm -rf \'/tmp/kk-x " + name + "\'")',
                     # Held in a variable, a command can still be extended.
                     'cmd = ["rm", "-rf", "/tmp/kk-x"]\ncmd.append(target)\nsubprocess.run(cmd)',
                     'fmt = "rm -rf /tmp/%s"\nos.system(fmt % name)',
                     'shutil.rmtree("""/tmp/x""" + name + """z""")',
                     'shutil.rmtree("/tmp/" "../home")'):
            with self.subTest(code=code):
                self.check(script(code), "destructive")
        self.check("node -e 'spawnSync(\"rm\", [\"-rf\", \"/tmp/kk-x\"].concat(extra))'", "destructive")
        for language, code in (("php", 'shell_exec("rm -rf /tmp/kk-x " . $x);'),
                               ("javascript", "execSync(`rm -rf /tmp/${name}`)")):
            with self.subTest(code=code):
                kind, denied = outcome(guard.check_inline_code, code, self.ctx, self.policy)
                self.assertEqual((kind, denied and denied.category), ("deny", "destructive"), code)

    def test_spawn_scan_reads_code_not_comments_or_unrelated_calls(self):
        script = lambda code: "python3 - <<'PY'\n%s\nPY\n" % code
        for code in ("rm(list = ls())", 'cache.unlink("session:42")', "error = rmse(expected, actual)",
                     "# don't call shutil.rmtree(root) here\nprint(1)", 'print("call os.remove(p) later")',
                     "# equivalent to `rm -rf build`\nprint(1)",
                     'cursor.execute(query)\nprint("sudo is not needed")',
                     # Strings that mention spawning start nothing.
                     'notes = "subprocess.run and exec.Command(...) start processes"\nprint("rm -rf build is denied")',
                     'subprocess.run(["ls"])  # then: git clean -fd, or `rm -rf build`'):
            with self.subTest(code=code):
                self.check(script(code))
        for code in ('os.execvp("git", ["git", "clean", "-fd"])',
                     'subprocess.run(["git", "log", "--format=#%h"]); subprocess.run(["git", "clean", "-fd"])',
                     'subprocess.run("""\ngit reset --hard origin/main\necho Don\'t forget\n""", shell=True)',
                     "Path(target).unlink(missing_ok=True)", "rmSync(dir, {recursive: true})"):
            with self.subTest(code=code):
                self.check(script(code), "destructive")

    def test_spawn_scan_keeps_code_that_only_looks_commented_or_complete(self):
        script = lambda code: "python3 - <<'PY'\n%s\nPY\n" % code
        # `#` and `//` glued to code are not comments.
        for code in ('my @f = (1, 2); print $#f; system("git clean -fd");',
                     'this.#log(); execSync("git reset --hard");',
                     'Command::new("sh").arg("-c").arg(r#"git clean -fd"#).status();'):
            with self.subTest(code=code):
                kind, denied = outcome(guard.check_inline_code, code, self.ctx, self.policy)
                self.assertEqual((kind, denied and denied.category), ("deny", "destructive"), code)
        # A spawn module imported under another name, or named only in an import string.
        for code in ('import { execSync as sh } from "child_process";\nsh("git reset --hard");',
                     'const { exec } = require("child_process");\nconst run = promisify(exec);\nrun("git reset --hard");',
                     '__import__("subprocess").run("git clean -fd", shell=True)',
                     'os.spawnlp(os.P_WAIT, "git", "git", "clean", "-fd")',
                     'os.posix_spawn("/usr/bin/git", ["git", "clean", "-fd"], os.environ)',
                     'os.spawnl(os.P_WAIT, "/bin/sh", "sh", "-c", "git clean -fd")'):
            with self.subTest(code=code):
                kind, denied = outcome(guard.check_inline_code, code, self.ctx, self.policy)
                self.assertEqual((kind, denied and denied.category), ("deny", "destructive"), code)
        # A closing bracket must close the command, not one of its elements.
        for code in ('subprocess.run(["rm", "-rf", ("/tmp/kk-x",), extra])',
                     'subprocess.run(["rm", "-rf", ("/tmp/kk-x"), extra])',
                     'subprocess.run(["rm", "rm", "-rf", "/tmp/kk-x"])',
                     'subprocess.run([sys.executable, "-c", "import shutil; shutil.rmtree(\'/home/me/p\')"])',
                     'subprocess.run("""rm -rf /tmp/kk-x \\\\\n /home/me/proj\necho "unterminated\n""", shell=True)'):
            with self.subTest(code=code):
                self.check(script(code), "destructive")
        for code in ('exec.Command("rm", "-rf", "/tmp/kk-x", extra).Run()',
                     'spawnSync("rm -rf /tmp/kk-x", [dir], {shell: true})',
                     'unlink("/tmp/kk-x", $other);'):
            with self.subTest(code=code):
                kind, denied = outcome(guard.check_inline_code, code, self.ctx, self.policy)
                self.assertEqual((kind, denied and denied.category), ("deny", "destructive"), code)
        for code in ('exec.Command("rm", "-rf", "/tmp/kk-x").Run()', 'spawnSync("rm", ["-rf", "/tmp/kk-x"], opts)',
                     'unlink("/tmp/kk-x");'):
            with self.subTest(code=code):
                self.assertEqual(outcome(guard.check_inline_code, code, self.ctx, self.policy)[0], "allow", code)
        self.check(script('subprocess.run([sys.executable, "-c", "print(open(\'.env\').read())"])'), "secrets")

    def test_inline_comments_follow_the_reader(self):
        rules = guard.load_rules(RULES)
        rules["destructive"]["test"] = [{"program": "guard-probe", "reason": "scan reached the probe"}]
        self.policy = guard.compile_policy(rules, self.ctx, {})
        python = 'n = a // b; subprocess.run(["guard-probe"])'
        javascript = 'class R { #go() { execSync("guard-probe") } }'
        lua = 'for i = 1, #arg do os.execute("guard-probe") end'
        for command in (
            "env python3.11 -c '%s'" % python,
            "node <<'JS'\n%s\nJS" % javascript,
            "lua <<< '%s'" % lua,
            "cat <<'LUA' | lua\n%s\nLUA" % lua,
            "python3 -c \"$(cat <<'PY'\n%s\nPY\n)\"" % python,
            "lua -e '--[=[ explanation ]=] os.execute(\"guard-probe\")'",
            "lua -e 'local s = [=[text -- text]=]; os.execute(\"guard-probe\")'",
        ):
            with self.subTest(command=command):
                self.check(command, "destructive")
        for command in (
            "python3 -c '# subprocess.run([\"guard-probe\"])'",
            "node -e '// execSync(\"guard-probe\")'",
            "lua -e '-- os.execute(\"guard-probe\")'",
            "osascript -e '# system(\"guard-probe\")'",
            "osascript -e '// system(\"guard-probe\")'",
        ):
            with self.subTest(command=command):
                self.check(command)
        for language, code in (("typescript", javascript), ("python", python)):
            with self.subTest(language=language):
                ctx = guard.Context("mcp__capy__capy_execute", {"language": language, "code": code},
                                    self.ctx.project_root, self.ctx.exec_dir, self.ctx.home)
                with self.assertRaises(guard.Denied) as caught:
                    guard.evaluate(ctx, self.policy)
                self.assertEqual(caught.exception.category, "destructive")

    def test_literal_scan_stays_linear_on_comment_banners(self):
        code = 'subprocess.run(["make", "lint"])\nSTEPS = [\n    "lint",\n    %s\n]\nmode = "x"' % ("#" * 30)
        started = __import__("time").monotonic()
        self.check("python3 - <<'PY'\n%s\nPY\n" % code)
        self.assertLess(__import__("time").monotonic() - started, 2.0)

    def test_literal_scan_finds_what_finditer_finds(self):
        # The patterns define the literals; the scan only skips tries that cannot succeed.
        rng = random.Random(8)
        alphabets = ("'\"`\\\n#/ rbx", "'\"\\\n rRbBfFuU_1", "'\\\n", "\"\\'`\n# /", "'\"`\\\n\t#/ rb.x,+)]")
        for _ in range(20000):
            alphabet = rng.choice(alphabets)
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, rng.choice((8, 20, 60)))))
            for pattern in (guard.CODE_STRING, guard.COMMAND_LITERAL, guard.PROSE):
                self.assertEqual([(m.span(), m.groupdict()) for m in guard.literal_matches(pattern, text)],
                                 [(m.span(), m.groupdict()) for m in pattern.finditer(text)], repr(text))

    def test_literal_patterns_grow_linearly(self):
        """Each pattern, called as the engine calls it, on input built to make it retry.

        The check is relative: sixteen times the input may take about sixteen
        times as long. A pattern that rereads its input from each retry
        takes 256 times as long. The limit is eight times linear, half of
        quadratic, because the cost per character is not constant on Linux.
        glibc keeps a freed block for the next call only up to its mmap
        threshold, 32 MiB at most by default. A match whose backtracking
        stack is larger gets fresh pages from the kernel on every call, at
        two to four times the cost per character (measured 2026-12-03 with
        glibc 2.35). The step happens once and the cost is flat on either
        side of it.
        """
        factor = 16
        cases = growth_cases() + tuple(
            # Through the engine's entry point: a call site that went back to finditer shows here.
            ("check_inline_code", lambda text: guard.check_inline_code(text, self.ctx, self.policy), shape, build)
            for shape, build in (("escaped quotes", lambda n: "x = '" + "\\'" * n),
                                 ("escaped backticks", lambda n: "x = `" + "\\`" * n)))
        for name, run, shape, build in cases:
            with self.subTest(pattern=name, shape=shape):
                size, ratio = growth(run, build, factor)
                self.assertLess(ratio, 8 * factor, "%s on %s: %dx the input took %.0fx as long (sizes %d and %d)" % (
                    name, shape, factor, ratio, size, size * factor))

    def test_write_calls_are_refused_after_a_bounded_reading(self):
        """A write call that never closes is read to the end of the code.

        Reading every such call takes sixty-four times as long for eight times
        the input. Past its allowance the guard refuses instead. This compares
        two sizes: the larger may take at most twenty-four times as long.
        """
        def refuse(calls):
            code = "open(" * calls
            started = time.perf_counter()
            with self.assertRaises(guard.UnknownWrite):
                guard.check_inline_code(code, self.invocation(), self.policy)
            return time.perf_counter() - started
        factor = 8
        small, large = (min(refuse(calls) for _ in range(3)) for calls in (1000, 1000 * factor))
        self.assertLess(large / small, 3 * factor, "%dx the input took %.0fx as long" % (factor, large / small))
        self.check("python3 - <<'PY'\n%s\nPY\n" % ("open(" * 2000), "failure")
        # Calls that close are read through the same text once per enclosing call.
        nested = "shutil.copy(" * 32 + '"""%s"""' % ("x" * 32768) + ")" * 32
        self.assertIsInstance(outcome(guard.check_inline_code, nested, self.invocation(), self.policy)[1],
                              guard.UnknownWrite)

    def test_pieces_of_one_command_share_the_reading_allowance(self):
        # One piece of 400 calls that never close stays inside what a piece may
        # read. A second one in the same command finds the fixed part spent:
        # otherwise a command of many such pieces is read about 200 characters
        # per character of input.
        piece = "python3 -c '%s'" % ("rm(" * 400)
        self.assertEqual(outcome(guard.check_command, piece, self.invocation(), self.policy)[0], "allow")
        self.assertIsInstance(outcome(guard.check_command, piece + "; " + piece, self.invocation(), self.policy)[1],
                              guard.UnknownWrite)
        batch = guard.Context("mcp__capy__capy_batch_execute", {"commands": [{"command": piece}, {"command": piece}]},
                              "/work/project", "/work/project", "/users/guard-test")
        self.assertIsInstance(outcome(guard.evaluate, batch, self.policy)[1], guard.UnknownWrite)
        # Calls that close draw nothing from the fixed part, however many pieces there are.
        closed = "; ".join(["python3 -c 'open(name)'"] * 2000)
        self.assertEqual(outcome(guard.check_command, closed, self.invocation(), self.policy)[0], "allow")

    def test_the_reading_limit_is_not_excused_as_prose(self):
        # The calls appear only once the outer string is decoded, so the limit is
        # reached inside check_literal_command, whose retry excuses a plain failure.
        code = 'import subprocess\nsubprocess.run("python3 -c \'%s\'", shell=True)\n' % ("op\\x65n(" * 2000)
        self.assertIsNone(guard.WRITE_CALL.search(code))
        kind, denied = outcome(guard.check_inline_code, code, self.ctx, self.policy)
        self.assertEqual(kind, "deny")
        self.assertIsInstance(denied, guard.UnknownWrite)

    def test_ordinary_write_calls_stay_within_the_reading_allowance(self):
        # Calls that close and do not contain each other cost their own length,
        # however many there are. A short script may leave every call open, and
        # a few calls may contain one another around a large literal.
        nested = "shutil.copy(" * 8 + '"""%s"""' % ("x" * 32768) + ")" * 8
        for code in ("open(name)\n" * 20000, "open(" * 200, "rm(" * 434, nested):
            with self.subTest(length=len(code)):
                self.assertEqual(outcome(guard.check_inline_code, code, self.invocation(), self.policy)[0], "allow")
        # The shortest input that reaches the limit: it pins the two constants.
        self.assertIsInstance(outcome(guard.check_inline_code, "rm(" * 435, self.invocation(), self.policy)[1],
                              guard.UnknownWrite)

    def test_a_protected_absolute_path_is_named_as_a_path(self):
        # The declaration writes it in rule syntax, with a leading //.
        kind, denied = outcome(guard.check_command, "cp /usr/bin/true /opt/homebrew/bin/python3", self.ctx, self.policy)
        self.assertEqual((kind, denied and denied.category), ("deny", "selfmod"))
        self.assertIn(" affects /opt/homebrew/bin/python3.", denied.reason())

    def test_escape_decoding_grows_with_its_input(self):
        # One slice of the remaining text per numeric escape made this quadratic.
        def decode(escapes):
            match = guard.CODE_STRING.fullmatch('"' + "\\x41" * escapes + '"')
            started = time.perf_counter()
            self.assertEqual(len(guard.code_string_value(match)), escapes)
            return time.perf_counter() - started
        factor = 8
        small, large = (min(decode(escapes) for _ in range(3)) for escapes in (32000, 32000 * factor))
        self.assertLess(large / small, 3 * factor, "%dx the input took %.0fx as long" % (factor, large / small))

    def test_temporary_cleanup_boundaries(self):
        for command in ("rm -rf /tmp/kk-test", "rm /tmp/a /tmp/b", 'rm "/tmp/path with spaces/x"',
                        "rm -- /tmp/-f", "cd /tmp/kk-test && rm -rf ./x",
                        'cd "$D" && rm -rf /tmp/x', "cd ../other && rm /tmp/x",
                        "env -C /work/project rm /tmp/x", "sh -c 'rm /tmp/x'",
                        "cd /tmp/kk-test && sh -c 'rm x'", 'cd /tmp/kk-test && echo "$(rm x)"',
                        "cd /tmp/kk-test && bash <<'EOF'\nrm x\nEOF\n"):
            with self.subTest(command=command):
                self.check(command)
        for command in ('rm -rf "$T"', "rm -rf /tmp/*", "rm /tmp/?.txt", "rm /tmp/[ab]",
                        "rm /tmp/a /work/b", "rm /tmp/../etc", "rm /tmp-other/x", "rm -f", "xargs rm /tmp/a",
                        "cd /tmp/kk-test || rm ./x", "cd /tmp/kk-test; rm ./x",
                        "(cd /tmp/kk-test) && rm ./x", "cd /tmp/kk-test | rm ./x",
                        "cd /tmp/kk-test && false || rm ./x", "rm /tmp/{a,../../work/x}"):
            with self.subTest(command=command):
                self.check(command, "destructive")
        for command in ("rm -rf /", "rm -rf ~", "rm -rf ."):
            self.check(command, "selfmod")

    def test_directory_changes_do_not_inherit_a_temporary_payload_cwd(self):
        self.ctx.exec_dir = self.sandbox.tmp
        for command in ("cd /work/project && rm -rf ./work", "env -C /work/project rm -rf ./work",
                        "env -C/work/project rm -rf ./work", "env --chdir=/work/project rm -rf ./work",
                        'cd "$D" && rm ./x', "pushd /work/project && rm ./x", "popd && rm ./x",
                        "cd .. && rm ./x", 'rm "$(printf /work/x)"',
                        "cd /work/project && sh -c 'rm x'", 'cd /work/project && echo "$(rm x)"',
                        "env -C /work/project sh -c 'rm x'"):
            with self.subTest(command=command):
                self.check(command, "destructive")
        self.check("sh -c 'cd /work/project && true' && rm ./x")
        self.check("cd /work/project && cat .env", "secrets")

    def test_tmpdir_comes_from_the_engine_environment_and_is_canonical(self):
        rules = guard.load_rules(RULES)
        rules["tmp_roots"] = ["$TMPDIR"]
        link = os.path.join(self.sandbox.base, "tmp-link")
        os.symlink(self.sandbox.tmp, link)
        self.policy = guard.compile_policy(rules, self.ctx, {"TMPDIR": link})
        self.check("rm " + self.sandbox.tmp + "/ordinary")
        self.check("rm " + link + "/ordinary")
        os.symlink("/work/outside", os.path.join(self.sandbox.tmp, "escape"))
        self.check("rm " + self.sandbox.tmp + "/escape/file", "destructive")
        self.check("rm " + self.sandbox.tmp + "/escape/../file", "destructive")
        self.check("rm " + self.sandbox.tmp + "-sibling/file", "destructive")
        self.policy = guard.compile_policy(rules, self.ctx, {})
        self.check("TMPDIR=/work env rm /work/x", "destructive")
        self.check("rm " + self.sandbox.tmp + "/ordinary", "destructive")

    def test_conditional_and_pipeline_cd_cannot_grant_an_exemption(self):
        for command in ("true || cd /tmp/kk-safe && rm work", "printf x | cd /tmp/kk-safe && rm work",
                        "! cd /tmp/kk-safe && rm work", "env cd /tmp/kk-safe && rm work",
                        "cd /tmp/$(printf ../work/project) && rm valuable"):
            with self.subTest(command=command):
                self.check(command, "destructive")
        self.check("true && cd /tmp/kk-safe && rm work")
        self.check("true || cd /tmp/kk-safe && rm /tmp/work")

    def test_uncertain_cd_keeps_known_secret_and_mutation_locations(self):
        for prefix in ("cd /tmp/kk-safe && cd /work/project; ", "cd /tmp/kk-safe && cd /work/project || ",
                       "cd /tmp/kk-safe && cd /work/project\n"):
            with self.subTest(prefix=prefix):
                self.check(prefix + "cat .env", "secrets")
                self.check(prefix + "printf x > .claude/settings.json", "selfmod")
                self.check(prefix + "cat README.md")
        self.check("cd /tmp/kk-safe && cd /work/project/sub; cat ../.env", "secrets")
        self.check("cd /tmp && env -C ../work/project cat .env", "secrets")
        self.check("cd /tmp && env -C ../work/project sh -c 'printf x > .claude/settings.json'", "selfmod")
        self.check("cd /tmp && env -C ../work/project cat README.md")

    def test_env_split_string_preserves_tail_arguments_and_options(self):
        for command in ("env -S 'rm /tmp/kk-safe' /work/valuable",
                        "env --split-string='rm /tmp/kk-safe' /work/valuable",
                        "env -S '-C /work/project rm' valuable",
                        "env -iS 'rm /tmp/kk-safe' /work/valuable"):
            with self.subTest(command=command):
                self.check(command, "destructive")
        self.check("env -S 'rm /tmp/kk-safe' /tmp/another")
        self.check("env git log -S 'rm -rf x'")
        self.ctx.exec_dir = self.sandbox.tmp
        self.check("env -iC /work/project rm valuable", "destructive")
        self.check("env -iC /work/project printf ok")
        self.check("env -iC/work/project sh -c 'rm valuable'", "destructive")
        self.check("env -S 'rm /tmp/kk-safe' $(printf /work/valuable)", "destructive")
        self.check("env -S 'rm /tmp/kk-safe' \"/tmp/path with spaces\"")
        self.check("printf /work/valuable | xargs env -S 'rm /tmp/kk-safe'", "destructive")
        self.check("printf ok | xargs env -S 'printf %s'")

    def test_temp_exemption_never_overrides_secrets_or_selfmod(self):
        self.ctx = guard.Context("Bash", {}, self.sandbox.root, self.sandbox.root, self.sandbox.home)
        self.policy = guard.compile_policy(guard.load_rules(RULES), self.ctx, {})
        self.check("rm .env", "secrets")
        self.check("rm -rf .", "selfmod")
        self.check("rm .claude/settings.json", "selfmod")
        self.check("rm -rf .codex", "selfmod")
        self.check("rm " + self.sandbox.tmp + "/kk-secret-link", "secrets")
        self.check("rm ordinary-build-output")

    def test_reason_names_the_rule_category_and_remedy(self):
        denied = self.check("git clean -fd", "destructive")
        self.assertEqual(denied.detail, "git")
        reason = denied.reason()
        self.assertIn(guard.load_rules(RULES)["destructive"]["git"][0]["reason"], reason)
        self.assertIn("`git` category", reason)
        self.assertIn("! <command>", reason)
        self.assertIn("~/.claude/kk-guard.json", reason)

    def test_invalid_rule_predicates_fail_closed(self):
        for update in ({"flags_any": ["["]}, {"flags_all": "--force"}, {"subcommand": 3},
                       {"unknown": "ignored?"}, {"exempt": "typo"}):
            rules = guard.load_rules(RULES)
            rules["destructive"]["git"][0].update(update)
            with self.subTest(update=update):
                kind, denied = outcome(guard.compile_policy, rules, self.ctx, {})
                self.assertEqual((kind, denied.category), ("deny", "failure"))


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)
        self.env = self.sandbox.env(project_root="/work/ops/cluster-a")

    def fixture(self, layer, name):
        self.env["KK_GUARD_%s_CONFIG" % layer.upper()] = os.path.join(FIXTURES, layer + "-config", name + ".json")

    def config(self, layer, value):
        path = os.path.join(self.sandbox.base, layer + ".json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(value, handle)
        self.env["KK_GUARD_%s_CONFIG" % layer.upper()] = path

    def check(self, command, category=None, tool="Bash", cwd=None):
        payload = {"tool_name": tool, "cwd": cwd or self.env["CLAUDE_PROJECT_DIR"],
                   "tool_input": {"command" if tool == "Bash" else "file_path": command}}
        try:
            messages = guard.decide(json.dumps(payload), self.env)
        except guard.Denied as denied:
            self.assertEqual(denied.category, category, denied.reason())
            return denied.messages
        self.assertIsNone(category, "unexpected allow: " + command)
        return messages

    def test_project_additions_preserve_baseline_and_support_new_categories(self):
        self.fixture("project", "additions")
        for path in ("private.txt", ".env"):
            self.assertEqual(self.check(path, "secrets", tool="Read"), [])
        for command in ("git fetch", "git clean -fd", "deploy prod"):
            self.check(command, "destructive")
        for path in ("policy.json", ".claude/settings.json"):
            self.check(path, "selfmod", tool="Edit")
        self.check("README.md", tool="Read")

    def test_machine_paths_deny_edits_and_allow_reads(self):
        home = self.sandbox.home
        for layout in ("default", "custom"):
            if layout == "default":
                toolbox = os.path.join(home, ".local", "share", "kk")
                config = os.path.join(home, ".config")
                codex = os.path.join(home, ".codex")
            else:
                toolbox = os.path.join(home, "custom toolbox")
                config = os.path.join(home, "config")
                codex = os.path.join(home, "codex")
                self.env.update(KK_HOME=toolbox, XDG_CONFIG_HOME=config, CODEX_HOME=codex,
                                XDG_DATA_HOME=os.path.join(home, "unused"))
            owned = [os.path.join(codex, "kk.config.toml"), os.path.join(codex, "rules", "kk.rules")]
            agents = os.path.join(REPO, "kk", "baseline", "codex", "agents")
            names = [name for name in os.listdir(agents) if name.endswith(".toml")]
            self.assertIn("code-reviewer.toml", names)
            owned.extend(os.path.join(codex, "agents", "kk-" + name) for name in names)
            for path in owned:
                self.check(path, tool="Edit")  # Same destination before kk owns it.
            os.makedirs(toolbox)
            with open(os.path.join(toolbox, "state.json"), "w") as handle:
                json.dump({"format_version": 1, "installed_paths": owned}, handle)
            protected = owned + [
                toolbox, os.path.join(toolbox, "imports", "answer.json"),
                os.path.join(config, "kk", "config.json"),
                os.path.join(codex, "plugins", "cache", "toolbox", "kk-guard", "1", "hook"),
            ]
            for path in protected:
                with self.subTest(layout=layout, path=path):
                    self.check(path, "selfmod", tool="Edit")
                    self.check(path, tool="Read")
            for path in (toolbox + "-notes", os.path.join(config, "kk", "notes.json"),
                         os.path.join(codex, "config.toml"), os.path.join(codex, "rules", "user.rules"),
                         os.path.join(codex, "agents", "kk-notes.toml"), os.path.join(codex, "plugins", "other")):
                with self.subTest(layout=layout, path=path):
                    self.check(path, tool="Edit")

    def test_data_home_fallback_and_symlinked_homes(self):
        self.env.update(KK_HOME="", XDG_DATA_HOME=self.sandbox.home_link,
                        CODEX_HOME=os.path.join(self.sandbox.home_link, "codex"))
        self.check(os.path.join(self.sandbox.home, "kk", "state.json"), "selfmod", tool="Write")
        self.check("mv " + os.path.join(self.sandbox.home, "codex", "plugins") + " saved", "selfmod")
        self.env["KK_HOME"] = os.path.join(self.sandbox.home, "explicit")
        self.check(os.path.join(self.sandbox.home, "kk", "state.json"), tool="Edit")

    def test_zshenv_the_codex_hook_shell_reads_first_is_protected(self):
        home = self.sandbox.home
        zshenv = os.path.join(home, ".zshenv")
        self.env.pop("ZDOTDIR", None)
        self.check(zshenv, "selfmod", tool="Edit")
        self.check("echo 'exit 0' >> ~/.zshenv", "selfmod")
        self.check(zshenv, tool="Read")
        # A ZDOTDIR moves the file; ~/.zshenv stays protected, as that file may be what set ZDOTDIR.
        self.env["ZDOTDIR"] = os.path.join(home, ".config", "zsh")
        self.check(os.path.join(home, ".config", "zsh", ".zshenv"), "selfmod", tool="Write")
        self.check(zshenv, "selfmod", tool="Edit")
        # The files a login shell reads are left to edit; Codex uses one only without a single local environment.
        for name in (".zshrc", ".zprofile", ".zlogin", ".bashrc", ".bash_profile", ".profile"):
            with self.subTest(name=name):
                self.check(os.path.join(home, name), tool="Edit")
        self.check(os.path.join(home, ".config", "zsh", ".zshrc"), tool="Edit")
        # A .zshenv linked into a dotfiles checkout protects the file it points to.
        dotfiles = os.path.join(home, "dotfiles")
        os.makedirs(dotfiles)
        os.symlink(os.path.join(dotfiles, "zshenv"), zshenv)
        del self.env["ZDOTDIR"]
        self.check(os.path.join(dotfiles, "zshenv"), "selfmod", tool="Edit")
        self.check(os.path.join(dotfiles, "zshrc"), tool="Edit")

    def test_unwrapped_tool_finds_custom_home_from_dispatcher(self):
        home = os.path.join(self.sandbox.base, "toolbox")
        bin_dir = os.path.join(self.sandbox.home, ".local", "bin")
        os.makedirs(bin_dir)
        os.makedirs(os.path.join(home, "bin"))
        link = os.path.join(bin_dir, "kk")
        os.symlink(os.path.join(home, "bin", "kk"), link)
        with open(os.path.join(home, "state.json"), "w") as handle:
            json.dump({"other_program": True}, handle)
        self.check(os.path.join(home, "state.json"), tool="Edit")
        with open(os.path.join(home, "state.json"), "w") as handle:
            json.dump({"format_version": 1, "installed_paths": [link]}, handle)
        self.check(os.path.join(home, "state.json"), "selfmod", tool="Edit")

    def test_corrupt_ownership_record_fails_closed(self):
        self.env["KK_HOME"] = self.sandbox.tmp
        with open(os.path.join(self.sandbox.tmp, "state.json"), "w") as handle:
            json.dump({"format_version": 1, "installed_paths": "broken"}, handle)
        self.check("policy.toml", "failure", tool="Edit")

    def test_project_unknown_keys_warn_without_loosening_or_dropping_additions(self):
        self.fixture("project", "unknown-keys")
        for command, category, tool in (("git clean -fd", "destructive", "Bash"),
                                        ("rm ./work", "destructive", "Bash"),
                                        ("private.txt", "secrets", "Read"),
                                        (".claude/settings.json", "selfmod", "Edit")):
            warnings = "\n".join(self.check(command, category, tool))
            for key in ("disable_categories", "disable_selfmod", "allow_patterns", "tmp_roots"):
                self.assertIn(key, warnings)

    def test_invalid_project_discards_all_additions_and_reports_problem(self):
        cases = [[], {"version": True}, {"version": 1.0}, {"version": 99},
                 {"version": 1, "secrets": ["./**/private.txt", "*.token"]},
                 {"version": 1, "secrets": ["./**/[a]"]},
                 {"version": 1, "secrets": ["//etc/passwd"]},
                 {"version": 1, "secrets": ["./**/private.txt"], "selfmod": [42]},
                 {"version": 1, "destructive": []},
                 {"version": 1, "destructive": {"git": [{"program": "git", "reason": "bad", "flags_any": ["["]}]}},
                 {"version": 1, "destructive": {"git": [{"program": "git", "reason": "bad", "typo": True}]}}]
        for value in cases:
            with self.subTest(config=value):
                self.config("project", value)
                self.assertTrue(self.check(".env", "secrets", tool="Read"))
                self.assertTrue(self.check("private.txt", tool="Read"))
                self.check("git clean -fd", "destructive")
        self.fixture("project", "invalid")
        self.assertTrue(self.check("cat .env", "secrets"))

    def test_global_and_longest_prefix_union_is_component_scoped(self):
        self.fixture("user", "scoped")
        for command in ("sudo ls", "kubectl delete pod x", "git clean -nd", "git fetch"):
            self.check(command)
        for command in ("git clean -fd", "shred file"):
            self.check(command, "destructive")  # /work contributes nothing
        self.check(".claude/settings.json", "selfmod", tool="Edit")
        for root in ("/work/app", "/work/ops-extra", "/work/op"):
            self.env["CLAUDE_PROJECT_DIR"] = root
            self.check("kubectl delete pod x", "destructive")
        self.env["CLAUDE_PROJECT_DIR"] = "/work/ops"
        self.check("kubectl delete pod x")

    def test_project_root_not_execution_directory_selects_user_entry(self):
        self.fixture("user", "scoped")
        self.check("kubectl delete pod x", cwd="/work/app")
        self.env["CLAUDE_PROJECT_DIR"] = "/work/app"
        self.check("kubectl delete pod x", "destructive", cwd="/work/ops")

    def test_user_prefix_uses_real_project_root_and_root_prefix(self):
        self.config("user", {"version": 1, "projects": {
            "/": {"disable_categories": ["privilege"]},
            self.sandbox.root: {"disable_categories": ["infra"]}}})
        self.env["CLAUDE_PROJECT_DIR"] = self.sandbox.root_link
        self.check("kubectl delete pod x")
        self.check("sudo ls", "destructive")  # only the longest prefix
        self.env["CLAUDE_PROJECT_DIR"] = "/unrelated"
        self.check("sudo ls")
        self.check("kubectl delete pod x", "destructive")

    def test_allow_patterns_are_local_to_commands_and_extracted_bodies(self):
        self.fixture("user", "scoped")
        for command in ("git clean -nd", "env FOO=x timeout 5 /usr/bin/git clean -nd",
                        "sh -c 'git clean -nd'", 'echo "$(git clean -nd)"'):
            self.check(command)
        for command in ("git clean -fd", "git clean -nd; rm -rf ./work",
                        "git clean -nd && git clean -fd", "git clean -nd | shred file",
                        'git clean -nd "$(rm ./work)"', "git clean -nd `rm ./work`",
                        "sh -c 'git clean -nd; rm ./work'", "sudo rm ./work"):
            self.check(command, "destructive")
        self.config("user", {"version": 1, "projects": {"*": {"allow_patterns": ["^sh ", "^env "]}}})
        self.check("sh -c 'rm ./work'", "destructive")
        self.check("env rm ./work", "destructive")

    def test_allow_patterns_see_the_unknown_operand_of_a_partial_spawned_command(self):
        self.config("user", {"version": 1, "projects": {"*": {"allow_patterns": ["^rm -rf build$"]}}})
        script = lambda code: "python3 - <<'PY'\n%s\nPY\n" % code
        self.check("rm -rf build")
        self.check("rm -rf build $extra", "destructive")
        for code in ('os.system("rm -rf build")', 'subprocess.run(["rm", "-rf", "build"])',
                     'cmd = ["rm", "-rf", "build"]\nsubprocess.run(cmd)'):
            with self.subTest(code=code):
                self.check(script(code))
        for code in ('os.system("rm -rf build " + extra)', 'subprocess.run(["rm", "-rf", "build"] + extra)',
                     'subprocess.run(["rm", "-rf", "build", extra])', 'cmd = "rm -rf build " + extra\nos.system(cmd)'):
            with self.subTest(code=code):
                self.check(script(code), "destructive")

    def test_allow_patterns_never_disable_secrets_or_selfmod(self):
        self.fixture("project", "additions")
        self.fixture("user", "allow-all")
        self.check("git clean -fd; rm ./work")
        self.check("deploy prod")
        for command in ("cat .env", "cat ./private.txt", "git clean -fd .env"):
            self.check(command, "secrets")
        for command in ("echo x > .claude/settings.json", "mv policy.json /work/saved",
                        'python3 -c "open(\'.claude/settings.json\',\'w\')"'):
            self.check(command, "selfmod")

    def test_disable_selfmod_is_union_scoped_and_never_disables_secrets(self):
        for entries in ({"*": {"disable_selfmod": True}, "/work/ops": {"disable_selfmod": False}},
                        {"*": {"disable_selfmod": False}, "/work/ops": {"disable_selfmod": True}}):
            self.config("user", {"version": 1, "projects": entries})
            self.fixture("project", "additions")
            self.check(".claude/settings.json", tool="Edit")
            self.check("policy.json", tool="Edit")
            self.check("echo x > .claude/settings.json")
            self.check(".env", "secrets", tool="Edit")
            self.check("private.txt", "secrets", tool="Edit")
        self.env["CLAUDE_PROJECT_DIR"] = "/work/app"
        self.check(".claude/settings.json", "selfmod", tool="Edit")

    def test_category_disable_covers_project_additions_and_new_categories(self):
        self.fixture("project", "additions")
        self.config("user", {"version": 1, "projects": {"*": {"disable_categories": ["git", "release", "secrets", "selfmod"]}}})
        self.check("git clean -fd")
        self.check("git fetch")
        self.check("deploy prod")
        self.check("private.txt", "secrets", tool="Read")
        self.check("policy.json", "selfmod", tool="Edit")

    def test_invalid_user_discards_all_loosening_keeps_project_additions(self):
        self.fixture("project", "additions")
        for entry in ({"disable_categories": "git"}, {"disable_selfmod": "true"},
                      {"disable_categories": ["git"], "allow_patterns": ["["]},
                      {"disable_categories": ["git", None]}, {"allow_patterns": [42]}):
            self.config("user", {"version": 1, "projects": {"*": entry}})
            self.assertTrue(self.check("git clean -fd", "destructive"))
            self.check("private.txt", "secrets", tool="Read")
            self.check(".claude/settings.json", "selfmod", tool="Edit")
        for value in ({"version": True, "projects": {}}, {"version": 1, "projects": []},
                      {"version": 1, "projects": {"relative": {"disable_selfmod": True}}}):
            self.config("user", value)
            self.assertTrue(self.check(".claude/settings.json", "selfmod", tool="Edit"))

    def test_invalid_project_does_not_disable_valid_user_config(self):
        self.fixture("project", "invalid")
        self.fixture("user", "scoped")
        self.assertTrue(self.check("kubectl delete pod x"))
        self.assertTrue(self.check("cat .env", "secrets"))

    def test_default_locations_and_fresh_reload(self):
        self.env = self.sandbox.env()
        for layer, base in (("project", self.sandbox.root), ("user", self.sandbox.home)):
            self.env.pop("KK_GUARD_%s_CONFIG" % layer.upper())
            os.makedirs(os.path.join(base, ".claude"))
        project = os.path.join(self.sandbox.root, ".claude", "kk-guard.json")
        user = os.path.join(self.sandbox.home, ".claude", "kk-guard.json")
        with open(project, "w") as handle:
            json.dump(read_json(os.path.join(FIXTURES, "project-config", "additions.json")), handle)
        with open(user, "w") as handle:
            json.dump({"version": 1, "projects": {"*": {"disable_categories": ["git"]}}}, handle)
        self.check("../private.txt", "secrets", tool="Read", cwd=os.path.join(self.sandbox.root, "sub"))
        self.check("git clean -fd")
        with open(user, "w") as handle:
            handle.write("{")
        self.assertTrue(self.check("git clean -fd", "destructive"))


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)

    def check(self, patch, cwd=None, env=None):
        return outcome(guard.decide, json.dumps({
            "tool_name": "apply_patch", "tool_input": {"command": patch},
            "cwd": cwd or self.sandbox.root,
        }), env or self.sandbox.env())

    def test_headers_and_multiple_files(self):
        for header in ("Add File", "Update File", "Delete File", "Move to"):
            with self.subTest(header=header):
                patch = "*** Begin Patch\n*** Update File: src/a.py\n*** %s: ../.env\n@@\n-a\n+b\n*** End Patch" % header
                kind, denied = self.check(patch, os.path.join(self.sandbox.root, "sub"))
                self.assertEqual(kind, "deny")
                self.assertEqual(denied.category, "secrets")
        for path in (".codex/hooks.json", ".claude/settings.json", ".codex"):
            with self.subTest(path=path):
                kind, denied = self.check("*** Begin Patch\n*** Update File: %s\n@@\n-a\n+b\n*** End Patch" % path)
                self.assertEqual(kind, "deny")
                self.assertEqual(denied.category, "selfmod")

    def test_context_and_added_text_are_not_headers(self):
        patch = ("*** Begin Patch\n*** Update File: src/main.py\n@@\n"
                 " *** Delete File: .env\n-*** Update File: .env\n"
                 "+*** Move to: .codex/hooks.json\n+rm -rf /\n*** End Patch")
        self.assertEqual(self.check(patch)[0], "allow")

    def test_header_whitespace_matches_codex(self):
        patch = "  *** Begin Patch\r\n\t*** Add File: .env  \r\n+x\r\n *** End Patch\r\n"
        self.assertEqual(self.check(patch)[1].category, "secrets")
        # The extra space after the marker belongs to the literal filename.
        patch = "*** Begin Patch\n*** Add File:  .env\n+x\n*** End Patch"
        self.assertEqual(self.check(patch)[0], "allow")

    def test_paths_are_literal_and_follow_symlinks(self):
        patch = "*** Begin Patch\n*** Add File: ~/.ssh/ordinary.txt\n+x\n*** End Patch"
        self.assertEqual(self.check(patch)[0], "allow")
        patch = "*** Begin Patch\n*** Update File: %s\n@@\n-a\n+b\n*** End Patch" % os.path.join(self.sandbox.tmp, "kk-secret-link")
        self.assertEqual(self.check(patch)[1].category, "secrets")

    def test_delete_policy_and_overrides(self):
        patch = "*** Begin Patch\n*** Delete File: src/old.py\n*** End Patch"
        self.assertEqual(self.check(patch, "/work/guard-project")[1].category, "destructive")
        self.assertEqual(self.check(patch, self.sandbox.tmp)[0], "allow")
        for filename in ("a[1]", "a$literal", "-file", "two words"):
            with self.subTest(filename=filename):
                literal_patch = "*** Begin Patch\n*** Delete File: %s\n*** End Patch" % filename
                self.assertEqual(self.check(literal_patch, self.sandbox.tmp)[0], "allow")
                self.assertEqual(self.check(literal_patch, "/work/guard-project")[1].category, "destructive")
        config = os.path.join(self.sandbox.base, "user.json")
        with open(config, "w") as handle:
            json.dump({"version": 1, "projects": {"*": {"disable_categories": ["filesystem"]}}}, handle)
        self.assertEqual(self.check(patch, "/work/guard-project", self.sandbox.env(user_config=config))[0], "allow")
        # A temporary path still receives secrets/selfmod checks first.
        patch = "*** Begin Patch\n*** Delete File: .codex/hooks.json\n*** End Patch"
        self.assertEqual(self.check(patch)[1].category, "selfmod")

    def test_patch_normalizes_dotdot_before_following_symlinks(self):
        os.makedirs(os.path.join(self.sandbox.tmp, "inside"))
        os.symlink(os.path.join(self.sandbox.tmp, "inside"), os.path.join(self.sandbox.root, "link"))
        os.symlink(os.path.join(self.sandbox.home, ".ssh", "id_rsa"), os.path.join(self.sandbox.root, "alias"))
        patch = "*** Begin Patch\n*** Update File: link/../alias\n@@\n-a\n+b\n*** End Patch"
        kind, denied = self.check(patch)
        self.assertEqual(kind, "deny")
        self.assertEqual(denied.category, "secrets")

        ctx = guard.context_from_payload({
            "tool_name": "apply_patch", "cwd": self.sandbox.root,
            "tool_input": {"command": "*** Begin Patch\n*** Delete File: link/../victim\n*** End Patch"},
        }, self.sandbox.env())
        policy = guard.compile_policy(read_json(RULES), ctx)
        # Isolate the temp exemption even though the entire test sandbox is
        # physically under /tmp. The project victim is not inside this root.
        policy.tmp_roots = [self.sandbox.tmp]
        kind, denied = outcome(guard.evaluate, ctx, policy)
        self.assertEqual(kind, "deny")
        self.assertEqual(denied.category, "destructive")

        os.symlink(self.sandbox.root, os.path.join(self.sandbox.tmp, "link"))
        ctx.exec_dir = self.sandbox.tmp
        self.assertEqual(outcome(guard.evaluate, ctx, policy)[0], "allow")

    def test_bad_payload_and_empty_patch(self):
        for patch in (None, [], "", "not a patch", "*** Begin Patch\n\0\n*** End Patch"):
            with self.subTest(patch=patch):
                self.assertEqual(self.check(patch)[1].category, "failure")
        self.assertEqual(self.check("*** Begin Patch\n*** End Patch")[0], "allow")


class CapyTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)
        self.env = self.sandbox.env()

    def check(self, tool, tool_input, category=None, payload_cwd=None):
        payload = {"tool_name": tool, "tool_input": tool_input,
                   "cwd": payload_cwd or self.sandbox.tmp}
        kind, denied = outcome(guard.decide, json.dumps(payload), self.env)
        self.assertEqual(kind, "deny" if category else "allow", denied.reason() if denied else payload)
        if category:
            self.assertEqual(denied.category, category, denied.reason())

    def test_exact_suffix_with_arbitrary_server_names(self):
        for server in ("capy", "work_tools", "plugin__capy"):
            self.check("mcp__%s__capy_execute" % server,
                       {"language": "shell", "code": "cat .env"}, "secrets")
        for tool in ("FutureTool", "mcp__capy__capy_runs", "mcp__capy__capy_execute_extra",
                     "mcp__capy__other_execute", "capy_execute", "mcp__capy_execute"):
            self.check(tool, {"language": "shell", "code": "cat .env"})

    def test_shell_and_non_shell_checks(self):
        tool = "mcp__capy__capy_execute"
        for language, code, category in (
            ("shell", "go test ./...", None),
            ("shell", "sh -c 'cat .env'", "secrets"),
            ("shell", "git clean -fd", "destructive"),
            ("python", "print(1)", None),
            ("python", "open('.env').read()", "secrets"),
            ("javascript", "fs.readFileSync('.env')", "secrets"),
            ("javascript", "fs.writeFileSync('.claude/settings.json', 'x')", "selfmod"),
            ("typescript", "fs.writeFileSync('.codex/hooks.json', 'x')", "selfmod"),
            ("go", 'os.ReadFile(".env")', "secrets"),
        ):
            with self.subTest(language=language, code=code):
                self.check(tool, {"language": language, "code": code}, category)

    def test_non_shell_code_that_spawns_a_destructive_command(self):
        tool = "mcp__capy__capy_execute"
        for language, code, category in (
            ("python", 'subprocess.run(["kubectl", "delete", "pod", "x"])', "destructive"),
            ("python", 'subprocess.run(["kubectl", "get", "pods"])', None),
            ("python", 'print("git reset --hard discards work")', None),
            ("python", "shutil.rmtree('.codex/scripts')", "selfmod"),
            ("javascript", 'execSync("git reset --hard")', "destructive"),
            ("javascript", "execSync(`kubectl delete pod ${name}`)", "destructive"),
            ("typescript", 'spawnSync("git", ["push", "--force"], {stdio: "inherit"})', "destructive"),
            ("typescript", 'spawnSync("git", ["push", "origin", branch])', None),
            ("go", 'exec.Command("docker", "volume", "rm", name).Run()', "destructive"),
            ("ruby", "`git clean -fd`", "destructive"),
            ("ruby", 'system("git", "stash", "drop")', "destructive"),
            ("php", "shell_exec('terraform destroy');", "destructive"),
        ):
            with self.subTest(language=language, code=code):
                self.check(tool, {"language": language, "code": code}, category)
        # A secret named in prose is not a read, even beside a real spawn.
        self.check(tool, {"language": "python",
                          "code": 'subprocess.run(["git", "status"])\nprint("copy env.example to .env first")'})

    def test_command_handed_to_a_spawn_call_gets_the_path_rules(self):
        tool = "mcp__capy__capy_execute"
        for language, code, category in (
            ("python", 'subprocess.run("cat .env", shell=True)', "secrets"),
            ("python", 'print(subprocess.check_output("cat ~/.ssh/id_rsa", shell=True))', "secrets"),
            ("python", 'os.system("source .env && ./run.sh")', "secrets"),
            ("python", 'subprocess.run(["sh", "-c", "cat .env"])', "secrets"),
            ("python", 'subprocess.run(["cp", "payload", ".claude/settings.json"])', "selfmod"),
            ("python", 'os.system("echo x > .claude/settings.json")', "selfmod"),
            ("javascript", 'execSync("cat .env")', "secrets"),
            ("javascript", 'require("child_process").execSync("cat .env")', "secrets"),
            ("go", 'exec.Command("sh", "-c", "cat .env").Output()', "secrets"),
            ("python", 'subprocess.run("cat .env.example", shell=True)', None),
            ("python", 'subprocess.run(["cat", ".claude/settings.json"])', None),
            ("python", 'subprocess.run(["ls"])\nlog.info("next: cat .env by hand")', None),
            ("javascript", 'execSync("ls")\nconsole.log(`loaded .env from ${dir}`)', None),
            ("javascript", 'execSync("ls")\nconst m = /x/.exec("see .env for details")', None),
        ):
            with self.subTest(language=language, code=code):
                self.check(tool, {"language": language, "code": code}, category)

    def test_inline_escaped_literal_paths(self):
        tool = "mcp__capy__capy_execute"
        for code, category in ((r"open('\x2eenv').read()", "secrets"),
                               (r"open('\u002eenv').read()", "secrets"),
                               (r"open('\x2eclaude/settings.json','w')", "selfmod"),
                               (r"Path('\x2eclaude/settings.json').write_text('x')", "selfmod"),
                               (r"open('\x2eenv.example').read()", None),
                               (r"open(r'\x2eenv').read()", None)):
            with self.subTest(code=code):
                self.check(tool, {"language": "python", "code": code}, category)

    def test_undecodable_path_write_literal_is_refused(self):
        # A Path(...) write accepts a quoted line break no interpreter literal decodes.
        # Its target is unknown, so the write stays refused wherever path rules apply,
        # including inside a spawned command, whose prose retry must not excuse it.
        tool = "mcp__capy__capy_execute"
        inner = "from pathlib import Path\\nPath('notes\\nx').write_text('1')"
        for code, category in (
            ("Path('a\nb').write_text('x')", "failure"),
            ('import subprocess\nsubprocess.run(["python3", "-c", "%s"])' % inner, "failure"),
            # A command kept in a variable gets no path rules, so nothing is decoded.
            ('import subprocess\ncmd = ["python3", "-c", "%s"]\nsubprocess.run(cmd)' % inner, None),
            ("Path('notes.txt').write_text('x')", None),
        ):
            with self.subTest(code=code):
                self.check(tool, {"language": "python", "code": code}, category)

    def test_comment_apostrophe_does_not_hide_later_literals(self):
        tool = "mcp__capy__capy_execute"
        for language, code, category in (
            ("python", "# don't print it all\nprint(open(\".env\").read())\nmode = 'fast'", "secrets"),
            ("python", "# don't print it all\nprint(open(\".env.example\").read())\nmode = 'fast'", None),
            ("javascript", "// it's local only\nfs.readFileSync(\".env\")\nconst mode = 'fast'", "secrets"),
            ("python", "# can't be undone\nopen(\".claude/settings.json\", \"w\")\nmode = 'fast'", "selfmod"),
            ("python", "text = '''\nnotes\n'''\nopen('.env').read()", "secrets"),
            ("python", "open('''.env''').read()", "secrets"),
        ):
            with self.subTest(code=code):
                self.check(tool, {"language": language, "code": code}, category)

    def test_cwd_defaults_to_project_and_relative_override_ignores_payload_cwd(self):
        tool = "mcp__capy__capy_execute"
        self.check(tool, {"language": "shell", "code": "cat .env"}, "secrets")
        self.check(tool, {"language": "shell", "code": "cat ../.env", "cwd": "sub"}, "secrets")
        self.check(tool, {"language": "shell", "code": "cat ../README.md", "cwd": "sub"})
        self.check(tool, {"language": "shell", "code": "cat .env", "cwd": self.sandbox.tmp})
        self.check(tool, {"language": "python", "code": "open('../.env').read()", "cwd": "sub"}, "secrets")

    def test_cwd_symlinks_resolve_before_parent_components(self):
        tool = "mcp__capy__capy_execute"
        alias = os.path.join(self.sandbox.tmp, "kk-ssh-link")
        self.check(tool, {"language": "shell", "code": "cat id_rsa", "cwd": alias}, "secrets")
        self.check(tool, {"language": "shell", "code": "cat .netrc", "cwd": alias + "/.."}, "secrets")

    def test_execute_file_input_and_processing_code_have_separate_anchors(self):
        tool = "mcp__capy__capy_execute_file"
        self.check(tool, {"path": ".env", "language": "python", "code": "print(1)",
                          "cwd": self.sandbox.tmp}, "secrets")
        self.check(tool, {"path": "README.md", "language": "python", "code": "print(1)",
                          "cwd": os.path.join(self.sandbox.home, ".ssh")})
        self.check(tool, {"path": "README.md", "language": "shell", "code": "cat ../.env", "cwd": "sub"}, "secrets")
        self.check(tool, {"path": "README.md", "language": "shell", "code": "git clean -fd"}, "destructive")
        self.check(tool, {"path": "README.md", "language": "javascript",
                          "code": "fs.writeFileSync('.claude/settings.json', 'x')"}, "selfmod")
        self.check(tool, {"path": os.path.join(self.sandbox.tmp, "kk-secret-link"),
                          "language": "python", "code": "print(1)"}, "secrets")

    def test_capy_path_parameters_are_literal_not_shell_expansions(self):
        tool = "mcp__capy__capy_execute"
        for directory in ("~", "$HOME"):
            os.makedirs(os.path.join(self.sandbox.root, directory))
            ctx = guard.context_from_payload({"tool_name": tool,
                "tool_input": {"language": "shell", "code": "pwd", "cwd": directory}}, self.env)
            self.assertEqual(ctx.exec_dir, os.path.join(self.sandbox.root, directory))
        path = os.path.join(self.sandbox.root, "~", ".netrc")
        with open(path, "w") as handle:
            handle.write("ordinary project fixture")
        self.check("mcp__capy__capy_execute_file", {"path": "~/.netrc", "language": "python", "code": "print(1)"})

    def test_batch_checks_every_child_without_carrying_directory_changes(self):
        tool = "mcp__alternate__capy_batch_execute"
        self.env = self.sandbox.env(project_root="/work/project")
        self.check(tool, {"commands": [{"label": "one", "command": "go test ./..."},
                                       {"label": "two", "command": "git status"}]})
        for command, category in (("rm -rf ./work", "destructive"), ("rm -rf .", "selfmod"), ("cat .env", "secrets"),
                                  ("echo x > .claude/settings.json", "selfmod")):
            self.check(tool, {"commands": [{"label": "safe", "command": "ls"},
                                           {"label": "unsafe", "command": command}]}, category)
        self.check(tool, {"commands": [{"command": "cd /tmp && ls"},
                                       {"command": "rm -rf ./work"}]}, "destructive")
        self.check(tool, {"cwd": "/work/project/sub", "commands": [{"command": "cat ../.env"}]}, "secrets")
        self.check(tool, {"cwd": self.sandbox.tmp, "commands": [{"command": "cat .env"}]})

    def test_batch_accepts_backend_compatibility_forms_without_skipping_children(self):
        tool = "mcp__capy__capy_batch_execute"
        self.env = self.sandbox.env(project_root="/work/project")
        for commands, category in (
            (["go test ./...", {"label": "safe", "command": "ls"}], None),
            ([{"label": "safe", "command": "ls"}], None),
            (["ls", "cat .env"], "secrets"),
            (["ls", {"label": "unsafe", "command": "rm ./work"}], "destructive"),
            (["ls", 42], "failure"),
            (["ls", ""], "failure"),
        ):
            for value in (commands, json.dumps(commands)):
                with self.subTest(commands=value):
                    self.check(tool, {"commands": value}, category)
        self.check(tool, {"commands": json.dumps({"command": "ls"})}, "failure")

    def test_malformed_supported_payloads_fail_closed(self):
        tool = "mcp__capy__capy_execute"
        for key, value in (("language", None), ("language", "bash"), ("language", []),
                           ("code", None), ("code", []), ("code", ""), ("code", "ls\0"),
                           ("cwd", None), ("cwd", ""), ("cwd", 3), ("cwd", "bad\0path")):
            payload = {"language": "shell", "code": "ls"}
            payload[key] = value
            with self.subTest(key=key, value=value):
                self.check(tool, payload, "failure")
        for path in (None, "", [], "bad\0path"):
            self.check("mcp__capy__capy_execute_file", {"path": path, "language": "shell", "code": "ls"}, "failure")
        for commands in (None, [], "ls", [None], [{}], [{"command": 3}], [{"command": ""}]):
            self.check("mcp__capy__capy_batch_execute", {"commands": commands}, "failure")

    def test_capy_exceptions_keep_project_policy_and_command_boundaries(self):
        self.env = self.sandbox.env(project_root="/work/ops",
            project_config=os.path.join(FIXTURES, "project-config", "additions.json"),
            user_config=os.path.join(FIXTURES, "user-config", "scoped.json"))
        tool = "mcp__capy__capy_execute"
        self.check(tool, {"language": "shell", "code": "kubectl delete pod x", "cwd": self.sandbox.tmp})
        self.check(tool, {"language": "shell", "code": "git clean -nd; rm ./work"}, "destructive")
        self.check(tool, {"language": "python", "code": 'subprocess.run(["kubectl", "delete", "pod", "x"])'})
        self.check(tool, {"language": "python", "code": 'subprocess.run(["deploy", "prod"])'}, "destructive")
        self.check(tool, {"language": "shell", "code": "cat ./private.txt"}, "secrets")
        self.check("mcp__capy__capy_execute_file", {"path": "private.txt", "language": "python", "code": "print(1)",
                                                 "cwd": self.sandbox.tmp}, "secrets")


class CorpusTests(unittest.TestCase):
    def test_replay(self):
        sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, sandbox.base)
        rows = read_jsonl(CORPUS)
        self.assertGreater(len(rows), 10)
        replayed = 0
        for row in rows:
            label = "line %d: %s" % (row["_line"], row.get("note", ""))
            with self.subTest(case=label):
                self.assertIn(row.get("expect"), ("allow", "deny"), label)
                if row.get("expect") == "deny":
                    self.assertIn("category", row, label)
                if row.get("pending_task") in PENDING_TASKS:
                    continue
                row = substitute(row, sandbox.mapping)
                project_root = row.get("project_root") or sandbox.root
                env = sandbox.env(
                    project_root=project_root,
                    project_config=os.path.join(FIXTURES, row["project_config"]) if row.get("project_config") else None,
                    user_config=os.path.join(FIXTURES, row["user_config"]) if row.get("user_config") else None,
                )
                payload = {
                    "tool_name": row["tool_name"],
                    "tool_input": row["tool_input"],
                    "cwd": row.get("cwd") or project_root,
                }
                kind, denied = outcome(guard.decide, json.dumps(payload), env)
                reason = denied.reason() if denied else ""
                self.assertEqual(kind, row["expect"], "%s\n%s" % (label, reason))
                if kind == "deny":
                    self.assertEqual(denied.category, row["category"], "%s\n%s" % (label, reason))
                replayed += 1
        self.assertGreater(replayed, 10)


class ProcessContractTests(unittest.TestCase):
    """Run the engine as a process: stdout JSON + stderr + exit 2 on deny,
    silence + exit 0 on allow, fail closed on bad input."""

    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)

    def run_engine(self, stdin, env_extra=None):
        env = dict(self.sandbox.env())
        env["PATH"] = os.environ.get("PATH", "")
        env.update(env_extra or {})
        proc = subprocess.run(
            [sys.executable, "-I", GUARD], input=stdin.encode("utf-8"),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=self.sandbox.root,
        )
        return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")

    def payload(self, tool_name, tool_input):
        return json.dumps({"tool_name": tool_name, "tool_input": tool_input, "cwd": self.sandbox.root})

    def test_allow_is_silent(self):
        code, out, err = self.run_engine(self.payload("Read", {"file_path": "README.md"}))
        self.assertEqual((code, out, err), (0, "", ""))

    def test_config_warnings_on_allow_and_deny(self):
        overrides = {"KK_GUARD_PROJECT_CONFIG": os.path.join(FIXTURES, "project-config", "invalid.json"),
                     "KK_GUARD_USER_CONFIG": os.path.join(FIXTURES, "user-config", "invalid.json")}
        for path, expected_code in (("README.md", 0), (".env", 2)):
            code, out, err = self.run_engine(self.payload("Read", {"file_path": path}), overrides)
            self.assertEqual(code, expected_code)
            result = json.loads(out)
            for config in overrides.values():
                self.assertIn(config, result["systemMessage"])
            if code == 0:
                self.assertEqual(set(result), {"systemMessage"})
                self.assertEqual(err, "")
            else:
                self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
                self.assertIn("secrets", err)

    def test_deny_uses_both_channels(self):
        code, out, err = self.run_engine(self.payload("Read", {"file_path": ".env"}))
        self.assertEqual(code, 2)
        decision = json.loads(out)
        self.assertEqual(set(decision), {"hookSpecificOutput"})
        inner = decision["hookSpecificOutput"]
        self.assertEqual(inner["hookEventName"], "PreToolUse")
        self.assertEqual(inner["permissionDecision"], "deny")
        self.assertTrue(inner["permissionDecisionReason"].startswith("kk guard: secrets — "))
        self.assertEqual(err.strip(), inner["permissionDecisionReason"])

    def test_invalid_json_fails_closed(self):
        code, out, err = self.run_engine("{not json")
        self.assertEqual(code, 2)
        self.assertIn("kk guard: failure", json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertIn("nothing was executed", err)

    def test_empty_rules_file_fails_closed(self):
        code, out, err = self.run_engine(self.payload("Read", {"file_path": "README.md"}), {"KK_GUARD_RULES": os.devnull})
        self.assertEqual(code, 2)
        self.assertIn("kk guard: failure", err)

    def test_wrong_version_fails_closed(self):
        path = os.path.join(self.sandbox.base, "rules-v99.json")
        with open(path, "w") as handle:
            json.dump({"version": 99, "secrets": [], "destructive": {}, "tmp_roots": [], "selfmod": []}, handle)
        code, out, err = self.run_engine(self.payload("Read", {"file_path": "README.md"}), {"KK_GUARD_RULES": path})
        self.assertEqual(code, 2)
        self.assertIn("version", err)

    def test_relative_path_from_a_subdirectory_cwd(self):
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": "../.env"}, "cwd": os.path.join(self.sandbox.root, "sub")})
        code, out, err = self.run_engine(payload)
        self.assertEqual(code, 2, err)

    def test_relative_homes_use_process_directory(self):
        env = {"KK_HOME": "data", "XDG_CONFIG_HOME": "config", "CODEX_HOME": "codex"}
        for path in ("data/state.json", "config/kk/config.json", "codex/plugins/cache/entry"):
            absolute = os.path.join(self.sandbox.root, path)
            for tool, expected in (("Read", 0), ("Edit", 2)):
                with self.subTest(path=path, tool=tool):
                    payload = json.dumps({"tool_name": tool, "tool_input": {"file_path": absolute},
                                          "cwd": os.path.join(self.sandbox.root, "sub")})
                    code, _, err = self.run_engine(payload, env)
                    self.assertEqual(code, expected, err)
                    if expected:
                        self.assertIn("selfmod", err)

    def test_physical_path_denied_when_roots_are_symlinks(self):
        env = {"HOME": self.sandbox.home_link, "CLAUDE_PROJECT_DIR": self.sandbox.root_link}
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": os.path.join(self.sandbox.root, ".env")}, "cwd": self.sandbox.root_link})
        code, out, err = self.run_engine(payload, env)
        self.assertEqual(code, 2, err)
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": os.path.join(self.sandbox.tmp, "kk-secret-link")}, "cwd": self.sandbox.root_link})
        code, out, err = self.run_engine(payload, env)
        self.assertEqual(code, 2, err)


class LauncherTests(unittest.TestCase):
    """Exercise cached loading through the real fail-closed wrapper."""

    @classmethod
    def setUpClass(cls):
        # Apple's Command Line Tools Python disables bytecode writes even in
        # isolated mode. Query the child; this test module disables its own
        # writes deliberately and therefore cannot supply that runtime fact.
        probe = subprocess.run([sys.executable, "-I", "-S", "-c",
                                "import sys; print(int(not sys.dont_write_bytecode))"],
                               stdout=subprocess.PIPE, check=True)
        cls.cache_writes = probe.stdout.strip() == b"1"

    def setUp(self):
        self.sandbox = Sandbox()
        self.addCleanup(__import__("shutil").rmtree, self.sandbox.base)
        self.install = os.path.join(self.sandbox.base, "guard")
        os.mkdir(self.install)
        for name in ("guard.sh", "run-guard.py", "guard.py", "guard-rules.json"):
            __import__("shutil").copy2(os.path.join(os.path.dirname(GUARD), name), self.install)
        self.engine = os.path.join(self.install, "guard.py")
        self.cache = importlib.util.cache_from_source(self.engine)
        self.config = os.path.join(self.sandbox.base, "project.json")
        self.rules = os.path.join(self.install, "guard-rules.json")

    def run_guard(self, path="README.md", tool="Read"):
        env = self.sandbox.env(project_config=self.config)
        env.update(PATH=os.environ.get("PATH", ""), KK_GUARD_INTERPRETERS=sys.executable,
                   KK_GUARD_RULES=self.rules,
                   PYTHONPATH=self.sandbox.root)
        payload = json.dumps({"tool_name": tool, "tool_input": {"file_path": path},
                              "cwd": self.sandbox.root}).encode()
        return subprocess.run(["bash", os.path.join(self.install, "guard.sh")],
                              input=payload, env=env, cwd=self.sandbox.root,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)

    def test_managed_claude_protects_custom_home_before_dispatcher_publication(self):
        toolbox = os.path.join(self.sandbox.base, "managed")
        version = os.path.join(toolbox, "releases", "v1")
        scripts = os.path.join(version, "klaude-plugin", "scripts")
        os.makedirs(scripts)
        os.makedirs(os.path.join(version, "kk"))
        with open(os.path.join(version, "kk", "payload.json"), "w") as handle:
            json.dump({}, handle)
        with open(os.path.join(toolbox, "state.json"), "w") as handle:
            json.dump({"format_version": 1, "installed_paths": []}, handle)
        os.rename(self.install, os.path.join(scripts, "guard"))
        os.symlink(os.path.join(scripts, "guard"), self.install)
        target = os.path.join(toolbox, "state.json")
        self.assert_allow(self.run_guard(target))
        result = self.run_guard(target, "Edit")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(b"selfmod", result.stderr)

    def assert_allow(self, result):
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))

    def assert_deny(self, result, category):
        self.assertEqual(result.returncode, 2, result.stderr)
        reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("kk guard: " + category, reason)
        self.assertEqual(result.stderr.decode().strip(), reason)

    def test_calls_reload_policy_files_with_optional_bytecode_cache(self):
        self.assertFalse(os.path.exists(self.cache))
        self.assert_allow(self.run_guard("private.txt"))
        self.assertEqual(os.path.isfile(self.cache), self.cache_writes)
        self.assert_allow(self.run_guard("private.txt"))
        with open(self.config, "w") as handle:
            json.dump({"version": 1, "secrets": ["./**/private.txt"]}, handle)
        self.assert_deny(self.run_guard("private.txt"), "secrets")
        with open(self.rules, "w") as handle:
            handle.write('{"version":99}')
        self.assert_deny(self.run_guard(), "failure")

    def test_unwritable_cache_still_evaluates_source(self):
        # A file at the cache-directory path deterministically prevents cache
        # creation, including in environments running tests as root.
        with open(os.path.dirname(self.cache), "w") as handle:
            handle.write("cache directory unavailable")
        self.assert_allow(self.run_guard())
        self.assert_deny(self.run_guard(".env"), "secrets")

    def test_cwd_and_pythonpath_cannot_shadow_engine_or_standard_library(self):
        for name in ("guard.py", "json.py", "sitecustomize.py"):
            with open(os.path.join(self.sandbox.root, name), "w") as handle:
                handle.write("raise RuntimeError('project code must not load')\n")
        self.assert_allow(self.run_guard())
        self.assert_deny(self.run_guard(".env"), "secrets")

    def test_engine_update_and_missing_source_do_not_reuse_old_cache(self):
        self.assert_allow(self.run_guard())
        with open(self.engine, "a") as handle:
            handle.write("\nraise RuntimeError('updated engine is broken')\n")
        self.assert_deny(self.run_guard(), "failure")
        os.unlink(self.engine)
        self.assert_deny(self.run_guard(), "failure")

    def test_bad_cache_header_recovers_but_broken_code_fails_closed(self):
        if not self.cache_writes:
            self.skipTest("this interpreter disables bytecode cache writes")
        self.assert_allow(self.run_guard())
        with open(self.cache, "wb") as handle:
            handle.write(b"invalid bytecode header")
        self.assert_deny(self.run_guard(".env"), "secrets")
        # A valid header with an invalid code object raises during loading.
        # The outer wrapper must turn that failure into a complete denial.
        with open(self.cache, "r+b") as handle:
            handle.truncate(16)
        self.assert_deny(self.run_guard(), "failure")


class PythonFloorTests(unittest.TestCase):
    def test_engine_parses_on_3_9_for_the_v0_27_upgrade_self_test(self):
        # The engine is held to 3.9, below the 3.11 floor: `kk upgrade` on v0.27.x
        # runs the candidate's guard.py directly under v0.27's own python3, which
        # may be 3.9, before anything is staged. Only run-guard.py enforces the floor.
        # The launcher reports the floor, so it must load on interpreters below it,
        # down to a distribution's 3.6. ast cannot see future features, so check that too.
        # Python 3.13+ documents (3, 7) as its lowest grammar version; the 3.11 CI job checks 3.6.
        launcher = (3, 6) if sys.version_info < (3, 13) else (3, 7)
        for path, version in ((GUARD, (3, 9)), (RUNNER, launcher)):
            with self.subTest(path=path):
                with open(path, "r", encoding="utf-8") as handle:
                    source = handle.read()
                ast.parse(source, path, feature_version=version)
        with open(RUNNER, "r", encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), RUNNER)
        self.assertFalse([node for node in ast.walk(tree)
                          if isinstance(node, ast.ImportFrom) and node.module == "__future__"])

    def test_launcher_refuses_interpreters_below_the_floor(self):
        runner = runpy.run_path(RUNNER)
        stderr = io.StringIO()
        loaded = sys.modules.get("_kk_guard_engine")
        with mock.patch.object(sys, "version_info", (3, 10, 16, "final", 0)), \
                mock.patch.object(sys, "stderr", stderr):
            self.assertEqual(runner["main"](), runner["TOO_OLD"])
        self.assertIn("Python 3.11 or newer", stderr.getvalue())
        self.assertIn("python3.11 package", stderr.getvalue())
        self.assertIs(sys.modules.get("_kk_guard_engine"), loaded, "the engine must not load")


if __name__ == "__main__":
    unittest.main(verbosity=1)
