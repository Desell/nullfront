"""Keeps the Nullfront project board in step with issues and pull requests.

Run by .github/workflows/board.yml on issue and pull request events. It
replaces the project's built-in workflows (docs/PROCESS.md §4.4), which can
only be switched on by hand in the project settings.

What it does (the rules live in plan_moves(), the tests in
tools/ci/tests/test_board_sync.py):

* issue opened ........................ add to the board, Status Backlog if empty
* issue reopened ...................... Backlog
* issue closed (any reason) ........... Done
* PR opened/reopened as a draft ....... add; PR and its open linked issues In progress
* PR opened or ready for review ....... add; PR and its open linked issues In review
* PR converted to draft ............... PR and its open linked issues In progress
* PR edited or pushed ................. same as opened, so a "Closes #N" added later counts
* PR merged ........................... PR and its linked issues Done
* PR closed without merging ........... PR Done; its open linked issues back to Backlog
* every run, and the manual "sweep" ... any board item with no Status gets one
                                        (Done if closed or merged, else Backlog), which
                                        covers items added to the board by hand

"Linked issues" are the ones the PR will close: "Closes #N" in the body, or
linked in the PR's Development sidebar. A closed issue is only ever moved to
Done, never out of it, except by being reopened.

Usage:
  board_sync.py event   reads GITHUB_EVENT_NAME and GITHUB_EVENT_PATH
  board_sync.py sweep   only gives every item without a Status one

Environment: PROJECT_TOKEN (classic PAT with the `project` scope, see
docs/REPO.md §3), PROJECT_OWNER (user login), PROJECT_TITLE (board title).
Standard library only, so the workflow needs no install step.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

API = "https://api.github.com/graphql"

BACKLOG = "Backlog"
IN_PROGRESS = "In progress"
IN_REVIEW = "In review"
DONE = "Done"
STATUSES = (BACKLOG, "Ready", IN_PROGRESS, IN_REVIEW, DONE)

# Targets of a move: the event's own issue/PR, or the issues a PR links.
SELF = "self"
LINKED = "linked"


@dataclass(frozen=True)
class Move:
    """One change to the board that an event asks for."""

    target: str  # SELF or LINKED
    status: str
    only_if_empty: bool = False  # keep a Status someone already set
    open_only: bool = False  # skip closed issues (LINKED only)


def plan_moves(event_name: str, payload: dict[str, Any]) -> list[Move]:
    """Returns the board moves an event asks for; [] for events we ignore."""
    action = payload.get("action", "")
    if event_name == "issues":
        if action == "opened":
            return [Move(SELF, BACKLOG, only_if_empty=True)]
        if action == "reopened":
            return [Move(SELF, BACKLOG)]
        if action == "closed":
            return [Move(SELF, DONE)]
        return []
    if event_name not in ("pull_request", "pull_request_target"):
        return []
    pr = payload.get("pull_request") or {}
    if action == "closed":
        if pr.get("merged"):
            return [Move(SELF, DONE), Move(LINKED, DONE)]
        return [Move(SELF, DONE), Move(LINKED, BACKLOG, open_only=True)]
    if pr.get("state") != "open":
        return []  # e.g. the body of a closed PR edited later
    if action in ("opened", "reopened", "ready_for_review", "converted_to_draft"):
        status = IN_PROGRESS if pr.get("draft") else IN_REVIEW
        return [Move(SELF, status), Move(LINKED, status, open_only=True)]
    if action in ("edited", "synchronize"):
        # Re-asserts the same columns; only the linked issues can be new.
        status = IN_PROGRESS if pr.get("draft") else IN_REVIEW
        return [Move(SELF, status, only_if_empty=True), Move(LINKED, status, open_only=True)]
    return []


def subject_id(event_name: str, payload: dict[str, Any]) -> str:
    """The GraphQL node id of the event's issue or PR ("" if none)."""
    key = "issue" if event_name == "issues" else "pull_request"
    return str((payload.get(key) or {}).get("node_id", ""))


class BoardError(Exception):
    """A GraphQL call failed or the board is not set up as expected."""


Transport = Callable[[str, dict[str, Any]], dict[str, Any]]


