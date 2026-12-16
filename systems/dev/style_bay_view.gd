class_name StyleBayView
extends Node3D
## Walk-around view of the style-test wall bay (docs/art/STYLE_BAY.md).
## Dev only: lights, ink outline and painted look are applied here.
## Fly: WASD, Q/E down/up, hold right mouse to look, Shift fast.
## Tab toggles an optional ink outline (off by default), P the paint look, Esc quits.

const PAINTED := preload("res://assets/materials/painted_flat.gdshader")
const INK := preload("res://assets/materials/ink_outline.gdshader")
const BAY := preload("res://assets/models/ship/ship_room_style_bay.glb")

var cam: Camera3D
var ink: MeshInstance3D
var _bay: Node3D
var _painted := true
var _yaw := 0.0
var _pitch := -0.1


func _ready() -> void:
	_bay = BAY.instantiate()
	add_child(_bay)
	_apply_paint(_bay, true)
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.08, 0.11)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.58, 0.54)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.sdfgi_enabled = true
	env.sdfgi_use_occlusion = true
	env.ssil_enabled = true
	env.ssao_enabled = true
	env.ssao_radius = 0.6
	env.ssao_intensity = 2.0
	env.glow_enabled = true
	env.glow_intensity = 0.6
	we.environment = env
	add_child(we)
	_add_spot(Vector3(-0.9, 3.1, 0.45), Color(0.5, 1.0, 0.9), 6.0)
	_add_spot(Vector3(1.45, 3.1, 0.45), Color(0.5, 1.0, 0.9), 5.0)
	_add_omni(Vector3(1.4, 1.15, 0.45), Color(1.0, 0.68, 0.35), 1.6, 2.2, true)
	_add_omni(Vector3(-0.45, 2.05, 0.4), Color(1.0, 0.7, 0.4), 0.7, 3.0, false)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-40, 25, 0)
	fill.light_energy = 0.35
	fill.light_color = Color(0.75, 0.82, 1.0)
	add_child(fill)
	cam = Camera3D.new()
	cam.position = Vector3(0.0, 1.7, 4.5)
	cam.fov = 70.0
	add_child(cam)
	ink = MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	quad.flip_faces = true
	ink.mesh = quad
	ink.extra_cull_margin = 16384.0
	var mat := ShaderMaterial.new()
	mat.shader = INK
	ink.material_override = mat
	ink.visible = false
	cam.add_child(ink)
	_apply_look()


func _add_spot(pos: Vector3, color: Color, energy: float) -> void:
	var light := SpotLight3D.new()
	light.position = pos
	light.rotation_degrees = Vector3(-90, 0, 0)
	light.light_color = color
	light.light_energy = energy
	light.spot_range = 5.0
	light.spot_angle = 75.0
	light.spot_attenuation = 0.6
	light.shadow_enabled = true
	add_child(light)


func _add_omni(pos: Vector3, color: Color, energy: float, range_m: float, shadow: bool) -> void:
	var light := OmniLight3D.new()
	light.position = pos
	light.light_color = color
	light.light_energy = energy
	light.omni_range = range_m
	light.shadow_enabled = shadow
	add_child(light)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		_yaw -= event.relative.x * 0.003
		_pitch = clampf(_pitch - event.relative.y * 0.003, -1.5, 1.5)
		_apply_look()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_TAB:
				ink.visible = not ink.visible
			KEY_P:
				set_painted(not _painted)
			KEY_ESCAPE:
				get_tree().quit()


func _process(delta: float) -> void:
	var move := Vector3.ZERO
	move.x = Input.get_axis(&"ui_left", &"ui_right")
	move.z = Input.get_axis(&"ui_up", &"ui_down")
	if Input.is_physical_key_pressed(KEY_A):
		move.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D):
		move.x += 1.0
	if Input.is_physical_key_pressed(KEY_W):
		move.z -= 1.0
	if Input.is_physical_key_pressed(KEY_S):
		move.z += 1.0
	if Input.is_physical_key_pressed(KEY_E):
		move.y += 1.0
	if Input.is_physical_key_pressed(KEY_Q):
		move.y -= 1.0
	var speed := 6.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 2.0
	cam.position += cam.global_transform.basis * move.limit_length(1.0) * speed * delta


func _apply_look() -> void:
	cam.rotation = Vector3(_pitch, _yaw, 0.0)


func set_painted(on: bool) -> void:
	_painted = on
	_apply_paint(_bay, on)


func _apply_paint(node: Node, on: bool) -> void:
	for child: Node in node.get_children():
		_apply_paint(child, on)
	var mi := node as MeshInstance3D
	if mi == null or mi.mesh == null:
		return
	for s: int in mi.mesh.get_surface_count():
		if not on:
			mi.set_surface_override_material(s, null)
			continue
		var base := mi.mesh.surface_get_material(s) as ShaderMaterial
		if base == null:
			continue
		var m := ShaderMaterial.new()
		m.shader = PAINTED
		for p: String in ["albedo", "roughness", "metallic", "emission_energy"]:
			m.set_shader_parameter(p, base.get_shader_parameter(p))
		mi.set_surface_override_material(s, m)
