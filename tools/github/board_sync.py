"""Keeps the Nullfront project board in step with issues and pull requests.

Run by .github/workflows/board.yml. It works alongside the project's
built-in workflows (docs/PROCESS.md §4.4) and adds what they can't do: the
In progress / In review split for PRs and the issues they close.

Rules (in plan_issue() and plan_pr(); tests in
tools/ci/tests/test_board_sync.py):

* issue opened ........................ add to the board, Status Backlog if empty
* issue reopened ...................... Backlog
* issue closed (any reason) ........... Done
* open draft PR ....................... PR and its open linked issues In progress
* open ready PR ....................... PR and its open linked issues In review
* merged PR ........................... PR and its linked issues Done
* PR closed without merging ........... PR Done; its open linked issues back to
                                        Backlog unless another open PR closes them
* every run, and the manual "sweep" ... any board item with no Status gets one
                                        (Done if closed or merged, else Backlog),
                                        which covers items added by hand

A PR's columns come from its state when the script runs, not from which event
fired, so runs that arrive late or get skipped can't leave a card behind.
"Linked issues" are the ones the PR will close: "Closes #N" in the body, or
linked in the PR's Development sidebar. A closed issue only ever moves to
Done, never out of it, except by being reopened.

Usage:
  board_sync.py issue    issue event: GITHUB_EVENT_PATH holds the payload
  board_sync.py pr       workflow_run event of the "Board trigger" workflow,
                         whose run name ends with the PR number ("... PR #12")
  board_sync.py sweep    only give every item without a Status one

Environment: PROJECT_TOKEN (classic PAT with the `project` scope, see
docs/REPO.md §3), PROJECT_OWNER (user login), PROJECT_TITLE (board title),
GITHUB_REPOSITORY (owner/name). Standard library only, so the workflow needs
no install step.
"""

from __future__ import annotations

import argparse
import json
import os
import re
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

# Targets of a move: the issue/PR itself, or the issues a PR links.
SELF = "self"
LINKED = "linked"

PR_NUMBER = re.compile(r"PR #(\d+)\s*$")


@dataclass(frozen=True)
class Move:
    """One change to the board."""

    target: str  # SELF or LINKED
    status: str
    only_if_empty: bool = False  # keep a Status someone already set
    open_only: bool = False  # skip closed issues (LINKED only)
    unless_other_open_pr: bool = False  # skip issues another open PR closes (LINKED only)


def plan_issue(action: str) -> list[Move]:
    """The board moves for an `issues` event action; [] for ones we ignore."""
    if action == "opened":
        return [Move(SELF, BACKLOG, only_if_empty=True)]
    if action == "reopened":
        return [Move(SELF, BACKLOG)]
    if action == "closed":
        return [Move(SELF, DONE)]
    return []


def plan_pr(state: str, draft: bool) -> list[Move]:
    """The board moves for a PR in GraphQL state OPEN, CLOSED or MERGED."""
    if state == "MERGED":
        return [Move(SELF, DONE), Move(LINKED, DONE)]
    if state == "CLOSED":
        return [
            Move(SELF, DONE),
            Move(LINKED, BACKLOG, open_only=True, unless_other_open_pr=True),
        ]
    status = IN_PROGRESS if draft else IN_REVIEW
    return [Move(SELF, status), Move(LINKED, status, open_only=True)]


def pr_number_from_run(payload: dict[str, Any]) -> int:
    """The PR number from a workflow_run event's run name; 0 if absent."""
    title = str((payload.get("workflow_run") or {}).get("display_title", ""))
    match = PR_NUMBER.search(title)
    return int(match.group(1)) if match else 0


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

    def pull_request(self, repo: str, number: int) -> dict[str, Any]:
        """The PR now: {id, state, isDraft, linked: [{id, number, state, openPrs}]}."""
        owner, name = repo.split("/", 1)
        data = self.send(
            """query($o: String!, $n: String!, $pr: Int!) {
              repository(owner: $o, name: $n) { pullRequest(number: $pr) {
                id state isDraft
                closingIssuesReferences(first: 50) { nodes { id number state
                  closedByPullRequestsReferences(first: 20, includeClosedPrs: false) {
                    nodes { number state } } } } } } }""",
            {"o": owner, "n": name, "pr": number},
        )
        pr = (data.get("repository") or {}).get("pullRequest")
        if not pr:
            raise BoardError(f"{repo} has no pull request #{number}")
        linked = []
        for issue in (pr.get("closingIssuesReferences") or {}).get("nodes", []):
            if not issue:
                continue
            prs = (issue.get("closedByPullRequestsReferences") or {}).get("nodes", [])
            linked.append(
                {
                    "id": issue["id"],
                    "number": issue["number"],
                    "state": issue["state"],
                    "openPrs": [p["number"] for p in prs if p and p["state"] == "OPEN"],
                }
            )
        return {
            "id": pr["id"],
            "state": pr["state"],
            "isDraft": bool(pr["isDraft"]),
            "linked": linked,
        }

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


def apply_issue_event(board: Board, payload: dict[str, Any]) -> None:
    issue = payload.get("issue") or {}
    moves = plan_issue(str(payload.get("action", "")))
    if not moves or not issue.get("node_id"):
        print(f"skip  issues/{payload.get('action', '')}: nothing to do")
        return
    item_id = board.add(issue["node_id"])
    for m in moves:
        move(board, item_id, m.status, m.only_if_empty, f"#{issue.get('number', '?')}")


def apply_pr(board: Board, repo: str, number: int) -> None:
    pr = board.pull_request(repo, number)
    item_id = board.add(pr["id"])
    for m in plan_pr(pr["state"], pr["isDraft"]):
        if m.target == SELF:
            move(board, item_id, m.status, m.only_if_empty, f"PR #{number}")
            continue
        for issue in pr["linked"]:
            label = f"#{issue['number']} (closed by PR #{number})"
            if m.open_only and issue["state"] != "OPEN":
                continue
            others = [n for n in issue["openPrs"] if n != number]
            if m.unless_other_open_pr and others:
                print(f"keep  {label}: still closed by open PR #{others[0]}")
                continue
            move(board, board.add(issue["id"]), m.status, m.only_if_empty, label)


def sweep(board: Board) -> None:
    for item_id, state in board.items_without_status():
        if board.status_of(item_id):  # set meanwhile by another run
            continue
        status = BACKLOG if state == "OPEN" else DONE
        board.set_status(item_id, status)
        print(f"sweep {item_id}: (none) -> {status}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("mode", choices=["issue", "pr", "sweep"])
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
        if args.mode != "sweep":
            with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
                payload = json.load(f)
            if args.mode == "issue":
                apply_issue_event(board, payload)
            else:
                number = pr_number_from_run(payload)
                if not number:
                    raise BoardError("no 'PR #<n>' at the end of the triggering run's name")
                apply_pr(board, env["GITHUB_REPOSITORY"], number)
        sweep(board)
    except (BoardError, KeyError, OSError) as error:
        print(f"::error::board sync failed: {error!r}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
