extends SceneTree
## Rebuilds assets/materials/palette/<name>.tres from palette.json.
##
## Usage: godot --headless --path . -s res://tools/godot/generate_palette.gd
## Removes .tres files for entries that are no longer in the palette.

const PaletteScript := preload("res://systems/art/palette.gd")


func _init() -> void:
	var failed := false
	var keep := {}
	for entry_name in PaletteScript.names():
		var path := PaletteScript.material_path(entry_name)
		keep[path.get_file()] = true
		var err := ResourceSaver.save(PaletteScript.build_material(entry_name), path)
		if err != OK:
			push_error("Could not save %s (error %d)" % [path, err])
			failed = true
		else:
			print("wrote ", path)
	for file in DirAccess.get_files_at(PaletteScript.MATERIAL_DIR):
		if file.get_extension() == "tres" and not keep.has(file):
			DirAccess.remove_absolute("%s/%s" % [PaletteScript.MATERIAL_DIR, file])
			print("removed stale ", file)
	quit(1 if failed else 0)
