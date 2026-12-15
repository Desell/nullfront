extends GutTest
## Input map basics: keyboard/mouse and gamepad for every core action.

const REQUIRED_ACTIONS := [
	"move_forward",
	"move_back",
	"move_left",
	"move_right",
	"jump",
	"crouch",
	"sprint",
	"interact",
	"interact_alt",
	"flashlight",
	"pause",
	"console_leave",
]


func test_core_actions_exist() -> void:
	for action: String in REQUIRED_ACTIONS:
		assert_true(InputMap.has_action(action), "missing input action '%s'" % action)


func test_core_actions_have_keyboard_and_gamepad() -> void:
	for action: String in REQUIRED_ACTIONS:
		var has_kbm := false
		var has_pad := false
		for event in InputMap.action_get_events(action):
			has_kbm = has_kbm or event is InputEventKey or event is InputEventMouseButton
			has_pad = has_pad or event is InputEventJoypadButton or event is InputEventJoypadMotion
		assert_true(has_kbm, "'%s' needs a keyboard or mouse binding" % action)
		assert_true(has_pad, "'%s' needs a gamepad binding (Steam Deck / controllers)" % action)


func test_keys_use_physical_keycodes() -> void:
	# Physical keys keep WASD in the same place on AZERTY and other layouts.
	for action: String in REQUIRED_ACTIONS:
		for event in InputMap.action_get_events(action):
			if event is InputEventKey:
				assert_ne(
					event.physical_keycode, KEY_NONE, "'%s' should bind a physical key" % action
				)


func test_quit_is_a_debug_action_not_pause() -> void:
	# "pause" is reserved for the pause menu; the test bay quits on debug_quit.
	assert_true(InputMap.has_action("debug_quit"))
	var main_src := FileAccess.get_file_as_string("res://systems/boot/main.gd")
	assert_false(main_src.contains('"pause"):\n\t\tget_tree().quit()'), "pause must not quit")
