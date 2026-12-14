extends RefCounted
## Measures assets, scenes and textures and compares them with the
## performance budgets in tools/perf/budgets.json (docs/PERFORMANCE.md).
##
## Used by tools/godot/check_budgets.gd (CI) and the GUT tests. Everything
## here is static: it counts what a scene contains, not what one frame draws.
## tools/godot/profile_scene.gd measures frames.

const BUDGETS_PATH := "res://tools/perf/budgets.json"
const IMAGE_EXTENSIONS := [
	"png", "jpg", "jpeg", "webp", "tga", "bmp", "exr", "hdr", "svg", "ktx", "dds"
]

var budgets: Dictionary


func _init(budget_data: Dictionary = {}) -> void:
	budgets = budget_data if not budget_data.is_empty() else load_budgets()


static func load_budgets(path: String = BUDGETS_PATH) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("BudgetChecker: could not parse %s" % path)
		return {}
	return parsed


## Budget for one exported model, picked by the category prefix of its file
## name (ship_, prop_, ...). Unknown prefixes get "default".
func asset_budget(path: String) -> Dictionary:
	var assets: Dictionary = budgets.get("assets", {})
	var file := path.get_file()
	for key: String in assets:
		if key.ends_with("_") and file.begins_with(key):
			return assets[key]
	return assets.get("default", {})


## Budget for one scene: "default", overridden by the longest matching
## res:// folder prefix.
func scene_budget(path: String) -> Dictionary:
	return _merged_by_prefix(budgets.get("scenes", {}), path)


func texture_budget(path: String) -> int:
	var textures: Dictionary = budgets.get("textures", {})
	var best := ""
	for key: String in textures:
		if key.begins_with("res://") and path.begins_with(key) and key.length() > best.length():
			best = key
	return int(textures[best] if best else textures.get("default", 1024))


func is_exempt(path: String) -> bool:
	return budgets.get("exempt", {}).has(path)


func _merged_by_prefix(table: Dictionary, path: String) -> Dictionary:
	var merged: Dictionary = table.get("default", {}).duplicate()
	var best := ""
	for key: String in table:
		if key.begins_with("res://") and path.begins_with(key) and key.length() > best.length():
			best = key
	if best:
		merged.merge(table[best], true)
	return merged


## Counts what a node tree would cost if all of it were on screen.
static func measure(root: Node) -> Dictionary:
	var m := {
		"triangles": 0,
		"draw_calls": 0,
		"surfaces": 0,
		"materials": 0,
		"mesh_instances": 0,
		"lights": 0,
		"shadow_lights": 0,
		"directional_shadow_lights": 0,
		"rigid_bodies": 0,
		"physics_bodies": 0,
		"trimesh_faces": 0,
		"particles": 0,
	}
	var materials := {}
	_measure_node(root, m, materials)
	m["materials"] = materials.size()
	m["surfaces"] = m["draw_calls"]
	return m


static func _measure_node(
	node: Node, m: Dictionary, materials: Dictionary, parent_hidden := false
) -> void:
	# Hidden nodes and everything under them are not drawn.
	var hidden := parent_hidden or (node is Node3D and not (node as Node3D).visible)
	if not hidden:
		if node is MeshInstance3D and node.mesh:
			var mi := node as MeshInstance3D
			m["mesh_instances"] += 1
			m["triangles"] += mesh_triangles(mi.mesh)
			m["draw_calls"] += mi.mesh.get_surface_count()
			for s in mi.mesh.get_surface_count():
				_add_material(materials, mi.get_active_material(s))
		elif node is MultiMeshInstance3D and node.multimesh and node.multimesh.mesh:
			var mm := (node as MultiMeshInstance3D).multimesh
			var count := (
				mm.visible_instance_count if mm.visible_instance_count >= 0 else mm.instance_count
			)
			m["mesh_instances"] += 1
			m["triangles"] += mesh_triangles(mm.mesh) * count
			m["draw_calls"] += mm.mesh.get_surface_count()
			var override := (node as GeometryInstance3D).material_override
			if override:
				_add_material(materials, override)  # replaces every surface material
			else:
				for s in mm.mesh.get_surface_count():
					_add_material(materials, mm.mesh.surface_get_material(s))
		elif node is Light3D:
			var light := node as Light3D
			m["lights"] += 1
			if light.shadow_enabled:
				if light is DirectionalLight3D:
					m["directional_shadow_lights"] += 1
				else:
					m["shadow_lights"] += 1
		elif node is GPUParticles3D:
			m["particles"] += (node as GPUParticles3D).amount
		elif node is CPUParticles3D:
			m["particles"] += (node as CPUParticles3D).amount
	# Physics exists whether or not it is drawn.
	if node is RigidBody3D:
		m["rigid_bodies"] += 1
	if node is CollisionObject3D:
		m["physics_bodies"] += 1
	if node is CollisionShape3D and (node as CollisionShape3D).shape is ConcavePolygonShape3D:
		var shape := (node as CollisionShape3D).shape as ConcavePolygonShape3D
		m["trimesh_faces"] += shape.get_faces().size() / 3
	for child in node.get_children():
		_measure_node(child, m, materials, hidden)


