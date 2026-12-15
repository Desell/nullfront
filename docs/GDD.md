# Space Simulation Game — Master Design Document

*Status: Living Document (Updated Dec 14, 2026)*
*Engine: Godot | Tooling: Blender + Claude Code*

---

## 1. High Concept & Vision
* **Elevator Pitch:** A one-directional, 1–4 player co-op space simulation centered around a persistent, deeply mechanical starship outrunning an unexplainable cosmic erasure storm ("The Nothing"). Crews must plan their time and resources across extreme, doomed star systems before everything is erased forever.
* **Genre / Sub-genre:** Co-op Space Simulation / Expedition Survival
* **Core Pillars:**
  1. **The Ship is Home (Through Mastery & History):** A persistent vessel with physical, tactile ship systems you learn to operate by feel—not just cosmetic trophies.
  2. **One-Directional Urgency:** You can never go back. Every star system operates on a hard countdown before an unstoppable cosmic erasure storm destroys it.
  3. **Deliberate Planning vs. Surface Tension:** Low-tempo strategic route and resource planning in orbit, contrasting with tense, clock-ticking expeditions on extreme planetary surfaces.
  4. **Equipment & Boon/Flaw Specialization:** No rigid class locks; crew members specialize via gear loadouts and balanced Perk/Drawback ("Merit & Flaw") traits.
* **Target Tone & Aesthetic:** Grounded, lived-in sci-fi (*Interstellar* urgency meets *The Expanse* mechanics, *Outer Wilds* bittersweet wonder, and *The NeverEnding Story* storm dread).

---

## 2. Core Gameplay Loop
* **Hybrid Time Budget System:**
  * **Orbital Planning (Chunked Time Costs):** Each star system gives a finite time window (e.g., 24–48 system hours) before "The Nothing" arrives. Traveling between planets, scanning anomalies, or performing major ship repairs consumes fixed chunks of system time.
  * **Real Time by Default (Design Direction):** Chunked time costs apply only when the crew fast travels. Everything can always be done in real time instead, including flying within a system. Jumps between systems are the exception to real time and may get mechanics of their own. **Decided (Dec 15, 2026):** there is one system clock. Flying in real time runs it at a fixed rate, and fast travel between planets, scans and major repairs each take a fixed chunk of it. A jump between systems is a lever plus a short real-time spool-up that the crew must hold course through. The rate, chunk sizes and spool-up time are tuning data (starting proposal: 1 real minute = 20 system minutes, 30 s spool-up), not fixed design.
  * **Surface Landing Commitment (Real-Time Clock):** Before descending to a planet, the crew commits a **fixed time window** (e.g., 10, 15, or 20 minutes of real-time surface operations) based on remaining system time, fuel, and planetary weather windows. Once that timer expires, storm turbulence and gravitational collapse make extraction lethal.
* **Phase 1 — System Arrival & Planning (Low Tempo):** Arrive in a new star system, review the countdown to "The Nothing," scan extreme worlds, budget time/fuel chunks, and commit to a planetary descent window.
* **Phase 2 — Planetary Expeditions (High Tension):** Drop into large procedural Landing Zones (1.5–2 km² across extreme biomes). Gather world-specific resources, decode doomed remnants, and haul loot/fallen crew back to the ship before the committed extraction timer hits zero.
* **Phase 3 — Departure & Transit:** Break orbit before the system timer expires, jump forward to the next sector (advancing the storm front), maintain physical ship systems, and prep for the next system.
* **Progression Model (Persistent Ship + Knowledge/Sidegrade Meta):**
  * Runs are finite expeditions (6–8 sectors) toward a climactic narrative goal, without full resets.
  * Your specific ship persists across expeditions with permanent battle scars, lateral sidegrade modules (specialized hazard hulls, scanners, utility rigs—never raw power-creep stat inflation), and permanent **Archive/Lore Knowledge** (*Outer Wilds*-style understanding).

---

