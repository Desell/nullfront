extends SceneTree
## Renders the pilot helm console from a few angles for review.
##
##   xvfb-run -s "-screen 0 1600x900x24" godot --path . -s \
##       res://tools/godot/capture_helm.gd -- <out_dir>
##
## Each shot: [file, player position, yaw degrees, pitch degrees].

const SHOTS := [
	["helm_wide", Vector3(0.0, 0, -21.4), 0.0, -12.0],
	["helm_close", Vector3(0.0, 0, -22.2), 0.0, -32.0],
	["helm_left", Vector3(-1.4, 0, -21.6), 25.0, -22.0],
	["helm_right", Vector3(1.4, 0, -21.6), -25.0, -22.0],
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out_dir := args[0] if args.size() > 0 else "/tmp/shots"
	root.size = Vector2i(1600, 900)
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _frames(10)
	var player: PlayerController = main.local_player
	for shot: Array in SHOTS:
		player.global_position = shot[1]
		player.set_look(deg_to_rad(shot[2]), deg_to_rad(shot[3]))
		await _frames(30)
		root.get_texture().get_image().save_png("%s/%s.png" % [out_dir, shot[0]])
		print("saved ", shot[0])
	# Flying: take the helm, hold full thrust for a moment, look from the pilot's seat.
	main.ship.helm.set_state({"pilot": player.peer_id})
	await _frames(60)
	root.get_texture().get_image().save_png("%s/helm_pilot_view.png" % out_dir)
	print("saved helm_pilot_view")
	quit()


func _frames(count: int) -> void:
	for i in count:
		await process_frame
