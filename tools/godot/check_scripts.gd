extends SceneTree
## Fails (exit code 1) when any project GDScript does not compile. The
## project turns the typing and hygiene warnings into errors (project.godot
## [debug], docs/CODING_STANDARDS.md §3), so this is the static-typing gate.
##
##   godot --headless --path . -s res://tools/godot/check_scripts.gd
##
## Checks every .gd under res:// except vendored add-ons. Run --import first.

const SKIP_DIRS: PackedStringArray = ["res://.godot", "res://addons/gut"]


func _initialize() -> void:
	var paths := PackedStringArray()
	_collect("res://", paths)
	paths.sort()
	var failures := 0
	for path: String in paths:
		var script := ResourceLoader.load(path, "GDScript", ResourceLoader.CACHE_MODE_IGNORE)
		if script == null or not (script as GDScript).can_instantiate():
			failures += 1
			printerr("FAIL  %s does not compile (see the errors above)" % path)
	print("GDScript check: %d scripts, %d failed" % [paths.size(), failures])
	quit(1 if failures > 0 else 0)


func _collect(dir_path: String, out: PackedStringArray) -> void:
	if dir_path.trim_suffix("/") in SKIP_DIRS:
		return
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return
	if dir.file_exists(".gdignore"):
		return
	for sub: String in dir.get_directories():
		_collect(dir_path.path_join(sub), out)
	for file: String in dir.get_files():
		if file.get_extension() == "gd":
			out.append(dir_path.path_join(file))
