class_name CircuitLight
extends Light3D
## A lamp on a ship circuit. Goes dark when its breaker is off; an optional
## emissive mesh (the lamp's bulb) dims with it.
##
## Owner: nobody; PowerGrid switches it from the breakers' replicated state.
## GDD §3 (Engineering: power routing) and Appendix A (interior lighting).

## Id of the PowerCircuit it hangs on (data/ship/circuits/).
@export var circuit_id: StringName = &"lights_bridge"
## Emissive mesh shown only with power (optional).
@export var bulb: GeometryInstance3D


func _ready() -> void:
	add_to_group(PowerGrid.CONSUMERS_GROUP)


## Lamp and bulb on with power, off without (called by PowerGrid).
func set_powered(powered: bool) -> void:
	visible = powered
	if bulb:
		bulb.visible = powered
