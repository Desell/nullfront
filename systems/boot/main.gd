class_name Main
extends Node3D
## Boot scene: the ship interior with one local crew member (M1).
##
## Solo play runs as the server (offline multiplayer peer, id 1), so every
## interaction already goes through the server-authoritative path that
## co-op (M7) will use.
##
## Composition root (ADR 0008): wires the modules together. Owns the seed
## of the current star system (server-picked; replicated in M7) and the
## StarSystem every peer generates from it (ADR 0010), until the clock
## (#70) and jump (#76) settle its final owner. Spawns this peer's player
## (players for joining peers come with M7). GDD §3 (1–4 players,
## solo-viable).

const BOOT_MESSAGE := "Nullfront booted"
## One crew member, spawned per peer.
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")
## Head pitch (degrees) the pilot gets when taking the helm: eyes on the screen.
const HELM_PITCH_DEGREES := -2.0

## Rules the star systems are generated from.
@export var system_rules: StarSystemRules = preload("res://data/star_systems/generation_rules.tres")
## Seed of the system the ship starts in. TODO(#76): the jump picks the next
## seed; TODO(M7): the server sends it to joining peers.
@export var system_seed := 1

## This peer's own player.
var local_player: PlayerController
## The star system the ship is in (null if its rules are broken).
var current_system: StarSystem
var _free_camera: FreeCamera

@onready var ship: Ship = $Ship
@onready var exterior: ExteriorView = $Exterior
@onready var hud: Hud = $Hud
@onready var players: Node3D = $Players


func _ready() -> void:
	exterior.flight = ship.flight
	current_system = StarSystemGenerator.generate(system_rules, system_seed)
	if exterior.universe:
		# After show_system: it clears lanes through the asteroids.
		exterior.universe.show_system(current_system)
	ship.flight.obstacles = exterior.universe.get_obstacles() if exterior.universe else null
	var chart: StarMapScreen = null
	if ship.star_map and ship.star_map.screen:
		chart = ship.star_map.screen.content as StarMapScreen
	if chart:
		chart.bind(current_system, ship.flight)
		if exterior.universe:
			chart.destination_selected.connect(exterior.universe.set_destination)
	else:
		push_error("Main: the ship has no star map screen; the chart stays empty")
	var planner: PlannerScreen = null
	if ship.planner and ship.planner.screen:
		planner = ship.planner.screen.content as PlannerScreen
	if planner:
		planner.bind(current_system, ship.flight, chart)
	else:
		push_error("Main: the ship has no planner screen; it stays empty")
	ship.helm.pilot_changed.connect(_on_pilot_changed)
	for node: Node in get_tree().get_nodes_in_group(Console.CONSOLES_GROUP):
		var console := node as Console
		console.user_changed.connect(_on_console_user_changed.bind(console))
	local_player = spawn_player(multiplayer.get_unique_id())
	hud.bind(local_player, exterior, ship.flight, ship.helm)
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	print("%s (Godot %s)" % [BOOT_MESSAGE, Engine.get_version_info()["string"]])


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_reset_ship") and multiplayer.is_server():
		# Dev: undo a breached hull or an empty tank while tuning flight (M2).
		ship.flight.reset()
	elif event.is_action_pressed("debug_free_camera"):
		_toggle_free_camera()
	elif event.is_action_pressed("debug_quit"):
		get_tree().quit()


## Dev: F4 flies a free camera around the ship (outside view), F4 again
## returns to the player's eyes. Touches no ship, player or flight state.
func _toggle_free_camera() -> void:
	if _free_camera == null:
		_free_camera = FreeCamera.new()
		_free_camera.name = "FreeCamera"
		add_child(_free_camera)
		_free_camera.bind(local_player, ship.helm, hud)
	_free_camera.set_active(not _free_camera.active)


## Adds the player of a peer at the ship's spawn point.
func spawn_player(peer_id: int) -> PlayerController:
	var player := PLAYER_SCENE.instantiate() as PlayerController
	player.peer_id = peer_id
	player.name = "Player_%d" % peer_id
	player.transform = ship.spawn_point.global_transform
	if "--spawn=bridge" in OS.get_cmdline_user_args():  # dev: start at the bridge door
		player.transform = Transform3D(Basis.IDENTITY, Vector3(0.0, 0.05, -15.2))
	players.add_child(player)
	return player


## Puts whoever has the helm at it, facing the bow, and gives the others
## their legs back.
func _on_pilot_changed(pilot: int) -> void:
	for node: Node in players.get_children():
		var player := node as PlayerController
		if player == null:
			continue
		var flying := player.peer_id == pilot
		if flying and not player.at_helm:
			player.global_transform = ship.helm.global_transform * ship.helm.pilot_stand
			player.velocity = Vector3.ZERO
			player.set_look(player.rotation.y, deg_to_rad(HELM_PITCH_DEGREES))
		player.set_at_helm(flying)


## Puts a console's user in console focus there, and lets the one who left
## go back on foot.
func _on_console_user_changed(user: int, console: Console) -> void:
	for node: Node in players.get_children():
		var player := node as PlayerController
		if player == null:
			continue
		if player.peer_id == user:
			player.set_console(console)
		elif player.console == console:
			player.set_console(null)
