# Flight Model (M2)

*Status: **proposal for Michael** (Dec 14, 2026). Every number is data in
[`data/ship/flight_model.tres`](../data/ship/flight_model.tres) (`FlightModel`), so the feel
can be tuned without code. Code: `systems/flight/`.*

## The proposal: Newtonian with flight assist

Grounded, *The Expanse*-like flight for one heavy ship:

* **Newtonian underneath.** The ship is a rigid body with mass and inertia. It keeps
  drifting and spinning until a thruster pushes against it. There is no drag and no top
  speed in manual flight.
* **Flight assist is the ship's computer, not magic.** With assist on, the computer fires
  the *same* thrusters, with the same limits and the same propellant, to hold the turn
  rate the pilot asks for, stop the turn when the stick is released, cancel sideways and
  vertical drift, and hold a speed cap. When the thrusters can't (a fast combined turn
  whose gyroscopic torque is larger than the RCS, an empty tank, the drive breaker off),
  the ship does what physics says.
* **Assist off** (`Z`) is pure Newtonian: full thruster output straight from the stick,
  spins keep going, no speed cap.
* **Full stop** (`X`, assist on): burn on every axis until the ship is at rest.

## What is simulated

| | How | Data (`FlightModel`) |
|---|---|---|
| Mass | dry mass + propellant aboard; burning propellant makes the ship lighter | `dry_mass_kg`, `propellant_*` |
| Inertia | solid box of the hull's size, scaled with mass; Euler's equations, so off-axis spins couple (gyroscopic torque) | `hull_size` |
| Thrust | main engine forward, weaker retro, RCS sideways and up/down | `main_thrust_n`, `retro_thrust_n`, `lateral_thrust_n`, `vertical_thrust_n` |
| Rotation | RCS torque per axis (pitch, yaw, roll) | `max_torque_nm` |
| Propellant | every newton costs `1 / exhaust_velocity` kg/s; RCS torque counts through its lever arm. Empty tank = no thrust, no RCS, no assist | `exhaust_velocity_mps`, `rcs_lever_arm_m` |
| Assist | rate hold, drift cancel (or off, or full stop), speed governor, response times | `assist_*` |
| Collisions (placeholder) | hull = a few spheres; rocks = static spheres (`AsteroidField.collision_fit` of the drawn size); each tick first pushes every overlapping hull sphere out (rotation can swing one in) with an impulse for the deepest closing contact, then the straight-line motion of each tick is swept, so the ship can't pass through a rock at any speed; rotation within a tick is not swept (a hull sphere turning into a rock is pushed out on the next tick); impulse with restitution at the contact point (an off-centre hit spins the ship) | `hull_spheres`, `restitution` |
| Damage (placeholder) | hull points lost per m/s of impact speed above a safe speed; 0 hull = breached, thrust off | `hull_max`, `safe_impact_speed_mps`, `damage_per_mps` |
| Limits | spin capped at `max_spin_rate` (keeps violent hits stable) | `max_spin_rate` |

Power: thrusters only fire while the **drive** circuit has power (the Engineering
breaker from M1). Cut it and the ship coasts.

Starting numbers (a 120 t ship with 20 t of propellant): main engine ~1.7 g, retro
~0.6 g, RCS ~0.35 g, assist turn rate 34°/s pitch/yaw, 57°/s roll, assist speed cap
400 m/s, about 500 s of full main-engine burn per tank.

## Determinism and networking

`FlightBody.step()` is pure: same model, same start, same inputs and the same fixed
step (60 Hz physics tick) give a bit-identical state on the same build and platform
(tested). Different CPUs or compilers can differ in the last bits of float maths, so
co-op (M7) sends the server's state rather than relying on lockstep. It uses no engine
physics bodies, so it costs ~0.01–0.05 ms a tick (see the PR's profiling numbers and
`tools/godot/bench_flight.gd`). The server runs it (`ShipFlight`); the pilot's machine
only sends input (`HelmControl`). Sending the ship's state to clients is M7.

## Decoupled interior

The interior never moves (GDD §3). `ExteriorView` takes the ship's transform from
`ShipFlight` (smoothed between physics ticks) and moves the universe camera, so a
spinning, accelerating ship has a perfectly still floor. Feeling the flight inside
(shake, crew sliding on a hard burn) is a separate design choice, not built.

## The Nothing hook

`ShipFlight.set_steering_modifier(source, 0..1)`: any system can scale the RCS
*turning* authority (torque) the helm and assist get; sources multiply. Strafing,
drift cancel and the main engine are not scaled; whether The Nothing should also
weaken those is part of the open design question. The Nothing (M9) will set its
own source as it closes in. The effect itself (how control degrades, what counts as
near) is still open (PLAN Open Question 12).

## Helm controls

Take the helm with **E** at the bridge helm console; leave with **F**.

| | Keyboard / mouse | Gamepad |
|---|---|---|
| Forward / back | W / S | left stick up / down |
| Strafe | A / D | left stick left / right |
| Up / down | Space / Ctrl | right / left trigger |
| Pitch / yaw | mouse (virtual stick) or arrow keys | right stick |
| Roll | Q / E | LB / RB |
| Flight assist on/off | Z | right stick click |
| Full stop (assist) | X | D-pad down |
| Leave helm | F | B |
| Reset the ship (dev, tuning only) | F9 | — |

The mouse is a virtual stick: moving it deflects the stick (orange `+` on screen),
which springs back at `HelmControl.stick_recenter` per second (0 = stays put).
Pausing lets go of the controls. If the server hears nothing from the pilot for
`HelmControl.input_timeout_ticks` (half a second), it treats the controls as released.

## Placeholders and not built

Placeholder: asteroid field (`AsteroidField`, a seeded MultiMesh of faceted rocks),
collision and damage numbers, the debug flight panel (top right while flying; F3 shows
it any time). The panel shows ship state in the HUD, an exception to docs/UX.md
("no ship state added to the HUD") for tuning only, until the diegetic helm screens
exist. Not built (later milestones): fast travel, the star map and Time & Fuel
Planner, multiplayer replication, The Nothing's steering effect, visuals beyond
placeholders, a floating origin. Known limit: positions are single precision, so
far from the start the ship moves in coarse steps (at 1,000 km a 1 m/s drift no
longer moves it at all; at the 400 m/s assist cap that is ~40 minutes of flight).
Fine for the test range; the re-centre is in STATUS Next.

**Dev reset (F9):** puts the ship back at the start with a full tank and hull, for
tuning sessions. A breached hull otherwise stays breached (what a breach means for
the run is a design question, still open).
