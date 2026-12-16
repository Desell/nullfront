# QA and Testing Strategy

*Status: Draft v1 (Dec 14, 2026), owned by the QA lead (role in `docs/PROCESS.md` §1 once PR #40 merges). This is the single source for what gets tested, where, when, by whom, and what "tested" means for a PR or a milestone. Test-writing style rules (names, seeds, server entry points) live in `docs/CODING_STANDARDS.md` §8 (PR #42); this file does not repeat them.*

Goal: catch problems in the PR that causes them, not at the end. Testing
starts with the first line of a milestone (a test for its "done when"), runs
on every PR, runs longer every night, and gates each milestone.

---

## 1. What went wrong so far, and the rule each one taught

Taken from the independent reviews of PRs #3 to #7 and from PR #11.

| What happened (PR, finding) | Pattern | Rule now |
|---|---|---|
| `profile_scenes.sh` exited 0 when it couldn't read the scene list; images that didn't import as textures were skipped silently (#7, 2 and 3); `tee` without pipefail hid a crash (#3, 7) | A gate that passes when it should fail | Every check gets a test that makes it **fail** on bad input (§9). A check that finds nothing to check is an error. |
| The pause menu didn't stop the player (#6, 1); the jump-lever hazard frame was built at the console's feet (#5, 1) | Found only because a reviewer drove the game or looked at a render | The bot and monkey drive the real game on every PR (§4); the reviewer still plays it. |
| A "walking surface" test only checked the lowest point (#5, 3) | A test whose name claims more than it asserts | Review test names against their asserts (§9, `CODING_STANDARDS.md` §8). |
| Profiler reports were packed into the release builds (#7, 1) | What ships was never looked at | Nightly exports the Linux build and boots it (§5). |
| Refusal feedback only on the host; string lights toggled by event, not state (#6, 4 and 5) | Co-op bugs that solo play can't show | Network-aware tests now (§2, layer 5); real multi-peer tests at ST2/M7. |
| Documented Blender step didn't work; corridor clearances in the doc didn't match the mesh (#3, 1; #5, 2) | Docs that were never run | A command in a doc is run by CI or by the reviewer; numbers in docs come from a test or a measurement. |
| Flight benchmark found a NaN blow-up on violent hits (#11) | Edge cases only a long, varied run finds | Seeded monkey runs and the "finite values" invariant (§4); long runs nightly. |
| Missing `.uid` for a new test (#5, 4) | Generated files forgotten | Developer checklist (`docs/WORKFLOW.md`, PR #42). |

---

## 2. Test layers

| # | Layer | What it proves | Tool | Lives in |
|---|---|---|---|---|
| 1 | **Unit** | Pure logic: flight model, time/fuel math, refinery yields, point budgets, layout rules | GUT 9.7.1 | `tests/unit/test_<subject>.gd` |
| 2 | **Scene and integration** | Real scenes wired together: interactables → power grid → lamps; helm → flight → exterior; HUD reads state | GUT with `add_child_autofree(main)` | `tests/unit/` |
| 3 | **Deterministic physics and flight** | Same input, same result: fixed 60 Hz tick, seeded RNG, flight model bit-identical over a scripted flight (PR #11), procedural generation "same seed, same zone" by hash | GUT | `tests/unit/` |
| 4 | **Bot scenarios and monkey** | The game is playable end to end: a scripted crew member walks, uses controls and flies through the real main scene; seeded random play finds stuck spots, script errors and broken invariants | `tools/godot/qa/` (§4) | `tests/scenarios/*.json`, `tests/replays/` |
| 5 | **Multiplayer (headless)** | Co-op: server authority, late join gets current state, no desync under latency and loss, disconnects handled | Now: GUT calling server entry points with peer ids (`CODING_STANDARDS.md` §8). ST2/M7: host + 3 headless client processes over ENet with bots, Linux `tc netem` on loopback for 150 ms RTT and 2 % loss in CI | `tests/net/` (ST2) |
| 6 | **Save and load** | Persistence survives: round trip, versioned format with migration, committed old saves still load, interrupted writes don't corrupt | GUT with fixture saves | `tests/fixtures/saves/` (M10; earlier if anything persists) |
| 7 | **UI and input** | Every action on keyboard/mouse and gamepad; prompts from bindings; menus and console focus reachable by gamepad only; UX checklist items that can be automated | GUT, `Input.parse_input_event` (`test_gamepad_paths.gd`), the UX review checklist in `docs/WORKFLOW.md` | `tests/unit/` |
| 8 | **Content validation** | Assets and data are valid: naming, scale, palette, budgets, every data resource and scene loads, ids are set and unique per type, scenarios are well-formed | Blender tests, `check_budgets.gd`, `test_content_integrity.gd`, `test_qa_harness.gd` | `tools/blender/tests/`, `tests/unit/` |
| 9 | **Performance regression** | Budgets hold: static budgets per asset and scene, render counters per frame, flight-step cost | `check_budgets.gd`, `profile_scene.gd` (`docs/PERFORMANCE.md` §6); `bench_flight.gd` from PR #11 | `tools/perf/budgets.json` |
| 10 | **Build smoke** | The exported game boots without errors | Export + boot (nightly) | `.github/workflows/nightly.yml` |
| 11 | **Human playtest** | Feel, readability, tension, motion comfort, real-GPU frame time | People (Michael, testers) with a script (§8.2) | Playtest notes as issues |

**Coverage expectations.** We don't measure line coverage: there is no
maintained GDScript coverage tool for Godot 4.8 that we rely on, and a
percentage says little about a game. Coverage is behaviour-based instead:

* every milestone's "done when" is an automated test or scenario (§11);
* every public function of a pure-logic class (layer 1) has at least one test, and every rule in its data (limits, clamps, costs) has a boundary test;
* every interactable kind, every RPC handler and every `Resource` schema has a test;
* every fixed bug has a regression test (§7.3);
* every check and gate has a test that makes it fail (§1).

---

## 3. What runs when

| | Every PR (CI, ~minutes) | Nightly (`nightly.yml`) | By hand |
|---|---|---|---|
| GUT unit, scene, determinism, input, content tests | ✅ full suite | ✅ three times (flake hunt) | while iterating: only what changed |
| Blender pipeline tests, LFS, palette drift, CI tool tests (`tools/ci/tests/`) | ✅ | — (PR CI covers them) | when assets or tools change |
| Bot scenarios | ✅ those tagged `ci`, `--fail-on-skip` | ✅ all, `--fail-on-skip` | `tools/godot/qa/play.gd` |
| Monkey | ✅ 90 s, seed 1 | ✅ 600 s × seeds 1, 2 and a new seed each night | any seed to reproduce |
| Static budgets, render counters | ✅ | ✅ longer profiling (600 frames) | reviewer on affected scenes |
| Real-GPU frame time | — | — | min-spec PC at stress tests and milestone ends (`docs/PERFORMANCE.md`) |
| Multiplayer, latency and loss | network-aware unit tests | ST2/M7: multi-process soak | 2+ people over the internet at M7 |
| Save/load fixtures | ✅ (from M10) | ✅ | — |
| Export | ✅ builds | ✅ builds **and boots** Linux | Windows boot by a person at milestone ends |
| Human playtest | — | — | each milestone end (§10) and the vertical slice |

A PR is never blocked on nightly. A nightly failure shows in the Actions tab
and GitHub's failure email (`docs/REPO.md` §3); the QA lead files it as a bug
the next day (§7).

---

## 4. The QA harness (`tools/godot/qa/`)

A scripted crew member that plays the real game, the same way a person does.
It never sets game state directly unless a step says so.

| Part | Does |
|---|---|
| `QaBot` (`qa_bot.gd`) | Walks to a point (`walk_to`), routes through the ship's doorways using the layout as a map (`route_to`), looks at a control and presses use (`use`, with hold and alt), and from M2 takes the helm, flies with stick input and leaves (`take_helm`, `fly`, `leave_helm`), and uses a console and leaves it with the leave key (`use_console`, `tap_action`, `leave_console`). Every mode that takes the controls has enter and leave hooks (CODING_STANDARDS §8). Hooks from later milestones are looked up by name, so it runs on any build. |
| `QaScenario` (`qa_scenario.gd`) | Plays a scenario file step by step (format in the file header): `walk_to`, `use`, `look`, `wait`, `expect` (call a method or read a property, compare with `eq`/`ne`/`gt`/`lt`/`approx`), `expect_all_rooms_visited`, the helm steps, the console steps (`use_console`, `leave_console`), `replay`, `teleport` (setup only), `pause` / `resume` (press the pause key) and `hold_input` (raw on-foot input, no destination). A scenario whose `requires` names a hook the build lacks is **skipped**, so tests for a milestone can be written before it lands. |
| `QaMonkey` (`qa_monkey.gd`) | Seeded random play: mashes movement, sprint, crouch, jump and look, taps and holds use/alt, walks to random controls and uses them, flies random rounds at the helm, mashes a console's screen and leaves it whenever a use lands it in console focus, and pauses now and then (on foot and mid-flight) while it keeps mashing. Same seed, same run on the same build, so the seed is the repro. |
| `QaWatch` (`qa_watch.gd`) | Invariants every physics tick: the interior never moves (GDD §3), positions stay finite, the player stays inside the ship's spaces and above the deck, and **pause stops movement and flight input**: while the bot has paused with the pause key, the player only slows down (never keeps speed or speeds up), doesn't jump or change crouch, and the helm passes no thrust, rotation or full stop to the ship and doesn't flip flight assist (#61). The watch only reads; it never calls a method that changes game state. |
| `QaInputConflicts` (`qa_input_conflicts.gd`) | No two actions read in the same input context share a key (modifiers ignored: Godot fires an E action on Shift+E), mouse button, pad button or stick direction. Contexts (on foot, helm, console, plus global actions) are data in `input_contexts.json`; every action in `project.godot`'s `[input]` section must be in one, so a new action can't skip the check. Whoever makes code read an action in another context updates the file. Run by `tests/unit/test_input_conflicts.gd` (#61). |
| `QaErrorLog` (`qa_error_log.gd`) | Catches every engine and script error from before the main scene loads until after it is freed, so errors in any `_ready()` and on teardown count; any error fails the run. |
| `QaReplay` (`qa_replay.gd`) | Records a person's (or a bot's) input tick by tick and plays it back through the same controller. Replays are tick-exact from spawn on the same build. |
| `play.gd` | The command-line runner: fresh main scene per run, JSON report, exit 1 on any failure. **Nothing selected is a failure**: a `--scenarios` path with no scenario files, a `--tag` that matches none, or no runs at all. Invalid scenarios (unknown step or hook, no steps) fail instead of skipping. A watchdog ends a hung run with exit 3 after `--watchdog` real (wall-clock) seconds, default 1800. Its own exit codes are tested in `test_qa_play_cli.gd`. |

```sh
# every scenario plus a 2-minute monkey run, headless, as fast as the CPU allows
godot --headless --fixed-fps 60 --path . -s res://tools/godot/qa/play.gd -- \
    --scenarios res://tests/scenarios --monkey 120 --seeds 1,2,3 --report /tmp/qa/report.json
# reproduce a nightly monkey failure: its seed is in the report
godot --headless --fixed-fps 60 --path . -s res://tools/godot/qa/play.gd -- --monkey 600 --seeds 4711
# record your own play in a window (quit with F10), then add a {"do": "replay"} step
godot --path . -s res://tools/godot/qa/play.gd -- --record tests/replays/my_bug.json
```

**Skips.** A scenario skips when the build lacks a hook it `requires`. With
`--fail-on-skip` (CI and nightly) a skip **fails**, unless the scenario sets
`"may_skip": true` with a `may_skip_why`. Only a scenario written ahead of
its milestone may set it, and **the PR that lands the hook deletes the
flag** (done for `m2_helm_flight.json` when M2 merged). From then on, renaming the hook
fails CI instead of turning the scenario into a silent skip. Allowed skips
still show as ⚠️ in the test report.

`--fixed-fps 60` makes Godot step exactly 1/60 s per frame without waiting
for the clock, so runs are fast and use the real physics step.
`--time-scale` also speeds a run up but lengthens each physics step, which
changes what is being tested; don't use it to make a test pass.

**Limits.** The bot walks straight lines between doorways; props in a room
can block it (scenarios fail on that on purpose, the monkey sidesteps).
Replays capture on-foot input; flight input is added to the format when the
M2 helm merges. Real gamepad paths are tested with input events (layer 7),
not through the bot, which feeds `PlayerInput` directly.
The pause invariant checks movement, jump, crouch and flight input. It
doesn't check look (the bot turns by setting the view directly, so it can't
show mouse or stick look leaking through a pause) or use/alt (#6 finding 1
had both); replays don't record the pause key.

**Input events in bot steps.** A step that sends an input event (`pause`)
flushes it (`Input.flush_buffered_events()`) before it reports or checks its
effect: a parsed event otherwise waits for the next frame, which can be
several physics ticks away on a slow machine.

---

## 5. Nightly

The `qa` job in `.github/workflows/nightly.yml` (the repo's one nightly
workflow, 03:41 UTC and on demand; `docs/REPO.md` §3): GUT three times
(flaky tests are listed), every scenario with `--fail-on-skip`, monkey runs
(600 game seconds × 3 seeds, one seed new each night), scene profiling with
600 frames, and a Linux export that is booted headless. It only reads the
repo. Reports are in the `nightly-qa-reports` artifact for 30 days; a
failure shows in the Actions tab and GitHub's email, and the QA lead files
the bug (§7.2).

---

## 6. Test reports in PRs

CI writes GUT results as JUnit, the bot runs as JSON and the profiler as
JSON, and `tools/ci/test_report.py` turns them into one Markdown report in
the Godot job's summary: a verdict line (failing / incomplete / passed), GUT
pass/fail with failed tests and the slowest three, every bot run with game
time, spaces visited and controls used (allowed skips marked ⚠️), and the
render counters per profiled scene. Anything that did not run says "not
run", never "pass"; a truncated or unreadable results file is reported as a
failure.

The separate `test-report` job posts it as **one PR comment** that each push
updates (marker `<!-- nullfront-test-report -->`), titled with the PR's head
commit. It holds the only write token (`pull-requests: write`, listed in
`docs/REPO.md` §3) and never runs PR code. When the path filter skips the
Godot job (a docs-only push), it marks the old comment **stale** instead.
PRs from forks get the job summary only.

---

## 7. Bugs

### 7.1 Severity

Same three levels as review findings (`docs/WORKFLOW.md`) and the bug form
(`.github/ISSUE_TEMPLATE/bug.yml`, PR #40):

| Severity | Means | Examples | Fix by |
|---|---|---|---|
| **high** | Blocks play, a milestone, or trust in the gates | crash; script error in normal play; softlock or stuck spot; data or save loss; co-op desync; a gate that passes when it should fail; a cut feature shipped; can't complete the "done when" | Before anything else merges into that area; a high bug on `main` is fixed or reverted first |
| **medium** | Wrong behaviour with a workaround, or a quality bar missed | feedback missing for a refusal; gamepad can't reach a control; budget exceeded; flaky test; wrong numbers in a doc that code relies on | Before the milestone is called done |
| **low** | Cosmetic or minor | text style, a small visual glitch, log noise | When convenient; may roll to M11 polish |

### 7.2 Triage

1. Every bug is a GitHub issue (`type:bug` plus an `area:*` label, `docs/PROCESS.md` §4.1), from the bug form. A bot or nightly finding includes the **repro**: scenario name, monkey seed or replay file, commit, and the report excerpt (violation, error line, position). Nightly failures are filed by the QA lead with `type:bug` and `area:tooling` (or the area that broke).
2. The QA lead triages new bugs daily: confirms the repro (or labels it `status:needs-repro`), sets severity and area, links the milestone, and closes duplicates.
3. Severity is about player impact and trust, not effort. When unsure between two levels, pick the higher and say why.
4. A bug in an open PR is a review finding on that PR, not an issue.

### 7.3 Regression rule

**Every fixed bug gets an automated test that fails before the fix and
passes after it**, in the same PR as the fix: a GUT test where the bug is in
logic or a scene, or a scenario (or replay) in `tests/scenarios/` when it
needs the whole game. The PR names the test. The only exception is a bug no
automated test can see (for example a visual only a person can judge): then
the PR says why and adds the check to the milestone's playtest script.

Flaky tests are bugs (medium). They are fixed or reported, never retried
until green, skipped or weakened.

---

## 8. QA agent roles

Three roles under the QA lead. Each is a fresh session that is briefed for
one task, like every other agent here (`docs/WORKFLOW.md`, `docs/PROCESS.md`).

### 8.1 Test writer

Writes the tests for a milestone's "done when" **before or alongside** the
feature, so the developer builds against a failing (or skipped) test.

* **When:** at the start of each milestone, and for any backlog item whose acceptance criteria can be automated.
* **Inputs:** the milestone in `docs/PLAN.md`, its row in §11, the GDD sections it cites, `docs/CODING_STANDARDS.md` §8, the current hooks in code.
* **Outputs:** one PR with GUT tests and scenarios. Tests for code that doesn't exist yet are written so they **skip** with a clear message (`requires` in a scenario, `pending()` in GUT) rather than fail, and are named after the behaviour. Open questions found while writing go into the PR body and §12.
* **Must not:** write or change game code; invent design the GDD leaves open (the test asserts what is decided, and the gap is listed); weaken or delete an existing test; review or merge its own PR.
* **Flow:** normal PR flow; the reviewer checks that each test asserts what its name says and fails for the right reason.

### 8.2 Exploratory playtester

Plays the build to find what the tests don't cover, and reports defects.

* **When:** after a feature PR merges, after a nightly failure, and at each milestone end.
* **Inputs:** the current `main` (or a PR branch when asked), §11's list for the milestone, recent nightly reports.
* **How:** runs the monkey with fresh seeds and longer durations, writes short ad-hoc scenarios that poke at the feature's edges (spam a control, use it while moving, leave mid-hold, walk into it, do things out of order), runs the game in a window and records replays of anything odd, and takes screenshots for visual checks.
* **Outputs:** one issue per defect (bug form, with seed/scenario/replay as the repro and a suggested severity), plus a short session note: what was covered, what wasn't, and how long. Reproducible scenarios worth keeping go into a PR as new scenarios (tagged `ci` if fast).
* **Must not:** fix the bugs it finds (in the same session), change game code, change test thresholds, or file design opinions as bugs (those go to Michael as questions).

### 8.3 Release gate

Decides whether a milestone (or the vertical slice) is done, using §10.

* **When:** when a milestone's last item is in review.
* **Inputs:** §10, the milestone's "done when", CI and the last three nightly runs, the open bug list, the human playtest notes.
* **Outputs:** one gate report (an issue comment on the milestone issue): each checklist line with evidence (run link, report, screenshot) and pass/fail, the list of open bugs by severity, and a verdict: **pass**, **pass with listed follow-ups** (medium/low only), or **fail** with what must change.
* **Must not:** merge or approve PRs, waive a high bug, or change the "done when"; only Michael changes scope.

### How they fit the PR flow

```
milestone starts ─► test writer PR (failing/skipped "done when" tests) ─► review ─► merge (PROCESS §5)
                    developer PRs (make them pass; every bug fix adds its regression test) ─► review ─► merge
merged ─► nightly + exploratory playtester ─► bug issues ─► triage (QA lead) ─► developer PRs
last item in review ─► release gate report ─► Michael decides
```

---

## 9. Definition of done: tests (every PR)

The one checklist for tests. `docs/WORKFLOW.md` links here; don't copy it.

- [ ] New behaviour has a test at the right layer (§2), named for the behaviour, asserting what its name says.
- [ ] A bug fix adds a test that failed before the fix (§7.3), named in the PR body.
- [ ] A new check, gate or tool has a test that makes it **fail** on bad input, not only pass on good.
- [ ] A new player-facing control or flow is covered by a scenario step or GUT test through the real scene, and works with a gamepad (layer 7).
- [ ] If the change touches a milestone's "done when", its scenario or test still passes, or is updated with the reason.
- [ ] New data (`Resource`) types load in `test_content_integrity.gd`'s scan (which also checks that ids are set and unique), and their rules have boundary tests.
- [ ] A scenario written ahead of its hook sets `may_skip`; the PR that lands the hook deletes it.
- [ ] Randomness is seeded; no `wait_seconds()` where a frame count works; no test depends on another's order.
- [ ] Server-side rules are tested through the server entry point with a peer id, including a refused request.
- [ ] CI is green, including the bot runs; the test report comment shows no "not run" for something the PR touched.
- [ ] No test was skipped, weakened, or deleted to get green.

---

## 10. Release gate checklist (milestone end)

- [ ] The "done when" in `docs/PLAN.md` passes as an automated test or scenario on `main`, and a person has also played it.
- [ ] Every item in the milestone's row in §11 has its test, or a listed reason why not.
- [ ] CI is green on `main`; the last three nightly runs are green, or each failure is triaged with an issue.
- [ ] No open **high** bugs in the milestone; open mediums are listed with an owner.
- [ ] Solo-viable: one person completes the milestone's loop.
- [ ] Performance: static and render budgets green; real-GPU frame time measured on the min-spec PC (or the closest machine, noted) for the scenes the milestone adds (`docs/PERFORMANCE.md`).
- [ ] Exported Linux build boots (nightly); Windows build booted by a person.
- [ ] Gamepad-only play through the milestone's new controls.
- [ ] GDD guardrails: no cut feature, hard-surface only, purple only for The Nothing.
- [ ] `docs/STATUS.md` says the milestone is done, with the gate report linked.

---

## 11. What each milestone needs tested

✅ exists · ◐ partly · ○ to write. "Done when" tests come first.

| Milestone | Must be tested | Layers | Now |
|---|---|---|---|
| **M0** Foundations | Blender export validation and refusals; test cube byte check; palette JSON ↔ materials; import plugin applies palette; budgets fail on over-budget content; boot smoke; exports build | 1, 8, 9, 10 | ✅ (exported build boot: nightly) |
| **M1** Ship & movement | "Done when" walkthrough; walk/sprint/crouch/jump/ladder; hatches; each interactable kind incl. range and peer refusals; breakers → circuits → lamps; pause stops input; interior never moves; exterior camera mirrors the player; layout rules; gamepad movement | 1, 2, 4, 7 | ✅ `test_m1_walkthrough.gd`, `m1_tour.json`, monkey; ◐ late-join state (M7) |
| **ST1** Landing Zone scale | Same seed → same zone (hash); chunk streaming never blocks the main thread; scripted path within budgets | 3, 9 | ○ |
| **ST2** 4-player network | Host + 3 bot clients, 150 ms RTT, 2 % loss, 10 min: per-peer kbps within budget, state hashes equal on all peers at checkpoints | 5, 9 | ○ builds the layer-5 harness |
| **ST3** The Nothing (space) | Scripted path within budgets; overdraw and particle limits recorded | 9 | ○ |
| **M2** Bridge & flight | Flight model unit tests and bit-identical replay (in PR #11); helm one pilot, server-authoritative; fuel; collisions; `m2_helm_flight.json` (runs on every PR). Still to come: system countdown, fast-travel chunk costs, scans, star map, planner screen, emergency jump, prior system removed from the map; console focus with gamepad; "done when" scenario (arrive, scan 2, travel, jump before zero) | 1, 2, 3, 4, 7 | ◐ |
| **M3** Landing Zone | Descent commit (10/15/20 min) consumes time/fuel; extraction timer; die at zero; pickup/carry; corner HUD values; landing-site checks (rules open, §12); zone generation deterministic; stays in bounds; "done when" scenario | 1, 2, 3, 4, 9 | ○ |
| **M4** Refinery & currencies | Item schema validation (only the 4 currencies); refine yields from purity; strap-down holds loot during flight; fuel pays for the jump; no 5th currency | 1, 2, 4, 8 | ○ |
| **M5** Ship systems & home | Breaker trips from events; diagnosis cues fire (sound + light); repair costs Alloys; galley buff is positive-only and measurable; bunks | 1, 2, 4, 7 | ○ |
| **M6** Death & recovery | Downed → stabilise; death drops Bio-Core; haul to pod costs Biomass + time; solo Recall Drone once per run; second solo death (open, §12) | 1, 2, 4, 5 | ○ |
| **M7** Co-op | Lobby/join; replication of players, interactables, cargo, Bio-Core; late join gets current state; shared clocks agree; host leaves rule; 4-bot soak with latency/loss | 5, 4, 9 | ○ |
| **M8** Merits & Flaws | Point budget can't be exceeded (boundary tests); flaw categories limited to the GDD's four; effects measurable; loadout terminal with gamepad; no class locks | 1, 2, 7, 8 | ○ |
| **M9** The Nothing | Pressure ramps in the last 25 %; the steering hook (from #11) responds to proximity, with the rules from PLAN Q12 once decided; flashing within limits (UX §3.4); budgets on min-spec | 1, 2, 9, 11 | ○ |
| **M10** Expedition & meta | Save/load round trip, versioned saves, old fixtures load; scars persist; sidegrades are lateral (no stat increase); Archive persists | 1, 6, 8 | ○ |
| **M11** Content & polish | Every biome generates and passes the bot in-bounds run; every item and asset passes content validation; full expedition soak; accessibility checklist; no placeholder assets | 4, 8, 9, 11 | ○ |

---

## 12. Open questions (testing depends on them)

The GDD leaves these open; tests assert only what is decided and list these
gaps instead of guessing.

1. **Network backend and host migration** (PLAN Q4): ENet vs Steam changes the ST2 harness; "host leaves = session ends" vs migration changes M7's tests.
2. **Fast travel vs real time** (GDD §2): which actions offer fast travel and how both share the countdown; needed for M2's time tests.
3. **Caught by The Nothing** (PLAN Q12): how steering degrades, what "near" means, escape costs, what losing the ship means.
4. **Second solo death** (PLAN Q13).
5. **Landing-site rules and cargo limits** for main ship vs drop ship (PLAN Q14).
6. **Saves:** when the game saves, whether a run can be resumed mid-system, and who owns the save in co-op. M10 tests depend on it; nothing persists yet.
7. **Determinism across machines:** server authority doesn't need lockstep, so cross-machine replays are compared with tolerances, not bit-for-bit. Confirm no feature (replays, ghost runs) needs more.
8. **Min-spec test machine:** a real min-spec PC (or closest) is needed for frame-time gates (PR #41 is re-deriving the target).
9. **Human playtesters:** who plays at milestone ends, and with which hardware (incl. a gamepad and Steam Deck, which is still open).
10. **Code coverage tooling:** none chosen (§2); revisit if a maintained GDScript coverage tool appears.