## 3. Flight Model, Physics & Scale
* **Player Count & Networking:** 1–4 players (solo-viable from day one via streamlined bridge controls, scaling up to 4-player co-op).
* **Ship Layout (4 Core Rooms — Single Adaptable Hull):**
  1. **The Bridge / Helm:** Flight controls, system star map, time/fuel planner, long-range scanner, emergency jump lever.
  2. **Engineering & Reactor Bay:** Power routing, physical circuit breakers, fuel/coolant valves, thruster calibration, and Reconstitution/Med-Bay unit.
  3. **Living Quarters & Galley:** Bunks, cooking station for expedition buffs, persistent **Archive Terminal**, and ship logbook.
  4. **Airlock, Cargo & Armory Bay:** Equipment lockers, Merit/Flaw loadout terminal, ramp/elevator to planetary surface, physical cargo grid for strapping down loot & unstable artifacts.
* **Drop Ship:** A small lander that carries the crew from the main ship in orbit down to a Landing Zone and back. It is a utility craft, not a second home ship. *Details (crew and cargo capacity, how it docks, whether it persists or takes damage) are to be decided.*
* **Landing Tradeoff (Design Direction):** The crew chooses how to go down for each descent:
  * **Land the main ship:** carries far more cargo and keeps the whole ship (Reconstitution Pod, cargo grid, Armory) on site, but needs a large, flat landing site and is harder to set down.
  * **Send the drop ship:** nimble and can land almost anywhere, but carries much less and is more vulnerable to extreme weather and storm turbulence.
  * *Numbers and rules (cargo limits, landing-site checks, weather penalties, fuel/time costs) are to be decided.*
* **Ship Architecture:** Decoupled interior/exterior space (ship interior remains stable for smooth multiplayer movement while the exterior universe moves around viewports).
* **Planetary Scale:** Discrete, large procedural Landing Zones (1.5–2 km² sandbox biomes across extreme climates: ocean, ice, desert, volcanic) accessed via orbital descent transitions, either by landing the main ship or by sending the drop ship (see Landing Tradeoff).
* **Player Perspective:** First-person inside the ship and on planetary expeditions; physical cockpit/bridge controls.
* **Nothing Proximity Steering (Design Direction):** When "The Nothing" is near the ship, the ship becomes gradually harder to steer, until the storm tears it to pieces. A skilled pilot can still get the ship away, but escaping comes at a cost (for example ship damage and lost resources). The escape is real-time flying, not a quick-time event (see Real Time by Default in Section 2). *How control degrades, what counts as "near", what the escape costs and how this ties into the system countdown are to be decided.*

---

## 4. World, Economy & Systems
* **The Threat ("The Nothing" — Force of Nature):**
  * Inspired directly by *The NeverEnding Story*: a towering, apocalyptic cosmic storm of churning dark clouds, silent lightning, and violent debris/asteroid collisions—not a passive wall or alien army, but an unstoppable force of nature erasing reality behind you.
  * **Visual & Mechanical Manifestation:**
    * *In Orbit:* Star systems behind you disappear from the map; on the horizon of the current system, a massive swirling tempest of void-clouds and colliding asteroid belts consumes outer planets first.
    * *On Planets (Late Window):* Skies turn bruise-purple and pitch-black with towering storm fronts, unnatural gravity updrafts rip loose rocks/debris skyward, and lightning strikes sever comms before erasure hits.
    * *Near the Ship:* The ship gets harder to steer the closer the storm is (see Nothing Proximity Steering in Section 3).
* **4-Bucket Resource Refinery System (Rich Flavors, Zero Spreadsheet Burnout):**
  * Players discover dozens of unique, biome-specific named items (e.g., *Glacier Moss*, *Abyssal Kelp*, *Cryo-Quartz*, *Magma Slag*), each with lore flavor and purity yield, which refine cleanly into **4 Core Ship Currencies**:
    1. **Jump Fuel / Propellant:** Powers orbital maneuvers, planetary descents, and system-to-system jumps.
    2. **Alloys / Scrap:** Repairs hull damage, maintains breakers/valves, and fabricates tools/modules.
    3. **Organic Biomass:** Fuels the Galley (crew expedition buffs) and the Reconstitution Pod (reviving fallen crew).
    4. **Archive Data / Relics:** Unlocks lateral ship sidegrades, satisfies Star Command transmissions, and decodes the mystery of "The Nothing."
