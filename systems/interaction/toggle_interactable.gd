class_name ToggleInteractable
extends Interactable
## A two-position control: breaker, lever, hatch, light switch.
##
## Press to flip. The moving part (moving_node) eases between its rest pose
## and the "on" pose (on_rotation_degrees / on_offset relative to rest).
##
## Owner: the server (state `on`); subclasses may refuse a switch.
## GDD §4 Ship Mastery (see Interactable).

signal toggled(on: bool)

@export_group("State")
@export var start_on := false
## Status words shown in the prompt for on and off.
@export var on_word := "on"
@export var off_word := "off"
@export_group("Moving part")
## Optional part that moves between the two positions.
@export var moving_node: Node3D
## True when the part is modelled in its "on" pose (e.g. a breaker handle
## modelled up); the rotation/offset below then give the "off" pose.
@export var rest_is_on := false
## Rotation of the "on" pose from rest, in degrees.
@export var on_rotation_degrees := Vector3.ZERO
## Offset of the "on" pose from rest, in metres.
@export var on_offset := Vector3.ZERO
## Seconds the part takes to move between the poses (0 = snap).
@export_range(0.0, 5.0, 0.01, "or_greater", "suffix:s") var move_time := 0.18

var _rest_transform := Transform3D.IDENTITY
var _tween: Tween


func _ready() -> void:
	if moving_node:
		_rest_transform = moving_node.transform
	super()


func is_on() -> bool:
	return bool(state.get("on", false))


func get_status_text() -> String:
	return on_word if is_on() else off_word


## Server only: switch to a position if allowed by _server_can_switch.
func server_set_on(on: bool) -> bool:
	if on == is_on() or not _server_can_switch(on):
		return false
	var new_state := state.duplicate()
	new_state["on"] = on
	set_state(new_state)
	return true


func _initial_state() -> Dictionary:
	return {"on": start_on}


func _server_handle(action: Action, _peer_id: int) -> void:
	if action == Action.PRIMARY_START:
		server_set_on(not is_on())


## Override to refuse a switch (e.g. a lever with no power).
func _server_can_switch(_on: bool) -> bool:
	return true


func _apply_state(new_state: Dictionary) -> void:
	var was_on := is_on()
	var first := state.is_empty()
	super(new_state)
	if first or was_on != is_on():
		toggled.emit(is_on())


func _update_visual() -> void:
	if moving_node == null:
		return
	var target := _rest_transform
	if is_on() != rest_is_on:
		var rot := on_rotation_degrees * (PI / 180.0)
		target = Transform3D(
			_rest_transform.basis * Basis.from_euler(rot), _rest_transform.origin + on_offset
		)
	if _tween:
		_tween.kill()
	if not is_inside_tree() or move_time <= 0.0:
		moving_node.transform = target
		return
	_tween = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_tween.tween_property(moving_node, "transform", target, move_time)
