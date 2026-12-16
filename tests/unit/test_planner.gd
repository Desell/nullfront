extends GutTest
## The Time & Fuel Planner: trip estimate and the screen that shows it.

const MAIN_SCENE := "res://scenes/main.tscn"
const MODEL: FlightModel = preload("res://data/ship/flight_model.tres")


func test_no_trip_costs_nothing() -> void:
	var trip := TravelEstimate.estimate(MODEL, 100000.0, 0.0)
	assert_eq(trip.seconds, 0.0)
	assert_eq(trip.fuel_kg, 0.0)
	assert_eq(TravelEstimate.estimate(null, 100000.0, 500.0).seconds, 0.0)


func test_a_short_trip_never_reaches_the_speed_cap() -> void:
	var trip := TravelEstimate.estimate(MODEL, 140000.0, 1000.0)
	assert_lt(trip.peak_speed_mps, MODEL.assist_max_speed_mps)
	assert_gt(trip.seconds, 0.0)
	assert_gt(trip.fuel_kg, 0.0)


func test_a_long_trip_cruises_at_the_cap_and_costs_more() -> void:
	var near := TravelEstimate.estimate(MODEL, 140000.0, 100000.0)
	var far := TravelEstimate.estimate(MODEL, 140000.0, 400000.0)
	assert_almost_eq(far.peak_speed_mps, MODEL.assist_max_speed_mps, 0.001)
	assert_gt(far.seconds, near.seconds)
	assert_almost_eq(far.fuel_kg, near.fuel_kg, 0.001, "cruise is free; only burns cost fuel")


func test_text_formats() -> void:
	assert_eq(PlannerScreen.time_text(75.0), "1:15")
	assert_eq(PlannerScreen.time_text(3725.0), "1:02:05")
	assert_eq(PlannerScreen.fuel_text(1249.6), "1250 KG")


func test_planner_follows_the_star_map_pick() -> void:
	var main: Main = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_physics_frames(2)
	var map := main.ship.star_map.screen.content as StarMapScreen
	var planner := main.ship.planner.screen.content as PlannerScreen
	assert_not_null(planner)
	assert_true(planner._empty.visible, "no pick: the notice shows")
	map.select_planet(0)
	assert_true(planner._rows.visible)
	assert_eq(planner.get_value("DESTINATION"), "PLANET 1")
	assert_ne(planner.get_value("TRAVEL TIME"), "")
	assert_ne(planner.get_value("FUEL COST"), "")
	map.select_planet(-1)
	assert_true(planner._empty.visible)


func _arrival_planet() -> PlanetData:
	var planet := PlanetData.new()
	planet.position = Vector3(0, 0, -50000)
	planet.radius_m = 3000.0
	return planet


func test_arrival_needs_to_be_close_and_slow() -> void:
	var planet := _arrival_planet()
	var near := planet.position + Vector3(0, 0, 3000.0 + Arrival.RANGE_M - 10.0)
	assert_true(Arrival.has_arrived(near, 0.0, planet))
	assert_false(Arrival.has_arrived(near, Arrival.MAX_SPEED_MPS + 1.0, planet), "fly-by")
	var far := planet.position + Vector3(0, 0, 3000.0 + Arrival.RANGE_M + 10.0)
	assert_false(Arrival.has_arrived(far, 0.0, planet))
	assert_false(Arrival.has_arrived(near, 0.0, null))


func test_screens_show_arrival_when_the_ship_reaches_the_planet() -> void:
	var main: Main = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_physics_frames(2)
	var map := main.ship.star_map.screen.content as StarMapScreen
	var planner := main.ship.planner.screen.content as PlannerScreen
	map.select_planet(0)
	assert_eq(map._destination.text, "DESTINATION: PLANET 1")
	assert_ne(planner._values["STATUS"].text, "ARRIVED AT PLANET 1")
	var planet: PlanetData = main.current_system.planets[0]
	var body: FlightBody = main.ship.flight.body
	body.position = planet.position + Vector3(0, 0, planet.radius_m + Arrival.RANGE_M / 2.0)
	body.velocity = Vector3.ZERO
	map.refresh()
	planner.refresh()
	assert_eq(map._destination.text, "ARRIVED: PLANET 1")
	assert_true(map._chart.arrived)
	assert_eq(planner._values["STATUS"].text, "ARRIVED AT PLANET 1")
	map.select_planet(-1)
	assert_false(map._chart.arrived)
