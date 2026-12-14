extends GutTest
## The project boots into the M0 test bay.

const MAIN_SCENE := "res://scenes/main.tscn"


func test_main_scene_is_configured() -> void:
	assert_eq(ProjectSettings.get_setting("application/run/main_scene"), MAIN_SCENE)


func test_engine_version_is_pinned() -> void:
	var pinned := FileAccess.get_file_as_string("res://.godot-version").strip_edges()
	var info := Engine.get_version_info()
	assert_eq("%d.%d" % [info["major"], info["minor"]], pinned.get_slice("-", 0).substr(0, 3),
		".godot-version and the running engine should match")


func test_main_scene_boots_with_swatches_and_cube() -> void:
	var main: Node3D = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_process_frames(1)
	assert_not_null(main.get_node_or_null("TestCube"), "test cube is in the scene")
	assert_eq(main.get_node("Swatches").get_child_count(), Palette.names().size(),
		"one swatch per palette entry")
	assert_not_null(main.get_viewport().get_camera_3d(), "a camera is active")
