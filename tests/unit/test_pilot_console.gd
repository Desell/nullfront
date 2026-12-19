extends GutTest
## The bridge pilot console (systems/ship/pilot_console.gd, model built by
## tools/blender/pilot_console.py to docs/specs/pilot_console.md): the model
## has every part the game looks up by name, the screens run the shared CRT
## shader with palette colours, and the helm's throttle follows the lever.

const MODEL := "res://assets/models/props/prop_pilot_console.glb"

var main: Node3D
var console: PilotConsole


func before_each() -> void:
	main = add_child_autofree(load("res://scenes/main.tscn").instantiate())
	console = main.ship.find_child("HelmConsole", true, false) as PilotConsole
	await wait_physics_frames(2)


func test_the_model_has_every_required_part() -> void:
	var model: Node = (load(MODEL) as PackedScene).instantiate()
	add_child_autofree(model)
	assert_eq(PilotConsole.missing_parts(model), PackedStringArray(), "required parts")
	assert_eq(PilotConsole.REQUIRED_PARTS.size(), 12)


func test_the_helm_console_is_the_pilot_console() -> void:
	assert_not_null(console, "HelmConsole is a PilotConsole")
	assert_eq(PilotConsole.missing_parts(console.model), PackedStringArray())


func test_every_screen_uses_the_shared_crt_shader_in_palette_green() -> void:
	for screen_name: StringName in PilotConsole.SCREEN_PATTERNS:
		var mesh := console.part(screen_name) as MeshInstance3D
		assert_not_null(mesh, "%s is a mesh" % screen_name)
		var material := mesh.material_override as ShaderMaterial
		assert_not_null(material, "%s has the CRT material" % screen_name)
		assert_eq(material.shader.resource_path, PilotConsole.CRT_SHADER)
		assert_eq(material.get_shader_parameter(&"ink"), Palette.color("screen_green"))
		var size := mesh.get_aabb().size
		assert_gt(size.x, size.z * 5.0, "%s is a thin panel" % screen_name)


func test_the_helm_throttle_is_the_left_lever() -> void:
	assert_eq(main.ship.helm.throttle_node, console.part(PilotConsole.THROTTLE_LEFT))


func test_the_drive_readout_sits_on_the_main_screen() -> void:
	var screen := console.part(PilotConsole.SCREEN_READOUT)
	var offset := screen.global_transform.affine_inverse() * console.readout.global_position
	assert_almost_eq(offset.x, 0.0, 0.001)
	assert_almost_eq(offset.y, 0.0, 0.001)
	assert_between(offset.z, 0.0, 0.03, "just in front of the glass")


func test_a_missing_part_is_reported() -> void:
	var bare := Node3D.new()
	add_child_autofree(bare)
	assert_eq(PilotConsole.missing_parts(bare).size(), PilotConsole.REQUIRED_PARTS.size())
