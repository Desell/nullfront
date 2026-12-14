extends GutTest
## The palette (GDD Appendix A) is one JSON file shared with Blender; every
## entry must have a matching flat-shaded material.


func test_palette_has_entries() -> void:
	assert_gt(Palette.names().size(), 0, "palette.json should list colors")


func test_every_entry_has_a_flat_shaded_material() -> void:
	var shader := load(Palette.SHADER_PATH)
	for entry_name in Palette.names():
		var mat := Palette.material(entry_name)
		assert_not_null(
			mat, "%s.tres should exist (run tools/godot/generate_palette.gd)" % entry_name
		)
		if mat == null:
			continue
		assert_eq(mat.shader, shader, "%s should use flat_shaded.gdshader" % entry_name)


func test_materials_match_palette_json() -> void:
	for entry_name in Palette.names():
		var mat := Palette.material(entry_name)
		var entry: Dictionary = Palette.entries()[entry_name]
		var albedo: Color = mat.get_shader_parameter("albedo")
		assert_true(
			albedo.is_equal_approx(Palette.color(entry_name)),
			(
				"%s albedo %s should match %s; regenerate materials"
				% [entry_name, albedo.to_html(false), entry["hex"]]
			)
		)
		assert_almost_eq(
			float(mat.get_shader_parameter("roughness")), float(entry["roughness"]), 0.001
		)
		assert_almost_eq(
			float(mat.get_shader_parameter("metallic")), float(entry["metallic"]), 0.001
		)
		assert_almost_eq(
			float(mat.get_shader_parameter("emission_energy")), float(entry["emission"]), 0.001
		)


func test_no_stray_palette_materials() -> void:
	for file in DirAccess.get_files_at(Palette.MATERIAL_DIR):
		if file.get_extension() == "tres":
			assert_true(Palette.has(file.get_basename()), "%s is not in palette.json" % file)


func test_void_colors_are_reserved_and_named_as_such() -> void:
	# Purple/violet is reserved for The Nothing (GDD Appendix A).
	for entry_name in Palette.names():
		assert_eq(
			Palette.is_void(entry_name),
			entry_name.begins_with("void_"),
			"%s: only void_* entries may be in the void group" % entry_name
		)


func test_blender_material_names_map_to_entries() -> void:
	assert_eq(Palette.entry_from_blender_name("pal_metal_grey"), "metal_grey")
	assert_eq(Palette.entry_from_blender_name("pal_metal_grey.001"), "metal_grey")
	assert_eq(Palette.entry_from_blender_name("metal_grey"), "")
	assert_eq(Palette.entry_from_blender_name("pal_chrome"), "")
