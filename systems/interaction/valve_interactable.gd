class_name ValveInteractable
extends Interactable
## A hand wheel: hold use to open, hold alt-use to close. The opening (0..1)
## changes at turn_rate per second while held. The server turns it and sends
## the value at most 10 times a second (once per SEND_INTERVAL or longer)
## while it moves, and once when it stops.
##
## Owner: the server (state `opening`, 0..1).
## GDD §3 / §4 (fuel and coolant valves; see Interactable).

signal opening_changed(opening: float)

## Least seconds between state sends while the wheel turns.
const SEND_INTERVAL := 0.1

## Opening at start, as a fraction 0..1 of full travel.
@export_range(0.0, 1.0, 0.01) var start_opening := 0.0
## Fraction of full travel per second.
@export_range(0.0, 2.0, 0.01, "or_greater") var turn_rate := 0.35
## Wheel part to spin (optional).
@export var wheel_node: Node3D
## Turns of the wheel from shut to fully open.
@export_range(0.0, 10.0, 0.25, "or_greater") var full_turns := 2.0
## Axis the wheel spins about, in wheel_node's own space (its rest pose).
@export var spin_axis := Vector3.FORWARD

var _turning := 0  # server: +1 opening, -1 closing, 0 idle
var _turner := 0  # server: peer turning it
var _opening := 0.0  # server: exact value
var _since_send := 0.0
var _wheel_rest := Basis.IDENTITY


func _ready() -> void:
	if wheel_node:
		_wheel_rest = wheel_node.basis
	super()
	_opening = get_opening()


func _physics_process(delta: float) -> void:
	if _turning == 0 or not multiplayer.is_server():
		return
	if not peer_in_range(_turner):
		_stop()
		return
	_opening = clampf(_opening + _turning * turn_rate * delta, 0.0, 1.0)
	_since_send += delta
	if _since_send >= SEND_INTERVAL or _opening <= 0.0 or _opening >= 1.0:
		_since_send = 0.0
		set_state({"opening": _opening})
	if _opening <= 0.0 or _opening >= 1.0:
		_stop()


## Current opening, a fraction 0..1 of full travel.
func get_opening() -> float:
	return float(state.get("opening", 0.0))


func get_status_text() -> String:
	return "%d%% open" % roundi(get_opening() * 100.0)


func _initial_state() -> Dictionary:
	return {"opening": clampf(start_opening, 0.0, 1.0)}


func _server_handle(action: Action, peer_id: int) -> void:
	match action:
		Action.PRIMARY_START, Action.ALT_START:
			_turner = peer_id
			_turning = 1 if action == Action.PRIMARY_START else -1
		Action.PRIMARY_END, Action.ALT_END:
			if peer_id == _turner:
				_stop()


func _stop() -> void:
	_turning = 0
	_turner = 0
	set_state({"opening": _opening})


func _apply_state(new_state: Dictionary) -> void:
	super(new_state)
	opening_changed.emit(get_opening())


func _update_visual() -> void:
	if wheel_node:
		var angle := -get_opening() * full_turns * TAU
		wheel_node.basis = _wheel_rest * Basis(spin_axis.normalized(), angle)
