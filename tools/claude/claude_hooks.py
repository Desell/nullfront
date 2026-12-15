#!/usr/bin/env python3
"""Claude Code hooks for Nullfront, registered in .claude/settings.json.

They enforce two CLAUDE.md rules for Claude sessions and keep test output
short. Python only (no jq, no GNU-only tools), so they run the same on Linux,
macOS and cloud containers.

    claude_hooks.py session-start     SessionStart: run tools/setup_dev.sh
                                      when a pinned linter is missing or at
                                      another version, or the pre-commit hook
                                      is off.
    claude_hooks.py lint-before-push  PreToolUse (Bash): before a `git push`,
                                      run tools/lint.sh in that repository;
                                      exit 2 (block the push) if it fails.
    claude_hooks.py trim-tests        PreToolUse (Bash): rewrite a plain GUT
                                      run to `CMD > LOG 2>&1; ... summarize`,
                                      so the shell still runs CMD (aliases
                                      and functions work) but only the summary
                                      reaches Claude.
    claude_hooks.py summarize LOG RC  Print script errors, the GUT run summary
                                      and the log's path; exit with RC.

Tests: tools/ci/tests/test_claude_hooks.py.
"""

from __future__ import annotations

import importlib.metadata
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]

# --- shell command parsing ---------------------------------------------------

SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", "\n", ";;", "|&"}
# git options that take the next word as their value.
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Words that can come before a command in the same simple command.
COMMAND_PREFIXES = {"do", "then", "else", "elif", "time", "!", "{", "command", "exec", "nohup"}


