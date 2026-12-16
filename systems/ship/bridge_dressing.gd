class_name BridgeDressing
extends Node3D
## Furnishes the bridge from data: for each BridgeProp a visual node (the model with the
## painted look) and, separately, a static body with a box collider. Visuals and collision
## are different nodes, so a new look never changes where players can walk.

## Same layer as the greybox walls and the existing consoles.
const WORLD_LAYER := 1

@export var data: BridgeDressingData
## Existing station models (the three consoles) that get the painted look too.
@export var station_model_paths: Array[NodePath] = []

var _visuals: Dictionary = {}


func _ready() -> void:
	if data == null:
		push_error("BridgeDressing: no data")
		return
	for path: NodePath in station_model_paths:
		var model := get_node_or_null(path)
		if model == null:
			push_error("BridgeDressing: no station model at %s" % path)
			continue
		PaintedLook.apply(model)
	for prop: BridgeProp in data.props:
		_build(prop)


## The visual node of a prop, or null.
func visual_of(id: StringName) -> Node3D:
	return _visuals.get(id) as Node3D


func _build(prop: BridgeProp) -> void:
	if prop.model == null:
		push_error("BridgeDressing: %s has no model" % prop.id)
		return
	var root := Node3D.new()
	root.name = String(prop.id)
	root.position = prop.position
	root.rotation_degrees.y = prop.yaw_degrees
	add_child(root)
	var visual := prop.model.instantiate() as Node3D
	visual.name = "Visual"
	root.add_child(visual)
	PaintedLook.apply(visual)
	_visuals[prop.id] = visual
	if prop.collider_size == Vector3.ZERO:
		return
	var body := StaticBody3D.new()
	body.name = "Body"
	body.collision_layer = WORLD_LAYER
	body.collision_mask = 0
	root.add_child(body)
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = prop.collider_size
	shape.shape = box
	shape.position.y = prop.collider_size.y / 2.0
	body.add_child(shape)
