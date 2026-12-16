extends SceneTree
## Screenshots of the bridge from inside, in first person, to _shots/bridge_<name>.png.
##   xvfb-run -a -s "-screen 0 1600x900x24" godot --path . -s res://tools/godot/capture_bridge.gd
## Each view: [name, player position, yaw degrees, pitch degrees].

const OUT_DIR := "/run/media/michael/Code/nullfront/_shots"
const VIEWS := [
	["aft_looking_forward", Vector3(0.0, 0, -15.2), 0.0, -3.0],
	["helm_wide", Vector3(0.0, 0, -17.2), 0.0, -6.0],
	["nose_looking_aft", Vector3(0.0, 0, -22.3), 180.0, -3.0],
	["helm_close", Vector3(0.0, 0, -21.2), 0.0, -20.0],
	["table_and_seats", Vector3(0.0, 0, -20.4), 180.0, -8.0],
	["port_wall", Vector3(1.6, 0, -17.2), 90.0, -4.0],
	["starboard_wall", Vector3(-1.6, 0, -17.2), -90.0, -4.0],
	["aft_wall", Vector3(0.0, 0, -19.0), 180.0, 2.0],
	["bulkhead_aft_face", Vector3(0.0, 0, -15.6), 0.0, -2.0],
	["canopy_port", Vector3(1.4, 0, -20.5), 55.0, -4.0],
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(1600, 900)
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _frames(10)
	if "gi" in args:
		_enable_gi(main)
		args.remove_at(args.find("gi"))
	var player: PlayerController = main.local_player
	for hatch: Hatch in main.ship.greybox.hatches:
		hatch.server_set_on(true)
	DirAccess.make_dir_recursive_absolute(OUT_DIR)
	for v: Array in VIEWS:
		if not args.is_empty() and v[0] not in args:
			continue
		player.global_position = v[1]
		player.set_look(deg_to_rad(v[2]), deg_to_rad(v[3]))
		await _frames(30)
		var path := "%s/bridge_%s.png" % [OUT_DIR, v[0]]
		root.get_texture().get_image().save_png(path)
		print("saved ", path)
	quit()


## Proof: the lighting features the walking game does not use today.
func _enable_gi(main: Node) -> void:
	var env := (main.get_node("WorldEnvironment") as WorldEnvironment).environment
	env.ssao_enabled = true
	env.ssao_radius = 0.8
	env.ssao_intensity = 2.0
	env.ssil_enabled = true
	env.sdfgi_enabled = true
	env.sdfgi_use_occlusion = true
	env.ambient_light_energy = 0.35
	env.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	for light: Light3D in main.find_children("*", "Light3D", true, false):
		if light is OmniLight3D and light.omni_range > 5.0:
			light.shadow_enabled = true


func _frames(count: int) -> void:
	for i in count:
		await process_frame