* **Crew Specialization (Gear + "Merits & Flaws" Point-Buy System):**
  * **Equipment-Driven Roles:** Any player can pilot, mine, scan, heal, or fight depending on gear equipped from the Armory.
  * **Merits & Flaws (Vampire: The Masquerade style):** Balanced point budget—strong positive traits (**Merits**) require matching sensory, physical, or environmental **Flaws**.
* **Combat (Design Direction — Leaning, Not Decided):** Combat is not decided yet. The current leaning is a **slower-paced first-person shooter**. *Whether there is combat at all, what the crew would fight, weapons and pacing are to be decided; any enemies must stay hard-surface (Appendix A and CLAUDE.md). Appendix A currently treats enemies and combat in the concept art as not in scope; that will be revisited if combat is decided.*
* **Death & Recovery Mechanics (Tactile Extraction + Reconstitution):**
  * **Downed State:** Critical stasis state allowing on-site teammate stabilization.
  * **Full Death & Bio-Core Extraction:** Dead players drop a heavy **Bio-Core** that surviving teammates must haul back to the ship's Reconstitution Pod (costing Organic Biomass + a chunk of system time). Solo players get one Emergency Recall Drone per run.
* **Ship Mastery & "Home" Systems:**
  * Tactile circuit breakers, manual fuel/coolant routing, audio/visual diagnostic cues, and functional Galley/Bunk buffs.

---

## 5. Scope Guardrails & Rejected/Deferred Ideas
* **Cut — Seamless Full-Sphere Planets:** Replaced with large, multi-objective procedural Landing Zones (1.5–2 km²).
* **Cut — Rigid RPG Character Classes:** Replaced with loadout-based gear + Merit/Flaw traits.
* **Cut — Punitive Hunger/Sleep Death Spirals:** Converted into positive ship-comfort buffs and recovery mechanics.
* **Cut — Multiple Ship Hull Sizes (Sloop/Brig/Galleon model):** Committed to **one iconic 4-room adaptable main ship** with swappable module bays, plus a single small **drop ship** as an alternative way down (not a choice of hull sizes).
* **Cut — Vertical Stat Power Creep:** Meta-progression unlocks lateral capabilities and lore knowledge rather than raw stat inflation.
* **Cut — Supernatural/Mind-Reading Flaws:** Flaws must affect sensory perception, physical stamina, equipment handling, or environmental vulnerabilities.
* **Cut — Complex Crafting Trees / 30+ Raw Resource Currencies:** All unique planetary finds refine into **4 Core Ship Currencies** so players enjoy discovery without inventory spreadsheet fatigue.

---

## Appendix A — Art Direction (Low Poly)
*Unnumbered on purpose so it does not shift existing section numbers. Reference images live in `docs/art/`.*

* **Scope of the References:** The images are concept art for inspiration, not fixed designs. Use them for shape language, palette, lighting and mood. Content in them that the GDD does not define is **not in scope**: vehicles (the rover in 05), enemies or combat (the drone in 11) and specific Merit/Flaw names. In particular, "Void Paranoia" in 12 is not a valid flaw (flaws must follow the limits in the Scope Guardrails), and the four panels in 12 are example gear loadouts, not character classes.

* **Core Style — Faceted Low Poly:** Every surface reads as flat-shaded, hard-edged facets: terrain, rocks, ice, water swells, storm clouds, asteroids, planets and the ship itself. No smooth subdivision surfaces, no photoreal texturing. Detail comes from silhouette, chamfered panels, bolts, greebles, hazard stripes and color blocking, not high-frequency textures. Ship and gear stay chunky, industrial and readable at a glance (*The Expanse* "used tech", not sleek chrome).
* **Hard-Surface Only:** Consistent with the hard-surface rule in `CLAUDE.md`, all assets are hard-surface: ship, props, terrain, suits (crew always fully suited and helmeted). No organic creature sculpting.
* **Palette:**
  * **Hard-surface metal:** muted grey, gunmetal and grey-olive/khaki panels; worn and lived-in.
  * **Accents:** amber/orange for warning lights, hazard stripes, thruster glow, cables and suit trims; yellow-black hazard bands on hatches and machinery.
  * **Screens & tech glow:** green and teal CRT-style displays and readouts; cyan/teal for reactor cores, Reconstitution Pod and scanner holograms.
  * **"The Nothing":** bruise-purple, violet and near-black churning void clouds with magenta-violet silent lightning. This purple is reserved for the storm and its effects (including corrupted/void artifacts) so players learn to read it as danger.
