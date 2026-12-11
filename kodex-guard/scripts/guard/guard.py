#!/usr/bin/env python3
"""
kk guard: PreToolUse engine for the secrets-and-destruction guard.

Reads one hook payload from stdin, decides, and either stays silent (allow)
or emits a deny on every channel the harnesses honour:

  stdout  {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": "deny",
                                   "permissionDecisionReason": "<reason>"}}
  stderr  the same reason text
  exit 2

Allowed calls exit 0, normally with no output. Invalid configuration emits
only a `systemMessage`; a denial carries that diagnostic alongside its decision.
The engine never emits an allow
decision: the harness evaluates its own deny rules regardless of hook output,
so an allow buys nothing and could only mislead.

The policy lives in `guard-rules.json` next to this file (override with
`KK_GUARD_RULES`). The engine refuses to run against an unknown declaration
`version` and fails closed, so a schema change can never silently match
nothing.

Project additions come from `<root>/.claude/kk-guard.json`; user exceptions
come from `~/.claude/kk-guard.json`. `KK_GUARD_PROJECT_CONFIG` and
`KK_GUARD_USER_CONFIG` override those paths. Invalid configs are reported and
ignored independently. Project config only adds protection; user config can
disable destructive categories or self-modification checks, never secrets.

Two directories are kept distinct and never interchanged:

  project root  `KK_GUARD_PROJECT_ROOT`, else `CLAUDE_PROJECT_DIR`, else the
                payload `cwd`. Anchors every project-relative glob.
  exec dir      the payload `cwd` for ordinary tools. Capy code defaults to
                the project root; its optional `tool_input.cwd` is absolute
                or project-relative. Execute-file input paths stay anchored
                at the project root independently of where code executes.

Claude Code persists the shell working directory across Bash calls, so the
payload `cwd` is routinely a subdirectory of the root; anchoring globs to it
would let `../.env` read from `<root>/sub` slip past `./**/.env`.

Every check is a pure function that raises `Denied`; only `main` turns that
into output and an exit code, so tests import this module and call the
checks in-process. The module imports nothing outside the standard library
and stays within Python 3.9 syntax.

The wrapper/engine split, the `-I` interpreter flag, the fail-closed exit
contract and the deny-message shape that hands the action back to the human
are borrowed from safe-claude-code (hooks/guard.py). The policy itself,
the glob matcher and the project-root anchoring are this project's own.

Tokenizer helpers and wrapper tables are adapted from safe-claude-code,
Copyright 2026 - present; serpro69, relicensed here by the copyright holder
under the Apache License 2.0. Modified here to preserve operand boundaries
and executable bodies, handle heredocs, and use Claude Code's separator set.
License terms accompany this plugin in LICENSE.md beside this file. Parsing is static: commands and interpreter
code are never run.
"""

from __future__ import annotations

import bisect
import glob as pathname_glob
import json
import os
import re
import sys

# Typing stays out of the hook's import path: pyright treats this constant as true.
TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import (Any, Callable, Collection, Dict, FrozenSet, Iterable, Iterator, List, Mapping, Match, Optional,
                        Pattern, Sequence, Set, TextIO, Tuple, TypeVar)
    from typing_extensions import TypeIs

    Env = Mapping[str, str]
    JSONObject = Dict[str, Any]
    # A destructive rule after compile_policy: declared fields, with flag regexes compiled.
    Rule = Dict[str, Any]
    # _piped_blocks: where the first group opens, the piped block ends, and what each may run.
    Readers = Tuple[bool, FrozenSet[str]]
    Blocks = Tuple[int, Sequence[int], Sequence[Readers]]
    T = TypeVar("T")

SUPPORTED_VERSIONS = (1,)

FILE_TOOLS = ("Read", "Grep", "Glob", "Edit", "Write", "NotebookEdit")
CAPY_TOOL = re.compile(r"mcp__[^\s]+__(capy_execute|capy_execute_file|capy_batch_execute)\Z")
CAPY_LANGUAGES = {"shell", "python", "javascript", "typescript", "ruby", "go",
                  "rust", "php", "perl", "r", "elixir"}
PATH_KEYS = {
    "Read": ("file_path",),
    "Edit": ("file_path",),
    "Write": ("file_path",),
    "NotebookEdit": ("notebook_path",),
    "Grep": ("path",),
    "Glob": ("path",),
}

REMEDIES = {
    "secrets": (
        "this path is a secret file; ask the user for the value you need, "
        "or for a redacted copy"
    ),
    "destructive": (
        "run it yourself by typing `! <command>` in the prompt; or disable "
        "the `{category}` category for this project in `~/.claude/kk-guard.json`"
    ),
    "selfmod": (
        "guard and settings files are protected from agent edits; the user "
        "edits them directly, or sets `disable_selfmod: true` for this project "
        "in `~/.claude/kk-guard.json`"
    ),
    "failure": (
        "the guard could not run ({cause}); nothing was executed; fix the "
        "guard or run the command yourself"
    ),
}


# ---------------------------------------------------------------------------
# Decision type
# ---------------------------------------------------------------------------
def is_object(value: object) -> TypeIs[JSONObject]:
    """isinstance(value, dict) for parsed JSON, whose object keys are strings."""
    return isinstance(value, dict)


def is_array(value: object) -> TypeIs[List[Any]]:
    return isinstance(value, list)


class Denied(Exception):
    """Raised by any check that decides the tool call must not run.

    `category` is one of secrets, destructive, selfmod, failure. `what` is
    the matched thing in the operator's words. `detail` fills the remedy
    template: the destructive category name, or the failure cause.
    """

    def __init__(self, category: str, what: str, detail: str = "") -> None:
        Exception.__init__(self, what)
        self.category = category
        self.what = what
        self.detail = detail
        self.messages: Sequence[str] = []

    def reason(self) -> str:
        remedy = REMEDIES[self.category]
        if self.category == "destructive":
            remedy = remedy.format(category=self.detail)
        elif self.category == "failure":
            remedy = remedy.format(cause=self.detail or "unknown error")
        return "kk guard: %s — %s. Way through: %s" % (self.category, self.what, remedy)


def failure(cause: str) -> Denied:
    return Denied("failure", "the guard could not evaluate this call", cause)


class UnknownWrite(Denied):
    """A write the guard recognized but whose literal target it cannot decode.

    Unlike a lexer failure on prose, it stands for a real write, so the
    lenient retry in check_literal_command must not excuse it.
    """

    def __init__(self, cause: str) -> None:
        Denied.__init__(self, "failure", "the guard could not evaluate this call", cause)


# ---------------------------------------------------------------------------
# Payload parsing
# ---------------------------------------------------------------------------
class Context(object):
    """What one hook invocation knows. `project_root` and `exec_dir` are
    distinct on purpose; see the module docstring."""

    __slots__ = ("tool_name", "tool_input", "project_root", "exec_dir", "home", "permission_mode", "cwd_certain",
                 "other_dirs", "cdpath", "cd_shadowed", "reading")

    def __init__(self, tool_name: str, tool_input: JSONObject, project_root: str, exec_dir: str, home: str,
                 permission_mode: str = "") -> None:
        self.tool_name = tool_name
        self.tool_input = tool_input
        self.project_root = project_root
        self.exec_dir = exec_dir
        self.home = home
        self.permission_mode = permission_mode
        self.cwd_certain = True
        self.other_dirs: Tuple[str, ...] = ()
        # CDPATH may send `cd name` elsewhere: set in the environment, or named by the command.
        self.cdpath = False
        # The command defines a cd function or alias, so cd may not be the builtin.
        self.cd_shadowed = False
        # Argument reading left to this invocation (see ARGUMENT_SCAN_ALLOWANCE).
        # One cell, shared by every context derived from this one.
        self.reading = [ARGUMENT_SCAN_ALLOWANCE]


def command_context(ctx: Context, exec_dir: Optional[str] = None, certain: Optional[bool] = None) -> Context:
    """A command-local directory; nested shells never change their parent's cwd."""
    result = Context(ctx.tool_name, ctx.tool_input, ctx.project_root,
                     exec_dir if exec_dir is not None else ctx.exec_dir, ctx.home, ctx.permission_mode)
    result.cwd_certain = ctx.cwd_certain if certain is None else certain
    result.other_dirs = ctx.other_dirs if exec_dir is None else ()
    result.cdpath = ctx.cdpath
    result.cd_shadowed = ctx.cd_shadowed
    result.reading = ctx.reading
    return result


def uncertain_context(ctx: Context, *directories: str) -> Context:
    """Keep known possible directories for denies; none justifies an exemption."""
    result = command_context(ctx, certain=False)
    result.other_dirs = tuple(dict.fromkeys(ctx.other_dirs + tuple(directories)))
    return result


def home_dir(env: Env) -> str:
    """Absolute home directory. A missing, empty or relative HOME would give
    the `~/` globs an anchor no absolute path can match, so fall back to the
    password database (expanduser would return `/` for an empty HOME)."""
    home = env.get("HOME")
    if home and os.path.isabs(home):
        return home
    try:
        import pwd
        home = pwd.getpwuid(os.getuid()).pw_dir
    except (ImportError, KeyError, AttributeError):
        home = os.path.expanduser("~")
    if not home or not os.path.isabs(home):
        raise failure("cannot determine an absolute home directory (HOME=%r)" % env.get("HOME"))
    return home


def parse_payload(raw: str, env: Env, fallback_cwd: Optional[str] = None) -> Context:
    """Turn the raw stdin text into a Context, or raise a `failure` Denied."""
    if not raw or not raw.strip():
        raise failure("empty payload")
    try:
        payload = json.loads(raw)
    except ValueError as exc:
        raise failure("payload is not valid JSON: %s" % exc)
    return context_from_payload(payload, env, fallback_cwd)


def capy_tool_name(tool_name: str) -> Optional[str]:
    """The supported MCP suffix, independent of the registered server name."""
    match = CAPY_TOOL.fullmatch(tool_name)
    return match.group(1) if match else None


def context_from_payload(payload: object, env: Env, fallback_cwd: Optional[str] = None) -> Context:
    if not is_object(payload):
        raise failure("payload is not a JSON object")
    tool_name = payload.get("tool_name")
    if not isinstance(tool_name, str) or not tool_name:
        raise failure("payload has no tool_name")
    tool_input: object = payload.get("tool_input")
    if tool_input is None:
        tool_input = {}
    if not is_object(tool_input):
        raise failure("tool_input is not a JSON object")

    cwd = payload.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        cwd = fallback_cwd or os.getcwd()
    if not os.path.isabs(cwd):
        raise failure("payload cwd %r is not an absolute path" % cwd)
    exec_dir = os.path.normpath(cwd)

    project_root = env.get("KK_GUARD_PROJECT_ROOT") or env.get("CLAUDE_PROJECT_DIR") or exec_dir
    if not os.path.isabs(project_root):
        raise failure("project root %r is not an absolute path" % project_root)
    project_root = os.path.normpath(project_root)

    if capy_tool_name(tool_name):
        execution_cwd = tool_input.get("cwd", project_root)
        if not isinstance(execution_cwd, str) or not execution_cwd or "\0" in execution_cwd:
            raise failure("capy cwd must be a nonempty directory string without NUL bytes")
        # Capy uses literal paths, defaults to its selected project, and
        # resolves symlinks before '..'. Never expand ~ or shell variables.
        exec_dir = os.path.realpath(os.path.join(project_root, execution_cwd))

    mode = payload.get("permission_mode")
    if not isinstance(mode, str):
        mode = ""
    ctx = Context(tool_name, tool_input, project_root, exec_dir, home_dir(env), mode)
    ctx.cdpath = bool(env.get("CDPATH"))
    return ctx


# ---------------------------------------------------------------------------
# Declaration loading
# ---------------------------------------------------------------------------
def default_rules_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard-rules.json")


def rules_path(env: Env) -> str:
    return env.get("KK_GUARD_RULES") or default_rules_path()


