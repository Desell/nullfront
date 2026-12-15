class_name PipelineTestBay
extends Node3D
## M0 pipeline test bay (dev scene, no longer the boot scene).
##
## Shows the Blender test cube next to one swatch per palette entry so the
## flat-shaded look and palette can be checked by eye. Open it with
## `godot --path . res://scenes/dev/pipeline_test_bay.tscn`.
##
## Owner: local only (a dev scene, no shared state). GDD Appendix A (palette).

## Edge of one swatch crate, in metres.
const SWATCH_SIZE := 0.5
## Gap between swatches, in metres.
const SWATCH_GAP := 0.25
## Depth of the swatch row, in metres (behind the test cube).
const SWATCH_Z := -2.0
## Height of the row, in metres: above the test cube so nothing hides it.
const SWATCH_HEIGHT := 1.4
## Yaw of every swatch, in degrees, so two faces catch the light.
const SWATCH_TURN_DEGREES := 20.0

@onready var _swatches: Node3D = $Swatches
@onready var _status: Label = %Status


func _ready() -> void:
	_build_swatches()
	var info := Engine.get_version_info()
	_status.text = (
		"NULLFRONT // M0 PIPELINE TEST BAY\nGodot %s  |  %d palette entries  |  %s to quit"
		% [info["string"], Palette.names().size(), Hud.key_name(&"debug_quit")]
	)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_quit"):
		get_tree().quit()


## One faceted crate per palette entry, in a row behind the test cube.
func _build_swatches() -> void:
	var entry_names := Palette.names()
	var step := SWATCH_SIZE + SWATCH_GAP
	var start_x := -step * (entry_names.size() - 1) / 2.0
	for i: int in entry_names.size():
		var swatch := MeshInstance3D.new()
		swatch.name = "swatch_%s" % entry_names[i]
		var box := BoxMesh.new()
		box.size = Vector3.ONE * SWATCH_SIZE
		box.material = Palette.material(entry_names[i])
		swatch.mesh = box
		swatch.position = Vector3(start_x + step * i, SWATCH_HEIGHT, SWATCH_Z)
		swatch.rotation.y = deg_to_rad(SWATCH_TURN_DEGREES)
		_swatches.add_child(swatch)