static func _add_material(materials: Dictionary, material: Material) -> void:
	if material:
		var key := material.resource_path
		if key == "":
			key = str(material.get_instance_id())
		materials[key] = true


static func mesh_triangles(mesh: Mesh) -> int:
	if mesh is ArrayMesh:
		var total := 0
		for s in mesh.get_surface_count():
			if mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
				continue
			var index_len: int = mesh.surface_get_array_index_len(s)
			total += (index_len if index_len > 0 else mesh.surface_get_array_len(s)) / 3
		return total
	return mesh.get_faces().size() / 3


## Every budget key the metrics go over, as readable lines.
static func over_budget(metrics: Dictionary, budget: Dictionary) -> PackedStringArray:
	var problems := PackedStringArray()
	for key: String in budget:
		if key.begins_with("_") or not metrics.has(key):
			continue
		if float(metrics[key]) > float(budget[key]):
			problems.append("%s %s > budget %s" % [key, _num(metrics[key]), _num(budget[key])])
	return problems


static func _num(value: Variant) -> String:
	return (
		str(int(value))
		if is_equal_approx(float(value), roundf(float(value)))
		else "%.2f" % float(value)
	)


## Checks one .glb/.gltf/.tscn/.scn or image. Returns {path, kind, metrics,
## budget, problems}.
func check_path(path: String) -> Dictionary:
	var result := {
		"path": path, "kind": "", "metrics": {}, "budget": {}, "problems": PackedStringArray()
	}
	var ext := path.get_extension().to_lower()
	if ext in IMAGE_EXTENSIONS:
		result["kind"] = "texture"
		var size := image_size(path)
		result["budget"] = {"max_side": texture_budget(path)}
		if size == Vector2i.ZERO:
			result["problems"].append("could not read image size (not imported?)")
			return result
		result["metrics"] = {"max_side": maxi(size.x, size.y)}
	else:
		var packed := load(path) as PackedScene
		if packed == null:
			result["problems"].append("could not load")
			return result
		var root := packed.instantiate()
		result["metrics"] = measure(root)
		root.free()
		if ext in ["glb", "gltf"]:
			result["kind"] = "asset"
			result["budget"] = asset_budget(path)
		else:
			result["kind"] = "scene"
			result["budget"] = scene_budget(path)
	result["problems"] = over_budget(result["metrics"], result["budget"])
	return result


## Pixel size of an image, however it is imported (Texture2D, Image, or
## not imported at all: then read from the source file). ZERO if unreadable.
static func image_size(path: String) -> Vector2i:
	var res: Resource = load(path) if ResourceLoader.exists(path) else null
	if res is Texture2D:
		return Vector2i((res as Texture2D).get_width(), (res as Texture2D).get_height())
	if res is Image:
		return (res as Image).get_size()
	if not FileAccess.file_exists(path):
		return Vector2i.ZERO
	var image := Image.load_from_file(ProjectSettings.globalize_path(path))
	return image.get_size() if image else Vector2i.ZERO


## Every file under the roots that the checks cover, sorted.
static func collect(roots: PackedStringArray) -> PackedStringArray:
	var found := PackedStringArray()
	for root in roots:
		_collect(root, found)
	found.sort()
	return found


static func _collect(dir_path: String, found: PackedStringArray) -> void:
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return
	if FileAccess.file_exists(dir_path.path_join(".gdignore")):
		return
	for sub in dir.get_directories():
		if not sub.begins_with("."):
			_collect(dir_path.path_join(sub), found)
	for file in dir.get_files():
		var ext := file.get_extension().to_lower()
		if ext in ["glb", "gltf", "tscn", "scn"] or ext in IMAGE_EXTENSIONS:
			found.append(dir_path.path_join(file))
