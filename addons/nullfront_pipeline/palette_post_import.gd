@tool
extends EditorScenePostImportPlugin
## Replaces every imported material named "pal_<entry>" with the matching
## flat-shaded palette material, so models exported from Blender always use
## the project palette (GDD Appendix A). Unknown materials are reported.

const PaletteScript := preload("res://systems/art/palette.gd")


func _post_process(scene: Node) -> void:
	var stats := {"replaced": 0, "unknown": PackedStringArray()}
	_apply(scene, stats)
	for material_name: String in stats["unknown"]:
		push_warning(
			(
				"Nullfront import: material '%s' in %s is not a palette material (expected pal_<name>)."
				% [material_name, scene.name]
			)
		)


static func apply_palette(root: Node) -> Dictionary:
	var stats := {"replaced": 0, "unknown": PackedStringArray()}
	_apply(root, stats)
	return stats


static func _apply(node: Node, stats: Dictionary) -> void:
	if node is MeshInstance3D and node.mesh:
		var mesh: Mesh = node.mesh
		for surface: int in mesh.get_surface_count():
			var current := mesh.surface_get_material(surface)
			if current == null:
				continue
			var entry := PaletteScript.entry_from_blender_name(current.resource_name)
			if entry.is_empty():
				if not current.resource_name in stats["unknown"]:
					stats["unknown"].append(current.resource_name)
				continue
			mesh.surface_set_material(surface, PaletteScript.material(entry))
			stats["replaced"] += 1
	for child: Node in node.get_children():
		_apply(child, stats)
