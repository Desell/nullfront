extends SceneTree
## Fails (exit code 1) when an exported model, a scene or a texture is over
## its performance budget (tools/perf/budgets.json, docs/PERFORMANCE.md).
##
##   godot --headless --path . -s res://tools/godot/check_budgets.gd
##   godot --headless --path . -s res://tools/godot/check_budgets.gd -- res://scenes/main.tscn
##
## With no paths it checks every model in assets/models/, every scene in
## scenes/ and every image in assets/ and scenes/. Run --import first.

const BudgetChecker := preload("res://tools/godot/perf/budget_checker.gd")
const DEFAULT_ROOTS: PackedStringArray = ["res://assets", "res://scenes"]


func _initialize() -> void:
	var checker := BudgetChecker.new()
	if checker.budgets.is_empty():
		quit(2)
		return
	var paths := PackedStringArray(OS.get_cmdline_user_args())
	if paths.is_empty():
		paths = BudgetChecker.collect(DEFAULT_ROOTS)

	var failures := 0
	var checked := 0
	print("Performance budgets (tools/perf/budgets.json, docs/PERFORMANCE.md)")
	for path in paths:
		if checker.is_exempt(path):
			print("  SKIP  %s (exempt: %s)" % [path, checker.budgets["exempt"][path]])
			continue
		var result := checker.check_path(path)
		if result["metrics"].is_empty() and result["problems"].is_empty():
			continue
		checked += 1
		var ok: bool = result["problems"].is_empty()
		print(
			"  %s  %-6s %s  %s" % ["ok  " if ok else "FAIL", result["kind"], path, _summary(result)]
		)
		for problem: String in result["problems"]:
			print("        %s" % problem)
			push_error("%s over budget: %s" % [path, problem])
		failures += 0 if ok else 1
	print("%d checked, %d over budget" % [checked, failures])
	quit(1 if failures else 0)


## "triangles 1156/6000 (19%), surfaces 4/8, ..." for every budgeted key.
func _summary(result: Dictionary) -> String:
	var parts := PackedStringArray()
	for key: String in result["budget"]:
		if key.begins_with("_") or not result["metrics"].has(key):
			continue
		var used := float(result["metrics"][key])
		var limit := float(result["budget"][key])
		parts.append(
			"%s %d/%d (%d%%)" % [key, used, limit, roundi(100.0 * used / limit) if limit > 0 else 0]
		)
	return ", ".join(parts)
