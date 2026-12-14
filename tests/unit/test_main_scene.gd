extends GutTest
## The project boots into the ship (M1); the M0 test bay is a dev scene.

const MAIN_SCENE := "res://scenes/main.tscn"
const TEST_BAY := "res://scenes/dev/pipeline_test_bay.tscn"


func test_main_scene_is_configured() -> void:
	assert_eq(ProjectSettings.get_setting("application/run/main_scene"), MAIN_SCENE)


func test_engine_version_is_pinned() -> void:
	var pinned := FileAccess.get_file_as_string("res://.godot-version").strip_edges()
	var info := Engine.get_version_info()
	assert_eq("%d.%d" % [info["major"], info["minor"]], pinned.get_slice("-", 0).substr(0, 3),
		".godot-version and the running engine should match")


func test_main_scene_boots_into_the_ship_with_a_player() -> void:
	var main: Node3D = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_process_frames(2)
	assert_not_null(main.get_node_or_null("Ship"), "ship is in the scene")
	assert_not_null(main.local_player, "a local player was spawned")
	assert_eq(main.local_player.peer_id, 1, "solo play is peer 1, the server")
	assert_eq(main.get_viewport().get_camera_3d(), main.local_player.camera, "the player's camera is active")


func test_pipeline_test_bay_still_works() -> void:
	var bay: Node3D = add_child_autofree(load(TEST_BAY).instantiate())
	await wait_process_frames(1)
	assert_not_null(bay.get_node_or_null("TestCube"), "test cube is in the scene")
	assert_eq(bay.get_node("Swatches").get_child_count(), Palette.names().size(),
		"one swatch per palette entry")
