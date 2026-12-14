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

const FLOOR_LIMIT := -1.5
const OUT_OF_BOUNDS_GRACE := 1.0
const EDGE_MARGIN := 0.6

var main: Node
var violations: Array[Dictionary] = []
var tick := 0
var _kinds: Dictionary = {}
var _ship_pose := Transform3D.IDENTITY
var _outside_for := 0.0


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
