"""Tests for tools/ci/check_repo.py: each rule passes clean input and fails a
broken example. Run: python3 -m unittest discover -s tools/ci/tests"""

from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import check_repo  # noqa: E402

ARCH = {
    "modules": {
        "art": {"layer": "foundation", "may_use": []},
        "interaction": {"layer": "framework", "may_use": ["art"]},
        "ship": {"layer": "domain", "may_use": ["art", "interaction"]},
        "boot": {"layer": "composition", "may_use": ["*"]},
    },
    "forbidden_from_game_code": ["res://tests/", "res://tools/", "res://addons/gut/"],
}


def repo(files: dict[str, str], eol: dict | None = None) -> check_repo.Repo:
    return check_repo.Repo(files=list(files), read=lambda p: files[p], eol_info=eol or {})


def script(path: str, body: str = "extends Node\n") -> dict[str, str]:
    return {path: body, path + ".uid": "uid://x\n"}


class NamesTest(unittest.TestCase):
    def test_clean(self):
        files = script("systems/ship/power_grid.gd", "class_name PowerGrid\nextends Node\n")
        files |= script("tests/unit/test_grid.gd", "extends GutTest\n")
        files |= script("tests/unit/fake_player.gd", "extends Node3D\n")
        self.assertEqual(check_repo.check_names(repo(files)), [])

    def test_bad_file_and_folder_names(self):
        files = script("systems/Ship/PowerGrid.gd")
        problems = check_repo.check_names(repo(files))
        self.assertTrue(any("file name must be snake_case" in p for p in problems))
        self.assertTrue(any("systems/Ship/: folder" in p for p in problems))

    def test_class_name_must_match_file(self):
        files = script("systems/ship/power_grid.gd", "class_name Grid\nextends Node\n")
        self.assertIn("must match the file name", check_repo.check_names(repo(files))[0])

    def test_test_scripts_are_named_test(self):
        files = script("tests/unit/grid_checks.gd", "extends GutTest\n")
        self.assertIn("test_*.gd", check_repo.check_names(repo(files))[0])

    def test_scene_node_names(self):
        ok = '[node name="Ship" type="Node3D"]\n[node name="Breaker_lights_galley" parent="."]\n'
        bad = '[node name="string_lights" type="Node3D"]\n'
        self.assertEqual(check_repo.check_names(repo({"scenes/ship/a.tscn": ok})), [])
        self.assertEqual(len(check_repo.check_names(repo({"scenes/ship/b.tscn": bad}))), 1)

    def test_vendored_is_skipped(self):
        self.assertEqual(check_repo.check_names(repo({"addons/gut/GutScene.gd": ""})), [])


class PlacementTest(unittest.TestCase):
    def test_clean(self):
        files = {
            "assets/models/props/prop_valve.glb": "",
            "art/blender/props/prop_kit.blend": "",
            "scenes/props/valve.tscn": "",
            "tools/ci/check_repo.py": "",
        }
        self.assertEqual(check_repo.check_placement(repo(files)), [])

    def test_wrong_folder(self):
        problems = check_repo.check_placement(repo({"data/ship/valve.gd": ""}))
        self.assertIn("belong under", problems[0])

    def test_systems_holds_only_scripts(self):
        files = {"systems/ship/layout.tres": "", "systems/ship/x.json": "", "systems/ship/a.gd": ""}
        self.assertEqual(len(check_repo.check_placement(repo(files))), 2)

    def test_model_prefix_and_category(self):
        files = {
            "assets/models/props/valve.glb": "",
            "assets/models/vehicles/rover.glb": "",
            "assets/models/valve.glb": "",
        }
        problems = check_repo.check_placement(repo(files))
        self.assertEqual(len(problems), 3, problems)


class SidecarTest(unittest.TestCase):
    def test_missing_uid_and_import(self):
        files = {"systems/ship/a.gd": "", "assets/models/props/prop_a.glb": ""}
        problems = check_repo.check_sidecars(repo(files))
        self.assertEqual(len(problems), 2, problems)

    def test_orphans(self):
        files = {"systems/ship/gone.gd.uid": "", "assets/x.png.import": ""}
        self.assertEqual(len(check_repo.check_sidecars(repo(files))), 2)

    def test_gdignore_folders_are_skipped(self):
        files = {"docs/.gdignore": "", "docs/art/01-bridge.png": ""}
        self.assertEqual(check_repo.check_sidecars(repo(files)), [])


