extends GutTest
## The ship's outer hull: visual only, with every named part present.

const SHIP_SCENE := "res://scenes/ship/ship.tscn"


func _hull() -> ShipHull:
	var hull := ShipHull.new()
	add_child_autofree(hull)
	return hull


func test_every_named_part_exists_and_has_geometry() -> void:
	var hull := _hull()
	for part_name: String in ShipHull.part_names():
		var part := hull.get_part(part_name)
		assert_not_null(part, "hull part %s" % part_name)
		if part != null:
			assert_gt(part.mesh.get_surface_count(), 0, "%s has surfaces" % part_name)


func test_hull_is_visual_only() -> void:
	var hull := _hull()
	var bodies := hull.find_children("*", "CollisionObject3D", true, false)
	assert_eq(bodies.size(), 0, "no collision on the hull")


func test_hull_surrounds_the_interior() -> void:
	var hull := _hull()
	var box := hull.get_part("Hull").get_aabb()
	var layout: ShipLayout = load("res://data/ship/ship_layout.tres")
	for space: ShipSpace in layout.spaces:
		assert_lte(box.position.x, space.rect.position.x, "%s inside hull (x)" % space.id)
		assert_gte(box.end.x, space.rect.end.x, "%s inside hull (x)" % space.id)
		assert_lte(box.position.z, space.rect.position.y, "%s inside hull (z)" % space.id)
		assert_gte(box.end.z, space.rect.end.y, "%s inside hull (z)" % space.id)


func test_ship_scene_has_the_hull() -> void:
	var ship: Node = (load(SHIP_SCENE) as PackedScene).instantiate()
	add_child_autofree(ship)
	assert_true(ship.get_node_or_null("Hull") is ShipHull, "Ship has a Hull node")
