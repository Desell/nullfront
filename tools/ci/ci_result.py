#!/usr/bin/env python3
"""Decides the "CI result" check from the results of the jobs it needs.

The only check branch protection requires (docs/REPO.md §2). It passes when
every job passed or was skipped on purpose, and fails when one failed or was
cancelled, or when a job the path filter (the `changes` job's outputs) asked
for did not succeed.

One exception (issue #58): a pull request run cancelled because a newer push
superseded it passes with a notice instead of failing, so the old head shows
no red check that wakes its developer. The newest head gets its own run and
its own result; branch protection only looks at that one. A job that failed
before the cancel still fails the old head.

Env (set by ci.yml's `result` job):
  NEEDS        toJSON(needs): {"job": {"result": "...", "outputs": {...}}}
  RUN_HEAD     the head commit this run tested (PRs only)
  LATEST_HEAD  the PR's head commit now, read from the API (PRs only; empty
               when not a PR, not asked or the API call failed)
"""

from __future__ import annotations

import json
import os
import sys

# The job whose outputs say which other jobs were wanted ("<job>": "true").
CHANGES_JOB = "changes"


def decide(needs: dict, run_head: str = "", latest_head: str = "") -> tuple[bool, list[str]]:
    """Returns (passed, messages). Messages starting with "::" are annotations."""
    results = {job: str(info.get("result", "")) for job, info in needs.items()}
    messages = [f"Job results: {json.dumps(results, sort_keys=True)}"]
    if not results:
        return False, messages + ["::error::No job results: the CI result job needs no jobs."]
    failed = sorted(job for job, r in results.items() if r == "failure")
    cancelled = sorted(job for job, r in results.items() if r == "cancelled")
    if failed:
        return False, messages + [f"::error::CI job(s) failed: {', '.join(failed)}."]
    if cancelled:
        if run_head and latest_head and run_head != latest_head:
            return True, messages + [
                f"::notice::Superseded: a newer push ({latest_head[:7]}) cancelled this run for "
                f"{run_head[:7]}. Only the newest head's CI result counts (docs/REPO.md §3)."
            ]
        return False, messages + [f"::error::CI job(s) cancelled: {', '.join(cancelled)}."]
    wanted = needs.get(CHANGES_JOB, {}).get("outputs") or {}
    for job, want in sorted(wanted.items()):
        if want == "true" and job in results and results[job] != "success":
            return False, messages + [
                f"::error::The {job} job was needed but its result is '{results[job]}'."
            ]
    unknown = sorted(job for job, r in results.items() if r not in ("success", "skipped"))
    if unknown:
        return False, messages + [f"::error::Unexpected job result(s): {', '.join(unknown)}."]
    return True, messages


def main() -> int:
    try:
        needs = json.loads(os.environ.get("NEEDS", ""))
    except json.JSONDecodeError as err:
        print(f"::error::NEEDS is not valid JSON ({err}).")
        return 1
    if not isinstance(needs, dict):
        print("::error::NEEDS is not a JSON object.")
        return 1
    passed, messages = decide(
        needs, os.environ.get("RUN_HEAD", ""), os.environ.get("LATEST_HEAD", "")
    )
    print("\n".join(messages))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
