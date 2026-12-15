class_name SystemBodies
extends Node3D
## The current star system's star and planets in the exterior universe, at
## their true generated positions and sizes (PLAN M2, GDD §2 Phase 1):
## placeholder faceted spheres, the planets in their biome's flat-shaded
## palette material (Appendix A).
##
## They are tens of kilometres away; ExteriorView's camera reaches past them
## (CAMERA_FAR) and the backdrop stars sit beyond that, so they are drawn
## where they are and hide each other correctly.
##
## Owner: the local peer, built from the StarSystem every peer generates
## from the server's seed. Visual only: flying into a planet is not a
## collision yet.

## Facets around a planet's equator (few = big flat facets).
const PLANET_SEGMENTS := 12
## Facet rings from pole to pole on a planet.
const PLANET_RINGS := 7
## Facets around the star's equator.
const STAR_SEGMENTS := 10
## Facet rings from pole to pole on the star.
const STAR_RINGS := 6

## Material for the star.
@export var star_material: Material

## The system shown, or null.
var system: StarSystem

var _bodies: Array[MeshInstance3D] = []


## Replaces whatever was shown with `new_system`'s star and planets (null
## shows nothing).
func show_system(new_system: StarSystem) -> void:
	for body: MeshInstance3D in _bodies:
		body.queue_free()
	_bodies.clear()
	system = new_system
	if system == null:
		return
	_add_body(
		"Star", system.star_position, system.star_radius_m, STAR_SEGMENTS, STAR_RINGS, star_material
	)
	for planet: PlanetData in system.planets:
		var material: Material = planet.biome.planet_material if planet.biome else null
		if material == null:
			push_warning("%s: planet %s has no biome material" % [name, planet.id])
		_add_body(
			"Planet_%s" % planet.id,
			planet.position,
			planet.radius_m,
			PLANET_SEGMENTS,
			PLANET_RINGS,
			material
		)


## How many bodies are drawn (star and planets).
func body_count() -> int:
	return _bodies.size()


func _add_body(
	body_name: String, center: Vector3, radius: float, segments: int, rings: int, material: Material
) -> void:
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius * 2.0
	mesh.radial_segments = segments
	mesh.rings = rings
	var body := MeshInstance3D.new()
	body.name = body_name
	body.mesh = mesh
	body.position = center
	body.material_override = material
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(body)
	_bodies.append(body)
