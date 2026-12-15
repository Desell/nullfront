extends GutTest
## Content validation (docs/QA.md §2, layer 8): every data resource and
## every scene loads, ids are set and unique, and every scene instantiates,
## with no engine errors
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


## Content with an `id` (circuits, ship spaces, and later items, biomes,
## merits/flaws) is looked up by it: every id is set and unique per type,
## including ids on sub-resources such as the layout's spaces. A resource
## that another file references (the biomes in the star system rules) is
## the same loaded instance, so it is counted once, not as a duplicate.
func test_ids_are_set_and_unique_per_type() -> void:
	var seen: Dictionary = {}  # script path -> {id -> resource path}
	var counted: Dictionary = {}  # Resource -> true
	var checked := 0
	for path in _files("res://data", ["tres", "res"]):
		for res: Resource in _with_sub_resources(load(path)):
			if not "id" in res or res.get_script() == null or counted.has(res):
				continue
			counted[res] = true
			checked += 1
			var kind: String = (res.get_script() as Script).resource_path
			var id := str(res.get("id"))
			assert_ne(id, "", "%s in %s has an id" % [kind.get_file(), path])
			var ids: Dictionary = seen.get_or_add(kind, {})
			assert_false(
				ids.has(id),
				"%s id '%s' in %s is also used in %s" % [kind.get_file(), id, path, ids.get(id)]
			)
			ids[id] = path
	assert_gt(checked, 0, "found content with ids to check")


func _with_sub_resources(root: Resource) -> Array[Resource]:
	var out: Array[Resource] = []
	var stack: Array[Resource] = [root]
	while not stack.is_empty():
		var res: Resource = stack.pop_back()
		if res == null or out.has(res):
			continue
		out.append(res)
		for prop: Dictionary in res.get_property_list():
			var value: Variant = res.get(prop["name"])
			if value is Resource:
				stack.append(value)
			elif value is Array:
				for item: Variant in value:
					if item is Resource:
						stack.append(item)
	return out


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
