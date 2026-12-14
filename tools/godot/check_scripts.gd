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
	# This script is already compiled (it is running); reloading it in place
	# would swap the code under the running instance.
	var self_path: String = (get_script() as Script).resource_path
	for path: String in paths:
		if path == self_path:
			continue
		var script := ResourceLoader.load(path, "GDScript", ResourceLoader.CACHE_MODE_IGNORE)
		if script == null or not (script as GDScript).can_instantiate():
			failures += 1
			printerr("FAIL  %s does not compile (see the errors above)" % path)
	print("GDScript check: %d scripts, %d failed" % [paths.size(), failures])
	if paths.is_empty():
		printerr("FAIL  no scripts found: a check that checks nothing must not pass")
		quit(1)
		return
	quit(1 if failures > 0 else 0)


func _collect(dir_path: String, out: PackedStringArray) -> void:
	if dir_path.trim_suffix("/") in SKIP_DIRS:
		return
	var dir := DirAccess.open(dir_path)
	if dir == null:
		push_error("check_scripts: can't open %s (%s)" % [dir_path, DirAccess.get_open_error()])
		return
	if dir.file_exists(".gdignore"):
		print("skip  %s (.gdignore)" % dir_path)
		return
	for sub: String in dir.get_directories():
		_collect(dir_path.path_join(sub), out)
	for file: String in dir.get_files():
		if file.get_extension() == "gd":
			out.append(dir_path.path_join(file))
