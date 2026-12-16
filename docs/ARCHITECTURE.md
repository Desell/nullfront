# Architecture

*How Nullfront's code is put together, and the rules that keep it that way.
Owned by the architect role ([adr/README.md](adr/README.md)). Decisions are
recorded as ADRs in [`docs/adr/`](adr/); this page is the current summary.
Code style is in [CODING_STANDARDS.md](CODING_STANDARDS.md).*

ADRs 0001–0008 were accepted by Michael on 2026-12-14, and 0009 with the merge of PR #11. Machine-checked parts are marked **[checked]**: `tools/lint.sh` and CI fail
when they are broken.

---

## 1. Shape of the game

Godot 4.8, GDScript only, Forward+, Jolt physics. PC first; 1 to 4 player
co-op, solo-viable (GDD §3). One process can be the server (host or solo)
or a client.

```
main.tscn (systems/boot/main.gd)        composition root: builds and wires
├── Ship        scenes/ship/ship.tscn   the one ship interior, fixed at the origin
│   ├── Greybox     ShipGreybox         shell generated from data/ship/ship_layout.tres
│   ├── PowerGrid                       circuits worked out from the breakers
│   ├── Flight      ShipFlight          flight model, run on the server (ADR 0009)
│   └── rooms: Bridge (Helm: HelmControl), Galley, Engineering (breakers,
│       valve), Cargo; their controls are Interactables, server-authoritative
├── Exterior    ExteriorView            the universe, its own World3D in a SubViewport,
│                                       showing the generated StarSystem (ADR 0010)
├── Players     PlayerController × 1–4  one per peer, owned by that peer
└── Hud         CanvasLayer             corner HUD, prompts, pause
```

Landing Zones, the drop ship, menus and the lobby do not exist yet; where
they go is listed under open questions (§9).

## 2. Core decisions (each has an ADR)

| # | Decision | ADR |
|---|---|---|
| 1 | **Interior and exterior are decoupled.** The interior never moves; the universe moves around it in its own `World3D`, seen through viewport glass at screen UVs. Physics inside the ship is ordinary, still physics. | [0003](adr/0003-interior-exterior-decoupling.md) |
| 2 | **The server owns shared state.** Clients send requests; the server validates and changes state and sends it to every peer. Visuals are derived from replicated state, never from one-off events. A player's movement is owned by that player's peer. | [0002](adr/0002-server-authoritative-state.md) |
| 3 | **Content is data.** Rooms, circuits and later items, biomes, planets, merits/flaws and modules are `Resource` classes with `.tres` files in `data/`, keyed by `StringName` ids. Code never hard-codes content. | [0004](adr/0004-content-is-data.md) |
| 4 | **Modules and layers.** Code lives in modules under `systems/`, and a module only uses the modules below it. | [0005](adr/0005-module-boundaries.md) |
| 5 | **Signals up, calls down; no global event bus; no autoloads without an ADR.** | [0008](adr/0008-autoloads-and-signals.md) |
| 6 | **Static typing everywhere; typing warnings are errors.** | [0006](adr/0006-static-typing.md) |
| 7 | **Formatters and linters in CI and a pre-commit hook.** | [0007](adr/0007-formatting-and-linting.md) |

## 3. Folders and who owns them

| Folder | Holds | Owner | Rules |
|---|---|---|---|
| `systems/<module>/` | All game code (GDScript), one folder per module | Lead developer | Only `.gd` (+ `.uid`); scripts outside `tools/`, `tests/` and `addons/` live here. **[checked]** |
| `scenes/<area>/` | `.tscn` scenes: `ship/`, `props/`, `player/`, `exterior/`, `ui/`, `dev/`, `stress/` | Lead developer | A scene's root script lives in the `systems/` module that owns its behaviour (§5). Node names PascalCase, optional `_<id>` suffix. **[checked]** |
| `data/<domain>/` | Content as `.tres` Resources | Designer / lead developer | Never code. One folder per domain (`ship/`, later `items/`, `biomes/`...). |
| `assets/models/<category>/` | Exported `.glb` (+ `.import`) | Art pipeline | Category prefix: `ship_`, `prop_`, `crew_`, `equip_`, `terrain_`, `world_`, `fx_`, `test_`. **[checked]** |
| `assets/materials/` | Shaders, palette materials (generated from `palette.json`) | Art pipeline | Generated files are never edited by hand (CI checks drift). |
| `art/blender/<category>/` | `.blend` sources (Git LFS) | Art pipeline | [BLENDER_PIPELINE.md](BLENDER_PIPELINE.md). **[checked]** |
| `tests/unit/` | GUT tests `test_*.gd` and their helpers | Whoever changes the code | **[checked]** |
| `tools/` | Godot, Blender, CI and lint tooling | Lead developer | Never loaded by game code; excluded from builds. **[checked]** |
| `addons/` | Editor plugins; `addons/gut/` is vendored | Lead developer | Vendored code is never edited or linted. |
| `docs/` | Design, plan, status, standards, ADRs | Michael (GDD), architect, lead developer | |