class GitAttributesTest(unittest.TestCase):
    def test_rules(self):
        eol = {
            "a.gd": ("i/lf", "attr/text eol=lf"),
            "b.png": ("i/-text", "attr/-text"),
            "c.weird": ("i/lf", "attr/text=auto eol=lf"),
            "d.gd": ("i/crlf", "attr/text eol=lf"),
            "e.gd": ("i/-text", "attr/text eol=lf"),
        }
        problems = check_repo.check_git_attributes(repo({}, eol))
        self.assertEqual([p.split(":")[0] for p in problems], ["c.weird", "d.gd", "e.gd"])


class TextHygieneTest(unittest.TestCase):
    def test_rules(self):
        files = {
            "systems/a.gd": "extends Node\n",
            "systems/b.gd": "extends Node",
            "systems/c.gd": "func f() -> void:\n    pass\n",
            "tools/d.py": "x = 1  \n",
            "tools/e.py": "if x:\n\ty = 1\n",
            "docs/f.md": "line break  \n",
            "assets/g.tres": "no newline is fine for Godot files",
        }
        problems = check_repo.check_text_hygiene(repo(files))
        self.assertEqual(
            [p.split(":")[0] for p in problems],
            ["systems/b.gd", "systems/c.gd", "tools/d.py", "tools/e.py"],
        )


class LinterConfigTest(unittest.TestCase):
    def test_tests_config_may_only_differ_in_public_methods(self):
        root = "# root\nmax-line-length: 100\nmax-public-methods: 20\n"
        same = "# tests\nmax-line-length: 100\nmax-public-methods: 200\n"
        drift = "# tests\nmax-line-length: 120\nmax-public-methods: 200\n"
        ok = {"gdlintrc": root, "tests/gdlintrc": same}
        bad = {"gdlintrc": root, "tests/gdlintrc": drift}
        self.assertEqual(check_repo.check_linter_configs(repo(ok)), [])
        self.assertEqual(len(check_repo.check_linter_configs(repo(bad))), 1)
        self.assertEqual(len(check_repo.check_linter_configs(repo({"gdlintrc": root}))), 1)


class ArchitectureTest(unittest.TestCase):
    def files(self, ship_body: str) -> dict[str, str]:
        files = script("systems/art/palette.gd", "class_name Palette\nextends RefCounted\n")
        files |= script("systems/interaction/lever.gd", "class_name Lever\nextends Node\n")
        files |= script("systems/boot/main.gd", "extends Node\nvar s: Ship\nvar l: Lever\n")
        files |= script("systems/ship/ship.gd", "class_name Ship\nextends Node\n" + ship_body)
        return files

    def test_allowed(self):
        files = self.files("var p := Palette\nvar l: Lever\n# Main in a comment is fine\n")
        self.assertEqual(check_repo.check_architecture(repo(files), ARCH), [])

    def test_lower_layer_may_not_use_higher(self):
        files = self.files("")
        files["systems/interaction/lever.gd"] += "var ship: Ship\n"
        problems = check_repo.check_architecture(repo(files), ARCH)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("'interaction' may not use 'ship'", problems[0])

    def test_res_paths_count_as_use(self):
        files = self.files("")
        files["systems/art/palette.gd"] += 'const X := preload("res://systems/ship/ship.gd")\n'
        self.assertEqual(len(check_repo.check_architecture(repo(files), ARCH)), 1)

    def test_unknown_module(self):
        files = self.files("") | script("systems/combat/gun.gd")
        problems = check_repo.check_architecture(repo(files), ARCH)
        self.assertIn("not in tools/ci/architecture.json", problems[0])

    def test_game_code_must_not_use_tools_or_tests(self):
        files = self.files('const B := preload("res://tools/godot/perf/budget_checker.gd")\n')
        files["scenes/main.tscn"] = '[ext_resource path="res://tests/unit/fake_player.gd"]\n'
        problems = check_repo.check_architecture(repo(files), ARCH)
        self.assertEqual(len(problems), 2, problems)

    def test_nothing_may_depend_on_composition(self):
        arch = {**ARCH, "modules": {**ARCH["modules"]}}
        arch["modules"]["ship"] = {"layer": "domain", "may_use": ["boot"]}
        problems = check_repo.check_architecture(repo(self.files("")), arch)
        self.assertTrue(any("composition" in p for p in problems))

    def test_real_architecture_file_is_consistent(self):
        arch = check_repo.load_architecture()
        problems = check_repo.check_architecture(repo({}), arch)
        self.assertEqual(problems, [])


