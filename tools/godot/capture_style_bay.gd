extends SceneTree
## Renders the style-test wall bay (docs/art/STYLE_BAY.md) in game-style lighting.
## Needs a display: xvfb-run -a godot --path . -s res://tools/godot/capture_style_bay.gd
## Args after "--": "flat" skips the painted look, "ink" adds the outline pass.

const OUT_DIR := "/run/media/michael/Code/nullfront/_shots"
const PAINTED := preload("res://assets/materials/painted_flat.gdshader")
const INK := preload("res://assets/materials/ink_outline.gdshader")
const BAY := preload("res://assets/models/ship/ship_room_style_bay.glb")

const VIEWS := {
	"bay_front": [Vector3(0.0, 1.6, 4.6), Vector3(0.0, 1.5, 0.0), 78.0],
	"bay_left": [Vector3(-2.2, 1.5, 3.2), Vector3(-0.6, 1.3, 0.0), 78.0],
	"bay_right": [Vector3(1.6, 1.5, 3.4), Vector3(1.2, 1.0, 0.2), 78.0],
	"bay_high": [Vector3(-3.0, 3.6, 5.0), Vector3(0.1, 1.2, 0.2), 60.0],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(1600, 900)
	var stage := Node3D.new()
	root.add_child(stage)
	var bay: Node3D = BAY.instantiate()
	stage.add_child(bay)
	if "flat" not in args:
		_paint(bay)

	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.08, 0.11)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.58, 0.54)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = true
	env.ssao_radius = 0.6
	env.ssao_intensity = 2.0
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.1
	we.environment = env
	stage.add_child(we)

	var strip := OmniLight3D.new()
	strip.position = Vector3(0, 3.0, 0.4)
	strip.light_color = Color(0.7, 0.95, 0.92)
	strip.light_energy = 2.4
	strip.omni_range = 6.0
	strip.shadow_enabled = true
	stage.add_child(strip)
	var warm := OmniLight3D.new()
	warm.position = Vector3(0.5, 1.9, 0.5)
	warm.light_color = Color(1.0, 0.7, 0.4)
	warm.light_energy = 0.8
	warm.omni_range = 3.5
	stage.add_child(warm)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-40, 25, 0)
	fill.light_energy = 0.35
	fill.light_color = Color(0.75, 0.82, 1.0)
	stage.add_child(fill)

	var cam := Camera3D.new()
	stage.add_child(cam)
	cam.current = true
	if "ink" in args:
		var quad := MeshInstance3D.new()
		var qm := QuadMesh.new()
		qm.size = Vector2(2, 2)
		qm.flip_faces = true
		quad.mesh = qm
		quad.extra_cull_margin = 16384.0
		var mat := ShaderMaterial.new()
		mat.shader = INK
		quad.material_override = mat
		cam.add_child(quad)

	DirAccess.make_dir_recursive_absolute(OUT_DIR)
	for view_name: String in VIEWS:
		var v: Array = VIEWS[view_name]
		cam.position = v[0]
		cam.look_at_from_position(v[0], v[1])
		cam.fov = v[2]
		for i: int in 6:
			await process_frame
		var img := root.get_texture().get_image()
		var suffix := "_flat" if "flat" in args else ("_ink" if "ink" in args else "")
		img.save_png("%s/%s%s.png" % [OUT_DIR, view_name, suffix])
		print("saved ", view_name)
	quit()


func _paint(node: Node) -> void:
	for child: Node in node.get_children():
		_paint(child)
	var mi := node as MeshInstance3D
	if mi == null or mi.mesh == null:
		return
	for s: int in mi.mesh.get_surface_count():
		var base := mi.mesh.surface_get_material(s) as ShaderMaterial
		if base == null:
			continue
		var m := ShaderMaterial.new()
		m.shader = PAINTED
		for p: String in ["albedo", "roughness", "metallic", "emission_energy"]:
			m.set_shader_parameter(p, base.get_shader_parameter(p))
		mi.set_surface_override_material(s, m)
