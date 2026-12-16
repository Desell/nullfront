extends GutTest
## Console focus (M2 #71, docs/UX.md §1.4) in the real main scene: use a
## console, the camera moves to its screen, the screen takes keyboard,
## mouse and gamepad input, Leave goes back; one user at a time, shown to
## the crew. Gamepad and key events go through Input.parse_input_event and
## the input map, as a device's would.

const FakePlayer := preload("res://tests/unit/fake_player.gd")
const LeveledScreen := preload("res://tests/fixtures/console/crt_screen_with_level.gd")

var main: Node3D
var player: PlayerController
var star_map: Console
var planner: Console


func before_each() -> void:
	main = add_child_autofree(load("res://scenes/main.tscn").instantiate())
	player = main.local_player
	player.input_override = PlayerInput.new()
	star_map = main.get_node("Ship/Bridge/StarMap")
	planner = main.get_node("Ship/Bridge/Planner")
	await wait_physics_frames(3)
	_stand_at(star_map)
	await wait_physics_frames(2)


func after_each() -> void:
	Input.flush_buffered_events()


## Puts the player in front of a console, looking at its screen.
func _stand_at(console: Console) -> void:
	player.global_position = console.global_transform * Vector3(0, 0.05, 0.85)
	player.velocity = Vector3.ZERO
	var to := console.screen.global_position - player.get_eye_position()
	player.set_look(atan2(-to.x, -to.z), atan2(to.y, Vector2(to.x, to.z).length()))


## The action's first event of a kind (key or pad), pressed or released.
func _event(action: StringName, pad: bool, pressed: bool) -> InputEvent:
	for event: InputEvent in InputMap.action_get_events(action):
		if pad and event is InputEventJoypadMotion:
			var motion := event.duplicate() as InputEventJoypadMotion
			motion.axis_value = signf(motion.axis_value) * (1.0 if pressed else 0.0)
			return motion
		if pad and event is InputEventJoypadButton:
			var button := event.duplicate() as InputEventJoypadButton
			button.pressed = pressed
			return button
		if not pad and event is InputEventKey:
			var key := event.duplicate() as InputEventKey
			key.pressed = pressed
			return key
	return null


func _tap(action: StringName, pad: bool) -> void:
	Input.parse_input_event(_event(action, pad, true))
	await wait_process_frames(2)
	Input.parse_input_event(_event(action, pad, false))
	await wait_process_frames(2)


func _use(console: Console) -> void:
	console._server_receive(Interactable.Action.PRIMARY_START, player.peer_id)


func test_consoles_start_free_with_their_name() -> void:
	for console: Console in [star_map, planner]:
		assert_eq(console.get_user(), 0)
		assert_eq(console.get_prompt(), "Use  %s" % console.label)
		assert_eq(console.screen.content.get_user_text(), "STANDBY")
	assert_string_contains(star_map.screen.content._title_label.text, "STAR MAP")


func test_interact_at_a_console_enters_console_focus() -> void:
	assert_eq(player.interactor.target, star_map, "the player looks at the star map")
	player.interactor.press_primary()
	assert_eq(star_map.get_user(), player.peer_id, "the server grants it")
	assert_eq(player.console, star_map)
	assert_true(player.interactor.input_suspended, "the use key drives the screen now")
	assert_eq(star_map.screen.content.get_user_text(), "IN USE: CREW 1", "the crew sees who")


func test_the_camera_moves_to_the_screen_and_back() -> void:
	var rest := player.camera.transform
	_use(star_map)
	await wait_seconds(star_map.focus_seconds + 0.1)
	var view := get_viewport().get_visible_rect().size
	var goal := star_map.screen.focus_transform(player.camera.fov, view.x / view.y)
	assert_almost_eq(player.camera.global_position.distance_to(goal.origin), 0.0, 0.01)
	var facing := -player.camera.global_basis.z
	assert_almost_eq(facing.dot(-star_map.screen.global_basis.z), 1.0, 0.001, "square on")
	star_map.request_leave()
	await wait_seconds(star_map.focus_seconds + 0.1)
	assert_null(player.console)
	assert_almost_eq(player.camera.transform.origin.distance_to(rest.origin), 0.0, 0.001)


