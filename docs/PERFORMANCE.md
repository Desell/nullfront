# Performance Budgets

*Status: v2 (Dec 14, 2026). The PC target in §1 is **confirmed by Michael**; budgets re-derived for it. The numbers live in [`tools/perf/budgets.json`](../tools/perf/budgets.json); this file explains them. Change both in the same PR.*

The goal: never have to scale the game down late. Instead of a performance pass at the end (M11), every asset and scene has a budget from day one, CI fails a PR that goes over, and the profiler gives the same numbers to anyone who runs it. A budget can be raised, but only on purpose: in a PR that changes this file and says why.

Platforms: **PC first** (Windows, Linux). Mobile is out. PS5, Xbox and Switch are a maybe; they have their own optional tier in §8 and are not chosen here.

---

## 1. PC target (confirmed by Michael, Dec 14, 2026)

| | Minimum | Recommended |
|---|---|---|
| Resolution / rate | 1920×1080 at **30–60 fps**, Low/Medium settings | 1920×1080 or 2560×1440 at **60+ fps**, High settings (adds volumetric fog, SDFGI/VoxelGI in the ship, heavier storm particles) |
| GPU | NVIDIA GeForce GTX 1060 (6 GB) / AMD Radeon RX 580 (8 GB); Vulkan 1.2+ (Godot 4 Forward+) | NVIDIA GeForce RTX 3060 / AMD Radeon RX 6600 XT |
| CPU | Intel Core i5-8400 / AMD Ryzen 5 2600 | Intel Core i5-11400F / AMD Ryzen 5 5600 |
| RAM | 8 GB | 16 GB |
| Storage | 4 GB available | 6 GB available, SSD recommended (fast orbit-to-surface transitions) |
| OS | Windows 10 64-bit, or Linux (Ubuntu 22.04+ / SteamOS) | Windows 10/11 64-bit, or Linux |
| Network | Broadband, for 2–4 player co-op | Broadband |

Michael's spec mentions P2P/Steamworks co-op; the networking backend itself is still PLAN Open Question 4, and the network budgets in §5 hold either way.

**How we read "30–60 fps" on the minimum:**
* **Floor (gated):** p95 frame ≤ 33.3 ms and p99 ≤ 50 ms on the minimum PC at Low: 95% of frames at 30 fps or better, and no worse than 20 fps at p99. This is what `--gate-frame-time` fails on.
* **Aim (reported, not gated):** p95 ≤ 16.7 ms (60 fps) at Low on the minimum PC. The per-frame budgets below are sized for this aim, so the 30 fps floor is headroom for late content, not the plan. Missing the aim shows up as a note in the profiler report.
* **High-only effects** (volumetric fog, SDFGI/VoxelGI, extra storm particles) are recommended-spec features: never on at Low, and the game must read correctly without them (§8 "Cheap now").

### What changed from the first proposal (GTX 1660 → GTX 1060 / RX 580)
The first draft assumed a GTX 1660 / RX 5500 XT. The confirmed minimum GPU is a GTX 1060 6 GB (a 2016 Pascal card, roughly 10–15% slower than a 1660 in games) or an RX 580 8 GB (about the same speed as the 1060). The CPU, RAM and target resolution are unchanged, so only GPU-bound limits were re-derived, about 20% tighter:

| Budget | Was | Now | Why |
|---|---|---|---|
| Primitives drawn per frame (§5) | 1,500,000 | **1,200,000** | Vertex/raster cost on a slower GPU |
| Scene triangles, default (§4) | 1,000,000 | **800,000** | Same |
| Scene triangles, `scenes/ship/` and `scenes/exterior/` | 750,000 | **600,000** | Same |
| Particles alive, default / `scenes/exterior/` | 20,000 / 30,000 | **15,000 / 24,000** | Fill rate and overdraw are the 1060's weak spot |
| Transparent storm layers per pixel (§5) | ~4 | **~3** | Same |
| Shadowed omni/spot lights in view (§5) | 4 | **3** | Shadow passes are GPU-bound |
| Frame time gate (§5) | p95 16.7 ms / p99 25 ms | **p95 33.3 ms / p99 50 ms floor**, 16.7 ms aim | Matches the confirmed 30–60 fps |
| Install size (new, CI) | none | **≤ 3,500 MB** per build | Fits the 4 GB storage promise with ~500 MB for shader cache, saves and logs |

