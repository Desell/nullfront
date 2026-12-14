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

signal pilot_changed(peer_id: int)

@export var mouse_sensitivity := 0.006
@export var stick_recenter := 1.5
## Lever on the console that follows forward / back thrust (optional).
@export var throttle_node: Node3D
@export var throttle_degrees := 35.0
## Where the pilot stands while flying, in this node's space.
@export var pilot_stand := Transform3D(Basis.IDENTITY, Vector3(0, 0.05, 1.15))

## Set while a menu has the input (pause): no flight input is sampled.
var input_suspended := false
## Virtual stick from the mouse: x yaw right, y pitch up.
var stick := Vector2.ZERO
## When set, the pilot flies with this instead of the keys (tests and bots).
var input_override: FlightInput = null

var _server_input := FlightInput.new()
var _assist_pulse := false
var _throttle_rest := Transform3D.IDENTITY


func _ready() -> void:
	if label == "":
		label = "Helm"
	if throttle_node:
		_throttle_rest = throttle_node.transform
	super()


func get_pilot() -> int:
	return int(state.get("pilot", 0))


func is_local_pilot() -> bool:
	return get_pilot() != 0 and get_pilot() == multiplayer.get_unique_id()


func get_status_text() -> String:
	return "free" if get_pilot() == 0 else "crewed"


func _initial_state() -> Dictionary:
	return {"pilot": 0}


func _server_handle(action: Action, peer_id: int) -> void:
	if action != Action.PRIMARY_START:
		return
	if get_pilot() == 0:
		set_state({"pilot": peer_id})
	elif get_pilot() == peer_id:
		server_release()


## Server only: nobody at the helm (also when the pilot disconnects, M7).
func server_release() -> void:
	_server_input = FlightInput.new()
	set_state({"pilot": 0})


func _apply_state(new_state: Dictionary) -> void:
	var before := get_pilot()
	var first := state.is_empty()
	super(new_state)
	if get_pilot() != before or first:
		stick = Vector2.ZERO
		verb = "Take" if get_pilot() == 0 else "Leave"
		pilot_changed.emit(get_pilot())


## Server: this tick's input from the pilot (empty when nobody flies).
## One-tick pulses (assist toggle) are consumed by the read.
func take_pilot_input() -> FlightInput:
	if get_pilot() == 0:
		return FlightInput.new()
	var input := _server_input.duplicate()
	input.toggle_assist = _assist_pulse
	_assist_pulse = false
	return input


## Server: what the pilot asks for. Pulses add up until the server reads them.
func server_set_input(peer_id: int, input: FlightInput) -> void:
	if peer_id != get_pilot():
		return
	if input.toggle_assist:
		_assist_pulse = not _assist_pulse
	input.toggle_assist = false
	_server_input = input


@rpc("any_peer", "call_remote", "unreliable_ordered")
func _rpc_input(data: Array) -> void:
	if multiplayer.is_server():
		server_set_input(multiplayer.get_remote_sender_id(), FlightInput.from_array(data))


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
		_send(_pending_toggle())
		get_viewport().set_input_as_handled()


func _pending_toggle() -> FlightInput:
	var input := sample_input()
	input.toggle_assist = true
	return input


func _physics_process(delta: float) -> void:
	if is_local_pilot() and not input_suspended:
		stick = stick.move_toward(Vector2.ZERO, stick_recenter * delta)
		_send(sample_input())
	_update_throttle()


func _send(input: FlightInput) -> void:
	if multiplayer.is_server():
		server_set_input(multiplayer.get_unique_id(), input)
	else:
		_rpc_input.rpc_id(1, input.to_array())


## Reads the flight actions and the mouse stick into one tick of input.
func sample_input() -> FlightInput:
	if input_override:
		var forced := input_override.duplicate()
		input_override.toggle_assist = false  # a pulse is one tick
		return forced
	var input := FlightInput.new()
	input.thrust = Vector3(
		Input.get_axis("flight_strafe_left", "flight_strafe_right"),
		Input.get_axis("flight_down", "flight_up"),
		Input.get_axis("flight_back", "flight_forward"))
	input.rotate = Vector3(
		clampf(Input.get_axis("flight_pitch_down", "flight_pitch_up") + stick.y, -1.0, 1.0),
		clampf(Input.get_axis("flight_yaw_left", "flight_yaw_right") + stick.x, -1.0, 1.0),
		Input.get_axis("flight_roll_left", "flight_roll_right"))
	input.full_stop = Input.is_action_pressed("flight_full_stop")
	return input


func _update_throttle() -> void:
	if throttle_node == null:
		return
	var forward := _server_input.thrust.z if multiplayer.is_server() and get_pilot() != 0 else 0.0
	var angle := deg_to_rad(throttle_degrees) * forward
	throttle_node.transform = Transform3D(_throttle_rest.basis * Basis(Vector3.RIGHT, angle), _throttle_rest.origin)
