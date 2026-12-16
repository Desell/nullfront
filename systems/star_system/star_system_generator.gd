class_name StarSystemGenerator
extends RefCounted
## Builds a StarSystem from StarSystemRules and a seed (GDD §2 Phase 1,
## PLAN M2 "generated system"). The same rules and seed always give the same
## system, so peers only share the seed (ADR 0002).
##
## Layout: the ship arrives at the origin facing -Z; the star lies off to
## one side.
## Planets sit on orbits around it, at least `orbit_gap_min_m` apart, so
## they never overlap each other, the star or the arrival point, and all are
## within `max_flight_distance_m` (StarSystemRules.get_problems() checks the
## rules make that true). Orbits are static in M2.
##
## Owner: none; a pure function of its inputs. Used by the server (and every
## peer) to build the current system.

## Placement tries per anomaly before giving up (a try inside a planet retries).
const MAX_TRIES_PER_ANOMALY := 50


## The system for `system_seed`, or null (with an error naming the rules
## file) when the rules are broken.
static func generate(rules: StarSystemRules, system_seed: int) -> StarSystem:
	if rules == null:
		push_error("StarSystemGenerator: no rules")
		return null
	var problems := rules.get_problems()
	if not problems.is_empty():
		push_error("StarSystemGenerator: %s: %s" % [rules.resource_path, "; ".join(problems)])
		return null
	var rng := RandomNumberGenerator.new()
	rng.seed = system_seed
	var system := StarSystem.new()
	system.system_seed = system_seed
	system.countdown_hours = rng.randi_range(rules.countdown_hours_min, rules.countdown_hours_max)
	system.star_radius_m = rules.star_radius_m
	var bearing := deg_to_rad(
		rng.randf_range(rules.arrival_bearing_min_deg, rules.arrival_bearing_max_deg)
	)
	var heading := bearing if rng.randi_range(0, 1) == 0 else -bearing  # port or starboard
	var arrival := rng.randf_range(rules.arrival_distance_min_m, rules.arrival_distance_max_m)
	system.star_position = Basis(Vector3.UP, heading) * Vector3.FORWARD * arrival
	_add_planets(system, rules, rng)
	_add_anomalies(system, rules, rng)
	return system


## Point on an orbit around the star: `angle` along it, tilted by `tilt`.
static func orbit_point(star: Vector3, radius: float, angle: float, tilt: float) -> Vector3:
	var flat := cos(tilt) * radius
	return star + Vector3(cos(angle) * flat, sin(tilt) * radius, sin(angle) * flat)


static func _add_planets(
	system: StarSystem, rules: StarSystemRules, rng: RandomNumberGenerator
) -> void:
	var count := rng.randi_range(rules.planet_count_min, rules.planet_count_max)
	# Spread the orbits: each one gets the minimum gap, and the room left
	# over is shared out at random, so the gap always holds.
	var slack := (
		rules.orbit_radius_max_m - rules.orbit_radius_min_m - (count - 1) * rules.orbit_gap_min_m
	)
	var shares: Array[float] = []
	for i: int in count:
		shares.append(rng.randf())
	shares.sort()
	var max_tilt := deg_to_rad(rules.orbit_inclination_max_deg)
	for i: int in count:
		var planet := PlanetData.new()
		planet.id = StringName("planet_%d" % (i + 1))
		planet.biome = rules.biomes[rng.randi_range(0, rules.biomes.size() - 1)]
		planet.orbit_radius_m = (
			rules.orbit_radius_min_m + i * rules.orbit_gap_min_m + shares[i] * slack
		)
		planet.orbit_angle_rad = rng.randf_range(0.0, TAU)
		planet.orbit_inclination_rad = rng.randf_range(-max_tilt, max_tilt)
		planet.radius_m = rng.randf_range(rules.planet_radius_min_m, rules.planet_radius_max_m)
		planet.position = orbit_point(
			system.star_position,
			planet.orbit_radius_m,
			planet.orbit_angle_rad,
			planet.orbit_inclination_rad
		)
		var offered := rng.randi_range(
			rules.landing_windows_min, rules.landing_window_minutes.size()
		)
		planet.landing_window_minutes = rules.landing_window_minutes.slice(0, offered)
		system.planets.append(planet)


static func _add_anomalies(
	system: StarSystem, rules: StarSystemRules, rng: RandomNumberGenerator
) -> void:
	var count := rng.randi_range(rules.anomaly_count_min, rules.anomaly_count_max)
	var max_tilt := deg_to_rad(rules.orbit_inclination_max_deg)
	for i: int in count:
		var placed := false
		for _try: int in MAX_TRIES_PER_ANOMALY:
			var pos := orbit_point(
				system.star_position,
				rng.randf_range(rules.orbit_radius_min_m, rules.orbit_radius_max_m),
				rng.randf_range(0.0, TAU),
				rng.randf_range(-max_tilt, max_tilt)
			)
			if _is_clear_of_planets(system, pos, rules.clearance_m):
				var anomaly := AnomalyData.new()
				anomaly.id = StringName("anomaly_%d" % (i + 1))
				anomaly.position = pos
				system.anomalies.append(anomaly)
				placed = true
				break
		if not placed:
			push_error(
				(
					"StarSystemGenerator: seed %d: no room for anomaly %d after %d tries"
					% [system.system_seed, i + 1, MAX_TRIES_PER_ANOMALY]
				)
			)


static func _is_clear_of_planets(system: StarSystem, pos: Vector3, clearance: float) -> bool:
	for planet: PlanetData in system.planets:
		if pos.distance_to(planet.position) < planet.radius_m + clearance:
			return false
	return true
