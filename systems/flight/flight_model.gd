@tool
class_name FlightModel
extends Resource
## Every tunable number of the main ship's flight model, as data
## (data/ship/flight_model.tres).
##
## PROPOSAL for Michael (M2): Newtonian flight with a flight-assist computer,
## grounded and Expanse-like. The ship keeps drifting and spinning unless a
## thruster pushes against it. Flight assist is the ship's computer firing
## the same thrusters, with the same limits and the same fuel, to hold the
## rotation the pilot asks for and to cancel drift; it never adds force the
## thrusters don't have. Turn it off for pure Newtonian flight.
##
## Units are SI: kg, m, s, N, N·m. Body axes follow Godot: +X starboard,
## +Y up, -Z forward (the bow).
##
## Owner: data (ADR 0004), read-only at runtime and the same on every peer;
## the server's FlightBody flies with it. GDD §3 (real-time flight), §4 (Jump
## Fuel), ADR 0009.

## How flight assist treats velocity when the pilot gives no thrust on an axis.
enum AssistLinear {
	## Assist only holds rotation; velocity is pure Newtonian.
	OFF,
	## Cancel sideways and vertical drift, keep forward/back speed (default).
	DRIFT_CANCEL,
	## Bring the ship to a stop on every axis with no input.
	FULL_STOP,
}

# Scalar numbers below have export ranges: >= 0 with no upper limit and no
# slider, > 0 where the flight code divides by them. Vectors have none.

@export_group("Mass")
## Ship without propellant. Propellant mass is added on top and burns off.
@export_range(0.001, 1.0, 0.001, "or_greater", "hide_slider") var dry_mass_kg := 120000.0
## Size of the box the inertia is computed from (x beam, y height, z length).
@export var hull_size := Vector3(14.0, 9.0, 50.0)

@export_group("Thrusters")
## Main engine, pushes the ship forward (bow first).
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var main_thrust_n := 2.4e6
## Retro thrusters, push it backward.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var retro_thrust_n := 0.8e6
## RCS thrust each way along X (port/starboard), in N.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var lateral_thrust_n := 0.5e6
## RCS thrust each way along Y (up/down), in N.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var vertical_thrust_n := 0.5e6
## Largest RCS torque about each body axis: x pitch, y yaw, z roll.
@export var max_torque_nm := Vector3(9.0e6, 9.0e6, 2.2e6)

@export_group("Propellant")
## Tank size, in kg.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var propellant_capacity_kg := 20000.0
## Propellant aboard at the start, in kg.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var propellant_start_kg := 20000.0
## Exhaust velocity: propellant used = thrust / this. Higher is more frugal.
@export_range(0.001, 1.0, 0.001, "or_greater", "hide_slider") var exhaust_velocity_mps := 60000.0
## RCS lever arm: torque / arm = the thrust the RCS needs to make it.
@export_range(0.001, 1.0, 0.001, "or_greater", "hide_slider") var rcs_lever_arm_m := 20.0

@export_group("Flight assist")
## Flight assist is on when the ship starts.
@export var assist_on_at_start := true
## What assist does with velocity on axes the pilot doesn't touch.
@export var assist_linear := AssistLinear.DRIFT_CANCEL
## Rotation rate assist holds at full stick (rad/s) about x pitch, y yaw, z roll.
@export var assist_max_rate := Vector3(0.6, 0.6, 1.0)
## How quickly assist tries to close a rotation / velocity error (s). Real
## response is slower when the thrusters run out of authority.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var assist_rotation_response_s := 0.25
## Same as assist_rotation_response_s, for velocity errors (s).
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var assist_linear_response_s := 0.5
## Assist won't thrust past this speed and brakes back to it (m/s); 0 = no cap.
## With assist off there is never a cap.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var assist_max_speed_mps := 400.0

@export_group("Limits")
## Hard cap on spin (rad/s), whatever hits the ship. Keeps the integrator
## stable after violent collisions; far above anything the RCS can reach.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var max_spin_rate := 4.0

@export_group("Hull & collisions (placeholder)")
## Collision spheres of the hull in body space: xyz centre, w radius (m).
@export var hull_spheres := PackedVector4Array(
	[Vector4(0, 0, -20, 6.5), Vector4(0, 0, -8, 7.0), Vector4(0, 0, 5, 7.5), Vector4(0, 0, 18, 7.5)]
)
## Hull points when undamaged.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var hull_max := 100.0
## Bounciness of a hit (0 = dead stop, 1 = perfect bounce).
@export_range(0.0, 1.0) var restitution := 0.3
## Hits slower than this (m/s, along the contact normal) do no damage.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var safe_impact_speed_mps := 2.0
## Hull points lost per m/s above the safe speed.
@export_range(0.0, 1.0, 0.001, "or_greater", "hide_slider") var damage_per_mps := 4.0


## Principal moments of inertia of a solid box of `mass` kg (kg·m²).
func inertia_for_mass(mass: float) -> Vector3:
	var s := hull_size
	return (
		Vector3(s.y * s.y + s.z * s.z, s.x * s.x + s.z * s.z, s.x * s.x + s.y * s.y) * (mass / 12.0)
	)


## Thrust available along one body axis (0 x, 1 y, 2 z) in one direction.
func thrust_capacity(axis: int, positive: bool) -> float:
	match axis:
		0:
			return lateral_thrust_n
		1:
			return vertical_thrust_n
		_:
			# -Z is forward: the main engine pushes toward -Z.
			return retro_thrust_n if positive else main_thrust_n
