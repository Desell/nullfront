class_name PilotConsole
extends StaticBody3D
## The bridge pilot console: logic (collision, which part is which) apart from
## the visual shell, which is the prop_pilot_console model (tools/blender/
## pilot_console.py, spec docs/specs/pilot_console.md). Swapping the model
## changes only what it looks like; the parts are found by name, here only.
##
## Owner: nobody; it reads the helm and the readout it is given and changes
## nothing shared. Screens get the shared CRT shader and palette colours.
## GDD §3 (Bridge / Helm), Appendix A (diegetic CRT screens).

## Part names the model must have (a test checks the model for every one).
const THROTTLE_LEFT := &"lever_throttle_l"
const THROTTLE_RIGHT := &"lever_throttle_r"
const EMERGENCY_JUMP := &"lever_emergency_jump"
const YOKE := &"yoke"
const SCREEN_READOUT := &"screen_main"
## Every named part the model must carry, screens included.
const REQUIRED_PARTS: PackedStringArray = [
	"lever_throttle_l",
	"lever_throttle_r",
	"lever_emergency_jump",
	"yoke",
	"screen_nav",
	"screen_left",
	"screen_status",
	"screen_main",
	"screen_aux_l",
	"screen_right",
	"screen_aux_r",
	"screen_graph",
]
## Shared CRT shader and the pattern each screen shows (see the shader).
const CRT_SHADER := "res://assets/materials/crt_screen.gdshader"
const SCREEN_PATTERNS := {
	&"screen_main": 0,
	&"screen_nav": 1,
	&"screen_left": 2,
	&"screen_status": 3,
	&"screen_aux_l": 5,
	&"screen_right": 1,
	&"screen_aux_r": 5,
	&"screen_graph": 4,
}
## Offset of the readout text in front of its screen, metres.
const READOUT_LIFT := 0.009
## Readout text size on the main screen, metres per font pixel.
const READOUT_PIXEL_SIZE := 0.0012
## Label offset in text pixels that centres the three-line readout on the glass.
const READOUT_OFFSET := Vector2.ZERO

## The visual shell (the instanced model).
@export var model: Node3D
## The helm whose throttle follows the left throttle lever.
@export var helm: HelmControl
## The text shown on the main screen (the drive readout).
@export var readout: Label3D


func _ready() -> void:
	if model == null:
		push_error("PilotConsole: no model")
		return
	_apply_screens()
	if helm and helm.throttle_node == null:
		helm.throttle_node = part(THROTTLE_LEFT)
	_place_readout()


## A named part of the model, null (and an error) when it is missing.
func part(part_name: StringName) -> Node3D:
	var found := model.find_child(part_name, true, false) as Node3D if model else null
	if found == null:
		push_error("PilotConsole: model has no part %s" % part_name)
	return found


## Names from REQUIRED_PARTS that `root` lacks (tests and tooling).
static func missing_parts(root: Node) -> PackedStringArray:
	var missing := PackedStringArray()
	for part_name: String in REQUIRED_PARTS:
		if root.find_child(part_name, true, false) == null:
			missing.append(part_name)
	return missing


func _apply_screens() -> void:
	var shader := load(CRT_SHADER) as Shader
	if shader == null:
		push_error("PilotConsole: no shader at %s" % CRT_SHADER)
		return
	var index := 0
	for screen_name: StringName in SCREEN_PATTERNS:
		var mesh := part(screen_name) as MeshInstance3D
		if mesh == null:
			continue
		var size := mesh.get_aabb().size
		var material := ShaderMaterial.new()
		material.shader = shader
		material.set_shader_parameter(&"pattern", SCREEN_PATTERNS[screen_name])
		material.set_shader_parameter(&"panel_size", Vector2(size.x, size.y))
		material.set_shader_parameter(&"ink", Palette.color("screen_green"))
		material.set_shader_parameter(&"seed", float(index) * 1.7)
		mesh.material_override = material
		index += 1


func _place_readout() -> void:
	var screen := part(SCREEN_READOUT)
	if readout == null or screen == null:
		return
	readout.pixel_size = READOUT_PIXEL_SIZE
	readout.global_transform = screen.global_transform.translated_local(Vector3(0, 0, READOUT_LIFT))
	readout.modulate = Palette.color("screen_green")
	readout.outline_size = 0
	readout.offset = READOUT_OFFSET
	readout.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