def load_rules(path: str) -> JSONObject:
    """Load and validate the declaration, or raise a `failure` Denied."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            rules = json.load(handle)
    except OSError as exc:
        raise failure("cannot read rules file %s: %s" % (path, exc.strerror or exc))
    except ValueError as exc:
        raise failure("rules file %s is not valid JSON: %s" % (path, exc))
    if not is_object(rules):
        raise failure("rules file %s is not a JSON object" % path)
    version = rules.get("version")
    # `True in (1,)` and `1.0 in (1,)` both hold; require a real integer.
    if type(version) is not int or version not in SUPPORTED_VERSIONS:
        raise failure(
            "rules file %s declares version %r; this engine supports %s"
            % (path, version, ", ".join(str(v) for v in SUPPORTED_VERSIONS))
        )
    for key, kind in (("secrets", list), ("destructive", dict), ("tmp_roots", list), ("selfmod", list)):
        if not isinstance(rules.get(key), kind):
            raise failure("rules file %s: %r must be a %s" % (path, key, kind.__name__))
    if not all(isinstance(entry, str) for entry in rules["secrets"]):
        raise failure("rules file %s: every secrets entry must be a string" % path)
    return rules


# ---------------------------------------------------------------------------
# Glob matcher
# ---------------------------------------------------------------------------
def _glob_body_to_regex(body: str) -> str:
    """Translate the part of a permission glob after its anchor.

    `**/` is an optional run of directories, a trailing `/**` is "and
    anything beneath", `*` stays within one segment, `?` is one character.
    A trailing `/` names a directory and everything beneath it.
    """
    body = body.strip("/")
    out: List[str] = []
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if body.startswith("**/", i):
            out.append("(?:[^/]+/)*")
            i += 3
        elif body.startswith("**", i):
            out.append(".*")
            i += 2
        elif ch == "*":
            out.append("[^/]*")
            i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(ch))
            i += 1
    return "".join(out)


def validate_glob(pattern: object) -> None:
    """Reject glob shapes whose meaning here could differ from Claude Code's.

    Accepted anchors are `//` (absolute), `~/` (home), `./` (project root)
    and an unanchored pattern (project root, gitignore semantics). A single
    leading `/` is ambiguous between the two harness layers, and gitignore
    character classes and negation are not implemented; refusing them keeps
    the hook and the settings projection from reading one glob two ways.
    """
    if not isinstance(pattern, str) or not pattern:
        raise ValueError("empty glob")
    if pattern.startswith("/") and not pattern.startswith("//"):
        raise ValueError("glob %r: use // for an absolute path or ./ for the project root" % pattern)
    if pattern.startswith("!"):
        raise ValueError("glob %r: negation is not supported" % pattern)
    if "[" in pattern or "]" in pattern:
        raise ValueError("glob %r: character classes are not supported" % pattern)
    # Paths are normalised before matching, so a `.`, `..` or empty segment
    # could never match anything; refuse it rather than silently match nothing.
    if pattern.startswith(("//", "./")):
        body = pattern[2:]
    elif pattern == "~" or pattern.startswith("~/"):   # same anchor test as glob_to_regex
        body = pattern[1:]
    else:
        body = pattern
    body = body.strip("/")
    if body:
        for segment in body.split("/"):
            if segment in ("", ".", ".."):
                raise ValueError("glob %r: empty, . and .. segments can never match a normalised path" % pattern)


def glob_to_regex(pattern: str, project_root: str, home: str) -> Pattern[str]:
    """Compile a Claude Code permission glob into a regex over absolute paths.

    Anchors: `//` absolute, `~/` home, `./` or bare relative to the project
    root. A bare name with no `/` matches its basename at any depth under the
    anchor. A pattern ending in `/**` or `/` also matches the directory
    itself, so a Grep rooted at `~/.aws` is caught by `~/.aws/**`.
    """
    validate_glob(pattern)
    bare = False
    if pattern.startswith("//"):
        anchor, body = "/", pattern[2:]
    elif pattern == "~" or pattern.startswith("~/"):
        anchor, body = home, pattern[1:]
    elif pattern.startswith("./"):
        anchor, body = project_root, pattern[2:]
    else:
        # no anchor: gitignore semantics, a single segment matches at any depth
        anchor, body = project_root, pattern
        bare = "/" not in pattern.strip("/")

    beneath = body.endswith("/**") or body.endswith("/")
    if body.endswith("/**"):
        body = body[:-3]
    body = body.strip("/")
    if bare and body:
        core = "(?:[^/]+/)*" + _glob_body_to_regex(body)
    else:
        core = _glob_body_to_regex(body)

    anchor_re = re.escape(os.path.normpath(anchor).rstrip("/"))
    if core:
        regex = "^" + anchor_re + "/" + core
    else:
        regex = "^" + anchor_re
    # DOTALL so a newline inside a filename cannot escape `**`; \Z rather than
    # `$` so a trailing newline is part of the name, not ignored.
    regex += r"(?:/.*)?\Z" if beneath else r"\Z"
    return re.compile(regex, re.DOTALL)


def anchor_forms(path: str) -> List[str]:
    """The logical path and its canonical form, deduplicated.

    HOME and the project root routinely pass through symlinks (macOS `/tmp`
    and `/var/folders` live under `/private`; some hosts symlink `/home`).
    Globs are compiled against both so a call naming the physical path and
    a call naming the logical path are judged the same way.
    """
    forms = [path]
    canonical = os.path.realpath(path)
    if canonical != path:
        forms.append(canonical)
    return forms


class Policy(object):
    """The effective rules for one invocation, with globs compiled."""

    __slots__ = ("secrets", "destructive", "tmp_roots", "selfmod", "allow_patterns", "partial")

    def __init__(self, secrets: List[Tuple[str, Pattern[str]]], destructive: Dict[str, List[Rule]],
                 tmp_roots: List[str], selfmod: List[Tuple[str, str]]) -> None:
        self.secrets = secrets          # list of (glob, compiled regex)
        self.destructive = destructive  # map category -> rules with compiled predicates
        self.tmp_roots = tmp_roots
        self.selfmod = selfmod          # list of (entry, absolute protected path)
        self.allow_patterns: List[Pattern[str]] = []  # compiled regexes, destructive checks only
        self.partial = False            # the command under check may gain operands


def toolbox_home(env: Env, home: str) -> str:
    # Claude runs its managed plugin in place, even before the dispatcher is
    # published. Recognize the release-plugin.sh layout in the standalone engine.
    suffix = "/klaude-plugin/scripts/guard/guard.py"
    engine = os.path.realpath(__file__)
    if engine.endswith(suffix):
        version_dir = engine[:-len(suffix)]
        releases = os.path.dirname(version_dir)
        installed = os.path.dirname(releases)
        if (os.path.basename(releases) == "releases" and os.path.isfile(os.path.join(installed, "state.json"))
                and os.path.isfile(os.path.join(version_dir, "kk", "payload.json"))):
            return installed
    if env.get("KK_HOME"):
        return env["KK_HOME"]
    # An unwrapped tool may only have the installer's stable dispatcher link.
    link = os.path.join(home, ".local", "bin", "kk")
    if os.path.islink(link):
        target = os.path.realpath(link)
        installed = os.path.dirname(os.path.dirname(target))
        if target == os.path.join(installed, "bin", "kk") and os.path.isfile(os.path.join(installed, "state.json")):
            # The link lives in a shared directory. A different program can
            # own this exact name and keep an unrelated journal beside it.
            recorded: Sequence[str]
            try:
                recorded = installed_paths(installed)
            except Denied:
                recorded = ()  # This candidate has no verifiable toolbox identity.
            link_parent = os.path.realpath(os.path.dirname(link))
            for path in recorded:
                if os.path.basename(path) == "kk" and os.path.realpath(os.path.dirname(path)) == link_parent:
                    return installed
    data = env.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    return os.path.join(data, "kk")


def installed_paths(home: str) -> List[str]:
    """Paths recorded before publication, including files in shared Codex directories."""
    journal = os.path.join(home, "state.json")
    try:
        with open(journal, encoding="utf-8") as handle:
            state = json.load(handle)
    except FileNotFoundError:
        return []  # Plugin-only install, or first install before the first state write.
    except (OSError, ValueError) as exc:
        raise failure("cannot read toolbox ownership from %s: %s" % (journal, exc))
    if (not is_object(state) or type(state.get("format_version")) is not int
            or state["format_version"] != 1 or not isinstance(state.get("installed_paths"), list)
            or not all(isinstance(path, str) and os.path.isabs(path) and "\0" not in path
                       for path in state["installed_paths"])):
        raise failure("invalid toolbox ownership record in %s" % journal)
    return state["installed_paths"]


def compile_policy(rules: JSONObject, ctx: Context, env: Optional[Env] = None) -> Policy:
    """Compile the secrets globs against every anchor form (see
    `anchor_forms`). One glob yields one regex per (root, home) combination
    that differs; `secrets_match` reports the glob, not the regex."""
    secrets: List[Tuple[str, Pattern[str]]] = []
    roots = anchor_forms(ctx.project_root)
    homes = anchor_forms(ctx.home)
    for glob in rules["secrets"]:
        try:
            for root in roots:
                for home in homes:
                    secrets.append((glob, glob_to_regex(glob, root, home)))
            # Absolute directory rules may use a platform alias such as /tmp.
            # Capy supplies the physical cwd, so retain both directory spellings.
            if glob.startswith("//") and glob.endswith("/**"):
                directory = glob[1:-3]
                if not pathname_glob.has_magic(directory):
                    physical = os.path.realpath(directory)
                    if physical != directory:
                        prefix = re.escape(physical.rstrip("/"))
                        secrets.append((glob, re.compile(prefix + r"(?:/.*)?\Z", re.DOTALL)))
        except (ValueError, re.error) as exc:
            raise failure("cannot compile secrets glob %r: %s" % (glob, exc))
    env = os.environ if env is None else env
    path_tokens = {
        "$KK_HOME": toolbox_home(env, ctx.home),
        "$XDG_CONFIG_HOME": env.get("XDG_CONFIG_HOME") or os.path.join(ctx.home, ".config"),
        "$CODEX_HOME": env.get("CODEX_HOME") or os.path.join(ctx.home, ".codex"),
        # zsh reads $ZDOTDIR/.zshenv, or ~/.zshenv, before every command it runs, Codex hooks included.
        "$ZDOTDIR": env.get("ZDOTDIR") or ctx.home,
    }
    selfmod: List[Tuple[str, str]] = []
    for entry in rules["selfmod"]:
        if entry == "$KK_HOME/state.json#installed_paths":
            for owned in installed_paths(path_tokens["$KK_HOME"]):
                selfmod.extend((owned, path) for path in resolve(owned, ctx.project_root, ctx.home))
            continue
        if not isinstance(entry, str) or not entry:
            raise failure("every selfmod entry must be a nonempty path")
        base = entry[:-3] if entry.endswith("/**") else entry
        if any(ch in base for ch in "*?[]"):
            raise failure("selfmod paths support only a trailing /**: %r" % entry)
        token, _, suffix = base.partition("/")
        if token in path_tokens:
            anchor = path_tokens[token]
            if not os.path.isabs(anchor):
                # Relative environment paths start in the hook process directory.
                # A tool's payload cwd can be somewhere else entirely.
                anchor = os.path.join(os.getcwd(), anchor)
            base = os.path.join(anchor, suffix)
        elif base.startswith("//"):
            base = base[1:]
        selfmod.extend((entry, path) for path in resolve(base, ctx.project_root, ctx.home))
    destructive: Dict[str, List[Rule]] = {}
    for category, entries in rules["destructive"].items():
        if not is_array(entries):
            raise failure("destructive category %r must contain a list" % category)
        destructive[category] = []
        for entry in entries:
            if not is_object(entry) or not all(isinstance(entry.get(k), str) and entry[k]
                                                     for k in ("program", "reason")):
                raise failure("destructive rules require a program and reason")
            if set(entry) - {"program", "reason", "subcommand", "flags_any", "flags_all", "flags_none", "exempt", "codex"}:
                raise failure("unknown destructive rule field")
            rule = dict(entry)
            sub = rule.get("subcommand", [])
            rule["subcommand"] = [sub] if isinstance(sub, str) else sub
            if not is_array(rule["subcommand"]) or not all(isinstance(s, str) and s for s in rule["subcommand"]):
                raise failure("subcommand must be a string or list of strings")
            if "exempt" in rule and rule["exempt"] != "targets_under_tmp":
                raise failure("unknown destructive exemption")
            for key in ("flags_any", "flags_all", "flags_none"):
                if key not in rule:
                    continue
                patterns = rule[key]
                if not is_array(patterns) or not all(isinstance(p, str) for p in patterns):
                    raise failure("%s must be a list of regex strings" % key)
                try:
                    rule[key] = [re.compile(p) for p in patterns]
                except re.error as exc:
                    raise failure("invalid %s regex: %s" % (key, exc))
            destructive[category].append(rule)
    tmp_roots: List[str] = []
    for root in rules["tmp_roots"]:
        if root == "$TMPDIR":
            root = env.get("TMPDIR", "")
            if not root:
                continue
        if not isinstance(root, str) or not os.path.isabs(root):
            raise failure("temporary roots must be absolute paths")
        tmp_roots.append(os.path.realpath(root))
    return Policy(secrets, destructive, tmp_roots, selfmod)


# ---------------------------------------------------------------------------
# Configuration: independently validated additions and user exceptions
# ---------------------------------------------------------------------------
def config_object(value: object, allowed: Collection[str], location: str, messages: List[str],
                  version: bool = False) -> JSONObject:
    if not is_object(value):
        raise ValueError("%s must be an object" % location)
    if version and (type(value.get("version")) is not int or value["version"] not in SUPPORTED_VERSIONS):
        raise ValueError("unsupported config version %r" % value.get("version"))
    for key in sorted(set(value) - set(allowed)):
        messages.append("%s: unknown key %r ignored" % (location, key))
    return value


def string_list(value: object, key: str) -> List[str]:
    if not is_array(value) or not all(isinstance(item, str) and item for item in value):
        raise ValueError("%s must be a list of nonempty strings" % key)
    return value


def read_config(path: str, validate: Callable[[Any, List[str]], T], messages: List[str]) -> Optional[T]:
    """Missing is normal. Invalid contents never partially apply a layer."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            value = json.load(handle)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        messages.append("%s: %s" % (path, exc))
        return None
    notes: List[str] = []
    result: Optional[T]
    try:
        result = validate(value, notes)
    except (ValueError, re.error, Denied) as exc:
        problem = exc.detail if isinstance(exc, Denied) else str(exc)
        notes.append(problem)
        result = None
    messages.extend("%s: %s" % (path, note) for note in notes)
    return result


def project_policy(value: object, ctx: Context, env: Env, messages: List[str]) -> Policy:
    value = config_object(value, {"version", "secrets", "destructive", "selfmod"}, "project config", messages, version=True)
    secrets = string_list(value.get("secrets", []), "secrets")
    for glob in secrets:
        validate_glob(glob)
        if (not glob.startswith(("./**/", "~/", "//")) or glob.endswith("/")
                or (glob.startswith("//") and not glob.endswith("/**"))):
            raise ValueError("secrets glob %r must use ./**/<name>, ~/<path> or //<path>/**" % glob)
    selfmod = string_list(value.get("selfmod", []), "selfmod")
    destructive = value.get("destructive", {})
    if not is_object(destructive) or not all(category for category in destructive):
        raise ValueError("destructive must be an object with nonempty category names")
    return compile_policy({"secrets": secrets, "destructive": destructive,
                           "selfmod": selfmod, "tmp_roots": []}, ctx, env)


def user_exceptions(value: object, ctx: Context,
                    messages: List[str]) -> Tuple[Set[str], List[Pattern[str]], bool]:
    value = config_object(value, {"version", "projects"}, "user config", messages, version=True)
    projects = value.get("projects")
    if not is_object(projects):
        raise ValueError("projects must be an object")
    entries: Dict[str, Tuple[List[str], List[Pattern[str]], bool]] = {}
    for path, entry in projects.items():
        if path != "*" and (not os.path.isabs(path) or "\0" in path):
            raise ValueError("project key %r must be * or an absolute path" % path)
        entry = config_object(entry, {"disable_categories", "allow_patterns", "disable_selfmod"},
                      "projects[%r]" % path, messages)
        entry_categories = string_list(entry.get("disable_categories", []), "disable_categories")
        entry_patterns = string_list(entry.get("allow_patterns", []), "allow_patterns")
        entry_selfmod = entry.get("disable_selfmod", False)
        if type(entry_selfmod) is not bool:
            raise ValueError("disable_selfmod must be a boolean")
        entries[path] = (entry_categories, [re.compile(pattern) for pattern in entry_patterns], entry_selfmod)
    root = os.path.realpath(ctx.project_root)
    matches = [path for path in entries if path != "*" and
               (root == os.path.normpath(path) or root.startswith(os.path.normpath(path).rstrip("/") + "/"))]
    selected = ["*"]
    if matches:
        selected.append(max(matches, key=lambda path: len(os.path.normpath(path))))
    categories: Set[str] = set()
    patterns: List[Pattern[str]] = []
    disable_selfmod = False
    for path in selected:
        if path in entries:
            extra_categories, extra_patterns, extra_selfmod = entries[path]
            categories.update(extra_categories)
            patterns.extend(extra_patterns)
            disable_selfmod = disable_selfmod or extra_selfmod
    return categories, patterns, disable_selfmod


