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
## * pause stops movement and flight input (town hall A10, #61): while the
##   tester has the game paused (set_paused, from QaBot.pause_changed), the
##   player slows down (never keeps speed or speeds up), doesn't jump, and
##   doesn't start or stop crouching; the helm passes no stick, thrust or full
##   stop to the ship, and flight assist doesn't flip. Physics keeps running,
##   so slowing down and falling are fine. Look and use are not checked
##   (docs/QA.md §4, limits).

const FLOOR_LIMIT := -1.5
const OUT_OF_BOUNDS_GRACE := 1.0
const EDGE_MARGIN := 0.6
## Ticks after the pause before the checks start. QaBot flushes the pause key
## before it reports the pause, so the game is paused by then; one tick lets
## this tick's movement, sampled before the key, finish.
const PAUSE_SETTLE_TICKS := 1
## Speed (m/s) under which a paused player counts as stopped, and the float
## noise allowed per tick. A paused player slows by at least
## air_accel * crouch_speed / 60 = 0.09 m/s a tick, so a speed that doesn't
## drop by more than this is input getting through.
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
var _last_assist := true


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
		if speed > PAUSE_SPEED_TOLERANCE and speed > last_speed - PAUSE_SPEED_TOLERANCE:
			_flag(
				"moved_while_paused",
				"player kept moving while paused (%.2f -> %.2f m/s)" % [last_speed, speed]
			)
		if player.velocity.y > maxf(_last_velocity.y, 0.0) + PAUSE_SPEED_TOLERANCE:
			_flag("jumped_while_paused", "player jumped while paused")
		if player.is_crouching != _last_crouching:
			_flag(
				"crouched_while_paused",
				(
					"player %s crouching while paused"
					% ("started" if player.is_crouching else "stopped")
				)
			)
		var why := _pilot_input_while_paused()
		if why != "":
			_flag("flew_while_paused", "helm input reached the ship while paused: %s" % why)
	_last_velocity = player.velocity
	_last_crouching = player.is_crouching
	_last_assist = _assist()


## What the helm passed to the ship this tick, if anything ("" when nothing).
## Read only: the helm's last received input is read as a property, never
## through take_pilot_input(), which consumes the assist pulse (a watch must
## not change what it watches). The assist pulse itself shows as a flip of
## the ship's assist, checked here too.
func _pilot_input_while_paused() -> String:
	var helm: Node = main.ship.get("helm")  # by name: builds before M2 have none
	if helm == null or int(helm.call("get_pilot")) == 0:
		return ""
	if _assist() != _last_assist:
		return "flight assist flipped"
	# HelmControl has no public read-only accessor yet (follow-up #98).
	var input := helm.get("_server_input") as RefCounted
	if input == null:
		return "QaWatch can't read the helm's input (HelmControl._server_input renamed?)"
	var thrust: Vector3 = input.get("thrust")
	var rotate: Vector3 = input.get("rotate")
	if thrust != Vector3.ZERO or rotate != Vector3.ZERO or bool(input.get("full_stop")):
		return "thrust %s, rotate %s, full stop %s" % [thrust, rotate, input.get("full_stop")]
	return ""


func _assist() -> bool:
	var flight: Node = main.ship.get("flight")
	if flight == null:
		return true
	var body: Object = flight.get("body")
	return bool(body.get("assist")) if body else true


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
