extends GutTest
## Arrival and the bridge star map (QA playtest of main 15eff9c): the ship
## arrives clear of the asteroid field, can fly straight ahead or straight
## to any body of the system without meeting a rock, and the star map shows
## the system with live distances. Also the console header keeps a long
## title whole ("TIME & FUEL PLANNER").

const RULES_PATH := "res://data/star_systems/generation_rules.tres"
const UNIVERSE_SCENE := preload("res://scenes/exterior/universe.tscn")
const STAR_MAP_SCENE := preload("res://scenes/ui/star_map_screen.tscn")
const MAIN_SCENE := "res://scenes/main.tscn"
## Seeds checked for clear lanes.
const SEED_COUNT := 40
## A sphere around the whole hull (its spheres reach 25.5 m from the
## centre, data/ship/flight_model.tres), in metres.
const SHIP_PROBE_M := 30.0
## How far straight ahead must be clear, in metres.
const BOW_LINE_M := 30000.0


func _system(seed_value: int) -> StarSystem:
	return StarSystemGenerator.generate(load(RULES_PATH) as StarSystemRules, seed_value)


func test_the_arrival_point_is_well_clear_of_rocks() -> void:
	var field_node := AsteroidField.new()
	var field := field_node.build_field()
	var clear := field_node.clear_radius
	field_node.free()
	assert_gt(field.size(), 100, "the field is still there")
	assert_gt(field.nearest_surface_distance(Vector3.ZERO), clear * 0.85, "no rock near arrival")


func test_flying_straight_ahead_meets_no_rock() -> void:
	var field_node := AsteroidField.new()
	var field := field_node.build_field()
	field_node.free()
	var hit := field.sweep(Vector3.ZERO, Vector3.FORWARD * BOW_LINE_M, SHIP_PROBE_M)
	assert_false(hit["hit"], "the bow line (-Z) is clear")


func test_every_body_has_a_clear_lane_from_arrival() -> void:
	var field_node := AsteroidField.new()
	var blocked := 0
	var checked := 0
	for seed_value: int in SEED_COUNT:
		var system := _system(seed_value)
		field_node.lane_targets = Universe.lane_targets(system)
		var field := field_node.build_field()
		assert_gte(field.size(), field_node.count, "the scattered rocks moved out of the lanes")
		for target: Vector3 in field_node.lane_targets:
			checked += 1
			if field.sweep(Vector3.ZERO, target, SHIP_PROBE_M)["hit"]:
				blocked += 1
	field_node.free()
	assert_gte(checked, SEED_COUNT * 6, "star, 3 planets and at least 2 anomalies per seed")
	assert_eq(blocked, 0, "a straight flight to any body hits nothing")


func test_a_lane_through_the_field_moves_its_rocks() -> void:
	var field_node := AsteroidField.new()
	var through := field_node.field_center * 4.0  # a target behind the field
	var before := field_node.build_field()
	assert_true(before.sweep(Vector3.ZERO, through, SHIP_PROBE_M)["hit"], "the field is in the way")
	field_node.lane_targets = PackedVector3Array([through])
	var after := field_node.build_field()
	field_node.free()
	assert_false(after.sweep(Vector3.ZERO, through, SHIP_PROBE_M)["hit"], "the lane is open")


func test_the_universe_opens_lanes_for_its_system() -> void:
	var universe: Universe = add_child_autofree(UNIVERSE_SCENE.instantiate())
	var system := _system(1)
	universe.show_system(system)
	var field := universe.get_obstacles()
	for target: Vector3 in Universe.lane_targets(system):
		assert_false(field.sweep(Vector3.ZERO, target, SHIP_PROBE_M)["hit"])
	assert_eq(Universe.lane_targets(null).size(), 0)


func test_main_flies_with_the_laned_field_and_binds_the_star_map() -> void:
	var main: Main = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_physics_frames(2)
	var field := main.ship.flight.obstacles
	assert_eq(field, main.exterior.universe.get_obstacles(), "flight has the rebuilt field")
	for target: Vector3 in Universe.lane_targets(main.current_system):
		assert_false(field.sweep(Vector3.ZERO, target, SHIP_PROBE_M)["hit"])
	var screen := main.ship.star_map.screen.content as StarMapScreen
	assert_not_null(screen, "the star map console shows the star map screen")
	assert_eq(screen.system, main.current_system)
	assert_eq(screen.get_rows().size(), 2 + main.current_system.planets.size())


