class_name PressInteractable
extends Interactable
## A momentary push button. Each press bumps a counter in the state, so every
## peer sees the press (pressed is emitted on all of them).
##
## Owner: the server (state `presses`, the count, and `by`, the last peer).
## GDD §4 Ship Mastery (see Interactable).

signal pressed(peer_id: int)

## How long the button stays down before it comes back, in seconds.
const PRESS_HOLD_TIME := 0.08
## How long the button takes to come back up, in seconds.
const PRESS_RETURN_TIME := 0.15

## Optional node that dips while the button animates.
@export var button_node: Node3D
## How far the button moves when pressed, in its parent's space.
@export var press_offset := Vector3(0, 0, -0.02)

var _rest_position := Vector3.ZERO


func _ready() -> void:
	if button_node:
		_rest_position = button_node.position
	super()


func _initial_state() -> Dictionary:
	return {"presses": 0, "by": 0}


func _server_handle(action: Action, peer_id: int) -> void:
	if action == Action.PRIMARY_START:
		set_state({"presses": int(state["presses"]) + 1, "by": peer_id})


func _apply_state(new_state: Dictionary) -> void:
	var before := int(state.get("presses", 0))
	super(new_state)
	if int(state["presses"]) > before:
		pressed.emit(int(state["by"]))


func _update_visual() -> void:
	if button_node == null or int(state.get("presses", 0)) == 0:
		return
	button_node.position = _rest_position + press_offset
	var tween := create_tween()
	tween.tween_property(button_node, "position", _rest_position, PRESS_RETURN_TIME).set_delay(
		PRESS_HOLD_TIME
	)