class CodePatternTest(unittest.TestCase):
    def check(self, body: str) -> list[str]:
        return check_repo.check_code_patterns(repo({"systems/ship/a.gd": body}))

    def test_clean(self):
        body = (
            "func f() -> void:\n"
            "\tif not multiplayer.is_server():\n"
            '\t\tpush_error("server only")\n'
            "\t\treturn\n"
            '\tvar t := "[%s] Use" % key\n'
            '\t## "[E] Flip" in a doc comment is fine\n'
            "\tvar n := get_parent()\n"
            "\tfor i: int in 3:\n"
            "\t\tpass\n"
        )
        self.assertEqual(self.check(body), [])

    def test_untyped_for_loop(self):
        self.assertEqual(len(self.check("\tfor node in get_children():\n")), 1)
        self.assertEqual(len(self.check("for i in 3:\n")), 1)
        self.assertEqual(self.check("\tfor node: Node in get_children():\n"), [])
        self.assertEqual(self.check('\tvar s := "for x in y"\n'), [])
        # A commented-out loop doesn't match: the pattern needs `for` first.
        self.assertEqual(self.check("\t# for x in old_list:\n"), [])
        self.assertEqual(self.check("\t## for x in old_list:\n"), [])

    def test_untyped_for_loop_scope(self):
        files = {
            "addons/nullfront_pipeline/a.gd": "for x in 3:\n\tpass\n",
            "tests/unit/test_a.gd": "for x in 3:\n\tpass\n",
            "addons/gut/a.gd": "for x in 3:\n\tpass\n",
        }
        problems = check_repo.check_code_patterns(repo(files))
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("addons/nullfront_pipeline/a.gd"))

    def test_authority_assert(self):
        self.assertEqual(len(self.check("\tassert(multiplayer.is_server())\n")), 1)
        self.assertEqual(len(self.check('\tassert(is_multiplayer_authority(), "x")\n')), 1)
        self.assertEqual(len(self.check("\tassert(get_multiplayer_authority() == 1)\n")), 1)
        self.assertEqual(self.check("\tassert(speed >= 0.0)\n"), [])

    def test_hard_coded_key(self):
        self.assertEqual(len(self.check('\tlabel.text = "[E] Open"\n')), 1)

    def test_reaching_up(self):
        self.assertEqual(len(self.check('\tvar s = get_node("../Ship")\n')), 1)
        self.assertEqual(len(self.check("\tvar s = $../Ship\n")), 1)
        self.assertEqual(len(self.check("\tvar s = get_parent().get_parent()\n")), 1)


def with_snapshots(files: dict[str, str]) -> dict[str, str]:
    """Adds an up-to-date action.yml snapshot for every action the files pin."""
    files = dict(files)
    manifest = {}
    for action, pin in check_repo.workflow_pins(repo(files)).items():
        path = f"tools/ci/actions/{action}/action.yml"
        files[path] = "name: x\n"
        manifest[action] = {"sha": pin.sha, "version": pin.version, "file": path}
    files[check_repo.ACTION_PINS] = json.dumps(manifest)
    return files


