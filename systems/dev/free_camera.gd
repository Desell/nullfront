class_name FreeCamera
extends Node3D
## Dev tool (F4): a free-fly camera for looking at the ship from outside.
##
## While active it takes over the view and holds the player's and helm's input
## (so WASD does not walk or fly the ship); the ship, the player and flight are
## never touched. It adds its own sun, fill and backdrop (the game has no
## outside lighting). Pausing freezes it. Turning it off restores the
## player's camera.

const START_POSITION := Vector3(34.0, 12.0, -58.0)
const LOOK_AT := Vector3(0.0, 3.0, -4.0)
const BASE_SPEED := 14.0
const FAST_FACTOR := 3.0
const SENSITIVITY := 0.003

var active := false
var camera: Camera3D

var _player: PlayerController
var _helm: HelmControl
var _hud: Hud
var _lights: Array[DirectionalLight3D] = []
var _speed_scale := 1.0


func bind(player: PlayerController, helm: HelmControl, hud: Hud) -> void:
	_player = player
	_helm = helm
	_hud = hud


func _ready() -> void:
	camera = Camera3D.new()
	camera.name = "Camera"
	camera.far = 800.0
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.03, 0.04, 0.08)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.5, 0.55, 0.7)
	env.ambient_light_energy = 1.8
	camera.environment = env
	add_child(camera)
	for spec: Array in [[Vector3(-35, -40, 0), 2.2, Color.WHITE], [Vector3(-20, 140, 0), 1.0, Color(0.7, 0.8, 1.0)]]:
		var light := DirectionalLight3D.new()
		light.rotation_degrees = spec[0]
		light.light_energy = spec[1]
		light.light_color = spec[2]
		light.shadow_enabled = false
		light.visible = false
		add_child(light)
		_lights.append(light)
	set_process(false)
	set_process_unhandled_input(false)


func set_active(on: bool) -> void:
	if on == active:
		return
	active = on
	for light: DirectionalLight3D in _lights:
		light.visible = on
	set_process(on)
	set_process_unhandled_input(on)
	if on:
		camera.global_position = START_POSITION
		camera.look_at(LOOK_AT)
		camera.make_current()
		_hold_input(true)
	else:
		camera.clear_current()
		if _player and is_instance_valid(_player.camera):
			_player.camera.make_current()
		_hold_input(_hud != null and _hud.is_paused())


func _hold_input(held: bool) -> void:
	if _player:
		_player.input_suspended = held
		_player.interactor.input_suspended = (
			held or _player.at_helm or _player.console != null
		)
	if _helm:
		_helm.input_suspended = held


func _paused() -> bool:
	return _hud != null and _hud.is_paused()


func _unhandled_input(event: InputEvent) -> void:
	if _paused():
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var motion := event as InputEventMouseMotion
		camera.rotation.y -= motion.relative.x * SENSITIVITY
		camera.rotation.x = clampf(
			camera.rotation.x - motion.relative.y * SENSITIVITY, -1.55, 1.55
		)
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_speed_scale = minf(_speed_scale * 1.25, 8.0)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_speed_scale = maxf(_speed_scale / 1.25, 0.1)


func _process(delta: float) -> void:
	_hold_input(true)  # unpausing must not hand WASD back to the player
	if _paused():
		return
	var move := Vector3.ZERO
	if Input.is_physical_key_pressed(KEY_W):
		move.z -= 1.0
	if Input.is_physical_key_pressed(KEY_S):
		move.z += 1.0
	if Input.is_physical_key_pressed(KEY_A):
		move.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D):
		move.x += 1.0
	if Input.is_physical_key_pressed(KEY_E) or Input.is_physical_key_pressed(KEY_SPACE):
		move.y += 1.0
	if Input.is_physical_key_pressed(KEY_Q) or Input.is_physical_key_pressed(KEY_CTRL):
		move.y -= 1.0
	var speed := BASE_SPEED * _speed_scale
	if Input.is_physical_key_pressed(KEY_SHIFT):
		speed *= FAST_FACTOR
	camera.global_position += camera.global_basis * move.normalized() * speed * delta
