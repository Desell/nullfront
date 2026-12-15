# UX: Interaction, Input, Accessibility and Screen Flows

*Status: Draft v1 (Dec 14, 2026) · Design source of truth: [`docs/GDD.md`](GDD.md) · Visual rules: [`docs/BRANDING.md`](BRANDING.md) · Build order: [`docs/PLAN.md`](PLAN.md)*

How Nullfront feels to operate: how players learn the ship by touch, how
every screen is reached with a mouse or a gamepad, how the game stays
readable for everyone, and what each screen holds. It is a design guide for
whoever builds UI, not a new game design: where the GDD is silent, the gap is
listed under [Open questions](#7-open-questions) instead of being decided here.

Every UI pull request is checked against the [UX review checklist](#8-ux-review-checklist)
(also in `docs/WORKFLOW.md`).

**Words used here.** *Diegetic*: exists in the game world (a screen on the
helm, a lamp on a breaker). *HUD*: drawn over the 3D view. *Menu*: a full
screen outside the world (main menu, settings). *Focus*: the one control a
keyboard or gamepad will act on. *Interactable*: an object the player can
use (`systems/interaction/`).

---

## 1. Interaction principles

### 1.1 The world is the interface

The GDD's first pillar is a ship you learn "by feel" (GDD §1), and Appendix A
asks for "diegetic in-world screens first". So information lives in this
order, and moves down the list only when the one above can't carry it:

| Layer | What it is | Holds | Examples |
|---|---|---|---|
| **L0 World** | Props, lights, sound, diegetic screens | Ship state, planning, loadouts, logs | Breaker lamps, the Time & Fuel Planner screen, a hissing valve, the storm in the window |
| **L1 Focus** | Reticle, interaction prompt, hold bar, centre of the screen | What the player is about to touch | `[E] Flip  Breaker: Galley lights  [on]` |
| **L2 Corner HUD** | Small corner elements | Only what a suited body would show on a visor | On the surface: health, O₂, extraction timer (Appendix A) |
| **L3 Menus** | Full screens, outside the world | Things that aren't in the fiction | Main menu, lobby, settings, pause |

Rules:

* **Ship state is never a HUD element.** Power, fuel, coolant and the system
  countdown are read off the ship (gauges, lamps, the planner), not from a
  corner overlay. On board the corner HUD is empty unless a body stat
  matters (see 1.2). This is what makes mastery possible.
* **Every diegetic signal has a sound, and every sound that carries meaning
  has a visual.** A breaker trip clacks *and* its lamp goes dark *and* the
  room lights drop. This keeps the ship learnable by feel and makes it
  accessible (section 3.2).
* **Surface HUD stays in the corners** (Appendix A, `docs/art/11`): health,
  O₂, timer. Nothing in the middle third of the screen except the reticle,
  prompt and hold bar.
* **Menus are for things outside the fiction** (settings, joining a game).
  If an action exists on the ship (loadout, logbook, planning), it is done on
  the ship, at its terminal, not from a menu.

### 1.2 Readable under stress

The tense moments are the surface window and The Nothing closing in. Those
are exactly when players have the least attention to spare.

* **One urgent thing at a time.** Alerts have a priority order:
  **critical** (red) > **caution** (orange) > **information** (cyan/teal) >
  ambient. Only the highest active level gets motion or sound; the rest wait
  or stay quiet.
* **Never colour alone.** Every state has at least two of: colour, shape or
  icon, a word, a sound, position. Caution and critical are hard to tell
  apart by hue (section 3.1), so they also differ in shape and sound.
* **Big, fixed-position numbers for timers.** The extraction timer and the
  system countdown are always in the same place, always in the same format
  (section 1.7), large enough to read in a glance while moving.
* **Change, not state, draws the eye.** A steady value is calm; a value that
  just crossed a threshold pulses once and plays a sound. No looping blink
  for something the player already knows (it becomes noise and is a
  photosensitivity risk, section 3.4).
* **The storm explains itself.** Purple and violet only ever mean The
  Nothing (Appendix A, BRANDING). Late-window danger is shown by the sky and
  the world first (PLAN M9: "unmistakably dangerous with no UI"); the HUD
  only confirms it.
* **Body stats appear when they matter.** On board, health and O₂ are hidden;
  they fade in when they change or drop below a threshold, and always show on
  the surface.

### 1.3 Interactables and prompts

M1 already has the model: a ray from the eyes finds the nearest interactable
in range (`interact_range`, 2.5 m by default), the centre dot brightens, and
the prompt reads `[E] Flip  Breaker: Galley lights  [on]`
(`systems/ui/hud.gd`). The rules below extend it.

* **Prompt format, always:** `[input] Verb  Name  [state]`, plus
  `[alt input] Alt verb` when the object has a second action. The input
  glyph comes from the **active device** (keyboard key or gamepad button,
  section 2.1) and from the player's own bindings. M1 shows keyboard keys
  only: gamepad glyphs are a gap to close before M2 ships more controls.
* **Highlight the target, not everything.** Only the focused interactable is
  marked (reticle change plus a subtle highlight on the object). No glow on
  every usable thing in the room: the ship should look like a ship, and
  players learn where the controls are.
* **Hold actions show a hold bar** under the prompt, filling at the speed of
  the hold. Releasing early cancels with no effect.
* **Refusals are explained in the world first.** If a control can't be used
  (no power, locked, someone else is using it), it gives physical feedback
  (a dull clunk, the lever stops short, a red lamp) *and* the prompt says why
  in one or two words: `[E] Pull  Drive lever  [no power]`. Never a silent
  failure. (M1's "no power" refusal is server-only today; STATUS Next item 4
  makes it replicated.)
* **Co-op:** a control in use by someone else shows their name in the state
  slot (`[in use: Ana]`). Hold actions by two players are not combined unless
  a design calls for it.
* **Reach:** prompts appear only inside the server's use range, so a prompt
  never offers what the server will refuse.

### 1.4 Using diegetic screens (console focus)

The Time & Fuel Planner, star map, loadout terminal and logbook are screens
in the world, but they hold more than one button. Built in M2 (#71;
`Console`, `ConsoleScreen` and `CrtScreen` in `systems/interaction/`):

1. Look at the screen: prompt `[E] Use  Time & Fuel Planner`.
2. Use it: the camera eases to face the screen (≤ 0.3 s, instant with
   reduced motion), movement stops, and a cursor or gamepad focus appears
   **on the screen itself**. The screen stays in the world: crewmates see
   who is using it and the shared state it shows (a picked destination, a
   plan), which is ship state owned by the server. The user's focus and
   cursor are their own and are not shown to others.
3. **Back** is F / B (the same keys as leaving the helm): it goes back one
   level on the screen (closes a sub-panel, cancels a confirmation,
   `CrtScreen.back()`), and from the screen's top level it leaves the
   console. The screen's Leave button leaves at any time. Esc stays pause,
   as at the helm.
   Movement input (W A S D, left stick, arrow keys, D-pad) navigates the
   screen while in console focus, so it never leaves the console by
   accident. Nothing on a console traps the player: leaving is never refused,
   even out of range. Inside console focus, Interact acts as Confirm. With
   the mouse, the cursor is free and clicks the control it points at on the
   glass.

Rules:

* The screen's controls follow menu navigation (section 2.4): every
  control is reachable by mouse, keyboard and gamepad.
* **Physical controls stay physical.** Levers, switches and breakers next to
  a screen are used in the world, not through the console cursor.
* **Text on diegetic screens is sized for the focused view.** At 1080p the
  smallest text must meet section 3.3 when the camera is in console focus.
  From a normal standing distance a screen only needs its headline and
  colour state to be readable.
* While a player is in console focus the world keeps running (co-op can't
  pause the world, as in M1's pause, `hud.gd`). Their corner HUD stays
  visible on the surface.

### 1.5 Minimal text

* **Names from the GDD, nouns first, short.** "Time & Fuel Planner",
  "Reconstitution Pod", "Bio-Core", "Jump Fuel". One name per thing,
  everywhere (prompt, screen, logbook, tutorial). Until a glossary exists, the
  GDD's names are the reference; start a glossary when UI strings are added
  in bulk.
* **Labels ≤ 3 words, prompts ≤ 6 words** before the state.
* **Numbers carry units** (`15u`, `4h`, `62%`); don't spell out what the
  unit says.
* **Sentences only where the fiction speaks:** logbook, Archive entries,
  Star Command transmissions, item lore flavour (GDD §4).
* **All player-facing text is a translatable string** (Godot `tr()`), with
  room to grow ~30 % for other languages. Which languages ship is open.

### 1.6 Consistent verbs

One action, one verb, everywhere. A new verb needs a reason in its PR.

| Verb | Means | Input | Example |
|---|---|---|---|
| **Use** | Enter console focus, or use a device with one obvious function | interact | Use Time & Fuel Planner |
| **Press** | Momentary button | interact | Press Hatch button |
| **Flip** | Two-state switch or breaker | interact | Flip Breaker: Galley lights |
| **Pull / Push** | Lever, shows the direction it will move | interact | Pull Drive lever |
| **Open / Close** | Hatches, valves, lockers; valves use interact to open, interact_alt to close (M1) | interact / interact_alt | Open Coolant valve |
| **Hold** | Input mode, not a verb: shown as a hold bar plus the real verb | hold interact | Hold [E] Switch on Floodlights |
| **Pick up / Drop** | Carryable loot, Bio-Core | interact / interact_alt | Pick up Bio-Core |
| **Strap / Release** | Cargo grid strap points (M4) | interact | Strap Cryo-Quartz |
| **Stabilize** | Downed crewmate (M6) | hold interact | Stabilize Ana |
| **Climb** | Ladders | movement | — |

M1's floodlight switch uses "Hold" as its verb; with this table it reads
`[Hold E] Switch on  Floodlights`. M1's hatches use `Use`
(`systems/ship/hatch.gd`); with this table they read `Open` / `Close`. Fix
both when those props are next touched.

### 1.7 Time on screen

Time is the core resource (GDD §2), so it is always written the same way.

| Clock | Format | Where | Notes |
|---|---|---|---|
| System countdown (to The Nothing) | `32:14:00` (system hours:min:sec) | Planner, helm, star map | Matches `docs/art/02` |
| Fast-travel chunk costs | `4h` | Planner, star map labels | Shown before committing, next to fuel: `4h · 15u` |
| Landing window, while choosing | `15 MIN` | Planner | Real-time minutes |
| Extraction timer, on the surface | `14:32` (min:sec), last minute `0:59.8` | Corner HUD, drop ship / ship ramp displays | Largest HUD number |

* **Real time by default** (GDD §2): in-system flying, surface work and the
  storm closing in run in real time. Chunked costs appear **only on fast
  travel** choices, always as a preview before the player commits. How the
  two share the system countdown is open (Q1).
* **Thresholds are colour + word + sound:** e.g. caution at 25 % remaining,
  critical at the last minute. Numbers are tuning data, not UX decisions.
* Never show a time cost the player can't see the consequence of: when a
  choice spends time, the preview shows the countdown *after* the choice.

### 1.8 Feedback

* Every accepted input gets feedback within 100 ms (sound, motion or light),
  even when the server answer takes longer: the local feedback says "input
  received", the world change says "done".
* Confirm only what can't be undone: committing a landing window, jumping
  out of a system, leaving a game, overwriting a loadout. Confirmations name
  the cost (`Jump: −40u fuel. System lost.`) and default focus to the safe
  option.
* No quick-time events (GDD §2, Real Time by Default). No button mashing.

---

## 2. Controls and input

### 2.1 Devices

* **PC first** (STATUS key decisions): keyboard and mouse, and gamepad
  (Xbox and PlayStation layouts, through Godot's joypad mapping and Steam
  Input where present). Every action in the game is possible with either,
  start to finish.
* **Hot-swap:** the last device used is the active one. Prompts and glyphs
  switch immediately, without a setting. Mouse movement over a menu doesn't
  steal focus from a gamepad user unless they click.
* **Glyph sets:** keyboard keys (from the player's layout, as `hud.gd` does
  with physical keys), Xbox, PlayStation. The set follows the connected pad;
  players can override it in settings.
* Steam Deck is still open (STATUS Q2). The rules here (pad-complete, text
  scale, no hover-only UI) keep it possible.

### 2.2 Default bindings

M1's input map (README, `project.godot`) stays. Additions proposed for the
next milestones are marked; final defaults are set when each feature lands.

| Action | Keyboard / mouse | Gamepad | Status |
|---|---|---|---|
| Move | W A S D | Left stick | M1 |
| Look | Mouse | Right stick | M1 |
| Jump | Space | A / Cross | M1 |
| Crouch | Ctrl or C | B / Circle | M1 |
| Sprint | Shift | Left stick click | M1 |
| Interact (hold for hold controls) | E or left click | X / Square | M1 |
| Interact alt | F or right click | Y / Triangle | M1 |
| Flashlight | L | D-pad up | M1 |
| Pause | Esc | Start / Options | M1 |
| UI confirm | Enter, Space, left click | A / Cross | proposed |
| UI back (menus) | Esc, right click | B / Circle | proposed |
| Leave console | F | B / Circle | M2 (Esc stays pause, like the helm) |
| UI previous / next tab | Q / R or mouse | LB / RB | proposed |
| Show controls overlay | F1 (hold) | View / Share (hold) | proposed |
| Take the helm | Interact at the helm | Interact | M2 |
| Leave the helm | F | B / Circle | M2 (Esc stays pause) |
| Thrust forward / back | W / S | Left stick up / down | M2 |
| Strafe | A / D | Left stick left / right | M2 |
| Thrust up / down | Space / Ctrl | RT / LT | M2 |
| Pitch / yaw | Mouse (virtual stick) or arrow keys | Right stick | M2 |
| Roll | Q / E | LB / RB | M2 |
| Flight assist on / off | Z | Right stick click | M2 |
| Full stop (assist) | X | D-pad down | M2 |
| Reset ship (dev only) | F9 | — | M2, dev |

Gamepad B is both "crouch" in play and "back" in menus and console focus;
the context never overlaps (no crouching while in a menu), so this is the
platform convention, not a conflict.

Flight controls (M2) are in the table above (details in
`docs/FLIGHT_MODEL.md`). The helm is left with F on keyboard because Esc is
pause; on gamepad it is B, the same as leaving a console. Any combat input
(undecided, GDD §4) is added with its feature and follows these rules.

### 2.3 Rebinding and options

* **Every action is rebindable**, separately for keyboard/mouse and gamepad,
  including UI actions. Rebinding is done in Settings → Controls (wireframe
  4.4), by selecting the action and pressing the new input.
* **Conflicts are shown, not silently allowed:** the screen names the action
  that already uses the input and offers Swap or Cancel.
* **Reset** per action and for all. Keys are stored by physical position
  (as in M1), and shown with the player's keyboard layout.
* **Hold or toggle** for sprint, crouch, and hold-to-interact (hold actions
  can be set to "press once to start, again to cancel").
* **Hold duration** multiplier for all hold interactions (e.g. 0.5×–2×).
* **Look:** mouse sensitivity, stick sensitivity, invert Y (separately for
  mouse and pad), stick deadzones, look acceleration on/off.
* **Gamepad vibration** on/off and strength.
* Bindings and options are saved per player profile and survive updates.

### 2.4 Menu navigation

Every menu and every diegetic console works fully with mouse, keyboard
only, and gamepad only.

* **There is always a focused control** when a keyboard or pad is active,
  shown clearly with BRANDING's focus treatment: a thicker white outline
  with the forward chevron as a marker, so it differs from selection and
  from unavailable items in shape, not only colour. Opening a screen puts focus on the most likely action,
  never on a destructive one.
* **Directions are predictable:** D-pad, left stick, arrow keys and Tab /
  Shift+Tab move focus in reading order. Set Godot `focus_neighbor_*`
  explicitly where the automatic order is wrong; never leave a control
  unreachable.
* **Confirm / Back** are the same everywhere: A / Enter confirms, B goes
  back one level. Back on a top-level screen closes it (pause) or asks to
  quit (main menu). In menus Esc is Back too; in console focus Esc is pause
  and keyboard Back is F (section 1.4), as at the helm.
* **Tabs** switch with LB / RB (Q / R, or click). E is never a tab key,
  because it is Interact and opens consoles.
* **No hover-only information.** Anything shown on mouse hover is also shown
  on focus.
* **Sliders and lists:** left/right changes a slider by a step, holding
  repeats; long lists scroll with the right stick or wheel and keep focus on
  screen.
* **Text entry** (join code, player name): on gamepad opens the platform's
  on-screen keyboard (Steam's where available).
* **Never trap the player:** every screen has a visible way back, with its
  glyph.

---

## 3. Accessibility

Target: playable start to finish by players with colour vision deficiency,
low vision, deaf and hard-of-hearing players, players sensitive to motion or
flashing, and players who can't hold buttons for long. Use the
[Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/)
"basic" set as the floor, and WCAG 2.2 contrast numbers as the measure.

### 3.1 Colour and contrast

**Colour roles** (from BRANDING and `palette.json`; in UI code use BRANDING's `ui_*` colour tokens from the one UI `Theme`, never raw hex):

| Role | Colour | Meaning |
|---|---|---|
| Text, key shapes | white `#FFFFFF` | Primary |
| Outline, information | Null cyan `#3CE3EA` | System / scanner, selection, secondary text (focus is a thicker white outline, BRANDING) |
| Accent / caution | orange `#F05D19` (UI) · `amber_glow` (world lamps) | Primary action, "needs attention" |
| Critical | alert red `#D63A2F` (`alert_red`) | Failure, damage, low O₂ |
| CRT readouts | `screen_green` `#3BD16F`, `teal_glow` `#2EC4B6` | In-world screens |
| The Nothing | `void_purple` `#4A2470`, `void_magenta` `#C13CFF` | Storm and void only |
| Background | ink `#0F1317` | Panels, menus |

**Measured contrast on ink `#0F1317`** (WCAG ratio; 4.5:1 is the minimum for
normal text, 3:1 for large text, icons and focus outlines):

| Foreground | Ratio | Use for text? |
|---|---|---|
| White | 18.7 | Yes |
| Null cyan | 11.9 | Yes |
| `screen_green` | 9.4 | Yes |
| `teal_glow` | 8.6 | Yes |
| `amber` `#E8891C` | 7.1 | Yes |
| Orange `#F05D19` | 5.6 | Yes |
| `void_magenta` | 4.8 | Yes, sparingly |
| Alert red `#D63A2F` | **4.0** | **Large or bold text only** (≥ 24 px, or ≥ 19 px bold, at 1080p) |
| `void_purple` | **1.6** | **No:** fills and large shapes only, never text, lines or icons |

On filled buttons and bars: **ink text on orange** (5.6), not white on
orange (3.3, fails). White on alert red is 4.7, fine for a red alert bar
with a short label.

**Never by hue alone.** Simulated colour vision deficiency (Machado 2009,
full severity) shows which pairs collapse:

| Pair | Typical vision | Deuteranopia | Protanopia | Tritanopia | Rule |
|---|---|---|---|---|---|
| Orange vs alert red (caution vs critical) | close (and 1.4:1 lightness) | very close | close | nearly identical | **Must** also differ by icon shape and sound |
| Cyan vs `teal_glow` | close | close | close | close | Don't use these as different states |
| `screen_green` vs cyan or `teal_glow` | far | far | far | close | Fine as one family; don't rely on them as different states |
| `screen_green` vs alert red (CRT ok vs alarm) | far | close | fair | far | Alert bars also carry a word and fill pattern |
| `void_magenta` vs anything else | far | far | far | far | Storm stays recognisable |

So:

* Alert levels as in BRANDING → Accessibility: **Caution** = orange
  triangle + "CAUTION" + single chime. **Critical** = red square with cut
  corners + "CRITICAL" (and what, e.g. `O₂ LOW`) + repeating alarm.
  **Storm** = magenta sliced shape + its own sound.
* **States are words or shapes first:** breaker on/off shows lamp *and*
  lever position; CRT "OK" vs "FAULT" shows the word.
* **Colour-blind options:** no global screen filter as the main fix (the
  design must work without it). Offer an option to remap the UI alert pair
  (caution / critical) to a pair that stays apart under all three
  simulations (for example yellow and red, both with their icons),
  checked with a simulator. Purple stays reserved for the storm.
* **Storm colour in UI:** lines, icons, the slice motif and any text about
  the storm use `void_magenta` (4.8:1); `void_purple` is for large fills
  only. No `void_purple` text.
* **High-contrast option:** solid ink backing behind all HUD text and
  prompts (on by default behind the prompt; M1's prompt floats on the scene).

### 3.2 Subtitles and captions

* **Subtitles** for all speech (Star Command transmissions, any voice lines):
  on by default, white on a solid ink box, speaker name in cyan, max two
  lines, ≥ 32 px at 1080p and scalable (3.3).
* **Sound captions** for sounds that carry meaning: `[Breaker trips —
  Engineering]`, `[Hull creaks]`, `[Storm thunder, close]`. Includes
  **direction** (an arrow or the room name) because players diagnose the
  ship by sound (PLAN M5: "diagnose it by sound/lights"). Off by default,
  one toggle.
* **Visual equivalents for audio-only diagnostics:** every M5 diagnostic
  cue has a light or screen counterpart, so a deaf player can diagnose by
  sight alone.
* **Co-op voice/text chat** is not in the GDD; if added, it needs text chat
  and speech-to-text as options (Q8).
* Merit/Flaw interplay: a hearing Flaw (GDD §4, sensory flaws) muffles
  audio cues on purpose. Whether captions stay on for a player who took that
  flaw is a design call (Q7).

### 3.3 Text size and legibility

* **UI scale 75 %–200 %** for menus and HUD, separate from **subtitle size**.
  Layouts reflow, nothing gets cut off at 200 %.
* **Sizes at 1080p, 100 % scale:** BRANDING sets the floor (18 px for menu
  text, 24 px for HUD text read in motion). Defaults here sit above it: body
  text 24 px, small labels 20 px, HUD numbers 28 px, extraction timer 40 px. Scale with resolution
  (sizes are for 1080p; at 4K they double).
* **Type** (BRANDING "Shapes and type"): logo-style letterforms for titles,
  headers and short labels; a plain matching angular sans for body text,
  numbers and timers, with clear `0/O`, `1/l/I`, `5/S`, `8/B` and tabular
  figures. CRT
  screens use a monospace with the same clear forms. Font choice is open
  (Q9), with a licence that allows embedding.
* **Diegetic screens:** must be legible in console focus at the minimum
  sizes above; CRT effects (scanlines, curvature, chromatic offset, flicker)
  never drop text below 4.5:1 and are reduced by the reduced-motion option.
* **Upper case** only for short labels and headers; sentences in sentence
  case.

### 3.4 Motion, flashing and comfort

* **Flashing:** nothing flashes more than **3 times per second**, in any
  area of the screen (WCAG 2.3.1 / Harding test), including The Nothing's
  silent lightning (M9), alarm lamps and CRT flicker. Large lightning
  flashes ramp in and out rather than strobing. A photosensitivity notice is
  shown on first boot.
* **Reduce flashing** option: lightning lights the sky without full-screen
  brightness spikes; alarm lamps pulse slowly instead of blinking.
* **Reduce motion** option: no head bob, no camera shake (storm, damage,
  landing), console focus snaps instead of easing, no UI slide-ins, CRT
  wobble off.
* **Comfort:** field of view slider (e.g. 70°–110°), head bob on/off,
  motion blur off by default, centre dot always available. The exterior
  moves past the viewports while the interior stays still (M1); keep a
  stable frame (window edges, the dot) in view during manoeuvres.
* **Nothing proximity steering** (GDD §3) makes the ship harder to handle;
  the difficulty must come from the controls' response, not from camera
  shake or screen effects (those are reduced-motion controlled).

### 3.5 Other

* **Volume sliders:** master, music, effects, voice, UI; mono audio option.
* **No time-critical input precision:** holds adjustable (2.3), no QTEs or
  mashing (GDD §2).
* **Pause:** in co-op the world keeps running. Whether solo players get a
  real pause (time stops) is open (Q4); it matters for accessibility
  because the surface and system clocks are real time.
* **Screen reader** support for menus where the Godot version supports it
  (Godot added AccessKit-based screen reader support in 4.5); menus should
  give every control a name and role so this is possible.

---
## 4. Screen flows

### 4.1 Overall flow

```
 Boot ─► Photosensitivity notice (first boot only) ─► Splash (logo) ─► Main menu
                                                                        │
     ┌──────────────┬───────────────┬──────────────────┬───────────────┼─────────┐
     ▼              ▼               ▼                  ▼               ▼         ▼
  Continue      New expedition   Host co-op         Join co-op      Settings   Quit
     │              │               │                  │
     │              └──────► Lobby (host or solo) ◄────┘
     │                              │  Launch
     ▼                              ▼
 ┌───────────────────────── IN GAME (first person, ship) ──────────────────────────┐
 │  Ship rooms ── Use ─► consoles: Planner / Star map (Bridge)                      │
 │                               Loadout terminal (Armory)                          │
 │                               Logbook / Archive Terminal (Quarters)              │
 │                               Reconstitution Pod (Engineering)                   │
 │  Planner ─ commit landing window ─► Descent ─► Landing Zone (corner HUD)          │
 │       Landing Zone ─ back aboard before 0:00 ─► Ascent ─► ship                    │
 │       Landing Zone ─ downed ─► stabilized / dead ─► Bio-Core / Recall ─► Pod      │
 │  Planner ─ jump ─► Transit ─► next system  ...  ─► Run end (6–8 sectors)          │
 │  Esc / Start at any time ─► Pause (world keeps running in co-op)                  │
 └──────────────────────────────────────────────────────────────────────────────────┘
```

* "Continue" appears only when a save exists. Save and persistence are M10;
  what a save holds (mid-system or between systems) is open (Q5).
* Menus (L3) never sit between the player and a decision the crew is making
  in the world: the planner, loadout and logbook are consoles.

### 4.2 Wireframe conventions

ASCII, low fidelity: layout, hierarchy and focus order only, not final
look. `[ Button ]` is a control, `▸` marks the default focus, `(A)` / `(B)`
show gamepad glyphs next to their keyboard equivalents, `░` is a filled bar.
Colours are named where they carry meaning. Final visuals follow BRANDING.

---

## 5. Wireframes

### 5.1 Main menu (L3)

```
┌──────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│                         [ NULLFRONT logo, flat ]                         │
│                                                                          │
│     ▸ CONTINUE        Expedition 2 · Sector 3 · 3 crew                    │
│       NEW EXPEDITION                                                     │
│       HOST CO-OP                                                         │
│       JOIN CO-OP                                                         │
│       SETTINGS                                                           │
│       QUIT                                                               │
│                                                                          │
│   live 3D backdrop: the ship in flight, the storm far behind (no UI)     │
│                                     (A)/Enter Select   (B)/Esc Quit      │
└──────────────────────────────────────────────────────────────────────────┘
```

* Logo per BRANDING (flat file, clear space, ≥ 320 px wide).
* Default focus: Continue if a save exists, else New expedition.
* B / Esc on this screen opens "Quit game?" with focus on **Cancel**.
* The backdrop is real gameplay art, not a video, and respects reduced
  motion (static when on).

### 5.2 Lobby and co-op join (L3)

Host (also the solo path; a solo player simply launches alone):

```
┌─ EXPEDITION LOBBY ───────────────────────────────────────────────────────┐
│  Ship: <ship name> · Expedition 2 · Sector 3                             │
│                                                                          │
│  CREW (1–4)                              INVITE                          │
│  ┌──────────────────────────────┐        Join code   K7Q-4XP   [ Copy ]  │
│  │ ■ Rook (host)      READY  ✓ │         [ Invite friends ]  (platform)   │
│  │ ■ Ana              READY  ✓ │        Visibility  ◂ Friends only ▸      │
│  │ □ empty slot                 │                                         │
│  │ □ empty slot                 │                                         │
│  └──────────────────────────────┘                                         │
│                                                                          │
│                                   [ LEAVE ]        ▸ [ LAUNCH ▶ ]          │
│ (Y) Kick selected   (A) Select   (B) Leave                               │
└──────────────────────────────────────────────────────────────────────────┘
```

Join:

```
┌─ JOIN CO-OP ─────────────────────────────────────────────────────────────┐
│  ▸ Join code   [ ___-___ ]   (A) opens on-screen keyboard on gamepad      │
│    Friends' games                                                        │
│      Ana's ship · Sector 3 · 2/4                       [ Join ]          │
│                                                                          │
│  Status: Connecting… (cancel with B)                                     │
│  Errors in one line with the fix: "Game is full (4/4)." "Version differs │
│  (host 0.4, you 0.3): update the game."                                  │
└──────────────────────────────────────────────────────────────────────────┘
```

* Ready is a per-player toggle; Launch is the host's, enabled when all
  present players are ready (a solo host is always ready).
* Loadouts are **not** picked here: crew pick gear and Merits & Flaws at the
  Armory loadout terminal on board (5.5), which keeps it diegetic.
* Join code vs Steam lobbies vs direct IP depends on the networking backend
  (STATUS Q3); the wireframe shows a code and a platform invite as
  placeholders. Joining a game already in progress, and what a late joiner
  sees, are open (Q3).
* The host leaving: either host migration or "session ends" (PLAN M7); the
  message to clients is one line with what was saved.

### 5.3 Pause (L3, over the running world)

```
┌──────────────────────────────────────────────┐
│  PAUSED · the ship keeps running             │   ← co-op / today's M1 behaviour
│                                              │
│  ▸ RESUME                                    │
│    SETTINGS                                  │
│    CONTROLS (view)                           │
│    INVITE CREW          (host only)          │
│    LEAVE TO MAIN MENU                        │
│    QUIT GAME                                 │
│                                              │
│  EXTRACTION 08:41   ← stays visible on the   │
│                       surface, never hidden  │
│ (A) Select  (B) Resume                       │
└──────────────────────────────────────────────┘
```

* The world keeps running (M1 `hud.gd`). The line under the title says so,
  so nobody pauses mid-surface expecting the timer to stop. A real solo
  pause is open (Q4).
* On the surface the extraction timer stays visible over the pause panel.
* Leave / Quit confirm and say what is kept ("Your crew keeps playing.",
  "Progress since the last jump is lost." whatever the save rules are, Q5).

### 5.4 Settings (L3)

```
┌─ SETTINGS ─  ◂LB  CONTROLS │ DISPLAY │ AUDIO │ ACCESSIBILITY │ GAMEPLAY  RB▸ ┐
│                                                                          │
│  CONTROLS          Device  ◂ Keyboard & mouse ▸                           │
│  ─────────────────────────────────────────────────────────────────────── │
│  ▸ Interact                  E          Left click        [ Reset ]      │
│    Interact alt              F          Right click                      │
│    Sprint                    Shift      Mode ◂ Hold ▸                     │
│    Crouch                    Ctrl / C   Mode ◂ Toggle ▸                   │
│    …                                                                     │
│  Hold duration         ◂ 1.0× ▸                                          │
│  Mouse sensitivity     ░░░░░░░░░░────────  0.45                           │
│  Invert Y (mouse)      [ off ]                                           │
│                                                                          │
│  "Press a key for Interact…  Esc to cancel"  (rebinding)                 │
│  "F is used by Interact alt.  [ Swap ]  [ Cancel ]"  (conflict)          │
│                                                                          │
│ (A) Change  (X) Reset  (LB/RB) Tab  (B) Back       [ Reset all ]         │
└──────────────────────────────────────────────────────────────────────────┘
```

Tabs and their contents:

* **Controls:** section 2.3 (per device, hold/toggle, hold duration,
  sensitivity, invert, deadzones, vibration, glyph set).
* **Display:** window mode, resolution, resolution scale, V-sync, frame
  cap, FOV, brightness (with a calibration image), quality presets from
  `docs/PERFORMANCE.md`.
* **Audio:** volume per channel, mono, output device.
* **Accessibility:** UI scale, subtitle size and on/off, sound captions,
  high-contrast backing, alert colour set, reduce motion, reduce flashing,
  head bob, camera shake. Shown as its own tab, not buried.
* **Gameplay:** language, prompt glyph override, units.

Changes apply live with a preview where possible; display changes that can
break the picture revert after 10 s unless confirmed.

### 5.5 Loadout terminal (L0, Armory console)

Gear lockers are physical (the player takes a tool from a locker in the
world). The terminal shows and edits **Merits & Flaws** and summarises the
gear carried.

```
┌─ LOADOUT · ANA ──────────────────────────── CRT green/teal on dark ──────┐
│  SUIT  [ silhouette: colour + shape show the loadout, docs/art/12 ]       │
│                                                                          │
│  GEAR CARRIED (from lockers)          POINT BUDGET                       │
│   Mining tool                          Merits  ░░░░░░░░───   6            │
│   Scanner                              Flaws   ░░░░░░░░───  −6            │
│                                        Balance             0  ✓ VALID     │
│  MERITS                    cost         FLAWS                     gives   │
│  ▸ [■] <merit name>         +3          [■] <flaw name>            −3     │
│    [□] <merit name>         +2          [□] <flaw name>            −2     │
│    …                                    …                                │
│  Selected: one-line effect, in play terms ("Carries a Bio-Core faster.") │
│                                                                          │
│  [ Save loadout ]  locked while over budget: "Needs 2 more flaw points." │
│ (A) Toggle  (X) Details  (B) Leave terminal                              │
└──────────────────────────────────────────────────────────────────────────┘
```

* Every Merit/Flaw shows its effect in one plain line; flaws are only
  sensory, physical stamina, equipment handling or environmental (GDD §5).
  Names in `docs/art/12` are examples, not content (Appendix A).
* The budget can't be exceeded (PLAN M8); the save button says why it is
  locked, instead of greying out silently.
* No class names, no class presets (GDD §5 cut). Saved loadouts per player
  are open (Q6).
* When changes are allowed (only on board, only between descents?) is open
  (Q6).

### 5.6 Star map and Time & Fuel Planner (L0, Bridge)

The star map is the holo table; the planner is the screen beside it
(`docs/art/02`). Both are used in console focus; the levers and the
emergency jump lever stay physical.

Star map (holo table):

```
            · · ·  previous systems: gone from the map (sliced, storm purple) · · ·
                         ┌──────────────────────────────────────┐
   THE NOTHING ▒▒▒▒▒▒▒   │      ○ CRYO MOON                      │
   (purple, outer edge,  │   ●──────── SUN ─────── ◎ OCEAN PLANET│
    grows inward)        │  VOLCANIC BASALT WORLD   ▸ selected   │
                         │         ◇ anomaly (unscanned)         │
                         └──────────────────────────────────────┘
   Selected: OCEAN PLANET · scanned · biome Ocean · fast travel 4h · 15u
   [ Scan (chunk? Q1) ]  [ Set course (real time) ]  [ Fast travel 4h · 15u ]  [ Plan descent ]
```

* Labels are always facing the viewer and large enough in console focus;
  planets differ by shape and label, not colour alone.
* Unscanned objects are outlines (BRANDING: outline = unavailable / unknown).
* **Real time vs fast travel:** "Set course" flies there in real time (the
  pilot flies, GDD §2); "Fast travel" spends a fixed chunk. Which actions
  offer fast travel, and how the two share the countdown, are open (Q1); the
  UI shows both only where the design allows them.

Time & Fuel Planner (screen):

```
┌─ TIME & FUEL PLANNER ────────────────────────────────────────────────────┐
│  SYSTEM TIME REMAINING                                       32:14:00    │
│  ░░░░░░░░░░░░░░░░░░░░░░│░░░░░░░░────────────────────────────────────    │
│  now                   after plan ▲                          storm       │
│  ▌THE NOTHING APPROACHING · COLLAPSE IN 32:14:00 ▐  ← alert bar,         │
│                                                         word + icon      │
│  PLAN                              TIME        FUEL                      │
│   1  Fast travel → Ocean Planet     4h          15u                      │
│   2  Descent (drop ship)            real time    6u                      │
│   ─────────────────────────────────────────────────                      │
│   After plan                      28:14:00      41u → 20u                │
│                                                                          │
│  LANDING COMMITMENT                                                      │
│   Way down   ◂ Main ship │ ▸Drop ship ▸   cargo · site · weather (TBD)   │
│   Window     ◂ 10 │ ▸15 │ 20 MIN ▸                                       │
│   Weather    window closes in 3h (if the planet has one)                 │
│                                                                          │
│   [ COMMIT DESCENT ]   → confirm: "Commit 15 min on Ocean Planet?        │
│                          Extraction is lethal after 0:00."  ▸[Cancel]    │
│ (A) Select  (LB/RB) Way down  (◂▸) Window  (B) Leave                     │
└──────────────────────────────────────────────────────────────────────────┘
```

* **Only fast-travel rows carry a time chunk** (GDD §2, real time by
  default). Other rows (descent, scan, repair) show "real time" or, where
  the design later gives them a chunk, that chunk; which actions offer one
  is Q1. Fuel costs are examples; descents cost fuel per GDD §4.
* The timeline shows **now**, **after this plan** and **the storm** on one
  bar, so the cost of a plan is seen as distance to the storm, not just a
  number.
* **Landing commitment** (GDD §2): the player picks a fixed real-time window
  (10/15/20 min are the GDD's examples). The window can't be changed after
  committing; the confirmation says so and defaults to Cancel. The extraction
  timer that starts on landing uses the same number.
* **Main ship vs drop ship** (GDD §3, Landing Tradeoff) is a design
  direction with no numbers yet: the planner reserves the row, and shows the
  tradeoff as words (cargo, landing site, weather) until the rules exist
  (PLAN Q14). Landing-site checks would show on the star map.
* Choices that are not allowed say why on the button ("Not enough fuel: needs
  6u, have 4u.").
* Emergency jump lever: physical, hazard-banded, with a two-step action
  (flip the cover, pull) instead of a screen confirmation. Its costs and
  rules are open (GDD §2 jump mechanics, Q1).

### 5.7 Ship logbook and Archive Terminal (L0, Quarters)

```
┌─ ARCHIVE TERMINAL ─  ◂LB  LOGBOOK │ ARCHIVE │ TRANSMISSIONS  RB▸ ─────────┐
│  LOGBOOK · Expedition 2                                                  │
│  ▸ Sector 3 · Ocean Planet      landed 15 min, 3 crew, +Cryo-Quartz ×4    │
│    Sector 3 · arrival           countdown 48:00:00                       │
│    Sector 2 · jump              Ana reconstituted (Bio-Core)             │
│    …                                                                     │
│  ─────────────────────────────────────────────────────────────────────── │
│  Entry: what happened, in short ship-log lines. Auto-written; crew notes  │
│  are open (Q10).                                                         │
│                                                                          │
│  ARCHIVE (persists across expeditions): entries are outlines until found, │
│  solid when decoded (BRANDING outline/fill rule). "NEW" tag on unread.   │
│ (A) Open  (LB/RB) Tab  (B) Leave                                         │
└──────────────────────────────────────────────────────────────────────────┘
```

* **Logbook** = this expedition's history (GDD §2 "ship logbook").
  **Archive** = permanent lore knowledge that changes what players
  understand, not their stats (GDD §2, §5). **Transmissions** = Star
  Command, whose role is open (PLAN Q9); the tab exists only if the design
  needs it.
* Long text uses the scalable text sizes (3.3) and scrolls with stick or
  wheel; reading never runs a clock the player didn't start.

### 5.8 Death and recovery (L1/L2 in world)

Downed (GDD §4: critical stasis, teammates can stabilize):

```
┌──────────────────────────────────────────────────────────────────────────┐
│ ♥ ░░─────── (red)                                    EXTRACTION 06:12    │
│                                                                          │
│      view: desaturated, narrowed (reduced motion: no pulsing vignette)   │
│                                                                          │
│                     DOWNED · stasis 0:45                                 │
│        (if markers exist, Q12) crew: Ana 18 m ▸                          │
│                                                                          │
│ O₂ ░░░░░─── 41%                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

* The downed player sees how long stasis lasts (if it is timed: open, Q11)
  and where help is. Teammates see a marker on the downed player and the
  prompt `[Hold E] Stabilize  Ana`. Markers are open (Q12); without them,
  help is found in the world (lights, sound, voice).
* **Full death:** the player becomes a **Bio-Core** in the world (GDD §4).
  Proposed view for the dead player: follow a living crewmate's view (or
  their own Bio-Core) with a line saying what brings them back: "Your
  Bio-Core must reach the Reconstitution Pod." What a dead player can do
  meanwhile is open (Q11).
* Teammates: the Bio-Core is a heavy carryable (`Pick up  Bio-Core`), shown
  on their compass/markers if markers exist (Q12).
* **Solo:** one **Emergency Recall Drone** per run (GDD §4). On solo death the
  screen offers it, says it is the only one, and what is left after it
  (open: PLAN Q13).
* **Reconstitution Pod** (Engineering, L0): a console showing the cost
  before confirming (`Biomass −20 · System time −2h`) and the crew member
  restored.

### 5.9 Run end (L3 after an in-world ending)

The run ends after 6–8 sectors toward a narrative goal (GDD §2), or in ways
that are still open (the ship lost to The Nothing, PLAN Q12; all crew dead,
Q13). The ending itself plays in the world; this screen follows it.

```
┌─ EXPEDITION 2 · ENDED ───────────────────────────────────────────────────┐
│  <how it ended, one line: e.g. "Reached sector 7.">                      │
│                                                                          │
│  ROUTE   ● S1 ─ ● S2 ─ ● S3 ─ ● S4 ─ ● S5 ─ ● S6 ─ ● S7                    │
│          (systems behind are drawn as erased: sliced, storm purple)          │
│                                                                          │
│  THE SHIP KEEPS                                                          │
│   Battle scars: 3 new (hull, Engineering, ramp)                          │
│   Sidegrades: Ice hull unlocked                                          │
│   Archive: 5 new entries                                                 │
│                                                                          │
│  CREW   Rook · Ana · …   (per-player lines, no score)                 │
│                                                                          │
│  ▸ [ RETURN TO SHIP ]   [ MAIN MENU ]                                    │
└──────────────────────────────────────────────────────────────────────────┘
```

* Leads with what **persists** (GDD §2: ship, scars, sidegrades, Archive),
  because the run ends but the ship doesn't. No score or stat totals that
  imply vertical power creep (GDD §5 cut).
* What happens when the narrative goal is reached is open (PLAN Q10).

---

## 6. Building UI in Godot (practical rules)

* One **UI theme** resource for all L1–L3 UI (fonts, sizes, and the
  `ui_*` colour tokens from BRANDING), so scale and high-contrast options change one place.
* UI sizes are authored at 1080p and scaled with the window
  (`content_scale`), plus the player's UI scale.
* Diegetic screens are `SubViewport`s on meshes, using the same theme with
  the CRT colours; console focus forwards input into the viewport.
* Every `Control` that can be focused has its neighbours set or verified,
  and a name readable by the accessibility server.
* Prompt glyphs come from the input map and the active device, never
  hard-coded strings (`Hud.key_name()` is the start of this).
* Strings go through `tr()`.
* UI cost counts against the "Post + UI" 1.5 ms budget
  (`docs/PERFORMANCE.md`); a `SubViewport` per diegetic screen renders only
  when visible or changed.

---

## 7. Open questions

UX questions that need a design decision. Linked to PLAN §6 where they
overlap; none is decided here.

1. **Fast travel vs real time** (GDD §2): which actions offer fast travel,
   how fast travel and real time share the countdown, and jump mechanics.
   Decides what the star map and planner offer.
2. **Landing tradeoff numbers** (PLAN Q14): cargo, landing-site rules,
   weather. Decides the "Way down" row and the star map's site display.
3. **Networking and joining** (PLAN Q4, STATUS Q3): join codes, Steam
   lobbies or direct IP; join in progress; host leaves.
4. **Solo pause:** does a solo player get a real pause that stops the
   clocks? (Accessibility argues yes; real-time tension argues no.)
5. **Saving:** when the game saves and what "Continue" restores (M10).
6. **Loadout rules:** when Merits & Flaws can be changed, saved presets.
7. **Captions vs a hearing Flaw:** do sound captions stay on for a player
   with a hearing Flaw?
8. **Voice and text chat:** in scope? If yes, text chat and accessibility
   options are needed.
9. **Fonts:** which angular sans and monospace (licence, glyph coverage for
   languages, legibility test).
10. **Logbook:** auto-written only, or crew notes too?
11. **Downed and dead players:** is stasis timed; what a dead player sees
    and does while their Bio-Core is carried.
12. **Surface markers:** are crewmates, Bio-Cores and the ship shown with
    markers or a compass, or only in the world (flares, lights, sound)?
    Appendix A keeps the HUD to corners.
13. **Run end conditions** (PLAN Q10, Q12, Q13): goal reached, ship lost,
    crew lost.
14. **Languages** at launch.
15. **Tutorial / onboarding** (PLAN M11): how a first-time crew learns the
    ship without text walls; the slice goal is "given no explanation".

---

## 8. UX review checklist

The checklist for every PR that adds or changes UI, HUD, prompts, menus,
diegetic screens, input or player feedback lives in one place:
[`docs/WORKFLOW.md` → UX review checklist](WORKFLOW.md#ux-review-checklist-every-ui-pr).
Its items point back to the sections of this guide.
