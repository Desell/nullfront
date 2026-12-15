class_name PlayerInput
extends RefCounted
## One physics tick of player intent. The controller reads it from the input
## map, or a test / bot fills it in directly.
##
## Owner: the local peer; never sent as is (movement is the player's own).
## GDD §3 (first-person).

## x = right, y = forward, each -1..1.
var move := Vector2.ZERO
## Jump this tick (one tick, like just_pressed).
var jump := false
## Crouch held.
var crouch := false
## Sprint held.
var sprint := false


## This tick's intent from the input map (keyboard, mouse, gamepad).
static func from_input_map() -> PlayerInput:
	var input := PlayerInput.new()
	input.move = Input.get_vector("move_left", "move_right", "move_back", "move_forward")
	input.jump = Input.is_action_just_pressed("jump")
	input.crouch = Input.is_action_pressed("crouch")
	input.sprint = Input.is_action_pressed("sprint")
	return input
