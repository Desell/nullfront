class_name HelmControl
extends Interactable
## The bridge helm (replaces the M1 drive lever). Use it to take the helm,
## and the leave key to let go. One pilot at a time; the server decides.
##
## The pilot's peer samples the flight keys / mouse / gamepad every physics
## tick and sends them to the server, which feeds them to ShipFlight. Solo
## play is the server, so it is a direct call.
##
## Mouse: a virtual stick. Moving the mouse deflects it; it springs back to
## centre at `stick_recenter` per second (0 = it stays where you leave it).
##
## Owner: the server owns `state` (`pilot`, peer id, 0 = free) and the
## pilot's last input; the pilot's peer samples input and sends it.
## GDD §3 (Bridge / Helm), ADR 0009.

signal pilot_changed(peer_id: int)

## Tick stamp meaning "no input received yet": far enough back to be stale.
const NO_INPUT_TICK := -1000000

@export_group("Mouse stick")
## Stick deflection per pixel of mouse motion (full deflection = 1).
@export_range(0.0, 0.05, 0.0005, "or_greater") var mouse_sensitivity := 0.006
## Stick travel back to centre per second (0 = it stays where you leave it).
@export_range(0.0, 10.0, 0.1, "or_greater") var stick_recenter := 1.5

@export_group("Console")
## Lever on the console that follows forward / back thrust (optional).
@export var throttle_node: Node3D
## Lever angle at full forward thrust, in degrees.
@export var throttle_degrees := 35.0
## Where the pilot stands while flying, in this node's space.
@export var pilot_stand := Transform3D(Basis.IDENTITY, Vector3(0, 0.05, 1.7))
## Pilot's head pitch on taking the helm, degrees (up is positive).
@export_range(-30.0, 30.0, 0.5, "suffix:°") var pilot_pitch_degrees := 0.0
## How far the pilot's eyes sit below standing height: seated in the chair.
@export_range(0.0, 1.0, 0.01, "suffix:m") var pilot_eye_drop := 0.35
## Field of view at the helm, degrees (wider than on foot: more window).
@export_range(40.0, 120.0, 1.0, "suffix:°") var pilot_fov := 88.0
## Seconds the camera takes to settle into the seat and back.
@export_range(0.0, 1.0, 0.01, "suffix:s") var seat_seconds := 0.35

@export_group("Network")
## Server: the pilot's input counts as zero when nothing new arrived for this
## many physics ticks (lost packets, a frozen or disconnected client).
@export_range(1, 600, 1, "or_greater") var input_timeout_ticks := 30

## Set while a menu has the input (pause): no flight input is sampled.
var input_suspended := false
## Virtual stick from the mouse: x yaw right, y pitch up.
var stick := Vector2.ZERO
## When set, the pilot flies with this instead of the keys (tests and bots).
var input_override: FlightInput = null

var _server_input := FlightInput.new()
var _server_input_tick := NO_INPUT_TICK
var _server_presses := 0  # last assist_presses seen from this pilot
var _assist_pulse := false
var _local_presses := 0
## Ignore roll-right until its key is let go (it is also the use key that
## took the helm).
var _roll_hold := false
var _throttle_rest := Transform3D.IDENTITY


func _ready() -> void:
	if label == "":
		label = "Helm"
	if throttle_node:
		_throttle_rest = throttle_node.transform
	super()


func _unhandled_input(event: InputEvent) -> void:
	if not is_local_pilot() or input_suspended:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var motion := (event as InputEventMouseMotion).relative
		stick = (stick + Vector2(motion.x, -motion.y) * mouse_sensitivity).limit_length(1.0)
	elif event.is_action_pressed("flight_leave_helm"):
		request(Action.PRIMARY_START)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("flight_assist_toggle"):
		_local_presses += 1
		_send(sample_input())
		get_viewport().set_input_as_handled()


func _physics_process(delta: float) -> void:
	if is_local_pilot():
		if input_suspended:
			# Paused: hands off the controls. Keep sending, so the server
			# knows the pilot is there and has let go.
			var idle := FlightInput.new()
			idle.assist_presses = _local_presses
			_send(idle)
		else:
			stick = stick.move_toward(Vector2.ZERO, stick_recenter * delta)
			_send(sample_input())
	_update_throttle()


## Peer id at the helm, 0 when it is free.
func get_pilot() -> int:
	return int(state.get("pilot", 0))


## True when this peer's player flies the ship.
func is_local_pilot() -> bool:
	return get_pilot() != 0 and get_pilot() == multiplayer.get_unique_id()


