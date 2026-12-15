extends GutTest
## No two actions read in the same input context share a binding (town hall
## A10, #61). Contexts are in tools/godot/qa/input_contexts.json; the checker
## is QaInputConflicts. Carry-over between contexts (E takes the helm and
## rolls, #11 finding 5) is a different check, in test_helm_flight.gd.

var data: Dictionary


func before_each() -> void:
	data = QaInputConflicts.load_contexts()


func test_contexts_file_loads() -> void:
	assert_false(data.is_empty(), "%s parses" % QaInputConflicts.CONTEXTS_PATH)
	assert_gt((data.get("contexts", {}) as Dictionary).size(), 0, "it lists contexts")


func test_a_missing_contexts_file_is_an_error_not_silence() -> void:
	assert_eq(QaInputConflicts.load_contexts("res://tests/no_such_contexts.json"), {})
	assert_push_error("no contexts file at res://tests/no_such_contexts.json")


func test_every_action_is_in_exactly_one_context() -> void:
	# A new action must be placed in a context, or it escapes the conflict check.
	assert_eq(QaInputConflicts.unlisted_or_missing(data), [] as Array[String])


func test_no_two_actions_in_one_context_share_a_binding() -> void:
	assert_eq(QaInputConflicts.conflicts(data), [] as Array[String])


func test_a_shared_key_in_one_context_is_found() -> void:
	# Deliberately broken build (docs/QA.md §9): bind E to flashlight too, so
	# on foot E would both interact and toggle the light.
	var key := InputEventKey.new()
	key.physical_keycode = KEY_E
	InputMap.action_add_event(&"flashlight", key)
	var found := QaInputConflicts.conflicts(data)
	InputMap.action_erase_event(&"flashlight", key)
	assert_eq(found.size(), 1, str(found))
	if found.size() == 1:
		assert_string_contains(found[0], "on_foot")
		assert_string_contains(found[0], "interact")
		assert_string_contains(found[0], "flashlight")


func test_a_modifier_binding_clashes_with_the_plain_key() -> void:
	# Godot fires an action bound to E on Shift+E too.
	var key := InputEventKey.new()
	key.physical_keycode = KEY_E
	key.shift_pressed = true
	InputMap.action_add_event(&"flashlight", key)
	var found := QaInputConflicts.conflicts(data)
	InputMap.action_erase_event(&"flashlight", key)
	assert_eq(found.size(), 1, str(found))
	if found.size() == 1:
		assert_string_contains(found[0], "interact and flashlight")


func test_a_global_action_clashes_in_every_context() -> void:
	# Pause on W would pause while walking and while thrusting.
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	InputMap.action_add_event(&"pause", key)
	var found := QaInputConflicts.conflicts(data)
	InputMap.action_erase_event(&"pause", key)
	var joined := "\n".join(found)
	assert_string_contains(joined, "on_foot")
	assert_string_contains(joined, "helm")


func test_pad_buttons_and_stick_directions_clash_too() -> void:
	var button := InputEventJoypadButton.new()
	button.button_index = JOY_BUTTON_A  # jump
	InputMap.action_add_event(&"sprint", button)
	var stick := InputEventJoypadMotion.new()
	stick.axis = JOY_AXIS_RIGHT_X
	stick.axis_value = 1.0  # yaw right
	InputMap.action_add_event(&"flight_roll_right", stick)
	var found := QaInputConflicts.conflicts(data)
	InputMap.action_erase_event(&"sprint", button)
	InputMap.action_erase_event(&"flight_roll_right", stick)
	assert_eq(found.size(), 2, str(found))
	var joined := "\n".join(found)
	assert_string_contains(joined, "jump and sprint")
	assert_string_contains(joined, "flight_yaw_right and flight_roll_right")


func test_opposite_stick_directions_and_other_contexts_do_not_clash() -> void:
	# Same physical input in different contexts (W walks and thrusts) and the
	# two ends of one axis are not conflicts.
	var left := InputEventJoypadMotion.new()
	left.axis = JOY_AXIS_LEFT_Y
	left.axis_value = -1.0
	var right := left.duplicate() as InputEventJoypadMotion
	right.axis_value = 1.0
	assert_ne(QaInputConflicts.binding_id(left), QaInputConflicts.binding_id(right))
	var only_on_foot := {"global": [], "contexts": {"a": ["move_forward"], "b": ["flight_forward"]}}
	assert_eq(QaInputConflicts.conflicts(only_on_foot), [] as Array[String])


func test_project_actions_are_the_projects_own() -> void:
	var actions := QaInputConflicts.project_actions()
	assert_has(actions, "pause")
	assert_has(actions, "flight_roll_right")
	assert_does_not_have(actions, "ui_accept", "Godot's built-in ui_* actions are left out")


func test_an_unlisted_action_is_reported() -> void:
	# A project action named ui_* (UX.md proposes UI back) must be placed too.
	var actions: Array[String] = ["jump", "ui_leave_console"]
	var found := QaInputConflicts.unlisted_or_missing(data, actions)
	assert_eq(found, ["ui_leave_console is in the input map but in no context"] as Array[String])
	var stale := {"global": ["no_such_action"], "contexts": {"a": ["jump", "jump"]}}
	var problems := "\n".join(QaInputConflicts.unlisted_or_missing(stale))
	assert_string_contains(problems, "no_such_action is listed but not in the input map")
	assert_string_contains(problems, "jump is listed more than once")
