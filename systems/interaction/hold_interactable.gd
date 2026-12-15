class_name HoldInteractable
extends Interactable
## Hold the use key for hold_time seconds to flip it (e.g. floodlights).
## Letting go early resets it. The server times the hold; clients only get
## start/stop/complete messages and estimate the bar in between.
##
## Owner: the server (state `on`, `holding`; the hold timer is server-only).
## GDD §4 Ship Mastery (see Interactable).

signal toggled(on: bool)

## How long the use key must be held, in seconds.
@export_range(0.05, 10.0, 0.05, "or_greater", "suffix:s") var hold_time := 1.5
@export var start_on := false
@export var on_word := "on"
@export var off_word := "off"

var _holder := 0  # server: peer holding it, 0 = nobody
var _progress := 0.0  # server: 0..1
var _local_started := -1.0  # every peer: when the current hold began (s)


func _physics_process(delta: float) -> void:
	if _holder == 0 or not multiplayer.is_server():
		return
	if not peer_in_range(_holder):
		_release()
		return
	_progress += delta / hold_time
	if _progress >= 1.0:
		_holder = 0
		_progress = 0.0
		_publish(not is_on(), false)


func is_on() -> bool:
	return bool(state.get("on", false))


func get_status_text() -> String:
	return on_word if is_on() else off_word


## 0..1 while someone holds it (estimated on every peer), else -1.
func get_hold_progress() -> float:
	if not bool(state.get("holding", false)) or _local_started < 0.0:
		return -1.0
	return clampf((_now() - _local_started) / hold_time, 0.0, 1.0)


func _initial_state() -> Dictionary:
	return {"on": start_on, "holding": false}


func _server_handle(action: Action, peer_id: int) -> void:
	match action:
		Action.PRIMARY_START:
			if _holder == 0:
				_holder = peer_id
				_progress = 0.0
				_publish(is_on(), true)
		Action.PRIMARY_END:
			if _holder == peer_id:
				_release()


func _release() -> void:
	_holder = 0
	_progress = 0.0
	_publish(is_on(), false)


func _publish(on: bool, holding: bool) -> void:
	set_state({"on": on, "holding": holding})


func _apply_state(new_state: Dictionary) -> void:
	var was_on := is_on()
	var first := state.is_empty()
	super(new_state)
	_local_started = _now() if bool(state["holding"]) else -1.0
	if first or was_on != is_on():
		toggled.emit(is_on())


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0