func get_status_text() -> String:
	return "free" if get_pilot() == 0 else "crewed"


## "Take  Helm  [free]" / "Leave  Helm" for the pilot / "Helm  [crewed]".
func get_prompt() -> String:
	if get_pilot() == 0:
		return "Take  %s  [free]" % label
	if is_local_pilot():
		return "Leave  %s" % label
	return "%s  [crewed]" % label


## Server only: nobody at the helm (also when the pilot disconnects, M7).
func server_release() -> void:
	set_state({"pilot": 0})


## Server: this tick's input from the pilot (empty when nobody flies).
## One-tick pulses (assist toggle) are consumed by the read.
func take_pilot_input() -> FlightInput:
	if get_pilot() == 0:
		return FlightInput.new()
	var input := _server_input.duplicate()
	if Engine.get_physics_frames() - _server_input_tick > input_timeout_ticks:
		input = FlightInput.new()  # stale: don't keep burning on old input
	input.toggle_assist = _assist_pulse
	_assist_pulse = false
	return input


## Server: what the pilot asks for. Pulses add up until the server reads them.
func server_set_input(peer_id: int, input: FlightInput) -> void:
	if peer_id != get_pilot():
		return
	# An odd number of new presses flips assist once more.
	if input.assist_presses > _server_presses and (input.assist_presses - _server_presses) % 2 == 1:
		_assist_pulse = not _assist_pulse
	_server_presses = maxi(_server_presses, input.assist_presses)
	input.toggle_assist = false
	_server_input = input
	_server_input_tick = Engine.get_physics_frames()


## Reads the flight actions and the mouse stick into one tick of input.
func sample_input() -> FlightInput:
	if input_override:
		if input_override.toggle_assist:
			_local_presses += 1  # tests set the pulse; send it as a press
			input_override.toggle_assist = false
		var forced := input_override.duplicate()
		forced.assist_presses = _local_presses
		return forced
	var input := FlightInput.new()
	input.assist_presses = _local_presses
	input.thrust = Vector3(
		Input.get_axis("flight_strafe_left", "flight_strafe_right"),
		Input.get_axis("flight_down", "flight_up"),
		Input.get_axis("flight_back", "flight_forward")
	)
	input.rotate = Vector3(
		clampf(Input.get_axis("flight_pitch_down", "flight_pitch_up") + stick.y, -1.0, 1.0),
		clampf(Input.get_axis("flight_yaw_left", "flight_yaw_right") + stick.x, -1.0, 1.0),
		Input.get_axis("flight_roll_left", "flight_roll_right")
	)
	if _roll_hold:
		if Input.is_action_pressed("flight_roll_right"):
			input.rotate.z = minf(input.rotate.z, 0.0)
		else:
			_roll_hold = false
	input.full_stop = Input.is_action_pressed("flight_full_stop")
	return input


func _initial_state() -> Dictionary:
	return {"pilot": 0}


func _server_handle(action: Action, peer_id: int) -> void:
	if action != Action.PRIMARY_START:
		return
	if get_pilot() == 0:
		set_state({"pilot": peer_id})
	elif get_pilot() == peer_id:
		server_release()


func _apply_state(new_state: Dictionary) -> void:
	var before := get_pilot()
	var first := state.is_empty()
	super(new_state)
	if get_pilot() != before or first:
		stick = Vector2.ZERO
		verb = "Take" if get_pilot() == 0 else "Leave"
		_server_input = FlightInput.new()
		_server_input_tick = NO_INPUT_TICK
		_server_presses = 0
		_assist_pulse = false
		_local_presses = 0
		_roll_hold = is_local_pilot()
		pilot_changed.emit(get_pilot())


@rpc("any_peer", "call_remote", "unreliable_ordered")
func _rpc_input(data: Array) -> void:
	if multiplayer.is_server():
		server_set_input(multiplayer.get_remote_sender_id(), FlightInput.from_array(data))


func _send(input: FlightInput) -> void:
	if multiplayer.is_server():
		server_set_input(multiplayer.get_unique_id(), input)
	else:
		_rpc_input.rpc_id(1, input.to_array())


func _update_throttle() -> void:
	if throttle_node == null:
		return
	var forward := _server_input.thrust.z if multiplayer.is_server() and get_pilot() != 0 else 0.0
	var angle := deg_to_rad(throttle_degrees) * forward
	throttle_node.transform = Transform3D(
		_throttle_rest.basis * Basis(Vector3.RIGHT, angle), _throttle_rest.origin
	)