def effective_policy(rules: JSONObject, ctx: Context, env: Env) -> Tuple[Policy, List[str]]:
    """Compile the baseline first; configs cannot conceal a broken declaration."""
    policy = compile_policy(rules, ctx, env)
    messages: List[str] = []
    project_path = env.get("KK_GUARD_PROJECT_CONFIG") or os.path.join(ctx.project_root, ".claude", "kk-guard.json")
    additions = read_config(project_path, lambda value, notes: project_policy(value, ctx, env, notes), messages)
    if additions is not None:
        policy.secrets.extend(additions.secrets)
        policy.selfmod.extend(additions.selfmod)
        for category, entries in additions.destructive.items():
            policy.destructive.setdefault(category, []).extend(entries)
    user_path = env.get("KK_GUARD_USER_CONFIG") or os.path.join(ctx.home, ".claude", "kk-guard.json")
    exceptions = read_config(user_path, lambda value, notes: user_exceptions(value, ctx, notes), messages)
    if exceptions is not None:
        categories, policy.allow_patterns, disable_selfmod = exceptions
        policy.destructive = {key: entries for key, entries in policy.destructive.items() if key not in categories}
        if disable_selfmod:
            policy.selfmod = []
    return policy, messages


# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------
def expand_tilde(path: str, home: str) -> str:
    if path == "~":
        return home
    if path.startswith("~/"):
        return os.path.join(home, path[2:])
    return path


def resolve(path: str, exec_dir: str, home: str) -> Tuple[str, str]:
    """Return (requested, resolved) absolute paths for a tool argument.

    `requested` is the argument after `~` expansion, joining onto the
    execution directory and lexical normalisation; `resolved` follows
    symlinks. Deny rules apply when either matches, mirroring Claude Code.

    `realpath` runs on the un-normalised path: collapsing `..` first would
    turn `/tmp/link/../x` into `/tmp/x` before the symlink is followed, while
    the kernel resolves `link` first and lands beside the link's target.
    """
    path = expand_tilde(path, home)
    if not os.path.isabs(path):
        path = os.path.join(exec_dir, path)
    requested = os.path.normpath(path)
    resolved = os.path.realpath(path)
    return requested, resolved


def secrets_match(paths: Sequence[str], policy: Policy) -> Optional[str]:
    """The first secrets glob matching any of `paths`, or None."""
    for glob, regex in policy.secrets:
        for candidate in paths:
            if regex.match(candidate):
                return glob
    return None


def selfmod_match(paths: Sequence[str], policy: Policy) -> Optional[str]:
    """Protect both sides of a directory move, with path-component boundaries."""
    for entry, protected in policy.selfmod:
        for path in paths:
            if (path == protected or path.startswith(protected.rstrip("/") + "/")
                    or protected.startswith(path.rstrip("/") + "/")):
                return entry
    return None


def check_path(path: str, ctx: Context, policy: Policy, action: str, mutation: bool = False) -> None:
    if not policy.secrets and not policy.selfmod:
        return  # a destructive-only pass: nothing here can match
    paths = [form for directory in (ctx.exec_dir,) + ctx.other_dirs
             for form in resolve(path, directory, ctx.home)]
    glob = secrets_match(paths, policy)
    if glob:
        raise Denied("secrets", "%s of %s matches %s" % (action, path, glob))
    entry = selfmod_match(paths, policy) if mutation else None
    if entry:
        # Rule syntax marks an absolute path with a leading //; name the path itself.
        raise Denied("selfmod", "%s of %s affects %s" % (action, path, entry[1:] if entry.startswith("//") else entry))


# ---------------------------------------------------------------------------
# Shell structure. Keep raw spelling and decoded operands separate from prose.
# ---------------------------------------------------------------------------
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SEPARATORS = {"&&", "||", ";", "|", "|&", "&", "\n"}
CHAIN_SEPARATORS = SEPARATORS - {"|", "|&"}
REDIRECTIONS = {">", ">>", ">|", "&>", "&>>", "<", "<>", ">&", "<&", "<<", "<<-", "<<<"}
SHELL_OPERATORS = sorted(SEPARATORS | REDIRECTIONS | {"(", ")"}, key=len, reverse=True)
WRAPPERS = {
    "env", "nohup", "time", "nice", "ionice", "caffeinate", "stdbuf", "command",
    "builtin", "exec", "xargs", "noglob", "nocorrect", "setsid", "flock", "watch",
    "timeout", "then", "do", "else", "elif", "if", "while", "until", "busybox",
    "toybox", "sudo",
}
WRAPPER_OPTIONS_WITH_ARG = {
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "nice": {"-n", "--adjustment"},
    "ionice": {"-c", "--class", "-n", "--classdata", "-p", "--pid"},
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
    "xargs": {"-I", "-i", "-n", "-P", "-d", "-a", "-L", "-s", "-E", "--max-args",
              "--max-procs", "--delimiter", "--arg-file", "--max-lines", "--max-chars",
              "--eof", "--replace"},
    "watch": {"-n", "--interval"},
    "flock": {"-w", "--timeout", "-E", "--conflict-exit-code"},
    "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
    "caffeinate": {"-t", "-w"},
    "sudo": {"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt", "-C", "-T"},
}
WRAPPER_POSITIONAL = {"timeout": 1, "flock": 1}
SHELLS = {"sh", "bash", "zsh", "ksh", "dash", "ash", "fish", "csh", "tcsh"}
INTERPRETERS = {"python", "python2", "python3", "pythonw", "perl", "ruby", "node",
                "deno", "bun", "osascript", "rscript", "r", "php", "lua", "julia"}
NO_INTERPRETERS: FrozenSet[str] = frozenset()
DATA_SINKS = {"cat", "tee", "printf"}
# Words that open and end a group or a compound command whose output can be
# piped as one. `repeat`, and `end` for `foreach`, are zsh's. A function body
# and a `foreach` list bring a { or (.
BLOCK_OPENINGS = {"(", "{", "if", "case", "for", "while", "until", "select", "repeat"}
BLOCK_ENDS = {"fi", "done", "esac", "end"}
FD_NAME = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}\Z")
# Built-in commands that keep a `-F -` file as message text and never run it,
# with the long spelling of -F. Any other subcommand may be an alias or an
# extension that starts a shell; gh accepts aliases under `pr` and `issue` too.
STDIN_TEXT = {
    ("git", "commit"): "--file",
    ("gh", "pr", "create"): "--body-file", ("gh", "pr", "edit"): "--body-file",
    ("gh", "pr", "comment"): "--body-file", ("gh", "pr", "review"): "--body-file",
    ("gh", "pr", "merge"): "--body-file", ("gh", "issue", "create"): "--body-file",
    ("gh", "issue", "edit"): "--body-file", ("gh", "issue", "comment"): "--body-file",
}
MAX_SHELL_DEPTH = 32


def defang(text: str) -> str:
    """Mask multiword quoted prose; retain single words and glued quotes."""
    text = text.replace("\\", "")
    out: List[str] = []
    i = 0
    for match in QUOTED.finditer(text):
        before = text[match.start() - 1] if match.start() else " "
        after = text[match.end()] if match.end() < len(text) else " "
        inner = match.group()[1:-1]
        glued = not before.isspace() or not after.isspace()
        out.extend((text[i:match.start()], inner if glued or not any(c.isspace() for c in inner) else "Q"))
        i = match.end()
    return "".join(out) + text[i:]


def strip_quotes(text: str) -> str:
    """Decode one shell word without splitting a quoted path at its spaces."""
    tokens, _, _ = _shell_scan(text)
    return " ".join(token.value for token in tokens)


def basename(token: str) -> str:
    return token.rsplit("/", 1)[-1]


def is_interpreter(program: str) -> bool:
    return program in INTERPRETERS or re.fullmatch(r"python[23](?:\.\d+)?", program) is not None


def interpreter_language(program: str) -> str:
    if program.startswith("python"):
        return "python"
    if program in {"node", "deno", "bun"}:
        return "javascript"
    return "r" if program == "rscript" else program


def program_indices(words: Sequence[str]) -> Iterator[int]:
    """Yield wrappers as well as their program, so sudo cannot disappear."""
    i = 0
    while i < len(words):
        word = words[i]
        if ASSIGNMENT.match(word) or word in ("!", "{", "}"):
            i += 1
            continue
        program = basename(word)
        yield i
        if program not in WRAPPERS:
            return
        i += 1
        takes_arg = WRAPPER_OPTIONS_WITH_ARG.get(program, set())
        while i < len(words) and words[i].startswith("-") and words[i] != "-":
            option = words[i]
            i += 1
            if option == "--":
                break
            if option in takes_arg:
                i += 1
            elif not option.startswith("--"):
                # A value-taking short flag ends the cluster, e.g. -iC /dir.
                for j, char in enumerate(option[1:], 1):
                    if "-" + char in takes_arg:
                        if j == len(option) - 1:
                            i += 1
                        break
        i += WRAPPER_POSITIONAL.get(program, 0)


def program_index(words: Sequence[str]) -> Optional[int]:
    """The final command after assignments and wrappers, including option values."""
    indices = list(program_indices(words))
    if not indices or basename(words[indices[-1]]) in WRAPPERS:
        return None
    return indices[-1]


class ShellToken(object):
    __slots__ = ("value", "raw", "operator", "pattern", "feeds", "braces", "heredoc")

    def __init__(self, value: str, raw: str, operator: bool = False, pattern: Optional[str] = None,
                 feeds: bool = False, braces: int = 0) -> None:
        self.value, self.raw, self.operator = value, raw, operator
        self.pattern = pattern
        self.feeds = feeds  # The word holds a `>(...)`: a command reads what is written to it.
        # Unquoted { less unquoted }. Not zero when the word opens or closes a
        # brace group; zsh takes `{cmd` and `cmd}` for that too. `${x}` is zero.
        self.braces = braces
        # A heredoc's delimiter word carries the body the heredoc gives.
        self.heredoc: Optional[str] = None


class ShellBody(object):
    __slots__ = ("text", "languages", "position", "kind", "holder", "output")

    def __init__(self, text: str, languages: Optional[FrozenSet[str]] = None, position: int = 0, kind: str = "",
                 output: bool = False) -> None:
        # None denotes shell code. A heredoc flowing to the command's output
        # also takes the languages of any interpreters that read that output.
        self.text, self.languages, self.position = text, languages, position
        # A substitution's opening, `$(`, `<(`, `>(` or a backtick, and the token whose word holds
        # it. A substitution in a heredoc body has no token of its own.
        self.kind = kind
        self.holder: Optional[int] = None
        # A heredoc body that only reaches the command's output: it is checked when that output runs.
        self.output = output


def split_segments(tokens: Iterable[ShellToken],
                   separators: Collection[str] = SEPARATORS) -> Iterator[List[ShellToken]]:
    segment: List[ShellToken] = []
    for token in tokens:
        if token.operator and token.value in separators:
            if segment:
                yield segment
            segment = []
        else:
            segment.append(token)
    if segment:
        yield segment


def command_tokens(tokens: Sequence[ShellToken]) -> List[ShellToken]:
    """Remove redirections, their targets and adjacent numeric descriptors."""
    words: List[ShellToken] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token.operator and token.value in REDIRECTIONS:
            i += 2
            continue
        if not token.operator:
            words.append(token)
        i += 1
    return words


def command_words(tokens: Sequence[ShellToken]) -> List[str]:
    return [token.value for token in command_tokens(tokens)]


def command_position_tokens(text: str) -> Iterator[str]:
    tokens, _, _ = _shell_scan(text)
    for segment in split_segments(tokens):
        words = command_words(segment)
        index = program_index(words)
        if index is not None:
            yield basename(words[index])


def reads_stdin_as_text(words: Sequence[str]) -> bool:
    """A STDIN_TEXT command given `-F -`, spelled plainly.

    Anything before the program, a path to it or an option before the
    subcommand keeps the body scanned: xargs turns stdin into arguments, `./git`
    is some other program, and `git -c` can name one that reads stdin. Git and
    gh configuration already in place is not read, so a program it names that
    reads stdin goes unseen.
    """
    if list(program_indices(words)) != [0]:
        return False
    command = next((key for key in STDIN_TEXT if tuple(words[:len(key)]) == key), None)
    if command is None:
        return False
    args = list(words[len(command):])
    # `git commit -p` answers its prompts from stdin before it reads the message.
    # Git accepts a long option cut short, such as `--inter`.
    if command[0] == "git" and any(
            re.fullmatch(r"-[A-Za-z]*p[A-Za-z]*", arg)
            or (len(arg) > 2 and ("--patch".startswith(arg) or "--interactive".startswith(arg))) for arg in args):
        return False
    option = STDIN_TEXT[command]
    return any(arg in ("-F-", option + "=-") or (arg in ("-F", option) and value == "-")
               for arg, value in zip(args, args[1:] + [""]))


def _keyword(token: ShellToken) -> str:
    """A word as the shell reads it for a reserved word: line continuations are gone before that."""
    return "" if token.operator else token.raw.replace("\\\n", "")


def _closes(token: ShellToken) -> bool:
    return token.raw == ")" or token.braces < 0


