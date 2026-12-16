extends GutTest
## Generated star systems (#69, PLAN M2): same seed same system, every value
## inside the rules' ranges, every planet reachable, broken rules refused,
## and the planets drawn in the exterior universe at their positions.

const RULES_PATH := "res://data/star_systems/generation_rules.tres"
const FLIGHT_MODEL_PATH := "res://data/ship/flight_model.tres"
const UNIVERSE_SCENE := preload("res://scenes/exterior/universe.tscn")
const MAIN_SCENE := "res://scenes/main.tscn"
## Seeds checked in the range and reachability tests.
const SEED_COUNT := 300
const SEED := 4711
## Metres of float error allowed when comparing distances.
const EPSILON_M := 0.5


func _rules() -> StarSystemRules:
	return load(RULES_PATH) as StarSystemRules


## A plain-data snapshot of a system, to compare two generations exactly.
func _snapshot(system: StarSystem) -> Array:
	var out: Array = [
		system.system_seed, system.star_position, system.star_radius_m, system.countdown_hours
	]
	for planet: PlanetData in system.planets:
		(
			out
			. append(
				[
					planet.id,
					planet.biome.id,
					planet.orbit_radius_m,
					planet.orbit_angle_rad,
					planet.orbit_inclination_rad,
					planet.radius_m,
					planet.position,
					planet.landing_window_minutes,
				]
			)
		)
	for anomaly: AnomalyData in system.anomalies:
		out.append([anomaly.id, anomaly.position])
	return out


func test_the_rules_file_has_no_problems() -> void:
	var rules := _rules()
	assert_not_null(rules, "%s loads as StarSystemRules" % RULES_PATH)
	assert_eq(rules.get_problems(), PackedStringArray(), "no problems in %s" % RULES_PATH)


func test_same_seed_gives_the_same_system() -> void:
	var first := StarSystemGenerator.generate(_rules(), SEED)
	var second := StarSystemGenerator.generate(_rules(), SEED)
	assert_eq(_snapshot(first), _snapshot(second))


func test_different_seeds_give_different_systems() -> void:
	var first := StarSystemGenerator.generate(_rules(), SEED)
	var second := StarSystemGenerator.generate(_rules(), SEED + 1)
	assert_ne(_snapshot(first), _snapshot(second))


func test_every_value_is_inside_the_rules_ranges() -> void:
	var rules := _rules()
	var biome_ids: Array[StringName] = []
	for biome: Biome in rules.biomes:
		biome_ids.append(biome.id)
	for system_seed: int in SEED_COUNT:
		var system := StarSystemGenerator.generate(rules, system_seed)
		var where := "seed %d" % system_seed
		assert_between(system.countdown_hours, rules.countdown_hours_min, rules.countdown_hours_max)
		var arrival := system.star_position.length()
		assert_between(arrival, rules.arrival_distance_min_m, rules.arrival_distance_max_m, where)
		var bearing := rad_to_deg(Vector3.FORWARD.angle_to(system.star_position))
		assert_between(
			bearing,
			rules.arrival_bearing_min_deg - 0.01,
			rules.arrival_bearing_max_deg + 0.01,
			where
		)
		assert_between(system.planets.size(), rules.planet_count_min, rules.planet_count_max)
		assert_between(system.anomalies.size(), rules.anomaly_count_min, rules.anomaly_count_max)
		for planet: PlanetData in system.planets:
			assert_has(biome_ids, planet.biome.id, where)
			assert_between(
				planet.orbit_radius_m, rules.orbit_radius_min_m, rules.orbit_radius_max_m, where
			)
			assert_between(
				planet.radius_m, rules.planet_radius_min_m, rules.planet_radius_max_m, where
			)
			assert_lte(
				absf(rad_to_deg(planet.orbit_inclination_rad)),
				rules.orbit_inclination_max_deg,
				where
			)
			assert_almost_eq(
				planet.position.distance_to(system.star_position),
				planet.orbit_radius_m,
				EPSILON_M,
				"%s: %s sits on its orbit" % [where, planet.id]
			)
			var windows := planet.landing_window_minutes
			assert_gte(windows.size(), rules.landing_windows_min, where)
			assert_eq(windows, rules.landing_window_minutes.slice(0, windows.size()), where)


