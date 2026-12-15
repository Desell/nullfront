"""Tests for tools/ci/vendor_actions.py: snapshots are rewritten, hand-written
files in tools/ci/actions/ survive. Run: python3 -m unittest discover -s tools/ci/tests"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import check_repo  # noqa: E402
import vendor_actions as va  # noqa: E402

SHA = "a" * 40


def fake_get(url: str) -> str | None:
    return "name: cache\n" if url.endswith("/action.yml") else None


class WriteSnapshotsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.out = os.path.join(self.root, va.ACTIONS_DIR)
        os.makedirs(os.path.join(self.out, "actions", "old-action"))
        for rel in ("README.md", "actions/old-action/action.yml", "pins.json"):
            with open(os.path.join(self.out, rel), "w", encoding="utf-8") as fh:
                fh.write("old\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_rewrites_snapshots_and_keeps_readme(self):
        pins = {"actions/cache": check_repo.Pin(SHA, "v6.1.0", "a.yml:1")}
        self.assertEqual(va.write_snapshots(self.root, pins, fake_get), 0)
        self.assertTrue(os.path.exists(os.path.join(self.out, "README.md")))
        self.assertFalse(os.path.exists(os.path.join(self.out, "actions", "old-action")))
        with open(os.path.join(self.out, "actions", "cache", "action.yml"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "name: cache\n")
        with open(os.path.join(self.root, va.PINS_FILE), encoding="utf-8") as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["actions/cache"]["sha"], SHA)

    def test_missing_action_yml_fails(self):
        pins = {"actions/cache": check_repo.Pin(SHA, "", "a.yml:1")}
        self.assertEqual(va.write_snapshots(self.root, pins, lambda _url: None), 1)
        self.assertTrue(os.path.exists(os.path.join(self.out, "README.md")))


if __name__ == "__main__":
    unittest.main()