Kept on purpose: draw calls (1,500 per frame; CPU-bound, and the CPU did not change), physics and network budgets (CPU/connection-bound), per-asset budgets (the per-frame and per-scene limits are what bound the total), and video memory at 2.5 GB. Both minimum cards have 6–8 GB, so 2.5 GB is now generous, but it leaves room for the High-only effects and keeps Steam Deck and the console tier (§8) possible.

Open, not decided here: **Steam Deck** (PLAN Open Question 5). SteamOS is a supported OS on desktop-class hardware that meets the minimum, but the Deck's GPU is below this minimum, so it would need its own 800p/30 fps preset, much like the console tier in §8.

**Verifying it:** run the profiler (§6) with `--gate-frame-time` on a GTX 1060 or RX 580 machine (or the closest one available, noted in the report) and record the result in STATUS.md. CI gates only what is the same on every machine (§6).

---

## 2. Frame budget (aim: 60 fps at Low on minimum spec)

16.7 ms per frame, split so no one system can eat the rest. These are targets for the profiler's per-system timings, not CI gates. The 30 fps floor (33.3 ms) is the gate; this split is what we build to.

| CPU (main thread) | ms | GPU | ms |
|---|---|---|---|
| Game logic (scripts) | 3.0 | Opaque geometry | 6.0 |
| Physics (Jolt, 60 Hz) | 2.0 | Shadows | 2.5 |
| Networking / replication | 1.0 | The Nothing, particles, transparents | 2.5 |
| Render submission (culling, draw calls) | 5.0 | Post (tonemap, glow) + UI | 1.5 |
| Audio, streaming, other | 1.0 | | |
| **Headroom** | **4.7** | **Headroom** | **4.2** |

The GPU headroom grew from 3.7 to 4.2 ms (shadows cut from 3.0 to 2.5 ms) because a GTX 1060 runs the same work slower; the extra margin goes to the Pascal card, not to new content.

Memory at minimum spec: **video memory ≤ 2.5 GB** (well inside the 6–8 GB minimum cards), **static memory ≤ 4 GB** (fits 8 GB of RAM).

