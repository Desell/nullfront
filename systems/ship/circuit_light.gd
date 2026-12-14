class_name CircuitLight
extends Light3D
## A lamp on a ship circuit. Goes dark when its breaker is off; an optional
## emissive mesh (the lamp's bulb) dims with it.

@export var circuit_id: StringName = &"lights_bridge"
@export var bulb: GeometryInstance3D


func _ready() -> void:
	add_to_group(PowerGrid.CONSUMERS_GROUP)


func set_powered(powered: bool) -> void:
	visible = powered
	if bulb:
		bulb.visible = powered
