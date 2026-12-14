class_name QaReplay
extends Node
## Records the local player's input tick by tick, and plays it back through
## the same controller (docs/QA.md §4). A replay is a JSON file:
##
##   {"version": 1, "scene": "res://scenes/main.tscn",
##    "physics_ticks_per_second": 60,
##    "ticks": [[move_x, move_y, flags, yaw, pitch], ...]}
##
## flags: 1 jump, 2 crouch, 4 sprint, 8 use held, 16 alt held. Yaw and pitch
## are the look at the start of the tick, in radians. One row per physics
## tick, so a replay is only valid at the tick rate it was recorded at.
##
## Record by playing (tools/godot/qa/play.gd --record), or from a bot (the recorder
## reads player.input_override when one is set). Replays capture on-foot play;
## flight input (M2) is added when the helm lands.

signal finished

enum Mode { RECORD, PLAY }

const JUMP := 1
const CROUCH := 2
const SPRINT := 4
const USE := 8
const ALT := 16

var mode := Mode.RECORD
var main: Node
var ticks: Array = []
var save_path := ""
var cursor := 0
var _use_was := false
var _alt_was := false
# Bot presses (a bot can press and release inside one tick; a tap is kept
# for one recorded tick so the replay presses too).
var _bot_held := {false: false, true: false}
var _bot_tap := {false: false, true: false}


func _init(main_scene: Node = null, as_mode := Mode.RECORD) -> void:
	name = "QaReplay"
	mode = as_mode
	main = main_scene
	process_physics_priority = -1000  # before the player reads its input


static func load_file(path: String) -> Dictionary:
	var text := FileAccess.get_file_as_string(path)
	var data: Variant = JSON.parse_string(text)
	if not data is Dictionary or not (data as Dictionary).has("ticks"):
		return {}
	return data


func to_dict() -> Dictionary:
	return {
		"version": 1,
		"scene": main.scene_file_path if main else "",
		"physics_ticks_per_second": Engine.physics_ticks_per_second,
		"godot": Engine.get_version_info()["string"],
		"ticks": ticks,
	}


func save(path: String) -> Error:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(to_dict()))
	return OK


## A bot tells the recorder about its presses (QaBot.pressed / released).
func note_press(alt: bool) -> void:
	_bot_held[alt] = true
	_bot_tap[alt] = true


func note_release(alt: bool) -> void:
	_bot_held[alt] = false


## Starts playing `rows` from the first tick; emits `finished` at the end.
func play(rows: Array) -> void:
	mode = Mode.PLAY
	ticks = rows
	cursor = 0
	main.local_player.input_override = PlayerInput.new()


func _physics_process(_delta: float) -> void:
	var player: PlayerController = main.local_player
	if mode == Mode.RECORD:
		ticks.append(_sample(player))
		return
	if cursor >= ticks.size():
		return
	var row: Array = ticks[cursor]
	cursor += 1
	var flags := int(row[2])
	var input := player.input_override
	input.move = Vector2(float(row[0]), float(row[1]))
	input.jump = flags & JUMP != 0
	input.crouch = flags & CROUCH != 0
	input.sprint = flags & SPRINT != 0
	player.set_look(float(row[3]), float(row[4]))
	var use := flags & USE != 0
	var alt := flags & ALT != 0
	if use and not _use_was:
		player.interactor.press_primary()
	if alt and not _alt_was:
		player.interactor.press_alt()
	if (_use_was and not use) or (_alt_was and not alt):
		player.interactor.release_all()  # the interactor has no public single release
		if use and _use_was:
			player.interactor.press_primary()
		if alt and _alt_was:
			player.interactor.press_alt()
	_use_was = use
	_alt_was = alt
	if cursor >= ticks.size():
		player.interactor.release_all()
		input.move = Vector2.ZERO
		finished.emit()


func _sample(player: PlayerController) -> Array:
	var move: Vector2
	var flags := 0
	var source := player.input_override
	if source:
		move = source.move
		flags |= JUMP if source.jump else 0
		flags |= CROUCH if source.crouch else 0
		flags |= SPRINT if source.sprint else 0
	else:
		move = Input.get_vector("move_left", "move_right", "move_back", "move_forward")
		flags |= JUMP if Input.is_action_just_pressed("jump") else 0
		flags |= CROUCH if Input.is_action_pressed("crouch") else 0
		flags |= SPRINT if Input.is_action_pressed("sprint") else 0
	if source:
		flags |= USE if _bot_held[false] or _bot_tap[false] else 0
		flags |= ALT if _bot_held[true] or _bot_tap[true] else 0
		_bot_tap = {false: false, true: false}
	else:
		flags |= USE if Input.is_action_pressed("interact") else 0
		flags |= ALT if Input.is_action_pressed("interact_alt") else 0
	return [
		snappedf(move.x, 0.001),
		snappedf(move.y, 0.001),
		flags,
		snappedf(player.rotation.y, 0.00001),
		snappedf(player.get_pitch(), 0.00001)
	]


func _exit_tree() -> void:
	if mode == Mode.RECORD and save_path != "":
		var err := save(save_path)
		print(
			(
				"QA replay: %d ticks %s %s"
				% [ticks.size(), "saved to" if err == OK else "NOT saved to", save_path]
			)
		)
