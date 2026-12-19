extends GutTest
## MVP ship kit (tools/blender/make_mvp_kit.py): every exported model must
## import with palette materials only, at the kit's metric sizes, with its
## moving parts as named nodes the game can animate.

const MODELS := {
	"res://assets/models/ship/ship_wall_2m.glb": Vector3(2.0, 3.0, 0.22),
	"res://assets/models/ship/ship_wall_viewport_2m.glb": Vector3(2.0, 3.0, 0.25),
	"res://assets/models/ship/ship_door_2m.glb": Vector3(2.0, 3.0, 0.3),
	"res://assets/models/ship/ship_floor_2m.glb": Vector3(2.0, 0.108, 2.0),
	"res://assets/models/ship/ship_floor_grate_2m.glb": Vector3(2.0, 0.1, 2.0),
	"res://assets/models/ship/ship_corridor_2m.glb": Vector3(2.0, 2.8, 2.0),
	"res://assets/models/props/prop_pilot_console.glb": Vector3.ZERO,
	"res://assets/models/props/prop_star_map_table.glb": Vector3.ZERO,
	"res://assets/models/crew/crew_suit_standing.glb": Vector3.ZERO,
}

const MOVING_PARTS := {
	"res://assets/models/ship/ship_door_2m.glb": ["door_leaf"],
	"res://assets/models/props/prop_pilot_console.glb":
	["lever_throttle_l", "lever_throttle_r", "lever_emergency_jump", "yoke"],
	"res://assets/models/props/prop_star_map_table.glb": ["hologram"],
}


func _mesh_instances(node: Node, found: Array[MeshInstance3D] = []) -> Array[MeshInstance3D]:
	if node is MeshInstance3D:
		found.append(node)
	for child in node.get_children():
		_mesh_instances(child, found)
	return found


func _bounds(root: Node3D) -> AABB:
	var total := AABB()
	var first := true
	for mi in _mesh_instances(root, []):
		var relative := root.global_transform.affine_inverse() * mi.global_transform
		var box := relative * mi.get_aabb()
		total = box if first else total.merge(box)
		first = false
	return total


func _instantiate(path: String) -> Node3D:
	var node: Node3D = load(path).instantiate()
	add_child_autofree(node)
	return node


func test_kit_models_use_only_palette_materials() -> void:
	for path: String in MODELS:
		var root := _instantiate(path)
		var meshes := _mesh_instances(root, [])
		assert_gt(meshes.size(), 0, "%s has meshes" % path)
		for mi in meshes:
			for surface in mi.mesh.get_surface_count():
				var mat := mi.mesh.surface_get_material(surface)
				assert_true(
					mat is ShaderMaterial,
					"%s/%s surface %d is a palette material" % [path, mi.name, surface]
				)
				if mat:
					assert_string_starts_with(mat.resource_path, Palette.MATERIAL_DIR)
					assert_false(
						mat.resource_path.get_file().begins_with("void_"),
						"void colours are reserved"
					)


func test_kit_pieces_fit_the_2m_grid() -> void:
	for path: String in MODELS:
		var size: Vector3 = MODELS[path]
		if size == Vector3.ZERO:
			continue
		var aabb := _bounds(_instantiate(path))
		assert_almost_eq(aabb.size, size, Vector3.ONE * 0.011, "%s size (Godot Y-up)" % path)
		assert_almost_eq(aabb.get_center().x, 0.0, 0.001, "%s centred in X" % path)
		assert_almost_eq(aabb.get_center().z, 0.0, 0.001, "%s centred in Z" % path)


func test_props_sit_on_the_floor_at_human_scale() -> void:
	for path: String in [
		"res://assets/models/props/prop_pilot_console.glb",
		"res://assets/models/props/prop_star_map_table.glb",
		"res://assets/models/crew/crew_suit_standing.glb"
	]:
		var aabb := _bounds(_instantiate(path))
		assert_almost_eq(aabb.position.y, 0.0, 0.001, "%s origin at the base" % path)
		assert_between(aabb.size.y, 0.9, 2.0, "%s is human scale" % path)


func test_moving_parts_are_named_nodes() -> void:
	for path: String in MOVING_PARTS:
		var root := _instantiate(path)
		for part_name: String in MOVING_PARTS[path]:
			var part := root.find_child(part_name, true, false)
			assert_not_null(part, "%s has node %s" % [path, part_name])
			if part:
				assert_true(part is Node3D)
