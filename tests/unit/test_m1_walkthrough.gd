extends GutTest
## M1 "done when" (docs/PLAN.md): a player walks all 4 rooms, flips a
## breaker and uses a control (since M2: takes the helm and burns the main
## engine), and the stars visibly move past the viewports while the interior
## never jitters.
##
## A bot drives the real player controller and interactor through the real
## main scene: it walks waypoints, opens hatches it bumps into, and uses
## controls by looking at them and pressing "use".

const MAIN_SCENE := "res://scenes/main.tscn"
const ARRIVE := 0.35
const WAYPOINT_TIMEOUT := 12.0

var main: Node3D
var player: PlayerController
var input: PlayerInput
var _old_time_scale := 1.0


func before_all() -> void:
	_old_time_scale = Engine.time_scale
	Engine.time_scale = 4.0  # same fixed physics step, fewer real seconds


func after_all() -> void:
	Engine.time_scale = _old_time_scale


func before_each() -> void:
	main = add_child_autofree(load(MAIN_SCENE).instantiate())
	player = main.local_player
	input = PlayerInput.new()
	player.input_override = input
	await wait_physics_frames(5)


## Walks straight to a point (x, z), opening any closed hatch in the way.
func walk_to(x: float, z: float) -> bool:
	var target := Vector3(x, 0, z)
	var elapsed := 0.0
	while elapsed < WAYPOINT_TIMEOUT:
		var to := target - player.global_position
		to.y = 0
		if to.length() < ARRIVE:
			input.move = Vector2.ZERO
			return true
		player.set_look(atan2(-to.x, -to.z), 0.0)
		input.move = Vector2(0, 1)
		var hatch := player.interactor.target as Hatch
		if hatch and not hatch.is_on():
			player.interactor.press_primary()
			player.interactor.release_all()
		await wait_physics_frames(1)
		elapsed += get_physics_process_delta_time()
	input.move = Vector2.ZERO
	return false


## Turns to look at a node and presses use if the crosshair is on it.
func use(target: Interactable, look_at_offset := Vector3.ZERO) -> bool:
	var to := target.global_position + look_at_offset - player.get_eye_position()
	player.set_look(atan2(-to.x, -to.z), atan2(to.y, Vector2(to.x, to.z).length()))
	await wait_physics_frames(3)
	if player.interactor.target != target:
		return false
	player.interactor.press_primary()
	player.interactor.release_all()
	return true


func test_done_when_walk_all_rooms_flip_breaker_fly_stars_move() -> void:
	var ship: Ship = main.ship
	var exterior: ExteriorView = main.exterior
	var ship_pose := ship.global_transform
	var start_origin := exterior.ship_transform.origin

	# Galley (spawn) -> Bridge
	assert_true(await walk_to(0, -8), "cross the galley")
	assert_true(await walk_to(0, -14.8), "through the fore hatch to the bridge")
	# Round the holo table, through the bulkhead door, up to the helm
	assert_true(await walk_to(1.5, -16.0), "round the holo table")
	assert_true(await walk_to(1.5, -18.6), "past the table")
	assert_true(await walk_to(0, -19.8), "through the bulkhead door")
	# Take the helm and burn the main engine for 2 s
	assert_true(await walk_to(0, -21.6), "step up to the helm")
	var helm := ship.helm
	assert_true(await use(helm, Vector3(0, 1.0, 0)), "crosshair on the helm")
	assert_eq(helm.get_pilot(), player.peer_id, "took the helm")
	assert_true(player.at_helm, "the pilot stands at the helm")
	var burn := FlightInput.new()
	burn.thrust = Vector3(0, 0, 1)
	helm.input_override = burn
	await wait_seconds(2.0)
	helm.input_override = null
	assert_gt(ship.flight.body.forward_speed(), 25.0, "the ship picked up speed")
	helm.request(Interactable.Action.PRIMARY_START)
	assert_eq(helm.get_pilot(), 0, "left the helm")
	assert_false(player.at_helm, "walking again")

	# Back through the galley to Engineering
	assert_true(await walk_to(0, -19.8), "back through the bulkhead door")
	assert_true(await walk_to(1.5, -18.6), "round the holo table")
	assert_true(await walk_to(1.5, -16.0), "along the table")
	assert_true(await walk_to(0, -14.8), "to the bridge door")
	assert_true(await walk_to(0, -12), "back through the fore corridor")
	assert_true(await walk_to(0, 0.5), "through the galley to the mid corridor")
	assert_true(await walk_to(0, 3.2), "through the mid hatch into engineering")
	# Flip the galley lights breaker
	var breaker: Breaker = ship.get_node("Engineering/Breaker_lights_galley")
	assert_true(await walk_to(-4.6, 4.8), "step up to the breaker wall")
	assert_true(await use(breaker, Vector3(0, 0.33, 0)), "crosshair on the breaker")
	assert_false(breaker.is_on(), "breaker flipped off")
	assert_false(ship.power_grid.is_powered(&"lights_galley"), "galley circuit is dead")
	assert_false(
		(ship.get_node("Galley/LampPort/Light") as Light3D).visible, "galley lamps went out"
	)

	# Round the reactor to the aft corridor and the cargo bay
	assert_true(await walk_to(-3.0, 10.5), "round the reactor")
	assert_true(await walk_to(0, 11.5), "to the aft corridor")
	assert_true(await walk_to(0, 17.0), "through the aft hatch into the cargo bay")

	for room in ship.get_layout().rooms():
		assert_has(player.visited_spaces, room.id, "visited %s" % room.display_name)

	# Stars moved past the viewports...
	var travelled := exterior.ship_transform.origin.distance_to(start_origin)
	assert_gt(travelled, 300.0, "the ship flew through the universe")
	var dust: ShaderMaterial = exterior.universe.get_node("Dust").material_override
	assert_gt(
		(dust.get_shader_parameter("velocity") as Vector3).length(), 25.0, "star dust streams past"
	)
	# ...while the interior never moved.
	assert_eq(ship.global_transform, ship_pose, "the interior stayed exactly where it was")


func test_interior_is_still_while_cruising() -> void:
	# Flying fast and tumbling about every axis, with assist off so it keeps on.
	var body: FlightBody = main.ship.flight.body
	body.assist = false
	body.velocity = Vector3(20, -10, -160)
	body.angular_velocity = Vector3(0.3, 0.5, 0.8)
	await wait_physics_frames(20)
	var heights := []
	var positions := []
	for i in 60:
		await wait_physics_frames(1)
		heights.append(player.global_position.y)
		positions.append(player.global_position)
	assert_almost_eq(
		heights.max() - heights.min(), 0.0, 0.0005, "standing still means standing still"
	)
	assert_almost_eq(
		positions[0].distance_to(positions[-1]), 0.0, 0.0005, "no drift while the ship flies"
	)


func test_exterior_camera_follows_the_player_camera() -> void:
	await wait_process_frames(2)
	var ext: ExteriorView = main.exterior
	var expected: Transform3D = (
		ext.ship_transform
		* (main.ship.global_transform.affine_inverse() * player.camera.global_transform)
	)
	assert_true(
		ext.camera.global_transform.is_equal_approx(expected),
		"exterior camera mirrors the player's view"
	)
	assert_eq(ext.camera.fov, player.camera.fov)
