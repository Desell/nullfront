extends GutTest
## Blender -> Godot pipeline: the test cube exported by
## tools/blender/make_test_cube.py must arrive flat-shaded and in the palette.

const PalettePostImport := preload("res://addons/nullfront_pipeline/palette_post_import.gd")
const TEST_CUBE := "res://assets/models/test/test_cube.glb"


func _mesh_instances(node: Node, found: Array[MeshInstance3D] = []) -> Array[MeshInstance3D]:
	if node is MeshInstance3D:
		found.append(node)
	for child in node.get_children():
		_mesh_instances(child, found)
	return found


func test_test_cube_uses_palette_materials() -> void:
	var cube: Node = autofree(load(TEST_CUBE).instantiate())
	var meshes := _mesh_instances(cube)
	assert_eq(meshes.size(), 1, "test cube should be one mesh")
	var used := PackedStringArray()
	for mi in meshes:
		for surface in mi.mesh.get_surface_count():
			var mat := mi.mesh.surface_get_material(surface)
			assert_true(
				mat is ShaderMaterial, "surface %d should be a palette ShaderMaterial" % surface
			)
			assert_string_starts_with(mat.resource_path, Palette.MATERIAL_DIR)
			used.append(mat.resource_path.get_file().get_basename())
	used.sort()
	assert_eq(used, PackedStringArray(["gunmetal", "hazard_yellow", "metal_grey"]))


func test_test_cube_is_one_metre_and_sits_on_the_ground() -> void:
	var cube: Node = autofree(load(TEST_CUBE).instantiate())
	var aabb := _mesh_instances(cube)[0].get_aabb()
	assert_almost_eq(aabb.size, Vector3.ONE, Vector3.ONE * 0.001, "1 Blender unit should be 1 m")
	assert_almost_eq(
		aabb.position.y, 0.0, 0.001, "origin at the base (Blender Z-up became Godot Y-up)"
	)


func test_post_import_swaps_named_materials() -> void:
	var root: Node3D = autofree(Node3D.new())
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	var placeholder := StandardMaterial3D.new()
	placeholder.resource_name = "pal_amber.002"
	box.material = placeholder
	var array_mesh := ArrayMesh.new()
	array_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, box.get_mesh_arrays())
	array_mesh.surface_set_material(0, placeholder)
	var foreign := StandardMaterial3D.new()
	foreign.resource_name = "Material.001"
	array_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, box.get_mesh_arrays())
	array_mesh.surface_set_material(1, foreign)
	mi.mesh = array_mesh
	root.add_child(mi)

	var stats := PalettePostImport.apply_palette(root)

	assert_eq(stats["replaced"], 1)
	assert_eq(stats["unknown"], PackedStringArray(["Material.001"]))
	assert_eq(array_mesh.surface_get_material(0), Palette.material("amber"))
	assert_eq(
		array_mesh.surface_get_material(1), foreign, "unknown materials are left alone and reported"
	)
