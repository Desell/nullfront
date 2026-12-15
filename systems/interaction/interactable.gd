@icon("res://icon.svg")
class_name Interactable
extends Node3D
## Base class for everything a player can use: buttons, breakers, levers,
## valves, hatches.
##
## Server-authoritative (docs/PLAN.md ground rules): a player only *requests*
## an action; the server (multiplayer authority 1, or the local game when
## solo) checks it and changes the state, then sends the new state to every
## peer. Visuals and gameplay react to state on every peer through
## state_changed, so co-op (M7) is wiring, not a rewrite.
##
## The ray from the player's camera hits any CollisionObject3D on the
## interact physics layer below this node; the player walks up the tree to
## find the Interactable.
##
## Owner: the server owns `state`; every peer holds a replicated copy.
## Implements the tactile ship controls of GDD §3 and §4 (Ship Mastery).

signal state_changed(state: Dictionary)

enum Action { PRIMARY_START, PRIMARY_END, ALT_START, ALT_END }

## Physics layer 3 ("interact" in project.godot).
const INTERACT_LAYER_BIT := 1 << 2
## Extra metres the server allows beyond interact_range, to absorb lag.
const RANGE_TOLERANCE := 1.0
## Group every player node joins. The one source of truth for the group
## name; PlayerController still has its own copy until the player PR of #85.
const PLAYERS_GROUP := &"players"

## Verb shown in the HUD prompt, e.g. "Flip".
@export var verb := "Use"
## What it is, e.g. "Breaker: Galley lights".
@export var label := ""
## Verb for the alt-use key, shown in the HUD when not empty (e.g. "Close").
@export var alt_verb := ""
## How far from the player's eyes it can be used, in metres. At most
## Interactor.RAY_LENGTH (3 m): the ray doesn't reach further.
@export_range(0.0, 3.0, 0.05, "suffix:m") var interact_range := 2.5
@export var enabled := true

var state: Dictionary = {}


func _ready() -> void:
	set_multiplayer_authority(1)
	state = _initial_state()
	_apply_state(state)


## Text for the HUD, e.g. "Flip  Breaker: Galley lights  [on]".
func get_prompt() -> String:
	var status := get_status_text()
	return "%s  %s%s" % [verb, label, ("  [%s]" % status) if status != "" else ""]


## Short state word for the prompt ("on", "open", "62%"); "" for none.
func get_status_text() -> String:
	return ""


## 0..1 while a hold action is filling, -1 when there is nothing to show.
func get_hold_progress() -> float:
	return -1.0


## Called on the requesting peer. Solo and on the host this runs locally;
## a client sends it to the server.
func request(action: Action) -> void:
	if multiplayer.is_server():
		_server_receive(action, multiplayer.get_unique_id())
	else:
		_rpc_request.rpc_id(1, action)


## Server: is that peer's player close enough to use this?
## Duck-types the player (CODING_STANDARDS §3 exception, per §1): `interaction`
## may not use `player` (ARCHITECTURE §4), so it asks for `get_eye_position()`.
func peer_in_range(peer_id: int) -> bool:
	var player := find_player(peer_id)
	if player == null:
		return false
	var eyes: Vector3 = (
		player.get_eye_position()
		if player.has_method("get_eye_position")
		else player.global_position
	)
	return eyes.distance_to(global_position) <= interact_range + RANGE_TOLERANCE


## The player node of a peer, found through PLAYERS_GROUP by its `peer_id`
## property (duck-typed for the same layering reason as peer_in_range).
func find_player(peer_id: int) -> Node3D:
	if not is_inside_tree():
		return null
	for node: Node in get_tree().get_nodes_in_group(PLAYERS_GROUP):
		if node is Node3D and node.get("peer_id") == peer_id:
			return node as Node3D
	return null


## Server only: change the state and send it to every peer.
func set_state(new_state: Dictionary) -> void:
	if not multiplayer.is_server():
		push_error("%s: only the server changes interactable state" % name)
		return
	_apply_state(new_state)
	if (
		multiplayer.has_multiplayer_peer()
		and not (multiplayer.multiplayer_peer is OfflineMultiplayerPeer)
	):
		_rpc_state.rpc(new_state)


@rpc("any_peer", "call_remote", "reliable")
func _rpc_request(action: int) -> void:
	if multiplayer.is_server():
		_server_receive(action as Action, multiplayer.get_remote_sender_id())


func _server_receive(action: Action, peer_id: int) -> void:
	if not enabled:
		return
	# Releases always go through, so a hold never sticks on.
	var is_release := action == Action.PRIMARY_END or action == Action.ALT_END
	if not is_release and not peer_in_range(peer_id):
		return
	_server_handle(action, peer_id)


@rpc("authority", "call_remote", "reliable")
func _rpc_state(new_state: Dictionary) -> void:
	_apply_state(new_state)


func _apply_state(new_state: Dictionary) -> void:
	state = new_state.duplicate()
	_update_visual()
	state_changed.emit(state)


# --- Overrides ---------------------------------------------------------------


func _initial_state() -> Dictionary:
	return {}


## Server only. React to a validated action.
func _server_handle(_action: Action, _peer_id: int) -> void:
	pass


## Every peer. Move switches, light lamps... from `state`.
func _update_visual() -> void:
	pass
