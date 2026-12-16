class_name FlightAutopilot
extends Node
## Dev / profiling: puts the local player at the helm and flies a scripted
## weave into the asteroid field (it first turns the ship to face the
## field, which lies off the arrival bow), so the flight model, the moving exterior
## and the rocks are all in play. Used by scenes/dev/flight_range.tscn, which
## CI profiles (tools/perf/budgets.json → profile_scenes). Press the leave-helm
## key to take over on foot; the autopilot stops when the helm is let go.
##
## Owner: dev only. It sets the helm's server state directly (it runs on the
## server: solo or host) and feeds input through HelmControl.input_override.

## Strafe weave rate, in rad/s of its sine.
const STRAFE_RATE := 0.4
## Pitch weave rate, in rad/s of its sine.
const PITCH_RATE := 0.7
## Yaw weave rate, in rad/s of its sine.
const YAW_RATE := 0.3
## Pitch deflection as a share of the weave.
const PITCH_SHARE := 0.5

## The ship to fly (set by scenes/dev/flight_range.tscn); the autopilot
## uses its helm. The local player takes it: Main spawns that player for
## this peer's id.
@export var ship: Ship
## Main engine share, 0..1.
@export_range(0.0, 1.0, 0.05) var throttle := 0.6
## How hard it weaves (stick deflection), 0..1.
@export_range(0.0, 1.0, 0.05) var weave := 0.5

var _input := FlightInput.new()
var _helm: HelmControl
var _time := 0.0  # seconds flown


func _ready() -> void:
	_start.call_deferred()


func _physics_process(delta: float) -> void:
	_time += delta
	_input.thrust = Vector3(sin(_time * STRAFE_RATE) * weave, 0.0, throttle)
	_input.rotate = Vector3(
		sin(_time * PITCH_RATE) * weave * PITCH_SHARE, cos(_time * YAW_RATE) * weave, 0.0
	)


func _start() -> void:
	if ship == null or ship.helm == null:
		push_error("%s: no ship (or ship without a helm) set; the autopilot stays off" % name)
		set_physics_process(false)
		return
	_aim_at_rocks()
	_helm = ship.helm
	_helm.set_state({"pilot": multiplayer.get_unique_id()})
	_helm.input_override = _input
	_helm.pilot_changed.connect(
		func(_pilot: int) -> void:
			_helm.input_override = null
			set_physics_process(false),
		CONNECT_ONE_SHOT
	)


## Turns the ship to face the middle of its asteroid field, so the weave
## flies through rocks rather than empty space.
func _aim_at_rocks() -> void:
	var rocks := ship.flight.obstacles if ship.flight else null
	if rocks == null or rocks.size() == 0 or ship.flight.body == null:
		return
	var middle := Vector3.ZERO
	for center: Vector3 in rocks.centers:
		middle += center
	middle /= rocks.size()
	var body := ship.flight.body
	var to := middle - body.position
	if to.length() > 1.0:
		body.orientation = Quaternion(Basis.looking_at(to))
		ship.flight.previous_transform = body.get_transform()  # no swing on screen
