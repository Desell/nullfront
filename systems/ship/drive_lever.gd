class_name DriveLever
extends ToggleInteractable
## The bridge drive lever. Pull to engage cruise, push to cut it. It only
## engages while its circuit has power, and cuts out if the power goes.

signal refused

@export var power_grid: PowerGrid
@export var circuit_id: StringName = &"drive"


func _ready() -> void:
	if label == "":
		label = "Drive lever"
	verb = "Pull"
	on_word = "engaged"
	off_word = "idle"
	super()
	if power_grid:
		power_grid.circuit_changed.connect(_on_circuit_changed)


func _server_can_switch(on: bool) -> bool:
	if on and power_grid and not power_grid.is_powered(circuit_id):
		refused.emit()
		return false
	return true


func _on_circuit_changed(id: StringName, powered: bool) -> void:
	if id == circuit_id and not powered and multiplayer.is_server():
		server_set_on(false)


func _apply_state(new_state: Dictionary) -> void:
	super(new_state)
	verb = "Push" if is_on() else "Pull"
