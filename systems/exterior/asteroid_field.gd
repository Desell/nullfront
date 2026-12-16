class_name AsteroidField
extends Node3D
## Placeholder asteroid field for the M2 flight test: faceted rocks scattered
## from a seed, drawn with one MultiMesh (one draw call per surface), and the
## same spheres handed to the flight model as an ObstacleField for
## collisions. No physics bodies (docs/PERFORMANCE.md: space-view budget).
##
## The field sits off the arriving ship's bow, so the arrival point and the
## way straight ahead are clear, and set_lanes() keeps a clear lane from the
## arrival point to every body the crew may fly to.
##
## Owner: each peer builds the same field from `random_seed` and the same
## lanes (from the shared StarSystem); read-only between rebuilds.
## Placeholder for the M2 flight test (GDD §3).

## Placement tries per rock before giving up (rocks inside clear_radius retry).
const MAX_TRIES_PER_ROCK := 20
## Exponent that makes small rocks common and big ones rare.
const SIZE_BIAS := 2.5
## Smallest grid cell (m) for the ObstacleField.
const MIN_CELL_SIZE := 100.0

@export_group("Layout")
## Seed for the rock layout: same seed, same field on every peer.
@export var random_seed := 7031
## Rocks to scatter (plus near_rocks).
@export_range(0, 5000, 1, "or_greater") var count := 260
## Field centre, relative to the universe origin (the ship starts at 0,0,0),
## in metres. Off to starboard, so the bow line (-Z) stays clear.
@export var field_center := Vector3(2400, 0, -2600)
## Field radius, in metres.
@export_range(0.0, 10000.0, 10.0, "or_greater", "suffix:m") var field_radius := 1400.0
## Flattening of the field along Y (1 = sphere, 0.3 = a belt-like slab).
@export_range(0.05, 1.0) var flatten := 0.35
@export_group("Rocks")
## Smallest rock radius, in metres.
@export_range(0.1, 500.0, 0.1, "or_greater", "suffix:m") var min_radius := 6.0
## Largest rock radius, in metres.
@export_range(0.1, 500.0, 0.1, "or_greater", "suffix:m") var max_radius := 70.0
## Nothing spawns within this distance (m) of the ship's start.
@export_range(0.0, 5000.0, 10.0, "or_greater", "suffix:m") var clear_radius := 1200.0
## A few rocks on the field's near edge, so steering into the field meets
## something soon: each is (x, y, z) centre and w drawn radius, in metres.
@export var near_rocks := PackedVector4Array(
	[Vector4(1150, 10, -1500, 30), Vector4(1300, -25, -1900, 45), Vector4(1250, 40, -2300, 60)]
)
## No rock comes closer than this (m) to the straight line from the arrival
## point to a lane target (set_lanes()), so the ship can fly straight there.
@export_range(0.0, 5000.0, 10.0, "or_greater", "suffix:m") var lane_radius := 500.0
## Material for every rock (flat-shaded palette material).
@export var material: Material
## Collision sphere radius as a share of the drawn rock's radius. The faceted
## mesh sits inside its sphere (flat faces, lumpy squash), so a full-size
## collision sphere stopped the ship visibly short of the rock.
@export_range(0.5, 1.0) var collision_fit := 0.88

## The collision spheres, built in _ready() and again by set_lanes().
var field: ObstacleField
## Lane ends, in universe space: every lane runs from the arrival point
## (the origin) to one of them.
var lane_targets := PackedVector3Array()

@onready var _rocks: MultiMeshInstance3D = $Rocks


func _ready() -> void:
	field = build_field()
	_rocks.multimesh = _build_multimesh(field)
	if material:
		_rocks.material_override = material


## Keeps a clear lane from the arrival point to each target (the star
## system's bodies) and rebuilds the field. Callers that hold `field` (the
## ship's flight) must take the new one.
func set_lanes(targets: PackedVector3Array) -> void:
	lane_targets = targets
	field = build_field()
	if _rocks:
		_rocks.multimesh = _build_multimesh(field)


## Same seed and lanes, same field: positions and sizes are deterministic.
func build_field() -> ObstacleField:
	var result := ObstacleField.new(maxf(max_radius * 2.0, MIN_CELL_SIZE))
	for rock: Vector4 in near_rocks:
		var center := Vector3(rock.x, rock.y, rock.z)
		if not _in_a_lane(center, rock.w):
			result.add(center, rock.w * collision_fit)
	var rng := RandomNumberGenerator.new()
	rng.seed = random_seed
	var placed := 0
	var tries := 0
	while placed < count and tries < count * MAX_TRIES_PER_ROCK:
		tries += 1
		var dir := Vector3(rng.randfn(), rng.randfn() * flatten, rng.randfn()).normalized()
		var pos := field_center + dir * field_radius * pow(rng.randf(), 1.0 / 3.0)
		# Small rocks are common, big ones rare.
		var radius := lerpf(min_radius, max_radius, pow(rng.randf(), SIZE_BIAS))
		if pos.length() - radius < clear_radius or _in_a_lane(pos, radius):
			continue
		result.add(pos, radius * collision_fit)
		placed += 1
	return result


## True when a rock (centre, drawn radius) reaches into a lane.
func _in_a_lane(center: Vector3, radius: float) -> bool:
	for target: Vector3 in lane_targets:
		var nearest := Geometry3D.get_closest_point_to_segment(center, Vector3.ZERO, target)
		if nearest.distance_to(center) - radius < lane_radius:
			return true
	return false


func _build_multimesh(source: ObstacleField) -> MultiMesh:
	var mesh := SphereMesh.new()  # few segments = big flat facets
	mesh.radius = 1.0
	mesh.height = 2.0
	mesh.radial_segments = 7
	mesh.rings = 4
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = source.size()
	var rng := RandomNumberGenerator.new()
	rng.seed = random_seed + 1
	for i: int in source.size():
		var spin := Basis.from_euler(Vector3(rng.randf(), rng.randf(), rng.randf()) * TAU)
		# Slightly lumpy; the drawn radius is the collision radius / collision_fit.
		var squash := Vector3(
			rng.randf_range(0.9, 1.0), rng.randf_range(0.88, 1.0), rng.randf_range(0.92, 1.0)
		)
		var rock_basis := spin * Basis.from_scale(squash * source.radii[i] / collision_fit)
		mm.set_instance_transform(i, Transform3D(rock_basis, source.centers[i]))
	return mm