* **Lighting:**
  * **Ship interior:** warm, low-key practical lights (cage lamps, string lights in the Galley, panel glow), with cool teal screen bounce. Should feel cozy and safe against the cold purple storm visible through viewports.
  * **Space:** dark navy/charcoal backdrop, the storm as the dominant light and color source, hot orange-blue engine plumes.
  * **Planet surfaces:** overcast, desaturated skies that shift toward bruise-purple and black as the extraction window closes; strong local light from lava, lightning, headlamps and ship floodlights.
* **Per-Room References (Ship):**
  * Bridge / Helm — `docs/art/01-ship-bridge.png`, `docs/art/02-helm-time-fuel-planner.png` (holo star map, Time & Fuel Planner screen, physical levers and switch banks).
  * Engineering & Reactor Bay — `docs/art/03-ship-engineering-reactor.png` (breaker walls, gauges, valves, pipes, teal reactor core, Reconstitution Pod).
  * Living Quarters & Galley — `docs/art/04-ship-quarters-galley.png` (bunks with netting, galley, Archive Terminal, string lights, porthole).
  * Airlock, Cargo & Armory Bay — `docs/art/05-ship-cargo-airlock-bay.png` (open ramp, lockers, strapped crates, rover, floodlights).
* **Exterior & Threat References:**
  * Main ship (the persistent 4-room home ship) — `docs/art/06-ship-in-flight.png` (blocky, modular hull with twin engine nacelles) and the larger multi-pod hull in `docs/art/07-nothing-consuming-planet.png`. Treat both as inspiration for one main ship, not two designs.
  * Drop ship (smaller lander that ferries crew between the main ship and Landing Zones) — the craft in `docs/art/08-biome-ice-surface.png` to `docs/art/11-wasteland-expedition-hud.png` (compact hull, landing legs, rear ramp, floodlights). See the Drop Ship entry in Section 3.
  * "The Nothing" consuming a system — `docs/art/07-nothing-consuming-planet.png` (spiral void storm shredding planets into debris).
* **Per-Biome References (Landing Zones):**
  * Ice — `docs/art/08-biome-ice-surface.png` (pale blue faceted glaciers, crystals, sulfur-yellow ground breaks).
  * Volcanic — `docs/art/09-biome-volcanic.png` (charcoal basalt, glowing orange lava seams, smoke plumes).
  * Ocean — `docs/art/10-biome-ocean.png` (teal faceted swells, rig platforms, cranes, rain).
  * Desert / wasteland — `docs/art/11-wasteland-expedition-hud.png` (ochre-yellow terrain, purple void crystals, debris lifting into the sky; also shows minimal corner HUD).
* **Crew & UI References:**
  * Merit/Flaw loadout sheet — `docs/art/12-crew-merit-flaw-loadouts.png` (suit silhouettes and colors communicate loadout: bulky orange Heavy Lifter, teal Signal Specialist, brown insulated Thermal Explorer, white-yellow Recon Scout).
  * UI: diegetic in-world screens first (green/teal monospace readouts with red alert bars); on-surface HUD kept to small corner elements (health, O₂, timer).
* **Graphic Design (Logo as Standard):** The Nullfront logo (`assets/branding/`) is the standard for all 2D graphic design: menus, HUD, UI, splash and loading screens, icons, in-world signage and marketing art. Use its palette (ink background, white, Null cyan, orange as a sparing accent; never purple outside The Nothing), its angular letterforms and angled cuts, and its motifs (the forward chevron for travel and "go"; slices and shards only for things being lost or erased, in purple when The Nothing erased them). Caution is orange, critical alerts red. In-world CRT screens keep their green/teal readouts inside that frame. Rules, colour values and do/don't list: `docs/BRANDING.md`.