def _pipeline_reader(tokens: Sequence[ShellToken], grouped: bool = False) -> Tuple[bool, FrozenSet[str], bool]:
    """Whether a pipeline runs its input as shell, which languages read it, and whether it flows on.

    The first two are false and empty when every program keeps its input as data. A
    redirect on a group feeds all of its commands. A group after a pipe can
    hold a shell past the separator the caller stops at, and so can the line
    after a pipe that ends this one, or a process substitution that takes the
    output. Data sinks pass the body on and `git commit` prints its subject
    line, so none of them keeps the body as data then. `grouped` says the
    pipeline sits at the edge of a group: a data sink there still keeps the
    body, a STDIN_TEXT command does not. The input flows on, out of the
    pipeline, when no program but sinks and STDIN_TEXT commands takes it.
    """
    # A subshell that opens and ends inside the pipeline shows all of its commands: `cat <<EOF |
    # (python3)`. Half of one does not, and neither does a process substitution or an open pipe.
    # A brace never shows a whole group: bash wants a `;` before `}`, and a `}` that is an
    # argument closes a group in zsh only. A redirect's operand is a name, whatever it holds.
    depth = 0
    hidden = bool(tokens) and tokens[-1].operator and tokens[-1].value in {"|", "|&"}
    operand = False
    for token in tokens:
        hidden = hidden or token.feeds
        if not operand:
            if token.raw == "(":
                depth += 1
            elif token.raw == ")":
                hidden = hidden or depth == 0
                depth -= depth > 0
            hidden = hidden or token.raw in ("{", "}")
        operand = token.operator and token.value in REDIRECTIONS
    hidden = hidden or depth > 0
    # A STDIN_TEXT command is taken as text only with no group in the pipeline at all.
    unseen = hidden or any(token.raw in ("(", ")", "{", "}") for token in tokens)
    odd = False
    for segment in split_segments(tokens):
        words = command_words(segment)
        index = program_index(words)
        if index is None:
            continue
        program = basename(words[index])
        if program in DATA_SINKS:
            # Only the sink itself keeps the body: `./cat` is some other program, xargs makes
            # arguments of the body, and `env -S` puts a command of its own before the sink.
            # What is out of sight gets the body from a sink as well, whatever follows it.
            odd = (odd or hidden or words[index] != program
                   or any(basename(words[i]) == "xargs" for i in program_indices(words))
                   or any(name in ("-S", "--split-string") for name, _, _ in env_options(words)))
        elif reads_stdin_as_text(words):
            # Its output carries the subject line on, so it keeps the body only when all of the
            # pipeline is in sight. A program after it is still the one to name.
            odd = odd or unseen or grouped
        else:
            # What came before an interpreter may have run the body as shell already.
            if is_interpreter(program):
                return odd, frozenset([interpreter_language(program)]), False
            return True, NO_INTERPRETERS, False
    return hidden or odd, NO_INTERPRETERS, True


def _piped_blocks(tokens: Sequence[ShellToken]) -> Tuple[int, List[int], List[Readers]]:
    """Where the first group or block opens, and what the piped ends after each point may run.

    A heredoc between an opening and a piped end may sit inside that block. Its
    data sink then writes to the pipe: `if x; then cat <<EOF ... fi | bash`.
    Ends are not matched to their openings: a `)` also closes a case pattern,
    so a count could be led astray. Any opening before the heredoc makes every
    later end count, and with none before it the heredoc is outside them all.

    Returns the first opening, the piped ends in order, and for each of them
    `_pipeline_reader`'s first two answers joined over that end and all later ones.
    """
    # `{cmd` opens a group in zsh only where a command starts; as an argument it is a word.
    opened = next((i for i, token in enumerate(tokens) if _keyword(token) in BLOCK_OPENINGS or token.raw == "("
                   or (token.braces > 0 and (i == 0 or tokens[i - 1].operator))), len(tokens))
    ends: List[int] = []
    readers: List[Readers] = []
    start = 0
    for end in range(len(tokens) + 1):
        if end < len(tokens) and not (tokens[end].operator and tokens[end].value in CHAIN_SEPARATORS):
            continue
        # `fi`, `done` and `esac` end a block where a command starts, and right after another end.
        closes: List[int] = []
        expected = True
        for i in range(start, end):
            expected = _closes(tokens[i]) or (expected and _keyword(tokens[i]) in BLOCK_ENDS)
            if expected:
                closes.append(i)
        # Each end has its own pipe: in `fi | bash)` the `)` ends an outer group that goes nowhere.
        for n, index in enumerate(closes):
            tail = tokens[index + 1:closes[n + 1] if n + 1 < len(closes) else end]
            # The output goes on through a pipe or a process substitution, after any redirects.
            # A word there instead is a case arm's command: `a) echo x`.
            k = 0
            while k + 1 < len(tail) and tail[k].operator and tail[k].value in REDIRECTIONS:
                k += 2
            fed = any(token.feeds for token in tail[:k])
            if fed or (k < len(tail) and tail[k].operator and tail[k].value in {"|", "|&"}):
                shell, code, _ = _pipeline_reader(tail[k:])
                if fed or shell or code:
                    ends.append(index)
                    readers.append((fed or shell, code))
        start = end + 1
    for n in range(len(readers) - 2, -1, -1):
        readers[n] = (readers[n][0] or readers[n + 1][0], readers[n][1] | readers[n + 1][1])
    return opened, ends, readers


def _heredoc_consumer(tokens: Sequence[ShellToken], position: int,
                      blocks: Blocks) -> Tuple[bool, FrozenSet[str], bool]:
    """Whether the heredoc or here-string at `position` may be run as shell, and as interpreter code,
    and whether it flows out of its pipeline into the command's output.

    `blocks` is `_piped_blocks(tokens)`, and `tokens` the whole command: what
    follows the body decides where a data sink's output goes.
    """
    # Inspect the whole pipeline: `cat <<EOF | ./import.sh` feeds executable
    # or unknown input even though the first process is a known data sink.
    start = position
    while start and not (tokens[start - 1].operator and tokens[start - 1].value in CHAIN_SEPARATORS):
        start -= 1
    # A group this pipeline starts in holds it, not the reverse, and so does one that ends
    # after it on the same line: `(cd d && cat <<<text)`. That end is in `blocks`.
    inner = start
    while inner < position and tokens[inner].raw in ("(", "{"):
        inner += 1
    # A case arm, `pattern) command`: what stands before that `)` is no command. A `)` with a
    # redirect after it ends a group the redirect feeds, and stays in the pipeline. So does one
    # before bash's `{name}<file`, the only word that can follow a group.
    arm = depth = 0
    for i in range(inner, position - 1):
        if tokens[i].raw == "(":
            depth += 1
        elif tokens[i].raw == ")" and depth:
            depth -= 1
        elif tokens[i].raw == ")" and not tokens[i + 1].operator and not (
                FD_NAME.match(_keyword(tokens[i + 1])) and tokens[i + 2].operator
                and tokens[i + 2].value in REDIRECTIONS):
            arm = i + 1
    inner = max(inner, arm)
    # Only `)` marks that end: it is always an operator, where a `}` may be part of a redirect's operand.
    end = position
    while end < len(tokens) and not (tokens[end].operator and tokens[end].value in CHAIN_SEPARATORS) and not (
            tokens[end].raw == ")" and not any(token.raw == "(" for token in tokens[position:end])):
        end += 1
    closed = end < len(tokens) and tokens[end].raw == ")"
    shell, code, flows = _pipeline_reader(tokens[inner:end], inner > start or closed)
    if not flows:
        return shell, code, False
    if closed:
        # A STDIN_TEXT command after that end shares the line with a group, so it is no text reader.
        rest = end
        while rest < len(tokens) and not (tokens[rest].operator and tokens[rest].value in CHAIN_SEPARATORS):
            rest += 1
        shell = shell or any(reads_stdin_as_text(command_words(segment))
                             for segment in split_segments(tokens[end:rest]))
    # No command: the redirect opens a descriptor for a later one, as in `exec 3<<EOF`.
    if all(program_index(command_words(segment)) is None for segment in split_segments(tokens[inner:end])):
        shell = True
    # What the body flows on to is one more reader, next to those in the pipeline itself.
    opened, ends, readers = blocks
    later = bisect.bisect_left(ends, end)
    if opened < position and later < len(ends):
        shell, code = shell or readers[later][0], code | readers[later][1]
    return shell, code, True


def _heredoc_bodies(tokens: Sequence[ShellToken], heredocs: Sequence[Tuple[int, str]]) -> List[ShellBody]:
    """The heredoc bodies something may run, decided once the command around them is lexed."""
    if not heredocs:
        return []
    blocks = _piped_blocks(tokens)
    bodies: List[ShellBody] = []
    for position, body in heredocs:
        shell, code, out = _heredoc_consumer(tokens, position, blocks)
        # A body that reaches the output waits for what the output runs: `bash -c "$(cat <<EOF`.
        if code or out:
            bodies.append(ShellBody(body, code, position, output=out))
        if shell or out:
            bodies.append(ShellBody(body, position=position, output=not shell))
    return bodies


def _substitution(text: str, i: int, depth: int) -> Tuple[ShellBody, int]:
    """Read one executable body; the recursive lexer respects heredoc spans."""
    if text.startswith(("$(", "<(", ">("), i):
        _, _, end = _shell_scan(text, i + 2, ")", depth + 1)
        return ShellBody(text[i + 2:end], kind=text[i:i + 2]), end + 1
    if text[i] == "`":
        j = i + 1
        while j < len(text):
            if text[j] == "\\":
                j += 2
            elif text[j] == "`":
                return ShellBody(text[i + 1:j], kind="`"), j + 1
            else:
                j += 1
        raise failure("unterminated backtick substitution")
    # Callers only start here at a substitution; anything else is a lexer fault.
    raise failure("no substitution at offset %d" % i)


def _heredoc_substitutions(text: str, depth: int) -> List[ShellBody]:
    # Quotes in an expandable heredoc are data, not shell quote delimiters.
    bodies: List[ShellBody] = []
    i = 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] in "\\$`\n":
            i += 2
            continue
        if text.startswith("$(", i) or text[i] == "`":
            body, i = _substitution(text, i, depth)
            bodies.append(body)
        else:
            i += 1
    return bodies


OCTAL_ESCAPE = re.compile(r"[0-7]{1,3}")
HEX_ESCAPE = {"x": re.compile(r"[0-9a-fA-F]{1,2}"), "u": re.compile(r"[0-9a-fA-F]{1,4}"),
              "U": re.compile(r"[0-9a-fA-F]{1,8}")}


def _ansi_escape(text: str, i: int) -> Tuple[str, int]:
    """Decode an escape inside Bash's $'...' without evaluating shell text."""
    char = text[i + 1]
    simple = {"a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f",
              "n": "\n", "r": "\r", "t": "\t", "v": "\v", "\\": "\\", "'": "'", '"': '"'}
    if char in simple:
        return simple[char], i + 2
    if char == "c" and i + 2 < len(text):
        return chr(ord(text[i + 2].upper()) & 31), i + 3
    if char in "01234567":
        match = OCTAL_ESCAPE.match(text, i + 1)  # In place: a slice per escape copies the rest of the text.
        assert match is not None  # char itself is an octal digit.
        return chr(int(match.group(), 8) % 256), i + 1 + len(match.group())
    if char in "xuU":
        match = HEX_ESCAPE[char].match(text, i + 2)
        if match:
            return chr(int(match.group(), 16)), i + 2 + len(match.group())
    return "\\" + char, i + 2


def _shell_scan(text: str, start: int = 0, stop: str = "",
                depth: int = 0) -> Tuple[List[ShellToken], List[ShellBody], int]:
    """Quote-aware lexer; consume heredocs before interpreting their contents.

    Returns (tokens, executable bodies, end offset). Substitution output is
    represented by Q in operand words; its original code is inspected through
    a separate body. This prevents literal heredoc prose becoming operands.
    """
    if depth > MAX_SHELL_DEPTH:
        raise failure("shell nesting exceeds the inspection limit")
    tokens: List[ShellToken] = []
    bodies: List[ShellBody] = []
    pending: List[Tuple[int, str, bool, bool]] = []
    heredocs: List[Tuple[int, str]] = []
    i, group_depth = start, 0
    while i < len(text):
        ch = text[i]
        if stop and ch == stop and group_depth == 0:
            return tokens, bodies + _heredoc_bodies(tokens, heredocs), i
        if ch in " \t":
            i += 1
            continue
        if ch == "#":
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            continue
        operator = next((op for op in SHELL_OPERATORS if text.startswith(op, i)), None)
        if text.startswith(("$(", "<(", ">("), i):
            operator = None
        if operator:
            if operator == "(":
                group_depth += 1
            elif operator == ")":
                group_depth -= 1
            # An unquoted descriptor glued to a redirect is syntax, not a file.
            if operator in REDIRECTIONS and tokens and tokens[-1].raw.isdigit() and i > start and text[i - 1].isdigit():
                tokens.pop()
            tokens.append(ShellToken(operator, operator, True))
            i += len(operator)
            if operator == "\n":
                for position, delimiter, quoted, tabs in pending:
                    lines: List[str] = []
                    while i < len(text):
                        end = text.find("\n", i)
                        end = len(text) if end < 0 else end
                        line = text[i:end]
                        i = min(end + 1, len(text))
                        line = line.lstrip("\t") if tabs else line
                        if line == delimiter:
                            break
                        lines.append(line + ("\n" if end < len(text) else ""))
                    else:
                        raise failure("unterminated heredoc")
                    body = "".join(lines)
                    tokens[position + 1].heredoc = body
                    if not quoted:
                        for nested in _heredoc_substitutions(body, depth):
                            nested.position = position
                            bodies.append(nested)
                    heredocs.append((position, body))
                pending = []
            continue
        begin, quote, has_glob, feeds, braces = i, "", False, False, 0
        value: List[str] = []
        pattern: List[str] = []
        while i < len(text):
            ch = text[i]
            if not quote and text.startswith(("$'", '$"'), i):
                quote = "$'" if text[i + 1] == "'" else '"'
                i += 2
                continue
            if ch == "\\" and quote != "'":
                if i + 1 >= len(text):
                    raise failure("unterminated shell escape")
                if quote == "$'":
                    decoded, i = _ansi_escape(text, i)
                    value.append(decoded)
                    pattern.append(pathname_glob.escape(decoded))
                    continue
                following = text[i + 1]
                if quote == '"' and following not in '$`"\\\n':
                    value.append("\\")
                    pattern.append("\\")
                    i += 1
                else:
                    if following != "\n":
                        value.append(following)
                        pattern.append(pathname_glob.escape(following))
                    i += 2
                continue
            if ch in "'\"" and (not quote or ch == quote or (quote == "$'" and ch == "'")):
                quote = "" if quote else ch
                i += 1
                continue
            expandable = quote not in ("'", "$'") and (text.startswith("$(", i) or ch == "`" or
                                           (not quote and text.startswith(("<(", ">("), i)))
            if expandable:
                feeds = feeds or text.startswith(">(", i)
                body, i = _substitution(text, i, depth)
                body.position = body.holder = len(tokens)
                bodies.append(body)
                value.append("Q")
                pattern.append("Q")
                continue
            if not quote and (ch in " \t\n" or any(text.startswith(op, i) for op in SHELL_OPERATORS)):
                break
            value.append(ch)
            pattern.append(pathname_glob.escape(ch) if quote else ch)
            has_glob = has_glob or (not quote and ch in "*?[")
            if not quote:
                braces += (ch == "{") - (ch == "}")
            i += 1
        if quote:
            raise failure("unterminated shell quote")
        if not value and not text[begin:i].replace("\\\n", ""):
            # A line continuation between words is no word: `git \` and an indented `reset --hard`
            # on the next line are `git reset --hard`. An empty word is written with quotes.
            continue
        token = ShellToken("".join(value), text[begin:i], pattern="".join(pattern) if has_glob else None,
                           feeds=feeds, braces=braces)
        if tokens and tokens[-1].operator and tokens[-1].value in ("<<", "<<-"):
            # A line continuation in the delimiter quotes nothing: the shell still expands the body.
            quoted = any(c in token.raw.replace("\\\n", "") for c in "'\"\\")
            pending.append((len(tokens) - 1, token.value, quoted, tokens[-1].value == "<<-"))
        tokens.append(token)
    if stop or pending:
        raise failure("unterminated shell substitution or heredoc")
    return tokens, bodies + _heredoc_bodies(tokens, heredocs), i


