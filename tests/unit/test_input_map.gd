extends GutTest
## Input map basics: keyboard/mouse and gamepad for every core action.

const REQUIRED_ACTIONS := [
	"move_forward", "move_back", "move_left", "move_right",
	"jump", "crouch", "sprint", "interact", "interact_alt", "flashlight", "pause",
]


func test_core_actions_exist() -> void:
	for action in REQUIRED_ACTIONS:
		assert_true(InputMap.has_action(action), "missing input action '%s'" % action)


func test_core_actions_have_keyboard_and_gamepad() -> void:
	for action in REQUIRED_ACTIONS:
		var has_kbm := false
		var has_pad := false
		for event in InputMap.action_get_events(action):
			has_kbm = has_kbm or event is InputEventKey or event is InputEventMouseButton
			has_pad = has_pad or event is InputEventJoypadButton or event is InputEventJoypadMotion
		assert_true(has_kbm, "'%s' needs a keyboard or mouse binding" % action)
		assert_true(has_pad, "'%s' needs a gamepad binding (Steam Deck / controllers)" % action)


func test_keys_use_physical_keycodes() -> void:
	# Physical keys keep WASD in the same place on AZERTY and other layouts.
	for action in REQUIRED_ACTIONS:
		for event in InputMap.action_get_events(action):
			if event is InputEventKey:
				assert_ne(event.physical_keycode, KEY_NONE, "'%s' should bind a physical key" % action)