def http_transport(token: str) -> Transport:
    """Sends GraphQL queries to GitHub with the given token."""

    def send(query: str, variables: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps({"query": query, "variables": variables}).encode()
        request = urllib.request.Request(
            API,
            data=body,
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "nullfront-board-sync",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.load(response)
        except urllib.error.HTTPError as error:
            raise BoardError(f"GitHub API HTTP {error.code}: {error.read()[:300]!r}") from error
        if result.get("errors"):
            raise BoardError(f"GitHub API error: {json.dumps(result['errors'])[:500]}")
        return result["data"]

    return send


class Board:
    """The project board: its ids, and the few calls this script needs."""

    def __init__(self, send: Transport, owner: str, title: str) -> None:
        self.send = send
        data = send(
            """query($owner: String!, $title: String!) {
              user(login: $owner) { projectsV2(first: 20, query: $title) { nodes {
                id title
                field(name: "Status") { ... on ProjectV2SingleSelectField {
                  id options { id name } } } } } } }""",
            {"owner": owner, "title": title},
        )
        projects = [p for p in (data.get("user") or {}).get("projectsV2", {}).get("nodes", []) if p]
        matches = [p for p in projects if p["title"] == title]
        if not matches:
            raise BoardError(
                f"no project titled {title!r} for {owner}; create it with "
                "tools/github/setup_project.sh, or the token lacks the 'project' scope"
            )
        project = matches[0]
        field = project.get("field") or {}
        if not field.get("id"):
            raise BoardError(f"project {title!r} has no single-select Status field")
        self.project_id: str = project["id"]
        self.field_id: str = field["id"]
        self.options: dict[str, str] = {o["name"]: o["id"] for o in field["options"]}
        missing = [s for s in STATUSES if s not in self.options]
        if missing:
            raise BoardError(f"Status field lacks options {missing} (docs/PROCESS.md §4.4)")

    def add(self, content_id: str) -> str:
        """Adds an issue or PR (a no-op if it is there) and returns its item id."""
        data = self.send(
            """mutation($p: ID!, $c: ID!) {
              addProjectV2ItemById(input: {projectId: $p, contentId: $c}) { item { id } } }""",
            {"p": self.project_id, "c": content_id},
        )
        return data["addProjectV2ItemById"]["item"]["id"]

    def status_of(self, item_id: str) -> str:
        """The item's Status name, or "" when it has none."""
        data = self.send(
            """query($i: ID!) { node(id: $i) { ... on ProjectV2Item {
              fieldValueByName(name: "Status") {
                ... on ProjectV2ItemFieldSingleSelectValue { name } } } } }""",
            {"i": item_id},
        )
        value = (data.get("node") or {}).get("fieldValueByName") or {}
        return value.get("name") or ""

    def set_status(self, item_id: str, status: str) -> None:
        self.send(
            """mutation($p: ID!, $i: ID!, $f: ID!, $o: String!) {
              updateProjectV2ItemFieldValue(input: {projectId: $p, itemId: $i, fieldId: $f,
                value: {singleSelectOptionId: $o}}) { projectV2Item { id } } }""",
            {"p": self.project_id, "i": item_id, "f": self.field_id, "o": self.options[status]},
        )

    def linked_issues(self, pr_id: str) -> list[dict[str, Any]]:
        """Issues the PR will close: [{id, number, state}]."""
        data = self.send(
            """query($pr: ID!) { node(id: $pr) { ... on PullRequest {
              closingIssuesReferences(first: 50) { nodes { id number state } } } } }""",
            {"pr": pr_id},
        )
        refs = (data.get("node") or {}).get("closingIssuesReferences") or {}
        return [n for n in refs.get("nodes", []) if n]

    def items_without_status(self) -> list[tuple[str, str]]:
        """Every (item id, content state) on the board whose Status is empty.

        State is OPEN, CLOSED or MERGED; draft notes count as OPEN.
        """
        found: list[tuple[str, str]] = []
        cursor: str | None = None
        while True:
            data = self.send(
                """query($p: ID!, $after: String) { node(id: $p) { ... on ProjectV2 {
                  items(first: 100, after: $after) {
                    pageInfo { hasNextPage endCursor }
                    nodes { id
                      fieldValueByName(name: "Status") {
                        ... on ProjectV2ItemFieldSingleSelectValue { name } }
                      content { ... on Issue { state } ... on PullRequest { state } } } } } } }""",
                {"p": self.project_id, "after": cursor},
            )
            items = data["node"]["items"]
            for node in items["nodes"]:
                if not node or (node.get("fieldValueByName") or {}).get("name"):
                    continue
                state = (node.get("content") or {}).get("state") or "OPEN"
                found.append((node["id"], state))
            if not items["pageInfo"]["hasNextPage"]:
                return found
            cursor = items["pageInfo"]["endCursor"]


def move(board: Board, item_id: str, status: str, only_if_empty: bool, label: str) -> None:
    current = board.status_of(item_id)
    if current == status or (only_if_empty and current):
        print(f"keep  {label}: {current}")
        return
    board.set_status(item_id, status)
    print(f"move  {label}: {current or '(none)'} -> {status}")


def apply_event(board: Board, event_name: str, payload: dict[str, Any]) -> None:
    moves = plan_moves(event_name, payload)
    content_id = subject_id(event_name, payload)
    if not moves or not content_id:
        print(f"skip  {event_name}/{payload.get('action', '')}: nothing to do")
        return
    number = (payload.get("issue") or payload.get("pull_request") or {}).get("number", "?")
    item_id = board.add(content_id)
    linked = board.linked_issues(content_id) if any(m.target == LINKED for m in moves) else []
    for m in moves:
        if m.target == SELF:
            move(board, item_id, m.status, m.only_if_empty, f"#{number}")
            continue
        for issue in linked:
            if m.open_only and issue["state"] != "OPEN":
                continue
            issue_item = board.add(issue["id"])
            move(board, issue_item, m.status, m.only_if_empty, f"#{issue['number']} (linked)")


def sweep(board: Board) -> None:
    for item_id, state in board.items_without_status():
        status = BACKLOG if state == "OPEN" else DONE
        board.set_status(item_id, status)
        print(f"sweep {item_id}: (none) -> {status}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("mode", choices=["event", "sweep"])
    args = parser.parse_args(argv)
    env = os.environ
    token = env.get("PROJECT_TOKEN", "")
    if not token:
        print(
            "::error::PROJECT_TOKEN is not set. Add it as described in docs/REPO.md §3 "
            "(environment 'project-board').",
            file=sys.stderr,
        )
        return 1
    try:
        board = Board(http_transport(token), env["PROJECT_OWNER"], env["PROJECT_TITLE"])
        if args.mode == "event":
            with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
                payload = json.load(f)
            apply_event(board, env["GITHUB_EVENT_NAME"], payload)
        sweep(board)
    except (BoardError, KeyError, OSError) as error:
        print(f"::error::board sync failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
