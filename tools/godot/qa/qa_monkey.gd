class_name QaMonkey
extends RefCounted
## Seeded random play ("monkey testing", docs/QA.md §4). It mashes the real
## controls: walks, sprints, crouches and jumps in random directions, looks
## around, taps and holds use and alt on whatever is under the crosshair,
## and now and then walks to a random interactable. QaWatch checks the
## invariants every tick; QaErrorLog catches script errors. The same seed
## gives the same run on the same build, so a seed is a repro.
##
## From M2, when the build has a helm, some rounds take the helm and fly with
## random stick input, then leave it.
##
## Whenever a use lands the player in console focus (M2), it mashes the
## screen's navigation and confirm for a moment, then leaves with the leave
## key: a mode that takes the controls always has a bot exit.
##
## Some rounds press pause and keep mashing (on foot and at the helm), then
## resume: QaWatch fails the run if any of that input gets through (#61).

var bot: QaBot
var rng := RandomNumberGenerator.new()
var actions: Dictionary = {}  # action name -> count, for the report


func _init(qa_bot: QaBot, seed_value: int) -> void:
	bot = qa_bot
	rng.seed = seed_value


## Plays for `duration` seconds of game time (whole actions, so a run can
## end a few seconds late).
func run(duration: float) -> void:
	var start_tick := Engine.get_physics_frames()
	var targets := bot.interactables()
	while (Engine.get_physics_frames() - start_tick) < duration * Engine.physics_ticks_per_second:
		if bot.current_console != null:
			await _console_round()
			continue
		var roll := rng.randf()
		var span := rng.randf_range(0.3, 2.0)
		if roll < 0.25 and not targets.is_empty():
			await _visit(targets[rng.randi() % targets.size()])
		elif roll < 0.3 and bot.has_flight():
			await _fly_round()
		elif roll < 0.35:
			await _pause_round(span)
		else:
			_count("mash")
			_random_input()
			if rng.randf() < 0.3:
				_count("use" if rng.randf() < 0.75 else "alt")
				var alt := rng.randf() >= 0.75
				if alt:
					bot.player.interactor.press_alt()
				else:
					bot.player.interactor.press_primary()
				bot.pressed.emit(alt)
				await bot.seconds(span)
				bot.player.interactor.release_all()
				bot.released.emit(alt)
			else:
				await bot.seconds(span)
	bot.input.move = Vector2.ZERO
	bot.input.crouch = false
	bot.input.sprint = false


func _random_input() -> void:
	var input := bot.input
	var angle := rng.randf() * TAU
	input.move = Vector2(cos(angle), sin(angle)) * (1.0 if rng.randf() < 0.8 else rng.randf())
	input.sprint = rng.randf() < 0.3
	input.crouch = rng.randf() < 0.15
	input.jump = rng.randf() < 0.2
	var player := bot.player
	player.set_look(player.rotation.y + rng.randf_range(-PI, PI), rng.randf_range(-1.2, 1.2))


## Walks straight at an interactable (through hatches) and uses it. Walls in
## the way just stop the walk; that is fine, the point is to cover the ship.
func _visit(target: Interactable) -> void:
	_count("visit")
	bot.input.crouch = false
	bot.input.sprint = false
	var p := target.global_position
	await bot.route_to(p, true, 1.3)  # stop within reach of the control
	var hold := rng.randf_range(0.0, 2.5) if rng.randf() < 0.5 else 0.0
	await bot.use(target, Vector3(0, rng.randf_range(-0.2, 0.4), 0), hold, rng.randf() < 0.2)


func _fly_round() -> void:
	_count("fly")
	var helm := bot.helm()
	await bot.route_to(helm.global_position + Vector3(0, 0, 0.6))
	if await bot.take_helm() != "":
		return
	for i in rng.randi_range(1, 4):
		var thrust := Vector3(
			rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)
		)
		var rotate := Vector3(
			rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)
		)
		var pause_now := rng.randf() < 0.3
		if pause_now:
			_count("pause")
			await bot.pause()
		await bot.fly(thrust, rotate, rng.randf_range(0.5, 3.0))
		if pause_now:
			await bot.resume()
	await bot.leave_helm()


## In console focus: random screen navigation and confirms, sometimes a
## pause, then leave. Fails loudly if the bot can't get out.
func _console_round() -> void:
	_count("console")
	var keys: Array[StringName] = [
		&"move_forward", &"move_back", &"move_left", &"move_right", &"interact", &"console_confirm"
	]
	for i in rng.randi_range(0, 4):
		await bot.tap_action(keys[rng.randi() % keys.size()])
		if bot.current_console == null:
			return  # a confirm on Leave left already
	if rng.randf() < 0.3:
		_count("pause")
		await bot.pause()
		await bot.tap_action(&"console_leave")  # ignored while paused
		await bot.resume()
	var why := await bot.leave_console()
	if why != "":
		push_error("QaMonkey: can't leave console focus: %s" % why)


## Pauses, mashes the on-foot controls for a while, resumes.
func _pause_round(span: float) -> void:
	_count("pause")
	await bot.pause()
	for i in rng.randi_range(1, 3):
		var angle := rng.randf() * TAU
		await bot.hold_input(
			Vector2(cos(angle), sin(angle)),
			span / 2.0,
			rng.randf() < 0.5,
			rng.randf() < 0.3,
			rng.randf() < 0.5
		)
	await bot.resume()


func _count(action: String) -> void:
	actions[action] = int(actions.get(action, 0)) + 1
