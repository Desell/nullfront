class_name AsteroidField
extends Node3D
## Placeholder asteroid field for the M2 flight test: faceted rocks scattered
## from a seed, drawn with one MultiMesh (one draw call per surface), and the
## same spheres handed to the flight model as an ObstacleField for
## collisions. No physics bodies (docs/PERFORMANCE.md: space-view budget).

@export var random_seed := 7031
@export var count := 260
## Field centre, relative to the universe origin (the ship starts at 0,0,0).
@export var field_center := Vector3(0, 0, -1600)
@export var field_radius := 1400.0
## Flattening of the field along Y (1 = sphere, 0.3 = a belt-like slab).
@export_range(0.05, 1.0) var flatten := 0.35
@export var min_radius := 6.0
@export var max_radius := 70.0
## Nothing spawns within this distance of the ship's start.
@export var clear_radius := 260.0
## A few rocks placed close to the start so there is something to bump into.
@export var near_rocks := PackedVector4Array(
	[Vector4(-60, 10, -420, 30), Vector4(90, -25, -650, 45), Vector4(0, 40, -900, 60)]
)
@export var material: Material
## Collision sphere radius as a share of the drawn rock's radius. The faceted
## mesh sits inside its sphere (flat faces, lumpy squash), so a full-size
## collision sphere stopped the ship visibly short of the rock.
@export_range(0.5, 1.0) var collision_fit := 0.88

var field: ObstacleField

@onready var _rocks: MultiMeshInstance3D = $Rocks


func _ready() -> void:
	field = build_field()
	_rocks.multimesh = _build_multimesh(field)
	if material:
		_rocks.material_override = material


## Same seed, same field: positions and sizes are deterministic.
func build_field() -> ObstacleField:
	var result := ObstacleField.new(maxf(max_radius * 2.0, 100.0))
	for rock in near_rocks:
		result.add(Vector3(rock.x, rock.y, rock.z), rock.w * collision_fit)
	var rng := RandomNumberGenerator.new()
	rng.seed = random_seed
	var placed := 0
	var tries := 0
	while placed < count and tries < count * 20:
		tries += 1
		var dir := Vector3(rng.randfn(), rng.randfn() * flatten, rng.randfn()).normalized()
		var pos := field_center + dir * field_radius * pow(rng.randf(), 1.0 / 3.0)
		# Small rocks are common, big ones rare.
		var radius := lerpf(min_radius, max_radius, pow(rng.randf(), 2.5))
		if pos.length() - radius < clear_radius:
			continue
		result.add(pos, radius * collision_fit)
		placed += 1
	return result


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
	for i in source.size():
		var spin := Basis.from_euler(Vector3(rng.randf(), rng.randf(), rng.randf()) * TAU)
		# Slightly lumpy; the drawn radius is the collision radius / collision_fit.
		var squash := Vector3(
			rng.randf_range(0.9, 1.0), rng.randf_range(0.88, 1.0), rng.randf_range(0.92, 1.0)
		)
		var rock_basis := spin * Basis.from_scale(squash * source.radii[i] / collision_fit)
		mm.set_instance_transform(i, Transform3D(rock_basis, source.centers[i]))
	return mm
