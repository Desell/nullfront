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
	assert_gt(
		flight.obstacles.nearest_surface_distance(Vector3.ZERO),
		0.0,
		"the ship starts clear of every rock"
	)


## Server grants the helm (range checks are covered by the walkthrough).
func take_helm() -> void:
	helm.set_state({"pilot": player.peer_id})


func test_taking_the_helm_puts_the_player_at_it() -> void:
	take_helm()
	assert_true(player.at_helm)
	assert_true(player.interactor.input_suspended, "the use key is free while flying")
	var stand := helm.global_transform * helm.pilot_stand
	assert_almost_eq(
		player.global_position.distance_to(stand.origin), 0.0, 0.01, "standing at the helm"
	)
	helm._server_receive(Interactable.Action.PRIMARY_START, player.peer_id)
	assert_false(player.at_helm, "use again to leave (the pilot is in range)")
	assert_false(player.interactor.input_suspended)


func test_helm_seats_the_camera_and_restores_it_on_leaving() -> void:
	var rest_y := player.camera.position.y
	var rest_fov := player.camera.fov
	take_helm()
	await wait_seconds(helm.seat_seconds + 0.2)
	assert_almost_eq(player.camera.position.y, rest_y - helm.pilot_eye_drop, 0.01, "seated")
	assert_almost_eq(player.camera.fov, helm.pilot_fov, 0.1, "wider view at the helm")
	helm.set_state({"pilot": 0})
	await wait_seconds(helm.seat_seconds + 0.2)
	assert_almost_eq(player.camera.position.y, rest_y, 0.01, "standing again")
	assert_almost_eq(player.camera.fov, rest_fov, 0.1, "on-foot view back")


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
	assert_true(
		player.camera.global_transform.is_equal_approx(eyes), "the pilot's view inside is steady"
	)
	var ext: ExteriorView = main.exterior
	var expected := (
		ext.ship_transform * (ship_pose.affine_inverse() * player.camera.global_transform)
	)
	assert_true(
		ext.camera.global_transform.is_equal_approx(expected),
		"the exterior camera turned with the ship"
	)
	assert_false(
		ext.ship_transform.basis.is_equal_approx(Basis.IDENTITY),
		"the ship is no longer facing its start"
	)


func test_flight_debug_text_shows_the_numbers() -> void:
	var text := Hud.flight_debug_text(flight)
	for word: String in ["SPEED", "FUEL", "HULL", "STEER", "SIM"]:
		assert_string_contains(text, word)
	var keys := Hud.flight_keys_text()
	assert_string_contains(keys, "[W/S] fwd/back", "keys come from the input map")
	assert_string_contains(keys, "[Q/E] roll")
	assert_string_contains(keys, "[F] leave helm")


func test_pausing_lets_go_of_the_controls() -> void:
	# Review finding 1: the ship kept burning on the last input while paused.
	take_helm()
	var burn := FlightInput.new()
	burn.thrust = Vector3(0, 0, 1)
	helm.input_override = burn
	await wait_physics_frames(10)
	main.hud.set_paused(true)
	await wait_physics_frames(3)
	var speed := flight.body.forward_speed()
	var fuel := flight.body.fuel.amount
	await wait_physics_frames(60)
	assert_almost_eq(flight.body.forward_speed(), speed, 0.001, "no thrust while paused")
	assert_eq(flight.body.fuel.amount, fuel, "no fuel burnt while paused")
	main.hud.set_paused(false)
	await wait_physics_frames(5)
	assert_gt(flight.body.forward_speed(), speed, "flying again after resume")


func test_stale_pilot_input_times_out() -> void:
	take_helm()
	var burn := FlightInput.new()
	burn.thrust = Vector3(0, 0, 1)
	helm.server_set_input(player.peer_id, burn)
	assert_eq(helm.take_pilot_input().thrust, Vector3(0, 0, 1), "fresh input counts")
	# Nothing new arrives (a frozen client): fake it by not sampling locally.
	helm.set_physics_process(false)
	await wait_physics_frames(helm.input_timeout_ticks + 2)
	assert_eq(helm.take_pilot_input().thrust, Vector3.ZERO, "old input is dropped")


func test_assist_toggle_survives_lost_packets() -> void:
	# Review finding 2: presses are a count sent every tick, not a one-off.
	take_helm()
	helm.set_physics_process(false)  # the test is the only sender
	var input := FlightInput.new()
	input.assist_presses = 1  # the packet carrying the press was lost...
	input.assist_presses = 2  # ...and the next one has two presses
	helm.server_set_input(player.peer_id, input)
	assert_false(helm.take_pilot_input().toggle_assist, "two presses cancel out")
	input = FlightInput.new()
	input.assist_presses = 3
	helm.server_set_input(player.peer_id, input)
	helm.server_set_input(player.peer_id, input.duplicate())  # repeated packet
	assert_true(helm.take_pilot_input().toggle_assist, "one new press flips assist once")
	assert_false(helm.take_pilot_input().toggle_assist, "and only once")
	var data := FlightInput.from_array(input.to_array())
	assert_eq(data.assist_presses, 3, "the count goes over the wire")


func test_leave_key_and_prompts() -> void:
	take_helm()
	assert_eq(helm.get_prompt(), "Leave  Helm")
	var leave := InputEventAction.new()
	leave.action = &"flight_leave_helm"
	leave.pressed = true
	helm._unhandled_input(leave)
	assert_eq(helm.get_pilot(), 0, "the leave key lets go of the helm")
	assert_false(player.at_helm)
	assert_eq(helm.get_prompt(), "Take  Helm  [free]")
	helm.set_state({"pilot": 7})
	assert_eq(
		helm.get_prompt(), "Helm  [crewed]", "others see it crewed, not a Leave they can't use"
	)


func test_use_key_does_not_roll_the_ship_when_taking_the_helm() -> void:
	# Review finding 5: E takes the helm and is also roll right.
	Input.action_press(&"flight_roll_right")
	take_helm()
	assert_eq(helm.sample_input().rotate.z, 0.0, "held use key ignored as roll")
	Input.action_release(&"flight_roll_right")
	assert_eq(helm.sample_input().rotate.z, 0.0)
	Input.action_press(&"flight_roll_right")
	assert_eq(helm.sample_input().rotate.z, 1.0, "a fresh press rolls")
	Input.action_release(&"flight_roll_right")


func test_dev_reset_key_restores_the_ship() -> void:
	# Review 2, finding 3: a breached hull needed a restart while play-testing.
	flight.body.hull = 0.0
	flight.body.fuel.amount = 0.0
	flight.body.position = Vector3(500, 0, 0)
	var reset := InputEventAction.new()
	reset.action = &"debug_reset_ship"
	reset.pressed = true
	main._unhandled_input(reset)
	assert_eq(flight.body.hull, flight.model.hull_max)
	assert_eq(flight.body.fuel.amount, flight.model.propellant_start_kg)
	assert_eq(flight.body.position, Vector3.ZERO)
	assert_true(flight.body.can_thrust())


func test_drive_breaker_in_engineering_cuts_the_thrusters() -> void:
	var breaker: Breaker = main.ship.get_node("Engineering/Breaker_drive")
	assert_true(flight.drive_powered)
	breaker.server_set_on(false)
	assert_false(flight.drive_powered, "Ship wires the drive circuit to flight")
	flight.tick(1.0 / 60.0, FlightInput.new())
	assert_false(flight.body.can_thrust())
	breaker.server_set_on(true)
	assert_true(flight.drive_powered)
