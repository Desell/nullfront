extends GutTest
## The dev flight range (scenes/dev/flight_range.tscn, profiled in CI): its
## autopilot must actually take the helm and fly, or the profile measures a
## ship standing still.

const RANGE_SCENE := preload("res://scenes/dev/flight_range.tscn")


func test_autopilot_takes_the_helm_and_flies() -> void:
	var range_scene: Node = add_child_autofree(RANGE_SCENE.instantiate())
	await wait_physics_frames(30)
	var ship: Ship = range_scene.get_node("Ship")
	assert_eq(ship.helm.get_pilot(), multiplayer.get_unique_id(), "the local player has the helm")
	assert_not_null(ship.helm.input_override, "the autopilot drives the helm")
	assert_gt(ship.flight.body.forward_speed(), 0.0, "and the ship flies forward")


func test_autopilot_without_a_ship_stays_off() -> void:
	var autopilot := FlightAutopilot.new()
	add_child_autofree(autopilot)
	await wait_physics_frames(2)
	assert_false(autopilot.is_physics_processing(), "no ship: it reports an error and stops")
	assert_push_error("no ship")
