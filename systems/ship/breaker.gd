class_name Breaker
extends ToggleInteractable
## A circuit breaker on the Engineering breaker wall. Its on/off state is the
## one source of truth for whether its circuit has power; PowerGrid reads it.
##
## Owner: the server (state `on`, ToggleInteractable). GDD §3 (Engineering).

## The circuit it feeds (data/ship/circuits/*.tres).
@export var circuit: PowerCircuit


func _ready() -> void:
	if circuit:
		start_on = circuit.starts_on
		if label == "":
			label = "Breaker: %s" % circuit.display_name
	else:
		push_warning("%s: breaker has no circuit; PowerGrid ignores it" % name)
	add_to_group(PowerGrid.BREAKERS_GROUP)
	super()