func test_every_planet_is_reachable() -> void:
	var rules := _rules()
	for system_seed: int in SEED_COUNT:
		var system := StarSystemGenerator.generate(rules, system_seed)
		for planet: PlanetData in system.planets:
			var where := "seed %d %s" % [system_seed, planet.id]
			var from_arrival := planet.position.length()
			assert_lte(from_arrival, rules.max_flight_distance_m, "%s within reach" % where)
			assert_gte(
				from_arrival - planet.radius_m,
				rules.clearance_m - EPSILON_M,
				"%s clear of the arrival point" % where
			)
			assert_gte(
				planet.position.distance_to(system.star_position),
				system.star_radius_m + planet.radius_m + rules.clearance_m - EPSILON_M,
				"%s outside the star" % where
			)
			for other: PlanetData in system.planets:
				if other == planet:
					continue
				assert_gte(
					planet.position.distance_to(other.position),
					planet.radius_m + other.radius_m + rules.clearance_m - EPSILON_M,
					"%s apart from %s" % [where, other.id]
				)
		for anomaly: AnomalyData in system.anomalies:
			for planet: PlanetData in system.planets:
				assert_gte(
					anomaly.position.distance_to(planet.position),
					planet.radius_m + rules.clearance_m - EPSILON_M,
					"seed %d %s outside %s" % [system_seed, anomaly.id, planet.id]
				)


func test_the_farthest_planet_is_minutes_away_at_cruise_speed() -> void:
	# The rules' reach (130 km) is sized from the flight assist's cruise cap;
	# this keeps the two data files in step (CODING_STANDARDS §10).
	var flight := load(FLIGHT_MODEL_PATH) as FlightModel
	var minutes := _rules().max_flight_distance_m / flight.assist_max_speed_mps / 60.0
	assert_between(minutes, 1.0, 6.0, "farthest planet is %.1f real minutes away" % minutes)


func test_broken_rules_are_refused_with_their_problems() -> void:
	var rules := _rules().duplicate() as StarSystemRules
	rules.countdown_hours_min = 50
	rules.planet_count_max = 9
	rules.biomes = []
	var problems := rules.get_problems()
	assert_eq(problems.size(), 3, "three problems: %s" % [problems])
	assert_null(StarSystemGenerator.generate(rules, SEED), "no system from broken rules")
	assert_push_error("countdown_hours")


func test_rules_that_would_crowd_the_star_are_refused() -> void:
	var rules := _rules().duplicate() as StarSystemRules
	rules.star_radius_m = rules.orbit_radius_min_m
	assert_eq(rules.get_problems().size(), 1)
	assert_string_contains(rules.get_problems()[0], "clear the star")


func test_rules_that_put_planets_out_of_reach_are_refused() -> void:
	var rules := _rules().duplicate() as StarSystemRules
	rules.max_flight_distance_m = rules.arrival_distance_max_m
	assert_eq(rules.get_problems().size(), 1)
	assert_string_contains(rules.get_problems()[0], "max_flight_distance_m")


func test_no_rules_is_an_error() -> void:
	assert_null(StarSystemGenerator.generate(null, SEED))
	assert_push_error("no rules")


func test_the_universe_draws_the_star_and_planets_at_their_positions() -> void:
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	var system := StarSystemGenerator.generate(_rules(), SEED)
	universe.show_system(system)
	var bodies: SystemBodies = universe.get_node("SystemBodies")
	assert_eq(bodies.body_count(), system.planets.size() + 1, "the star and every planet")
	assert_eq(universe.get_system(), system)
	var star: MeshInstance3D = bodies.get_node("Star")
	assert_almost_eq(star.global_position, system.star_position, Vector3.ONE * EPSILON_M)
	for planet: PlanetData in system.planets:
		var node: MeshInstance3D = bodies.get_node("Planet_%s" % planet.id)
		assert_almost_eq(node.global_position, planet.position, Vector3.ONE * EPSILON_M)
		assert_almost_eq((node.mesh as SphereMesh).radius, planet.radius_m, EPSILON_M)
		assert_eq(node.material_override, planet.biome.planet_material)


