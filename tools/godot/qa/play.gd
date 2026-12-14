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
## --time-scale X (default 1), --report PATH, --record PATH.
##
## Pass Godot's own --fixed-fps 60 (before -s) when headless: the engine then
## steps 1/60 s per frame without waiting for the clock, so runs go as fast as
## the CPU allows with the real physics step. --time-scale > 1 also speeds up
## a run, but it lengthens every physics step, which changes what is tested.

const MAIN_SCENE := "res://scenes/main.tscn"

var _args := {
	"scenarios": [],
	"tag": "",
	"monkey": 0.0,
	"seeds": [1],
	"time_scale": 1.0,
	"report": "",
	"record": ""
}


func _initialize() -> void:
	_parse(OS.get_cmdline_user_args())
	_main.call_deferred()


func _parse(argv: PackedStringArray) -> void:
	var i := 0
	while i < argv.size():
		var key := argv[i].trim_prefix("--").replace("-", "_")
		var value := argv[i + 1] if i + 1 < argv.size() else ""
		match key:
			"scenarios":
				_args["scenarios"].append(value)
			"seeds":
				_args["seeds"] = Array(value.split(",")).map(func(s: String) -> int: return int(s))
			"monkey", "time_scale":
				_args[key] = float(value)
			"tag", "report", "record":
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
	var runs: Array = []
	for path in _scenario_files():
		var scenario := QaScenario.load_file(path)
		if scenario.is_empty():
			runs.append(
				{
					"kind": "scenario",
					"name": path,
					"path": path,
					"result": "fail",
					"message": "not a valid scenario file"
				}
			)
			continue
		if _args["tag"] != "" and not (scenario.get("tags", []) as Array).has(_args["tag"]):
			continue
		runs.append(
			await _session(
				func(bot: QaBot) -> Dictionary:
					var report: Dictionary = await QaScenario.new(bot).run(scenario)
					report["kind"] = "scenario"
					return report
			)
		)
	if _args["monkey"] > 0.0:
		for seed_value in _args["seeds"]:
			runs.append(
				await _session(
					func(bot: QaBot) -> Dictionary:
						var monkey := QaMonkey.new(bot, seed_value)
						await monkey.run(_args["monkey"])
						return {
							"kind": "monkey",
							"name": "monkey seed %d" % seed_value,
							"seed": seed_value,
							"seconds": _args["monkey"],
							"result": "pass",
							"actions": monkey.actions,
							"message": ""
						}
				)
			)
	var failed := runs.filter(func(r: Dictionary) -> bool: return r["result"] == "fail").size()
	var report := {
		"godot": Engine.get_version_info()["string"],
		"time_scale": Engine.time_scale,
		"runs": runs,
		"failed": failed
	}
	for run in runs:
		print(
			(
				"QA %s  %s%s"
				% [
					str(run["result"]).to_upper(),
					run["name"],
					"  (%s)" % run["message"] if run["message"] != "" else ""
				]
			)
		)
	print("QA summary: %d runs, %d failed" % [runs.size(), failed])
	if _args["report"] != "":
		DirAccess.make_dir_recursive_absolute(_args["report"].get_base_dir())
		var file := FileAccess.open(_args["report"], FileAccess.WRITE)
		file.store_string(JSON.stringify(report, "  "))
		file.close()
	quit(1 if failed > 0 else 0)


## One run in a fresh main scene: bot + invariant watch + error log.
func _session(body: Callable) -> Dictionary:
	var main: Node = load(MAIN_SCENE).instantiate()
	root.add_child(main)
	var errors := QaErrorLog.new()
	errors.start()
	var watch := QaWatch.new(main)
	var bot := QaBot.new(main)
	main.add_child(watch)
	main.add_child(bot)
	await bot.ticks(5)
	var started := Time.get_ticks_msec()
	var report: Dictionary = await body.call(bot)
	await bot.ticks(2)
	errors.stop()
	report["real_seconds"] = snappedf((Time.get_ticks_msec() - started) / 1000.0, 0.1)
	report["ticks"] = watch.tick
	report["violations"] = watch.violations
	report["errors"] = errors.take_errors()
	report["interactables_used"] = bot.used.keys()
	var end: Vector3 = bot.player.global_position
	report["end_position"] = [
		snappedf(end.x, 0.001), snappedf(end.y, 0.001), snappedf(end.z, 0.001)
	]
	report["rooms_visited"] = bot.player.visited_spaces.map(
		func(s: StringName) -> String: return str(s)
	)
	if (
		report["result"] != "skip"
		and (not watch.violations.is_empty() or not report["errors"].is_empty())
	):
		report["result"] = "fail"
		var first: String = (
			watch.violations[0]["message"]
			if not watch.violations.is_empty()
			else report["errors"][0]
		)
		report["message"] = (report["message"] + "; " if report["message"] != "" else "") + first
	main.queue_free()
	await process_frame
	return report


func _scenario_files() -> Array[String]:
	var out: Array[String] = []
	for path: String in _args["scenarios"]:
		if path.ends_with(".json"):
			out.append(path)
			continue
		var files := Array(DirAccess.get_files_at(path))
		files.sort()
		for file: String in files:
			if file.ends_with(".json"):
				out.append(path.path_join(file))
	return out


## Play normally in a window; every physics tick of input is recorded and
## saved to `path` when the game quits (F10 or closing the window).
func _record(path: String) -> void:
	var main: Node = load(MAIN_SCENE).instantiate()
	root.add_child(main)
	# Start on the same tick a scenario's first step starts (_session waits
	# 5 ticks), so a replay step at the start of a scenario lines up exactly.
	for i in 5:
		await physics_frame
	var recorder := QaReplay.new(main, QaReplay.Mode.RECORD)
	recorder.save_path = path
	main.add_child(recorder)
	print("QA recording to %s: play, then quit with F10 or close the window." % path)
