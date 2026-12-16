class_name PlanetData
extends Resource
## One generated planet of a StarSystem: its biome, where it sits on its
## orbit and which surface windows it offers (GDD §2 Phase 1 and "Surface
## Landing Commitment").
##
## Owner: built by StarSystemGenerator from the system's seed; read-only
## afterwards and identical on every peer that uses the same seed.

## Id within its system, innermost planet first (`&"planet_1"`).
@export var id: StringName
## The planet's biome.
@export var biome: Biome
## Distance from the star, in metres.
@export var orbit_radius_m := 0.0
## Angle along the orbit, in radians (0 = the star's +X side).
@export var orbit_angle_rad := 0.0
## Tilt of the orbit above the system plane, in radians.
@export var orbit_inclination_rad := 0.0
## Planet radius, in metres.
@export var radius_m := 0.0
## Centre in universe space, in metres (the ship arrives at the origin).
## Orbits don't move yet.
@export var position := Vector3.ZERO
## Real-time surface windows (minutes) the crew can commit to here, shortest
## first. The planet's weather rules out the longer ones.
@export var landing_window_minutes := PackedInt32Array()
