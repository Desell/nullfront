class_name Breaker
extends ToggleInteractable
## A circuit breaker on the Engineering breaker wall. Its on/off state is the
## one source of truth for whether its circuit has power; PowerGrid reads it.

@export var circuit: PowerCircuit


func _ready() -> void:
	if circuit:
		start_on = circuit.starts_on
		if label == "":
			label = "Breaker: %s" % circuit.display_name
	add_to_group(PowerGrid.BREAKERS_GROUP)
	super()
