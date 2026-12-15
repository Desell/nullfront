# Coding Standards

*The rules every change to Nullfront follows. Owned by the lead developer
role; changed only through an ADR ([adr/README.md](adr/README.md)).
Structure and module rules are in [ARCHITECTURE.md](ARCHITECTURE.md).*

Rules marked **[checked]** fail `tools/lint.sh` or CI when broken, so you
find out before review. Everything else is checked by the reviewer
(§12). Most rules exist because a reviewer had to raise the same problem in
an earlier PR; the finding is cited where it helps.

**Setup once per clone or session:** `tools/setup_dev.sh` (pinned linters +
pre-commit hook). **Before every push:** `tools/lint.sh` (or `--fix`).

---

## 1. Using this document

* GDScript follows the official [Godot style guide](https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_styleguide.html);
  this document adds to it and wins where they differ.
* **Exceptions** are allowed in one place only, with a comment that names
  the rule and the reason. A linter exception uses the linter's own
  comment, with the reason on the line above:

  ```gdscript
  # Seven exits read clearer than nested ifs in this state machine.
  # gdlint: disable=max-returns
  func _next_phase() -> Phase:
  ```
* If you think a rule is wrong, propose an ADR rather than working around it.

## 2. Naming (rows marked **[checked]**)

| Thing | Style | Example |
|---|---|---|
| Files and folders (`.gd`, `.tscn`, `.tres`, `.gdshader`, `.glb`, `.blend`, `.py`, `.json`) **[checked]** | `snake_case` | `power_grid.gd`, `data/ship/circuits/` |
| `class_name` **[checked]** | PascalCase **matching the file name** | `power_grid.gd` → `PowerGrid` |
| Scene node names **[checked]** | PascalCase, optional `_<data id>` suffix | `CoolantValve`, `Breaker_lights_galley` |
| Functions, variables, signals **[checked]** | `snake_case`; private members start with `_` | `is_powered()`, `_held_primary` |
| Constants and enum values **[checked]** | `CONSTANT_CASE` | `INTERACT_LAYER_BIT`, `Action.PRIMARY_START` |
| Enums **[checked]** | PascalCase | `enum Side { NORTH, SOUTH }` |
| Signals | past tense, typed | `signal toggled(on: bool)` |
| Content ids | `StringName` literal, `snake_case` | `&"lights_galley"` |
| Models **[checked]** | category prefix (`ship_`, `prop_`, `crew_`, `equip_`, `terrain_`, `world_`, `fx_`, `test_`) | `prop_valve.glb` |
| Tests **[checked]** | `tests/unit/test_<subject>.gd`; only GUT tests start with `test_` | `test_power_grid.gd` |
| Booleans | read as a question | `is_on()`, `has_power`, `input_suspended` |

Signal tense, boolean names, content ids and units are checked in review.
Units always go in the name or the doc comment: `turn_rate` with
`## Fraction of full travel per second.`, or `interact_range` with
`## … in metres.`

## 3. Static typing **[checked]**

Everything is typed: variables, constants, parameters, return values and
for-loop variables. `project.godot` turns untyped declarations (and unused,
shadowed and unreachable code, ADR 0006) into errors, and CI compiles every
script. Godot doesn't treat an untyped for-loop variable as an untyped
declaration, so `tools/ci/check_repo.py` checks loops instead, in `systems/`
and `addons/`. The rule applies everywhere; checking `tests/` and
`tools/godot/` too follows in #93 item 6.

```gdscript
# Good
var _powered: Dictionary = {}  # StringName -> bool
const SEND_INTERVAL := 0.1
func is_powered(circuit_id: StringName) -> bool:
	for id: StringName in _powered:
		...

# Bad: untyped; the first two lines don't compile here, the loop fails
# tools/lint.sh
var powered = {}
func is_powered(circuit_id):
	for id in powered:
```

* Use `:=` only when the type is obvious from the right side (a literal, a
  constructor, a typed call). Write the type when the right side is a
  `Variant` (`dict["key"]`, `get()`, `load()`): `var from: float = hole["from"]`.
* Prefer typed arrays (`Array[Hatch]`) and document dictionary shapes in a
  comment (`# StringName -> bool`).
