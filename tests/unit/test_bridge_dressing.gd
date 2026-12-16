extends GutTest
## The bridge's props: data, separate visual and collision, four seats.

const DATA := "res://data/ship/bridge_props.tres"
const SHIP_SCENE := "res://scenes/ship/ship.tscn"
const REQUIRED_IDS: Array[StringName] = [
	&"chair_pilot",
	&"chair_copilot",
	&"chair_star_map",
	&"chair_planner",
	&"holo_table",
	&"wall_console_port_aft",
	&"wall_console_starboard_aft",
	&"wall_console_port_fore",
	&"wall_console_starboard_fore",
	&"nose_station",
	&"aft_console_shelf",
	&"storage_locker",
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
