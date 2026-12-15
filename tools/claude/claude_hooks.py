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
                                      run to go through run-trimmed.
    claude_hooks.py run-trimmed CMD   Run CMD, keep its full output in a log
                                      file and print only script errors, the
                                      GUT run summary and the log's path.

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
PLAIN_COMMAND = re.compile(r"^[A-Za-z0-9_./~=:,+@%\"' -]+$")
GUT_SCRIPT = re.compile(r"^(res://)?(.*/)?addons/gut/gut_cmdln\.gd$")


def is_plain_gut_run(command: str) -> bool:
    if not PLAIN_COMMAND.match(command):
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
    return data if isinstance(data, dict) else {}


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
    hooks_path = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    unmet = unmet_pins(pinned_requirements(root / "tools" / "requirements-dev.txt"))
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
        wrapper = f"python3 {shlex.quote(str(pathlib.Path(__file__).resolve()))} run-trimmed"
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "updatedInput": {**tool_input, "command": f"{wrapper} {command}"},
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


def run_trimmed(args: list[str]) -> int:
    if not args:
        print("claude_hooks: run-trimmed needs a command", file=sys.stderr)
        return 2
    log = pathlib.Path(tempfile.gettempdir()) / "nullfront-gut-last.log"
    with log.open("w", encoding="utf-8", errors="replace") as out:
        try:
            status = subprocess.run(args, stdout=out, stderr=subprocess.STDOUT, check=False)
        except OSError as error:
            print(f"claude_hooks: can't run {args[0]}: {error}", file=sys.stderr)
            return 127
    text = log.read_text(encoding="utf-8", errors="replace")
    print(summarize(text))
    print(f"Full output ({len(text.splitlines())} lines): {log}")
    return status.returncode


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
    if name == "run-trimmed":
        return run_trimmed(args)
    print(f"claude_hooks: unknown hook '{name}'", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
