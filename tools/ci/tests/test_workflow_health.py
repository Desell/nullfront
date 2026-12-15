"""Tests for tools/ci/workflow_health.py (issue #54): each check passes
healthy runs and fails a broken example.
Run: python3 -m unittest discover -s tools/ci/tests"""

from __future__ import annotations

import json
import os
import sys
import unittest
from datetime import UTC, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import workflow_health as wh  # noqa: E402

NOW = datetime(2026, 12, 16, 3, 41, tzinfo=UTC)
SINCE = NOW - timedelta(hours=24)
SHA = "c" * 40


def stamp(minutes_ago: float) -> str:
    return (NOW - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    workflow: str,
    created: float = 60,
    *,
    took: float = 0.2,
    event: str = "pull_request",
    conclusion: str = "success",
) -> dict:
    return {
        "id": 1,
        "path": f".github/workflows/{workflow}",
        "event": event,
        "status": "completed",
        "conclusion": conclusion,
        "created_at": stamp(created),
        "updated_at": stamp(created - took),
        "display_title": "Board trigger for PR #9",
    }


class StartupFailureTest(unittest.TestCase):
    def test_healthy(self):
        self.assertEqual(wh.startup_failures([run("ci.yml"), run("labeler.yml")], SINCE), [])

    def test_startup_failure_reported(self):
        runs = [run("labeler.yml", event="pull_request_target", conclusion="startup_failure")]
        problems = wh.startup_failures(runs, SINCE)
        self.assertEqual(len(problems), 1)
        self.assertIn("labeler.yml", problems[0])

    def test_older_than_window_ignored(self):
        runs = [run("labeler.yml", created=25 * 60, conclusion="startup_failure")]
        self.assertEqual(wh.startup_failures(runs, SINCE), [])

    def test_workflow_file_from_path(self):
        self.assertEqual(wh.workflow_file({"path": ".github/workflows/ci.yml@main"}), "ci.yml")


class PrHeadTest(unittest.TestCase):
    REQUIRED = ["ci.yml", "pr-title.yml", "board-trigger.yml"]
    OLD_COMMIT = NOW - timedelta(hours=2)

    def check(self, runs: list[dict], committed: datetime = OLD_COMMIT) -> list[str]:
        return wh.missing_for_head(9, SHA, runs, self.REQUIRED, committed, NOW)

    def test_all_present(self):
        self.assertEqual(self.check([run(w) for w in self.REQUIRED]), [])

    def test_one_missing(self):
        problems = self.check([run("ci.yml"), run("board-trigger.yml")])
        self.assertEqual(len(problems), 1)
        self.assertIn("pr-title.yml", problems[0])

    def test_missing_even_on_a_fresh_head_once_another_ran(self):
        problems = self.check([run("ci.yml")], committed=NOW - timedelta(minutes=1))
        self.assertEqual(len(problems), 2)

    def test_fresh_head_with_no_runs_yet_waits(self):
        self.assertEqual(self.check([], committed=NOW - timedelta(minutes=1)), [])

    def test_old_head_with_no_runs_fails(self):
        self.assertEqual(len(self.check([])), 3)

    def test_conflicted_pr_with_no_runs_is_left_to_the_conflict(self):
        problems = wh.missing_for_head(9, SHA, [], self.REQUIRED, self.OLD_COMMIT, NOW, True)
        self.assertEqual(problems, [])
        # A conflict doesn't excuse a partial set of runs.
        problems = wh.missing_for_head(
            9, SHA, [run("ci.yml")], self.REQUIRED, self.OLD_COMMIT, NOW, True
        )
        self.assertEqual(len(problems), 2)


class ChainTest(unittest.TestCase):
    AFTER = {"board-trigger.yml": ["labeler.yml", "board.yml"]}

    def follow(self, created: float) -> list[dict]:
        return [
            run("labeler.yml", created, event="workflow_run"),
            run("board.yml", created, event="workflow_run"),
        ]

    def test_followed(self):
        runs = [run("board-trigger.yml", 60), *self.follow(59.7)]
        runs += [run("board-trigger.yml", 40), *self.follow(39.7)]
        self.assertEqual(wh.broken_chains(runs, self.AFTER, SINCE, NOW), [])

    def test_one_follower_serves_one_trigger(self):
        # Two triggers a few seconds apart but only one labeler run: one is lost.
        runs = [run("board-trigger.yml", 60), run("board-trigger.yml", 59.9)]
        runs += self.follow(59.5) + [run("board.yml", 59.4, event="workflow_run")]
        problems = wh.broken_chains(runs, self.AFTER, SINCE, NOW)
        self.assertEqual(len(problems), 1)
        self.assertIn("labeler.yml", problems[0])

    def test_no_follower(self):
        problems = wh.broken_chains([run("board-trigger.yml", 60)], self.AFTER, SINCE, NOW)
        self.assertEqual(len(problems), 2)

    def test_follower_too_late_or_wrong_event(self):
        runs = [run("board-trigger.yml", 120), *self.follow(60)]
        runs += [run("labeler.yml", 119.5, event="push"), run("board.yml", 119.5, event="push")]
        self.assertEqual(len(wh.broken_chains(runs, self.AFTER, SINCE, NOW)), 2)

    def test_recent_trigger_not_judged_yet(self):
        self.assertEqual(
            wh.broken_chains([run("board-trigger.yml", 5)], self.AFTER, SINCE, NOW), []
        )

    def test_startup_failed_trigger_left_to_the_startup_check(self):
        runs = [run("board-trigger.yml", 60, conclusion="startup_failure")]
        self.assertEqual(wh.broken_chains(runs, self.AFTER, SINCE, NOW), [])


class FakeApi(wh.Api):
    """Serves a fixed number of runs, capped like GitHub's filtered queries."""

    def __init__(self, count: int, cap: int = 1000) -> None:
        super().__init__("o/r", "")
        self.count = count
        self.cap = cap

    def get(self, path: str) -> dict:
        page = int(path.rsplit("page=", 1)[1])
        served = min(self.count, self.cap)
        n = max(0, min(100, served - (page - 1) * 100))
        return {"total_count": self.count, "workflow_runs": [run("ci.yml")] * n}


class TruncationTest(unittest.TestCase):
    def test_all_runs_listed(self):
        api = FakeApi(250)
        runs = api.pages("actions/runs?created=x", "workflow_runs")
        self.assertEqual(len(runs), 250)
        self.assertEqual(wh.truncated(len(runs), api.total), [])

    def test_capped_list_is_reported(self):
        api = FakeApi(1400)
        runs = api.pages("actions/runs?created=x", "workflow_runs")
        self.assertEqual(len(runs), 1000)
        problems = wh.truncated(len(runs), api.total)
        self.assertEqual(len(problems), 1)
        self.assertIn("1000 of 1400", problems[0])


class ConfigTest(unittest.TestCase):
    def test_config_names_real_workflows(self):
        with open(wh.CONFIG, encoding="utf-8") as fh:
            config = json.load(fh)
        root = os.path.join(os.path.dirname(wh.CONFIG), "..", "..", ".github", "workflows")
        names = list(config["per_pr_head"]) + list(config["after_run"])
        names += [w for ws in config["after_run"].values() for w in ws]
        for name in names:
            self.assertTrue(os.path.exists(os.path.join(root, name)), name)
        wh.when(config["ignore_runs_before"])


if __name__ == "__main__":
    unittest.main()
