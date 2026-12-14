extends GutTest
## Performance budget checker (tools/godot/perf/budget_checker.gd) and the
## budgets themselves (tools/perf/budgets.json, docs/PERFORMANCE.md).

const BudgetChecker := preload("res://tools/godot/perf/budget_checker.gd")
const PROFILER := preload("res://tools/godot/profile_scene.gd")

const BUDGETS := {
	"assets":
	{
		"default": {"triangles": 100, "surfaces": 2},
		"prop_": {"triangles": 500, "surfaces": 4},
	},
	"scenes":
	{
		"default": {"triangles": 1000, "lights": 4, "shadow_lights": 1},
		"res://scenes/ship/": {"triangles": 2000},
		"res://scenes/ship/bridge/": {"lights": 8},
	},
	"textures": {"default": 1024, "res://assets/ui/": 2048},
	"exempt": {"res://scenes/old.tscn": "reason"},
}


func _box(size := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	return mi


func test_budgets_json_has_every_section() -> void:
	var budgets := BudgetChecker.load_budgets()
	for section: String in ["assets", "scenes", "textures", "frame", "exempt"]:
		assert_has(budgets, section, "budgets.json needs a %s section" % section)
	assert_has(budgets["assets"], "default")
	assert_has(budgets["scenes"], "default")
	for key: String in ["draw_calls", "primitives", "frame_ms_p95", "video_mem_mb"]:
		assert_has(budgets["frame"], key)


func test_every_category_prefix_has_an_asset_budget() -> void:
	var assets: Dictionary = BudgetChecker.load_budgets()["assets"]
	for prefix: String in [
		"ship_", "prop_", "crew_", "equip_", "terrain_", "world_", "fx_", "test_"
	]:
		assert_has(assets, prefix, "docs/BLENDER_PIPELINE.md category %s" % prefix)
		for key: String in ["triangles", "surfaces", "materials"]:
			assert_has(assets[prefix], key)


func test_asset_budget_picks_category_prefix() -> void:
	var checker := BudgetChecker.new(BUDGETS)
	assert_eq(checker.asset_budget("res://assets/models/props/prop_valve.glb")["triangles"], 500)
	assert_eq(checker.asset_budget("res://assets/models/x/odd_thing.glb")["triangles"], 100)


func test_scene_budget_merges_longest_folder_prefix() -> void:
	var checker := BudgetChecker.new(BUDGETS)
	assert_eq(
		checker.scene_budget("res://scenes/main.tscn"),
		{"triangles": 1000, "lights": 4, "shadow_lights": 1}
	)
	assert_eq(checker.scene_budget("res://scenes/ship/hull.tscn")["triangles"], 2000)
	var bridge := checker.scene_budget("res://scenes/ship/bridge/helm.tscn")
	assert_eq(bridge["lights"], 8, "longest prefix wins")
	assert_eq(
		bridge["triangles"], 1000, "keys it doesn't set come from default, not a shorter prefix"
	)


func test_texture_budget_by_folder_and_exempt() -> void:
	var checker := BudgetChecker.new(BUDGETS)
	assert_eq(checker.texture_budget("res://assets/textures/decal.png"), 1024)
	assert_eq(checker.texture_budget("res://assets/ui/atlas.png"), 2048)
	assert_true(checker.is_exempt("res://scenes/old.tscn"))
	assert_false(checker.is_exempt("res://scenes/main.tscn"))


func test_measure_counts_meshes_lights_and_physics() -> void:
	var root: Node3D = autofree(Node3D.new())
	root.add_child(_box())  # 12 triangles, 1 surface
	var hidden := _box()
	hidden.visible = false
	root.add_child(hidden)
	var omni := OmniLight3D.new()
	omni.shadow_enabled = true
	root.add_child(omni)
	root.add_child(SpotLight3D.new())
	var sun := DirectionalLight3D.new()
	sun.shadow_enabled = true
	root.add_child(sun)
	var body := RigidBody3D.new()
	body.add_child(_box())
	root.add_child(body)
	root.add_child(StaticBody3D.new())
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = MultiMesh.new()
	mmi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	mmi.multimesh.mesh = BoxMesh.new()
	mmi.multimesh.instance_count = 10
	root.add_child(mmi)

	var m := BudgetChecker.measure(root)
	assert_eq(m["triangles"], 12 + 12 + 120, "two visible boxes and 10 multimesh boxes")
	assert_eq(m["draw_calls"], 3, "hidden mesh skipped, multimesh is one draw")
	assert_eq(m["mesh_instances"], 3)
	assert_eq(m["lights"], 3)
	assert_eq(m["shadow_lights"], 1)
	assert_eq(m["directional_shadow_lights"], 1)
	assert_eq(m["rigid_bodies"], 1)
	assert_eq(m["physics_bodies"], 2)


func test_measure_counts_trimesh_collision_faces() -> void:
	var body: StaticBody3D = autofree(StaticBody3D.new())
	var shape := CollisionShape3D.new()
	shape.shape = BoxMesh.new().create_trimesh_shape()
	body.add_child(shape)
	assert_eq(BudgetChecker.measure(body)["trimesh_faces"], 12)


func test_over_budget_lists_only_exceeded_keys() -> void:
	var problems := BudgetChecker.over_budget(
		{"triangles": 150, "surfaces": 2, "lights": 9},
		{"triangles": 100, "surfaces": 2, "_doc": "ignored", "missing_metric": 1}
	)
	assert_eq(problems, PackedStringArray(["triangles 150 > budget 100"]))


func test_check_path_on_the_test_cube() -> void:
	var result := BudgetChecker.new().check_path("res://assets/models/test/test_cube.glb")
	assert_eq(result["kind"], "asset")
	assert_eq(result["metrics"]["triangles"], 44)
	assert_eq(result["metrics"]["surfaces"], 3)
	assert_eq(result["problems"].size(), 0)


func test_check_path_flags_an_asset_over_budget() -> void:
	var tight := BudgetChecker.load_budgets()
	tight["assets"]["test_"] = {"triangles": 10}
	var result := BudgetChecker.new(tight).check_path("res://assets/models/test/test_cube.glb")
	assert_eq(result["problems"], PackedStringArray(["triangles 44 > budget 10"]))


func test_committed_content_is_within_budget() -> void:
	var checker := BudgetChecker.new()
	var paths := BudgetChecker.collect(["res://assets", "res://scenes"])
	assert_has(paths, "res://scenes/main.tscn")
	assert_has(paths, "res://assets/models/test/test_cube.glb")
	for path in paths:
		if checker.is_exempt(path):
			continue
		var result := checker.check_path(path)
		assert_eq(result["problems"].size(), 0, "%s: %s" % [path, ", ".join(result["problems"])])


func test_profiler_percentiles() -> void:
	var values := PackedFloat64Array()
	for i in range(1, 101):
		values.append(float(i))
	var stats: Dictionary = PROFILER._stats(values)
	assert_almost_eq(stats["avg"], 50.5, 0.001)
	assert_eq(stats["p50"], 50.0)
	assert_eq(stats["p95"], 95.0)
	assert_eq(stats["p99"], 99.0)
	assert_eq(stats["max"], 100.0)
	assert_eq(PROFILER._stats(PackedFloat64Array())["p95"], 0.0)


func test_every_profiled_scene_exists() -> void:
	var scenes: Dictionary = BudgetChecker.load_budgets()["profile_scenes"]
	assert_has(scenes, "res://scenes/main.tscn")
	for path: String in scenes:
		if not path.begins_with("_"):
			assert_true(ResourceLoader.exists(path), "%s listed in profile_scenes" % path)


func test_measure_skips_children_of_hidden_nodes() -> void:
	var root: Node3D = autofree(Node3D.new())
	var hidden_group := Node3D.new()
	hidden_group.visible = false
	hidden_group.add_child(_box())
	root.add_child(hidden_group)
	root.add_child(_box())
	assert_eq(
		BudgetChecker.measure(root)["triangles"], 12, "box under a hidden parent is not drawn"
	)


func test_multimesh_override_replaces_surface_materials() -> void:
	var mmi: MultiMeshInstance3D = autofree(MultiMeshInstance3D.new())
	mmi.multimesh = MultiMesh.new()
	mmi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	var box := BoxMesh.new()
	box.material = StandardMaterial3D.new()
	mmi.multimesh.mesh = box
	mmi.multimesh.instance_count = 2
	mmi.material_override = StandardMaterial3D.new()
	assert_eq(BudgetChecker.measure(mmi)["materials"], 1)


func test_image_size_reads_any_import() -> void:
	assert_eq(BudgetChecker.image_size("res://icon.svg"), Vector2i(128, 128))
	assert_eq(BudgetChecker.image_size("res://does/not/exist.png"), Vector2i.ZERO)


func test_unreadable_image_is_a_problem_not_a_skip() -> void:
	var result := BudgetChecker.new().check_path("res://does/not/exist.png")
	assert_eq(result["kind"], "texture")
	assert_eq(result["problems"].size(), 1)


func test_confirmed_spec_budget_keys() -> void:
	var budgets := BudgetChecker.load_budgets()
	assert_has(budgets["frame"], "target_frame_ms_p95")
	assert_lt(
		float(budgets["frame"]["target_frame_ms_p95"]),
		float(budgets["frame"]["frame_ms_p95"]),
		"the 60 fps aim is stricter than the 30 fps floor"
	)
	assert_has(budgets, "build")
	assert_lt(
		int(budgets["build"]["install_mb"]), 4096, "leaves room inside the 4 GB storage promise"
	)


func test_frame_time_aim_is_never_gated() -> void:
	var frame: Dictionary = BudgetChecker.load_budgets()["frame"]
	var strict: Dictionary = PROFILER.gated_budgets(frame, false, true)
	assert_has(strict, "frame_ms_p95")
	assert_has(strict, "draw_calls")
	assert_does_not_have(strict, "target_frame_ms_p95", "aim is never gated, even on min spec")
	var ci: Dictionary = PROFILER.gated_budgets(frame, false, false)
	assert_does_not_have(ci, "frame_ms_p95")
	assert_has(ci, "primitives")
	var headless: Dictionary = PROFILER.gated_budgets(frame, true, false)
	assert_does_not_have(headless, "draw_calls")
