"""Tests for tools/ci/ci_result.py, the "CI result" decision (issue #58).
Run: python3 -m unittest discover -s tools/ci/tests"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import ci_result  # noqa: E402

OLD = "a" * 40
NEW = "b" * 40


def needs(godot: str = "success", blender: str = "skipped", **others: str) -> dict:
    wanted = {"godot": "true", "blender": "false"}
    jobs = {"changes": {"result": "success", "outputs": wanted}}
    jobs |= {"repo": {"result": "success", "outputs": {}}, "lint": {"result": "success"}}
    jobs |= {"godot": {"result": godot}, "blender": {"result": blender}}
    jobs |= {"test-report": {"result": "success"}}
    for job, result in others.items():
        jobs[job] = {"result": result}
    return jobs


class DecideTest(unittest.TestCase):
    def test_all_passed_or_skipped_on_purpose(self):
        passed, _ = ci_result.decide(needs())
        self.assertTrue(passed)

    def test_failure_fails(self):
        passed, msgs = ci_result.decide(needs(lint="failure"))
        self.assertFalse(passed)
        self.assertIn("lint", msgs[-1])

    def test_wanted_job_skipped_fails(self):
        passed, msgs = ci_result.decide(needs(godot="skipped"))
        self.assertFalse(passed)
        self.assertIn("godot job was needed", msgs[-1])

    def test_unwanted_job_skipped_passes(self):
        self.assertTrue(ci_result.decide(needs(blender="skipped"))[0])

    def test_no_jobs_fails(self):
        self.assertFalse(ci_result.decide({})[0])

    def test_unexpected_result_fails(self):
        self.assertFalse(ci_result.decide(needs(repo="neutral"))[0])

    def test_cancelled_on_newest_head_fails(self):
        # Cancelled by hand, or the head is unchanged: still red.
        self.assertFalse(ci_result.decide(needs(godot="cancelled"), OLD, OLD)[0])
        # Not a PR, or the API call failed: no newest head known.
        self.assertFalse(ci_result.decide(needs(godot="cancelled"))[0])
        self.assertFalse(ci_result.decide(needs(godot="cancelled"), OLD, "")[0])

    def test_superseded_run_passes_with_notice(self):
        passed, msgs = ci_result.decide(needs(godot="cancelled"), OLD, NEW)
        self.assertTrue(passed)
        self.assertTrue(msgs[-1].startswith("::notice::Superseded"))
        self.assertIn(NEW[:7], msgs[-1])

    def test_superseded_run_with_a_real_failure_still_fails(self):
        passed, _ = ci_result.decide(needs(godot="cancelled", lint="failure"), OLD, NEW)
        self.assertFalse(passed)


class MainTest(unittest.TestCase):
    SCRIPT = os.path.join(HERE, "..", "ci_result.py")

    def run_script(self, env: dict[str, str]) -> subprocess.CompletedProcess:
        full = {
            k: v for k, v in os.environ.items() if k not in ("NEEDS", "RUN_HEAD", "LATEST_HEAD")
        }
        return subprocess.run(
            [sys.executable, self.SCRIPT], env=full | env, capture_output=True, text=True
        )

    def test_exit_codes(self):
        self.assertEqual(self.run_script({"NEEDS": json.dumps(needs())}).returncode, 0)
        cancelled = json.dumps(needs(godot="cancelled"))
        self.assertEqual(self.run_script({"NEEDS": cancelled}).returncode, 1)
        superseded = {"NEEDS": cancelled, "RUN_HEAD": OLD, "LATEST_HEAD": NEW}
        self.assertEqual(self.run_script(superseded).returncode, 0)

    def test_bad_input_fails(self):
        self.assertEqual(self.run_script({"NEEDS": "{"}).returncode, 1)
        self.assertEqual(self.run_script({"NEEDS": "[]"}).returncode, 1)
        self.assertEqual(self.run_script({}).returncode, 1)


if __name__ == "__main__":
    unittest.main()
