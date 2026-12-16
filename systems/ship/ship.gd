class_name Ship
extends Node3D
## The one main ship's interior (GDD §3): four rooms and the corridors that
## join them. It always stays at the world origin; ExteriorView moves the
## universe around it instead.
##
## Wires the ship's controls to what they drive. All of it reacts to
## replicated interactable state, so it behaves the same on every peer.
##
## Owner: nobody; it holds no shared state of its own. The interactables
## (server) and ShipFlight (server) own what it shows.

## Seconds an impact or breach message stays on the helm screen.
const FLASH_TIME := 2.0

## Builds the shell from the layout data.
@export var greybox: ShipGreybox
## Works out which circuits have power.
@export var power_grid: PowerGrid
## The circuit that powers the thrusters (Engineering's drive breaker).
@export var drive_circuit: StringName = &"drive"
## The bridge helm (who flies).
@export var helm: HelmControl
## The flight model runner; its drive follows drive_circuit.
@export var flight: ShipFlight
## The diegetic helm screen (green CRT text).
@export var drive_screen: Label3D
## Where new players appear.
@export var spawn_point: Marker3D
## The bridge star map console (Main binds its chart to the star system).
@export var star_map: Console
## The Time & Fuel Planner console (Main binds it to the star map's pick).
@export var planner: Console

var _flash_left := 0.0

@onready var _string_lights: Node3D = $Galley/StringLights
@onready var _floodlights: Node3D = $Cargo/Floodlights
@onready var _coolant_gauge: Label3D = $Engineering/CoolantGauge
@onready var _string_button: PressInteractable = $Galley/StringLightsButton
@onready var _floodlight_switch: HoldInteractable = $Cargo/FloodlightSwitch
@onready var _coolant_valve: ValveInteractable = $Engineering/CoolantValve


func _ready() -> void:
	flight.drive_powered = power_grid.is_powered(drive_circuit)
	power_grid.circuit_changed.connect(
		func(id: StringName, powered: bool) -> void:
			if id == drive_circuit:
				flight.drive_powered = powered
	)
	# Derived from the button's replicated press count, so every peer (and a
	# late joiner) agrees: even = on.
	_string_button.state_changed.connect(
		func(state: Dictionary) -> void: _string_lights.visible = int(state["presses"]) % 2 == 0
	)
	_floodlight_switch.toggled.connect(func(on: bool) -> void: _floodlights.visible = on)
	_floodlights.visible = _floodlight_switch.is_on()
	_coolant_valve.opening_changed.connect(
		func(opening: float) -> void: _coolant_gauge.text = "COOLANT %d%%" % roundi(opening * 100.0)
	)
	flight.impact.connect(
		func(_speed: float, damage: float) -> void:
			if damage > 0.0:
				_flash_screen("IMPACT  -%d HULL" % ceili(damage))
	)
	flight.hull_breached.connect(func() -> void: _flash_screen("HULL BREACHED\nTHRUST OFFLINE"))


func _process(delta: float) -> void:
	_flash_left = maxf(_flash_left - delta, 0.0)
	update_helm_screen()


## Updates the helm screen (diegetic, green CRT): speed, fuel, hull, assist.
func update_helm_screen() -> void:
	if _flash_left > 0.0:
		return
	var body := flight.body
	var status := "HELM  FREE" if helm.get_pilot() == 0 else "HELM  CREWED"
	if not flight.drive_powered:
		status = "DRIVE  OFFLINE"
	elif body.is_destroyed():
		status = "HULL BREACHED"
	elif body.fuel.is_empty():
		status = "NO PROPELLANT"
	drive_screen.text = (
		"%s\n%5.0f m/s  %s\nFUEL %3d%%  HULL %3d%%"
		% [
			status,
			body.velocity.length(),
			"ASSIST" if body.assist else "MANUAL",
			roundi(body.fuel.fraction() * 100.0),
			roundi(body.hull / body.model.hull_max * 100.0)
		]
	)


## Every room / corridor of the layout.
func get_layout() -> ShipLayout:
	return greybox.layout


func _flash_screen(text: String) -> void:
	drive_screen.text = text
	_flash_left = FLASH_TIME
