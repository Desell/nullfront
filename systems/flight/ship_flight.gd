class_name ShipFlight
extends Node
## Runs the main ship's flight model (FlightBody) on the server, one fixed
## step per physics tick (60 Hz), from the input of whoever has the helm.
##
## Server-authoritative like the interactables (docs/PLAN.md ground rules):
## solo play is the server. Sending the ship's state to clients is M7
## (co-op); the state is small (FlightBody fields) and deterministic.
##
## Owner: the server (`body`, `drive_powered`, steering modifiers). GDD §3
## (flight, Nothing Proximity Steering) and §4 (Jump Fuel), ADR 0009.

signal impact(speed: float, damage: float)
signal hull_breached
signal assist_changed(on: bool)

## After HelmControl (priority 0) has sampled this tick's input.
const PHYSICS_PRIORITY := 10

## The flight model data (data/ship/flight_model.tres).
@export var model: FlightModel
## The bridge helm: who flies, and their input.
@export var helm: HelmControl

## The ship's rigid body and its state.
var body: FlightBody
## Thrusters only fire while this is true. The ship sets it from its drive
## circuit (Ship wires the power grid; flight doesn't depend on ship).
var drive_powered := true
## What the ship can hit (the universe's asteroid field). Set by Main.
var obstacles: ObstacleField
## Transform before the last step, for smooth rendering between ticks.
var previous_transform := Transform3D.IDENTITY
## Time the last step took (µs), for the debug HUD and profiling.
var last_step_usec := 0

var _steering := {}  # source -> multiplier


func _ready() -> void:
	process_physics_priority = PHYSICS_PRIORITY
	reset()


func _physics_process(delta: float) -> void:
	if multiplayer.is_server():
		tick(delta)


## Back to the start: model defaults, at the origin, at rest.
func reset() -> void:
	if model == null:
		push_warning("%s: no FlightModel set, flying with the defaults" % name)
	body = FlightBody.new(model if model else FlightModel.new())
	previous_transform = body.get_transform()


## One fixed step. Public so tests and tools can step it directly.
func tick(delta: float, input: FlightInput = null) -> void:
	if input == null:
		input = helm.take_pilot_input() if helm else FlightInput.new()
	previous_transform = body.get_transform()
	body.thrusters_powered = drive_powered
	body.steering_multiplier = get_steering_multiplier()
	var was_assist := body.assist
	var was_destroyed := body.is_destroyed()
	var start := Time.get_ticks_usec()
	body.step(input, delta, obstacles)
	last_step_usec = Time.get_ticks_usec() - start
	if body.assist != was_assist:
		assist_changed.emit(body.assist)
	if not body.last_impact.is_empty():
		impact.emit(body.last_impact["speed"], body.last_impact["damage"])
	if body.is_destroyed() and not was_destroyed:
		hull_breached.emit()


## The ship's transform for this rendered frame, between the last two ticks.
func get_render_transform() -> Transform3D:
	var fraction := Engine.get_physics_interpolation_fraction()
	return previous_transform.interpolate_with(body.get_transform(), fraction)


# --- Steering hook (GDD §3 Nothing Proximity Steering) -----------------------
# Any system can scale the helm's steering authority; the multipliers of all
# sources multiply. The Nothing (M9) will set its own source as it closes in.


## Sets one source's multiplier (0 = no steering, 1 = full).
func set_steering_modifier(source: StringName, multiplier: float) -> void:
	_steering[source] = clampf(multiplier, 0.0, 1.0)


func clear_steering_modifier(source: StringName) -> void:
	_steering.erase(source)


func get_steering_multiplier() -> float:
	var total := 1.0
	for value: float in _steering.values():
		total *= value
	return total
