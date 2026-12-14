class_name Ship
extends Node3D
## The one main ship's interior (GDD §3): four rooms and the corridors that
## join them. It always stays at the world origin; ExteriorView moves the
## universe around it instead.
##
## Wires the ship's controls to what they drive. All of it reacts to
## replicated interactable state, so it behaves the same on every peer.

@export var greybox: ShipGreybox
@export var power_grid: PowerGrid
@export var helm: HelmControl
@export var flight: ShipFlight
@export var drive_screen: Label3D
@export var spawn_point: Marker3D

var _flash_left := 0.0

@onready var _string_lights: Node3D = $Galley/StringLights
@onready var _floodlights: Node3D = $Cargo/Floodlights
@onready var _coolant_gauge: Label3D = $Engineering/CoolantGauge


func _ready() -> void:
	# Derived from the button's replicated press count, so every peer (and a
	# late joiner) agrees: even = on.
	var string_button := $Galley/StringLightsButton as PressInteractable
	string_button.state_changed.connect(
		func(state: Dictionary) -> void: _string_lights.visible = int(state["presses"]) % 2 == 0)
	($Cargo/FloodlightSwitch as HoldInteractable).toggled.connect(
		func(on: bool) -> void: _floodlights.visible = on)
	_floodlights.visible = ($Cargo/FloodlightSwitch as HoldInteractable).is_on()
	($Engineering/CoolantValve as ValveInteractable).opening_changed.connect(
		func(opening: float) -> void: _coolant_gauge.text = "COOLANT %d%%" % roundi(opening * 100.0))
	flight.impact.connect(func(_speed: float, damage: float) -> void:
		if damage > 0.0:
			_flash_screen("IMPACT  -%d HULL" % ceili(damage)))
	flight.hull_breached.connect(func() -> void: _flash_screen("HULL BREACHED\nTHRUST OFFLINE"))


## Updates the helm screen (diegetic, green CRT): speed, fuel, hull, assist.
func update_helm_screen() -> void:
	if _flash_left > 0.0:
		return
	var body := flight.body
	var status := "HELM  FREE" if helm.get_pilot() == 0 else "HELM  CREWED"
	if not power_grid.is_powered(flight.drive_circuit):
		status = "DRIVE  OFFLINE"
	elif body.is_destroyed():
		status = "HULL BREACHED"
	elif body.fuel.is_empty():
		status = "NO PROPELLANT"
	drive_screen.text = "%s\n%5.0f m/s  %s\nFUEL %3d%%  HULL %3d%%" % [
		status, body.velocity.length(), "ASSIST" if body.assist else "MANUAL",
		roundi(body.fuel.fraction() * 100.0), roundi(body.hull / body.model.hull_max * 100.0)]


func _flash_screen(text: String) -> void:
	drive_screen.text = text
	_flash_left = 2.0


func _process(delta: float) -> void:
	_flash_left = maxf(_flash_left - delta, 0.0)
	update_helm_screen()


## Every room / corridor of the layout.
func get_layout() -> ShipLayout:
	return greybox.layout
