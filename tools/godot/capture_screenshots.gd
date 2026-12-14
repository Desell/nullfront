extends SceneTree
## Renders review screenshots of the ship to docs/screenshots/.
## Needs a display (use xvfb-run on a headless Linux box):
##
##   xvfb-run -s "-screen 0 1600x900x24" godot --path . -s res://tools/godot/capture_screenshots.gd
##
## Each shot: [file, player position, yaw degrees, pitch degrees, cruise on (160 m/s forward)].

const SHOTS := [
	["m1-bridge", Vector3(-0.6, 0, -16.6), 0.0, -4.0, false],
	["m1-bridge-cruise", Vector3(-1.2, 0, -17.2), 40.0, -2.0, true],
	["m1-galley", Vector3(3.4, 0, -2.6), 30.0, -10.0, false],
	["m1-engineering", Vector3(3.8, 0, 3.0), 120.0, -2.0, false],
	["m1-cargo", Vector3(3.0, 0, 16.4), 145.0, 6.0, false],
]
const OUT_DIR := "res://docs/screenshots"


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	root.size = Vector2i(1600, 900)
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _frames(10)
	var player: PlayerController = main.local_player
	for hatch: Hatch in main.ship.greybox.hatches:
		hatch.server_set_on(true)
	for shot: Array in SHOTS:
		player.global_position = shot[1]
		player.set_look(deg_to_rad(shot[2]), deg_to_rad(shot[3]))
		var body: FlightBody = main.ship.flight.body
		body.velocity = body.orientation * Vector3.FORWARD * (160.0 if shot[4] else 0.0)
		await _frames(30)
		var image := root.get_texture().get_image()
		var path := "%s/%s.png" % [OUT_DIR, shot[0]]
		image.save_png(ProjectSettings.globalize_path(path))
		print("saved ", path)
	quit()


func _frames(count: int) -> void:
	for i in count:
		await process_frame
