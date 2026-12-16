extends GutTest
## F4 free camera: takes the view, holds player input, restores it, changes no state.

const MAIN_SCENE := "res://scenes/main.tscn"


func _main() -> Main:
	var main: Main = (load(MAIN_SCENE) as PackedScene).instantiate()
	add_child_autofree(main)
	await wait_process_frames(2)
	return main


func test_toggle_takes_and_restores_the_view() -> void:
	var main := await _main()
	var player := main.local_player
	await wait_process_frames(30)  # let the player settle on the floor
	var before := player.global_position
	main._toggle_free_camera()
	var free: FreeCamera = main._free_camera
	assert_true(free.active, "free camera is on")
	assert_true(free.camera.current, "free camera has the view")
	assert_true(player.input_suspended, "player input is held")
	await wait_process_frames(3)
	assert_lt(player.global_position.distance_to(before), 0.05, "the player did not move")
	main._toggle_free_camera()
	assert_false(free.active, "free camera is off")
	assert_true(player.camera.current, "the player's camera is back")
	assert_false(player.input_suspended, "player input is released")


func test_pause_keeps_input_held_and_freezes_the_camera() -> void:
	var main := await _main()
	main._toggle_free_camera()
	var free: FreeCamera = main._free_camera
	main.hud.set_paused(true)
	main.hud.set_paused(false)
	await wait_process_frames(2)
	assert_true(main.local_player.input_suspended, "unpausing does not free the player")
	main.hud.set_paused(true)
	var at := free.camera.global_position
	Input.action_press("move_forward")
	await wait_process_frames(2)
	Input.action_release("move_forward")
	assert_eq(free.camera.global_position, at, "paused camera stays put")


func test_f4_has_its_own_key() -> void:
	var key := -1
	for event: InputEvent in InputMap.action_get_events("debug_free_camera"):
		key = (event as InputEventKey).physical_keycode
	assert_eq(key, KEY_F4)