func test_the_player_stands_still_in_console_focus() -> void:
	_use(star_map)
	await wait_physics_frames(5)
	var start := player.global_position
	player.input_override.move = Vector2(0, 1)
	await wait_physics_frames(30)
	assert_almost_eq(player.global_position.distance_to(start), 0.0, 0.02, "no walking")


func test_one_user_at_a_time_and_the_others_see_who() -> void:
	var other := Node3D.new()
	other.set_script(FakePlayer)
	other.peer_id = 2
	main.add_child(other)
	other.global_position = star_map.global_transform * Vector3(0.3, 0, 0.8)
	_use(star_map)
	star_map._server_receive(Interactable.Action.PRIMARY_START, 2)
	assert_eq(star_map.get_user(), player.peer_id, "peer 2 is refused while it is in use")
	assert_eq(star_map.get_prompt(), "Use  Star map  [in use: Crew 1]", "the prompt says why")
	star_map.server_leave(2)
	assert_eq(star_map.get_user(), player.peer_id, "only the user can leave it")
	star_map.server_leave(player.peer_id)
	star_map._server_receive(Interactable.Action.PRIMARY_START, 2)
	assert_eq(star_map.get_user(), 2, "free again: peer 2 gets it")
	assert_null(player.console, "and the local player is not in focus there")
	star_map.server_release_peer(2)
	assert_eq(star_map.get_user(), 0, "a user who goes away frees it")


func test_a_console_out_of_reach_is_refused() -> void:
	player.global_position = star_map.global_position + Vector3(0, 0, 8)
	_use(star_map)
	assert_eq(star_map.get_user(), 0)


func test_one_console_per_player() -> void:
	_use(star_map)
	_stand_at(planner)
	_use(planner)
	assert_eq(planner.get_user(), 0, "already at the star map")
	assert_eq(player.console, star_map)


func test_leaving_always_works_even_out_of_range() -> void:
	_use(star_map)
	player.global_position = star_map.global_position + Vector3(0, 0, 8)
	star_map.request_leave()
	assert_eq(star_map.get_user(), 0, "nobody is trapped at a console")


func test_leave_key_leaves_with_keyboard() -> void:
	_use(star_map)
	await _tap(Console.LEAVE_ACTION, false)
	assert_eq(star_map.get_user(), 0)
	assert_null(player.console)


func test_gamepad_only_confirm_and_back() -> void:
	# Entering is the on-foot Interact (pad X), which the interactor reads
	# only with the mouse captured; headless can't capture, so press it here.
	player.interactor.press_primary()
	assert_eq(player.console, star_map)
	await _tap(Console.LEAVE_ACTION, true)
	assert_null(player.console, "pad B leaves")
	player.interactor.release_all()
	player.interactor.press_primary()
	assert_eq(player.console, star_map)
	# Interact on the pad confirms the focused button (Leave, once focused).
	star_map.screen.content.leave_button.grab_focus()
	assert_eq(star_map.screen.viewport.gui_get_focus_owner(), star_map.screen.content.leave_button)
	await _tap(&"interact", true)
	assert_null(player.console, "pad interact confirmed the focused Leave button")


func test_walking_input_moves_screen_focus() -> void:
	var content := star_map.screen.content
	content._picker.free()  # the star map's own destination buttons would take focus
	var first := content.add_button("ONE")
	var second := content.add_button("TWO")
	_use(star_map)
	assert_eq(content.get_viewport().gui_get_focus_owner(), first, "focus starts on the body")
	await _tap(&"move_back", true)
	assert_eq(content.get_viewport().gui_get_focus_owner(), second, "left stick down moves focus")
	await _tap(&"move_forward", false)
	assert_eq(content.get_viewport().gui_get_focus_owner(), first, "W moves it back up")
	watch_signals(second)
	await _tap(&"move_back", false)
	await _tap(&"interact", false)
	assert_signal_emitted(second, "pressed", "E confirms the focused button")
	assert_eq(player.console, star_map, "and stays in console focus")


func test_pause_still_works_in_console_focus() -> void:
	_use(star_map)
	await _tap(&"pause", false)
	assert_true(player.input_suspended, "Esc opens the pause panel, it doesn't leave")
	assert_eq(player.console, star_map)
	await _tap(Console.LEAVE_ACTION, false)
	assert_eq(player.console, star_map, "no console input while paused")
	main.hud.set_paused(false)


