class_name ObstacleField
extends RefCounted
## Static spheres the ship can hit (asteroids), with a uniform grid so a
## sweep only tests the few spheres near the ship's path. Placeholder
## collision for M2: obstacles don't move and can't be pushed.
##
## Owner: whoever builds it (AsteroidField, from a seed, on every peer); it
## is read-only once built, so every peer has the same field. GDD §3
## (real-time flight), ADR 0009.

const NO_HIT := {"hit": false}
## Default grid cell edge, in metres.
const DEFAULT_CELL_SIZE := 200.0
## A sweep that would visit more grid cells than this tests every sphere
## instead (cheaper for very long steps).
const MAX_SWEEP_CELLS := 4096

## Sphere centres (m), by obstacle index.
var centers := PackedVector3Array()
## Sphere radii (m), by obstacle index.
var radii := PackedFloat32Array()
## Grid cell edge, in metres.
var cell_size := DEFAULT_CELL_SIZE
## Largest radius added so far (m).
var max_radius := 0.0
var _cells := {}  # Vector3i -> PackedInt32Array


func _init(grid_cell_size := DEFAULT_CELL_SIZE) -> void:
	cell_size = maxf(grid_cell_size, 1.0)


## Number of obstacles.
func size() -> int:
	return centers.size()


## Adds a sphere (centre and radius in metres); returns its index.
func add(center: Vector3, radius: float) -> int:
	var index := centers.size()
	centers.append(center)
	radii.append(radius)
	max_radius = maxf(max_radius, radius)
	var lo := _cell(center - Vector3.ONE * radius)
	var hi := _cell(center + Vector3.ONE * radius)
	for x: int in range(lo.x, hi.x + 1):
		for y: int in range(lo.y, hi.y + 1):
			for z: int in range(lo.z, hi.z + 1):
				var key := Vector3i(x, y, z)
				# Packed arrays are values: append to a copy, then store it.
				var bucket: PackedInt32Array = _cells.get(key, PackedInt32Array())
				bucket.append(index)
				_cells[key] = bucket
	return index


## Earliest hit of a sphere of radius `radius` moving from `from` by `motion`.
## Returns {hit, t (0..1 of the motion), index}; t = 0 when it starts inside.
func sweep(from: Vector3, motion: Vector3, radius: float) -> Dictionary:
	var lo := _cell(
		(
			Vector3(
				minf(from.x, from.x + motion.x),
				minf(from.y, from.y + motion.y),
				minf(from.z, from.z + motion.z)
			)
			- Vector3.ONE * radius
		)
	)
	var hi := _cell(
		(
			Vector3(
				maxf(from.x, from.x + motion.x),
				maxf(from.y, from.y + motion.y),
				maxf(from.z, from.z + motion.z)
			)
			+ Vector3.ONE * radius
		)
	)
	var best_t := INF
	var best := -1
	var span := hi - lo + Vector3i.ONE
	if span.x * span.y * span.z > MAX_SWEEP_CELLS:
		# A huge step (very high speed): fewer tests to just try every sphere.
		for i: int in centers.size():
			var t := sweep_sphere(from, motion, radius, centers[i], radii[i])
			if t < best_t:
				best_t = t
				best = i
		return {"hit": true, "t": best_t, "index": best} if best >= 0 else NO_HIT
	for x: int in range(lo.x, hi.x + 1):
		for y: int in range(lo.y, hi.y + 1):
			for z: int in range(lo.z, hi.z + 1):
				var key := Vector3i(x, y, z)
				if not _cells.has(key):
					continue
				for i: int in _cells[key] as PackedInt32Array:
					var t := sweep_sphere(from, motion, radius, centers[i], radii[i])
					if t < best_t or (t == best_t and i < best):
						best_t = t
						best = i
	if best < 0:
		return NO_HIT
	return {"hit": true, "t": best_t, "index": best}


## Time (0..1) a moving sphere first touches a static one; INF for no hit.
static func sweep_sphere(
	from: Vector3, motion: Vector3, radius: float, center: Vector3, other_radius: float
) -> float:
	var reach := radius + other_radius
	var offset := from - center
	var c := offset.length_squared() - reach * reach
	var b := 2.0 * motion.dot(offset)
	if c <= 0.0:
		# Already touching: a hit only if moving further in. Sliding out or
		# along it is not a hit, so it never freezes the motion.
		return 0.0 if b < 0.0 else INF
	var a := motion.length_squared()
	if a <= 0.0:
		return INF
	if b >= 0.0:
		return INF  # moving away
	var disc := b * b - 4.0 * a * c
	if disc < 0.0:
		return INF
	var t := (-b - sqrt(disc)) / (2.0 * a)
	return t if t <= 1.0 else INF


## Indices of every obstacle a sphere overlaps.
func overlapping(center: Vector3, radius: float) -> PackedInt32Array:
	var found := PackedInt32Array()
	var lo := _cell(center - Vector3.ONE * radius)
	var hi := _cell(center + Vector3.ONE * radius)
	for x: int in range(lo.x, hi.x + 1):
		for y: int in range(lo.y, hi.y + 1):
			for z: int in range(lo.z, hi.z + 1):
				var key := Vector3i(x, y, z)
				if not _cells.has(key):
					continue
				for i: int in _cells[key] as PackedInt32Array:
					var reach := radius + radii[i]
					if center.distance_squared_to(centers[i]) < reach * reach and not found.has(i):
						found.append(i)
	return found


## Distance from a point to the nearest obstacle's surface (INF when empty).
## Linear scan: for the debug HUD, not for per-tick use.
func nearest_surface_distance(point: Vector3) -> float:
	var best := INF
	for i: int in centers.size():
		best = minf(best, point.distance_to(centers[i]) - radii[i])
	return best


func _cell(p: Vector3) -> Vector3i:
	return Vector3i(floori(p.x / cell_size), floori(p.y / cell_size), floori(p.z / cell_size))
