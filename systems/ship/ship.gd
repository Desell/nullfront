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
@export var drive_lever: DriveLever
@export var drive_screen: Label3D
@export var spawn_point: Marker3D

var drive_speed := 0.0
var _flash_left := 0.0

@onready var _string_lights: Node3D = $Galley/StringLights
@onready var _floodlights: Node3D = $Cargo/Floodlights
@onready var _coolant_gauge: Label3D = $Engineering/CoolantGauge


func _ready() -> void:
	# Derived from the button's replicated press count, so every peer (and a
	# late joiner) agrees: even = on.
	var string_button := $Galley/StringLightsButton as PressInteractable
	string_button.state_changed.connect(
		func(state: Dictionary) -> void: _string_lights.visible = int(state["presses"]) % 2 == 0
	)
	($Cargo/FloodlightSwitch as HoldInteractable).toggled.connect(
		func(on: bool) -> void: _floodlights.visible = on
	)
	_floodlights.visible = ($Cargo/FloodlightSwitch as HoldInteractable).is_on()
	($Engineering/CoolantValve as ValveInteractable).opening_changed.connect(
		func(opening: float) -> void: _coolant_gauge.text = "COOLANT %d%%" % roundi(opening * 100.0)
	)
	drive_lever.refused.connect(func() -> void: _flash_screen("NO DRIVE POWER\nCHECK BREAKER"))


## Updates the helm screen with the ship's speed through the universe.
func set_drive_readout(speed: float) -> void:
	drive_speed = speed
	if _flash_left > 0.0:
		return
	var powered := power_grid.is_powered(drive_lever.circuit_id)
	if not powered:
		drive_screen.text = "DRIVE  OFFLINE\n%5.0f m/s" % speed
	else:
		drive_screen.text = (
			"DRIVE  %s\n%5.0f m/s" % ["ENGAGED" if drive_lever.is_on() else "IDLE", speed]
		)


func _flash_screen(text: String) -> void:
	drive_screen.text = text
	_flash_left = 2.0


func _process(delta: float) -> void:
	_flash_left = maxf(_flash_left - delta, 0.0)


## Every room / corridor of the layout.
func get_layout() -> ShipLayout:
	return greybox.layout
