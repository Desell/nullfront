#!/usr/bin/env python3
"""Snapshots the action.yml of every third-party action the workflows use.

Agent sessions can't read GitHub repos outside this one, so they used to
guess what an action does from memory (town hall 2026-12, A14). This copies
each action's metadata file (inputs, defaults, outputs, how it runs) at the
exact SHA a workflow pins it to, into tools/ci/actions/<owner>/<repo>/, and
records the pins in tools/ci/actions/pins.json. tools/ci/check_repo.py fails
when a workflow pins an action at a SHA that has no snapshot here, so a
Dependabot bump needs this script run on its branch (docs/REPO.md §3).

Usage (needs network access to raw.githubusercontent.com):
  python3 tools/ci/vendor_actions.py          refresh every snapshot
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_repo  # noqa: E402

ACTIONS_DIR = "tools/ci/actions"
PINS_FILE = f"{ACTIONS_DIR}/pins.json"
METADATA_NAMES = ("action.yml", "action.yaml")
RAW_URL = "https://raw.githubusercontent.com/{repo}/{sha}/{path}"


def fetch(url: str) -> str | None:
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            # LF like every text file here (.gitattributes); some upstreams use CRLF.
            return resp.read().decode("utf-8").replace("\r\n", "\n")
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None
        raise


def main() -> int:
    repo = check_repo.load_repo()
    pins = check_repo.workflow_pins(repo)
    if not pins:
        print("vendor_actions: no pinned actions found in .github/workflows/", file=sys.stderr)
        return 2
    root = check_repo.ROOT
    out_dir = os.path.join(root, ACTIONS_DIR)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    manifest: dict[str, dict[str, str]] = {}
    for action, pin in sorted(pins.items()):
        owner_repo = "/".join(action.split("/")[:2])
        sub = action[len(owner_repo) :].strip("/")
        for name in METADATA_NAMES:
            path = f"{sub}/{name}" if sub else name
            text = fetch(RAW_URL.format(repo=owner_repo, sha=pin.sha, path=path))
            if text is not None:
                break
        else:
            print(f"vendor_actions: {action}@{pin.sha} has no action.yml", file=sys.stderr)
            return 1
        rel = f"{ACTIONS_DIR}/{action}/{name}"
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        with open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        manifest[action] = {"sha": pin.sha, "version": pin.version, "file": rel}
        print(f"ok    {action} {pin.version} -> {rel}")
    with open(os.path.join(root, PINS_FILE), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
