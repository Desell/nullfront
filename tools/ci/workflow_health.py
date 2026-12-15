#!/usr/bin/env python3
"""Fails when a workflow the rules rely on didn't start or didn't run.

Town hall 2026-12, A3 (issue #54): "PR labels" ended in startup_failure on
every run for hours, and review routing by label silently checked nothing.
A workflow that never starts shows no red check on the PR, so this looks at
the Actions runs themselves and reports:

  1. any run that ended in startup_failure (the workflow file was rejected:
     a blocked trigger, invalid YAML, a missing reusable workflow, ...);
  2. an open PR whose head commit is missing a run of a workflow in
     `per_pr_head` (tools/ci/required_workflows.json);
  3. a completed run of a workflow in `after_run` that no run of the
     workflows it should trigger followed (a broken workflow_run chain, e.g.
     after the trigger workflow was renamed).

Runs from the nightly workflow (docs/REPO.md §3). The merger can also run it
for one PR before merging:

  GH_TOKEN=$(gh auth token) python3 tools/ci/workflow_health.py --pr 90

Options: --repo owner/name (default $GITHUB_REPOSITORY), --hours N (how far
back to look, default 24), --pr N (only that PR's head, and runs for it).
Exit code 1 and one line per problem; 2 when the API can't be read.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta

CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "required_workflows.json")
API = "https://api.github.com"
# A pushed head gets its runs within seconds; after this, a missing one is a fault.
SETTLE = timedelta(minutes=20)
# How long after a trigger run completes its workflow_run followers may start.
CHAIN_EARLY = timedelta(minutes=2)
CHAIN_LATE = timedelta(minutes=15)

Run = dict  # a workflow run as the REST API returns it


def when(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def workflow_file(run: Run) -> str:
    """'.github/workflows/ci.yml' (or 'ci.yml@main' in newer payloads) -> 'ci.yml'."""
    return str(run.get("path", "")).split("@", 1)[0].rsplit("/", 1)[-1]


def describe(run: Run) -> str:
    return f"{workflow_file(run)} run {run.get('id')} ({run.get('event')}, {run.get('created_at')})"


def startup_failures(runs: list[Run], since: datetime) -> list[str]:
    return [
        f"{describe(r)} ended in startup_failure: the workflow never started. "
        f"{r.get('html_url', '')}"
        for r in runs
        if r.get("conclusion") == "startup_failure" and when(r["created_at"]) >= since
    ]


def missing_for_head(
    pr: int,
    sha: str,
    head_runs: list[Run],
    required: list[str],
    committed: datetime,
    now: datetime,
    conflicted: bool = False,
) -> list[str]:
    """Problems for one PR head. With no run at all, a head younger than SETTLE
    may just not have started yet, and GitHub starts no pull_request run while
    the PR has a merge conflict (the conflict is the visible problem then);
    once any required run exists, the push event has fired, so every other
    required workflow must have run too."""
    have = {workflow_file(r) for r in head_runs}
    missing = [w for w in required if w not in have]
    none_yet = not have & set(required)
    if not missing or (none_yet and (conflicted or now - committed < SETTLE)):
        return []
    return [f"PR #{pr} head {sha[:7]}: no run of {w} (required for every PR head)" for w in missing]


def broken_chains(
    runs: list[Run], after_run: dict[str, list[str]], since: datetime, now: datetime
) -> list[str]:
    """Each completed trigger run must be followed by one run of each follower.
    Matched one to one, oldest first, within [completed - 2 min, + 15 min]."""
    problems = []
    for trigger, followers in sorted(after_run.items()):
        done = sorted(
            (
                r
                for r in runs
                if workflow_file(r) == trigger
                and r.get("status") == "completed"
                and r.get("conclusion") != "startup_failure"
                and when(r["created_at"]) >= since
                and now - when(r["updated_at"]) >= CHAIN_LATE
            ),
            key=lambda r: when(r["updated_at"]),
        )
        for follower in followers:
            pool = sorted(
                (
                    when(r["created_at"])
                    for r in runs
                    if workflow_file(r) == follower and r.get("event") == "workflow_run"
                ),
            )
            used = [False] * len(pool)
            for t in done:
                end = when(t["updated_at"])
                for i, created in enumerate(pool):
                    if not used[i] and end - CHAIN_EARLY <= created <= end + CHAIN_LATE:
                        used[i] = True
                        break
                else:
                    problems.append(
                        f"{describe(t)} ({t.get('display_title', '')}) was not followed by a "
                        f"run of {follower}: is its `on: workflow_run` still listening?"
                    )
    return problems


class Api:
    def __init__(self, repo: str, token: str) -> None:
        self.repo = repo
        self.token = token
        self.total = 0

    def get(self, path: str) -> dict | list:
        req = urllib.request.Request(f"{API}/repos/{self.repo}/{path}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)

    def pages(self, path: str, key: str | None = None) -> list:
        """Every item, page by page (per_page=100), never trusting one page.
        With a key, also sets self.total to the response's total_count."""
        items: list = []
        sep = "&" if "?" in path else "?"
        for page in range(1, 101):
            data = self.get(f"{path}{sep}per_page=100&page={page}")
            batch = data[key] if key else data
            if key:
                self.total = int(data.get("total_count", 0))
            items += batch
            if len(batch) < 100:
                return items
        return items


