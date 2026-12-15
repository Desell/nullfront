#!/usr/bin/env python3
"""Repository rules that no off-the-shelf linter knows about.

Run from anywhere:  python3 tools/ci/check_repo.py
Exit code 1 and one line per problem when a rule is broken.

Every rule here comes from docs/CODING_STANDARDS.md or docs/ARCHITECTURE.md
(the section is named in each message), and most of them from a finding
that reviewers had to raise by hand in an earlier PR. Vendored code
(addons/gut/) is skipped.

Checks:
  * names: snake_case files and folders for Godot/Python sources; class_name
    matches the file name; test scripts are test_*.gd; scene node names.
  * placement: each kind of file lives in its folder (scripts in systems/,
    scenes in scenes/, models in assets/models/<category>/ with the
    category's prefix, Blender sources in art/blender/<category>/, ...).
  * sidecars: every script and shader has its committed .uid, every asset
    Godot imports has its committed .import, and no sidecar is orphaned.
  * git attributes: every tracked file has an explicit text or binary rule,
    and text files are stored with LF endings.
  * architecture: systems/<module> only uses the modules that
    tools/ci/architecture.json allows; game code never references tests/,
    tools/ or GUT.
  * linter configs: tests/gdlintrc stays in step with gdlintrc.
  * text hygiene (.editorconfig): final newline, no trailing whitespace, tabs
    for GDScript and shaders, spaces for Python, JSON, YAML and shell.
  * code patterns: no assert() as a network-authority guard, no hard-coded
    key names in prompt strings, no get_node("../") or
    get_parent().get_parent() reaching up the tree, no untyped for-loop
    variables.
  * workflows (docs/REPO.md §3): no pull_request_target trigger (GitHub
    blocks it in public repos, so the workflow never starts), and every
    action is pinned to a full commit SHA.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import PurePosixPath

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# Third-party code and snapshots, kept as their authors wrote them.
VENDORED = ("addons/gut/", "tools/ci/actions/")
SNAKE = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
PASCAL = re.compile(r"^([A-Z][a-z0-9]*)+$")
# PascalCase, optionally followed by _<data id> (e.g. Breaker_lights_galley).
NODE_NAME = re.compile(r"^([A-Z][a-z0-9]*)+(_[a-z0-9_]+)?$")

# Files whose names must be snake_case (stem before the first dot).
SNAKE_EXTS = {"gd", "tscn", "tres", "gdshader", "gdshaderinc", "glb", "blend", "py", "json"}
# Folders whose sub-folder names must be snake_case.
SNAKE_DIR_ROOTS = ("systems/", "scenes/", "data/", "assets/", "tests/", "tools/", "art/blender/")

# Godot imports these when they are not under a .gdignore folder.
IMPORTED_EXTS = {
    "glb", "gltf", "png", "jpg", "jpeg", "webp", "bmp", "tga", "exr", "hdr", "svg",
    "ogg", "mp3", "wav", "ttf", "otf", "woff", "woff2", "fnt", "obj", "fbx", "blend",
}  # fmt: skip
UID_EXTS = {"gd", "gdshader", "gdshaderinc"}

# Where each kind of file may live (path prefixes).
PLACEMENT = {
    "gd": ("systems/", "tests/", "tools/godot/", "addons/"),
    "tscn": ("scenes/", "tests/", "addons/"),
    "gdshader": ("assets/materials/", "addons/"),
    "glb": ("assets/models/",),
    "blend": ("art/blender/",),
    "py": ("tools/",),
    "sh": ("tools/", ".githooks/"),
}

# assets/models/<category>/ and art/blender/<category>/ -> required file prefix.
MODEL_PREFIX = {
    "ship": "ship_",
    "props": "prop_",
    "crew": "crew_",
    "equipment": "equip_",
    "terrain": "terrain_",
    "world": "world_",
    "fx": "fx_",
    "test": "test_",
}

KEY_IN_STRING = re.compile(
    r"\[(?:[A-Z]|Space|Shift|Ctrl|Alt|Tab|Esc|Enter|LMB|RMB|F\d{1,2})\]"
)  # fmt: skip
UPWARD_NODE_PATH = re.compile(r"""(get_node(?:_or_null)?\(\s*["']\.\./|\$["']?\.\./)""")
DOUBLE_PARENT = re.compile(r"get_parent\(\)\s*\.\s*get_parent\(\)")
# A for-loop variable with no type: "for x in" (typed is "for x: int in").
# Line-based: it only sees a loop that starts its line (gdformat puts it
# there), so it misses one-line forms such as "if c: for x in a: ..." and
# would flag "for x in" at the start of a line inside a multi-line string.
UNTYPED_FOR = re.compile(r"^\s*for\s+[A-Za-z_]\w*\s+in\b")
# Any assert mentioning the server, multiplayer or authority, including
# is_multiplayer_authority() (where \b would not match inside the word).
AUTHORITY_ASSERT = re.compile(r"\bassert\s*\(.*(is_server|multiplayer|authority)")
CLASS_NAME = re.compile(r"^class_name\s+(\w+)", re.M)
EXTENDS_GUT = re.compile(r"^extends\s+GutTest\b", re.M)
RES_PATH = re.compile(r"res://[\w./-]+")
NODE_DECL = re.compile(r'^\[node name="([^"]+)"', re.M)
# Block style (`- uses: x`) and flow style (`- {uses: x, with: ...}`).
WORKFLOW_USES = re.compile(r"(?:^\s*(?:-\s+)?|[{,]\s*)uses:\s*['\"]?([^\s'\",}#]+)")
PINNED_ACTION = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
VERSION_COMMENT = re.compile(r"#\s*(\S+)")
# action.yml snapshots of the pinned actions (tools/ci/vendor_actions.py).
ACTION_PINS = "tools/ci/actions/pins.json"


@dataclass
class Repo:
    """A snapshot of the tracked files, so the checks are easy to test."""

    files: list[str]
    read: callable  # path -> str
    eol_info: dict[str, tuple[str, str]] = field(default_factory=dict)  # path -> (index, attr)

    def text(self, path: str) -> str:
        try:
            return self.read(path)
        except (OSError, UnicodeDecodeError):
            return ""


def is_vendored(path: str) -> bool:
    return path.startswith(VENDORED)


def ext_of(path: str) -> str:
    name = PurePosixPath(path).name
    return name.rsplit(".", 1)[1].lower() if "." in name else ""


def pascal_from_snake(stem: str) -> str:
    return "".join(part[:1].upper() + part[1:] for part in stem.split("_"))


def strip_comments(source: str) -> str:
    """Drops GDScript comments (not perfect inside strings, good enough here)."""
    out = []
    for line in source.splitlines():
        in_str = None
        for i, ch in enumerate(line):
            if in_str:
                if ch == in_str and line[i - 1] != "\\":
                    in_str = None
            elif ch in "\"'":
                in_str = ch
            elif ch == "#":
                line = line[:i]
                break
        out.append(line)
    return "\n".join(out)


def string_literals(source: str) -> list[str]:
    return re.findall(r'"((?:[^"\\\n]|\\.)*)"', source)


# --- Checks -------------------------------------------------------------------


def check_names(repo: Repo) -> list[str]:
    problems = []
    seen_dirs = set()
    for path in repo.files:
        if is_vendored(path):
            continue
        p = PurePosixPath(path)
        ext = ext_of(path)
        if ext in SNAKE_EXTS and not p.name.startswith("."):
            stem = p.name.split(".", 1)[0]
            if not SNAKE.match(stem):
                problems.append(f"{path}: file name must be snake_case (CODING_STANDARDS §2)")
        for i in range(1, len(p.parts)):
            d = "/".join(p.parts[:i])
            if d in seen_dirs:
                continue
            seen_dirs.add(d)
            if (d + "/").startswith(SNAKE_DIR_ROOTS) and d.count("/") >= 1:
                if not SNAKE.match(p.parts[i - 1]):
                    problems.append(f"{d}/: folder name must be snake_case (CODING_STANDARDS §2)")
        if ext == "gd":
            src = repo.text(path)
            m = CLASS_NAME.search(src)
            stem = p.name[: -len(".gd")]
            if m and m.group(1) != pascal_from_snake(stem):
                problems.append(
                    f"{path}: class_name {m.group(1)} must match the file name "
                    f"({pascal_from_snake(stem)}) (CODING_STANDARDS §2)"
                )
            is_test = EXTENDS_GUT.search(src) is not None
            if path.startswith("tests/") and is_test != p.name.startswith("test_"):
                problems.append(
                    f"{path}: GUT test scripts, and only they, are named test_*.gd "
                    "(CODING_STANDARDS §8)"
                )
        if ext == "tscn" and path.startswith("scenes/"):
            for node in NODE_DECL.findall(repo.text(path)):
                if not NODE_NAME.match(node):
                    problems.append(
                        f"{path}: node name '{node}' must be PascalCase, optionally with a "
                        "_<id> suffix (CODING_STANDARDS §2)"
                    )
    return problems


def check_placement(repo: Repo) -> list[str]:
    problems = []
    for path in repo.files:
        if is_vendored(path):
            continue
        ext = ext_of(path)
        if path.startswith("systems/") and ext not in ("gd", "uid"):
            problems.append(
                f"{path}: systems/ holds only scripts (.gd + .uid); data goes in data/, "
                "assets in assets/ (ARCHITECTURE §3)"
            )
        allowed = PLACEMENT.get(ext)
        if allowed and not path.startswith(allowed):
            problems.append(
                f"{path}: .{ext} files belong under {', '.join(allowed)} (ARCHITECTURE §3)"
            )
        if ext in ("glb", "blend"):
            base = "assets/models/" if ext == "glb" else "art/blender/"
            parts = PurePosixPath(path).parts
            depth = len(PurePosixPath(base).parts)
            if not path.startswith(base) or len(parts) != depth + 2:
                if path.startswith(base):
                    problems.append(f"{path}: must sit directly in {base}<category>/")
                continue
            category, name = parts[depth], parts[depth + 1]
            prefix = MODEL_PREFIX.get(category)
            if prefix is None:
                problems.append(
                    f"{path}: unknown category '{category}' "
                    f"(one of {', '.join(sorted(MODEL_PREFIX))}; docs/BLENDER_PIPELINE.md)"
                )
            elif ext == "glb" and not name.startswith(prefix):
                problems.append(
                    f"{path}: models in {category}/ are named {prefix}* (docs/BLENDER_PIPELINE.md)"
                )
    return problems


def gdignored_dirs(files: list[str]) -> list[str]:
    return [os.path.dirname(f) for f in files if PurePosixPath(f).name == ".gdignore"]


def check_sidecars(repo: Repo) -> list[str]:
    problems = []
    tracked = set(repo.files)
    ignored = gdignored_dirs(repo.files)

    def under_gdignore(path: str) -> bool:
        return any(path.startswith(d + "/") for d in ignored)

    for path in repo.files:
        if is_vendored(path) or under_gdignore(path):
            continue
        ext = ext_of(path)
        if ext in UID_EXTS and path + ".uid" not in tracked:
            problems.append(
                f"{path}: commit its {PurePosixPath(path).name}.uid (Godot writes it on import; "
                "CODING_STANDARDS §10)"
            )
        if ext in IMPORTED_EXTS and path + ".import" not in tracked:
            problems.append(
                f"{path}: commit its .import file, or put a .gdignore in the folder if Godot "
                "must not import it (CODING_STANDARDS §10)"
            )
        if ext == "uid" and path[: -len(".uid")] not in tracked:
            problems.append(f"{path}: orphaned .uid, its source file is gone; delete it")
        if ext == "import" and path[: -len(".import")] not in tracked:
            problems.append(f"{path}: orphaned .import, its asset is gone; delete it")
    return problems


def check_git_attributes(repo: Repo) -> list[str]:
    problems = []
    for path, (index, attr) in sorted(repo.eol_info.items()):
        if "text=auto" in attr:
            problems.append(
                f"{path}: no explicit rule in .gitattributes; add '*.ext text eol=lf' or "
                "'*.ext binary' (CODING_STANDARDS §10)"
            )
        elif index == "i/crlf" and "eol=crlf" not in attr:
            problems.append(f"{path}: stored with CRLF line endings; renormalise to LF")
        elif index == "i/-text" and attr.startswith("attr/text"):
            problems.append(f"{path}: binary content under a text rule in .gitattributes")
    return problems


HYGIENE_EXTS = {"gd", "gdshader", "gdshaderinc", "py", "sh", "json", "yml", "yaml", "toml", "md",
                "cjs", "js", "mjs", "txt", "cfg"}  # fmt: skip
TAB_INDENT_EXTS = {"gd", "gdshader", "gdshaderinc"}
SPACE_INDENT_EXTS = {"py", "sh", "json", "yml", "yaml", "toml", "cjs", "js", "mjs"}


def check_text_hygiene(repo: Repo) -> list[str]:
    """What .editorconfig asks for, for the formats no formatter covers fully."""
    problems = []
    for path in repo.files:
        ext = ext_of(path)
        if is_vendored(path) or ext not in HYGIENE_EXTS:
            continue
        text = repo.text(path)
        if text and not text.endswith("\n"):
            problems.append(f"{path}: no newline at the end of the file (.editorconfig)")
        for n, line in enumerate(text.split("\n"), 1):
            if ext != "md" and line != line.rstrip(" \t"):
                problems.append(f"{path}:{n}: trailing whitespace (.editorconfig)")
                break
            if ext in TAB_INDENT_EXTS and re.match(r"^ +\S", line):
                problems.append(f"{path}:{n}: indent with tabs (.editorconfig)")
                break
            if ext in SPACE_INDENT_EXTS and line.startswith("\t"):
                problems.append(f"{path}:{n}: indent with spaces (.editorconfig)")
                break
    return problems


def check_linter_configs(repo: Repo) -> list[str]:
    """tests/gdlintrc must equal gdlintrc apart from its header and the
    max-public-methods limit, so the two can't drift apart."""

    def settings(text: str) -> list[str]:
        return [
            line
            for line in text.splitlines()
            if line and not line.startswith("#") and not line.startswith("max-public-methods:")
        ]

    if "gdlintrc" not in repo.files or "tests/gdlintrc" not in repo.files:
        return ["gdlintrc and tests/gdlintrc must both exist (CODING_STANDARDS §11)"]
    if settings(repo.text("gdlintrc")) != settings(repo.text("tests/gdlintrc")):
        return ["tests/gdlintrc differs from gdlintrc beyond max-public-methods; keep them in step"]
    return []


def load_architecture() -> dict:
    with open(os.path.join(ROOT, "tools", "ci", "architecture.json"), encoding="utf-8") as f:
        return json.load(f)


def module_of(path: str) -> str | None:
    parts = PurePosixPath(path).parts
    if len(parts) >= 3 and parts[0] == "systems":
        return parts[1]
    return None


def check_architecture(repo: Repo, arch: dict) -> list[str]:
    problems = []
    modules: dict = arch["modules"]
    composition = {m for m, rule in modules.items() if rule["layer"] == "composition"}

    def allowed_for(mod: str) -> set[str]:
        may = modules[mod]["may_use"]
        if "*" in may:
            return set(modules) - composition
        return set(may)

    for mod, rule in modules.items():
        if "*" not in rule["may_use"]:
            for other in rule["may_use"]:
                if other in composition:
                    problems.append(
                        f"tools/ci/architecture.json: {mod} may not depend on {other} "
                        "(nothing depends on a composition module; ARCHITECTURE §4)"
                    )
                elif other not in modules:
                    problems.append(f"tools/ci/architecture.json: {mod} uses unknown {other}")

    scripts = [f for f in repo.files if ext_of(f) == "gd" and not is_vendored(f)]
    sources = {f: strip_comments(repo.text(f)) for f in scripts}
    class_module: dict[str, str] = {}
    for f, src in sources.items():
        m = CLASS_NAME.search(src)
        mod = module_of(f)
        if m and mod:
            class_module[m.group(1)] = mod

    for f in scripts:
        mod = module_of(f)
        if f.startswith("systems/") and mod is None:
            problems.append(f"{f}: scripts live in a module folder, systems/<module>/")
            continue
        if mod is None:
            continue
        if mod not in modules:
            problems.append(
                f"{f}: module '{mod}' is not in tools/ci/architecture.json; add it with an ADR "
                "(ARCHITECTURE §4)"
            )
            continue
        ok = allowed_for(mod) | {mod}
        src = sources[f]
        used = set()
        for cls, owner in class_module.items():
            if owner != mod and re.search(rf"\b{cls}\b", src):
                used.add((owner, cls))
        for res in RES_PATH.findall(src):
            owner = module_of(res[len("res://") :])
            if owner and owner != mod:
                used.add((owner, res))
        for owner, what in sorted(used):
            if owner not in ok:
                problems.append(
                    f"{f}: module '{mod}' may not use '{owner}' ({what}); see "
                    "tools/ci/architecture.json and ARCHITECTURE §4"
                )

    forbidden = tuple(arch["forbidden_from_game_code"])
    game_roots = ("systems/", "scenes/", "data/", "assets/")
    for f in repo.files:
        if not f.startswith(game_roots) or ext_of(f) not in ("gd", "tscn", "tres", "gdshader"):
            continue
        src = repo.text(f)
        if ext_of(f) == "gd":
            src = strip_comments(src)
        for res in RES_PATH.findall(src):
            if res.startswith(forbidden):
                problems.append(
                    f"{f}: game code references {res}; tests/, tools/ and GUT are not in "
                    "exported builds (ARCHITECTURE §4)"
                )
    return problems


def check_code_patterns(repo: Repo) -> list[str]:
    problems = []
    for f in repo.files:
        if ext_of(f) != "gd" or is_vendored(f) or not f.startswith(("systems/", "addons/")):
            continue
        src = strip_comments(repo.text(f))
        for n, line in enumerate(src.splitlines(), 1):
            if AUTHORITY_ASSERT.search(line):
                problems.append(
                    f"{f}:{n}: assert() is stripped from release builds; guard authority with "
                    "push_error() + return (CODING_STANDARDS §6)"
                )
            if UNTYPED_FOR.search(line):
                problems.append(
                    f"{f}:{n}: type the loop variable, e.g. 'for id: StringName in ...' "
                    "(CODING_STANDARDS §3)"
                )
            if UPWARD_NODE_PATH.search(line) or DOUBLE_PARENT.search(line):
                problems.append(
                    f"{f}:{n}: don't reach up the tree; take the node as an @export or "
                    "emit a signal (CODING_STANDARDS §5)"
                )
            for literal in string_literals(line):
                if KEY_IN_STRING.search(literal):
                    problems.append(
                        f"{f}:{n}: hard-coded key in a string; read it from the input map "
                        "(CODING_STANDARDS §7)"
                    )
    return problems


@dataclass
class Pin:
    sha: str
    version: str  # from the trailing comment, "" when there is none
    where: str  # first file:line that pins it


def workflow_lines(repo: Repo):
    """(file, line number, code without its comment, comment) per workflow line."""
    for f in repo.files:
        if not f.startswith(".github/workflows/") or ext_of(f) not in ("yml", "yaml"):
            continue
        for n, line in enumerate(repo.text(f).splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            code, _, comment = line.partition(" #")
            yield f, n, code, comment


def workflow_pins(repo: Repo) -> dict[str, Pin]:
    """Every SHA-pinned third-party action, by name (owner/repo[/path])."""
    pins: dict[str, Pin] = {}
    for f, n, code, comment in workflow_lines(repo):
        for uses in WORKFLOW_USES.finditer(code):
            ref = uses.group(1)
            if PINNED_ACTION.match(ref):
                action, sha = ref.rsplit("@", 1)
                version = VERSION_COMMENT.match("#" + comment)
                pins.setdefault(action, Pin(sha, version.group(1) if version else "", f"{f}:{n}"))
    return pins


def check_workflows(repo: Repo) -> list[str]:
    problems = []
    seen: dict[str, Pin] = {}
    for f, n, code, _comment in workflow_lines(repo):
        if "pull_request_target" in code:
            problems.append(
                f"{f}:{n}: pull_request_target is blocked in public repos; trigger on "
                "pull_request and do the writing in a workflow_run job (REPO §3)"
            )
        for uses in WORKFLOW_USES.finditer(code):
            action = uses.group(1)
            if action.startswith(("./", "docker://")):
                continue
            if not PINNED_ACTION.match(action):
                problems.append(
                    f"{f}:{n}: pin {action} to a full commit SHA with the "
                    "version in a comment (REPO §3)"
                )
                continue
            name, sha = action.rsplit("@", 1)
            first = seen.setdefault(name, Pin(sha, "", f"{f}:{n}"))
            if first.sha != sha:
                problems.append(
                    f"{f}:{n}: {name} is pinned to {sha[:7]} here but {first.sha[:7]} at "
                    f"{first.where}; use one SHA per action (REPO §3)"
                )
    return problems + check_action_snapshots(repo)


def check_action_snapshots(repo: Repo) -> list[str]:
    """Each pinned action has its action.yml snapshot at the pinned SHA."""
    pins = workflow_pins(repo)
    files = set(repo.files)
    if not pins and ACTION_PINS not in files:
        return []
    fix = "run python3 tools/ci/vendor_actions.py (REPO §3)"
    try:
        manifest = json.loads(repo.text(ACTION_PINS) if ACTION_PINS in files else "{}")
    except json.JSONDecodeError as err:
        return [f"{ACTION_PINS}: not valid JSON ({err}); {fix}"]
    problems = []
    for action, pin in sorted(pins.items()):
        entry = manifest.get(action)
        if not isinstance(entry, dict):
            problems.append(f"{pin.where}: {action} has no action.yml snapshot; {fix}")
        elif entry.get("sha") != pin.sha:
            problems.append(
                f"{pin.where}: {action} is pinned to {pin.sha[:7]} but its snapshot is from "
                f"{str(entry.get('sha'))[:7]}; {fix}"
            )
        elif entry.get("file") not in files:
            problems.append(
                f"{ACTION_PINS}: {action} snapshot {entry.get('file')} is missing; {fix}"
            )
    for action in sorted(set(manifest) - set(pins)):
        problems.append(f"{ACTION_PINS}: {action} is no longer used by any workflow; {fix}")
    return problems


# --- Main ---------------------------------------------------------------------


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def load_repo() -> Repo:
    # Tracked plus new files not yet added (but not ignored ones), so a new
    # script without its .uid is caught before `git add`.
    files = [
        f
        for f in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
        if f
    ]
    # Unmerged files are listed once per stage; deleted-but-staged files are gone.
    files = [f for f in dict.fromkeys(files) if os.path.exists(os.path.join(ROOT, f))]
    eol = {}
    for line in git("ls-files", "--eol", "-z").split("\0"):
        if not line:
            continue
        meta, path = line.split("\t", 1)
        cols = meta.split()
        if is_vendored(path) or len(cols) < 3:
            continue
        eol[path] = (cols[0], " ".join(cols[2:]))

    def read(path: str) -> str:
        with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
            return fh.read()

    return Repo(files=files, read=read, eol_info=eol)


def run_all(repo: Repo, arch: dict) -> list[str]:
    return (
        check_names(repo)
        + check_placement(repo)
        + check_sidecars(repo)
        + check_git_attributes(repo)
        + check_text_hygiene(repo)
        + check_linter_configs(repo)
        + check_architecture(repo, arch)
        + check_code_patterns(repo)
        + check_workflows(repo)
    )


def main() -> int:
    repo = load_repo()
    problems = run_all(repo, load_architecture())
    for p in problems:
        print(f"FAIL  {p}")
    print(f"Repository checks: {len(repo.files)} files, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
