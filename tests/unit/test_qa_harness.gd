extends GutTest
## The QA harness itself (tools/godot/qa/, docs/QA.md §4): the bot, scenario steps,
## skips for missing hooks, the invariant watch and input record/replay.
## The scenarios in tests/scenarios/ are run by CI through tools/godot/qa/play.gd.

const MAIN_SCENE := "res://scenes/main.tscn"

var main: Node3D
var bot: QaBot
var watch: QaWatch


func before_each() -> void:
	main = add_child_autofree(load(MAIN_SCENE).instantiate())
	watch = QaWatch.new(main)
	main.add_child(watch)
	bot = QaBot.new(main)
	main.add_child(bot)
	bot.pause_changed.connect(watch.set_paused)
	await wait_physics_frames(5)


func _run(steps: Array, requires: Array = []) -> Dictionary:
	return await QaScenario.new(bot).run({"name": "t", "requires": requires, "steps": steps})


func test_a_passing_scenario_reports_pass() -> void:
	var report := await _run(
		[
			{"do": "walk_to", "x": 0, "z": -8},
			{
				"do": "expect",
				"node": "Ship/PowerGrid",
				"call": "is_powered",
				"args": ["lights_galley"],
				"eq": true
			},
		]
	)
	assert_eq(report["result"], "pass", report["message"])
	assert_eq(report["steps"].size(), 2)
	assert_eq(watch.violations, [] as Array[Dictionary], "a normal walk breaks no invariant")


func test_a_wrong_expectation_fails_and_stops_the_run() -> void:
	var report := await _run(
		[
			{
				"do": "expect",
				"node": "Ship/PowerGrid",
				"call": "is_powered",
				"args": ["lights_galley"],
				"eq": false
			},
			{"do": "walk_to", "x": 0, "z": -8},
		]
	)
	assert_eq(report["result"], "fail")
	assert_string_contains(report["message"], "step 0 (expect)")
	assert_string_contains(report["message"], "expected false")
	assert_eq(report["steps"].size(), 1, "the run stops at the first failed step")


func test_unknown_nodes_and_steps_fail_with_a_reason() -> void:
	var report := await _run([{"do": "use", "node": "Ship/NoSuchThing"}])
	assert_eq(report["result"], "fail")
	assert_string_contains(report["message"], "no interactable at Ship/NoSuchThing")
	report = await _run([{"do": "dance"}])
	assert_string_contains(report["message"], "unknown step 'dance'")


func test_a_scenario_for_a_missing_hook_is_skipped_not_failed() -> void:
	var report := await _run([{"do": "walk_to", "x": 0, "z": -8}], ["no_such_hook"])
	assert_eq(report["result"], "skip")
	assert_string_contains(report["message"], "no_such_hook")


func test_helm_hook_matches_the_build() -> void:
	var has_helm := main.ship.get("helm") != null
	assert_eq(bot.has_flight(), has_helm and ResourceLoader.exists(QaBot.FLIGHT_INPUT_SCRIPT))
	var report := await _run([], ["helm"])
	assert_eq(report["result"], "pass" if bot.has_flight() else "skip")


func test_walking_into_a_wall_fails_with_where_the_bot_got_stuck() -> void:
	var why := await bot.walk_to(-20, -6, 2.0)
	assert_string_contains(why, "did not reach")
	assert_string_contains(why, "stuck at")


func test_route_to_crosses_rooms_through_the_doorways() -> void:
	var why := await bot.route_to(Vector3(3, 0, 5))  # galley -> engineering, off the centre line
	assert_eq(why, "")
	assert_has(bot.player.visited_spaces, &"corridor_mid")
	assert_has(bot.player.visited_spaces, &"engineering")


func test_watch_flags_falling_through_the_floor() -> void:
	bot.player.global_position = Vector3(0, -3, -6)
	await wait_physics_frames(2)
	var kinds := watch.violations.map(func(v: Dictionary) -> String: return v["kind"])
	assert_has(kinds, "fell_through_floor")


func test_watch_flags_leaving_the_ship() -> void:
	bot.player.global_position = Vector3(40, 0.05, 0)
	await wait_physics_frames(
		int((QaWatch.OUT_OF_BOUNDS_GRACE + 0.3) * Engine.physics_ticks_per_second)
	)
	var kinds := watch.violations.map(func(v: Dictionary) -> String: return v["kind"])
	assert_has(kinds, "out_of_bounds")


func test_watch_flags_a_moving_interior() -> void:
	main.ship.position.x += 0.01
	await wait_physics_frames(2)
	var kinds := watch.violations.map(func(v: Dictionary) -> String: return v["kind"])
	assert_has(kinds, "interior_moved")
	main.ship.position.x -= 0.01


func _kinds() -> Array:
	return watch.violations.map(func(v: Dictionary) -> String: return v["kind"])