## 4. Modules and dependency rules

A module is a folder under `systems/`. The allowed dependencies are listed in
[`tools/ci/architecture.json`](../tools/ci/architecture.json) and checked by
`tools/ci/check_repo.py` **[checked]**: using another module's `class_name`
or a `res://systems/<other>/` path counts as a dependency.

| Layer | Module | What it is | May use |
|---|---|---|---|
| foundation | `art` | Palette and material lookup | nothing |
| framework | `interaction` | `Interactable` base and kinds (press, toggle, hold, valve), `Interactor`; consoles with diegetic screens (`Console`, `ConsoleScreen`, the `CrtScreen` base), `InputGlyphs` | `art` |
| domain | `flight` | Flight model (`FlightBody`, `FlightModel`), `ShipFlight`, helm, propellant, obstacles (ADR 0009) | `art`, `interaction` |
| domain | `ship` | Ship layout data, greybox builder, power grid, breakers, hatches, helm screen | `art`, `interaction`, `flight` |
| domain | `player` | First-person controller, input snapshot, ladders | `art`, `interaction`, `ship` (for `ShipSpace` data) |
| domain | `star_system` | Generated star systems: rules, biomes, `StarSystemGenerator`, planets, anomalies, countdown length (ADR 0010) | nothing |
| domain | `exterior` | `ExteriorView`, universe, asteroid field, the system's star and planets (`SystemBodies`) | `art`, `flight`, `star_system` |
| presentation | `ui` | HUD, menus and console screen content (star map) | everything below it |
| composition | `boot` | Builds the game, wires modules together | everything |
| composition | `dev` | Dev-only scenes (test bay, flight range autopilot) | everything |

Rules:

1. **Dependencies point down the layers.** A lower layer never names a
   higher one. When a lower module must tell a higher one something, it
   emits a signal and the higher module (or `boot`) connects to it.
2. **Domain modules don't reach into each other's nodes.** They may use each
   other's data types (`Resource` classes) where the table allows it. Wiring
   between domain modules is done by `boot` (or the scene that owns both),
   as `main.gd` hands `ShipFlight` to `ExteriorView` and the universe's
   obstacles to `ShipFlight`.
3. **Nothing depends on a composition module** (`boot`, `dev`). **[checked]**
4. **Game code never references `res://tests/`, `res://tools/` or
   `res://addons/gut/`**: those folders are excluded from exported builds,
   so such a reference works in the editor and breaks the release. **[checked]**
5. **A new module needs an entry in `architecture.json` and an ADR** saying
   what it owns and what it may use. An unknown module fails the check.
   **[checked]**

## 5. Scenes and nodes

* **One root script per scene**: either the scene's own class, named after
  the scene (`ship.tscn` → `systems/ship/ship.gd`, `class_name Ship`), or a
  reusable class named for what it does, which several scenes may share on
  purpose (`valve.tscn` → `ValveInteractable`, `player.tscn` →
  `PlayerController`).
* **A scene works on its own.** It gets what it needs from outside through
  `@export` variables (set in the parent scene) or a `bind()`/`setup()` call
  from its parent, never by searching the tree upwards. **[checked]** for
  `get_node("../…")` and `get_parent().get_parent()`.
* **Children are reached with `%UniqueName` or `@onready` paths inside the
  scene**, never by path from outside the scene.
* **Groups** (`&"players"`, `&"breakers"`) are for finding many peers of a
  kind; the group name is a `const` on the class that owns it.
