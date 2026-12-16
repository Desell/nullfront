extends SceneTree
## Renders the bridge props one by one on a plain stage with the painted look.
## Needs a display:
##   xvfb-run -a -s "-screen 0 1600x900x24" godot --path . \
##     -s res://tools/godot/capture_bridge_props.gd
## Args after "--": a prop id (e.g. helm_console) to render only that one.

const OUT_DIR := "/run/media/michael/Code/nullfront/_shots"
const DIR := "res://assets/models/props/"

# id -> [[eye, target, fov], ...] in the prop's local frame (+Z is the side people use).
const VIEWS := {
	"helm_console":
	[
		["front", Vector3(0.9, 1.6, 2.2), Vector3(0, 0.9, 0), 55.0],
		["close", Vector3(0.5, 1.5, 0.9), Vector3(0, 1.05, 0), 55.0],
		["side", Vector3(2.6, 1.3, 0.3), Vector3(0, 0.85, 0), 45.0],
		["back", Vector3(-1.2, 1.5, -2.2), Vector3(0, 0.9, 0), 55.0],
	],
	"station_bank_star_map":
	[
		["front", Vector3(0.9, 1.6, 2.2), Vector3(0, 0.9, 0), 55.0],
		["close", Vector3(0.6, 1.5, 0.9), Vector3(0, 1.05, 0), 55.0],
		["side", Vector3(2.6, 1.3, 0.3), Vector3(0, 0.85, 0), 45.0],
	],
	"station_bank_planner":
	[
		["front", Vector3(0.9, 1.6, 2.2), Vector3(0, 0.9, 0), 55.0],
		["close", Vector3(0.6, 1.5, 0.9), Vector3(0, 1.05, 0), 55.0],
	],
	"crew_chair":
	[
		["front", Vector3(-1.2, 1.4, -1.8), Vector3(0, 0.7, 0), 50.0],
		["side", Vector3(2.0, 1.0, 0.0), Vector3(0, 0.7, 0), 45.0],
		["back", Vector3(0.8, 1.3, 1.6), Vector3(0, 0.75, 0), 50.0],
	],
	"holo_table":
	[
		["front", Vector3(1.8, 1.7, 2.4), Vector3(0, 0.7, 0), 55.0],
		["close", Vector3(0.9, 1.5, 1.7), Vector3(0, 0.9, 0.3), 55.0],
		["side", Vector3(3.2, 0.9, 0.0), Vector3(0, 0.6, 0), 40.0],
	],
	"wall_console_long":
	[
		["front", Vector3(1.4, 1.6, 2.4), Vector3(0, 0.7, 0), 60.0],
		["close", Vector3(-0.3, 1.4, 1.0), Vector3(-0.3, 0.9, 0), 55.0],
	],
	"wall_console_short": [["front", Vector3(1.0, 1.5, 1.8), Vector3(0, 0.7, 0), 55.0]],
	"nose_station":
	[
		["front", Vector3(1.6, 1.8, 3.0), Vector3(0, 0.7, 0), 60.0],
		["close", Vector3(0.9, 1.5, 1.2), Vector3(0.9, 0.9, 0), 55.0],
	],
	"aft_console_shelf":
	[
		["front", Vector3(1.4, 1.7, 2.6), Vector3(0, 1.1, 0), 60.0],
		["close", Vector3(0.3, 1.9, 1.4), Vector3(0.2, 1.8, -0.1), 55.0],
	],
	"storage_locker":
	[
		["front", Vector3(1.4, 1.7, 2.6), Vector3(0, 1.0, 0), 60.0],
		["close", Vector3(0.5, 1.4, 1.1), Vector3(0, 1.2, 0.2), 55.0],
	],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(1280, 720)
	var stage := Node3D.new()
	root.add_child(stage)
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.08, 0.11)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.58, 0.54)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = true
	env.ssao_radius = 0.5
	env.glow_enabled = true
	we.environment = env
	stage.add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-50, 30, 0)
	key.light_energy = 0.9
	key.light_color = Color(1.0, 0.93, 0.85)
	key.shadow_enabled = true
	stage.add_child(key)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-30, -150, 0)
	fill.light_energy = 0.5
	fill.light_color = Color(0.7, 0.85, 1.0)
	stage.add_child(fill)
	var floor_mesh := MeshInstance3D.new()
	var plane := BoxMesh.new()
	plane.size = Vector3(12, 0.1, 12)
	floor_mesh.mesh = plane
	floor_mesh.position.y = -0.05
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.2, 0.22, 0.23)
	floor_mesh.material_override = fm
	stage.add_child(floor_mesh)
	var cam := Camera3D.new()
	stage.add_child(cam)
	DirAccess.make_dir_recursive_absolute(OUT_DIR)
	for id: String in VIEWS:
		if not args.is_empty() and id not in args:
			continue
		var model := (load(DIR + "prop_bridge_%s.glb" % id) as PackedScene).instantiate() as Node3D
		stage.add_child(model)
		PaintedLook.apply(model)
		for v: Array in VIEWS[id]:
			cam.look_at_from_position(v[1], v[2])
			cam.fov = v[3]
			for i: int in 6:
				await process_frame
			var path := "%s/bp_%s_%s.png" % [OUT_DIR, id, v[0]]
			root.get_texture().get_image().save_png(path)
			print("saved ", path)
		model.queue_free()
	quit()