func test_the_star_map_lists_the_star_and_planets_with_distances() -> void:
	var screen: StarMapScreen = _screen()
	var system := _system(1)
	screen.bind(system, null)
	var rows := screen.get_rows()
	var star_gap := system.star_position.length() - system.star_radius_m
	assert_eq(rows[0], "STAR|%s" % StarMapScreen.distance_text(star_gap))
	for i: int in system.planets.size():
		var planet := system.planets[i]
		var gap := planet.position.length() - planet.radius_m
		assert_eq(rows[i + 1], "PLANET %d|%s" % [i + 1, StarMapScreen.distance_text(gap)])
	assert_eq(rows[-1], "ANOMALIES|%d" % system.anomalies.size())


func test_star_map_distances_follow_the_ship() -> void:
	var screen: StarMapScreen = _screen()
	var flight := ShipFlight.new()
	flight.model = load("res://data/ship/flight_model.tres") as FlightModel
	add_child_autofree(flight)
	var system := _system(1)
	screen.bind(system, flight)
	var planet := system.planets[0]
	flight.body.position = planet.position + Vector3(0, 0, planet.radius_m + 2500.0)
	screen.refresh()
	assert_eq(screen.get_rows()[1], "PLANET 1|2.5 KM", "2.5 km off its surface")
	assert_eq(screen._chart.ship_position, flight.body.position, "the ship mark moved")


func test_star_map_without_a_system_says_so() -> void:
	var screen: StarMapScreen = _screen()
	screen.bind(null, null)
	assert_eq(screen.get_rows().size(), 0)
	assert_true(screen._empty.visible)
	assert_eq(screen._empty.text, StarMapScreen.NO_DATA)
	screen.bind(_system(2), null)
	assert_false(screen._empty.visible, "a system replaces the notice")


func test_the_chart_frames_every_body_and_the_arrival_point() -> void:
	var screen: StarMapScreen = _screen()
	var system := _system(3)
	screen.bind(system, null)
	var chart: StarChart = screen._chart
	chart.size = Vector2(500, 330)
	var inside := Rect2(Vector2.ZERO, chart.size).grow(-StarChart.MARGIN + 0.5)
	var points: Array[Vector3] = [Vector3.ZERO, system.star_position]
	for planet: PlanetData in system.planets:
		points.append(planet.position)
	for point: Vector3 in points:
		assert_true(inside.has_point(chart.to_chart(point)), "%s is on the chart" % point)
	var up := chart.to_chart(Vector3.FORWARD * 1000.0) - chart.to_chart(Vector3.ZERO)
	assert_lt(up.y, 0.0, "the arrival heading (-Z) is up")


func test_picking_a_destination_marks_the_map_and_labels_the_planet() -> void:
	var main: Main = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_physics_frames(2)
	var screen := main.ship.star_map.screen.content as StarMapScreen
	var planets := main.current_system.planets.size()
	assert_eq(screen.get_picker_texts().size(), planets + 1, "a button per planet and CLEAR")
	var bodies: SystemBodies = main.exterior.universe.get_node("SystemBodies")
	assert_eq(bodies.get_label_texts()[0], "1", "labels match the map's numbers")
	screen.select_planet(1)
	assert_eq(screen.selected_planet, 1)
	assert_eq(screen._chart.selected_planet, 1)
	assert_eq(bodies.get_labels()[1].font_size, SystemBodies.DESTINATION_FONT_SIZE)
	assert_eq(bodies.get_labels()[0].font_size, SystemBodies.LABEL_FONT_SIZE)
	screen.select_planet(-1)
	assert_eq(bodies.get_labels()[1].font_size, SystemBodies.LABEL_FONT_SIZE)
	screen.select_planet(planets)  # out of range: refused
	assert_eq(screen.selected_planet, -1)
	assert_push_error_count(1)


func test_distance_text() -> void:
	assert_eq(StarMapScreen.distance_text(-5.0), "0 M")
	assert_eq(StarMapScreen.distance_text(850.4), "850 M")
	assert_eq(StarMapScreen.distance_text(42_460.0), "42.5 KM")
	assert_eq(StarMapScreen.distance_text(128_400.0), "128 KM")


func test_a_long_console_title_is_not_cut() -> void:
	var viewport := SubViewport.new()
	viewport.size = Vector2i(960, 600)
	add_child_autofree(viewport)
	var screen := CrtScreen.new()
	screen.title = "Time & Fuel Planner"
	viewport.add_child(screen)
	screen.set_user("Crew 1")
	await wait_process_frames(2)
	var title: Label = screen._title_label
	assert_eq(title.text, "TIME & FUEL PLANNER")
	assert_gte(title.size.x, title.get_minimum_size().x, "the whole title fits")
	assert_eq(screen.get_user_text(), "IN USE: CREW 1")


func _screen() -> StarMapScreen:
	var viewport := SubViewport.new()
	viewport.size = Vector2i(960, 600)
	add_child_autofree(viewport)
	var screen := STAR_MAP_SCENE.instantiate() as StarMapScreen
	screen.title = "Star map"
	viewport.add_child(screen)
	return screen
