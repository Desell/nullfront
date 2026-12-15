# Project Nullfront — Project Plan

*Status: Draft v1 (Dec 14, 2026) · Source of truth for design: [`docs/GDD.md`](GDD.md) · Art: GDD Appendix A + `docs/art/`*

Low poly, first-person, 1–4 player co-op space sim in Godot. Solo-viable from day one. This plan orders the build, defines a vertical slice, and lists risks and open questions. It does not change the design; where the GDD is silent, the gap is listed under [Open Questions](#6-open-questions).

---

## 1. Ground Rules (apply to every milestone)

* **Respect the cuts (GDD §5).** No full-sphere planets, no character classes, no hunger/sleep death spirals, no extra hull sizes, no vertical stat creep, no supernatural flaws, no crafting trees or extra currencies.
* **Hard-surface only.** Ship, props, terrain, suits. No organic creature sculpting.
* **Faceted low poly, flat-shaded** per Appendix A. Purple/violet is reserved for The Nothing and void effects.
* **Network-aware from M1.** Even before co-op lands (M7), every interactable and every piece of game state has one clear owner (server-authoritative), so multiplayer is wiring, not a rewrite.
* **Solo-viable at every milestone.** Each milestone is playable by one person before it is called done.
* **Data-driven content.** Items, biomes, planets, merits/flaws and modules are Godot `Resource` files, not hard-coded, so content can be added without code changes.

---

## 2. Milestones (build order)

Legend: **Scope** · **Deliverables** · **Depends on** · **Done when**

### M0 — Foundations & Pipeline
* **Scope:** Godot project, repo layout, Blender → Godot asset pipeline, flat-shaded material standard, CI.
* **Deliverables:** Godot 4.x project (version pinned); folder conventions (`scenes/`, `systems/`, `assets/`, `data/`); flat-shading shader + palette materials from Appendix A; Blender export script (glTF) with naming/scale conventions; unit test framework (e.g. GUT) and a headless CI job that imports, runs tests and exports a build.
* **Depends on:** —
* **Done when:** A test cube modeled in Blender is exported by script, appears flat-shaded in Godot in the correct palette, and CI is green on a PR.

### M1 — Ship Interior & First-Person Movement
* **Scope:** The one iconic 4-room ship as a greybox, player controller, interaction framework, decoupled interior/exterior.
* **Deliverables:** Greybox of Bridge, Engineering & Reactor Bay, Quarters & Galley, Airlock/Cargo/Armory connected by corridors; first-person controller (walk, crouch, ladders/hatches); generic **interactable** system (press, hold, pull lever, turn valve, flip breaker) built server-authoritative; interior scene that stays stable while an exterior "universe" scene moves around viewports.
* **Depends on:** M0
* **Done when:** A player walks all 4 rooms, flips a breaker and pulls a lever, and the stars visibly move past the viewports while the interior never jitters.
* **Note — main ship + drop ship (proposed, pending GDD update in #1):** Keep the docking/launch point for a drop ship in mind when laying out the Airlock/Cargo bay greybox. Not built in M1.

### Early stress tests (performance, see `docs/PERFORMANCE.md`)
Three throwaway test scenes that prove the riskiest scale early, before content is built on top of it. Both use placeholder faceted geometry and are profiled with `tools/godot/profile_scene.gd`; their numbers become the settings M3, M7 and M9 build on. If either misses its budget, the fix (smaller chunks, fewer bodies, lower tick rate) is decided then, not after the content exists.

#### ST1 — Landing Zone Scale Stress Test
* **Scope:** Can a 2 km² faceted Landing Zone hold the frame budget on minimum spec?
* **Deliverables:** Test scene `scenes/stress/landing_zone_stress.tscn` (in `profile_scenes`): a 2 km² zone of placeholder faceted terrain chunks generated from a seed and streamed around a scripted fly-through/walk path; MultiMesh rocks and crystals at a plausible density; 150 active physics bodies spawned at run time (the scene budget counts saved bodies; the profiler counts active ones); one shadowed directional light plus 3 shadowed lamps in view (ship floodlights; the §5 limit); a placeholder late-window storm sky and particle debris. Profiler reports from CI and from a real GPU.
* **Depends on:** M0. Can run in parallel with M1/M2.
* **Done when:** Within every per-frame budget in `docs/PERFORMANCE.md` §5 at the worst point of the path, p95 ≤ 16.7 ms (the 60 fps aim) and never below the 30 fps floor (p95 ≤ 33.3 ms, p99 ≤ 50 ms) on a GTX 1060 / RX 580 minimum-spec PC (or the closest machine available, noted in the report), no streaming hitch above 25 ms, and chunk size, load radius and LOD distances recorded in PERFORMANCE.md for M3.

#### ST2 — 4-Player Co-op Network Stress Test
* **Scope:** Can host-based co-op carry 4 players within the network budget?
* **Deliverables:** Test scene/script that starts one host and 3 headless bot clients (ENet, Godot high-level multiplayer) in the M1 greybox; bots walk, flip breakers, pull levers and carry a physics object around; simulated 150 ms round trip and 2% packet loss; per-peer kbps from the profiler and a desync check (positions, interactable states and the carried object agree on all peers).
* **Depends on:** M1 (server-authoritative interactables). Before M7.
* **Done when:** 10 minutes with 4 peers stays within the network budgets in `docs/PERFORMANCE.md` §5 (host ≤ 384 kbps up, each client ≤ 64 kbps up / 128 kbps down) with no desync, and the host's frame time stays within budget. Uses ENet; if Steam networking is chosen (Open Question 4), re-run it.

#### ST3 — The Nothing at Full Size (Space View)
* **Scope:** Can the space view hold the frame budget when The Nothing fills it?
* **Deliverables:** Test scene `scenes/stress/nothing_space_stress.tscn` (in `profile_scenes`): the bridge viewports looking out at a placeholder faceted storm front at full size, with layered transparent cloud meshes, silent lightning flashes, MultiMesh asteroid belts and debris; the camera (or the ship) moves along a scripted path toward and away from it. Profiler reports from CI and from a real GPU.
* **Depends on:** M0, and the interior/exterior split from M1. Before M9.
* **Done when:** Within every per-frame budget in `docs/PERFORMANCE.md` §5 and the `scenes/exterior/` scene budget (§4) at the worst point of the path, The Nothing's GPU cost ≤ 2.5 ms on the minimum-spec PC (or the closest machine, noted), and the overdraw and particle limits for M9 recorded in PERFORMANCE.md.

### M2 — Bridge: Flight, Star Map & Time/Fuel Planner
* **Scope:** Orbital phase (GDD Phase 1 & 3): real-time flight in the system, with chunked time costs for fast travel.
* **Deliverables:** Helm controls (physical levers/switch banks) for real-time flight within the system, plus fast travel between planets that costs fixed time chunks (GDD §2, Real Time by Default); holo star map; **system countdown** to The Nothing; Time & Fuel Planner screen (diegetic, green/teal CRT) showing chunk costs for travel, scan, repair; long-range scan of planets/anomalies; emergency jump lever; jump to next system after a short real-time spool-up (one-directional, prior system removed from map).
* **Depends on:** M1
* **Done when:** Solo player arrives in a generated system, scans 2+ planets, travels between them, watches time and fuel drop by fixed chunks, and jumps out before the countdown hits zero. *(Decided Dec 15, 2026: in M2 the countdown reaching zero ends the run with a placeholder "ship lost" screen; the real rules for being caught by The Nothing come in M9, Open Question 12.)*

### M3 — Planetary Landing Zone Prototype
* **Scope:** Phase 2 for **one** biome (recommend Ice or Volcanic first).
* **Deliverables:** Descent commitment UI (choose 10/15/20 min window); orbital descent transition (loading-friendly); procedural Landing Zone at target size 1.5–2 km² with chunked streaming; ship landed with ramp; real-time extraction timer; minimal corner HUD (health, O₂, timer); 3–5 named biome items with pickup and carry; lethal extraction failure when the timer expires.
* **Depends on:** M2 (commit uses system time/fuel), M1 (ramp/airlock), ST1 (zone scale settings)
* **Done when:** Player commits a window, descends, explores a ~1.5 km² zone at target frame rate (`docs/PERFORMANCE.md`, settings from ST1), picks up items, and either makes it back up the ramp before zero or dies at zero.
* **Note — main ship + drop ship (proposed, pending GDD update in #1):** Two ways down. The **main ship** needs a large, flat site but can haul more cargo; the **drop ship** lands almost anywhere but carries less and is more exposed to extreme weather. If adopted, M3 should prototype landing-site validation (slope/space checks) for both, and the commit UI should show the tradeoff. Rules and numbers are open (Open Question 14).

### M4 — Refinery, Cargo & the 4 Currencies
* **Scope:** Turn finds into **Jump Fuel, Alloys/Scrap, Organic Biomass, Archive Data/Relics**. Nothing else.
* **Deliverables:** Item `Resource` schema (name, lore flavor, biome, purity, target currency); physical cargo grid with strap-down of loot and unstable artifacts; refinery machine; currency HUD on ship screens; currency sinks wired: fuel → travel/descent/jump, alloys → repairs, biomass → galley/pod (stubbed until M5/M6), data → archive (stub until M10).
* **Depends on:** M3
* **Done when:** Items hauled from the surface are strapped in, refined, and the resulting fuel actually pays for the next jump.

### M5 — Ship Systems & Home
* **Scope:** "The Ship is Home" pillar: tactile mastery and comfort buffs.
* **Deliverables:** Power routing with physical breakers; fuel/coolant valves; thruster calibration; failures triggered by events/damage with audio/visual diagnostic cues (no spreadsheet UI); repair with Alloys; Galley cooking for expedition buffs (positive only, per cut); bunks for recovery buffs; Archive Terminal and ship logbook (shell).
* **Depends on:** M1, M4
* **Done when:** A breaker trips mid-transit, the player diagnoses it by sound/lights, fixes it in Engineering, and a cooked meal gives a measurable buff on the next landing.

### M6 — Death, Downed State & Bio-Core Recovery
* **Scope:** Downed → stabilize → death → Bio-Core haul → Reconstitution Pod.
* **Deliverables:** Downed state with teammate stabilization; full death drops a heavy carryable **Bio-Core**; Reconstitution Pod in Engineering (costs Biomass + a system-time chunk); solo **Emergency Recall Drone** (one per run).
* **Depends on:** M3, M4, M5
* **Done when:** Solo: player dies on the surface, uses the Recall Drone once, and is reconstituted. *(What a second solo death in the same run means is undecided; see Open Question 13.)* Logic paths for teammate haul pass unit tests (fully proven in M7).

### M7 — Multiplayer Co-op (1–4)
* **Scope:** Host-based co-op over Godot's high-level multiplayer.
* **Deliverables:** Lobby/join flow; replicated player controllers, interactables, cargo, carried objects (Bio-Core); shared system clock and landing timer; host migration or clear "host leaves = session ends" rule; streamlined solo bridge controls retained.
* **Depends on:** M1–M6 (built network-aware since M1), ST2 (network budget proven)
* **Done when:** 4 players complete a full system loop (plan → land → haul → refine → fix a breaker → revive one player via Bio-Core → jump) over the internet with no desync of the clock, cargo or Bio-Core.

### M8 — Merits & Flaws + Equipment Loadouts
* **Scope:** Point-buy traits and gear-driven roles. No classes.
* **Deliverables:** Merit/Flaw `Resource` set (flaws limited to sensory, physical stamina, equipment handling, environmental vulnerability); balanced point budget; loadout terminal in Armory; equipment lockers (mining tool, scanner, med tool, cutter, etc.); suit silhouettes/colors reflect loadout (per `docs/art/12`).
* **Depends on:** M7 (replication), M5 (armory)
* **Done when:** Two players pick different merits/flaws and gear, the effects are visible in play (e.g. bad hearing muffles audio cues, heavy lifter carries Bio-Core faster), and the point budget can't be exceeded.

### M9 — The Nothing: Visuals & Pressure
* **Scope:** The storm as a force of nature, in orbit and on surfaces.
* **Deliverables:** Orbit: spiral void-cloud tempest on the system horizon, outer planets consumed first, asteroid collisions, silent magenta-violet lightning, previous systems erased from the star map. Surface (late window): sky shifts to bruise-purple/black, gravity updrafts lift debris, lightning severs comms. Performance-budgeted low poly shaders and particles.
* **Depends on:** M2, M3
* **Done when:** Watching the last 25% of a system timer or a landing window is unmistakably dangerous with no UI, and it holds target frame rate on min-spec.
* **Note — Nothing-pressure flight (direction in GDD §3, details open in Open Question 12):** When The Nothing is near, the ship gets gradually harder to steer until it is torn apart; a skilled pilot can still escape at a cost (ship damage, lost resources). Escaping is real-time flying, not a quick-time event (GDD §2, Real Time by Default), so it needs the real-time in-system flight from M2. How control degrades and the costs are not set; prototype with tunable data, no fixed numbers.

### M10 — Expedition Structure & Meta-Progression
* **Scope:** 6–8 sector runs, persistent ship, lateral unlocks, lore.
* **Deliverables:** Run structure toward a narrative goal; save/persistence of the ship between expeditions; permanent battle scars (visual hull/interior damage that persists); lateral **sidegrade modules** in swappable bays (hazard hulls, scanners, utility rigs; no raw stat boosts); Archive/Lore knowledge that persists and changes what players understand, not their stats; Star Command transmissions as Archive Data sinks.
* **Depends on:** M4, M5, M9
* **Done when:** A crew finishes an expedition, starts the next one with the same scarred ship, swaps in a sidegrade that opens a new option (not a bigger number), and finds Archive entries from the last run still there.

### M11 — Content Build-out & Polish
* **Scope:** Fill out what the slice proved.
* **Deliverables:** All four biomes (ice, volcanic, ocean, desert/wasteland); full named-item roster; anomaly and remnant set; sector/system variety; audio pass; onboarding; performance and accessibility pass.
* **Depends on:** M3–M10
* **Done when:** A full expedition can be played start to finish across all biomes without placeholder assets.

---

## 3. Vertical Slice Target

**Goal:** Prove the core loop and the tone in one system, solo and 2-player.

| In the slice | Out of the slice |
|---|---|
| Final-quality low poly ship, all 4 rooms | Meta-progression (M10) |
| One star system with countdown, 3 planets, star map + Time/Fuel Planner | More than one biome |
| One Landing Zone biome (Ice or Volcanic), 10/15/20 min windows | Full Merits & Flaws system |
| 5–8 named items refining into all 4 currencies | 3–4 player co-op hardening |
| One breaker/valve failure + galley buff | Sidegrade modules |
| Downed, Bio-Core haul, Reconstitution Pod, Recall Drone | Full Star Command / lore arc |
| A taste of Merits & Flaws (2 merits + 2 flaws) | |
| The Nothing on the horizon and in the late-window sky (first pass) | |
| 2-player online co-op | |

**Reached after:** M0–M6 complete, M7 at 2 players, a thin cut of M8 and a first pass of M9.

**Slice is done when:** A first-time pair of players, given no explanation, completes a system (plan, land, haul, refine, fix, revive, jump) in 30–45 minutes and says the storm made them nervous.

---

## 4. Assets: Who Makes What

All assets follow the guardrails: hard-surface, faceted low poly, flat-shaded, Appendix A palette.

### Blender (hard-surface low poly, scripted where possible)
* **Ship:** modular hull kit (blocky hull, twin engine nacelles), drop ship (if adopted), 4 room kits, corridors, hatches with hazard bands, viewports, battle-scar damage variants, sidegrade module bays.
* **Ship props:** breaker walls, gauges, valves, pipes, levers, switch banks, holo-table base, teal reactor core, Reconstitution Pod, bunks with netting, galley, Archive Terminal, lockers, cargo grid and strap points, crates, floodlights, cage lamps.
* **Crew:** fully suited, helmeted hard-surface suits in the four loadout silhouettes (no faces, no organic bodies).
* **Equipment:** mining tool, scanner, cutter, med tool, Bio-Core, Recall Drone.
* **World kits:** faceted terrain chunks, rocks, glaciers and ice crystals, basalt and lava seams, ocean rig platforms and cranes, wasteland debris, purple void crystals (void-only), planets, asteroids, storm debris.

### Claude Code
* **All game code (GDScript):** controllers, interactables, time/fuel model, procedural Landing Zones, refinery, death/recovery, networking, save system, merits/flaws, meta-progression.
* **Shaders & VFX:** flat-shading material, low poly water swells, faceted storm clouds, lightning, debris updrafts, sky shift.
* **Diegetic UI:** green/teal CRT screens (star map, planner, diagnostics, loadout sheet), minimal corner HUD.
* **Data:** item, biome, planet, merit/flaw and module `Resource` files.
* **Blender Python scripts:** procedural greeble/panel generators, modular kit builders, batch export to glTF, naming and scale validation.
* **Tooling:** tests, CI, build export, debug tools (time skip, spawn item, force failure).

### Not produced by either (needs a person or other tools)
* Organic creatures or sculpted characters (also cut by guardrail).
* Sound effects, music and voice.
* Final concept art beyond the existing `docs/art/` set.
* Playtesting, feel tuning and balance sign-off.

---

## 5. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Multiplayer retrofitted late | Rewrite of every system | Server-authoritative interactables from M1; ST2 4-player network stress test after M1; 2-player smoke test from M3 onward |
| Decoupled interior/exterior + physics on a moving ship | Jitter, desync, motion sickness | Prove in M1 before building rooms in detail |
| 1.5–2 km² procedural zones on min-spec | Frame rate, load times | Budgets and the confirmed min-spec (GTX 1060 / RX 580) in `docs/PERFORMANCE.md`; ST1 stress test before M3; chunk streaming and LOD in M3 |
| Solo on a 4-room ship | Too much running between rooms | Streamlined solo bridge controls; test solo at every milestone |
| The Nothing VFX cost | Frame drops at the most important moment | Low poly mesh-based clouds over volumetrics; `scenes/exterior/` budget and ST3 stress test before M9 |
| Time-budget balance | Too generous = no tension; too tight = frustrating | Tunable data; debug time-skip; playtest from M2 |
| AI-assisted asset consistency | Mismatched style | Shared palette materials, kit scripts and Appendix A as checklist in review |
| Having to scale the game down late for performance | Cut content or looks late | Budgets in CI on every PR and profiling in review from M0 (`docs/PERFORMANCE.md`); ST1–ST3 early |
| Scope (12 milestones, many systems) | Slip | Vertical slice first; anything not in the slice can be deferred |

---

## 6. Open Questions

1. **GDD section numbering mismatch.** `CLAUDE.md` cites "Section 5 (AI-First Production Guardrails)" and "Section 6 (Scope Guardrails)", but `GDD.md` has no AI-First Production Guardrails section, and Scope Guardrails is Section 5. *Decided (Dec 15, 2026, Michael):* CLAUDE.md now cites GDD Section 5 (Scope Guardrails) and Appendix A (Hard-Surface Only); no new GDD section.
2. **Appendix A status.** Art Direction is in PR #1, not yet merged. This plan assumes it lands.
3. **Godot version and renderer.** Which 4.x release to pin, and Forward+ vs Mobile vs Compatibility renderer (affects min-spec)?
4. **Networking backend.** Godot ENet with direct/relay connections, or Steam networking? Host migration needed?
5. **Target platforms and min-spec.** PC first; mobile out; PS5/Xbox/Switch a maybe (optional tier, `docs/PERFORMANCE.md` §8). *Decided (Dec 14, 2026, Michael):* minimum GTX 1060 6 GB / RX 580 8 GB, i5-8400 / Ryzen 5 2600, 8 GB RAM, 4 GB disk, 1080p at 30–60 fps on Low/Medium; recommended RTX 3060 / RX 6600 XT at 1080p/1440p 60+ fps on High (`docs/PERFORMANCE.md` §1). Still open: Steam Deck, and any console tier.
6. **Combat.** Leaning slower-paced first-person shooter (GDD §4, Combat design direction, Dec 14, 2026); not decided. Still open: whether there is combat at all, and against what (drones, hazards, machines; creatures can't be organic), weapons and pacing.
7. **Vehicles.** `docs/art/05` shows a rover in the cargo bay; the GDD doesn't mention vehicles. In scope?
8. **Character animation.** Suited crew need rigs and animations for co-op visibility. Who produces these, and how far does "hard-surface only" stretch for suits?
9. **Star Command.** Mentioned only as an Archive Data sink. Is it a narrative layer, a quest giver, or both?
10. **Expedition goal.** What is the "climactic narrative goal" at the end of 6–8 sectors?
11. **Team, budget and timeline.** Needed to turn milestone order into dates.
12. **Caught by The Nothing.** Direction set (GDD §3, Nothing Proximity Steering): near the storm the ship gets gradually harder to steer until it is torn to pieces, and a skilled pilot can escape at a cost (ship damage, lost resources). Decided (Dec 14, 2026, Michael): the escape is real-time flying, not a quick-time event; chunked time costs apply only to fast travel, and everything else, including flying within a system, can be done in real time (GDD §2). Still open: how control degrades, what "near" means, the escape costs, how this ties to the countdown, and what losing the ship means for the run ("without full resets"). *Decided (Dec 15, 2026, Michael): deferred to M9; until then the countdown reaching zero ends the run with a placeholder screen.*
13. **Solo death limits.** Solo players get one Emergency Recall Drone per run. What happens on a second solo death: run over, ship-side penalty, or something else?
14. **Main ship + drop ship landing tradeoff.** Proposed direction: main ship needs more space and flat ground but carries more; drop ship lands almost anywhere but carries less and is more weather-prone. Open: landing-site rules (max slope, footprint, how sites are shown), cargo capacity of each, how weather affects the drop ship, whether the drop ship counts against the GDD §5 cut "Multiple Ship Hull Sizes" (it's a second vehicle, not a second hull for the home ship), and whether it replaces the rover in `docs/art/05` (Question 7).
