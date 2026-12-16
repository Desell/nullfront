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
## Walking actions that move screen focus in console focus, and the UI
## action each one sends (docs/UX.md §1.4: movement navigates the screen).
const CONSOLE_NAVIGATION := {
	&"move_forward": &"ui_up",
	&"move_back": &"ui_down",
	&"move_left": &"ui_left",
	&"move_right": &"ui_right",
}
## The UI action Interact becomes in console focus (UX.md §1.4).
const CONSOLE_CONFIRM := &"ui_accept"
## Actions that keep working in console focus (pause, debug keys): they are
## passed on, not sent to the screen. Must match the "global" list in
## tools/godot/qa/input_contexts.json (test_console.gd checks it).
const CONSOLE_PASS_THROUGH: Array[StringName] = [
	&"pause", &"debug_overlay", &"debug_reset_ship", &"debug_quit"
]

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
## Console this player uses (console focus), null when none: no walking or
## looking around; the camera faces the screen and input drives it.
var console: Console = null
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
var _camera_rest := Transform3D.IDENTITY  # camera pose in the head, on foot
var _camera_tween: Tween
var _fov_rest := 0.0  # camera field of view on foot
var _last_focus_seconds := 0.0  # the camera returns as fast as it went
## Set on leaving a console: B is both Leave and crouch, so crouch is
## ignored until it is let go.
var _crouch_released_needed := false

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
	_camera_rest = camera.transform


## Console focus input: Leave, the mouse on the glass, Interact as confirm
## and the screen's own keys. Runs before _unhandled_input, so nothing else
## acts on them; pause and debug keys pass on.
func _input(event: InputEvent) -> void:
	if console == null or input_suspended or not is_multiplayer_authority():
		return
	if event.is_action_pressed(Console.LEAVE_ACTION):
		# Back one level on the screen first; leave from its top level.
		if console.screen == null or not console.screen.back():
			console.request_leave()
		get_viewport().set_input_as_handled()
		return
	for action: StringName in CONSOLE_PASS_THROUGH:
		if event.is_action(action):
			return
	if route_console_input(event):
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if not is_multiplayer_authority():
		return
	if _controls_taken():
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var motion := event as InputEventMouseMotion
		set_look(
			rotation.y - motion.relative.x * mouse_sensitivity,
			head.rotation.x - motion.relative.y * mouse_sensitivity
		)


func _process(delta: float) -> void:
	if not is_multiplayer_authority():
		return
	if console and not input_suspended:
		_navigate_console()
	if input_override or _controls_taken():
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
	if _controls_taken():
		input = PlayerInput.new()
		input.crouch = is_crouching  # don't pop up out of a crawlway on pause
	else:
		input = input_override if input_override else PlayerInput.from_input_map()
		if _crouch_released_needed:
			_crouch_released_needed = input.crouch
			input.crouch = is_crouching and input.crouch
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
## `seat_drop` (m) and `fov` (degrees) seat the camera while flying; the
## camera settles over `seconds` and returns the same way.
func set_at_helm(flying: bool, seat_drop := 0.0, fov := 0.0, seconds := 0.0) -> void:
	var was_flying := at_helm
	at_helm = flying
	interactor.input_suspended = flying or input_suspended or console != null
	if flying:
		interactor.release_all()
	if not is_multiplayer_authority() or console != null or flying == was_flying:
		return
	if _fov_rest == 0.0:
		_fov_rest = camera.fov
	var pose := _camera_rest
	if flying:
		pose.origin.y -= seat_drop
	_move_camera(pose, false, seconds)
	var target_fov := fov if flying and fov > 0.0 else _fov_rest
	if seconds <= 0.0:
		camera.fov = target_fov
	else:
		create_tween().tween_property(camera, "fov", target_fov, seconds)


## Puts the player in console focus at a console (null: back on foot). The
## camera moves to face its screen and back; on this peer only.
func set_console(target: Console) -> void:
	if target == console:
		return
	if console and console.screen:
		console.screen.focus_exited()
	if target == null:
		_crouch_released_needed = true
	console = target
	interactor.input_suspended = console != null or at_helm or input_suspended
	if console:
		interactor.release_all()
	if not is_multiplayer_authority():
		return
	var seconds := console.focus_seconds if console else _last_focus_seconds
	_last_focus_seconds = seconds
	if console and console.screen:
		var view := get_viewport().get_visible_rect().size
		_move_camera(
			console.screen.focus_transform(camera.fov, view.x / maxf(view.y, 1.0)), true, seconds
		)
		console.screen.focus_entered()
	else:
		_move_camera(_camera_rest, false, seconds)
	if DisplayServer.get_name() != "headless" and not input_suspended:
		Input.mouse_mode = (Input.MOUSE_MODE_VISIBLE if console else Input.MOUSE_MODE_CAPTURED)


## Sends one input event to the console's screen. Returns true when the
## screen took it. Mouse events hit the glass under the cursor; Interact
## (key or pad) confirms; other keys and pad buttons go as they are (arrow
## keys, D-pad, Tab, Enter, A). Stick motion is left to _navigate_console.
func route_console_input(event: InputEvent) -> bool:
	if console == null or console.screen == null:
		return false
	var screen := console.screen
	if event is InputEventMouse:
		var mouse := event as InputEventMouse
		return screen.push_pointer(
			mouse,
			camera.project_ray_origin(mouse.position),
			camera.project_ray_normal(mouse.position)
		)
	var button := event is InputEventKey or event is InputEventJoypadButton
	if button and (event.is_action(&"interact") or event.is_action(Console.CONFIRM_ACTION)):
		if not event.is_echo():
			screen.push_input(_ui_action(CONSOLE_CONFIRM, event.is_pressed()))
	elif button or event is InputEventAction:
		screen.push_input(event)
	else:
		return false  # stick motion: _navigate_console
	return true


## True while something else has the controls: a menu, the helm or a console.
func _controls_taken() -> bool:
	return input_suspended or at_helm or console != null


## Walking keys and the left stick move screen focus, one step per press.
func _navigate_console() -> void:
	if console.screen == null:
		return
	for action: StringName in CONSOLE_NAVIGATION:
		if Input.is_action_just_pressed(action):
			console.screen.push_input(_ui_action(CONSOLE_NAVIGATION[action], true))
			console.screen.push_input(_ui_action(CONSOLE_NAVIGATION[action], false))


## Moves the camera to a pose: global when `world`, else in the head.
func _move_camera(pose: Transform3D, world: bool, seconds: float) -> void:
	if _camera_tween:
		_camera_tween.kill()
	var property := "global_transform" if world else "transform"
	if seconds <= 0.0:
		camera.set(property, pose)
		return
	_camera_tween = create_tween()
	(
		_camera_tween
		. tween_property(camera, property, pose, seconds)
		. set_trans(Tween.TRANS_SINE)
		. set_ease(Tween.EASE_OUT)
	)


static func _ui_action(action: StringName, pressed: bool) -> InputEventAction:
	var ui := InputEventAction.new()
	ui.action = action
	ui.pressed = pressed
	return ui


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