Loading and size: descent into a Landing Zone ≤ 20 s on an SSD (the GDD's descent transition can hide it; the minimum does not promise an SSD, so a hard drive may take longer). Chunk generation and streaming happen on worker threads, never as main-thread spikes (p99 frame ≤ 50 ms floor, aim ≤ 25 ms). For streaming, the stricter rule wins: a chunk load or generation hitch above 25 ms is a bug even when the p99 floor holds (ST1). Each exported build stays **≤ 3,500 MB** (apparent size, checked in CI), leaving about 500 MB of the 4 GB promise for the shader cache, saves and logs.

---

## 3. Per-asset budgets (one exported model)

Checked on export by `tools/blender/nullfront_export.py` (refuses to export) and in CI by `tools/godot/check_budgets.gd`. The budget is picked by the model's category prefix (docs/BLENDER_PIPELINE.md).

| Prefix | Triangles | Surfaces | Materials | Why |
|---|---|---|---|---|
| `ship_room_` room set piece | 30,000 | 24 | 24 | One unique, detailed interior (cabin, bridge, galley), built once and never repeated. Props are merged into one mesh per palette material, so surfaces stay at one per colour. Raised from the 6,000 / 12 / 8 kit limit (Dec 16, 2026) so a room can carry the detail in the target images; a room is a few draw calls and a few tens of thousands of triangles, far under the per-scene budget (§4). Listed before `ship_` because the first matching prefix wins. |
| `ship_` modular kit | 6,000 | 12 | 8 | Repeated hundreds of times, but identical pieces are instanced, so surfaces matter more than triangles: the scene budget (§4) is what limits how many fit. |
| `prop_` | 6,000 | 24 | 12 | Mostly one-off hero props (helm console) with moving child parts. |
| `crew_` | 8,000 | 12 | 8 | Up to 4 on screen, plus displays. |
| `equip_` | 3,000 | 8 | 6 | Held in first person, close to camera. |
| `terrain_` kit pieces | 5,000 | 4 | 4 | Rocks/cliffs scattered by the hundreds; use MultiMesh. |
| `world_` | 10,000 | 10 | 8 | Large set pieces (rig platforms, cranes); need LODs. |
| `fx_` | 1,500 | 2 | 2 | Storm debris, lightning meshes; many at once. |
| `test_` | 1,000 | 4 | 4 | Pipeline test assets. |
| anything else | 5,000 | 8 | 8 | |

* **Triangles** count every mesh in the file, children included.
* **Surfaces** are what costs: each mesh surface is one draw call, plus one more per shadow pass that sees it. A surface is one material on one mesh, so a prop with 4 child parts using 3 materials each is 12 surfaces. To cut surfaces, merge static children into one mesh and reuse fewer palette entries per part.
* **Materials** are palette entries (12 exist). The palette needs no textures, so every material is cheap; the limit is about surfaces, not memory.
* **Textures** (screens, decals, UI): largest side **1024 px**, **2048 px** under `assets/ui/`. Models use none.

The MVP kit in PR #5 fits: its largest are `prop_helm_console` (2,060 triangles, 19 of 24 surfaces) and `ship_door_2m` (12 of 12 surfaces, so a door is at its limit).

## 4. Per-scene budgets (everything in one scene)

`check_budgets.gd` instances every `.tscn` under `scenes/` and counts everything in it **before culling**: the worst case if all of it were on screen at once. Folder prefixes override the default (longest match wins).

| Scene | Triangles | Draw calls (est.) | Lights (shadowed) | Directional shadow | Rigid bodies | Physics bodies | Trimesh faces | Particles |
|---|---|---|---|---|---|---|---|---|
| default | 800,000 | 3,000 | 48 (6) | 1 | 200 | 1,500 | 200,000 | 15,000 |
| `scenes/ship/` (whole 4-room ship) | 600,000 | 2,500 | 40 (6) | 1 | 48 | 1,500 | 200,000 | 15,000 |
| `scenes/exterior/` (space view, The Nothing) | 600,000 | 2,000 | 16 (2) | 1 | 32 | 1,500 | 200,000 | 24,000 |
| `scenes/props/` (one interactable) | 20,000 | 40 | 4 (1) | 1 | 4 | 16 | 200,000 | 15,000 |

Unique materials ≤ 48 (32 in `scenes/exterior/`) and mesh instances ≤ 2,000 per scene. The two draw-call numbers measure different things: this static estimate counts every mesh surface once, while the rendered count (§5) adds depth and shadow passes and merges instances of a shared mesh. Trust the rendered count (§5) for what a frame costs; the static one is an early guard against heavy content that needs no renderer. The `scenes/ship/`, `scenes/exterior/` and `scenes/props/` rows apply as soon as M1 creates those folders. Landing Zones are procedural, so their static scene is small; they are held to the per-frame budgets (§5) by the profiler and the ST1 stress test (PLAN).

## 5. Per-frame budgets (what one frame draws)

Measured by `tools/godot/profile_scene.gd` while rendering. By default it turns the scene's camera 360° in place, so every direction from that spot is sampled; scenes with a scripted camera path use `--no-sweep` and their own path (ST1). These counts include every render pass (depth, shadows) and Godot's automatic instancing, so they are not comparable with the static draw-call estimate in §4, which counts mesh surfaces once.

| Counter | Budget | Gated in CI? |
|---|---|---|
| Draw calls (all passes, shadows included) | 1,500 | yes |
| Primitives (triangles) drawn | 1,200,000 | yes |
| Objects drawn | 3,000 | yes |
| Active physics bodies | 150 | yes |
| Nodes in the tree | 20,000 | yes |
| Frame time p95 / p99, 30 fps floor | 33.3 ms / 50 ms | only with `--gate-frame-time` on min spec |
| Frame time p95, 60 fps aim | 16.7 ms | never; reported as a note |
| Video memory | 2,500 MB | only with `--gate-frame-time` |
| Static memory | 4,000 MB | only with `--gate-frame-time` |

### Shadows
* One shadowed directional light (sun or storm light), 2 cascades on Low, 4 on High.
* At most 6 shadowed omni/spot lights per scene and 3 in view. Ship practical lights (cage lamps, string lights, panel glow) cast **no** shadows except a few key lamps per room.
* Small props (under ~0.5 m) and particles don't cast shadows. Positional shadow atlas 4096 on Low.

### Physics (Jolt)
* At most **200 rigid bodies saved in a scene** (48 in the ship, 32 in the space view) and at most **150 active (awake) bodies at once**, counting bodies spawned at run time. Sleeping bodies are nearly free; keep loot and cargo sleeping when strapped down.
* Ship and props collide with boxes and convex shapes; trimesh (concave) collision only for static terrain, ≤ 200,000 faces per scene.
* The main ship's flight (M2, docs/FLIGHT_MODEL.md) is its own fixed-step integrator, not a Jolt body: one step with a 260-rock field costs ~0.04 ms p99 (≈2% of the physics budget) and adds no physics bodies. Asteroids are sphere obstacles in a grid plus one MultiMesh, never physics bodies.
* *Proposal, to decide when The Nothing is built (M9):* storm debris lifted by updrafts (GDD §4) is visual (particles or shader motion), not physics bodies, unless a piece must be touchable. Hundreds of physics bodies would not fit the 150-active budget above.

### Space view and The Nothing (exterior)
The space outside the viewports and the bridge view while flying is where the storm, colliding asteroid belts and debris (GDD §4, "In Orbit") fill the screen, so it is likely the costliest view in the game. It gets its own scene budget (`scenes/exterior/`, §4) and must hold the same per-frame budgets (§5) with The Nothing at full size:
* The storm and debris are faceted meshes and particles, not volumetrics (PLAN risk table); The Nothing gets 2.5 ms of GPU (§2).
* Transparent overdraw: at most ~3 full-screen layers of transparent storm cloud at any pixel; particles ≤ 24,000 alive in the scene.
* Asteroids and debris use MultiMesh with visibility ranges; collisions between them are visual unless the ship can hit them.
* Proven by the ST3 stress test (PLAN) before M9 builds the real effect.

### Landing Zones (1.5–2 km²)
* Built from streamed chunks generated from a seed; only nearby chunks are loaded, distant ones use visibility ranges and LODs (Godot's automatic mesh LOD plus HLOD chunks).
* Rocks, crystals and debris use MultiMesh; each MultiMesh is one draw call per surface.
* Chunk size, load radius and LOD distances are set in M3 and must keep the per-frame budgets above. Proven by the ST1 stress test (PLAN).

### Network (4-player co-op)
Host-based co-op (PLAN M7). Budgets for a 4-player session in steady play:

| | Budget |
|---|---|
| Host upload, total | ≤ 384 kbps (≤ 128 kbps per client) |
| Each client upload | ≤ 64 kbps |
| Each client download | ≤ 128 kbps |
| Join or descent burst | ≤ 2 MB, once |
| Playable round-trip time | up to 150 ms |

* Procedural Landing Zones are sent as a **seed plus changes** (what was picked up or moved), never as geometry.
* Player movement replicates at up to 30 Hz with interpolation; slow state (clocks, valves, breakers, cargo straps) only on change.
* The profiler records each peer's sent/received kbps when a session is running; the ST2 stress test (PLAN) checks these numbers.

---

## 6. How the budgets are enforced

| Where | What | Fails on |
|---|---|---|
| Blender export (`nullfront_export.py`) | each root object: triangles, surfaces, materials | over the asset budget: nothing is exported |
| CI: `check_budgets.gd` | every `.glb`, `.tscn` and image under `assets/` and `scenes/` | any model, scene or texture over budget |
| CI: `tools/ci/profile_scenes.sh` | every scene listed under `profile_scenes` in `budgets.json`, rendered with software Vulkan (Xvfb + Mesa lavapipe) | draw calls, primitives, objects, active physics, nodes over the frame budgets |
| GUT: `test_performance_budgets.gd` | the checker itself, and that all committed content is within budget | |
| Reviewer (docs/WORKFLOW.md) | changes to rendering or scene content: profile on a real GPU, attach the report | frame time over budget on min spec, or a jump from the last report |

Commands:

```sh
# Static check (what CI runs); add paths to check only some files
godot --headless --path . -s res://tools/godot/check_budgets.gd
godot --headless --path . -s res://tools/godot/check_budgets.gd -- res://scenes/main.tscn

# Profile a scene on this machine (opens a window; vsync is turned off)
godot --path . -s res://tools/godot/profile_scene.gd -- --scene=res://scenes/main.tscn
# On the min-spec PC, also gate frame time and memory
godot --path . -s res://tools/godot/profile_scene.gd -- --scene=res://scenes/main.tscn --gate-frame-time
# Options: --frames=600 --warmup=120 --out=<path> --no-sweep --no-gate

# What CI runs for the profiled scenes (needs Xvfb and Vulkan on Linux)
tools/ci/profile_scenes.sh perf-reports

# CPU cost of the ship's flight model per physics tick, against the 2.0 ms physics budget
godot --headless --path . -s res://tools/godot/bench_flight.gd
godot --headless --path . -s res://tools/godot/bench_flight.gd -- --rocks=3000   # denser field
```

The profiler prints a summary and writes a JSON report (default `user://perf/<scene>.json`; CI uploads them as the `perf-reports` artifact): frame time avg/p50/p95/p99/max, render CPU and GPU time, script and physics time, peak draw calls, primitives, objects, video and static memory, active physics bodies, nodes, and network kbps.

**Every new playable scene is added to `profile_scenes`** in `budgets.json` in the PR that creates it (the ship in M1, Landing Zone test scenes in M3).

### When something is over budget
1. Optimize first: merge static child meshes, use fewer materials per part, turn off shadows on small things, use MultiMesh, add LODs or visibility ranges, sleep physics bodies.
2. If the budget is wrong, raise it in `budgets.json` **and** this file in the same PR, with the reason. The reviewer checks that every budget change is deliberate.
3. To skip one file (rare), add it to `exempt` in `budgets.json` with the reason.

### Limits of the checks
* The static check sees what is saved in a scene, not what scripts create at run time (the M0 test bay builds its swatches in code). The profiler sees both.
* Frame time and memory from CI (software rendering) are meaningless and only reported. Real frame time needs a real GPU: the reviewer's profiling run and, once it exists, the min-spec machine.
* Draw calls in CI are counted at 1920×1080 with the project's default settings; quality presets (M11) must be profiled separately.

---

## 7. Design choices that keep performance cheap (already in place)

* Flat-shaded palette materials with no textures (Appendix A): tiny VRAM use, few shader variants.
* Forward+ renderer, Jolt physics (STATUS key decisions).
* Decoupled interior/exterior (GDD §3): the ship interior is a small, static scene; the moving universe outside is a separate, cheap scene seen through viewports.
* Discrete Landing Zones instead of full planets (GDD §5 cut): bounded size.

---

## 8. Optional console tier (not chosen)

PS5, Xbox and Switch are a *maybe*. Nothing here commits to them. This section says what they would cost, and which cheap habits keep the door open.

### Godot on consoles today
* Godot has **no official console export** in its public builds: console SDKs are under NDA, so exports come from middleware or porting studios. Today that is W4 Games' middleware (Switch, Xbox Series X|S, PS5), other providers' console middleware, or a porting house (Lone Wolf Technology, Pineapple Works, RAWRLAB Games and others listed by the Godot Foundation, which also notes the list is not a quality guarantee).
* On Dec 4, 2026, W4 Games donated its console porting technology to the Godot Foundation. The Foundation plans to roll it out **free of charge to developers licensed by each console maker, sometime in 2027**: PS5 and Xbox Series X|S first, Switch in progress.
* Either way, shipping on a console still needs: a developer account approved by Sony, Microsoft or Nintendo; dev kits; passing their certification; their online services for co-op (accounts, invites, voice/chat rules, possibly cross-play); age ratings; and per-platform testing and patching. That is real time and money even when the engine port is free.

### What each console would mean for budgets (rough estimates)

| Tier | Frame rate | Budget vs. PC minimum | Notes |
|---|---|---|---|
| PS5 / Xbox Series X | 60 fps | well above the PC minimum (GTX 1060 / RX 580) | Fine with the PC budgets. |
| Xbox Series S | 60 fps at lower resolution | around the PC minimum, with less memory | Xbox requires Series S support for Series X games; it is the Xbox floor. |
| Switch 2 | 30–60 fps | roughly half the PC per-frame budgets | Listed by the Godot Foundation; renderer support to confirm with the middleware. |
| **Switch (original)** | 30 fps, ~720p docked, lower handheld | roughly a quarter: ~400 draw calls, ~300k triangles in view, ~2.5 GB total memory, 512 px textures, no shadowed positional lights | **The tightest floor by far**: a 2017 mobile chip with 4 GB shared memory. Very likely needs a lighter renderer (Mobile/Compatibility class) and its own LODs. 1.5–2 km² Landing Zones and 4-player co-op would be the hardest parts. |

These numbers are not in `budgets.json` and nothing checks them. If a console is chosen, add it as a second tier in `budgets.json` and gate it in CI the same way.

### Cheap now, expensive later (recommended regardless)
These cost little today and keep Steam Deck and consoles possible without choosing them:
1. The core look never depends on Forward+-only effects (SDFGI, SSIL, SSR, volumetric fog). Use them only as optional extras on High.
2. Every system has a quality knob (LOD distance, shadow count, particle count) wired to presets, not hard-coded numbers.
3. Full gamepad parity (the input map already binds every gameplay action to a gamepad; only the debug keys are keyboard-only).
4. Networking not tied to one platform's services (PLAN Open Question 4: ENet vs Steam).
5. Memory stays within the PC minimum (§2), which is also roughly what Series S allows.

### What committing to a console later would cost
Porting and certification work per platform, dev kits and approvals, platform online services and possibly cross-play for co-op, and, for original Switch, a separate lower-quality content tier (LODs, smaller Landing Zone draw distance, simpler storm effects) that has to be built and tested alongside the PC version. That is why it is an open question, not a default.

---

Sources: [Godot console support](https://godotengine.org/consoles/index.html) · [Godot Foundation: W4 Games console porting donation (Dec 4, 2026)](https://godotengine.org/article/godot-foundation-receives-donation-of-console-porting-technology-from-w4-games) · [Steam survey: 16 GB GPUs and 8-core CPUs most common](https://www.tomshardware.com/pc-components/16gb-gpus-and-8-core-cpus-officially-become-the-most-popular-configs-on-steam-latest-hardware-survey-shows-modern-gamings-growing-hunger-for-more-resources) · [Steam survey: RTX 5070 top GPU](https://www.guru3d.com/story/steam-hardware-survey-shows-rtx-5070-as-its-most-common-gpu/)
