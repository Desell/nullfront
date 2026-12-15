class_name Console
extends Interactable
## A ship console with a diegetic screen (star map, Time & Fuel Planner,
## loadout terminal). Use it to enter console focus: the user's camera moves
## to the screen and their input drives it (docs/UX.md §1.4). Leave with the
## leave key or the screen's Leave button.
##
## One user at a time. Crewmates see who is using it on the screen and in
## the prompt (`[in use: Crew 2]`); the server refuses them.
##
## Owner: the server owns `state` (`user`, peer id, 0 = free). The local
## peer moves its own camera and routes its own input (PlayerController);
## the screen only shows state. GDD §3 (Bridge / Helm), Appendix A (UI:
## diegetic screens first), docs/UX.md §1.4.

## Emitted on every peer when the user changes (0 = free).
signal user_changed(peer_id: int)

## Group every console joins, so the composition root can wire them all.
const CONSOLES_GROUP := &"consoles"
## Input action that leaves console focus (F / B, like leaving the helm:
## Esc stays pause, docs/UX.md §2.2).
const LEAVE_ACTION := &"console_leave"
## Input action that confirms on a screen besides Interact (pad A: Godot's
## built-in ui_accept has no pad button, docs/UX.md §2.4).
const CONFIRM_ACTION := &"console_confirm"

## The screen this console drives (shows its user, takes the user's input).
@export var screen: ConsoleScreen
## Seconds the camera takes to move to the screen and back (UX.md §1.4:
## at most 0.3 s).
@export_range(0.0, 0.3, 0.01, "suffix:s") var focus_seconds := 0.25


func _enter_tree() -> void:
	add_to_group(CONSOLES_GROUP)


func _ready() -> void:
	verb = "Use"
	if screen:
		screen.leave_requested.connect(request_leave)
		if screen.content and screen.content.title == "":
			screen.content.set_title(label)
	else:
		push_error("%s: console has no screen" % name)
	super()


## Peer id using the console, 0 when it is free.
func get_user() -> int:
	return int(state.get("user", 0))


## True when this peer's player is using the console.
func is_local_user() -> bool:
	return get_user() != 0 and get_user() == multiplayer.get_unique_id()


## The name crewmates see for a peer: the player's `display_name` when it
## has one (M7 adds names), else "Crew <peer id>".
func user_name(peer_id: int) -> String:
	var player := find_player(peer_id)
	var display: Variant = player.get("display_name") if player else null
	if display is String and display != "":
		return display
	return tr("Crew %d") % peer_id


func get_status_text() -> String:
	return "" if get_user() == 0 else tr("in use: %s") % user_name(get_user())


## Leaves console focus. Always goes through, even out of range, so a user
## is never trapped at a console.
func request_leave() -> void:
	if multiplayer.is_server():
		server_leave(multiplayer.get_unique_id())
	else:
		_rpc_leave.rpc_id(1)


## Server: the peer stops using the console. Refused for anyone else.
func server_leave(peer_id: int) -> void:
	if not multiplayer.is_server():
		push_error("%s: only the server changes who uses a console" % name)
		return
	if get_user() == peer_id:
		set_state({"user": 0})


## Server: frees the console when its user goes away (disconnect, M7).
func server_release_peer(peer_id: int) -> void:
	server_leave(peer_id)


## Server: the console that peer uses, or null.
func console_of(peer_id: int) -> Console:
	if not is_inside_tree():
		return null
	for node: Node in get_tree().get_nodes_in_group(CONSOLES_GROUP):
		var console := node as Console
		if console and console.get_user() == peer_id:
			return console
	return null


func _initial_state() -> Dictionary:
	return {"user": 0}


func _server_handle(action: Action, peer_id: int) -> void:
	if action != Action.PRIMARY_START or get_user() != 0:
		return  # in use: the prompt and the screen say by whom
	if console_of(peer_id) != null:
		return  # one console per player
	set_state({"user": peer_id})


func _apply_state(new_state: Dictionary) -> void:
	var before := get_user()
	var first := state.is_empty()
	super(new_state)
	if get_user() != before or first:
		user_changed.emit(get_user())


func _update_visual() -> void:
	if screen:
		screen.set_user_text("" if get_user() == 0 else user_name(get_user()))


@rpc("any_peer", "call_remote", "reliable")
func _rpc_leave() -> void:
	if multiplayer.is_server():
		server_leave(multiplayer.get_remote_sender_id())
