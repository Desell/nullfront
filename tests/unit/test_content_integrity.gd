extends GutTest
## Content validation (docs/QA.md §2, layer 8): every data resource and
## every scene loads, and every scene instantiates, with no engine errors
## (GUT fails a test on any error logged while it runs). Budgets and the
## Blender export rules are checked by tools/godot/check_budgets.gd and
## tools/blender/tests; this catches broken references and bad data early.


func _files(root: String, extensions: Array[String]) -> Array[String]:
	var out: Array[String] = []
	var dirs: Array[String] = [root]
	while not dirs.is_empty():
		var dir: String = dirs.pop_back()
		for sub: String in DirAccess.get_directories_at(dir):
			dirs.append(dir.path_join(sub))
		for file: String in DirAccess.get_files_at(dir):
			if file.get_extension() in extensions:
				out.append(dir.path_join(file))
	out.sort()
	return out


func test_every_data_resource_loads() -> void:
	var files := _files("res://data", ["tres", "res"])
	assert_gt(files.size(), 0)
	for path in files:
		assert_not_null(load(path), "%s loads" % path)


func test_every_scene_loads_and_instantiates() -> void:
	var files := _files("res://scenes", ["tscn", "scn"])
	assert_gt(files.size(), 0)
	for path in files:
		var packed := load(path) as PackedScene
		assert_not_null(packed, "%s loads" % path)
		if packed == null:
			continue
		var node := packed.instantiate()
		assert_not_null(node, "%s instantiates" % path)
		node.free()  # not added to the tree: _ready never runs, only the data is checked
