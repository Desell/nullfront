"""Tests for tools/claude/claude_hooks.py (the Claude Code hooks).

Run: python3 -m unittest discover -s tools/ci/tests
"""

from __future__ import annotations

import io
import json
import pathlib
import shlex
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "claude"))

import claude_hooks  # noqa: E402

HOOKS = pathlib.Path(claude_hooks.__file__).resolve()


class GitPushDetection(unittest.TestCase):
    def dirs(self, command: str) -> list[str]:
        return claude_hooks.git_push_dirs(command, "/repo")

    def test_finds_pushes(self) -> None:
        for command in (
            "git push",
            "git push -u origin claude/x",
            "cd sub && git push",
            "git fetch origin main && git merge --no-edit FETCH_HEAD; git push",
            "GIT_TRACE=1 git push",
            "/usr/bin/git push",
            "git -c core.x=y push",
            "for i in 1 2; do git push && break; done",
            "echo start\ngit push origin HEAD",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.dirs(command), ["/repo"])

    def test_git_dash_c_lints_that_directory(self) -> None:
        self.assertEqual(self.dirs("git -C other push"), ["/repo/other"])
        self.assertEqual(self.dirs('git -C "/abs dir" push'), ["/abs dir"])

    def test_ignores_non_pushes(self) -> None:
        for command in (
            "git status",
            "git stash push",
            "git log --grep push",
            "git pushx",
            "echo git push",
            'git commit -m "then git push"',
            "git commit -m 'git push; done'",
            "grep -n 'git push' docs/WORKFLOW.md",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.dirs(command), [])

    def test_unparseable_command_that_mentions_a_push_is_linted(self) -> None:
        self.assertEqual(self.dirs('git push "unclosed'), ["/repo"])
        self.assertEqual(self.dirs('ls "unclosed'), [])


class LintBeforePush(unittest.TestCase):
    def run_hook(self, command: str, lint_status: int) -> tuple[int, str]:
        lint = subprocess.CompletedProcess([], lint_status, "ok    gdformat\nFAIL  ruff", "")
        top = subprocess.CompletedProcess([], 0, str(claude_hooks.ROOT) + "\n", "")

        def fake_run(args: list[str], **_: object) -> subprocess.CompletedProcess:
            return top if args[:2] == ["git", "rev-parse"] else lint

        err = io.StringIO()
        data = {"cwd": str(claude_hooks.ROOT), "tool_input": {"command": command}}
        with mock.patch.object(claude_hooks.subprocess, "run", side_effect=fake_run) as run:
            with redirect_stderr(err):
                status = claude_hooks.lint_before_push(data)
        self.lint_calls = [c for c in run.call_args_list if c.args[0][0].endswith("lint.sh")]
        return status, err.getvalue()

    def test_failed_lint_blocks_the_push_with_only_the_problems(self) -> None:
        status, err = self.run_hook("git push -u origin b", 1)
        self.assertEqual(status, 2)
        self.assertIn("Push blocked", err)
        self.assertIn("FAIL  ruff", err)
        self.assertNotIn("ok    gdformat", err)

    def test_passing_lint_lets_the_push_through(self) -> None:
        self.assertEqual(self.run_hook("git push", 0), (0, ""))
        self.assertEqual(len(self.lint_calls), 1)

    def test_other_commands_never_run_lint(self) -> None:
        self.assertEqual(self.run_hook("git status", 1), (0, ""))
        self.assertEqual(self.lint_calls, [])

    def test_a_push_outside_a_nullfront_checkout_is_not_linted(self) -> None:
        with tempfile.TemporaryDirectory() as other:
            subprocess.run(["git", "init", "-q", other], check=True)
            data = {"cwd": other, "tool_input": {"command": "git push"}}
            self.assertEqual(claude_hooks.lint_before_push(data), 0)


