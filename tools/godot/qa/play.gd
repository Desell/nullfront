extends SceneTree
## QA play harness (docs/QA.md §4): boots the real main scene and lets a
## bot play it, headless or in a window. Writes a JSON report and exits 1 if
## any run failed (a broken invariant or a script error fails a run).
##
##   # every scenario in a folder (or one file), then a 120 s monkey run:
##   godot --headless --fixed-fps 60 --path . -s res://tools/godot/qa/play.gd -- \
##       --scenarios res://tests/scenarios --monkey 120 --seeds 1,2,3 \
##       --report /tmp/qa/report.json
##
##   # record your own play (in a window), then replay it as a scenario step:
##   godot --path . -s res://tools/godot/qa/play.gd -- --record /tmp/my_run.json
##
## Options: --scenarios PATH (file or folder, repeatable), --tag TAG (only
## scenarios listing that tag), --monkey SECONDS, --seeds N,N,..,
## --fail-on-skip (a skipped scenario fails unless it sets "may_skip"),
## --main-scene PATH (default res://scenes/main.tscn; the harness self-tests
## use a fixture), --watchdog SECONDS (real time before exit 3, default 1800),
## --time-scale X (default 1), --report PATH, --record PATH.
##
## Nothing selected is a failure: a --scenarios path with no scenario files,
## a --tag that matches none, or no runs at all exit 1 (docs/QA.md §1).
##
## Pass Godot's own --fixed-fps 60 (before -s) when headless: the engine then
## steps 1/60 s per frame without waiting for the clock, so runs go as fast as
## the CPU allows with the real physics step. --time-scale > 1 also speeds up
## a run, but it lengthens every physics step, which changes what is tested.

var _args := {
	"scenarios": [],
	"tag": "",
	"monkey": 0.0,
	"seeds": [1],
	"time_scale": 1.0,
	"report": "",
	"record": "",
	"main_scene": "res://scenes/main.tscn",
	"fail_on_skip": false,
	"watchdog": 1800.0,
}
var _setup_errors: Array[String] = []
var _watchdog_deadline_msec := -1


func _initialize() -> void:
	_parse(OS.get_cmdline_user_args())
	if _args["record"] == "":
		# A runner bug or a hung game must end the process, not hold CI until
		# the job times out: exit 3 after this many real seconds. Wall clock,
		# not a SceneTree timer: with --fixed-fps a timer counts game time,
		# which runs many times faster than real time headless.
		_watchdog_deadline_msec = Time.get_ticks_msec() + int(_args["watchdog"] * 1000.0)
		process_frame.connect(_check_watchdog)
	_main.call_deferred()


func _check_watchdog() -> void:
	if _watchdog_deadline_msec >= 0 and Time.get_ticks_msec() > _watchdog_deadline_msec:
		_watchdog_deadline_msec = -1
		_on_watchdog()


func _on_watchdog() -> void:
	push_error("play.gd: watchdog: still running after %.0f s, giving up" % _args["watchdog"])
	print("QA FAIL  watchdog (%.0f s)" % _args["watchdog"])
	quit(3)


func _parse(argv: PackedStringArray) -> void:
	var i := 0
	while i < argv.size():
		var key := argv[i].trim_prefix("--").replace("-", "_")
		if key == "fail_on_skip":
			_args[key] = true
			i += 1
			continue
		var value := argv[i + 1] if i + 1 < argv.size() else ""
		match key:
			"scenarios":
				_args["scenarios"].append(value)
			"seeds":
				_args["seeds"] = Array(value.split(",")).map(func(s: String) -> int: return int(s))
			"monkey", "time_scale", "watchdog":
				_args[key] = float(value)
			"tag", "report", "record", "main_scene":
				_args[key] = value
			_:
				push_error("play.gd: unknown option %s" % argv[i])
				quit(2)
				return
		i += 2


func _main() -> void:
	if _args["record"] != "":
		_record(_args["record"])
		return
	Engine.time_scale = _args["time_scale"]
	var runs: Array[Dictionary] = []
	var selected := 0
	for path: String in _scenario_files():
		var scenario := QaScenario.load_file(path)
		var problem := QaScenario.validate(scenario)
		if problem != "":
			runs.append(_invalid_scenario(path, problem))
			continue
		var tags: Array = scenario.get("tags", [])
		if _args["tag"] != "" and not tags.has(_args["tag"]):
			continue
		selected += 1
		var bot := await _session_start()
		var report: Dictionary = await QaScenario.new(bot).run(scenario)
		report["kind"] = "scenario"
		if report["result"] == "skip":
			report["may_skip"] = bool(scenario.get("may_skip", false))
			if _args["fail_on_skip"] and not report["may_skip"]:
				report["result"] = "fail"
				report["message"] = (
					"skipped, but this scenario may not skip (%s): a renamed or missing hook?"
					% report["message"]
				)
		runs.append(await _session_end(bot, report))
	if not (_args["scenarios"] as Array).is_empty() and selected == 0:
		var with_tag: String = " with tag '%s'" % _args["tag"] if _args["tag"] != "" else ""
		_setup_errors.append(
			"no scenario selected from %s%s" % [", ".join(_args["scenarios"]), with_tag]
		)
	if _args["monkey"] > 0.0:
		for seed_value: int in _args["seeds"]:
			var bot := await _session_start()
			var monkey := QaMonkey.new(bot, seed_value)
			await monkey.run(_args["monkey"])
			var report := {
				"kind": "monkey",
				"name": "monkey seed %d" % seed_value,
				"seed": seed_value,
				"seconds": _args["monkey"],
				"result": "pass",
				"actions": monkey.actions,
				"message": "",
			}
			runs.append(await _session_end(bot, report))
	_finish(runs)


