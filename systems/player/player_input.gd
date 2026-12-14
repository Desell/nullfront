class_name PlayerInput
extends RefCounted
## One physics tick of player intent. The controller reads it from the input
## map, or a test / bot fills it in directly.

var move := Vector2.ZERO  # x = right, y = forward, each -1..1
var jump := false
var crouch := false
var sprint := false


static func from_input_map() -> PlayerInput:
	var input := PlayerInput.new()
	input.move = Input.get_vector("move_left", "move_right", "move_back", "move_forward")
	input.jump = Input.is_action_just_pressed("jump")
	input.crouch = Input.is_action_pressed("crouch")
	input.sprint = Input.is_action_pressed("sprint")
	return input