def truncated(listed: int, total: int) -> list[str]:
    """GitHub returns at most 1,000 runs for a filtered query, newest first, so
    the oldest part of the window can be dropped without an error."""
    if total <= listed:
        return []
    return [
        f"the runs list returned {listed} of {total} runs (GitHub's cap for a filtered "
        "query), so the oldest were not checked: run with a smaller --hours"
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--pr", type=int)
    args = parser.parse_args()
    if not args.repo:
        print("workflow_health: give --repo owner/name or set GITHUB_REPOSITORY", file=sys.stderr)
        return 2
    with open(CONFIG, encoding="utf-8") as fh:
        config = json.load(fh)
    now = datetime.now(UTC)
    since = max(now - timedelta(hours=args.hours), when(config["ignore_runs_before"]))
    api = Api(args.repo, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN", ""))
    problems: list[str] = []
    checked: list[str] = []
    try:
        if args.pr:
            prs = [api.get(f"pulls/{args.pr}")]
        else:
            prs = api.pages("pulls?state=open")
            stamp = since.strftime("%Y-%m-%dT%H:%M:%SZ")
            runs = api.pages(f"actions/runs?created=%3E%3D{stamp}", "workflow_runs")
            problems += startup_failures(runs, since)
            problems += broken_chains(runs, config["after_run"], since, now)
            checked.append(f"{len(runs)} runs since {stamp}")
            problems += truncated(len(runs), api.total)
        for pr in prs:
            sha = pr["head"]["sha"]
            head_runs = api.pages(f"actions/runs?head_sha={sha}", "workflow_runs")
            commit = api.get(f"commits/{sha}")
            committed = when(commit["commit"]["committer"]["date"])
            if args.pr:
                problems += startup_failures(head_runs, since)
            # Only the single-PR endpoint says whether the PR has a conflict.
            conflicted = False
            if not {workflow_file(r) for r in head_runs} & set(config["per_pr_head"]):
                full = pr if "mergeable" in pr else api.get(f"pulls/{pr['number']}")
                # None: GitHub is still working it out; skip, try next night.
                conflicted = full.get("mergeable") is not True
            problems += missing_for_head(
                pr["number"], sha, head_runs, config["per_pr_head"], committed, now, conflicted
            )
        checked.append(f"{len(prs)} open PR head(s)")
    except (urllib.error.URLError, KeyError, ValueError) as err:
        print(f"workflow_health: can't read the GitHub API: {err}", file=sys.stderr)
        return 2
    lines = [f"FAIL  {p}" for p in problems]
    lines.append(f"Workflow health: {', '.join(checked)}; {len(problems)} problem(s).")
    print("\n".join(lines))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("### Workflow health\n\n" + "\n".join(f"* {line}" for line in lines) + "\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
