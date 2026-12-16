@tool
class_name ShipSpace
extends Resource
## One box-shaped space of the ship interior: a room, corridor or crawlway.
## Floors sit at y = 0. Spaces that touch share an opening (a doorway) as tall
## as the lower of the two; one space must cover the other's whole side there.
## Data (ADR 0004): read-only at runtime, the same on every peer. GDD §3.

enum Side { NORTH, SOUTH, WEST, EAST }  # NORTH = -Z (bow), EAST = +X (starboard)

## Stable content id (ADR 0004).
@export var id: StringName
## Name shown in the debug overlay and in hatch prompts ("Hatch: <name>").
@export var display_name := ""
## Rooms count for "walked all 4 rooms"; corridors and crawlways don't.
@export var is_room := false
## Floor footprint in metres: position = (min x, min z), size = (width x, depth z).
@export var rect := Rect2()
## Optional floor polygon (x, z) for a room that isn't a box; `rect` must then be
## its bounding box. The side facing +Z (the south wall) must run along the rect.
@export var outline := PackedVector2Array()
## Optional modelled look of the room (a .glb with "Shell" and "Glass" parts,
## see ShipGreybox). Collision and volumes are still built from rect/outline here.
@export var shell: PackedScene
## Floor to ceiling, in metres.
@export_range(0.5, 10.0, 0.1, "or_greater", "suffix:m") var height := 3.0
## Palette entry (assets/materials/palette/palette.json) for the walls.
@export var wall_color := "metal_grey"
## Palette entry for the floor.
@export var floor_color := "metal_grey"
## Palette entry for the ceiling.
@export var ceiling_color := "gunmetal"
## Viewports cut into the walls.
@export var windows: Array[ShipWindow] = []
## Sides that get a hatch in their doorway (put on corridors).
@export var hatch_sides: Array[int] = []  # ShipSpace.Side values


func min_x() -> float:
	return rect.position.x


func max_x() -> float:
	return rect.end.x


func min_z() -> float:
	return rect.position.y


func max_z() -> float:
	return rect.end.y


func center() -> Vector3:
	var c := rect.get_center()
	return Vector3(c.x, 0.0, c.y)


func contains_point(point: Vector3) -> bool:
	var flat := Vector2(point.x, point.z)
	var inside := rect.has_point(flat)
	if inside and not outline.is_empty():
		inside = Geometry2D.is_point_in_polygon(flat, outline)
	return inside and point.y >= -0.5 and point.y <= height + 0.5
