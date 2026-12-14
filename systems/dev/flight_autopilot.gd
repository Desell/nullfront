extends Node
## Dev / profiling: puts the local player at the helm and flies a scripted
## weave into the asteroid field, so the flight model, the moving exterior
## and the rocks are all in play. Used by scenes/dev/flight_range.tscn, which
## CI profiles (tools/perf/budgets.json → profile_scenes). Press the leave-helm
## key to take over on foot; the autopilot stops when the helm is let go.

@export var main_path := NodePath("..")
## Main engine share (0..1) and how hard it weaves.
@export var throttle := 0.6
@export var weave := 0.5

var _input := FlightInput.new()
var _time := 0.0
var _helm: HelmControl


func _ready() -> void:
	_start.call_deferred()


func _start() -> void:
	var main := get_node(main_path)
	_helm = main.ship.helm
	_helm.set_state({"pilot": main.local_player.peer_id})
	_helm.input_override = _input
	_helm.pilot_changed.connect(
		func(_pilot: int) -> void:
			_helm.input_override = null
			set_physics_process(false),
		CONNECT_ONE_SHOT
	)


func _physics_process(delta: float) -> void:
	_time += delta
	_input.thrust = Vector3(sin(_time * 0.4) * weave, 0.0, throttle)
	_input.rotate = Vector3(sin(_time * 0.7) * weave * 0.5, cos(_time * 0.3) * weave, 0.0)
