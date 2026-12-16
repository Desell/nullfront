@tool
class_name ShipHull
extends Node3D
## The ship's outer shell: the modelled hull (assets/models/ship/ship_hull.glb,
## built in Blender by tools/blender/make_ship_hull.py) in ship space, -Z bow.
##
## Visual only. No collision, no gameplay values: the interior, collision,
## room volumes and flight all live elsewhere. Parts are looked up by name in
## PART_NAMES, so any replacement hull model only needs the same part names.
## Backfaces are culled, so from inside the ship the hull is invisible and the
## windows still show space.

const MODEL: PackedScene = preload("res://assets/models/ship/ship_hull.glb")
const PART_NAMES: PackedStringArray = ["Hull", "Glow"]


func _ready() -> void:
	rebuild()


## Names of the parts a replacement hull model must provide.
static func part_names() -> PackedStringArray:
	return PART_NAMES


func get_part(part_name: String) -> MeshInstance3D:
	return find_child(part_name, true, false) as MeshInstance3D


func rebuild() -> void:
	for child: Node in get_children():
		remove_child(child)
		child.queue_free()
	var model: Node3D = MODEL.instantiate()
	add_child(model)
	for part_name: String in PART_NAMES:
		var part := get_part(part_name)
		if part != null:
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
