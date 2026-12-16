extends SceneTree
## Renders outside views of the ship hull from the real game scene, with a
## dev-only sun and backdrop (the game has no outside lighting of its own).
## Needs a display: xvfb-run godot --path . -s res://tools/godot/capture_exterior.gd

const OUT_DIR := "/run/media/michael/Code/nullfront/_shots"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	root.size = Vector2i(1600, 900)
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	for i: int in 10:
		await process_frame
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -40, 0)
	sun.light_energy = 2.2
	main.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-20, 140, 0)
	fill.light_energy = 1.0
	fill.light_color = Color(0.7, 0.8, 1.0)
	main.add_child(fill)
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.03, 0.04, 0.08)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.5, 0.55, 0.7)
	e.ambient_light_energy = 1.8
	we.environment = e
	main.add_child(we)
	var player: PlayerController = main.local_player
	player.set_physics_process(false)
	var shots := {
		"game_side": [Vector3(34, 3, -6), 90.0, 0.0],
		"game_bow": [Vector3(-22, 8, -50), 202.0, -8.0],
		"game_flank": [Vector3(26, 6, -10), 70.0, -4.0],
		"game_stern": [Vector3(22, 10, 62), 19.0, -8.0]
	}
	for k: String in shots:
		player.global_position = shots[k][0]
		player.set_look(deg_to_rad(shots[k][1]), deg_to_rad(shots[k][2]))
		for i: int in 20:
			await process_frame
		print(
			k,
			" cam ",
			root.get_viewport().get_camera_3d().global_position,
			" fwd ",
			-root.get_viewport().get_camera_3d().global_basis.z
		)
		root.get_texture().get_image().save_png("%s/%s.png" % [OUT_DIR, k])
	quit()
