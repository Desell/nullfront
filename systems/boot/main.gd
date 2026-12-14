extends Node3D
## M0 boot scene: the pipeline test bay.
##
## Shows the Blender test cube next to one swatch per palette entry so the
## flat-shaded look and palette can be checked by eye. M1 replaces this with
## the ship interior.

const BOOT_MESSAGE := "Nullfront booted"
const SWATCH_SIZE := 0.5
const SWATCH_GAP := 0.25
const SWATCH_Z := -2.0
const SWATCH_HEIGHT := 1.4  # floats above the test cube so nothing hides it

@onready var _swatches: Node3D = $Swatches
@onready var _status: Label = %Status


func _ready() -> void:
	_build_swatches()
	var info := Engine.get_version_info()
	_status.text = "NULLFRONT // M0 PIPELINE TEST BAY\nGodot %s  |  %d palette entries  |  F10 to quit" % [
		info["string"], Palette.names().size()
	]
	print("%s (Godot %s)" % [BOOT_MESSAGE, info["string"]])


func _unhandled_input(event: InputEvent) -> void:
	# Test bay only. "pause" is kept free for the real pause menu (M1+).
	if event.is_action_pressed("debug_quit"):
		get_tree().quit()


## One faceted crate per palette entry, in a row behind the test cube.
func _build_swatches() -> void:
	var entry_names := Palette.names()
	var step := SWATCH_SIZE + SWATCH_GAP
	var start_x := -step * (entry_names.size() - 1) / 2.0
	for i in entry_names.size():
		var swatch := MeshInstance3D.new()
		swatch.name = "swatch_%s" % entry_names[i]
		var box := BoxMesh.new()
		box.size = Vector3.ONE * SWATCH_SIZE
		box.material = Palette.material(entry_names[i])
		swatch.mesh = box
		swatch.position = Vector3(start_x + step * i, SWATCH_HEIGHT, SWATCH_Z)
		swatch.rotation.y = deg_to_rad(20.0)
		_swatches.add_child(swatch)