class WorkflowTest(unittest.TestCase):
    def check(self, body: str) -> list[str]:
        return check_repo.check_workflows(repo(with_snapshots({".github/workflows/a.yml": body})))

    def test_clean(self):
        body = (
            "# pull_request_target in a comment is fine\n"
            "on:\n"
            "  pull_request:\n"
            "  workflow_run: # not pull_request_target\n"
            "    workflows: [Board trigger]\n"
            "jobs:\n"
            "  a:\n"
            "    steps:\n"
            f"      - uses: actions/checkout@{'a' * 40} # v7.0.1\n"
            f"        uses: actions/cache@{'b' * 40}\n"
            "      - uses: ./.github/actions/local\n"
        )
        self.assertEqual(self.check(body), [])

    def test_pull_request_target(self):
        self.assertEqual(len(self.check("on:\n  pull_request_target:\n")), 1)
        self.assertEqual(len(self.check("on: [pull_request_target]\n")), 1)

    def test_unpinned_action(self):
        self.assertEqual(len(self.check("      - uses: actions/checkout@v7\n")), 1)
        self.assertEqual(len(self.check("      - uses: actions/checkout@main # v7\n")), 1)
        self.assertEqual(len(self.check(f"    uses: 'actions/cache@{'c' * 39}'\n")), 1)
        self.assertEqual(len(self.check("      - {uses: actions/checkout@v4, with: {a: 1}}\n")), 1)
        self.assertEqual(
            self.check(f"      - {{name: x, uses: actions/checkout@{'d' * 40}}}\n"), []
        )

    def test_other_files_are_skipped(self):
        files = {".github/labeler.yml": "pull_request_target\n", "docs/a.md": "uses: x@v1\n"}
        self.assertEqual(check_repo.check_workflows(repo(files)), [])

    def test_one_sha_per_action(self):
        body = f"- uses: actions/cache@{'a' * 40}\n- uses: actions/cache@{'b' * 40}\n"
        problems = self.check(body)
        self.assertEqual(len(problems), 1)
        self.assertIn("one SHA per action", problems[0])

    def test_real_workflows_pass(self):
        self.assertEqual(check_repo.check_workflows(check_repo.load_repo()), [])


class ActionSnapshotTest(unittest.TestCase):
    WORKFLOW = {".github/workflows/a.yml": f"      - uses: actions/cache@{'a' * 40} # v6.1.0\n"}

    def check(self, files: dict[str, str]) -> list[str]:
        return check_repo.check_action_snapshots(repo(files))

    def test_clean(self):
        files = with_snapshots(self.WORKFLOW)
        self.assertEqual(self.check(files), [])
        manifest = json.loads(files[check_repo.ACTION_PINS])
        self.assertEqual(manifest["actions/cache"]["version"], "v6.1.0")

    def test_no_snapshot(self):
        files = self.WORKFLOW | {check_repo.ACTION_PINS: "{}"}
        self.assertIn("no action.yml snapshot", self.check(files)[0])
        self.assertIn("no action.yml snapshot", self.check(dict(self.WORKFLOW))[0])

    def test_snapshot_from_another_sha(self):
        files = with_snapshots(self.WORKFLOW)
        files[".github/workflows/a.yml"] = f"      - uses: actions/cache@{'b' * 40}\n"
        problems = self.check(files)
        self.assertEqual(len(problems), 1)
        self.assertIn("snapshot is from aaaaaaa", problems[0])

    def test_snapshot_file_missing(self):
        files = with_snapshots(self.WORKFLOW)
        del files["tools/ci/actions/actions/cache/action.yml"]
        self.assertIn("is missing", self.check(files)[0])

    def test_stale_entry(self):
        files = with_snapshots(self.WORKFLOW)
        files[".github/workflows/a.yml"] = "on: push\n"
        self.assertIn("no longer used", self.check(files)[0])

    def test_bad_json(self):
        files = with_snapshots(self.WORKFLOW)
        files[check_repo.ACTION_PINS] = "{"
        self.assertIn("not valid JSON", self.check(files)[0])

    def test_snapshots_are_vendored(self):
        files = with_snapshots(self.WORKFLOW)
        files["tools/ci/actions/actions/upload-artifact/action.yml"] = "x  \n"
        self.assertEqual(check_repo.check_names(repo(files)), [])
        self.assertEqual(check_repo.check_text_hygiene(repo(files)), [])


if __name__ == "__main__":
    unittest.main()
