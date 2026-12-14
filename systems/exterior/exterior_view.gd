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

## Universe scene to show outside (scenes/exterior/universe.tscn).
@export var universe_scene: PackedScene
## Shared material on every viewport pane.
@export var window_material: ShaderMaterial
## The ship interior. Its transform maps interior space to ship space.
@export var interior_root: Node3D

@export_group("Motion")
@export var idle_speed := 4.0
@export var cruise_speed := 160.0
@export var acceleration := 30.0

var speed := 0.0
var target_speed := 0.0
## Where the ship is in the universe. Forward is -Z.
var ship_transform := Transform3D.IDENTITY

var viewport: SubViewport
var camera: Camera3D
var universe: Node3D


func _ready() -> void:
	process_priority = 100  # after the player has moved and turned this frame
	speed = idle_speed
	target_speed = idle_speed
	viewport = SubViewport.new()
	viewport.name = "ExteriorViewport"
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d = Viewport.MSAA_DISABLED
	viewport.size = _main_size()
	add_child(viewport)
	if universe_scene:
		universe = universe_scene.instantiate()
		viewport.add_child(universe)
	camera = Camera3D.new()
	camera.name = "ExteriorCamera"
	camera.near = 0.5
	camera.far = 40000.0
	viewport.add_child(camera)
	camera.current = true
	if window_material:
		window_material.set_shader_parameter("exterior", viewport.get_texture())
	get_viewport().size_changed.connect(func() -> void: viewport.size = _main_size())


func set_cruise(on: bool) -> void:
	target_speed = cruise_speed if on else idle_speed


func get_velocity() -> Vector3:
	return ship_transform.basis * Vector3.FORWARD * speed


func _process(delta: float) -> void:
	advance(delta)
	sync_camera()


## Moves the ship through the universe. Only exterior state changes.
func advance(delta: float) -> void:
	speed = move_toward(speed, target_speed, acceleration * delta)
	ship_transform.origin += get_velocity() * delta
	if universe and universe.has_method("set_ship_state"):
		universe.set_ship_state(ship_transform, get_velocity())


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
