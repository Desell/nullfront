class_name QaScenario
extends RefCounted
## Runs a scenario file (tests/scenarios/*.json) against a running main
## scene and returns a report (docs/QA.md §4). A scenario is a list of steps
## a bot plays in order; the first failing step stops the run.
##
##   {"name": "m1_tour", "milestone": "M1",
##    "requires": [],            # hooks the build must have, e.g. ["helm"]
##    "steps": [
##      {"do": "walk_to", "x": 0, "z": -8},
##      {"do": "use", "node": "Ship/Engineering/Breaker_lights_galley", "offset": [0, 0.33, 0]},
##      {"do": "expect", "node": "Ship/PowerGrid", "call": "is_powered",
##       "args": ["lights_galley"], "eq": false},
##      {"do": "wait", "seconds": 1.5}, ...]}
##
## Steps: walk_to (x, z, timeout), use (node, offset, hold, alt), look (node
## or point), wait (seconds), expect (node + call/args or prop, then eq / ne /
## gt / lt / approx + tol), expect_all_rooms_visited, take_helm (offset),
## fly (thrust, rotate, seconds), leave_helm, use_console (node, offset),
## leave_console, replay (file; tick-exact only as
## the first step, from spawn), teleport (x, z; setup only, not play),
## pause and resume (press the pause key), hold_input (move [x, y], sprint,
## crouch, jump, seconds: raw on-foot input, no destination). Node
## paths are relative to the main scene. A step may carry "why": a sentence
## shown in the report.
##
## A scenario whose `requires` names a hook the build lacks is skipped, not
## failed, so tests for a milestone can be written before it lands.

const KNOWN_HOOKS := {"helm": "has_flight", "consoles": "has_consoles"}
const STEPS := [
	"walk_to",
	"use",
	"look",
	"wait",
	"expect",
	"expect_all_rooms_visited",
	"take_helm",
	"fly",
	"leave_helm",
	"use_console",
	"leave_console",
	"replay",
	"teleport",
	"pause",
	"resume",
	"hold_input",
]

var bot: QaBot
var main: Node


func _init(qa_bot: QaBot) -> void:
	bot = qa_bot
	main = bot.main


static func load_file(path: String) -> Dictionary:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary:
		return {}
	var scenario: Dictionary = data
	scenario["path"] = path
	return scenario


## "" when a scenario is well-formed, else what is wrong with it: not an
## object, no name or milestone, no steps, an unknown step or hook. Runners
## refuse invalid scenarios (a typo must not turn into a skip or a pass).
static func validate(scenario: Dictionary) -> String:
	if scenario.is_empty():
		return "not a JSON object"
	for key: String in ["name", "milestone"]:
		if str(scenario.get(key, "")) == "":
			return "no '%s'" % key
	for hook: Variant in scenario.get("requires", []):
		if not KNOWN_HOOKS.has(hook):
			return (
				"unknown hook '%s' in requires (known: %s)" % [hook, ", ".join(KNOWN_HOOKS.keys())]
			)
	var steps: Variant = scenario.get("steps", [])
	if not steps is Array or (steps as Array).is_empty():
		return "no steps"
	for step: Variant in steps:
		if not step is Dictionary or not STEPS.has(str((step as Dictionary).get("do", ""))):
			return "unknown step %s" % JSON.stringify(step)
	return ""


## Returns the hooks this build is missing, from the scenario's `requires`.
func missing_hooks(scenario: Dictionary) -> Array[String]:
	var missing: Array[String] = []
	for hook: Variant in scenario.get("requires", []):
		var check: String = KNOWN_HOOKS.get(hook, "")
		if check == "" or not bool(bot.call(check)):
			missing.append(str(hook))
	return missing


func run(scenario: Dictionary) -> Dictionary:
	var report := {
		"name": scenario.get("name", scenario.get("path", "?")),
		"path": scenario.get("path", ""),
		"milestone": scenario.get("milestone", ""),
		"result": "pass",
		"steps": [],
		"message": "",
	}
	var missing := missing_hooks(scenario)
	if not missing.is_empty():
		report["result"] = "skip"
		report["message"] = "build lacks: %s" % ", ".join(missing)
		return report
	var steps: Array = scenario.get("steps", [])
	for i in steps.size():
		var step: Dictionary = steps[i]
		var why: String = await _run_step(step)
		report["steps"].append(
			{
				"index": i,
				"do": step.get("do", "?"),
				"why": step.get("why", ""),
				"ok": why == "",
				"message": why
			}
		)
		if why != "":
			report["result"] = "fail"
			report["message"] = "step %d (%s) failed: %s" % [i, step.get("do", "?"), why]
			break
	bot.input.move = Vector2.ZERO
	return report


