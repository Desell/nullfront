extends GutTest
## M2 helm in the real main scene: take the helm, fly, and the interior stays
## decoupled from the exterior (GDD §3) while the ship turns and moves.

var main: Node3D
var player: PlayerController
var helm: HelmControl
var flight: ShipFlight


func before_each() -> void:
	main = add_child_autofree(load("res://scenes/main.tscn").instantiate())
	player = main.local_player
	player.input_override = PlayerInput.new()
	helm = main.ship.helm
	flight = main.ship.flight
	await wait_physics_frames(3)


func test_main_wires_flight_to_exterior_and_asteroids() -> void:
	assert_eq(main.exterior.flight, flight)
	assert_not_null(flight.obstacles, "the universe's asteroid field is the flight's obstacle set")
	assert_gt(flight.obstacles.size(), 100)
	assert_gt(flight.obstacles.nearest_surface_distance(Vector3.ZERO), 0.0, "the ship starts clear of every rock")


## Server grants the helm (range checks are covered by the walkthrough).
func take_helm() -> void:
	helm.set_state({"pilot": player.peer_id})


func test_taking_the_helm_puts_the_player_at_it() -> void:
	take_helm()
	assert_true(player.at_helm)
	assert_true(player.interactor.input_suspended, "the use key is free while flying")
	var stand := helm.global_transform * helm.pilot_stand
	assert_almost_eq(player.global_position.distance_to(stand.origin), 0.0, 0.01, "standing at the helm")
	helm._server_receive(Interactable.Action.PRIMARY_START, player.peer_id)
	assert_false(player.at_helm, "use again to leave (the pilot is in range)")
	assert_false(player.interactor.input_suspended)


func test_flying_turns_the_universe_not_the_interior() -> void:
	var ship_pose: Transform3D = main.ship.global_transform
	take_helm()
	await wait_physics_frames(30)  # settle onto the deck after stepping up
	var eyes := player.camera.global_transform
	var input := FlightInput.new()
	input.thrust = Vector3(0, 0, 1)
	input.rotate = Vector3(0.5, 1, 0)
	helm.input_override = input
	await wait_seconds(1.5)
	helm.input_override = null
	await wait_process_frames(2)
	assert_gt(flight.body.forward_speed(), 5.0, "the helm's input reached the flight model")
	assert_gt(flight.body.angular_velocity.length(), 0.1, "and turned the ship")
	assert_eq(main.ship.global_transform, ship_pose, "the interior never moved")
	assert_true(player.camera.global_transform.is_equal_approx(eyes), "the pilot's view inside is steady")
	var ext: ExteriorView = main.exterior
	var expected := ext.ship_transform * (ship_pose.affine_inverse() * player.camera.global_transform)
	assert_true(ext.camera.global_transform.is_equal_approx(expected), "the exterior camera turned with the ship")
	assert_false(ext.ship_transform.basis.is_equal_approx(Basis.IDENTITY), "the ship is no longer facing its start")


func test_flight_debug_text_shows_the_numbers() -> void:
	var text := Hud.flight_debug_text(flight)
	for word in ["SPEED", "FUEL", "HULL", "STEER", "SIM"]:
		assert_string_contains(text, word)
