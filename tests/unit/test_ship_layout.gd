extends GutTest
## The ship layout data and the greybox built from it.

const LAYOUT := "res://data/ship/ship_layout.tres"
const SHIP_SCENE := "res://scenes/ship/ship.tscn"

var layout: ShipLayout


func before_all() -> void:
	layout = load(LAYOUT)


func test_has_exactly_the_four_gdd_rooms() -> void:
	var names := []
	for room in layout.rooms():
		names.append(room.display_name)
	names.sort()
	assert_eq(
		names,
		[
			"Airlock, Cargo & Armory Bay",
			"Bridge / Helm",
			"Engineering & Reactor Bay",
			"Living Quarters & Galley",
		],
		"one 4-room ship (GDD §3, §5)"
	)


func test_every_space_is_reachable_from_the_bridge() -> void:
	var seen := {&"bridge": true}
	var queue: Array[ShipSpace] = [layout.get_space(&"bridge")]
	while not queue.is_empty():
		var space: ShipSpace = queue.pop_front()
		for side: ShipSpace.Side in [
			ShipSpace.Side.NORTH, ShipSpace.Side.SOUTH, ShipSpace.Side.WEST, ShipSpace.Side.EAST
		]:
			for opening in layout.openings(space, side):
				var other: ShipSpace = opening["other"]
				if not seen.has(other.id):
					seen[other.id] = true
					queue.append(other)
	assert_eq(seen.size(), layout.spaces.size(), "no sealed-off rooms")


func test_doorways_are_tall_and_wide_enough_to_walk_through() -> void:
	for space in layout.spaces:
		for side: ShipSpace.Side in [
			ShipSpace.Side.NORTH, ShipSpace.Side.SOUTH, ShipSpace.Side.WEST, ShipSpace.Side.EAST
		]:
			for opening in layout.openings(space, side):
				assert_gte(
					float(opening["to"]) - float(opening["from"]),
					1.0,
					"%s doorway width" % space.id
				)
				assert_gte(
					float(opening["height"]),
					1.2,
					"%s doorway height (crawlways need a crouch)" % space.id
				)


func test_spaces_do_not_overlap() -> void:
	for a in layout.spaces:
		for b in layout.spaces:
			if a != b:
				assert_false(
					a.rect.grow(-0.01).intersects(b.rect.grow(-0.01)),
					"%s overlaps %s" % [a.id, b.id]
				)


func test_every_room_has_a_viewport() -> void:
	for room in layout.rooms():
		# A modelled shell lists its windows in the model (tools/blender/ship_bridge_spec.py).
		var has_view := room.shell != null or not room.windows.is_empty()
		assert_true(has_view, "%s has a window to watch the stars" % room.id)


func test_greybox_builds_shell_collision_hatches_and_windows() -> void:
	var ship: Ship = add_child_autofree(load(SHIP_SCENE).instantiate())
	await wait_physics_frames(2)
	for space in layout.spaces:
		var node := ship.greybox.get_node(String(space.id))
		var look := "ModelShell" if space.shell != null else "Shell"
		assert_not_null(node.get_node_or_null(look), "%s has a mesh" % space.id)
		assert_gt(node.get_node("Collision").get_child_count(), 4, "%s has walls" % space.id)
		if not space.windows.is_empty():
			assert_not_null(node.get_node_or_null("Windows"), "%s has glass" % space.id)
	assert_eq(ship.greybox.hatches.size(), 3, "one hatch per corridor")


func test_floor_holds_a_player_in_every_room() -> void:
	var ship: Ship = add_child_autofree(load(SHIP_SCENE).instantiate())
	await wait_physics_frames(2)
	var space_state := ship.get_world_3d().direct_space_state
	for space in layout.spaces:
		var c := space.center() + Vector3(0.3, 0, 0.3)
		var hit := space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(c + Vector3.UP, c + Vector3.DOWN)
		)
		assert_false(hit.is_empty(), "%s has a floor" % space.id)


func test_props_use_palette_materials_only() -> void:
	var ship: Ship = add_child_autofree(load(SHIP_SCENE).instantiate())
	await wait_process_frames(1)
	var bad := []
	for mesh_instance: MeshInstance3D in ship.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = mesh_instance.mesh
		if mesh == null or mesh_instance.get_parent() is ConsoleScreen:
			continue  # a console's glass shows its screen's viewport, not a palette colour
		for i in mesh.get_surface_count():
			var mat: Material = mesh_instance.get_active_material(i)
			var path: String = mat.resource_path if mat else ""
			var shader: Shader = (mat as ShaderMaterial).shader if mat is ShaderMaterial else null
			if shader and shader.resource_path == PilotConsole.CRT_SHADER:
				continue  # the pilot console's glass runs the shared CRT shader
			if not (path.begins_with(Palette.MATERIAL_DIR) or path == ShipGreybox.WINDOW_MATERIAL):
				bad.append("%s surface %d (%s)" % [mesh_instance.get_path(), i, path])
	assert_eq(bad, [], "every surface is a flat-shaded palette material")


func test_no_void_purple_inside_the_ship() -> void:
	var ship: Ship = add_child_autofree(load(SHIP_SCENE).instantiate())
	await wait_process_frames(1)
	for mesh_instance: MeshInstance3D in ship.find_children("*", "MeshInstance3D", true, false):
		if mesh_instance.mesh == null:
			continue
		for i in mesh_instance.mesh.get_surface_count():
			var mat: Material = mesh_instance.get_active_material(i)
			if mat and mat.resource_path.begins_with(Palette.MATERIAL_DIR):
				assert_false(
					Palette.is_void(mat.resource_path.get_file().get_basename()),
					"purple is reserved for The Nothing"
				)


func test_stacked_windows_leave_the_wall_between_them() -> void:
	var spans: Array[Array] = [[0.0, 3.0]]
	spans = ShipGreybox._cut_span(spans, 1.0, 1.5)
	spans = ShipGreybox._cut_span(spans, 2.0, 2.5)
	assert_eq(spans, [[0.0, 1.0], [1.5, 2.0], [2.5, 3.0]] as Array[Array], "two stacked holes")


func test_bridge_shell_has_the_parts_the_greybox_looks_up() -> void:
	var bridge := layout.get_space(&"bridge")
	assert_not_null(bridge.shell, "the bridge is a modelled shell")
	var node: Node = bridge.shell.instantiate()
	add_child_autofree(node)
	for part_name: String in ShipGreybox.SHELL_PARTS:
		assert_not_null(node.find_child(part_name, true, false), "shell has %s" % part_name)
	assert_false(bridge.outline.is_empty(), "collision follows the tapered outline")


func test_bridge_is_walkable_inside_its_outline_only() -> void:
	var bridge := layout.get_space(&"bridge")
	assert_true(bridge.contains_point(Vector3(0, 1, -20)), "the helm area")
	assert_false(bridge.contains_point(Vector3(3.8, 1, -28.5)), "the cut-off corner of the nose")