# One return per step kind keeps the dispatch flat and readable.
# gdlint: disable=max-returns
func _run_step(step: Dictionary) -> String:
	match str(step.get("do", "")):
		"walk_to":
			return await bot.walk_to(
				float(step["x"]), float(step["z"]), float(step.get("timeout", QaBot.WALK_TIMEOUT))
			)
		"use":
			var target := main.get_node_or_null(str(step["node"])) as Interactable
			if target == null:
				return "no interactable at %s" % step["node"]
			return await bot.use(
				target,
				_vec3(step.get("offset", [0, 0, 0])),
				float(step.get("hold", 0.0)),
				bool(step.get("alt", false))
			)
		"look":
			if step.has("node"):
				var node := main.get_node_or_null(str(step["node"])) as Node3D
				if node == null:
					return "no node at %s" % step["node"]
				bot.look_at_point(node.global_position + _vec3(step.get("offset", [0, 0, 0])))
			else:
				bot.look_at_point(_vec3(step["point"]))
			await bot.ticks(1)
			return ""
		"wait":
			await bot.seconds(float(step["seconds"]))
			return ""
		"expect":
			return _expect(step)
		"expect_all_rooms_visited":
			var missing: Array[String] = []
			for room: ShipSpace in main.ship.get_layout().rooms():
				if not bot.player.visited_spaces.has(room.id):
					missing.append(room.display_name)
			return "" if missing.is_empty() else "never entered: %s" % ", ".join(missing)
		"take_helm":
			return await bot.take_helm(_vec3(step.get("offset", [0, 1.0, 0])))
		"fly":
			return await bot.fly(
				_vec3(step.get("thrust", [0, 0, 0])),
				_vec3(step.get("rotate", [0, 0, 0])),
				float(step.get("seconds", 1.0))
			)
		"leave_helm":
			return await bot.leave_helm()
		"use_console":
			var console := main.get_node_or_null(str(step["node"])) as Interactable
			return await bot.use_console(console, _vec3(step.get("offset", [0, 1.22, 0])))
		"leave_console":
			return await bot.leave_console()
		"replay":
			return await _replay(str(step["file"]))
		"teleport":
			bot.player.global_position = Vector3(
				float(step["x"]), float(step.get("y", 0.05)), float(step["z"])
			)
			bot.player.velocity = Vector3.ZERO
			await bot.ticks(2)
			return ""
		"pause":
			return await bot.pause()
		"resume":
			return await bot.resume()
		"hold_input":
			var move: Array = step.get("move", [0, 0])
			await bot.hold_input(
				Vector2(float(move[0]), float(move[1])),
				float(step.get("seconds", 1.0)),
				bool(step.get("sprint", false)),
				bool(step.get("crouch", false)),
				bool(step.get("jump", false))
			)
			return ""
	return "unknown step '%s'" % step.get("do", "")


# One return per failed comparison, each with its own message.
func _expect(step: Dictionary) -> String:
	var node := main.get_node_or_null(str(step["node"]))
	if node == null:
		return "no node at %s" % step["node"]
	var label: String = str(step["node"])
	var value: Variant
	if step.has("call"):
		var method := str(step["call"])
		if not node.has_method(method):
			return "%s has no method %s()" % [label, method]
		var args: Array = step.get("args", [])
		value = node.callv(
			method,
			args.map(func(a: Variant) -> Variant: return StringName(a) if a is String else a)
		)
		label += (
			".%s(%s)" % [method, ", ".join(args.map(func(a: Variant) -> String: return str(a)))]
		)
	else:
		value = node.get_indexed(NodePath(str(step["prop"])))
		label += ":%s" % step["prop"]
	if step.has("eq") and not _equal(value, step["eq"]):
		return "%s is %s, expected %s" % [label, value, step["eq"]]
	if step.has("ne") and _equal(value, step["ne"]):
		return "%s is %s, expected anything else" % [label, value]
	if step.has("gt") and not float(value) > float(step["gt"]):
		return "%s is %s, expected > %s" % [label, value, step["gt"]]
	if step.has("lt") and not float(value) < float(step["lt"]):
		return "%s is %s, expected < %s" % [label, value, step["lt"]]
	if (
		step.has("approx")
		and absf(float(value) - float(step["approx"])) > float(step.get("tol", 0.01))
	):
		return "%s is %s, expected %s ± %s" % [label, value, step["approx"], step.get("tol", 0.01)]
	return ""


# gdlint: enable=max-returns
func _replay(path: String) -> String:
	var data := QaReplay.load_file(path)
	if data.is_empty():
		return "cannot read replay %s" % path
	if int(data.get("physics_ticks_per_second", 60)) != Engine.physics_ticks_per_second:
		return (
			"replay was recorded at %s ticks/s, the game runs at %d"
			% [data.get("physics_ticks_per_second"), Engine.physics_ticks_per_second]
		)
	var replay := QaReplay.new(main, QaReplay.Mode.PLAY)
	main.add_child(replay)
	replay.play(data["ticks"])
	await replay.finished
	replay.queue_free()
	bot.attach(main)  # back to the bot's own input
	return ""


static func _vec3(a: Variant) -> Vector3:
	if a is Vector3:
		return a
	var arr: Array = a
	return Vector3(float(arr[0]), float(arr[1]), float(arr[2]))


static func _equal(value: Variant, expected: Variant) -> bool:
	if value is bool or expected is bool:
		return bool(value) == bool(expected)
	if (value is float or value is int) and (expected is float or expected is int):
		return is_equal_approx(float(value), float(expected))
	if value is Vector3 and expected is Array:
		return (value as Vector3).is_equal_approx(_vec3(expected))
	return str(value) == str(expected)
