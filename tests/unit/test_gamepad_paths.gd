extends GutTest
## Gamepad-only play through the real input path (docs/QA.md §2, layer 7):
## events go through Input.parse_input_event, the input map and the player
## controller, as a controller's would. The bindings are read from the input
## map, so a rebind in project.godot doesn't break the test.

const MAIN_SCENE := "res://scenes/main.tscn"

var main: Node3D
var player: PlayerController


func before_each() -> void:
	main = add_child_autofree(load(MAIN_SCENE).instantiate())
	player = main.local_player
	await wait_physics_frames(5)


func after_each() -> void:
	for action: StringName in [&"move_forward", &"look_left", &"jump"]:
		_send(action, false)
	Input.flush_buffered_events()


## The action's first gamepad event, pressed (full deflection) or released.
func _pad_event(action: StringName, pressed: bool) -> InputEvent:
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventJoypadMotion:
			var motion := event.duplicate() as InputEventJoypadMotion
			motion.axis_value = signf(motion.axis_value) * (1.0 if pressed else 0.0)
			return motion
		if event is InputEventJoypadButton:
			var button := event.duplicate() as InputEventJoypadButton
			button.pressed = pressed
			return button
	return null


func _send(action: StringName, pressed: bool) -> void:
	var event := _pad_event(action, pressed)
	if event:
		Input.parse_input_event(event)


func test_every_gameplay_action_has_a_gamepad_event() -> void:
	for action: StringName in [
		&"move_forward",
		&"move_back",
		&"move_left",
		&"move_right",
		&"look_left",
		&"look_right",
		&"look_up",
		&"look_down",
		&"jump",
		&"crouch",
		&"sprint",
		&"interact",
		&"interact_alt",
		&"pause"
	]:
		assert_not_null(_pad_event(action, true), "%s has a gamepad binding" % action)


func test_left_stick_walks_the_player_forward() -> void:
	var start := player.global_position
	var forward := -player.global_transform.basis.z
	_send(&"move_forward", true)
	await wait_physics_frames(45)
	_send(&"move_forward", false)
	var moved := (player.global_position - start).dot(forward)
	assert_gt(moved, 1.0, "the stick walked the player forward (%.2f m)" % moved)


func test_right_stick_turns_the_view() -> void:
	var yaw := player.rotation.y
	_send(&"look_left", true)
	await wait_process_frames(20)
	_send(&"look_left", false)
	assert_gt(player.rotation.y - yaw, 0.1, "looking left turns the player left")


func test_gamepad_jump_leaves_the_floor() -> void:
	await wait_until(func() -> bool: return player.is_on_floor(), 2.0)
	assert_true(player.is_on_floor(), "standing on the deck before the jump")
	_send(&"jump", true)
	await wait_physics_frames(6)
	_send(&"jump", false)
	assert_false(player.is_on_floor(), "the jump button jumped")
