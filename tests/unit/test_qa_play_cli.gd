extends GutTest
## The QA runner's exit code is the CI gate (docs/QA.md §4), so it must fail
## when it should: a boot error, nothing selected, a skip that isn't
## allowed. Each case runs tools/godot/qa/play.gd as its own Godot process,
## the way CI does.

const PLAY := "res://tools/godot/qa/play.gd"
const BOOT_ERROR_MAIN := "res://tests/fixtures/qa/boot_error_main.tscn"


## Runs play.gd with these options; returns {"code": int, "output": String}.
func _play(options: Array[String]) -> Dictionary:
	var args: Array[String] = [
		"--headless",
		"--fixed-fps",
		"60",
		"--path",
		ProjectSettings.globalize_path("res://"),
		"-s",
		PLAY,
		"--",
		"--watchdog",
		"90"
	]
	args.append_array(options)
	var output: Array = []
	var code := OS.execute(OS.get_executable_path(), args, output, true)
	return {"code": code, "output": "\n".join(output)}


func _scenario_file(scenario: Dictionary) -> String:
	var dir := "user://qa_cli_test"
	DirAccess.make_dir_recursive_absolute(dir)
	var path := dir.path_join("%s.json" % scenario["name"])
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(scenario))
	file.close()
	return ProjectSettings.globalize_path(path)


func test_a_clean_monkey_run_passes() -> void:
	var run := _play(["--monkey", "2", "--seeds", "1"])
	assert_eq(run["code"], 0, run["output"])
	assert_string_contains(run["output"], "QA summary: 1 runs, 0 failed")


func test_the_watchdog_counts_real_seconds_not_game_seconds() -> void:
	# With --fixed-fps, 60 game seconds run in a few real ones: a 20 s
	# watchdog must not fire (it did when it counted game time).
	var run := _play(["--monkey", "60", "--seeds", "1", "--watchdog", "20"])
	assert_eq(run["code"], 0, run["output"])
	assert_false(run["output"].contains("watchdog"), "the watchdog stayed quiet")


func test_the_watchdog_ends_a_run_that_takes_too_long() -> void:
	var slow := _scenario_file(
		{"name": "slow", "milestone": "M1", "steps": [{"do": "wait", "seconds": 3600}]}
	)
	var started := Time.get_ticks_msec()
	var run := _play(["--scenarios", slow, "--watchdog", "2"])
	assert_eq(run["code"], 3, run["output"])
	assert_string_contains(run["output"], "QA FAIL  watchdog (2 s)")
	assert_lt(Time.get_ticks_msec() - started, 30000, "it gave up after about 2 real seconds")


func test_an_error_while_the_game_boots_fails_the_run() -> void:
	var run := _play(["--main-scene", BOOT_ERROR_MAIN, "--monkey", "1", "--seeds", "1"])
	assert_eq(run["code"], 1, "a boot error exits 1")
	assert_string_contains(run["output"], "QA FAIL  monkey seed 1")
	assert_string_contains(run["output"], "deliberate boot error")


func test_a_scenarios_folder_that_does_not_exist_fails() -> void:
	var run := _play(["--scenarios", "res://tests/no_such_folder"])
	assert_eq(run["code"], 1)
	assert_string_contains(run["output"], "no scenario folder at res://tests/no_such_folder")


func test_a_tag_that_selects_nothing_fails() -> void:
	var run := _play(["--scenarios", "res://tests/scenarios", "--tag", "no_such_tag"])
	assert_eq(run["code"], 1)
	assert_string_contains(run["output"], "no scenario selected")


func test_nothing_to_run_fails() -> void:
	var run := _play([])
	assert_eq(run["code"], 1)
	assert_string_contains(run["output"], "nothing ran")


func test_a_skip_fails_with_fail_on_skip_unless_the_scenario_may_skip() -> void:
	var steps := [{"do": "wait", "seconds": 0.1}]
	# "helm" is a known hook; on a build without it, both scenarios skip.
	var strict := _scenario_file(
		{"name": "strict", "milestone": "M2", "requires": ["helm"], "steps": steps}
	)
	var lenient := _scenario_file(
		{
			"name": "lenient",
			"milestone": "M2",
			"requires": ["helm"],
			"may_skip": true,
			"steps": steps
		}
	)
	var has_helm := ResourceLoader.exists(QaBot.FLIGHT_INPUT_SCRIPT)
	var run := _play(["--scenarios", strict, "--scenarios", lenient, "--fail-on-skip"])
	if has_helm:
		assert_eq(run["code"], 0, "with a helm nothing skips:\n" + run["output"])
		return
	assert_eq(run["code"], 1, run["output"])
	assert_string_contains(run["output"], "QA FAIL  strict")
	assert_string_contains(run["output"], "may not skip")
	assert_string_contains(run["output"], "QA SKIP  lenient")
	run = _play(["--scenarios", strict])
	assert_eq(run["code"], 0, "without --fail-on-skip a skip is reported, not failed")


func test_an_invalid_scenario_fails_instead_of_skipping() -> void:
	var bad := _scenario_file(
		{"name": "typo", "milestone": "M2", "requires": ["hlem"], "steps": [{"do": "wait"}]}
	)
	var run := _play(["--scenarios", bad])
	assert_eq(run["code"], 1)
	assert_string_contains(run["output"], "unknown hook 'hlem'")