* **Generated geometry is built at load and never saved** into the `.tscn`
  (as `ShipGreybox` does), so the data stays the source of truth.

## 6. Signals and events

* **Signals up, calls down.** A node calls methods on its children and
  emits signals for its parent. Siblings talk through their common parent.
* **Name signals in the past tense** for things that happened
  (`state_changed`, `toggled`, `refused`), with typed parameters.
* **State, not events, drives what peers see.** A signal that reports a
  change of replicated state is fine; a signal that is the *only* record of
  something (for example "pressed" toggling a light) is not, because a late
  joiner or a peer that missed it goes out of sync (PR #6 finding 5).
* **No global event bus** for gameplay. If a cross-cutting need appears
  (for example achievements or audio cues), propose it with an ADR.

## 7. Network and authority model (1 to 4 players)

Built network-aware from M1, wired for real in M7 (PLAN ground rules).

| What | Authority | How it reaches others |
|---|---|---|
| Interactable state (breakers, valves, levers, hatches) | Server (peer 1, or the solo game) | `request()` → server validates (range, enabled) → `set_state()` → reliable RPC to all; visuals from state |
| Player movement and look | The player's own peer | Transform replication in M7 |
| Ship systems derived from interactables (power grid) | Nobody: computed from replicated state on every peer | — |
| Ship pose in the universe, system clock, countdown, landing timer | Server (planned, M2/M7) | Replicated state |
| Current star system | Server picks the seed (`Main` in M2, ADR 0010); every peer generates the same `StarSystem` from it | Seed replicated in M7 |
| Cargo, carried objects, Bio-Core | Server (planned, M4/M6/M7) | Replicated state |
| Who uses a console (`Console.state.user`) | Server | Interactable state, as above |
| Console screen content (star map destination, planner plan) | Server, in the domain node that owns that state (planned, #72/#73) | The screen sends a request; every peer's screen draws from the replicated state. Focus, cursor and scroll stay local (`CrtScreen` doc) |
| UI, camera, audio, local settings | Local peer only | Not replicated |

Rules:

1. **Every piece of shared state has exactly one owner**, written in the
   class's doc comment.
2. **Server-only code checks `multiplayer.is_server()` and fails loudly**:
   `push_error()` then `return`. Never `assert()`, which is stripped from
   release builds (PR #6 finding 10). **[checked]** for asserts.
3. **Clients request, the server decides.** A client never changes shared
   state directly, even for "obvious" actions.
4. **Solo is the same path.** Solo runs as the server with an offline peer,
   so every action goes through the server path that co-op uses.
5. **Feedback that the player who acted must see** (refusals, errors) is
   either replicated state or sent back to the requesting peer, not a
   server-only signal (PR #6 finding 4).
6. **Budgets:** network traffic stays within `docs/PERFORMANCE.md` §5.

## 8. Saving and persistence (direction, not built yet)

Saving arrives with M10 (the persistent ship). Until then these rules keep
it possible:

* The **server/host owns the save**; clients never write shared progress.
* Anything that must persist is **state on a node or a `Resource`**, keyed
  by stable `StringName` ids from `data/`, never by node path or instance id.
* Save data stores **ids and values, not scene trees**, so content and
  layout can change between versions. A save carries a format version.

## 9. Open questions (the GDD or PLAN doesn't settle them)

| # | Question | Needed by |
|---|---|---|
| A1 | Networking backend: Godot ENet vs Steam networking; host migration or "host leaves = session ends" (PLAN Q4) | ST2, M7 |
| A2 | ~~Where in-system flight physics lives~~ decided: its own `flight` module (ADR 0009, PR #11). | M2 |
| A3 | Floating origin for `ExteriorView` (the ship's universe position grows without bound) | M2 |
| A4 | Session/network service: an autoload (`Session`) or a node under `main`? | M7 |
| A5 | Save format (Resource `.tres` vs JSON), slots, cloud saves | M10 |
| A6 | How Landing Zones load: scene change, or a second world beside the ship | M3 |
| A7 | Whether a global event bus is ever justified (audio cues, achievements) | when it comes up |
| A8 | How game time is kept: one server-owned system clock that every system reads (rather than each counting its own chunks), and how fast travel's chunked costs and real-time play share the countdown (GDD §2 leaves this open) | M2 |
