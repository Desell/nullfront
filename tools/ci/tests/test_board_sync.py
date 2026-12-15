"""Tests for tools/github/board_sync.py (the project board automation).

Run: python3 -m unittest discover -s tools/ci/tests
The GitHub API is replaced by FakeGitHub, a small in-memory board that
answers the script's GraphQL calls, so every rule is checked end to end
without a token.
"""

from __future__ import annotations

import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from typing import Any
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "github"))

import board_sync  # noqa: E402
from board_sync import BACKLOG, DONE, IN_PROGRESS, IN_REVIEW  # noqa: E402

OPTIONS = ["Backlog", "Ready", "In progress", "In review", "Done"]


class FakeGitHub:
    """An in-memory project board answering board_sync's GraphQL calls."""

    def __init__(self, options: list[str] | None = None, title: str = "Nullfront") -> None:
        self.title = title
        self.options = {name: f"opt-{name}" for name in (options or OPTIONS)}
        self.items: dict[str, dict[str, Any]] = {}  # item id -> {content, status}
        self.content_state: dict[str, str] = {}  # content id -> OPEN/CLOSED/MERGED
        self.links: dict[str, list[str]] = {}  # PR id -> issue ids
        self.writes = 0

    def item_for(self, content_id: str) -> str | None:
        for item_id, item in self.items.items():
            if item["content"] == content_id:
                return item_id
        return None

    def status(self, content_id: str) -> str:
        item_id = self.item_for(content_id)
        return self.items[item_id]["status"] if item_id else "<not on board>"

    def put(self, content_id: str, status: str = "", state: str = "OPEN") -> None:
        self.items[f"item-{content_id}"] = {"content": content_id, "status": status}
        self.content_state.setdefault(content_id, state)

    def __call__(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if "projectsV2" in query:
            field = {
                "id": "field-status",
                "options": [{"id": i, "name": n} for n, i in self.options.items()],
            }
            return {
                "user": {
                    "projectsV2": {
                        "nodes": [
                            {"id": "proj-other", "title": "Nullfront old", "field": None},
                            {"id": "proj", "title": self.title, "field": field},
                        ]
                    }
                }
            }
        if "addProjectV2ItemById" in query:
            self.writes += 1
            item_id = self.item_for(variables["c"])
            if item_id is None:
                item_id = f"item-{variables['c']}"
                self.items[item_id] = {"content": variables["c"], "status": ""}
            return {"addProjectV2ItemById": {"item": {"id": item_id}}}
        if "updateProjectV2ItemFieldValue" in query:
            self.writes += 1
            name = next(n for n, i in self.options.items() if i == variables["o"])
            self.items[variables["i"]]["status"] = name
            return {"updateProjectV2ItemFieldValue": {"projectV2Item": {"id": variables["i"]}}}
        if "closingIssuesReferences" in query:
            nodes = [
                {"id": i, "number": int(i.removeprefix("I")), "state": self.content_state[i]}
                for i in self.links.get(variables["pr"], [])
            ]
            return {"node": {"closingIssuesReferences": {"nodes": nodes}}}
        if "items(first: 100" in query:
            nodes = [
                {
                    "id": item_id,
                    "fieldValueByName": {"name": item["status"]} if item["status"] else None,
                    "content": {"state": self.content_state.get(item["content"], "OPEN")},
                }
                for item_id, item in self.items.items()
            ]
            return {
                "node": {
                    "items": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}
                }
            }
        if "fieldValueByName" in query:
            status = self.items[variables["i"]]["status"]
            return {"node": {"fieldValueByName": {"name": status} if status else None}}
        raise AssertionError(f"unexpected query: {query}")


def issue_event(action: str, number: int = 1) -> dict[str, Any]:
    return {"action": action, "issue": {"node_id": f"I{number}", "number": number}}


def pr_event(action: str, draft: bool = False, state: str = "open", merged: bool = False):
    pr = {"node_id": "PR9", "number": 9, "draft": draft, "state": state, "merged": merged}
    return {"action": action, "pull_request": pr}


class BoardSyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self.gh = FakeGitHub()
        self.out = io.StringIO()

    def board(self) -> board_sync.Board:
        return board_sync.Board(self.gh, "Desell", "Nullfront")

    def run_event(self, name: str, payload: dict[str, Any]) -> None:
        with redirect_stdout(self.out):
            board_sync.apply_event(self.board(), name, payload)

    # Issues -------------------------------------------------------------
    def test_opened_issue_is_added_to_backlog(self) -> None:
        self.run_event("issues", issue_event("opened"))
        self.assertEqual(self.gh.status("I1"), BACKLOG)

    def test_opened_issue_keeps_a_status_already_set(self) -> None:
        self.gh.put("I1", "Ready")
        self.run_event("issues", issue_event("opened"))
        self.assertEqual(self.gh.status("I1"), "Ready")

    def test_closed_issue_moves_to_done(self) -> None:
        self.gh.put("I1", IN_REVIEW)
        self.run_event("issues", issue_event("closed"))
        self.assertEqual(self.gh.status("I1"), DONE)

    def test_reopened_issue_moves_to_backlog(self) -> None:
        self.gh.put("I1", DONE)
        self.run_event("issues", issue_event("reopened"))
        self.assertEqual(self.gh.status("I1"), BACKLOG)

    def test_other_issue_actions_change_nothing(self) -> None:
        self.run_event("issues", issue_event("labeled"))
        self.assertEqual(self.gh.writes, 0)

    # Pull requests ------------------------------------------------------
    def test_ready_pr_and_its_open_issue_go_to_in_review(self) -> None:
        self.gh.put("I1", "Ready")
        self.gh.put("I2", DONE, state="CLOSED")
        self.gh.links["PR9"] = ["I1", "I2"]
        self.run_event("pull_request_target", pr_event("opened"))
        self.assertEqual(self.gh.status("PR9"), IN_REVIEW)
        self.assertEqual(self.gh.status("I1"), IN_REVIEW)
        self.assertEqual(self.gh.status("I2"), DONE, "a closed issue never leaves Done")

    def test_draft_pr_goes_to_in_progress(self) -> None:
        self.gh.put("I1", BACKLOG)
        self.gh.links["PR9"] = ["I1"]
        self.run_event("pull_request_target", pr_event("opened", draft=True))
        self.assertEqual(self.gh.status("PR9"), IN_PROGRESS)
        self.assertEqual(self.gh.status("I1"), IN_PROGRESS)

    def test_linked_issue_not_on_board_is_added(self) -> None:
        self.gh.content_state["I3"] = "OPEN"
        self.gh.links["PR9"] = ["I3"]
        self.run_event("pull_request_target", pr_event("ready_for_review"))
        self.assertEqual(self.gh.status("I3"), IN_REVIEW)

    def test_converted_to_draft_moves_back_to_in_progress(self) -> None:
        self.gh.put("PR9", IN_REVIEW)
        self.run_event("pull_request_target", pr_event("converted_to_draft", draft=True))
        self.assertEqual(self.gh.status("PR9"), IN_PROGRESS)

    def test_edit_links_a_new_issue_but_keeps_the_pr_column(self) -> None:
        self.gh.put("PR9", IN_PROGRESS)  # moved by hand
        self.gh.put("I1", BACKLOG)
        self.gh.links["PR9"] = ["I1"]
        self.run_event("pull_request_target", pr_event("edited"))
        self.assertEqual(self.gh.status("PR9"), IN_PROGRESS)
        self.assertEqual(self.gh.status("I1"), IN_REVIEW)

    def test_merged_pr_and_its_issues_go_to_done(self) -> None:
        self.gh.put("PR9", IN_REVIEW)
        self.gh.put("I1", IN_REVIEW)
        self.gh.links["PR9"] = ["I1"]
        self.run_event("pull_request_target", pr_event("closed", state="closed", merged=True))
        self.assertEqual(self.gh.status("PR9"), DONE)
        self.assertEqual(self.gh.status("I1"), DONE)

    def test_pr_closed_unmerged_returns_open_issues_to_backlog(self) -> None:
        self.gh.put("PR9", IN_REVIEW)
        self.gh.put("I1", IN_REVIEW)
        self.gh.links["PR9"] = ["I1"]
        self.run_event("pull_request_target", pr_event("closed", state="closed"))
        self.assertEqual(self.gh.status("PR9"), DONE)
        self.assertEqual(self.gh.status("I1"), BACKLOG)

    def test_edits_to_a_closed_pr_change_nothing(self) -> None:
        self.gh.put("PR9", DONE)
        self.run_event("pull_request_target", pr_event("edited", state="closed", merged=True))
        self.assertEqual(self.gh.writes, 0)

    def test_unchanged_status_is_not_written_again(self) -> None:
        self.gh.put("PR9", IN_REVIEW)
        self.run_event("pull_request_target", pr_event("synchronize"))
        self.assertEqual(self.gh.writes, 1)  # only the idempotent add

    # Sweep --------------------------------------------------------------
    def test_sweep_fills_only_empty_statuses(self) -> None:
        self.gh.put("I1", "")
        self.gh.put("I2", "", state="CLOSED")
        self.gh.put("PR9", "", state="MERGED")
        self.gh.put("I4", "Ready")
        with redirect_stdout(self.out):
            board_sync.sweep(self.board())
        self.assertEqual(self.gh.status("I1"), BACKLOG)
        self.assertEqual(self.gh.status("I2"), DONE)
        self.assertEqual(self.gh.status("PR9"), DONE)
        self.assertEqual(self.gh.status("I4"), "Ready")

    # Failures -----------------------------------------------------------
    def test_missing_board_is_an_error(self) -> None:
        with self.assertRaisesRegex(board_sync.BoardError, "no project titled"):
            board_sync.Board(FakeGitHub(title="Other"), "Desell", "Nullfront")

    def test_missing_status_column_is_an_error(self) -> None:
        gh = FakeGitHub(options=["Todo", "In progress", "Done"])
        with self.assertRaisesRegex(board_sync.BoardError, "lacks options"):
            board_sync.Board(gh, "Desell", "Nullfront")

    def test_main_fails_without_token(self) -> None:
        with mock.patch.dict(os.environ, {"PROJECT_TOKEN": ""}), redirect_stderr(io.StringIO()):
            self.assertEqual(board_sync.main(["event"]), 1)

    def test_main_runs_event_then_sweep(self) -> None:
        self.gh.put("I7", "")
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "event.json"
            path.write_text(json.dumps(issue_event("opened")), encoding="utf-8")
            env = {
                "PROJECT_TOKEN": "t",
                "PROJECT_OWNER": "Desell",
                "PROJECT_TITLE": "Nullfront",
                "GITHUB_EVENT_NAME": "issues",
                "GITHUB_EVENT_PATH": str(path),
            }
            with (
                mock.patch.dict(os.environ, env),
                mock.patch.object(board_sync, "http_transport", return_value=self.gh),
                redirect_stdout(self.out),
            ):
                self.assertEqual(board_sync.main(["event"]), 0)
        self.assertEqual(self.gh.status("I1"), BACKLOG)
        self.assertEqual(self.gh.status("I7"), BACKLOG)


if __name__ == "__main__":
    unittest.main()
