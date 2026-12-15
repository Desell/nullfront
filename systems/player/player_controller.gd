class_name PlayerController
extends CharacterBody3D
## First-person crew member: walk, sprint, crouch, jump and climb ladders.
##
## Movement is owned by the peer that plays this character (its multiplayer
## authority); other peers will get its transform replicated in M7. All
## motion is in the ship interior's own space, which never moves (see
## ExteriorView), so the floor under the player is perfectly still.
## GDD §3 (first-person, physical controls).

## Speed away from the rungs when jumping off a ladder, in m/s.
const LADDER_JUMP_OFF_SPEED := 2.0
## Upward speed when jumping off a ladder, in m/s.
const LADDER_JUMP_OFF_LIFT := 1.5
## Looking further down than this (degrees) makes "forward" climb down.
const LADDER_DESCEND_PITCH_DEGREES := -35.0
## Sideways speed while on a ladder, in m/s.
const LADDER_STRAFE_SPEED := 1.2
## Speed (m/s) the acceleration scale never drops below, so a slow wished
## speed still gets up to speed promptly.
const ACCEL_MIN_SPEED := 1.0
## Squared length below which a wish direction counts as zero.
const MIN_WISH_LENGTH_SQUARED := 0.0001

@export_group("Speeds (m/s)")
## Walking speed, in m/s.
@export_range(0.0, 20.0, 0.1, "or_greater", "suffix:m/s") var walk_speed := 3.6
## Sprinting speed (forward only), in m/s.
@export_range(0.0, 20.0, 0.1, "or_greater", "suffix:m/s") var sprint_speed := 6.0
## Crouched speed, in m/s.
@export_range(0.0, 20.0, 0.1, "or_greater", "suffix:m/s") var crouch_speed := 1.8
## Climbing speed on a ladder, in m/s.
@export_range(0.0, 20.0, 0.1, "or_greater", "suffix:m/s") var ladder_speed := 2.4
## Upward speed of a jump, in m/s.
@export_range(0.0, 20.0, 0.1, "or_greater", "suffix:m/s") var jump_velocity := 4.2
## How fast horizontal speed reaches the wished speed on the floor, per
## second, scaled by that speed but never by less than ACCEL_MIN_SPEED (so
## m/s² = accel × max(speed, ACCEL_MIN_SPEED)).
@export_range(0.0, 50.0, 0.5, "or_greater") var ground_accel := 14.0
## The same in the air (less control while falling).
@export_range(0.0, 50.0, 0.5, "or_greater") var air_accel := 3.0

@export_group("Body (m)")
## Capsule height standing, in metres.
@export_range(0.5, 3.0, 0.01, "or_greater", "suffix:m") var stand_height := 1.8
## Capsule height crouched, in metres.
@export_range(0.5, 3.0, 0.01, "or_greater", "suffix:m") var crouch_height := 1.1
## Eyes sit this far below the top of the capsule, in metres.
@export_range(0.0, 0.5, 0.01, "suffix:m") var eye_drop := 0.14
## Crouch / stand blend speed: share of the stand-to-crouch travel per second.
@export_range(0.0, 50.0, 0.5, "or_greater") var crouch_blend_speed := 10.0

@export_group("Look")
## Radians of turn per pixel of mouse motion.
@export_range(0.0, 0.02, 0.0001, "or_greater") var mouse_sensitivity := 0.0022
## Gamepad look speed at full stick, in rad/s.
@export_range(0.0, 10.0, 0.1, "or_greater", "suffix:rad/s") var pad_look_speed := 2.6
## Largest look angle up or down, in degrees.
@export_range(0.0, 89.0, 0.5, "suffix:°") var max_pitch_degrees := 88.0

## Network peer that controls this player (1 = host / solo).
var peer_id := 1
## When set, used instead of the keyboard/gamepad (tests and bots).
var input_override: PlayerInput = null
## True while a menu has the input (pause): the player stands still and
## ignores move, look and jump, but physics (gravity, landing) keeps running.
var input_suspended := false
## True while this player flies the ship from the helm: no walking or
## looking around, and the use key is free (the helm keys take over).
var at_helm := false
## True while crouched (or stuck crouched under a low ceiling).
var is_crouching := false
## Ladder the player is touching, set by Ladder areas.
var ladder: Ladder = null
## Ship space (room, corridor) the player is in.
var current_space: ShipSpace = null
## Ids of every space visited (for the walkthrough check).
var visited_spaces: Array[StringName] = []

var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _height := 1.8  # current capsule height (m), blends between the two

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera
@onready var interactor: Interactor = $Head/Camera/Interactor
@onready var _shape: CollisionShape3D = $Shape


func _enter_tree() -> void:
	add_to_group(Interactable.PLAYERS_GROUP)
	set_multiplayer_authority(peer_id)


func _ready() -> void:
	_height = stand_height
	_apply_height(stand_height)
	camera.current = is_multiplayer_authority()