def short_option_argument(word: str, name: str, value_options: str) -> Optional[str]:
    """Find a short flag in a cluster, stopping at options which consume text."""
    if not word.startswith("-") or word.startswith("--"):
        return None
    for i, char in enumerate(word[1:], 1):
        if char == name:
            return word[i + 1:]
        if char in value_options:
            break
    return None


def inline_code(words: Sequence[str], shell: bool = False) -> Optional[str]:
    """Return the argument of a shell -c or interpreter -c/-e invocation."""
    found = inline_code_word(words, shell)
    return None if found is None else found[1]


def inline_code_word(words: Sequence[str], shell: bool = False) -> Optional[Tuple[int, str]]:
    """The index of the word that holds a shell -c or interpreter -c/-e argument, and the argument."""
    index = program_index(words)
    if index is None:
        return None
    program = basename(words[index])
    eligible = program in SHELLS if shell else is_interpreter(program)
    if not eligible:
        return None
    flags = {"-c"} if shell else {"-c", "-e", "--eval", "-p", "--print"}
    for i in range(index + 1, len(words)):
        word = words[i]
        if word in flags or (shell and re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", word)):
            if i + 1 >= len(words):
                raise failure("inline interpreter option has no code argument")
            return i + 1, words[i + 1]
        if not shell and (word.startswith("--eval=") or word.startswith("--print=")):
            return i, word.split("=", 1)[1]
        if not shell:
            option = "c" if program.startswith("python") else "e"
            attached = short_option_argument(word, option, "cWX" if option == "c" else "ep")
            if attached is not None:
                if attached:
                    return i, attached
                if i + 1 >= len(words):
                    raise failure("inline interpreter option has no code argument")
                return i + 1, words[i + 1]
        if not word.startswith("-"):
            break
    return None


def extract_bodies(text: str) -> List[ShellBody]:
    """Original executable text, before defang; heredoc literals stay opaque."""
    tokens, bodies, _ = _shell_scan(text)
    bodies = [body for body in bodies if not body.output]
    for segment in split_segments(tokens):
        code = inline_code(command_words(segment), shell=True)
        if code is not None:
            bodies.append(ShellBody(code))
    return bodies


def substitution_bodies(text: str) -> List[str]:
    return [body.text for body in _shell_scan(text)[1] if not body.output]


def path_like(word: str, ctx: Context) -> bool:
    return bool(word) and ("/" in word or word.startswith(("~", ".")) or
                           any(os.path.exists(os.path.join(directory, word))
                               for directory in (ctx.exec_dir,) + ctx.other_dirs))


def shell_glob_paths(token: ShellToken, ctx: Context) -> Iterator[str]:
    """Inspect existing wildcard matches without reading data or running a shell.

    The lexer escapes quoted/escaped metacharacters in the pattern. Keep the
    absolute directory prefix literal too; checkout names can contain brackets.
    No variable, brace, or recursive-glob expansion is performed.
    """
    if token.pattern is None:
        return
    for directory in (ctx.exec_dir,) + ctx.other_dirs:
        pattern = token.pattern
        if token.raw.startswith("~/"):
            pattern = pathname_glob.escape(ctx.home) + pattern[1:]
        pattern = os.path.join(pathname_glob.escape(directory), pattern)
        for path in pathname_glob.iglob(pattern):
            yield path


def mutation_operands(segment: Sequence[ShellToken], words: Sequence[str]) -> List[str]:
    """Literal write targets; reads of settings remain permitted."""
    targets: List[str] = []
    for i, token in enumerate(segment[:-1]):
        if token.operator and token.value in {">", ">>", ">|", "&>", "&>>", "<>", ">&"}:
            target = segment[i + 1].value
            if not (token.value == ">&" and (target.isdigit() or target == "-")):
                targets.append(target)
    index = program_index(words)
    if index is None:
        return targets
    program, args = basename(words[index]), words[index + 1:]
    operands: List[str] = []
    target_dir: Optional[str] = None
    options = True
    i = 0
    while i < len(args):
        arg = args[i]
        if options and arg == "--":
            options = False
        elif options and program in {"cp", "mv", "install", "ln"} and arg in {"-t", "--target-directory"}:
            if i + 1 < len(args):
                target_dir = args[i + 1]
                i += 1
        elif options and program in {"cp", "mv", "install", "ln"} and arg.startswith("--target-directory="):
            target_dir = arg.split("=", 1)[1]
        elif options and program in {"cp", "mv", "install", "ln"} and short_option_argument(arg, "t", "tSmog") is not None:
            target_dir = short_option_argument(arg, "t", "tSmog")
            if not target_dir and i + 1 < len(args):
                i += 1
                target_dir = args[i]
        elif options and program == "sed" and arg in {"-e", "--expression", "-f", "--file"}:
            i += 1
        elif options and program == "sed" and short_option_argument(arg, "i", "efi") == "":
            # BSD sed consumes a separate backup suffix; the common empty
            # suffix is not a filename (resolving it would mean project root).
            if i + 1 < len(args) and args[i + 1] == "":
                i += 1
        elif not options or not arg.startswith("-") or arg == "-":
            operands.append(arg)
        i += 1
    if program == "tee":
        targets.extend(operands)
    elif program == "sed" and any(a == "--in-place" or a.startswith("--in-place=") or
                                 short_option_argument(a, "i", "efi") is not None for a in args):
        # Including the script is conservative; it cannot hide the file operands.
        targets.extend(operands)
    elif program == "dd":
        targets.extend(a[3:] for a in args if a.startswith("of="))
    elif program in {"mv", "rm", "shred"}:
        targets.extend(operands)
    elif program in {"cp", "install", "ln"} and operands:
        targets.append(target_dir or operands[-1])
        if program == "ln" and any(a == "--force" or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", a) for a in args):
            targets.extend(operands)
    if target_dir:
        targets.append(target_dir)
    return targets


# Literal-only interpreter inspection: never eval the source or expand paths.
# Plain strings end on their own line, so an apostrophe in a comment cannot
# pair with a later quote and swallow the literals between them.
# literal_matches relies on how CODE_STRING, COMMAND_LITERAL and PROSE start
# and on where their strings end: change OPENER and LINE_REST with them.
STRING_PREFIX = r"(?<!\w)[rRuUbBfF]{1,2}"
CODE_STRING = re.compile(r"(?P<prefix>" + STRING_PREFIX + r")?"
                         r"(?:\"\"\"(?P<double3>(?:(?!\"\"\").)*)\"\"\"|'''(?P<single3>(?:(?!''').)*)'''|"
                         r"'(?P<single>(?:[^'\\\n]|\\.)*)'|\"(?P<double>(?:[^\"\\\n]|\\.)*)\")", re.DOTALL)
WRITE_CALL = re.compile(r"\b(open|(?:shutil\.)?(?:copy\w*|move|rmtree)|os\.(?:rename|replace|remove|unlink)|"
                        r"(?:fs\.)?(?:writeFile\w*|appendFile\w*|rename\w*|rm\w*|unlink\w*))\s*\(")
PATH_WRITE = re.compile(r"\b(?:pathlib\.)?Path\s*\(\s*(?P<path>[rRuU]?(?:'[^']*'|\"[^\"]*\"))\s*\)"
                        r"\s*\.write_\w*\s*\(")
# The WRITE_CALL names that delete files. Exact and qualified: a bare `rm(`
# clears variables in R, and `rmse(` is arithmetic. `unlink` is decided by
# its call shape in check_inline_code.
DELETE_CALL = re.compile(r"(?:shutil\.)?rmtree|os\.(?:remove|unlink)|fs\.(?:rm|rmdir|unlink)(?:Sync)?|"
                         r"(?:rm|rmdir|unlink)Sync|unlink")
# Code that can start another process, in any inspected language. It only
# decides whether the literals are also read as commands; a backtick string
# opens the same gate. `execute(` is a database call far more often than Lua.
SPAWN = re.compile(r"subprocess|child_process|spawn|[Pp]open|proc_open|passthru|Open3|"
                   r"\bexec(?!ut)\w*\s*[('\"]|_exec\b|\bexec\.Command|os/exec|\bos\.execute\b|"
                   r"\bsystem2?\b|\bCommand\b|\bqx\b|%x[(\[{<|/!]|System\.(?:cmd|shell)|\bos\.cmd\b|Port\.open")
SPAWN_MODULES = ("subprocess", "child_process", "node:child_process", "os/exec")
# Calls whose first argument is the command itself, as functions or methods.
# A plain `.exec(` is left out: on a regex or a database handle it is not one.
SPAWN_CALL = re.compile(r"(?:\bsubprocess\.\w+|\bos\.(?:exec\w*|spawn\w*|execute|cmd)|\bchild_process\.\w+|"
                        r"\bOpen3\.\w+|\bcreate_subprocess_(?:exec|shell)|\bexec\.Command|\bCommand::new|"
                        r"\bSystem\.(?:cmd|shell)|\bDeno\.Command|(?<![\w.])exec|"
                        r"(?<!\w)(?:exec(?:Sync|File|FileSync)|spawn(?:Sync)?|system2?|[pP]open|check_output|"
                        r"check_call|shell_exec|passthru|proc_open))\s*\(\s*\[?\s*")
COMMAND_LITERAL = re.compile(CODE_STRING.pattern + r"|`(?P<tick>(?:[^`\\]|\\.)*)`", re.DOTALL)


# One left-to-right pass tells strings from line comments: a `#` inside a
# string is not a comment, and a quote inside a comment opens no string. A
# marker glued to code is code too: `$#array`, `this.#field`, `r#"raw"#`.
def prose_pattern(marker: str) -> Pattern[str]:
    return re.compile(COMMAND_LITERAL.pattern + r"|(?P<comment>(?<!\S)(?:" + marker + r")[^\n]*)", re.DOTALL)


PROSE = prose_pattern("#|//")  # PHP and the fallback for an unknown language.
HASH_PROSE = prose_pattern("#")
SLASH_PROSE = prose_pattern("//")
LUA_PROSE = prose_pattern("--")
LUA_LONG_BRACKET = re.compile(r"\[=*\[")
LANGUAGE_PROSE = {
    **dict.fromkeys(("python", "ruby", "perl", "r", "elixir"), HASH_PROSE),
    **dict.fromkeys(("javascript", "typescript", "go", "rust"), SLASH_PROSE),
    "lua": LUA_PROSE,
}
# The patterns below run on text with comments removed. Keep them free of
# nested repetition: they are matched against arbitrary code on every call.
ARGV_GAP = re.compile(r"\s*,\s*(?:[\[(]\s*)?(?:(?:\*{1,2}|\.\.\.)?[A-Za-z_$@][\w.$@]*\s*,\s*)*")
# After the last literal of a spawn call's first argument: one bracket
# closing (a trailing comma aside), then the call's next argument or its
# end. A following `[` is Node's argument list, joined onto a shell line.
CLOSER = re.compile(r"\s*(?:,\s*)?[\])]")
ARGUMENT_END = re.compile(r"\s*(?:,(?!\s*\[)|\))")
# For a command kept in a variable: no continuation is visible. A closed
# list is not extended by a method (`].concat(`) or a later `+`; a command
# line ends its statement, with no operator or adjacent string after it.
ARGV_END = re.compile(r"\s*(?:,\s*)?(?:\](?!\s*\.)|\))(?!(?:\s*[)\]])*\s*\+)")
LINE_END = re.compile(r"\s*[,)\]](?!(?:\s*[)\]])*\s*\+)|"
                      r"[ \t]*(?:[;}]|\n(?!\s*(?:[+.%]|[rRuUbBfF]{0,2}['\"`]))|\Z)")
# Every place where CODE_STRING, COMMAND_LITERAL or PROSE can start a match,
# and what a plain string reads up to the end of its line.
OPENER = re.compile(r"(?:" + STRING_PREFIX + r")?(?P<quote>['\"])|`|(?<!\S)(?:#|//|--)")
LINE_REST = re.compile(r"(?:[^\\\n]|\\.)*", re.DOTALL)


def literal_matches(pattern: Pattern[str], code: str) -> Iterator[Match[str]]:
    """The matches `pattern.finditer(code)` finds, with the same spans and
    groups, for CODE_STRING, COMMAND_LITERAL and PROSE.

    finditer retries a string that never closes from each escaped quote
    inside it, and every retry reads to the end of the line: quadratic in
    the length of that line. A retry from a later quote of the same kind
    reads the same escapes as the first try did, so it fails as well. One
    failed try therefore rules out that quote for the rest of the line, and
    a backtick, whose string may span lines, for the rest of the code.
    """
    pos = 0
    unclosed: Dict[str, int] = {}  # Quote character to the position where one can open a string again.
    for opener in OPENER.finditer(code):
        start = opener.start()
        quote = opener.group("quote") or code[start]
        if start < pos or opener.end() <= unclosed.get(quote, 0):
            continue
        match = pattern.match(code, start)
        if match is not None:
            pos = match.end()
            yield match
        elif quote == "`":
            unclosed[quote] = len(code)
        elif quote in "'\"":
            rest = LINE_REST.match(code, opener.end())  # Always matches: it can be empty.
            unclosed[quote] = rest.end() if rest else opener.end()


def code_string_value(match: Match[str]) -> str:
    """Decode literal escapes only, never evaluate an interpreter expression."""
    value = next(match.group(name) for name in ("single", "double", "single3", "double3")
                 if match.group(name) is not None)
    if "r" in (match.group("prefix") or "").lower():
        return value
    decoded: List[str] = []
    i = 0
    while i < len(value):
        if value[i] == "\\" and i + 1 < len(value):
            if value[i + 1] in "abfnrtv\\'\"01234567xuU":
                char, i = _ansi_escape(value, i)
                decoded.append(char)
                continue
            if value[i + 1] in "/\n":
                if value[i + 1] == "/":
                    decoded.append("/")
                i += 2
                continue
        decoded.append(value[i])
        i += 1
    return "".join(decoded)


# call_arguments reads to a call's closing bracket, and to the end of the code
# when the call never closes. Write calls that never close, or that contain
# one another, are each read through the same text: the square of the code's
# length at worst. check_inline_code therefore stops after this much reading
# and refuses: a fixed allowance for the whole invocation, plus sixteen passes
# over each piece of inline code it is given. Calls that close and do not
# contain each other cost one pass in total. The fixed part is shared (see
# Context.reading) so that a command made of many small pieces, each within
# what one piece may read, cannot multiply it.
ARGUMENT_SCAN_ALLOWANCE = 1 << 18
ARGUMENT_SCAN_PASSES = 16


def call_arguments(text: str, start: int) -> Tuple[List[str], int]:
    """Split literal call arguments at top-level commas without executing code.

    Also return where the reading stopped: at the call's closing bracket, or
    at the end of the text when the call never closes.
    """
    args: List[str] = []
    begin, i, nesting, quote = start, start, 0, ""
    while i < len(text):
        char = text[i]
        if quote:
            if char == "\\":
                i += 2
                continue
            if char == quote:
                quote = ""
        elif char in "'\"`":
            quote = char
        elif char in "([{":
            nesting += 1
        elif char == ")" and not nesting:
            return args + [text[begin:i].strip()], i
        elif char in ")]}":
            nesting -= 1
        elif char == "," and not nesting:
            args.append(text[begin:i].strip())
            begin = i + 1
        i += 1
    return args + [text[begin:].strip()], len(text)


def literal_argument(argument: Optional[str]) -> Optional[str]:
    if argument is None:
        return None
    argument = re.sub(r"^[A-Za-z_]\w*\s*=\s*", "", argument)
    match = CODE_STRING.fullmatch(argument)
    return code_string_value(match) if match else None


def named_argument(args: Sequence[str], name: str, position: int,
                   default: Optional[str] = None) -> Optional[str]:
    for arg in args:
        if re.match(re.escape(name) + r"\s*=", arg):
            return arg.split("=", 1)[1].strip()
    positional = [arg for arg in args if not re.match(r"[A-Za-z_]\w*\s*=", arg)]
    return positional[position] if len(positional) > position else default


def shell_word(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def split_prose(code: str, language: str) -> Tuple[str, List[Tuple[int, int]]]:
    """Return the code without its line comments, and the string and comment spans."""
    spans: List[Tuple[int, int]] = []
    kept: List[str] = []
    last = 0
    pattern = LANGUAGE_PROSE.get(language, PROSE)
    # Lua long strings and long comments can both contain -- and close
    # before executable code on the same line. Keep that input in the scan.
    if language == "lua" and LUA_LONG_BRACKET.search(code):
        pattern = COMMAND_LITERAL
    for match in literal_matches(pattern, code):
        spans.append(match.span())
        if match.lastgroup == "comment":
            kept.append(code[last:match.start()])
            last = match.end()
    kept.append(code[last:])
    return "".join(kept), spans


def closes(code: str, pos: int, depth: int, operands: bool) -> bool:
    """Whether every bracket opened inside a spawn call's first argument
    closes at `pos`, leaving the call's next argument or its end. When the
    call's own arguments are the operands, only its end will do."""
    for _ in range(depth - 1):
        match = CLOSER.match(code, pos)
        if match is None:
            return False
        pos = match.end()
    return (CLOSER if operands else ARGUMENT_END).match(code, pos) is not None


def spawned_commands(code: str, matches: Sequence[Match[str]]) -> Iterator[Tuple[str, bool, bool, bool]]:
    """Yield (shell text, direct, whole, partial) for literal commands in code.

    `code` has its comments removed and `matches` are its COMMAND_LITERALs.
    Literals separated only by commas and bare names form one run. A run
    led by a single word is an argv, `["git", "-C", repo, "clean"]`, with Q
    for each name. A run led by a phrase is a list of command lines.
    `direct` marks the command a spawn call receives as its first argument;
    `whole` adds that nothing can extend it before the call runs. A command
    kept in a variable is never whole: later code may append to it.
    `partial` marks a command with a visible continuation.
    """
    calls = {match.end(): (1 + match.group().rstrip().endswith("["), match.group().startswith("os.exec"))
             for match in SPAWN_CALL.finditer(code)}
    # Each run: [(literal, end) pairs, shell words, spawn call or None, brackets opened].
    runs: List[List[Any]] = []
    for match in matches:
        value = match.group("tick")
        if value is None:
            value = code_string_value(match)
        gap = ARGV_GAP.fullmatch(code, runs[-1][0][-1][1], match.start()) if runs else None
        if gap is None:
            runs.append([[], [], calls.get(match.start()), 0])
        else:
            runs[-1][1].extend("Q" * (gap.group().count(",") - 1))
            runs[-1][3] += sum(gap.group().count(opener) for opener in "[(")
        runs[-1][0].append((value, match.end()))
        runs[-1][1].append(shell_word(value))
    for literals, words, call, opened in runs:
        depth, repeats = call or (0, False)
        if any(c.isspace() for c in literals[0][0]):
            for i, (value, end) in enumerate(literals):
                first = call is not None and i == 0
                whole = first and closes(code, end, depth, False)
                yield value, first, whole, not (whole or (not first and LINE_END.match(code, end)))
            continue
        end = literals[-1][1]
        whole = call is not None and closes(code, end, depth + opened, depth + opened == 1)
        partial = not (whole or (call is None and ARGV_END.match(code, end)))
        if len(words) > 1 and words[1] == shell_word(basename(literals[0][0])):
            # exec-style calls pass the path, then argv[0] again. os.exec*
            # is known to; os.spawn* and the like may, so read those both
            # ways, the shortened one without the tmp exemption.
            if not repeats:
                yield " ".join(words[1:]), call is not None, False, partial
            else:
                words = words[1:]
        if words[0] in ("'-c'", "'-e'", "'--eval'") and len(words) > 1 and words[1] != "Q":
            # `[sys.executable, "-c", code]`: the program is a name, but
            # what follows the flag is interpreter code all the same.
            yield "python3 " + " ".join(words), True, False, partial
        else:
            yield " ".join(words), call is not None, whole, partial


def narrowed(policy: Policy, paths: bool, tmp: bool, partial: bool = False) -> Policy:
    """The same destructive rules, with the path rules or tmp exemption withheld."""
    result = Policy(policy.secrets if paths else [], policy.destructive,
                    policy.tmp_roots if tmp else [], policy.selfmod if paths else [])
    result.allow_patterns = policy.allow_patterns
    result.partial = partial or policy.partial
    return result


def check_literal_command(command: str, ctx: Context, policy: Policy) -> None:
    """Apply the rules to text that may not be shell at all.

    Most literals are prose, so text the lexer rejects is not a finding by
    itself. The usual cause is a quote left open around a variable, so read
    it once more without quotes, a line at a time: one bad line must not
    hide the others, which a shell would have run first.
    """
    try:
        check_command(command, ctx, policy)
    except Denied as denied:
        if denied.category != "failure" or isinstance(denied, UnknownWrite):
            raise
        for line in re.sub("['\"`]", "", command.replace("\\\n", " ")).split("\n"):
            try:
                check_command(line, ctx, policy)
            except Denied as again:
                if again.category != "failure" or isinstance(again, UnknownWrite):
                    raise


def check_inline_code(code: str, ctx: Context, policy: Policy, language: str = "") -> None:
    for match in literal_matches(CODE_STRING, code):
        path = code_string_value(match)
        if path_like(path, ctx):
            check_path(path, ctx, policy, "inline code")
    # The child's directory is unknown, so relative targets are not tmp.
    local = uncertain_context(ctx)
    text, prose = split_prose(code, language)
    literals = list(literal_matches(COMMAND_LITERAL, text))
    # The gate reads code, not what its strings say: a script that only
    # writes about `subprocess` starts nothing. A string that is exactly a
    # spawn module's name is an import (`require("child_process")`), so it stays.
    bare: List[str] = []
    last = 0
    for match in literals:
        imported = match.group("tick") is None and code_string_value(match) in SPAWN_MODULES
        bare.append(text[last:match.start()] + (match.group() if imported else '""'))
        last = match.end()
    bare.append(text[last:])
    if SPAWN.search("".join(bare)) or any(match.group("tick") is not None for match in literals):
        # Only a command handed straight to a spawn call gets the path rules:
        # rereading any other literal as shell operands would deny prose
        # that mentions a secret. Only a whole command can show that every
        # target is temporary; a partial one never earns that exemption.
        for command, direct, whole, partial in spawned_commands(text, literals):
            check_literal_command(command, local, narrowed(policy, direct, whole, partial))
    starts = [span[0] for span in prose]
    reading = ctx.reading
    reading[0] += ARGUMENT_SCAN_PASSES * len(code)
    for match in WRITE_CALL.finditer(code):
        name = match.group(1)
        args, end = call_arguments(code, match.end())
        reading[0] -= end - match.end()
        if reading[0] < 0:
            # These are write calls the guard has stopped reading, so the
            # lenient retry in check_literal_command must not excuse them.
            raise UnknownWrite("the write calls in this inline code take more reading than the guard allows")
        selected: List[Optional[str]]
        if name == "open":
            mode = literal_argument(named_argument(args, "mode", 1, "'r'"))
            selected = [named_argument(args, "file", 0)] if mode is not None and any(c in mode for c in "wax+") else []
        elif "copy" in name:
            selected = [named_argument(args, "dst", 1)]
        elif name in {"move", "shutil.move", "os.rename", "os.replace"} or "rename" in name:
            selected = [named_argument(args, "src", 0), named_argument(args, "dst", 1)]
        else:
            selected = [named_argument(args, "path", 0)]
        for argument in selected:
            if argument is None:
                continue
            path = literal_argument(argument)
            if path is not None:
                check_path(path, ctx, policy, "inline write", mutation=True)
        # A deletion is `rm` by another name: the same rule decides it, so the
        # category, exceptions and tmp exemption stay in one place. A call
        # named in a comment or a string is not made. `.unlink()` with no
        # operand is pathlib's; with one it is some other object's method.
        # A target that is one whole literal is known; anything else is Q,
        # as is a bare `unlink` given a list, every item of which Perl deletes.
        start = match.start(1)
        method = name == "unlink" and code[start - 1:start] == "."
        span = bisect.bisect_right(starts, start) - 1
        if (DELETE_CALL.fullmatch(name) and not (span >= 0 and start < prose[span][1])
                and not (method and selected[0])):
            listed = name == "unlink" and sum(1 for arg in args if arg and not re.match(r"[A-Za-z_]\w*\s*=", arg)) > 1
            path = None if listed or selected[0] is None else literal_argument(selected[0])
            try:
                check_command("rm -- " + ("Q" if path is None else shell_word(path)), local,
                              narrowed(policy, paths=False, tmp=True))
            except Denied as denied:
                denied.what = "%s() deletes like rm; %s" % (name, denied.what)
                raise
    for match in PATH_WRITE.finditer(code):
        path = literal_argument(match.group("path"))
        if path is None:
            if not policy.secrets and not policy.selfmod:
                continue  # A destructive-only pass checks no paths, decodable or not.
            # PATH_WRITE accepts quoted text that no interpreter literal decodes.
            raise UnknownWrite("cannot decode the path literal of a Path write")
        check_path(path, ctx, policy, "inline write", mutation=True)


# Program-level options whose following token is a value, not a subcommand.
# Attached short values and --name=value are consumed as a single token.
GLOBAL_OPTIONS_WITH_ARG = {
    "git": {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"},
    "docker": {"-c", "--context", "-H", "--host", "--config", "--log-level", "-l",
               "--tlscacert", "--tlscert", "--tlskey"},
    "terraform": {"-chdir"},
    "kubectl": {"-n", "--namespace", "--context", "--cluster", "--user", "--kubeconfig",
                "-s", "--server", "--token", "--certificate-authority", "--client-certificate",
                "--client-key", "--as", "--as-group", "--as-uid", "--request-timeout", "--v", "-v"},
    "helm": {"-n", "--namespace", "--kube-context", "--kubeconfig", "--kube-apiserver",
             "--kube-token", "--kube-ca-file", "--kube-as-user", "--kube-as-group",
             "--registry-config", "--repository-config", "--repository-cache", "--qps", "--burst-limit"},
    "sops": {"-k", "--kms", "--aws-profile", "--gcp-kms", "--azure-kv", "--hc-vault-transit",
             "-p", "--pgp", "-a", "--age", "--extract", "--input-type", "--output-type",
             "--add-gcp-kms", "--rm-gcp-kms", "--add-azure-kv", "--rm-azure-kv", "--add-kms",
             "--rm-kms", "--add-hc-vault-transit", "--rm-hc-vault-transit", "--add-age", "--rm-age",
             "--add-pgp", "--rm-pgp", "--unencrypted-suffix", "--encrypted-suffix",
             "--unencrypted-regex", "--encrypted-regex", "--unencrypted-comment-regex",
             "--encrypted-comment-regex", "--config", "--encryption-context", "--set",
             "--shamir-secret-sharing-threshold", "--indent", "--output", "--filename-override",
             "--decryption-order", "--keyservice"},
}


def skip_global_options(args: Sequence[str], program: str) -> Sequence[str]:
    i = 0
    takes_arg = GLOBAL_OPTIONS_WITH_ARG.get(program, set())
    while i < len(args) and args[i].startswith("-"):
        option = args[i]
        i += 1
        if option == "--":
            break
        if option in takes_arg:
            i += 1
    return args[i:]


def destructive_match(program: str, args: Sequence[str], rule: Rule) -> bool:
    if program != rule["program"]:
        return False
    remaining = args
    for expected in rule["subcommand"]:
        remaining = skip_global_options(remaining, program)
        if not remaining or remaining[0] != expected:
            return False
        remaining = remaining[1:]
    hits: Callable[[List[Pattern[str]]], List[bool]] = \
        lambda patterns: [any(regex.search(arg) for arg in remaining) for regex in patterns]
    return (("flags_any" not in rule or any(hits(rule["flags_any"])))
            and all(hits(rule.get("flags_all", [])))
            and not any(hits(rule.get("flags_none", []))))


def targets_under_tmp(tokens: Sequence[ShellToken], ctx: Context, policy: Policy) -> bool:
    """Require at least one literal operand and canonical containment for all.

    Never expand shell variables or globs. Test the original spelling as well
    as the decoded token: command substitution output is represented by Q.
    """
    targets: List[str] = []
    options = True
    for token in tokens:
        if options and token.value == "--":
            options = False
            continue
        if options and token.value.startswith("-") and token.value != "-":
            continue
        if not token.value or any(c in token.raw or c in token.value for c in "$*?[`{}"):
            return False
        path = expand_tilde(token.value, ctx.home)
        if not ctx.cwd_certain and not os.path.isabs(path):
            return False
        resolved = resolve(path, ctx.exec_dir, ctx.home)[1]
        if not any(resolved.startswith(root.rstrip("/") + "/") for root in policy.tmp_roots):
            return False
        targets.append(resolved)
    return bool(targets)


def env_options(words: Sequence[str]) -> Iterator[Tuple[str, str, int]]:
    """Yield env's bound option/value pairs, never its child's arguments."""
    indices = list(program_indices(words))
    for n, index in enumerate(indices):
        if basename(words[index]) != "env":
            continue
        end = indices[n + 1] if n + 1 < len(indices) else len(words)
        i = index + 1
        while i < end:
            arg = words[i]
            if arg == "--":
                break
            if arg in WRAPPER_OPTIONS_WITH_ARG["env"]:
                yield arg, words[i + 1] if i + 1 < len(words) else "", i + 2
                i += 2
                continue
            if arg.startswith("--") and "=" in arg:
                name, value = arg.split("=", 1)
                yield name, value, i + 1
            elif arg.startswith("-"):
                for j, char in enumerate(arg[1:], 1):
                    if "-" + char in WRAPPER_OPTIONS_WITH_ARG["env"]:
                        value = arg[j + 1:]
                        tail = i + 1
                        if not value and tail < len(words):
                            value, tail = words[tail], tail + 1
                            i += 1
                        yield "-" + char, value, tail
                        break
            i += 1


def check_destructive(segment: Sequence[ShellToken], ctx: Context, policy: Policy) -> None:
    operands = command_tokens(segment)
    # The lexer has already decoded glued/ANSI-C quotes. Mask multiword prose
    # without losing alignment with the original operands used for exemptions.
    words = [token.value for token in operands]
    indices = list(program_indices(words))
    wrappers = {basename(words[i]) for i in indices[:-1]}
    for index in indices:
        program = basename(words[index])
        args = [word if not any(c.isspace() for c in word) else "Q" for word in words[index + 1:]]
        # A user exception names a whole command. One that interpreter code
        # is still building shows its unknown operand, as `$extra` would.
        simple_command = " ".join([program] + args + (["Q"] if policy.partial else []))
        if any(pattern.search(simple_command) for pattern in policy.allow_patterns):
            continue
        for category, rules in policy.destructive.items():
            for rule in rules:
                if not destructive_match(program, args, rule):
                    continue
                # xargs appends unknown operands: a safe explicit prefix does
                # not establish where all its eventual deletion targets live.
                if (rule.get("exempt") == "targets_under_tmp" and "xargs" not in wrappers
                        and targets_under_tmp(operands[index + 1:], ctx, policy)):
                    continue
                raise Denied("destructive", "%s: %s" % (category, rule["reason"]), category)


# Settings that let cd search beyond the named directory: bash's CDPATH and
# cdable_vars, zsh's cdpath and cdablevars, whose option names ignore
# underscores. Matched in the command with underscores removed, anywhere.
CD_SEARCH = re.compile(r"cdpath|cdablevars", re.IGNORECASE)
# The command may replace the builtin cd: a function (also inside quotes, as
# for eval), zsh's functions array, or an alias, bash's enable or zsh's disable
# naming cd in the same simple command. Other spellings are not recognised.
# Every scan is linear in the command's length.
CD_FUNCTION = re.compile(r"""(?:^|[^\w./-])['"\\]{0,4}cd['"]{0,2}\s*\(\s*\)|\bfunction\s+['"\\]{0,4}cd\b"""
                         r"""|\bfunctions\s*\[\s*['"]?cd\b""")
CD_BUILTIN_CHANGE = re.compile(r"\b(?:alias|enable|disable|unalias)\b")
CD_WORD = re.compile(r"\bcd\b")
SIMPLE_COMMAND_END = re.compile(r"[;&|\n]")


def cd_redefined(command: str) -> bool:
    if CD_FUNCTION.search(command):
        return True
    return any(CD_BUILTIN_CHANGE.search(part) and CD_WORD.search(part) for part in SIMPLE_COMMAND_END.split(command))


def _redirected_input(segment: Sequence[ShellToken]) -> Tuple[bool, Optional[str]]:
    """Whether the command's standard input is redirected, and the text a here-string or heredoc gives it."""
    redirected = False
    text: Optional[str] = None
    for i, token in enumerate(segment[:-1]):
        if not token.operator:
            continue
        # The last redirect of standard input is the one the command reads.
        if token.value == "<<<":
            redirected, text = True, segment[i + 1].value + "\n"
        elif token.value in ("<<", "<<-"):
            redirected, text = True, segment[i + 1].heredoc
        elif token.value in ("<", "<&", "<>"):
            redirected, text = True, None
    return redirected, text


def _literal_input(tokens: Sequence[ShellToken], start: int, segment: Sequence[ShellToken]) -> Optional[str]:
    """What the command at `tokens[start]` reads on standard input, where the call spells it out.

    That is a here-string or heredoc on the command, or the output of `echo` or
    `printf`, or of `cat` or `tee` given one, piped straight into it. Anything
    else, a file or another program's output, is None.
    """
    redirected, text = _redirected_input(segment)
    if redirected or not (start and tokens[start - 1].operator and tokens[start - 1].value in {"|", "|&"}):
        return text
    begin = start - 1
    while begin and not (tokens[begin - 1].operator and tokens[begin - 1].value in SEPARATORS):
        begin -= 1
    previous = tokens[begin:start - 1]
    words = command_words(previous)
    if list(program_indices(words)) != [0]:
        return None
    # A program given by path counts too: taking it for a printer only checks more.
    program, args = basename(words[0]), words[1:]
    if program == "echo":
        escapes = False
        while args and re.fullmatch(r"-[neE]+", args[0]):
            escapes = escapes or "e" in args[0]
            args = args[1:]
        text = " ".join(args) + "\n"
        return _printed_escapes(text) if escapes else text
    if program == "printf" and args:
        return _printf_output(args[0], args[1:])
    if (program == "cat" and not args) or program == "tee":
        return _redirected_input(previous)[1]
    return None


PRINTF_DIRECTIVE = re.compile(r"%[-+ #0-9.*]*([a-zA-Z%])")


def _printf_output(layout: str, args: Sequence[str]) -> str:
    """What printf prints: the format again for each set of arguments, each directive taking one."""
    values = list(args)
    out: List[str] = []
    while True:
        last = taken = 0
        for match in PRINTF_DIRECTIVE.finditer(layout):
            out.append(_printed_escapes(layout[last:match.start()]))
            last = match.end()
            if match.group(1) == "%":
                out.append("%")
            elif values:
                taken += 1
                value = values.pop(0)
                out.append(_printed_escapes(value) if match.group(1) == "b" else value)
        out.append(_printed_escapes(layout[last:]))
        if not values or not taken:
            return "".join(out)


def _printed_escapes(text: str) -> str:
    """Decode the backslash escapes echo -e and printf print."""
    out: List[str] = []
    i = 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            decoded, i = _ansi_escape(text, i)
            out.append(decoded)
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def _xargs_words(line: str) -> List[str]:
    """Split one input line as xargs does: at blanks, with quotes and backslashes."""
    words: List[str] = []
    current: List[str] = []
    quote, started = "", False
    i = 0
    while i < len(line):
        char = line[i]
        if quote:
            if char == quote:
                quote = ""
            else:
                current.append(char)
        elif char in "'\"":
            quote, started = char, True
        elif char == "\\" and i + 1 < len(line):
            current.append(line[i + 1])
            started = True
            i += 1
        elif char in " \t":
            if started:
                words.append("".join(current))
            current, started = [], False
        else:
            current.append(char)
            started = True
        i += 1
    # xargs refuses an open quote; reading it to the end of the line keeps its words in sight.
    if started:
        words.append("".join(current))
    return words


def _xargs_count(value: str) -> int:
    return int(value) if value.isdigit() and int(value) > 0 else 1


def xargs_commands(words: Sequence[str], at: int, text: str) -> List[List[str]]:
    """The commands `xargs`, at `words[at]`, runs when it reads `text`.

    The words it reads land as operands: one command with all of them, or
    groups of them under -n and -L, or one command per line or item under -I,
    each in place of the replace string. -0 and -d split items at a delimiter
    and take quotes literally. Under -a xargs reads a file, and the result is
    empty. A batch cut short by -s or the system's limit holds the same
    operands as the whole command.
    """
    replace: Optional[str] = None
    delimiter: Optional[str] = None
    group = lines = 0
    i = at + 1
    while i < len(words) and words[i].startswith("-") and words[i] != "-":
        option = words[i]
        i += 1
        if option == "--":
            break
        if option.startswith("--"):
            name, equals, value = option.partition("=")
            if not equals and name in ("--arg-file", "--delimiter", "--max-args", "--max-procs", "--max-chars",
                                       "--process-slot-var"):
                value = words[i] if i < len(words) else ""
                i += 1
            if name == "--arg-file":
                return []
            if name == "--null":
                delimiter = "\0"
            elif name == "--delimiter":
                delimiter = _xargs_delimiter(value)
            elif name == "--replace":
                replace = value if equals else "{}"
            elif name == "--max-args":
                group = _xargs_count(value)
            elif name == "--max-lines":
                lines = _xargs_count(value) if equals else 1
            continue
        for j, char in enumerate(option[1:], 1):
            rest = option[j + 1:]
            if char in "IdnLsPaE":
                value = rest
                if not rest:
                    value = words[i] if i < len(words) else ""
                    i += 1
                if char == "a":
                    return []
                if char == "I":
                    replace = value
                elif char == "d":
                    delimiter = _xargs_delimiter(value)
                elif char == "n":
                    group = _xargs_count(value)
                elif char == "L":
                    lines = _xargs_count(value)
                break
            # Options whose value, if any, is attached.
            if char == "i":
                replace = rest or "{}"
                break
            if char == "l":
                lines = _xargs_count(rest) if rest else 1
                break
            if char == "e":
                break
            if char == "0":
                delimiter = "\0"
    command = list(words[i:]) or ["echo"]
    if delimiter is not None:
        rows = [[item] for item in text.split(delimiter) if item]
    else:
        rows = [row for row in (_xargs_words(line) for line in text.split("\n")) if row]
    if replace is not None:
        return [[word.replace(replace, " ".join(row)) for word in command] for row in rows]
    if lines:
        chunks = [[word for row in rows[n:n + lines] for word in row] for n in range(0, len(rows), lines)]
    else:
        items = [word for row in rows for word in row]
        size = group or len(items) or 1
        chunks = [items[n:n + size] for n in range(0, len(items), size)]
    return [command + chunk for chunk in chunks]


def _xargs_delimiter(value: str) -> str:
    if value.startswith("\\") and len(value) > 1:
        return _ansi_escape(value, 0)[0][:1]
    return value[:1] or "\n"


# Programs that print what their arguments hold, as a shell or an interpreter can.
PRINTERS = DATA_SINKS | {"echo", "eval", "source", "."}


def _output_readers(tokens: Sequence[ShellToken], start: int, end: int, blocks: Blocks,
                    runs: Readers) -> Readers:
    """Whether what the command at `tokens[start:end]` prints may be run as shell, and as interpreter code.

    The rest of its pipeline reads it, and so do a process substitution `>(…)`
    it writes to and the pipe after a later block end. What flows out of the
    pipeline goes where the output of the whole command goes, which `runs` says.
    """
    shell, flows = any(token.feeds for token in tokens[start:end]), True
    code = NO_INTERPRETERS
    if end < len(tokens) and tokens[end].operator and tokens[end].value in {"|", "|&"}:
        rest = end + 1
        while rest < len(tokens) and not (tokens[rest].operator and tokens[rest].value in CHAIN_SEPARATORS):
            rest += 1
        # A pipe left open at the end of the line goes to the next one.
        piped, code, flows = _pipeline_reader(tokens[end + 1:rest]) if rest > end + 1 else (True, NO_INTERPRETERS, False)
        shell = shell or piped
    opened, ends, readers = blocks
    later = bisect.bisect_left(ends, end)
    if opened < end and later < len(ends):
        shell, code = shell or readers[later][0], code | readers[later][1]
    if flows:
        shell, code = shell or runs[0], code | runs[1]
    return shell, code


def _substitution_runs(tokens: Sequence[ShellToken], segment: Sequence[ShellToken], body: ShellBody,
                       blocks: Blocks, printed: Readers, runs: Readers) -> Readers:
    """Whether the output of the substitution `body` may be run as shell, and as interpreter code.

    The command that holds it runs it from command position, as the code of
    `eval` or of `-c`, and as a `<(…)` that a shell or interpreter takes for its
    script or its standard input. A program in PRINTERS, a shell or an
    interpreter can print it, and what runs its output, `printed`, runs it then.
    Any other program is taken to keep its arguments: `git commit -m "$(…)"`.
    """
    assert body.holder is not None
    position = body.holder
    if body.kind == ">(":
        # Its standard output is the command's own.
        return printed
    if body.kind == "<(" and position and tokens[position - 1].operator and tokens[position - 1].value == "<":
        shell, code, out = _heredoc_consumer(tokens, position - 1, blocks)
        return shell or (out and runs[0]), code | runs[1] if out else code
    words_tokens = command_tokens(segment)
    k = next((n for n, token in enumerate(words_tokens) if token is tokens[position]), None)
    if k is None:
        return False, NO_INTERPRETERS  # The operand of a redirect names a file.
    words = [token.value for token in words_tokens]
    if k in program_indices(words):
        return True, NO_INTERPRETERS
    index = program_index(words)
    if index is None or k < index:
        return False, NO_INTERPRETERS
    program = basename(words[index])
    shell = program == "eval" or (body.kind == "<(" and program in SHELLS | {"source", "."})
    code = body.kind == "<(" and is_interpreter(program)
    for inline in (True, False):
        found = inline_code_word(words, inline)
        if found is not None and found[0] == k:
            shell, code = shell or inline, code or not inline
    languages = frozenset([interpreter_language(program)]) if code else NO_INTERPRETERS
    if program in PRINTERS or program in SHELLS or is_interpreter(program):
        return shell or printed[0], languages | printed[1]
    return shell, languages


def check_command(command: str, ctx: Context, policy: Policy, depth: int = 0,
                  runs: Readers = (False, NO_INTERPRETERS)) -> None:
    """Check a shell command; `runs` says whether its output may be run as shell, and as interpreter code."""
    if depth > MAX_SHELL_DEPTH:
        raise failure("shell nesting exceeds the inspection limit")
    tokens, bodies, _ = _shell_scan(command)
    bodies.sort(key=lambda body: body.position)  # Stable: an interpreter body stays before its shell twin.
    body_positions = [body.position for body in bodies]
    blocks: Optional[Blocks] = None
    current = command_context(ctx)
    current.cdpath = current.cdpath or CD_SEARCH.search(command.replace("_", "")) is not None
    current.cd_shadowed = current.cd_shadowed or cd_redefined(command)
    # The possible directories are exactly exec_dir and other_dirs; no cd that
    # may have failed has left an earlier one among them.
    known = current.cwd_certain
    # Every directory possible before a cd. A failed cd, or the end of a
    # subshell, can return the shell to any of them.
    left: Tuple[str, ...] = ()
    directory_changed = False
    has_or_branch = False
    previous_separator = ""
    offset = 0
    for segment in split_segments(tokens):
        start = tokens.index(segment[0], offset)
        end = start + len(segment)
        separator = tokens[end].value if end < len(tokens) else ""
        offset = end
        words = command_words(segment)
        local = command_context(current)
        options = list(env_options(words))
        for name, value, _ in options:
            if name in {"-C", "--chdir"}:
                candidates = tuple(path for directory in (local.exec_dir,) + local.other_dirs
                                   for path in resolve(value, directory, local.home))
                local = uncertain_context(local, ctx.exec_dir, *ctx.other_dirs, *candidates)
        segment_bodies = bodies[bisect.bisect_left(body_positions, start):bisect.bisect_left(body_positions, end)]
        shell_code = inline_code(words, shell=True)
        code = inline_code(words)
        index = program_index(words)
        program = basename(words[index]) if index is not None else ""
        if shell_code is not None:
            segment_bodies.append(ShellBody(shell_code))
        if code is not None:
            check_inline_code(code, local, policy, interpreter_language(program))
        for name, value, tail in options:
            if name in {"-S", "--split-string"}:
                # env inserts the split string before all remaining argv. Keep
                # that tail and the env prefix (the string may itself have -C).
                suffix = " ".join(token.raw for token in command_tokens(segment)[tail:])
                # xargs may append further unknown targets after that tail;
                # retain its conservative exemption semantics during recursion.
                prefix = "xargs env " if any(basename(words[i]) == "xargs" for i in program_indices(words)) else "env "
                segment_bodies.append(ShellBody(prefix + value + " " + suffix))
        for i, token in enumerate(segment[:-1]):
            if token.operator and token.value == "<<<":
                text = segment[i + 1].value
                if blocks is None:
                    blocks = _piped_blocks(tokens)
                shell, languages, out = _heredoc_consumer(tokens, tokens.index(token), blocks)
                if out:
                    languages |= runs[1]
                for language in languages:
                    check_inline_code(text, local, policy, language)
                if shell or (out and runs[0]):
                    segment_bodies.append(ShellBody(text))
        if index is not None and program == "dd":
            for arg in words[index + 1:]:
                if arg.startswith(("if=", "of=")):
                    check_path(arg[3:], local, policy, "Bash")
        # Secrets and selfmod remain in force even for an exempt cleanup.
        for word in words:
            if (policy.secrets or policy.selfmod) and word != code and word != shell_code and path_like(word, local):
                check_path(word, local, policy, "Bash")
        # A redirection after `)` or a closing `}` belongs to the group, and the
        # shell opens it where the group started (zsh ends a `{ … }` group without
        # a separator before `}`). That directory is among those possible here or
        # left by a cd since, so check them all.
        group: Optional[Context] = None
        for i, token in enumerate(segment):
            if (token.operator and token.value == ")") or (not token.operator and token.braces < 0):
                group = uncertain_context(local, *left)
            elif i + 1 < len(segment) and token.operator and token.value in REDIRECTIONS - {"<<", "<<-", "<<<", "<&"}:
                target = segment[i + 1].value
                if token.value != ">&":
                    check_path(target, local, policy, "Bash redirection")
                if group is not None and not (token.value == ">&" and (target.isdigit() or target == "-")):
                    check_path(target, group, policy, "Bash redirection", mutation=token.value != "<")
        mutations = mutation_operands(segment, words)
        for path in mutations:
            check_path(path, local, policy, "Bash write", mutation=True)
        check_destructive(segment, local, policy)
        # Already-denied commands need no directory scan. In particular an rm
        # glob never earns the literal-target temporary-cleanup exemption.
        for token in segment:
            if not token.operator and (policy.secrets or policy.selfmod):
                for path in shell_glob_paths(token, local):
                    check_path(path, local, policy, "Bash wildcard", mutation=token.value in mutations)
        # The command xargs runs gets the words xargs reads as operands. Where the call spells
        # them out, that command is checked as if they were written after it.
        xargs_at = next((i for i in program_indices(words) if basename(words[i]) == "xargs"), None)
        if xargs_at is not None:
            text = _literal_input(tokens, start, segment)
            if text is not None:
                for appended in xargs_commands(words, xargs_at, text):
                    check_command(" ".join(shell_word(word) for word in appended), local, policy, depth + 1)
        printed: Optional[Readers] = None
        for body in segment_bodies:
            if body.languages is not None:
                languages = body.languages | runs[1] if body.output else body.languages
                for language in languages:
                    check_inline_code(body.text, local, policy, language)
                continue
            if body.output and not runs[0]:
                continue
            # What a body prints reaches the output of this command, wherever a shell runs it.
            if blocks is None:
                blocks = _piped_blocks(tokens)
            if printed is None:
                printed = _output_readers(tokens, start, end, blocks, runs)
            body_runs = printed if body.holder is None else _substitution_runs(
                tokens, segment, body, blocks, printed, runs)
            check_command(body.text, local, policy, depth + 1, body_runs)
        # A name with a slash runs as a program, never as the builtin or a function,
        # and a child process cannot move the shell.
        if index is not None and program in {"cd", "pushd", "popd"} and "/" not in words[index]:
            args = words[index + 1:]
            raw_args = command_tokens(segment)[index + 1:]
            directory_changed = True
            literal_target = (program in {"cd", "pushd"} and len(args) == 1
                              and args[0] != "-" and not args[0].startswith("-")
                              and not any(c in args[0] or c in raw_args[0].raw for c in "$*?[`{}"))
            # A cd function or alias the command defines may go anywhere.
            literal_cd = literal_target and program == "cd" and not current.cd_shadowed
            chained = (index == 0 and separator == "&&" and not has_or_branch
                       and previous_separator not in {"|", "|&"})
            left = tuple(dict.fromkeys(left + (current.exec_dir,) + current.other_dirs))
            if literal_cd and chained and os.path.isabs(args[0]):
                current = command_context(current, os.path.normpath(args[0]), True)
                known = True
            elif literal_cd and chained and known and not args[0].startswith("~") and not current.cdpath:
                # A failed cd ends the && chain, so only its targets can follow. They
                # stay uncertain: a CDPATH the command builds would move a bare name.
                targets = tuple(dict.fromkeys(path for directory in (current.exec_dir,) + current.other_dirs
                                              for path in resolve(args[0], directory, current.home)))
                current = uncertain_context(command_context(current, targets[0], False), *targets[1:])
            else:
                candidates = tuple(path for directory in (current.exec_dir,) + current.other_dirs
                                   for path in resolve(args[0], directory, current.home)) if literal_target else ()
                current = uncertain_context(current, ctx.exec_dir, *ctx.other_dirs, *candidates)
                known = False
        # A failed cd can reach an OR/sequence branch in the old directory;
        # subshell changes do not propagate back to their parent either.
        if directory_changed and (separator not in {"", "&&"} or any(t.operator and t.value == ")" for t in segment)):
            current = uncertain_context(current, ctx.exec_dir, *ctx.other_dirs, *left)
            known = False
            left = ()  # current holds them now; a later cd adds them again
        has_or_branch = has_or_branch or separator == "||"
        if separator in {";", "\n", "&"}:
            has_or_branch = False
        previous_separator = separator


# ---------------------------------------------------------------------------
# File tools
# ---------------------------------------------------------------------------
def file_tool_path(tool_name: str, tool_input: JSONObject) -> Optional[str]:
    for key in PATH_KEYS.get(tool_name, ()):
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def check_file_tool(tool_name: str, tool_input: JSONObject, ctx: Context, policy: Policy) -> None:
    """Deny a file-tool call whose path is a secret. Grep and Glob with no
    search root are allowed: only the root is checked, never results."""
    path = file_tool_path(tool_name, tool_input)
    if path is None:
        if tool_name in ("Grep", "Glob"):
            return
        raise failure("%s call carries no path" % tool_name)
    check_path(path, ctx, policy, tool_name, mutation=tool_name in ("Edit", "Write", "NotebookEdit"))


# ---------------------------------------------------------------------------
# Codex patch headers
# ---------------------------------------------------------------------------
def check_patch(ctx: Context, policy: Policy) -> None:
    """Inspect mutation headers, never added/removed/context text as commands.

    Codex trims hunk headers outside updates, but preserves leading spaces
    inside updates (a space introduces context). Paths are literal, including
    a leading '~'. Codex's PathUri::join collapses '..' lexically before the
    filesystem sees it; normalize that target before following symlinks.
    Patch syntax/content validation remains the patch tool's responsibility.
    """
    patch = ctx.tool_input.get("command")
    if not isinstance(patch, str) or not patch.strip() or "\0" in patch:
        raise failure("apply_patch command must be nonempty patch text without NUL bytes")
    headers = ("Add File", "Update File", "Delete File", "Move to")
    in_update = False
    found = False
    for line in patch.split("\n"):
        header = line.rstrip() if in_update else line.strip()
        for kind in headers:
            prefix = "*** %s: " % kind
            if not header.startswith(prefix):
                continue
            path = header[len(prefix):]
            if not path:
                raise failure("apply_patch header has no path")
            found = True
            in_update = kind in ("Update File", "Move to")
            path = os.path.normpath(os.path.join(ctx.exec_dir, path))
            check_path(path, ctx, policy, "apply_patch %s" % kind, mutation=True)
            if kind == "Delete File" and "filesystem" in policy.destructive:
                # Patch filenames have no shell expansion: '$' and '[' are
                # literal characters, so use containment without shell filters.
                resolved = os.path.realpath(path)
                if not any(resolved.startswith(root.rstrip("/") + "/") for root in policy.tmp_roots):
                    raise Denied("destructive", "filesystem: apply_patch deletes a file", "filesystem")
            break
    # An empty patch is a valid no-op; other headerless input cannot be checked.
    if not found and patch.strip() != "*** Begin Patch\n*** End Patch":
        raise failure("apply_patch carries no recognized file headers")


# ---------------------------------------------------------------------------
# Capy execution tools
# ---------------------------------------------------------------------------
def capy_text(tool_input: JSONObject, key: str) -> str:
    value = tool_input.get(key)
    if not isinstance(value, str) or not value or "\0" in value:
        raise failure("capy %s must be a nonempty string without NUL bytes" % key)
    return value


def check_capy_tool(tool_name: str, ctx: Context, policy: Policy) -> None:
    """Inspect submitted code and file inputs; never execute or read their data."""
    tool_input = ctx.tool_input
    if tool_name == "capy_batch_execute":
        commands = tool_input.get("commands")
        # Capy's backend retains these older forms even though its advertised
        # schema uses object arrays. Normalize once, then inspect every child.
        if isinstance(commands, str):
            try:
                commands = json.loads(commands)
            except ValueError as exc:
                raise failure("capy commands must be a JSON array: %s" % exc)
        if not is_array(commands) or not commands:
            raise failure("capy commands must be a nonempty list")
        for entry in commands:
            if isinstance(entry, str):
                entry = {"command": entry}
            if not is_object(entry):
                raise failure("each capy batch command must be an object or string")
            # check_command owns a command-local context, so a child's cd
            # cannot affect later children (serial or parallel).
            check_command(capy_text(entry, "command"), ctx, policy)
        return
    if tool_name == "capy_execute_file":
        path = capy_text(tool_input, "path")
        # Make the literal project-relative path absolute before check_path
        # can interpret a leading '~' or use the execution directory.
        check_path(os.path.join(ctx.project_root, path), ctx, policy, "capy file read")
    language = capy_text(tool_input, "language")
    if language not in CAPY_LANGUAGES:
        raise failure("unsupported capy execution language %r" % language)
    code = capy_text(tool_input, "code")
    if language == "shell":
        check_command(code, ctx, policy)
    else:
        check_inline_code(code, ctx, policy, language)


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------
def evaluate(ctx: Context, policy: Policy) -> None:
    """Run the checks for one call. Returns None (allow) or raises Denied."""
    if ctx.tool_name in FILE_TOOLS:
        check_file_tool(ctx.tool_name, ctx.tool_input, ctx, policy)
        return
    if ctx.tool_name == "Bash":
        command = ctx.tool_input.get("command")
        if not isinstance(command, str):
            raise failure("Bash command must be a string")
        check_command(command, ctx, policy)
        return
    if ctx.tool_name == "apply_patch":
        check_patch(ctx, policy)
        return
    capy_tool = capy_tool_name(ctx.tool_name)
    if capy_tool is not None:
        check_capy_tool(capy_tool, ctx, policy)
        return
    # Unknown tools are allowed by design: dispatch is the engine's job and
    # the wrapper never filters by tool name.
    return


def decide(raw: str, env: Env, fallback_cwd: Optional[str] = None) -> List[str]:
    """Return config diagnostics on allow; raise Denied with them on refusal."""
    ctx = parse_payload(raw, env, fallback_cwd)
    rules = load_rules(rules_path(env))
    policy, messages = effective_policy(rules, ctx, env)
    try:
        evaluate(ctx, policy)
    except Denied as denied:
        denied.messages = messages
        raise
    return messages


# ---------------------------------------------------------------------------
# Emitter and entry point
# ---------------------------------------------------------------------------
def deny_output(reason: str, messages: Sequence[str] = ()) -> str:
    output: JSONObject = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }
    if messages:
        output["systemMessage"] = "\n".join(messages)
    return json.dumps(output)


def emit_deny(denied: Denied, stdout: Optional[TextIO] = None, stderr: Optional[TextIO] = None) -> None:
    """Write the deny on both channels. The caller exits 2."""
    out = stdout or sys.stdout
    err = stderr or sys.stderr
    reason = denied.reason()
    out.write(deny_output(reason, denied.messages) + "\n")
    out.flush()
    err.write(reason + "\n")
    err.flush()


def main() -> int:
    raw = sys.stdin.buffer.read().decode("utf-8", "replace")
    try:
        messages = decide(raw, os.environ)
        if messages:
            print(json.dumps({"systemMessage": "\n".join(messages)}))
    except Denied as denied:
        emit_deny(denied)
        return 2
    except Exception as exc:  # fail closed on anything unexpected
        emit_deny(failure("%s: %s" % (type(exc).__name__, exc)))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
