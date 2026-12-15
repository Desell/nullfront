class_name ExteriorView
extends Node
## Decoupled interior / exterior (GDD §3 "Ship Architecture").
##
## The ship interior never moves: it sits at the world origin and players
## walk on it with ordinary, perfectly still physics. The universe outside
## lives in its own World3D inside a SubViewport. Each frame this node moves
## the ship through that universe and puts an exterior camera where the
## player's camera would be if the interior were flying there. Viewport glass
## (exterior_window.gdshader) shows that render at the same screen pixels, so
## stars slide past the windows while nothing inside can jitter.
##
## Owner: the local peer (camera, viewport); `ship_transform` follows the
## server-owned ShipFlight (ADR 0003, ADR 0009).

## After the player has moved and turned this frame.
const PROCESS_PRIORITY := 100
## Exterior camera near clip plane, in metres.
const CAMERA_NEAR := 0.5
## Exterior camera far clip plane, in metres: past the backdrop at
## Universe.far_radius (900 km), so a star system's planets (within 130 km
## of the arrival point, data/star_systems/generation_rules.tres) are drawn
## at their true positions. Godot's reversed-Z depth buffer keeps depth
## precise over this range with CAMERA_NEAR at 0.5 m.
const CAMERA_FAR := 1000000.0

## Universe scene to show outside (scenes/exterior/universe.tscn).
@export var universe_scene: PackedScene
## Shared material on every viewport pane.
@export var window_material: ShaderMaterial
## The ship interior. Its transform maps interior space to ship space.
@export var interior_root: Node3D

## The ship's flight model. Without one (tests, tools) the ship stays put.
@export var flight: ShipFlight

## Where the ship is in the universe this frame. Forward is -Z.
var ship_transform := Transform3D.IDENTITY
## Ship speed (m/s), for screens and the HUD.
var speed := 0.0

## The universe's own render (its own World3D), shown on the viewport glass.
var viewport: SubViewport
## Follows the interior camera through the universe.
var camera: Camera3D
## The universe scene instance (null without universe_scene).
var universe: Universe


func _ready() -> void:
	process_priority = PROCESS_PRIORITY
	viewport = SubViewport.new()
	viewport.name = "ExteriorViewport"
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	viewport.size = _main_size()
	add_child(viewport)
	if universe_scene:
		var scene_root := universe_scene.instantiate()
		universe = scene_root as Universe
		if universe == null:
			push_error("%s: universe_scene's root is not a Universe" % name)
		viewport.add_child(scene_root)
	camera = Camera3D.new()
	camera.name = "ExteriorCamera"
	camera.near = CAMERA_NEAR
	camera.far = CAMERA_FAR
	viewport.add_child(camera)
	camera.current = true
	if window_material:
		window_material.set_shader_parameter("exterior", viewport.get_texture())
	get_viewport().size_changed.connect(func() -> void: viewport.size = _main_size())


func _process(_delta: float) -> void:
	advance()
	sync_camera()


## Ship velocity in the universe (m/s); zero without a flight model.
func get_velocity() -> Vector3:
	return flight.body.velocity if flight else Vector3.ZERO


## Follows the flight model, smoothed between physics ticks. Only exterior
## state changes; the interior stays at the origin.
func advance() -> void:
	if flight:
		ship_transform = flight.get_render_transform()
	var velocity := get_velocity()
	speed = velocity.length()
	if universe:
		universe.set_ship_state(ship_transform, velocity)


## Puts the exterior camera where the interior camera is, in universe space.
func sync_camera() -> void:
	var interior_camera := get_viewport().get_camera_3d()
	if interior_camera == null or interior_root == null:
		return
	var in_ship := (
		interior_root.global_transform.affine_inverse() * interior_camera.global_transform
	)
	camera.global_transform = ship_transform * in_ship
	camera.fov = interior_camera.fov
	camera.keep_aspect = interior_camera.keep_aspect


func _main_size() -> Vector2i:
	var size := Vector2i(get_viewport().get_visible_rect().size)
	return Vector2i(maxi(size.x, 2), maxi(size.y, 2))
