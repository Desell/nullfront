class_name StarSystem
extends Resource
## A generated star system: its star, planets, anomalies and how long until
## The Nothing arrives (GDD §2 Phase 1, PLAN M2). Positions are in universe
## space: the ship arrives at the origin facing -Z.
##
## Owner: the server picks the seed (Main in M2; replicated with M7). Every
## peer generates the same system from it with StarSystemGenerator, so only
## the seed ever needs to travel. Read-only once generated.

## The seed it was generated from.
@export var system_seed := 0
## Centre of the star, in metres.
@export var star_position := Vector3.ZERO
## Star radius, in metres.
@export var star_radius_m := 0.0
## System hours from arrival until The Nothing reaches the system.
@export var countdown_hours := 0
## Planets, innermost orbit first.
@export var planets: Array[PlanetData] = []
## Anomalies to scan.
@export var anomalies: Array[AnomalyData] = []


## The planet with this id, or null.
func get_planet(planet_id: StringName) -> PlanetData:
	for planet: PlanetData in planets:
		if planet.id == planet_id:
			return planet
	return null
