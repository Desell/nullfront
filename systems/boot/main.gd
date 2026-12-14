extends Node3D
## Boot scene: the ship interior with one local crew member (M1).
##
## Solo play runs as the server (offline multiplayer peer, id 1), so every
## interaction already goes through the server-authoritative path that
## co-op (M7) will use.

const BOOT_MESSAGE := "Nullfront booted"
const PLAYER_SCENE := preload("res://scenes/player/player.tscn")

var local_player: PlayerController

@onready var ship: Ship = $Ship
@onready var exterior: ExteriorView = $Exterior
@onready var hud: Hud = $Hud
@onready var players: Node3D = $Players


func _ready() -> void:
	ship.drive_lever.toggled.connect(exterior.set_cruise)
	exterior.set_cruise(ship.drive_lever.is_on())
	local_player = spawn_player(multiplayer.get_unique_id())
	hud.bind(local_player, exterior)
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	print("%s (Godot %s)" % [BOOT_MESSAGE, Engine.get_version_info()["string"]])


func spawn_player(peer_id: int) -> PlayerController:
	var player := PLAYER_SCENE.instantiate() as PlayerController
	player.peer_id = peer_id
	player.name = "Player_%d" % peer_id
	player.transform = ship.spawn_point.global_transform
	players.add_child(player)
	return player


func _process(_delta: float) -> void:
	ship.set_drive_readout(exterior.speed)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("debug_quit"):
		get_tree().quit()