func _invalid_scenario(path: String, problem: String) -> Dictionary:
	return {
		"kind": "scenario",
		"name": path,
		"path": path,
		"result": "fail",
		"message": "invalid scenario: %s" % problem,
	}


func _finish(runs: Array[Dictionary]) -> void:
	if runs.is_empty() and _setup_errors.is_empty():
		_setup_errors.append("nothing ran: give --scenarios and/or --monkey")
	for problem in _setup_errors:
		runs.append({"kind": "setup", "name": "setup", "result": "fail", "message": problem})
	var failed := 0
	for run: Dictionary in runs:
		if run["result"] == "fail":
			failed += 1
		var note: String = "  (%s)" % run["message"] if run["message"] != "" else ""
		print("QA %s  %s%s" % [str(run["result"]).to_upper(), run["name"], note])
	print("QA summary: %d runs, %d failed" % [runs.size(), failed])
	var report := {
		"godot": Engine.get_version_info()["string"],
		"time_scale": Engine.time_scale,
		"runs": runs,
		"failed": failed,
	}
	var path: String = _args["report"]
	if path != "":
		DirAccess.make_dir_recursive_absolute(path.get_base_dir())
		var file := FileAccess.open(path, FileAccess.WRITE)
		file.store_string(JSON.stringify(report, "  "))
		file.close()
	quit(1 if failed > 0 else 0)


## Starts one run in a fresh main scene: bot + invariant watch + error log.
## The error log starts before the scene loads, so errors in any _ready()
## (missing nodes, bad paths) fail the run too.
func _session_start() -> QaBot:
	var errors := QaErrorLog.new()
	errors.start()
	var main: Node = load(_args["main_scene"]).instantiate()
	root.add_child(main)
	var watch := QaWatch.new(main)
	var bot := QaBot.new(main)
	main.add_child(watch)
	main.add_child(bot)
	bot.pause_changed.connect(watch.set_paused)
	bot.set_meta(&"qa_errors", errors)
	bot.set_meta(&"qa_watch", watch)
	bot.set_meta(&"qa_started_msec", Time.get_ticks_msec())
	await bot.ticks(5)
	return bot


## Ends the run: adds what the watch and error log saw, frees the scene.
## The log stops only after the scene is gone, so teardown errors count too.
func _session_end(bot: QaBot, report: Dictionary) -> Dictionary:
	await bot.ticks(2)
	var errors: QaErrorLog = bot.get_meta(&"qa_errors")
	var watch: QaWatch = bot.get_meta(&"qa_watch")
	var started: int = bot.get_meta(&"qa_started_msec")
	report["real_seconds"] = snappedf((Time.get_ticks_msec() - started) / 1000.0, 0.1)
	report["ticks"] = watch.tick
	report["violations"] = watch.violations
	report["interactables_used"] = bot.used.keys()
	var end: Vector3 = bot.player.global_position
	report["end_position"] = [
		snappedf(end.x, 0.001), snappedf(end.y, 0.001), snappedf(end.z, 0.001)
	]
	var visited: Array[String] = []
	for space: StringName in bot.player.visited_spaces:
		visited.append(str(space))
	report["rooms_visited"] = visited
	bot.main.queue_free()
	await process_frame
	await process_frame
	errors.stop()
	var error_list := errors.take_errors()
	report["errors"] = error_list
	var violations: Array[Dictionary] = report["violations"]  # the watch is freed by now
	var broken := not violations.is_empty() or not error_list.is_empty()
	if report["result"] != "skip" and broken:
		report["result"] = "fail"
		var first: String = violations[0]["message"] if not violations.is_empty() else error_list[0]
		var before: String = report["message"]
		report["message"] = (before + "; " if before != "" else "") + first
	return report


func _scenario_files() -> Array[String]:
	var out: Array[String] = []
	for path: String in _args["scenarios"]:
		if path.ends_with(".json"):
			if FileAccess.file_exists(path):
				out.append(path)
			else:
				_setup_errors.append("no scenario file at %s" % path)
			continue
		if not DirAccess.dir_exists_absolute(path):
			_setup_errors.append("no scenario folder at %s" % path)
			continue
		var files := Array(DirAccess.get_files_at(path))
		if not files.any(func(f: String) -> bool: return f.ends_with(".json")):
			_setup_errors.append("no .json scenario files in %s" % path)
		files.sort()
		for file: String in files:
			if file.ends_with(".json"):
				out.append(path.path_join(file))
	return out


## Play normally in a window; every physics tick of input is recorded and
## saved to `path` when the game quits (F10 or closing the window).
func _record(path: String) -> void:
	var main: Node = load(_args["main_scene"]).instantiate()
	root.add_child(main)
	# Start on the same tick a scenario's first step starts (_session waits
	# 5 ticks), so a replay step at the start of a scenario lines up exactly.
	for i in 5:
		await physics_frame
	var recorder := QaReplay.new(main, QaReplay.Mode.RECORD)
	recorder.save_path = path
	main.add_child(recorder)
	print("QA recording to %s: play, then quit with F10 or close the window." % path)
