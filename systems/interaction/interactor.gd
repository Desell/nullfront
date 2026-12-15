class_name Interactor
extends RayCast3D
## The player's "hand": a ray from the camera that finds the Interactable in
## front of it and forwards the use / alt-use keys to it as requests.
##
## Only the local player's interactor reads input. When the target changes
## while a key is held, the old target gets the release so holds never stick.
##
## Owner: the local peer (its multiplayer authority); it holds no shared
## state and only sends requests to the server (ARCHITECTURE §7).
## GDD §4 Ship Mastery (see Interactable).

signal target_changed(target: Interactable)

## Length of the ray from the camera, in metres. Each Interactable's own
## interact_range (capped at this length in its export range) decides
## whether it can be used.
const RAY_LENGTH := 3.0

var target: Interactable = null
## Set while a menu has the input: no new presses.
var input_suspended := false
var _held_primary: Interactable = null
var _held_alt: Interactable = null


func _ready() -> void:
	collision_mask = Interactable.INTERACT_LAYER_BIT
	collide_with_areas = true
	collide_with_bodies = true
	target_position = Vector3(0, 0, -RAY_LENGTH)


func _unhandled_input(event: InputEvent) -> void:
	if (
		not is_multiplayer_authority()
		or input_suspended
		or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED
	):
		return
	if event.is_action_pressed("interact"):
		press_primary()
	elif event.is_action_released("interact"):
		_release_primary()
	elif event.is_action_pressed("interact_alt"):
		press_alt()
	elif event.is_action_released("interact_alt"):
		_release_alt()


func _physics_process(_delta: float) -> void:
	if not is_multiplayer_authority():
		return
	_update_target()
	if target != _held_primary and _held_primary:
		_release_primary()
	if target != _held_alt and _held_alt:
		_release_alt()


## Walks up from a collider to the Interactable that owns it.
static func interactable_from(collider: Object) -> Interactable:
	var node := collider as Node
	while node:
		if node is Interactable:
			return node
		node = node.get_parent()
	return null


## Starts a primary use (the use key) on the current target, if any.
func press_primary() -> void:
	if target:
		_held_primary = target
		target.request(Interactable.Action.PRIMARY_START)


## Starts an alt use (the alt-use key) on the current target, if any.
func press_alt() -> void:
	if target:
		_held_alt = target
		target.request(Interactable.Action.ALT_START)


## Lets go of anything held, e.g. when a menu takes the input.
func release_all() -> void:
	_release_primary()
	_release_alt()


func _update_target() -> void:
	var found: Interactable = null
	if is_colliding():
		found = interactable_from(get_collider())
		if (
			found
			and (
				not found.enabled
				or get_collision_point().distance_to(global_position) > found.interact_range
			)
		):
			found = null
	if found != target:
		target = found
		target_changed.emit(target)


func _release_primary() -> void:
	if _held_primary and is_instance_valid(_held_primary):
		_held_primary.request(Interactable.Action.PRIMARY_END)
	_held_primary = null


func _release_alt() -> void:
	if _held_alt and is_instance_valid(_held_alt):
		_held_alt.request(Interactable.Action.ALT_END)
	_held_alt = null
