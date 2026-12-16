class_name Arrival
extends RefCounted
## When a ship counts as having arrived at a planet: close enough to its
## surface and slow enough to hold there. Pure maths on positions, so the
## star map, the planner and tests all agree.
##
## Owner: nobody; stateless. GDD §2 (Phase 1: commit to a planetary descent).

## Closest the ship must be to the planet's surface, in metres.
const RANGE_M := 2000.0
## Fastest the ship may be going, in m/s, to count as arrived (a fly-by
## at cruise speed is still "approaching").
const MAX_SPEED_MPS := 30.0


## Metres from `ship_position` to the surface of `planet` (negative inside).
static func gap(ship_position: Vector3, planet: PlanetData) -> float:
	return ship_position.distance_to(planet.position) - planet.radius_m


## True when a ship at `ship_position` moving at `speed_mps` has arrived at
## `planet` (false for null).
static func has_arrived(ship_position: Vector3, speed_mps: float, planet: PlanetData) -> bool:
	if planet == null:
		return false
	return gap(ship_position, planet) <= RANGE_M and speed_mps <= MAX_SPEED_MPS
