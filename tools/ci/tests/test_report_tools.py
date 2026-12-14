"""Tests for tools/ci/test_report.py and tools/ci/flaky_tests.py.

Run: python3 -m unittest discover -s tools/ci/tests
Each tool is checked on bad input too: a check that can't fail is no check
(docs/QA.md §1).
"""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import flaky_tests  # noqa: E402
import test_report  # noqa: E402

JUNIT = """<?xml version="1.0" encoding="UTF-8"?>
<testsuites name="GutTests" failures="1" tests="4">
  <testsuite name="tests/unit/test_a.gd" tests="4">
    <testcase name="test_ok" status="pass" classname="tests/unit/test_a.gd" time="0.5"></testcase>
    <testcase name="test_slow" status="pass" classname="tests/unit/test_a.gd" time="9.0"></testcase>
    <testcase name="test_bad" status="fail" classname="tests/unit/test_a.gd" time="1.0">
      <failure message="expected 1 | got 2&#10;second line"></failure>
    </testcase>
    <testcase name="test_later" status="pending" classname="tests/unit/test_a.gd" time="0"></testcase>
  </testsuite>
</testsuites>
"""


class ReportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.dir.name)

    def tearDown(self) -> None:
        self.dir.cleanup()

    def write(self, name: str, text: str) -> str:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return str(path)

    def test_missing_inputs_are_not_run_never_pass(self) -> None:
        out = test_report.build(None, str(self.root / "nope.json"), str(self.root / "noperf"), "T")
        self.assertIn("**GUT:** not run", out)
        self.assertIn("**QA bot runs:** not run", out)
        self.assertIn("**Scene profiling:** not run", out)
        self.assertIn("Verdict: ⚠️ incomplete", out)
        self.assertNotIn("✅ all reported checks passed", out)
        self.assertTrue(out.startswith(test_report.MARKER))

    def test_counts_failures_skips_and_escapes_pipes(self) -> None:
        lines, state = test_report.junit_section(self.write("gut.xml", JUNIT))
        text = "\n".join(lines)
        self.assertEqual(state, "fail")
        self.assertIn("2 passed, 1 failed, 1 skipped/pending (4 tests)", text)
        self.assertIn("`tests/unit/test_a.gd::test_bad`: expected 1 \\| got 2", text)
        self.assertNotIn("second line", text)
        self.assertIn("`test_slow` 9.0 s", text.split("Slowest:")[1].split(",")[0])

    def test_truncated_junit_is_a_failure_not_a_crash(self) -> None:
        path = self.write("gut.xml", JUNIT[: len(JUNIT) // 2])
        out = test_report.build(path, None, None, "T")
        self.assertIn("**GUT:** ❌ results unreadable", out)
        self.assertIn("Verdict: ❌ failing", out)

    def test_empty_junit_is_a_failure(self) -> None:
        _, state = test_report.junit_section(self.write("gut.xml", "<testsuites></testsuites>"))
        self.assertEqual(state, "fail")

    def test_qa_report_fail_skip_and_bad_json(self) -> None:
        report = {
            "runs": [
                {
                    "name": "a|b",
                    "result": "pass",
                    "ticks": 600,
                    "rooms_visited": ["x"],
                    "message": "",
                },
                {"name": "m2", "result": "skip", "message": "build lacks: helm"},
                {"name": "monkey", "result": "fail", "message": "fell\nthrough | floor"},
            ]
        }
        lines, state = test_report.qa_section(self.write("qa.json", json.dumps(report)))
        text = "\n".join(lines)
        self.assertEqual(state, "fail")
        self.assertIn("3 runs, 1 failed, ⚠️ 1 skipped", text)
        self.assertIn("| a\\|b | ✅ pass | 10 s | 1 |", text)
        self.assertIn("fell through \\| floor", text)
        self.assertIn("⚠️ Skipped", text)
        for bad in ('{"runs": [', '{"no_runs": 1}', '{"runs": 3}'):
            lines, state = test_report.qa_section(self.write("bad.json", bad))
            self.assertEqual(state, "fail", bad)
            self.assertIn("report unreadable", lines[0])

    def test_qa_report_with_no_runs_is_a_failure(self) -> None:
        _, state = test_report.qa_section(self.write("qa.json", '{"runs": []}'))
        self.assertEqual(state, "fail")

    def test_perf_over_budget_and_unreadable(self) -> None:
        self.write(
            "perf/ok.json",
            json.dumps({"scene": "res://a.tscn", "peaks": {"draw_calls": 10}, "problems": []}),
        )
        self.write(
            "perf/over.json",
            json.dumps({"scene": "res://b.tscn", "peaks": {}, "problems": ["draw_calls 9 > 1"]}),
        )
        self.write("perf/zz.json", "{trunc")
        lines, state = test_report.perf_section(str(self.root / "perf"))
        text = "\n".join(lines)
        self.assertEqual(state, "fail")
        self.assertIn("| res://a.tscn | 10 | 0 | 0 | ✅ |", text)
        self.assertIn("❌ draw_calls 9 > 1", text)
        self.assertIn("| zz.json | ? | ? | ? | ❌ unreadable", text)

    def test_all_green_says_so(self) -> None:
        gut = self.write(
            "gut.xml",
            JUNIT.replace('status="fail"', 'status="pass"')
            .replace("<failure", "<x")
            .replace("</failure>", "</x>"),
        )
        qa = self.write("qa.json", json.dumps({"runs": [{"name": "a", "result": "pass"}]}))
        self.write("perf/ok.json", json.dumps({"scene": "s", "peaks": {}, "problems": []}))
        out = test_report.build(gut, qa, str(self.root / "perf"), "T", "https://x/runs/42")
        self.assertIn("Verdict: ✅", out)
        self.assertIn("[42](https://x/runs/42)", out)


class FlakyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.dir.name)

    def tearDown(self) -> None:
        self.dir.cleanup()

    def junit(self, name: str, results: dict[str, str]) -> str:
        cases = "".join(
            f'<testcase name="{n}" classname="t.gd" status="{s}">{"<failure/>" if s == "fail" else ""}</testcase>'
            for n, s in results.items()
        )
        path = self.root / name
        path.write_text(f"<testsuites><testsuite>{cases}</testsuite></testsuites>")
        return str(path)

    def test_flaky_and_always_failing_are_told_apart(self) -> None:
        a = self.junit("1.xml", {"steady": "pass", "flaky": "pass", "broken": "fail"})
        b = self.junit("2.xml", {"steady": "pass", "flaky": "fail", "broken": "fail"})
        out = flaky_tests.summarize([a, b])
        self.assertIn("2 runs of 3 tests; 1 flaky, 1 failing every run", out)
        self.assertIn("- flaky: `t.gd::flaky` (pass, fail)", out)
        self.assertIn("- failing: `t.gd::broken`", out)
        self.assertNotIn("steady", out)

    def test_a_test_missing_from_one_run_counts_as_flaky(self) -> None:
        a = self.junit("1.xml", {"x": "pass", "y": "pass"})
        b = self.junit("2.xml", {"x": "pass"})
        self.assertIn("flaky: `t.gd::y` (pass, missing)", flaky_tests.summarize([a, b]))

    def test_truncated_run_is_listed_not_a_crash(self) -> None:
        a = self.junit("1.xml", {"x": "pass"})
        bad = self.root / "2.xml"
        bad.write_text("<testsuites><testsuite><testcase")
        out = flaky_tests.summarize([a, str(bad)])
        self.assertIn("could not read", out)
        self.assertIn("1 runs of 1 tests", out)
        self.assertIn("no readable JUnit files", flaky_tests.summarize([str(bad)]))


if __name__ == "__main__":
    unittest.main()