def split_commands(command: str) -> list[list[str]] | None:
    """Split a shell command line into simple commands (lists of words).

    Quotes are honoured, so `git commit -m "git push"` is one command whose
    words don't include a push. Returns None when the line can't be parsed
    (for example an unclosed quote).
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    commands: list[list[str]] = [[]]
    for token in tokens:
        if token in SEPARATORS or set(token) <= set("();|&\n"):
            commands.append([])
        else:
            commands[-1].append(token)
    return [words for words in commands if words]


def git_push_dirs(command: str, cwd: str) -> list[str]:
    """Directories of every `git push` in the command line, in order."""
    commands = split_commands(command)
    if commands is None:
        # Unparseable: lint the working directory if it might be a push.
        return [cwd] if re.search(r"\bgit\b.*\bpush\b", command) else []
    dirs: list[str] = []
    for words in commands:
        i = 0
        while i < len(words) and (ENV_ASSIGNMENT.match(words[i]) or words[i] in COMMAND_PREFIXES):
            i += 1
        if i >= len(words) or os.path.basename(words[i]) != "git":
            continue
        i += 1
        where = cwd
        while i < len(words) and words[i].startswith("-"):
            option = words[i]
            if option in GIT_OPTIONS_WITH_VALUE and i + 1 < len(words):
                if option == "-C":
                    where = os.path.join(where, os.path.expanduser(words[i + 1]))
                i += 2
            else:
                i += 1
        if i < len(words) and words[i] == "push":
            dirs.append(where)
    return dirs


# Characters a GUT command may contain to be rewritten: no shell operators,
# redirects, expansions ($, `), globs or comments, so passing it on as
# arguments runs exactly what the original would have.
PLAIN_COMMAND = re.compile(r"[A-Za-z0-9_./~=:,+@%\"' -]+")
GUT_SCRIPT = re.compile(r"^(res://)?(.*/)?addons/gut/gut_cmdln\.gd$")


def is_plain_gut_run(command: str) -> bool:
    if not PLAIN_COMMAND.fullmatch(command):
        return False
    commands = split_commands(command)
    if not commands or len(commands) != 1:
        return False
    words = commands[0]
    if os.path.basename(words[0]) != "godot":
        return False
    return any(words[i] == "-s" and GUT_SCRIPT.match(words[i + 1]) for i in range(len(words) - 1))


# --- hooks -------------------------------------------------------------------


def read_hook_input() -> dict:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(f"claude_hooks: hook input is not JSON: {error}", file=sys.stderr)
        return {}
    if not isinstance(data, dict):
        return {}
    if not isinstance(data.get("tool_input"), dict):
        data["tool_input"] = {}
    return data


def pinned_requirements(path: pathlib.Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if "==" in line:
            name, version = line.split("==", 1)
            pins[name.strip()] = version.strip()
    return pins


def unmet_pins(pins: dict[str, str]) -> list[str]:
    unmet: list[str] = []
    for name, version in pins.items():
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            installed = None
        if installed != version:
            unmet.append(f"{name}=={version} (installed: {installed or 'none'})")
    return unmet


def session_start(root: pathlib.Path) -> int:
    """Run tools/setup_dev.sh unless this clone is already set up."""
    requirements = root / "tools" / "requirements-dev.txt"
    if not requirements.is_file():
        print(f"setup: skipped, no {requirements} (not a Nullfront checkout?)", file=sys.stderr)
        return 0
    try:
        hooks_path = subprocess.run(
            ["git", "config", "--get", "core.hooksPath"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
    except OSError as error:
        print(f"setup: skipped, can't run git: {error}", file=sys.stderr)
        return 0
    unmet = unmet_pins(pinned_requirements(requirements))
    if not unmet and hooks_path == ".githooks":
        return 0
    reasons = unmet + ([] if hooks_path == ".githooks" else ["pre-commit hook off"])
    print(f"setup: running tools/setup_dev.sh ({'; '.join(reasons)})", file=sys.stderr)
    # stdout of a SessionStart hook goes into Claude's context; keep it quiet.
    result = subprocess.run(
        [str(root / "tools" / "setup_dev.sh")], cwd=root, stdout=sys.stderr, check=False
    )
    return result.returncode


LINT_NOISE = re.compile(
    r"^(ok |Success: no problems|All checks passed|\d+ files? (already formatted|would be left "
    r"unchanged)|Ran \d+ tests|OK$|-+$|vendor_actions:)"
)


def lint_before_push(data: dict) -> int:
    command = str(data.get("tool_input", {}).get("command", ""))
    cwd = str(data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if not os.path.isdir(cwd):
        cwd = os.getcwd()
    for where in git_push_dirs(command, cwd):
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=where if os.path.isdir(where) else cwd,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        lint = pathlib.Path(top) / "tools" / "lint.sh" if top else None
        if lint is None or not lint.is_file():
            continue  # not a Nullfront checkout: nothing to lint
        result = subprocess.run([str(lint)], cwd=top, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            problems = [
                line
                for line in (result.stdout + result.stderr).splitlines()
                if not LINT_NOISE.match(line)
            ]
            print(
                "Push blocked: tools/lint.sh failed (CLAUDE.md: lint before every push).\n"
                "Fix it ('tools/lint.sh --fix' formats), commit, then push again.\n"
                + "\n".join(problems[-60:]),
                file=sys.stderr,
            )
            return 2
    return 0


def trim_tests(data: dict) -> int:
    tool_input = data.get("tool_input", {})
    command = str(tool_input.get("command", ""))
    if is_plain_gut_run(command):
        # One log per run, so overlapping runs don't mix their output.
        handle, log = tempfile.mkstemp(prefix="nullfront-gut-", suffix=".log")
        os.close(handle)
        hooks = shlex.quote(str(pathlib.Path(__file__).resolve()))
        rewritten = f"{command.strip()} > {shlex.quote(log)} 2>&1; python3 {hooks} summarize {shlex.quote(log)} $?"
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "updatedInput": {**tool_input, "command": rewritten},
            }
        }
        print(json.dumps(output))
    return 0


ANSI = re.compile(r"\x1b\[[0-9;]*m")
SCRIPT_ERROR = re.compile(r"SCRIPT ERROR|Parse Error|Failed to load|Compile Error")


def summarize(text: str) -> str:
    """Script errors, then GUT's run summary (or the tail if there is none)."""
    lines = ANSI.sub("", text).splitlines()
    parts: list[str] = []
    errors = list(dict.fromkeys(line for line in lines if SCRIPT_ERROR.search(line)))
    if errors:
        parts += ["Script errors (first 20, deduplicated):", *errors[:20], ""]
    start = next((i for i, line in enumerate(lines) if line.startswith("= Run Summary")), None)
    if start is None:
        parts += ["No GUT run summary; last 60 lines:", *lines[-60:]]
    else:
        summary = [
            line for line in lines[start:] if not re.match(r"^GUT .* is now available|^=+$", line)
        ]
        # Collapse runs of blank lines.
        parts += [
            line for i, line in enumerate(summary) if line.strip() or (i and summary[i - 1].strip())
        ]
    return "\n".join(parts)


def summarize_log(args: list[str]) -> int:
    """Print the summary of a finished run's log; exit with the run's code."""
    if len(args) != 2 or not args[1].lstrip("-").isdigit():
        print("claude_hooks: summarize needs LOG and EXIT_CODE", file=sys.stderr)
        return 2
    log = pathlib.Path(args[0])
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        print(f"claude_hooks: can't read {log}: {error}", file=sys.stderr)
        return 2
    print(summarize(text))
    print(f"Full output ({len(text.splitlines())} lines): {log}")
    return int(args[1])


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    name, args = argv[0], argv[1:]
    root = pathlib.Path(os.environ.get("CLAUDE_PROJECT_DIR") or ROOT)
    if name == "session-start":
        return session_start(root)
    if name == "lint-before-push":
        return lint_before_push(read_hook_input())
    if name == "trim-tests":
        return trim_tests(read_hook_input())
    if name == "summarize":
        return summarize_log(args)
    print(f"claude_hooks: unknown hook '{name}'", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