* Cast with `as` and check for `null` when duck typing is unavoidable:
  `var player := node as PlayerController`, then `if player == null: return`.
  `unsafe_*` warnings are allowed but each one should be deliberate.
* Ignore an unused parameter by prefixing it: `func _server_handle(_action: Action, _peer_id: int)`.

## 4. Script layout and comments **[checked: order, formatting]**

gdformat formats every script (tabs, line length 100); gdlint checks the
order of members:

```
@tool, class_name, extends, ## doc comment
signals → enums → constants → static vars → @export vars
→ public vars → _private vars → @onready public → @onready _private
→ _init / _enter_tree / _ready / other virtuals → public methods → _private methods
```

* **Every class starts with a `##` doc comment**: what it is, what it owns,
  who has authority over its state (ARCHITECTURE §7), and the GDD section
  it implements.
* **Every public method and `@export` has a `##` line** unless the name
  says it all. Comments say *why* and *units*, not what the next line does.
* **Exports**: typed, grouped with `@export_group`, ranges with
  `@export_range` where a value has limits. Export node references as the
  node type (`@export var drive_lever: DriveLever`), not as `NodePath`.
* **No magic numbers in logic.** Name them as constants or exports
  (`RANGE_TOLERANCE := 1.0  ## extra metres allowed for lag`).
* **Files stay small**: under 600 lines, at most 8 parameters per function,
  20 public methods per class **[checked]** (test scripts are exempt from
  the method limit: `tests/gdlintrc`). Split a growing class by
  responsibility.
* `TODO` comments name the milestone or issue: `# TODO(M7): replicate`.

## 5. Scenes, nodes and signals **[checked: reaching up]**

* **Get nodes from inside your own scene** with `%UniqueName` or `$Child`
  in `@onready` vars. Get anything outside your scene through an `@export`
  set by the parent scene, or a `bind()` call from the parent. Never
  `get_node("../…")` or `get_parent().get_parent()`.

  ```gdscript
  # Good: the parent scene sets it
  @export var power_grid: PowerGrid

  # Bad: breaks when the scene moves, can't be tested alone
  @onready var power_grid := get_node("../../Systems/PowerGrid")
  ```
* **Signals up, calls down** (ADR 0008). A child never calls its parent;
  it emits a signal. Connect in code in `_ready()` with typed callables, not
  in the editor's Node dock, so connections are reviewable.
* **Visuals follow state.** Update visuals from the state you own or the
  replicated state you listen to, not from counting events.

  ```gdscript
  # Good (ship.gd): derived from replicated state, a late joiner agrees
  string_button.state_changed.connect(
  	func(state: Dictionary) -> void: _string_lights.visible = int(state["presses"]) % 2 == 0
  )

  # Bad: a peer that misses one press is wrong forever
  string_button.pressed.connect(func() -> void: _string_lights.visible = not _string_lights.visible)
  ```
* **Don't save generated nodes** in `.tscn` files; build them in `_ready()`
  from data (ADR 0004).
* **Groups** names are `const` `StringName`s on the owning class
  (`PowerGrid.BREAKERS_GROUP`), never string literals spread around.
* **Process only what needs it.** Disable `_process`/`_physics_process`
  (`set_process(false)`) when a node is idle; prefer signals to polling.

## 6. Authority and error handling **[checked: assert guards]**

* **State that other peers see changes only on its owner** (ADR 0002).
  Client code calls `request()`; server code checks `multiplayer.is_server()`.