func test_the_camera_and_backdrop_reach_past_every_planet() -> void:
	# Planets are drawn where they are: the exterior camera must see past
	# the farthest one, and the backdrop stars must sit behind it.
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	var reach := _rules().max_flight_distance_m
	assert_gt(universe.far_radius, reach * 2.0, "backdrop beyond the system")
	assert_lt(universe.far_radius, ExteriorView.CAMERA_FAR, "backdrop inside the camera's reach")


func test_the_sun_lights_the_near_universe_from_the_star_direction() -> void:
	# The directional Sun lights only what is near the ship (dust,
	# asteroids); planets have the star's own light (test below).
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	var system := StarSystemGenerator.generate(_rules(), SEED)
	universe.show_system(system)
	var sun: DirectionalLight3D = universe.get_node("Sun")
	var shines := -sun.basis.z  # a directional light shines along its -Z
	assert_almost_eq(shines, -system.star_position.normalized(), Vector3.ONE * 1e-4)


func test_showing_no_system_clears_the_bodies() -> void:
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	universe.show_system(StarSystemGenerator.generate(_rules(), SEED))
	universe.show_system(null)
	var bodies: SystemBodies = universe.get_node("SystemBodies")
	assert_eq(bodies.body_count(), 0)


func test_planets_are_lit_from_the_star_not_from_one_direction() -> void:
	# A directional light can't face every orbit: the star's own light sits
	# at the star and reaches every planet, and the Sun leaves the bodies out.
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	var system := StarSystemGenerator.generate(_rules(), SEED)
	universe.show_system(system)
	var bodies: SystemBodies = universe.get_node("SystemBodies")
	var light := bodies.get_star_light()
	assert_not_null(light, "the star has a light")
	assert_almost_eq(light.global_position, system.star_position, Vector3.ONE * EPSILON_M)
	assert_eq(light.light_cull_mask, SystemBodies.BODY_LAYER, "it lights only the bodies")
	for planet: PlanetData in system.planets:
		var node: MeshInstance3D = bodies.get_node("Planet_%s" % planet.id)
		assert_eq(node.layers, SystemBodies.BODY_LAYER, "%s is on the body layer" % planet.id)
		var far_side := planet.position.distance_to(system.star_position) + planet.radius_m
		assert_gt(light.omni_range, far_side, "%s is inside the star light's reach" % planet.id)
	var sun: DirectionalLight3D = universe.get_node("Sun")
	assert_eq(sun.light_cull_mask & SystemBodies.BODY_LAYER, 0, "the Sun leaves the bodies out")
	universe.show_system(null)
	assert_null(bodies.get_star_light(), "no system, no star light")


func test_showing_a_system_twice_in_one_frame_keeps_the_body_names() -> void:
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	var system := StarSystemGenerator.generate(_rules(), SEED)
	universe.show_system(StarSystemGenerator.generate(_rules(), SEED + 1))
	universe.show_system(system)
	var bodies: SystemBodies = universe.get_node("SystemBodies")
	var star: MeshInstance3D = bodies.get_node("Star")
	assert_almost_eq(star.global_position, system.star_position, Vector3.ONE * EPSILON_M)
	for planet: PlanetData in system.planets:
		assert_not_null(bodies.get_node_or_null("Planet_%s" % planet.id), "%s" % planet.id)


func test_the_game_starts_in_the_system_of_its_seed() -> void:
	var main: Main = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_process_frames(2)
	assert_not_null(main.current_system, "Main generated the current system")
	var expected := StarSystemGenerator.generate(main.system_rules, main.system_seed)
	assert_eq(_snapshot(main.current_system), _snapshot(expected), "from system_seed")
	assert_eq(main.exterior.universe.get_system(), main.current_system, "and shows it outside")