class TrimTests(unittest.TestCase):
    def rewrite(self, command: str) -> str | None:
        out = io.StringIO()
        with redirect_stdout(out):
            status = claude_hooks.trim_tests({"tool_input": {"command": command, "x": 1}})
        self.assertEqual(status, 0)
        if not out.getvalue():
            return None
        updated = json.loads(out.getvalue())["hookSpecificOutput"]["updatedInput"]
        self.assertEqual(updated["x"], 1)  # other inputs are kept
        return updated["command"]

    def test_rewrites_plain_gut_runs(self) -> None:
        for command in (
            "godot --headless -s res://addons/gut/gut_cmdln.gd",
            "godot --headless --path . -s res://addons/gut/gut_cmdln.gd -gtest=res://tests/a.gd",
            "~/godot/godot --headless -s res://addons/gut/gut_cmdln.gd",
            "godot --headless -s addons/gut/gut_cmdln.gd -gselect='flight model'",
        ):
            with self.subTest(command=command):
                rewritten = self.rewrite(command)
                self.assertIsNotNone(rewritten)
                self.assertTrue(rewritten.startswith(command + " > "))
                self.assertIn(" summarize ", rewritten)

    def test_leaves_everything_else_alone(self) -> None:
        for command in (
            "ls",
            "godot --headless --path . --import",
            "godot --headless -s res://addons/gut/gut_cmdln.gd; rm -rf x",
            "godot --headless -s res://addons/gut/gut_cmdln.gd | tail",
            "godot --headless -s res://addons/gut/gut_cmdln.gd > out.txt",
            "godot --headless -s res://addons/gut/gut_cmdln.gd -gtest=$X",
            "godot --headless -s res://addons/gut/gut_cmdln.gd `id`",
            "godot --headless -s res://addons/gut/gut_cmdln.gd -gtest=*",
            # A prefix that is a syntax error on its own must stay one.
            ";touch /tmp/x; godot -s res://addons/gut/gut_cmdln.gd",
            "x;godot -s res://addons/gut/gut_cmdln.gd",
            "echo godot -s res://addons/gut/gut_cmdln.gd",
            "godot -s res://addons/gut/gut_cmdln.gd\nrm -rf x",
            "godot -s res://addons/gut/gut_cmdln.gd\n",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.rewrite(command))

    def test_summary_keeps_errors_failures_and_totals(self) -> None:
        log = "\n".join(
            [
                "\x1b[4mres://tests/unit/test_a.gd\x1b[0m",
                "* test_ok",
                "SCRIPT ERROR: Parse Error: bad",
                "SCRIPT ERROR: Parse Error: bad",
                *[f"* test_{i}" for i in range(300)],
                "==============================================",
                "= Run Summary",
                "==============================================",
                "",
                "",
                "res://tests/unit/test_a.gd",
                "- test_fails",
                "    [Failed]:  [1] expected to equal [2]",
                "Totals",
                "GUT 0.0.0:  https://example is now available!",
            ]
        )
        summary = claude_hooks.summarize(log)
        self.assertEqual(summary.count("SCRIPT ERROR"), 1)
        self.assertIn("[Failed]:  [1] expected to equal [2]", summary)
        self.assertNotIn("test_299", summary)
        self.assertNotIn("is now available", summary)
        self.assertNotIn("\n\n\n", summary)
        self.assertLess(len(summary.splitlines()), 15)

    def test_summary_without_run_summary_shows_the_tail(self) -> None:
        summary = claude_hooks.summarize("\n".join(f"line {i}" for i in range(100)))
        self.assertIn("No GUT run summary", summary)
        self.assertIn("line 99", summary)
        self.assertNotIn("line 39\n", summary)

    def test_rewritten_command_runs_in_the_shell_and_keeps_the_exit_code(self) -> None:
        # godot as a shell function: the rewrite must still reach it.
        rewritten = self.rewrite("godot --headless -s res://addons/gut/gut_cmdln.gd")
        fake = 'godot() { echo "= Run Summary"; echo "Failing Tests 1"; return 3; }; '
        result = subprocess.run(
            ["bash", "-c", fake + rewritten], capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 3)
        self.assertIn("Failing Tests 1", result.stdout)
        log = result.stdout.rsplit(": ", 1)[1].strip()
        self.assertIn("Failing Tests 1", pathlib.Path(log).read_text(encoding="utf-8"))
        pathlib.Path(log).unlink()

    def test_each_run_gets_its_own_log(self) -> None:
        command = "godot -s res://addons/gut/gut_cmdln.gd"
        first, second = self.rewrite(command), self.rewrite(command)
        self.assertNotEqual(first, second)
        for rewritten in (first, second):
            pathlib.Path(shlex.split(rewritten.split(" > ", 1)[1])[0]).unlink()

    def test_summarize_rejects_bad_arguments(self) -> None:
        with redirect_stderr(io.StringIO()):
            self.assertEqual(claude_hooks.summarize_log(["only-a-log"]), 2)
            self.assertEqual(claude_hooks.summarize_log(["/no/such/log", "0"]), 2)


