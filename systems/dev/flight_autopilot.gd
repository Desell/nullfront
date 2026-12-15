class_name FlightAutopilot
extends Node
## Dev / profiling: puts the local player at the helm and flies a scripted
## weave into the asteroid field, so the flight model, the moving exterior
## and the rocks are all in play. Used by scenes/dev/flight_range.tscn, which
## CI profiles (tools/perf/budgets.json → profile_scenes). Press the leave-helm
## key to take over on foot; the autopilot stops when the helm is let go.

## Weave rates (rad/s of the sine) for strafe, pitch and yaw, and the pitch
## share of the weave.
const STRAFE_RATE := 0.4
const PITCH_RATE := 0.7
const YAW_RATE := 0.3
const PITCH_SHARE := 0.5

## The helm to fly from (set by scenes/dev/flight_range.tscn). The local
## player takes it: Main spawns that player for this peer's id.
@export var helm: HelmControl
## Main engine share (0..1) and how hard it weaves.
@export var throttle := 0.6
@export var weave := 0.5

var _input := FlightInput.new()
var _time := 0.0


func _ready() -> void:
	_start.call_deferred()


func _physics_process(delta: float) -> void:
	_time += delta
	_input.thrust = Vector3(sin(_time * STRAFE_RATE) * weave, 0.0, throttle)
	_input.rotate = Vector3(
		sin(_time * PITCH_RATE) * weave * PITCH_SHARE, cos(_time * YAW_RATE) * weave, 0.0
	)


func _start() -> void:
	if helm == null:
		push_error("%s: no helm set; the autopilot stays off" % name)
		set_physics_process(false)
		return
	helm.set_state({"pilot": multiplayer.get_unique_id()})
	helm.input_override = _input
	helm.pilot_changed.connect(
		func(_pilot: int) -> void:
			helm.input_override = null
			set_physics_process(false),
		CONNECT_ONE_SHOT
	)
