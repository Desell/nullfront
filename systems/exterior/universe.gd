class_name Universe
extends Node3D
## The exterior world seen through the viewports: near star dust that
## streams past, and a far backdrop (stars, planet, moon) that stays at
## "infinity" and only drifts very slowly so the system feels huge.
##
## M1 placeholder for a star system. The Nothing (purple) is M9 and is not
## here; purple is reserved for it.
##
## Owner: each peer builds it from a seed (same seed, same sky); it follows
## the ship pose ExteriorView gives it. GDD §3 and Appendix A (Space).

## Smallest near dust speck, in metres.
const DUST_MIN_SIZE := 0.12
## Largest near dust speck, in metres.
const DUST_MAX_SIZE := 0.35
## Smallest far backdrop star, in metres.
const FAR_STAR_MIN_SIZE := 8.0
## Largest far backdrop star, in metres.
const FAR_STAR_MAX_SIZE := 26.0

@export_group("Dust")
## Dust specks around the ship.
@export_range(0, 20000, 1, "or_greater") var dust_count := 1800
## Edge of the wrapping cube the dust fills, in metres.
@export_range(1.0, 5000.0, 1.0, "or_greater", "suffix:m") var dust_box := 600.0
@export_group("Backdrop")
## Backdrop stars.
@export_range(0, 20000, 1, "or_greater") var far_star_count := 900
## Radius of the backdrop sphere, in metres.
@export_range(1.0, 30000.0, 10.0, "or_greater", "suffix:m") var far_radius := 15000.0
## How much the backdrop slides as the ship moves (0 = fixed sky).
@export_range(0.0, 1.0, 0.001) var backdrop_parallax := 0.02
@export_group("")
## Seed for the sky: same seed, same stars on every peer.
@export var random_seed := 4242

var _dust_material: ShaderMaterial

@onready var _dust: MultiMeshInstance3D = $Dust
@onready var _far_stars: MultiMeshInstance3D = $Backdrop/FarStars
@onready var _backdrop: Node3D = $Backdrop


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = random_seed
	_dust.multimesh = _scatter_box(rng, dust_count, dust_box, DUST_MIN_SIZE, DUST_MAX_SIZE)
	_dust_material = _dust.material_override as ShaderMaterial
	_dust_material.set_shader_parameter("box_size", dust_box)
	_far_stars.multimesh = _scatter_sphere(
		rng, far_star_count, far_radius, FAR_STAR_MIN_SIZE, FAR_STAR_MAX_SIZE
	)


## Moves the sky with the ship: dust streaks with velocity (m/s), the
## backdrop follows the ship's position.
func set_ship_state(ship: Transform3D, velocity: Vector3) -> void:
	_dust_material.set_shader_parameter("velocity", velocity)
	# Backdrop is centred on the ship, minus a tiny parallax drift.
	_backdrop.position = ship.origin * (1.0 - backdrop_parallax)


## What the ship can collide with out here (null when the scene has none).
func get_obstacles() -> ObstacleField:
	var rocks := get_node_or_null("Asteroids") as AsteroidField
	return rocks.field if rocks else null


func _star_mesh() -> Mesh:
	var mesh := SphereMesh.new()  # 4x2 segments: a faceted octahedron-ish gem
	mesh.radius = 0.5
	mesh.height = 1.0
	mesh.radial_segments = 4
	mesh.rings = 2
	return mesh


func _scatter_box(
	rng: RandomNumberGenerator, count: int, size: float, min_s: float, max_s: float
) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _star_mesh()
	mm.instance_count = count
	for i: int in count:
		var pos := Vector3(rng.randf(), rng.randf(), rng.randf()) * size - Vector3.ONE * size / 2
		mm.set_instance_transform(
			i, Transform3D(Basis.from_scale(Vector3.ONE * rng.randf_range(min_s, max_s)), pos)
		)
	mm.custom_aabb = AABB(-Vector3.ONE * 1e6, Vector3.ONE * 2e6)  # wrapped in the shader
	return mm


func _scatter_sphere(
	rng: RandomNumberGenerator, count: int, radius: float, min_s: float, max_s: float
) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _star_mesh()
	mm.instance_count = count
	for i: int in count:
		var dir := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
		var s := rng.randf_range(min_s, max_s)
		mm.set_instance_transform(
			i,
			Transform3D(
				Basis.from_euler(Vector3(rng.randf(), rng.randf(), rng.randf()) * TAU).scaled(
					Vector3.ONE * s
				),
				dir * radius
			)
		)
	return mm