func _unhandled_input(event: InputEvent) -> void:
	if not is_multiplayer_authority():
		return
	if input_suspended or at_helm:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var motion := event as InputEventMouseMotion
		set_look(
			rotation.y - motion.relative.x * mouse_sensitivity,
			head.rotation.x - motion.relative.y * mouse_sensitivity
		)


func _process(delta: float) -> void:
	if not is_multiplayer_authority() or input_override or input_suspended or at_helm:
		return
	var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
	if stick != Vector2.ZERO:
		set_look(
			rotation.y - stick.x * pad_look_speed * delta,
			head.rotation.x - stick.y * pad_look_speed * delta
		)


func _physics_process(delta: float) -> void:
	if not is_multiplayer_authority():
		return
	var input: PlayerInput
	if input_suspended or at_helm:
		input = PlayerInput.new()
		input.crouch = is_crouching  # don't pop up out of a crawlway on pause
	else:
		input = input_override if input_override else PlayerInput.from_input_map()
	_update_crouch(input.crouch, delta)
	if ladder and is_instance_valid(ladder):
		_move_on_ladder(input)
	else:
		_move_on_foot(input, delta)
	move_and_slide()
	if input_override:
		input_override.jump = false  # a jump is one tick, like just_pressed


## Called by ShipGreybox room volumes.
func enter_space(space: ShipSpace) -> void:
	current_space = space
	if not visited_spaces.has(space.id):
		visited_spaces.append(space.id)


## World position of the camera (the player's eyes).
func get_eye_position() -> Vector3:
	return camera.global_position


## Head pitch in radians (up is positive).
func get_pitch() -> float:
	return head.rotation.x


## Sets body yaw and head pitch (radians); pitch is clamped to max_pitch_degrees.
func set_look(yaw: float, pitch: float) -> void:
	rotation.y = yaw
	var limit := deg_to_rad(max_pitch_degrees)
	head.rotation.x = clampf(pitch, -limit, limit)


## Puts the player at the helm (no walking, use key freed) or back on foot.
func set_at_helm(flying: bool) -> void:
	at_helm = flying
	interactor.input_suspended = flying or input_suspended
	if flying:
		interactor.release_all()


func _move_on_foot(input: PlayerInput, delta: float) -> void:
	if not is_on_floor():
		velocity.y -= _gravity * delta
	elif input.jump and not is_crouching:
		velocity.y = jump_velocity
	var speed := walk_speed
	if is_crouching:
		speed = crouch_speed
	elif input.sprint and input.move.y > 0.0:
		speed = sprint_speed
	var wish := _wish_direction(input.move) * speed
	var accel := ground_accel if is_on_floor() else air_accel
	var horizontal := Vector3(velocity.x, 0, velocity.z).move_toward(
		wish, accel * delta * maxf(speed, ACCEL_MIN_SPEED)
	)
	velocity.x = horizontal.x
	velocity.z = horizontal.z


## On a ladder: forward climbs (down when looking well below level), back
## descends, strafing moves a little, jump lets go.
func _move_on_ladder(input: PlayerInput) -> void:
	if input.jump:
		var away: Vector3 = ladder.global_transform.basis.z
		velocity = away * LADDER_JUMP_OFF_SPEED + Vector3.UP * LADDER_JUMP_OFF_LIFT
		ladder = null
		return
	var climb := input.move.y
	if head.rotation.x < deg_to_rad(LADDER_DESCEND_PITCH_DEGREES):
		climb = -climb
	velocity = _wish_direction(input.move) * LADDER_STRAFE_SPEED
	velocity.y = climb * ladder_speed
	if is_on_floor() and climb < 0.0:
		velocity.y = 0.0


func _wish_direction(move: Vector2) -> Vector3:
	var dir := global_transform.basis * Vector3(move.x, 0, -move.y)
	dir.y = 0
	return (
		dir.normalized() * minf(move.length(), 1.0)
		if dir.length_squared() > MIN_WISH_LENGTH_SQUARED
		else Vector3.ZERO
	)


func _update_crouch(want: bool, delta: float) -> void:
	if want and not is_crouching:
		is_crouching = true
	elif not want and is_crouching and _can_stand():
		is_crouching = false
	var target := crouch_height if is_crouching else stand_height
	if not is_equal_approx(_height, target):
		_height = move_toward(
			_height, target, crouch_blend_speed * delta * (stand_height - crouch_height)
		)
		_apply_height(_height)


## True when there is head room to stand up.
func _can_stand() -> bool:
	var rise := stand_height - _height
	return rise <= 0.0 or not test_move(global_transform, Vector3.UP * rise)


func _apply_height(height: float) -> void:
	var capsule := _shape.shape as CapsuleShape3D
	capsule.height = height
	_shape.position.y = height / 2.0
	head.position.y = height - eye_drop
