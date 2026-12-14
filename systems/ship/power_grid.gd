class_name PowerGrid
extends Node
## Works out which circuits have power from the breakers' replicated states,
## then switches every CircuitLight and tells listeners. It holds no state of
## its own, so it is the same on every peer.

signal circuit_changed(circuit_id: StringName, powered: bool)

const BREAKERS_GROUP := &"breakers"
const CONSUMERS_GROUP := &"circuit_consumers"

var _powered: Dictionary = {}  # StringName -> bool


func _ready() -> void:
	# Breakers live in sibling scenes that may become ready after us.
	_connect_breakers.call_deferred()


func _connect_breakers() -> void:
	for breaker in get_breakers():
		if not breaker.toggled.is_connected(_on_breaker_toggled):
			breaker.toggled.connect(_on_breaker_toggled.unbind(1))
	refresh()


func get_breakers() -> Array[Breaker]:
	var result: Array[Breaker] = []
	for node in get_tree().get_nodes_in_group(BREAKERS_GROUP):
		if node is Breaker and node.circuit:
			result.append(node)
	return result


## A circuit has power when it has at least one breaker and all of its
## breakers are on.
func is_powered(circuit_id: StringName) -> bool:
	return bool(_powered.get(circuit_id, false))


func refresh() -> void:
	var now: Dictionary = {}
	for breaker in get_breakers():
		var id := breaker.circuit.id
		now[id] = bool(now.get(id, true)) and breaker.is_on()
	for id: StringName in now:
		if not _powered.has(id) or _powered[id] != now[id]:
			_powered[id] = now[id]
			circuit_changed.emit(id, now[id])
	for consumer in get_tree().get_nodes_in_group(CONSUMERS_GROUP):
		if consumer.has_method("set_powered"):
			consumer.set_powered(is_powered(consumer.get("circuit_id")))


func _on_breaker_toggled() -> void:
	refresh()