func test_mouse_clicks_the_control_under_the_cursor() -> void:
	star_map.focus_seconds = 0.0
	_use(star_map)
	await wait_process_frames(2)
	var screen := star_map.screen
	var button_px := screen.content.leave_button.get_global_rect().get_center()
	var local := Vector3(
		(button_px.x / screen.resolution.x - 0.5) * screen.size_m.x,
		(0.5 - button_px.y / screen.resolution.y) * screen.size_m.y,
		0.0
	)
	var cursor := player.camera.unproject_position(screen.global_transform * local)
	for pressed: bool in [true, false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = pressed
		click.position = cursor
		assert_true(player.route_console_input(click), "the click lands on the glass")
	assert_null(player.console, "clicking Leave leaves")


func test_pixel_mapping_and_misses() -> void:
	var screen := star_map.screen
	var front := screen.global_transform * Vector3(0, 0, 0.5)
	var centre := screen.pixel_at(front, -screen.global_basis.z)
	assert_almost_eq(centre, Vector2(screen.resolution) / 2.0, Vector2(0.5, 0.5))
	var beside := screen.global_transform * Vector3(screen.size_m.x, 0, 0.5)
	assert_eq(screen.pixel_at(beside, -screen.global_basis.z), Vector2(-1, -1), "off the glass")
	assert_eq(screen.pixel_at(front, screen.global_basis.z), Vector2(-1, -1), "facing away")


func test_a_screen_without_a_crt_root_is_an_error() -> void:
	var screen := ConsoleScreen.new()
	screen.content_scene = load("res://scenes/props/console.tscn")
	add_child_autofree(screen)
	assert_push_error("is not a CrtScreen")
	assert_not_null(screen.content, "it falls back to a plain screen")


func test_console_pass_through_matches_the_global_actions() -> void:
	# A new global action (say a controls overlay) must keep working in
	# console focus, not be swallowed by the screen.
	var globals: Array = QaInputConflicts.load_contexts().get("global", [])
	var listed: Array[String] = []
	for action: StringName in PlayerController.CONSOLE_PASS_THROUGH:
		listed.append(String(action))
	listed.sort()
	var expected: Array[String] = []
	for action: Variant in globals:
		expected.append(String(action))
	expected.sort()
	assert_eq(listed, expected, "CONSOLE_PASS_THROUGH is input_contexts.json's global list")


func test_gamepad_a_confirms_on_a_screen() -> void:
	_use(star_map)
	star_map.screen.content.leave_button.grab_focus()  # default focus is a destination button
	var a := InputEventJoypadButton.new()
	a.button_index = JOY_BUTTON_A
	for pressed: bool in [true, false]:
		a.pressed = pressed
		Input.parse_input_event(a.duplicate())
		await wait_process_frames(2)
	assert_null(player.console, "A confirmed the focused Leave button")


func test_back_closes_a_screen_level_before_leaving() -> void:
	var screen := star_map.screen
	screen.content.queue_free()
	var leveled: CrtScreen = LeveledScreen.new()
	screen.viewport.add_child(leveled)
	screen.content = leveled
	leveled.leave_requested.connect(screen.leave_requested.emit)
	_use(star_map)
	await _tap(Console.LEAVE_ACTION, true)
	assert_eq(player.console, star_map, "the first B closed the screen's open level")
	await _tap(Console.LEAVE_ACTION, true)
	assert_null(player.console, "B at the top level leaves")


func test_leaving_with_b_does_not_crouch() -> void:
	player.input_override = null
	_use(star_map)
	await wait_physics_frames(2)
	var b := _event(Console.LEAVE_ACTION, true, true)
	Input.parse_input_event(b)
	await wait_physics_frames(10)
	assert_null(player.console)
	assert_false(player.is_crouching, "the held B was Leave, not crouch")
	Input.parse_input_event(_event(Console.LEAVE_ACTION, true, false))
	await wait_physics_frames(2)
	Input.parse_input_event(_event(&"crouch", true, true))
	await wait_physics_frames(2)
	assert_true(player.is_crouching, "a new press crouches again")
	Input.parse_input_event(_event(&"crouch", true, false))