class MalformedInput(unittest.TestCase):
    def run_main(self, hook: str, stdin: str) -> int:
        with (
            mock.patch.object(sys, "stdin", io.StringIO(stdin)),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            return claude_hooks.main([hook])

    def test_hooks_survive_odd_input(self) -> None:
        for stdin in ("not json", "[]", '{"tool_input": null}', '{"tool_input": "git push"}'):
            for hook in ("lint-before-push", "trim-tests"):
                with self.subTest(hook=hook, stdin=stdin):
                    self.assertEqual(self.run_main(hook, stdin), 0)

    def test_missing_cwd_falls_back_to_the_current_directory(self) -> None:
        data = {"cwd": "/no/such/dir", "tool_input": {"command": "git status"}}
        self.assertEqual(claude_hooks.lint_before_push(data), 0)


class SessionStart(unittest.TestCase):
    def test_reads_pins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            req = pathlib.Path(tmp) / "req.txt"
            req.write_text("# comment\ngdtoolkit==4.8.0\nruff==0.16.9  # why\n\n", "utf-8")
            pins = claude_hooks.pinned_requirements(req)
        self.assertEqual(pins, {"gdtoolkit": "4.8.0", "ruff": "0.16.9"})

    def test_unmet_pins_compare_installed_versions(self) -> None:
        versions = {"ruff": "0.16.9", "gdtoolkit": "4.7.0"}

        def version(name: str) -> str:
            if name not in versions:
                raise claude_hooks.importlib.metadata.PackageNotFoundError(name)
            return versions[name]

        with mock.patch.object(claude_hooks.importlib.metadata, "version", side_effect=version):
            unmet = claude_hooks.unmet_pins(
                {"ruff": "0.16.9", "gdtoolkit": "4.8.0", "shellcheck-py": "0.11.0.1"}
            )
        self.assertEqual(
            unmet,
            [
                "gdtoolkit==4.8.0 (installed: 4.7.0)",
                "shellcheck-py==0.11.0.1 (installed: none)",
            ],
        )

    def run_session_start(self, hooks_path: str, unmet: list[str]) -> list[list[str]]:
        calls: list[list[str]] = []

        def fake_run(args: list[str], **_: object) -> subprocess.CompletedProcess:
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, hooks_path + "\n", "")

        with (
            mock.patch.object(claude_hooks.subprocess, "run", side_effect=fake_run),
            mock.patch.object(claude_hooks, "unmet_pins", return_value=unmet),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(claude_hooks.session_start(claude_hooks.ROOT), 0)
        return [c for c in calls if c[0].endswith("setup_dev.sh")]

    def test_skips_setup_when_the_clone_is_set_up(self) -> None:
        self.assertEqual(self.run_session_start(".githooks", []), [])

    def test_runs_setup_when_a_pin_is_unmet_or_the_hook_is_off(self) -> None:
        self.assertEqual(len(self.run_session_start(".githooks", ["ruff==1 (installed: 2)"])), 1)
        self.assertEqual(len(self.run_session_start("", [])), 1)


class Settings(unittest.TestCase):
    def test_settings_call_existing_hooks(self) -> None:
        settings = json.loads((claude_hooks.ROOT / ".claude" / "settings.json").read_text("utf-8"))
        commands = [
            hook["command"]
            for groups in settings["hooks"].values()
            for group in groups
            for hook in group["hooks"]
        ]
        self.assertEqual(len(commands), 3)
        for command in commands:
            name = command.rsplit(" ", 1)[1]
            self.assertIn(name, ("session-start", "lint-before-push", "trim-tests"))
            self.assertIn("tools/claude/claude_hooks.py", command)
        self.assertTrue(HOOKS.is_file())


if __name__ == "__main__":
    unittest.main()