* **Guard with `push_error()` + `return`, never `assert()`**: asserts are
  removed from release builds (PR #6 finding 10).

  ```gdscript
  # Good
  func set_state(new_state: Dictionary) -> void:
  	if not multiplayer.is_server():
  		push_error("%s: only the server changes interactable state" % name)
  		return

  # Bad: silently does nothing in a release build
  	assert(multiplayer.is_server())
  ```
* **Fail loudly, never silently.** A function that can't do its job
  `push_error()`s (programming error) or `push_warning()`s (bad data) with
  the node or file name, then returns a safe value. Never skip an item in a
  check without printing that it was skipped (PR #7 finding 3).
* **Validate data at load**, not deep in gameplay: a `Resource` with a
  missing id or out-of-range value reports it once, with its path.
* `assert()` is fine in tests and for "can't happen" invariants inside one
  function, never for input, data or authority.
* **Feedback for the acting player** (refusals) is replicated state or sent
  to that peer, not a server-only signal (PR #6 finding 4).

## 7. Input and UI **[checked: hard-coded keys]**

* **Read input through actions** in the input map, never key codes. Every
  gameplay action has a keyboard and a gamepad binding (`test_input_map.gd`).
* **Prompts show the binding from the input map**, never a hard-coded key:
  `Hud.key_name(&"interact")`, not `"[E]"` (PR #6 finding 3). UX rules for
  prompts and glyphs: `docs/UX.md`.
* **Gameplay reads input through one object** (`PlayerInput`) so tests and
  bots can drive it, and menus can suspend it in one place
  (`input_suspended`; PR #6 finding 1: pause didn't stop the player).
* **Player-facing text** goes through `tr()` once localisation starts; until
  then keep strings in one place per screen.
* UI never owns game state: it reads it and sends requests.

## 8. Tests **[checked: names]**

**What needs a test**

* Every new behaviour and every fixed bug gets a GUT test that fails
  without the change. Name it for the behaviour:
  `test_pause_stops_the_player`, not `test_pause_2`.
* A test checks what its name says (PR #5 finding 3: a "walking surface"
  test that only checked the lowest point).
* Data files get a test that loads them all and checks ids are unique and
  required fields are set.
* Checks and tools get a test that makes them **fail** on bad input
  (`tools/ci/tests/`, `test_performance_budgets.gd`), not only pass on good.
* Never skip, weaken or delete a test to get green.
* A mode that takes the player's controls (the helm, console focus, later
  menus) ships with QaBot hooks to enter and leave it, and the monkey
  leaves it whenever it ends up there (docs/QA.md §4), so random play
  never sits trapped in it for the rest of a run (PR #107).

**Determinism**

* Drive the player and bots through `PlayerInput` (`input_override`), not
  real input events.
* Count physics frames, not seconds: `await wait_physics_frames(60)`, and
  derive expected distances from `Engine.physics_ticks_per_second`.
  (`wait_seconds()` in older tests is allowed but don't add more.)
* Seed every `RandomNumberGenerator` from a test constant; procedural
  generation takes a seed parameter and is tested for "same seed, same
  result".
* Tests build their own small world (a floor box, a fake player) and free
  it (`add_child_autofree`); they don't depend on other tests' order.

**Multiplayer logic**

* Test server rules by calling the server entry point with a peer id:
  `interactable._server_receive(Action.PRIMARY_START, 7)` for an unknown or
  out-of-range peer, with `tests/unit/fake_player.gd` standing in for
  players.
* Test that visuals follow state by calling `_apply_state()` /
  `set_state()` with a dictionary, as a late joiner would receive it.
* Test client-side code with `input_suspended`/`is_multiplayer_authority()`
  set the way a client sees them.
* Real multi-process tests (host + headless clients) are the ST2 stress
  test and M7's job; until then, every RPC handler must be callable
  directly from a test.

## 9. Python, shell and CI scripts **[checked: ruff, shellcheck]**

* Python: ruff format and lint (`ruff.toml`), type hints on public
  functions, `argparse` for options, exit code non-zero on failure.
  Blender scripts import `bpy` before `bmesh`/`mathutils`.
* Shell: `#!/usr/bin/env bash` and `set -euo pipefail`; `cd` to the repo
  root first so the script works from anywhere; never feed a loop from
  `< <(command)` whose failure must stop the script: assign the output to a
  variable first (PR #7 finding 2).
* **A check never passes by doing nothing**: an empty input list, a missing
  config file or an unreadable file is an error, and skipped items are
  printed (PR #7 findings 2 and 3).
* CI steps that can hang get `timeout-minutes`; outputs that must not ship
  are written outside the project or excluded from exports (PR #7 finding 1).
* Generated files (palette materials, test cube, logo) are regenerated by
  their script, never edited, and CI checks they match.

## 10. Files, docs and Git **[checked: sidecars, attributes, placement]**

* **Commit the sidecars Godot writes**: the `.uid` next to every new `.gd`
  and `.gdshader`, and the `.import` next to every imported asset. Folders
  Godot must not import get a `.gdignore` (PR #5 finding 4, PR #8 finding 2).
* **Every file type has an explicit rule in `.gitattributes`**
  (`text eol=lf`, `binary`, or LFS). Line endings are LF.
* Files live in their folder (ARCHITECTURE §3); `.blend` goes through Git
  LFS (`tools/ci/check_lfs_pointers.sh`).
* **One source of truth for every number.** A number in the docs that comes
  from code or data (budgets, sizes, clearances) is either generated, tested
  against the source, or cited with the file it comes from (PR #5 finding 2,
  PR #7 finding 12).
* **Don't invent design.** What the GDD leaves open goes to Open questions,
  not into code or docs as a decision; credit decisions to whoever made
  them (PR #2 finding 1, PR #9 finding 3).
* **STATUS.md** is updated in the PR, written as it reads after merge, with
  the PR number; you only edit your own lines (docs/WORKFLOW.md).
* Commits are small, with a message that says what and why. Push every
  commit before asking for review, and check CI ran on the head commit
  (PR #8 finding 1, PR #9 findings 1 and 2).

## 11. Tools and commands

| What | Command |
|---|---|
| One-time setup (linters + hook) | `tools/setup_dev.sh` |
| All checks that don't need Godot | `tools/lint.sh` |
| Format GDScript and Python in place | `tools/lint.sh --fix` |
| Every script compiles with the typing rules | `godot --headless --path . -s res://tools/godot/check_scripts.gd` |
| Unit tests | `godot --headless --path . -s res://addons/gut/gut_cmdln.gd` |
| Repository rule tests | `python3 -m unittest discover -s tools/ci/tests` |

CI runs all of them (Standards job and Godot job). `tools/lint.sh` checks
tracked files and new files you haven't added yet. The pre-commit hook runs
`tools/lint.sh --staged`, which formats and lints the *staged* content of the
files being committed (copied out of the index), plus the repository rules
on the working tree; skip it once with `git commit --no-verify` only if you
will fix it before pushing.

Tool versions are pinned in `tools/requirements-dev.txt`; the settings are
in `gdformatrc`, `gdlintrc` (and `tests/gdlintrc`), `ruff.toml`, `.editorconfig` and
`project.godot` `[debug]`.

## 12. Lead developer review

The lead developer role reviews every PR that changes code, scenes, data or
tooling against these standards, alongside the independent review in
docs/WORKFLOW.md (it can be the same reviewer session wearing both hats).
It does not re-check what CI already checks; it reads for what tools can't
see:

- [ ] CI is green on the head commit, including the Standards job; no new
      `gdlint: disable`, `noqa` or `# shellcheck disable` without a reason.
- [ ] Architecture: the change sits in the right module and layer
      (ARCHITECTURE §4); new modules or dependencies have an ADR and an
      `architecture.json` entry.
- [ ] Authority: every new piece of shared state has one owner, written in
      the class doc; clients request, the server decides; visuals follow
      state (§5, §6).
- [ ] Data: content and tunable numbers are in `Resource`s or exports, not
      literals in logic (ADR 0004).
- [ ] Errors: nothing fails or skips silently (§6, §9).
- [ ] Input/UI: actions, not keys; prompts from the input map; works with a
      gamepad (§7).
- [ ] Tests: new behaviour and fixed bugs have tests that would fail
      without the change; physics tests count frames; server rules are
      tested with peer ids (§8).
- [ ] Docs: class doc comments, units, numbers cited from their source,
      no invented design, STATUS.md written as after merge (§4, §10).
- [ ] A finding that is a new *kind* of problem comes with a proposed rule
      (and check, if cheap) so it isn't fixed again in the next PR (ADR 0001).

Findings go in PR comments with a severity and the section number they
break (for example "medium, CODING_STANDARDS §6"), like any review.

## 13. Developer checklist

Before you open or update a PR:

- [ ] `tools/setup_dev.sh` ran once in this clone; `tools/lint.sh` passes.
- [ ] Every new script, shader and imported asset has its `.uid` / `.import`
      committed (run `godot --headless --path . --import` once).
- [ ] GUT tests pass locally for what you touched; new behaviour has tests.
- [ ] New code is typed, documented (`##`), in the right module, and reads
      nothing up the tree.
- [ ] Shared state: owner named, server-validated, visuals from state.
- [ ] Docs and STATUS.md updated; the PR body lists the checks you ran.
