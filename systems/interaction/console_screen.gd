class_name ConsoleScreen
extends Node3D
## A diegetic screen in the world: a CrtScreen drawn into its own
## SubViewport and shown on a flat quad. Every peer draws its own copy, so
## crewmates see the screen's shared state and who uses it, not the user's
## focus or cursor (docs/UX.md §1.4). The screen faces this node's +Z.
##
## The user's input reaches it through push_input() and push_pointer(); it
## never reads input itself, so only the user drives it.
##
## Owner: nobody; it shows what its Console's state says and owns none.
## Contract for screens built on it (ARCHITECTURE §7): see CrtScreen.
## GDD Appendix A (diegetic CRT screens), docs/BRANDING.md.

## Emitted when the screen's Leave button is used.
signal leave_requested

## Share of the view the screen fills in console focus (1 = edge to edge).
const FOCUS_FILL := 0.9
## Smallest focus distance, in metres (keeps the camera off the glass).
const MIN_FOCUS_DISTANCE := 0.15

## Size of the glass in metres (width, height).
@export var size_m := Vector2(0.64, 0.4)
## Resolution of the screen's viewport in pixels; the ratio should match
## size_m.
@export var resolution := Vector2i(960, 600)
## Content to show; null builds a plain CrtScreen with title and lines.
@export var content_scene: PackedScene
## Header title for the plain CrtScreen (a GDD name, e.g. "Star map").
@export var title := ""
## Body lines for the plain CrtScreen.
@export var lines: PackedStringArray = []

## The SubViewport the content is drawn in.
var viewport: SubViewport
## The screen's content (root of the viewport).
var content: CrtScreen

var _mesh: MeshInstance3D


func _ready() -> void:
	viewport = SubViewport.new()
	viewport.name = "Viewport"
	viewport.size = resolution
	viewport.disable_3d = true
	viewport.transparent_bg = false
	viewport.gui_embed_subwindows = true
	viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(viewport)
	content = _build_content()
	viewport.add_child(content)
	content.leave_requested.connect(leave_requested.emit)
	_mesh = MeshInstance3D.new()
	_mesh.name = "Glass"
	var quad := QuadMesh.new()
	quad.size = size_m
	_mesh.mesh = quad
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_texture = viewport.get_texture()
	_mesh.material_override = material
	_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_mesh)


## Shows who uses the console in the header ("" = nobody).
func set_user_text(user: String) -> void:
	if content:
		content.set_user(user)


## Called when console focus starts: focus goes to the screen's default
## control (UX.md §2.4: there is always a focused control).
func focus_entered() -> void:
	if content:
		content.focus_default()


## Called when console focus ends: nothing on the screen keeps focus.
func focus_exited() -> void:
	if content:
		content.clear_focus()


## Back one level on the screen; false when it is at its top level and
## Back should leave the console.
func back() -> bool:
	return content != null and content.back()


## Sends a key, pad button or action event to the screen.
func push_input(event: InputEvent) -> void:
	if viewport:
		viewport.push_input(event, true)


## Sends a mouse event to the screen, at the point the ray (from the camera
## through the cursor) hits the glass. Returns false when it misses.
func push_pointer(event: InputEventMouse, ray_origin: Vector3, ray_dir: Vector3) -> bool:
	var pixel := pixel_at(ray_origin, ray_dir)
	if pixel.x < 0.0:
		return false
	var local := event.duplicate() as InputEventMouse
	local.position = pixel
	local.global_position = pixel
	push_input(local)
	return true


## Viewport pixel where a world-space ray hits the glass, or (-1, -1).
func pixel_at(ray_origin: Vector3, ray_dir: Vector3) -> Vector2:
	var inverse := global_transform.affine_inverse()
	var origin := inverse * ray_origin
	var dir := inverse.basis * ray_dir
	if absf(dir.z) < 0.000001:
		return Vector2(-1, -1)
	var t := -origin.z / dir.z
	if t <= 0.0:
		return Vector2(-1, -1)
	var hit := origin + dir * t
	var u := hit.x / size_m.x + 0.5
	var v := 0.5 - hit.y / size_m.y
	if u < 0.0 or u > 1.0 or v < 0.0 or v > 1.0:
		return Vector2(-1, -1)
	return Vector2(u * resolution.x, v * resolution.y)


## Where a camera with this vertical field of view (degrees) and aspect
## ratio sits to see the whole screen square on, FOCUS_FILL of the view.
func focus_transform(fov_degrees: float, aspect: float) -> Transform3D:
	var half_tan := tan(deg_to_rad(fov_degrees) / 2.0)
	var fit_height := size_m.y / 2.0 / half_tan
	var fit_width := size_m.x / 2.0 / (half_tan * maxf(aspect, 0.01))
	var distance := maxf(maxf(fit_height, fit_width) / FOCUS_FILL, MIN_FOCUS_DISTANCE)
	var pose := global_transform.orthonormalized()
	return Transform3D(pose.basis, pose.origin + pose.basis.z * distance)


func _build_content() -> CrtScreen:
	if content_scene:
		var node := content_scene.instantiate()
		if node is CrtScreen:
			return node as CrtScreen
		node.free()
		push_error("%s: content_scene's root is not a CrtScreen; showing a plain one" % name)
	var plain := CrtScreen.new()
	plain.title = title
	plain.lines = lines
	return plain
