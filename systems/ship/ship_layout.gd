@tool
class_name ShipLayout
extends Resource
## The whole ship interior as a list of spaces. Content: data/ship/ship_layout.tres.
## Data (ADR 0004): read-only at runtime, the same on every peer. GDD §3.

## Every room, corridor and crawlway.
@export var spaces: Array[ShipSpace] = []
## Wall, floor and ceiling thickness, in metres.
@export_range(0.05, 1.0, 0.01, "or_greater", "suffix:m") var wall_thickness := 0.2


## The space with that id, or null.
func get_space(id: StringName) -> ShipSpace:
	for space: ShipSpace in spaces:
		if space.id == id:
			return space
	return null


func rooms() -> Array[ShipSpace]:
	var result: Array[ShipSpace] = []
	for space: ShipSpace in spaces:
		if space.is_room:
			result.append(space)
	return result


## The space that contains a point (interior space), or null.
func space_at(point: Vector3) -> ShipSpace:
	for space: ShipSpace in spaces:
		if space.contains_point(point):
			return space
	return null


## Doorways on one side of a space: each is {from, to, height, other}, with
## from/to measured along the wall (x for north/south, z for west/east).
func openings(space: ShipSpace, side: ShipSpace.Side) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	var eps := 0.01
	for other: ShipSpace in spaces:
		if other == space:
			continue
		var touching := false
		var a0: float
		var a1: float
		var b0: float
		var b1: float
		match side:
			ShipSpace.Side.NORTH:
				touching = absf(other.max_z() - space.min_z()) < eps
				a0 = space.min_x()
				a1 = space.max_x()
				b0 = other.min_x()
				b1 = other.max_x()
			ShipSpace.Side.SOUTH:
				touching = absf(other.min_z() - space.max_z()) < eps
				a0 = space.min_x()
				a1 = space.max_x()
				b0 = other.min_x()
				b1 = other.max_x()
			ShipSpace.Side.WEST:
				touching = absf(other.max_x() - space.min_x()) < eps
				a0 = space.min_z()
				a1 = space.max_z()
				b0 = other.min_z()
				b1 = other.max_z()
			ShipSpace.Side.EAST:
				touching = absf(other.min_x() - space.max_x()) < eps
				a0 = space.min_z()
				a1 = space.max_z()
				b0 = other.min_z()
				b1 = other.max_z()
		if not touching:
			continue
		var from := maxf(a0, b0)
		var to := minf(a1, b1)
		if to - from > eps:
			result.append(
				{"from": from, "to": to, "height": minf(space.height, other.height), "other": other}
			)
	return result