func _go_to_helm() -> String:
	for at: Vector2 in [
		Vector2(0, -8.0),
		Vector2(0, -14.8),
		Vector2(1.5, -16.0),
		Vector2(1.5, -18.6),
		Vector2(0, -19.8),
		Vector2(0, -21.6)
	]:
		var why := await bot.walk_to(at.x, at.y)
		if why != "":
			return why
	return await bot.take_helm()


func test_pause_stops_walking_jumping_and_crouching() -> void:
	await bot.hold_input(Vector2(0, 1), 0.5)
	assert_eq(await bot.pause(), "")
	await bot.hold_input(Vector2(0.3, 1), 1.5, true, true, true)
	assert_eq(watch.violations, [] as Array[Dictionary], "nothing gets through the pause")
	assert_almost_eq(bot.player.velocity.length(), 0.0, 0.05, "the player came to a stop")
	assert_eq(await bot.resume(), "")
	assert_eq(await bot.walk_to(0, -8), "", "the player walks again after resuming")


func test_watch_flags_on_foot_input_that_gets_through_the_pause() -> void:
	# Deliberately broken build (docs/QA.md §9), like #6 finding 1: the pause
	# key doesn't reach the player.
	assert_eq(await bot.pause(), "")
	bot.player.input_suspended = false
	await bot.hold_input(Vector2.ZERO, 0.2, false, false, true)  # crouching can't jump
	await bot.hold_input(Vector2(0, 1), 0.5, false, true)
	var kinds := _kinds()
	assert_has(kinds, "moved_while_paused")
	assert_has(kinds, "jumped_while_paused")
	assert_has(kinds, "crouched_while_paused")


func test_watch_flags_walking_on_at_full_speed_through_a_broken_pause() -> void:
	# Hold W, press Esc, keep holding: the speed never rises, it just doesn't drop.
	bot.input.move = Vector2(0, 1)
	await wait_physics_frames(60)
	var at_pause := bot.player.global_position
	assert_eq(await bot.pause(), "")
	bot.player.input_suspended = false  # the pause doesn't reach the player
	await wait_physics_frames(30)
	bot.input.move = Vector2.ZERO
	assert_gt(bot.player.global_position.distance_to(at_pause), 1.0, "the broken build walked on")
	assert_has(_kinds(), "moved_while_paused")


func test_watch_flags_standing_up_out_of_a_crouch_while_paused() -> void:
	await bot.hold_input(Vector2.ZERO, 0.5, false, true)  # crouch, then let go of it...
	bot.input.crouch = true
	assert_eq(await bot.pause(), "")
	bot.player.input_suspended = false  # ...on a build whose pause doesn't hold it
	bot.input.crouch = false
	await wait_physics_frames(5)
	assert_has(_kinds(), "crouched_while_paused")


func test_pause_stops_flight_input() -> void:
	if not bot.has_flight():
		pending("this build has no helm")
		return
	assert_eq(await _go_to_helm(), "")
	assert_eq(await bot.pause(), "")
	assert_eq(await bot.fly(Vector3(1, 1, 1), Vector3(1, 1, 1), 1.0), "")
	assert_eq(watch.violations, [] as Array[Dictionary], "no stick input reaches the ship")
	assert_lt(main.exterior.speed, 1.0, "the ship didn't pick up speed")
	assert_eq(await bot.resume(), "")
	assert_eq(await bot.fly(Vector3(0, 0, 1), Vector3.ZERO, 1.0), "")
	assert_gt(main.exterior.speed, 5.0, "and flies again after resuming")


func test_watch_flags_flight_input_that_gets_through_the_pause() -> void:
	# Deliberately broken build, like #11 finding 1: the helm keeps flying.
	if not bot.has_flight():
		pending("this build has no helm")
		return
	assert_eq(await _go_to_helm(), "")
	assert_eq(await bot.pause(), "")
	main.ship.helm.input_suspended = false
	assert_eq(await bot.fly(Vector3(0, 0, 1), Vector3.ZERO, 0.5), "")
	assert_has(_kinds(), "flew_while_paused")


func test_watch_flags_an_assist_toggle_that_gets_through_the_pause() -> void:
	if not bot.has_flight():
		pending("this build has no helm")
		return
	assert_eq(await _go_to_helm(), "")
	assert_eq(await bot.pause(), "")
	var was_assist: bool = main.ship.flight.body.assist
	main.ship.helm.input_suspended = false  # a build that lets the toggle key through
	var toggle := FlightInput.new()
	toggle.toggle_assist = true
	main.ship.helm.input_override = toggle
	await wait_physics_frames(3)
	main.ship.helm.input_override = null
	assert_ne(main.ship.flight.body.assist, was_assist, "the broken build flipped assist")
	assert_has(_kinds(), "flew_while_paused")


func test_pause_steps_refuse_a_double_pause_or_resume() -> void:
	var report := await _run([{"do": "resume"}])
	assert_string_contains(report["message"], "not paused")
	report = await _run([{"do": "pause"}, {"do": "pause"}])
	assert_string_contains(report["message"], "already paused")


