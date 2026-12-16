class_name SystemBodies
extends Node3D
## The current star system's star and planets in the exterior universe, at
## their true generated positions and sizes (PLAN M2, GDD §2 Phase 1):
## placeholder faceted spheres, the planets in their biome's flat-shaded
## palette material (Appendix A).
##
## The star lights them with its own omni light from the star's position,
## so each planet's lit side faces the star wherever it sits. They are on
## their own render layer (BODY_LAYER) that the universe's directional Sun
## leaves out, since one light direction can't be right for every orbit.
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
## Render layer of the bodies; only the star light lights it (layer 11, away
## from the default layer 1 everything else uses).
const BODY_LAYER := 1 << 10
## Star light reach beyond the farthest planet's far side, as a share.
const LIGHT_RANGE_MARGIN := 1.1

## Share of a planet's radius the number label floats above its centre.
const LABEL_LIFT := 1.4
## Label size on screen, in pixels per world unit at fixed size.
const LABEL_PIXEL_SIZE := 0.0006
## Label font size, normal and for the chosen destination.
const LABEL_FONT_SIZE := 96
const DESTINATION_FONT_SIZE := 160

## Material for the star.
@export var star_material: Material
## Brightness of the star's light on the planets (no falloff with distance).
@export_range(0.0, 16.0, 0.01) var star_light_energy := 1.3
## Colour of the star's light (the same warm white as the universe's Sun).
@export var star_light_color := Color(1.0, 0.86, 0.7)

## The system shown, or null.
var system: StarSystem

var _labels: Array[Label3D] = []
var _bodies: Array[MeshInstance3D] = []
var _star_light: OmniLight3D


## Replaces whatever was shown with `new_system`'s star and planets (null
## shows nothing).
func show_system(new_system: StarSystem) -> void:
	# Removed now, not only queued, so the new bodies get their names even
	# when two systems are shown in one frame.
	for body: MeshInstance3D in _bodies:
		remove_child(body)
		body.queue_free()
	_bodies.clear()
	_labels.clear()
	if _star_light:
		remove_child(_star_light)
		_star_light.queue_free()
		_star_light = null
	system = new_system
	if system == null:
		return
	_add_star_light()
	_add_body(
		"Star", system.star_position, system.star_radius_m, STAR_SEGMENTS, STAR_RINGS, star_material
	)
	for index: int in system.planets.size():
		var planet := system.planets[index]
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
		_add_label(index, planet)


## Marks planet `index` as the destination: its number label is drawn big
## and bright, the others small and dim (-1: no destination).
func set_destination(index: int) -> void:
	for i: int in _labels.size():
		var chosen := i == index
		_labels[i].font_size = DESTINATION_FONT_SIZE if chosen else LABEL_FONT_SIZE
		_labels[i].modulate = Color.WHITE if chosen else Color(1, 1, 1, 0.45)


## The planets' number labels, in planet order.
func get_labels() -> Array[Label3D]:
	return _labels


## The text of each planet's number label, in planet order.
func get_label_texts() -> PackedStringArray:
	var texts := PackedStringArray()
	for label: Label3D in _labels:
		texts.append(label.text)
	return texts


## How many bodies are drawn (star and planets).
func body_count() -> int:
	return _bodies.size()


## The light the star casts on its planets (null with no system).
func get_star_light() -> OmniLight3D:
	return _star_light


func _add_label(index: int, planet: PlanetData) -> void:
	var label := Label3D.new()
	label.name = "Label_%s" % planet.id
	label.text = str(index + 1)  # the number the star map shows
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.fixed_size = true
	label.no_depth_test = true
	label.shaded = false
	label.pixel_size = LABEL_PIXEL_SIZE
	label.font_size = LABEL_FONT_SIZE
	label.modulate = Color(1, 1, 1, 0.45)
	label.position = planet.position + Vector3.UP * planet.radius_m * LABEL_LIFT
	add_child(label)
	_labels.append(label)


func _add_star_light() -> void:
	var reach := 0.0
	for planet: PlanetData in system.planets:
		reach = maxf(reach, planet.position.distance_to(system.star_position) + planet.radius_m)
	_star_light = OmniLight3D.new()
	_star_light.name = "StarLight"
	_star_light.position = system.star_position
	_star_light.omni_range = maxf(reach, system.star_radius_m) * LIGHT_RANGE_MARGIN
	_star_light.omni_attenuation = 0.0  # no falloff: lit like sunlight
	_star_light.light_energy = star_light_energy
	_star_light.light_color = star_light_color
	_star_light.light_cull_mask = BODY_LAYER
	_star_light.shadow_enabled = false
	add_child(_star_light)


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
	body.layers = BODY_LAYER
	add_child(body)
	_bodies.append(body)
