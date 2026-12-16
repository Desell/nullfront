extends GutTest
## The bridge's props: data, separate visual and collision, four seats.

const DATA := "res://data/ship/bridge_props.tres"
const SHIP_SCENE := "res://scenes/ship/ship.tscn"
const REQUIRED_IDS: Array[StringName] = [
	&"chair_pilot_seat",
	&"chair_copilot_seat",
	&"chair_crew_seat_3",
	&"chair_crew_seat_4",
	&"holo_table",
]
## Every wall run (tools/blender/bridge_walls_plan.py) must have bays on the ship.
const WALL_RUNS: Array[String] = [
	"starboard_wall_",
	"port_wall_",
	"aft_wall_port_",
	"aft_wall_starboard_",
	"bulkhead_aft_face_port_",
	"bulkhead_aft_face_starboard_",
	"bulkhead_nose_face_port_",
	"bulkhead_nose_face_starboard_",
	"canopy_slope_port_",
	"canopy_slope_starboard_",
]

var data: BridgeDressingData


func before_all() -> void:
	data = load(DATA)


func test_has_every_required_prop_once() -> void:
	var seen: Dictionary = {}
	for prop: BridgeProp in data.props:
		assert_false(seen.has(prop.id), "duplicate id %s" % prop.id)
		seen[prop.id] = true
		assert_not_null(prop.model, "%s has no model" % prop.id)
	for id: StringName in REQUIRED_IDS:
		assert_not_null(data.find(id), "missing prop %s" % id)


func test_every_wall_run_has_bays() -> void:
	for prefix: String in WALL_RUNS:
		var count := 0
		for prop: BridgeProp in data.props:
			if String(prop.id).begins_with(prefix) and prop.role == &"bay":
				count += 1
		assert_gt(count, 1, "wall run %s has bays" % prefix)


func test_bays_are_individual_models() -> void:
	## No two bays share a model: each is drawn on its own (no copy-pasted detail).
	var seen: Dictionary = {}
	for prop: BridgeProp in data.props:
		if prop.role != &"bay":
			continue
		var key := prop.model.resource_path
		assert_false(seen.has(key), "%s reuses the model of %s" % [prop.id, seen.get(key)])
		seen[key] = prop.id


func test_seats_four_players() -> void:
	var seats := 0
	for prop: BridgeProp in data.props:
		if prop.role == &"seat":
			seats += 1
	assert_eq(seats, 4, "the GDD allows up to four players: one seat each")


func test_visual_and_collision_are_separate_nodes() -> void:
	var dressing := BridgeDressing.new()
	dressing.data = data
	add_child_autofree(dressing)
	for prop: BridgeProp in data.props:
		var root := dressing.get_node_or_null(NodePath(String(prop.id))) as Node3D
		assert_not_null(root, "%s node" % prop.id)
		if root == null:
			continue
		assert_not_null(dressing.visual_of(prop.id), "%s visual" % prop.id)
		assert_eq(
			(
				root
				. find_children("*", "CollisionObject3D", true, false)
				. filter(func(n: Node) -> bool: return root.get_node("Visual").is_ancestor_of(n))
				. size()
			),
			0,
			"%s: the model must carry no collision" % prop.id
		)
		var body := root.get_node_or_null("Body") as StaticBody3D
		assert_not_null(body, "%s body" % prop.id)
		if body == null:
			continue
		assert_eq(body.collision_layer, BridgeDressing.WORLD_LAYER)
		var shape := (body.get_child(0) as CollisionShape3D).shape as BoxShape3D
		assert_eq(shape.size, prop.collider_size)


func test_ship_scene_has_the_dressing_and_keeps_its_stations() -> void:
	var ship: Node = (load(SHIP_SCENE) as PackedScene).instantiate()
	add_child_autofree(ship)
	assert_not_null(ship.get_node_or_null("Bridge/Dressing"))
	for station: String in ["HelmConsole", "ConsolePort", "ConsoleStarboard"]:
		var body := ship.get_node_or_null("Bridge/%s" % station) as StaticBody3D
		assert_not_null(body, station)
		assert_not_null(body.get_node_or_null("Model"), "%s model" % station)
		assert_not_null(body.get_node_or_null("Shape"), "%s collision" % station)
	for station: String in ["Helm", "StarMap", "Planner", "DriveScreen"]:
		assert_not_null(ship.get_node_or_null("Bridge/%s" % station), station)


func test_models_match_the_part_manifest() -> void:
	## The manifest (written by the build) must describe the committed models: the union
	## of its part boxes equals the model's bounds, so one cannot change without the other.
	var manifest: Dictionary = JSON.parse_string(
		FileAccess.get_file_as_string("res://assets/models/props/bridge_parts.json")
	)
	var seen: Dictionary = {}
	for prop: BridgeProp in data.props:
		seen[prop.model.resource_path] = prop.model
	for path: String in seen:
		var key := path.get_file().get_basename()
		assert_true(manifest.has(key), "%s is in the manifest" % key)
		var lo := Vector3(INF, INF, INF)
		var hi := Vector3(-INF, -INF, -INF)
		for part: Dictionary in (manifest[key] as Dictionary).values():
			var a: Array = part["lo"]
			var b: Array = part["hi"]
			lo = lo.min(Vector3(a[0], a[1], a[2]))
			hi = hi.max(Vector3(b[0], b[1], b[2]))
		var model := (seen[path] as PackedScene).instantiate() as Node3D
		add_child_autofree(model)
		var bounds := AABB()
		var first := true
		for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			var box := mi.global_transform * mi.get_aabb()
			bounds = box if first else bounds.merge(box)
			first = false
		assert_almost_eq(bounds.position, lo, Vector3.ONE * 0.03, "%s min" % key)
		assert_almost_eq(bounds.end, hi, Vector3.ONE * 0.03, "%s max" % key)
