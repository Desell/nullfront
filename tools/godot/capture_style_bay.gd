extends SceneTree
## Renders the style-test bay (docs/art/STYLE_BAY.md) with the same stage as the
## fly-around view (systems/dev/style_bay_view.gd).
## Needs a display: xvfb-run -a godot --path . -s res://tools/godot/capture_style_bay.gd
## Args after "--": "flat" skips the painted look, "ink" adds the outline pass.

const OUT_DIR := "/run/media/michael/Code/nullfront/_shots"

const VIEWS := {
	"bay_front": [Vector3(0.0, 1.6, 4.6), Vector3(0.0, 1.5, 0.0), 78.0],
	"bay_left": [Vector3(-2.2, 1.5, 3.2), Vector3(-0.6, 1.3, 0.0), 78.0],
	"bay_right": [Vector3(1.6, 1.5, 3.4), Vector3(1.2, 1.0, 0.2), 78.0],
	"bay_high": [Vector3(-3.0, 3.6, 5.0), Vector3(0.1, 1.2, 0.2), 60.0],
	"bay_side": [Vector3(4.6, 1.5, 1.6), Vector3(0.4, 1.2, 0.5), 62.0],
	"close_drawers": [Vector3(1.9, 0.7, 1.7), Vector3(1.45, 0.25, 0.95), 60.0],
	"close_cabinets": [Vector3(0.4, 2.0, 1.4), Vector3(0.6, 2.7, 0.35), 60.0],
	"close_desk": [Vector3(-1.5, 1.4, 1.4), Vector3(-1.75, 1.1, 0.4), 62.0],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(1600, 900)
	var view := StyleBayView.new()
	root.add_child(view)
	await process_frame
	if "flat" in args:
		view.set_painted(false)
	view.ink.visible = "ink" in args
	DirAccess.make_dir_recursive_absolute(OUT_DIR)
	var suffix := "_flat" if "flat" in args else ("_ink" if "ink" in args else "")
	for view_name: String in VIEWS:
		var v: Array = VIEWS[view_name]
		view.cam.look_at_from_position(v[0], v[1])
		view.cam.fov = v[2]
		for i: int in 8:
			await process_frame
		root.get_texture().get_image().save_png("%s/%s%s.png" % [OUT_DIR, view_name, suffix])
		print("saved ", view_name)
	quit()
