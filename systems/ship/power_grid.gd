class_name PowerGrid
extends Node
## Works out which circuits have power from the breakers' replicated states,
## then switches every CircuitLight and tells listeners. It holds no state of
## its own, so it is the same on every peer.
##
## Owner: nobody; derived from the breakers (server-owned, ARCHITECTURE §7).
## GDD §3 (Engineering: power routing, circuit breakers).

signal circuit_changed(circuit_id: StringName, powered: bool)

const BREAKERS_GROUP := &"breakers"
const CONSUMERS_GROUP := &"circuit_consumers"

var _powered: Dictionary = {}  # StringName -> bool


func _ready() -> void:
	# Breakers live in sibling scenes that may become ready after us.
	_connect_breakers.call_deferred()


## Every breaker in the tree that has a circuit.
func get_breakers() -> Array[Breaker]:
	var result: Array[Breaker] = []
	for node: Node in get_tree().get_nodes_in_group(BREAKERS_GROUP):
		if node is Breaker and node.circuit:
			result.append(node)
	return result


## A circuit has power when it has at least one breaker and all of its
## breakers are on.
func is_powered(circuit_id: StringName) -> bool:
	return bool(_powered.get(circuit_id, false))


## Recomputes every circuit from the breakers and updates the lamps.
func refresh() -> void:
	var now: Dictionary = {}
	for breaker: Breaker in get_breakers():
		var id := breaker.circuit.id
		now[id] = bool(now.get(id, true)) and breaker.is_on()
	for id: StringName in now:
		if not _powered.has(id) or _powered[id] != now[id]:
			_powered[id] = now[id]
			circuit_changed.emit(id, now[id])
	for node: Node in get_tree().get_nodes_in_group(CONSUMERS_GROUP):
		var light := node as CircuitLight
		if light == null:
			push_warning(
				"PowerGrid: %s is in %s but is not a CircuitLight" % [node.name, CONSUMERS_GROUP]
			)
			continue
		light.set_powered(is_powered(light.circuit_id))


func _connect_breakers() -> void:
	for breaker: Breaker in get_breakers():
		if not breaker.toggled.is_connected(_on_breaker_toggled):
			breaker.toggled.connect(_on_breaker_toggled.unbind(1))
	refresh()


func _on_breaker_toggled() -> void:
	refresh()