func test_error_log_catches_push_error() -> void:
	var log := QaErrorLog.new()
	log.start()
	push_error("qa harness self-test")
	log.stop()
	assert_eq(log.take_errors().size(), 1)
	assert_string_contains(log.take_errors()[0], "qa harness self-test")
	assert_push_error("qa harness self-test")  # expected, so GUT doesn't fail this test


func test_record_then_replay_reaches_the_same_place() -> void:
	var recorder := QaReplay.new(main, QaReplay.Mode.RECORD)
	main.add_child(recorder)
	bot.pressed.connect(recorder.note_press)
	bot.released.connect(recorder.note_release)
	assert_eq(await bot.walk_to(0, -15.2), "", "through the fore hatch (a recorded press opens it)")
	bot.input.move = Vector2.ZERO
	await wait_physics_frames(10)
	var recorded_end := bot.player.global_position
	var rows := recorder.ticks.duplicate()
	recorder.queue_free()
	main.queue_free()
	await wait_physics_frames(2)

	main = add_child_autofree(load(MAIN_SCENE).instantiate())
	await wait_physics_frames(5)  # the recording started 5 ticks after load, like before_each
	var player: PlayerController = main.local_player
	var replay := QaReplay.new(main, QaReplay.Mode.PLAY)
	main.add_child(replay)
	replay.play(rows)
	await wait_until(func() -> bool: return replay.cursor >= rows.size(), 60.0)
	await wait_physics_frames(1)
	assert_almost_eq(
		player.global_position.distance_to(recorded_end),
		0.0,
		0.05,
		"replayed input ends where the recorded run ended"
	)
	assert_has(
		player.visited_spaces, &"bridge", "the replay opened the hatch and reached the bridge"
	)
	var hatch_open := false
	for node: Node in main.ship.find_children("*", "Hatch", true, false):
		hatch_open = hatch_open or (node as Hatch).is_on()
	assert_true(hatch_open, "the recorded tap opened a hatch in the replay too")


func test_replay_file_round_trip() -> void:
	var recorder := QaReplay.new(main, QaReplay.Mode.RECORD)
	main.add_child(recorder)
	await wait_physics_frames(5)
	var path := "user://qa_replay_test.json"
	assert_eq(recorder.save(path), OK)
	var data := QaReplay.load_file(path)
	assert_eq(int(data["version"]), 1)
	assert_eq(int(data["physics_ticks_per_second"]), Engine.physics_ticks_per_second)
	assert_eq((data["ticks"] as Array).size(), recorder.ticks.size())
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))


func test_every_scenario_file_is_valid() -> void:
	var dir := "res://tests/scenarios"
	var count := 0
	for file: String in DirAccess.get_files_at(dir):
		if not file.ends_with(".json"):
			continue
		count += 1
		var scenario := QaScenario.load_file(dir.path_join(file))
		assert_eq(QaScenario.validate(scenario), "", "%s is a valid scenario" % file)
	assert_gt(count, 0, "there are scenarios")


func test_validate_rejects_broken_scenarios() -> void:
	var good := {"name": "x", "milestone": "M1", "steps": [{"do": "wait", "seconds": 1}]}
	assert_eq(QaScenario.validate(good), "")
	var cases := {
		"not a JSON object": {},
		"no 'milestone'": {"name": "x", "steps": good["steps"]},
		"no steps": {"name": "x", "milestone": "M1", "steps": []},
		"unknown hook":
		{"name": "x", "milestone": "M1", "requires": ["warp"], "steps": good["steps"]},
		"unknown step": {"name": "x", "milestone": "M1", "steps": [{"do": "dance"}]},
	}
	for expected: String in cases:
		assert_string_contains(QaScenario.validate(cases[expected]), expected)


func test_bot_uses_and_leaves_a_console() -> void:
	# A mode that takes the controls has a bot exit (CODING_STANDARDS §8).
	assert_true(bot.has_consoles())
	var star_map: Interactable = main.get_node("Ship/Bridge/StarMap")
	bot.player.global_position = star_map.global_transform * Vector3(0, 0.05, 0.85)
	await bot.ticks(2)
	assert_eq(await bot.use_console(star_map), "")
	assert_eq(bot.current_console, star_map)
	assert_eq(await bot.leave_console(), "")
	assert_null(bot.current_console)


func test_bot_reports_a_console_it_cannot_leave() -> void:
	# A screen whose Back never lets go: the bot says so, it doesn't hang.
	var star_map: Console = main.get_node("Ship/Bridge/StarMap")
	var stuck: CrtScreen = load("res://tests/fixtures/console/crt_screen_with_level.gd").new()
	stuck.open_levels = 100
	star_map.screen.content.queue_free()
	star_map.screen.viewport.add_child(stuck)
	star_map.screen.content = stuck
	bot.player.global_position = star_map.global_transform * Vector3(0, 0.05, 0.85)
	await bot.ticks(2)
	star_map._server_receive(Interactable.Action.PRIMARY_START, bot.player.peer_id)
	assert_eq(bot.current_console, star_map)
	assert_eq(await bot.leave_console(3), "still at StarMap")
	star_map.request_leave()
