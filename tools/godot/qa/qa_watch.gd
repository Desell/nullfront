class_name QaWatch
extends Node
## Invariants checked on every physics tick while a bot, monkey or replay
## plays (docs/QA.md §4). Each broken invariant is recorded once per kind,
## with the tick and the player's position, so a report says where it broke.
##
## * the ship interior never moves (GDD §3, decoupled interior/exterior)
## * the player's position and the exterior ship pose stay finite
## * the player stays inside the ship: in some space of the layout, or within
##   OUT_OF_BOUNDS_GRACE seconds of one (doorways sit between spaces)
## * the player never falls below the deck (FLOOR_LIMIT)
## * pause stops all input (town hall A10, #61): while the tester has the game
##   paused (set_paused, from QaBot.pause_changed), the player doesn't speed
##   up, jump or start crouching, and the helm passes no stick, thrust or full
##   stop to the ship. Physics keeps running, so slowing down and falling are
##   fine; only what input would add is checked.

const FLOOR_LIMIT := -1.5
const OUT_OF_BOUNDS_GRACE := 1.0
const EDGE_MARGIN := 0.6
## Ticks after the pause key before the checks start: the key is an input
## event, handled at the start of the next frame.
const PAUSE_SETTLE_TICKS := 2
## Speed (m/s) a paused player may gain in one tick: float noise from
## move_and_slide, far below one tick of walking (ground_accel * walk_speed / 60).
const PAUSE_SPEED_TOLERANCE := 0.01

var main: Node
var violations: Array[Dictionary] = []
var tick := 0
var _kinds: Dictionary = {}
var _ship_pose := Transform3D.IDENTITY
var _outside_for := 0.0
var _paused := false
var _paused_ticks := 0
var _last_velocity := Vector3.ZERO
var _last_crouching := false


func _init(main_scene: Node = null) -> void:
	name = "QaWatch"
	process_physics_priority = 1000  # after the player has moved this tick
	if main_scene:
		main = main_scene
		_ship_pose = main.ship.global_transform


func _physics_process(delta: float) -> void:
	tick += 1
	var player: PlayerController = main.local_player
	var pos := player.global_position
	if main.ship.global_transform != _ship_pose:
		_flag("interior_moved", "the ship interior moved (it must never move)")
	if not (is_finite(pos.x) and is_finite(pos.y) and is_finite(pos.z)):
		_flag("player_not_finite", "player position is not finite: %s" % pos)
		return
	_check_pause(player)
	var ext_origin: Vector3 = main.exterior.ship_transform.origin
	if not (is_finite(ext_origin.x) and is_finite(ext_origin.y) and is_finite(ext_origin.z)):
		_flag("exterior_not_finite", "exterior ship pose is not finite: %s" % ext_origin)
	if pos.y < FLOOR_LIMIT:
		_flag("fell_through_floor", "player fell below the deck (y = %.2f)" % pos.y)
	if _inside_ship(pos):
		_outside_for = 0.0
	else:
		_outside_for += delta
		if _outside_for > OUT_OF_BOUNDS_GRACE:
			_flag("out_of_bounds", "player is outside every ship space for %.1f s" % _outside_for)


## The tester paused (true) or resumed (false) the game. Connect
## QaBot.pause_changed here.
func set_paused(paused: bool) -> void:
	_paused = paused
	_paused_ticks = 0


func _check_pause(player: PlayerController) -> void:
	if _paused:
		_paused_ticks += 1
	if _paused and _paused_ticks > PAUSE_SETTLE_TICKS:
		var speed := Vector2(player.velocity.x, player.velocity.z).length()
		var last_speed := Vector2(_last_velocity.x, _last_velocity.z).length()
		if speed > last_speed + PAUSE_SPEED_TOLERANCE:
			_flag(
				"moved_while_paused",
				"player sped up while paused (%.2f -> %.2f m/s)" % [last_speed, speed]
			)
		if player.velocity.y > maxf(_last_velocity.y, 0.0) + PAUSE_SPEED_TOLERANCE:
			_flag("jumped_while_paused", "player jumped while paused")
		if player.is_crouching and not _last_crouching:
			_flag("crouched_while_paused", "player started crouching while paused")
		var why := _pilot_input_while_paused()
		if why != "":
			_flag("flew_while_paused", "helm input reached the ship while paused: %s" % why)
	_last_velocity = player.velocity
	_last_crouching = player.is_crouching


## What the helm passes to the ship this tick, if anything ("" when nothing).
## Read after ShipFlight has taken this tick's input (this node runs last),
## so take_pilot_input() has no one-tick pulse left to consume here.
func _pilot_input_while_paused() -> String:
	var helm: Node = main.ship.get("helm")  # by name: builds before M2 have none
	if helm == null or int(helm.call("get_pilot")) == 0:
		return ""
	var input: RefCounted = helm.call("take_pilot_input")
	var thrust: Vector3 = input.get("thrust")
	var rotate: Vector3 = input.get("rotate")
	if thrust != Vector3.ZERO or rotate != Vector3.ZERO or bool(input.get("full_stop")):
		return "thrust %s, rotate %s, full stop %s" % [thrust, rotate, input.get("full_stop")]
	return ""


func _inside_ship(pos: Vector3) -> bool:
	var layout: ShipLayout = main.ship.get_layout()
	if layout == null:
		return true
	for space: ShipSpace in layout.spaces:
		var r := space.rect.grow(EDGE_MARGIN)
		if r.has_point(Vector2(pos.x, pos.z)):
			return true
	return false


func _flag(kind: String, message: String) -> void:
	if _kinds.has(kind):
		_kinds[kind] += 1
		return
	_kinds[kind] = 1
	var pos: Vector3 = main.local_player.global_position
	violations.append(
		{
			"kind": kind,
			"message": message,
			"tick": tick,
			"position": [snappedf(pos.x, 0.01), snappedf(pos.y, 0.01), snappedf(pos.z, 0.01)]
		}
	)


## How many ticks each kind of violation lasted.
func counts() -> Dictionary:
	return _kinds.duplicate()
