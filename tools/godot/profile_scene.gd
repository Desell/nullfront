extends SceneTree
## Profiles a scene: runs it for a number of frames, records frame time and
## the key engine counters, writes a JSON report and compares the peaks with
## the "frame" budgets in tools/perf/budgets.json (docs/PERFORMANCE.md).
##
##   godot --path . -s res://tools/godot/profile_scene.gd -- --scene=res://scenes/main.tscn
##
## Options (after --):
##   --scene=<res://...tscn>   scene to profile (default: the project's main scene)
##   --frames=<n>              frames to measure (default 600)
##   --warmup=<n>              frames to skip first, while shaders compile (default 120)
##   --out=<path>              report path (default user://perf/<scene>.json)
##   --no-sweep                keep the camera still (default: turn the current camera in
##                             place, 360° over the run, so every view direction from that
##                             spot is sampled). Use it for scenes whose camera is driven by
##                             a script or a path: those set their own views.
##
## "process" time is Godot's main-loop process time (scripts plus waiting on
## the renderer), not script time alone.
##   --gate-frame-time         also fail on frame time and memory; only meaningful
##                             on the min-spec PC (docs/PERFORMANCE.md)
##   --no-gate                 report only, never fail
##
## Exit code 1 when a gated budget is exceeded. Render counters (draw calls,
## primitives, objects) depend only on what is in view, not on the machine,
## so they are gated by default. With --headless there is no renderer: those
## counters read 0 and are not gated (CI uses a software Vulkan renderer).
## Needs vsync off to measure real frame time; this script turns it off.

const BudgetChecker := preload("res://tools/godot/perf/budget_checker.gd")
const MB := 1024.0 * 1024.0
const RENDER_KEYS := ["draw_calls", "primitives", "objects"]
const MACHINE_KEYS := ["frame_ms_p95", "frame_ms_p99", "video_mem_mb", "static_mem_mb"]
## Aims, never gated: reported as a note when missed.
const TARGET_KEYS := ["target_frame_ms_p95"]

var _opts := {
	"scene": "",
	"frames": 600,
	"warmup": 120,
	"out": "",
	"sweep": true,
	"gate_frame_time": false,
	"gate": true,
}
var _frame := 0
var _last_usec := 0
var _camera: Camera3D
var _camera_basis := Basis.IDENTITY
var _frame_ms: PackedFloat64Array = []
var _cpu_render_ms: PackedFloat64Array = []
var _gpu_render_ms: PackedFloat64Array = []
var _process_ms: PackedFloat64Array = []
var _physics_ms: PackedFloat64Array = []
var _peaks := {}
var _net_sent := 0
var _net_received := 0
var _headless := false


func _initialize() -> void:
	_parse_args(OS.get_cmdline_user_args())
	if _opts["scene"] == "":
		_opts["scene"] = ProjectSettings.get_setting("application/run/main_scene")
	var packed := load(_opts["scene"]) as PackedScene
	if packed == null:
		push_error("profile_scene: cannot load %s" % _opts["scene"])
		quit(2)
		return
	_headless = DisplayServer.get_name() == "headless"
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var scene := packed.instantiate()
	root.add_child(scene)
	current_scene = scene
	for key: String in [
		"draw_calls",
		"primitives",
		"objects",
		"video_mem_mb",
		"static_mem_mb",
		"physics_active_objects",
		"nodes"
	]:
		_peaks[key] = 0.0
	print(
		(
			"profile_scene: %s, %d warm-up + %d measured frames on %s (%s)"
			% [
				_opts["scene"],
				_opts["warmup"],
				_opts["frames"],
				RenderingServer.get_video_adapter_name(),
				"headless" if _headless else _renderer_name(),
			]
		)
	)


func _process(_delta: float) -> bool:
	var now := Time.get_ticks_usec()
	_frame += 1
	if _frame == _opts["warmup"]:
		_camera = root.get_viewport().get_camera_3d()
		if _camera:
			_camera_basis = _camera.basis
		elif _opts["sweep"]:
			push_warning(
				"profile_scene: no current Camera3D, nothing to sweep; profiling a still view"
			)
	if _frame > _opts["warmup"] and _last_usec > 0:
		_sample((now - _last_usec) / 1000.0)
		var measured: int = _frame - _opts["warmup"]
		if _opts["sweep"] and _camera:
			_camera.basis = (
				Basis(Vector3.UP, TAU * measured / float(_opts["frames"])) * _camera_basis
			)
		if measured >= _opts["frames"]:
			_finish()
			return true
	_last_usec = now
	return false


func _sample(frame_ms: float) -> void:
	_frame_ms.append(frame_ms)
	var vp := root.get_viewport_rid()
	_cpu_render_ms.append(RenderingServer.viewport_get_measured_render_time_cpu(vp))
	_gpu_render_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
	_process_ms.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
	_physics_ms.append(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
	_peak(
		"draw_calls",
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	)
	_peak(
		"primitives",
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	)
	_peak(
		"objects",
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)
	)
	_peak(
		"video_mem_mb",
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / MB
	)
	_peak("static_mem_mb", Performance.get_monitor(Performance.MEMORY_STATIC) / MB)
	_peak("physics_active_objects", Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS))
	_peak("nodes", Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
	# Co-op traffic (M7+): bytes this peer sent and received this frame.
	var peer := root.multiplayer.multiplayer_peer
	if peer is ENetMultiplayerPeer and peer.host:
		_net_sent += peer.host.pop_statistic(ENetConnection.HOST_TOTAL_SENT_DATA)
		_net_received += peer.host.pop_statistic(ENetConnection.HOST_TOTAL_RECEIVED_DATA)


func _peak(key: String, value: float) -> void:
	_peaks[key] = maxf(_peaks[key], value)


func _finish() -> void:
	var seconds := _sum(_frame_ms) / 1000.0
	var report := {
		"scene": _opts["scene"],
		"date": Time.get_datetime_string_from_system(true),
		"godot": Engine.get_version_info()["string"],
		"renderer": "headless" if _headless else _renderer_name(),
		"adapter": RenderingServer.get_video_adapter_name(),
		"cpu": OS.get_processor_name(),
		"resolution": root.get_visible_rect().size,
		"frames": _frame_ms.size(),
		"sweep": _opts["sweep"],
		"frame_ms": _stats(_frame_ms),
		"render_cpu_ms": _stats(_cpu_render_ms),
		"render_gpu_ms": _stats(_gpu_render_ms),
		"process_ms": _stats(_process_ms),
		"physics_ms": _stats(_physics_ms),
		"peaks": _peaks,
		"network_kbps":
		{
			"sent": 8.0 * _net_sent / 1000.0 / seconds if seconds > 0 else 0.0,
			"received": 8.0 * _net_received / 1000.0 / seconds if seconds > 0 else 0.0,
		},
	}
	var measured := _peaks.duplicate()
	measured["frame_ms_p95"] = report["frame_ms"]["p95"]
	measured["frame_ms_p99"] = report["frame_ms"]["p99"]
	measured["target_frame_ms_p95"] = report["frame_ms"]["p95"]
	var budget: Dictionary = BudgetChecker.load_budgets().get("frame", {})
	var gated := gated_budgets(budget, _headless, _opts["gate_frame_time"])
	report["budget"] = budget
	report["gated"] = gated.keys()
	report["problems"] = BudgetChecker.over_budget(measured, gated)
	report["over_budget_not_gated"] = BudgetChecker.over_budget(measured, budget)

	var out: String = (
		_opts["out"]
		if _opts["out"]
		else "user://perf/%s.json" % _opts["scene"].get_file().get_basename()
	)
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	var file := FileAccess.open(out, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(report, "  "))
		file.close()
	_print_summary(report, out)
	var failed: bool = _opts["gate"] and not report["problems"].is_empty()
	for problem: String in report["problems"]:
		push_error("profile_scene: over budget: %s" % problem)
	quit(1 if failed else 0)


## The frame budgets a run fails on. Render counters need a renderer;
## frame time and memory only with --gate-frame-time; aims never.
static func gated_budgets(budget: Dictionary, headless: bool, gate_frame_time: bool) -> Dictionary:
	var gated := {}
	for key: String in budget:
		if key.begins_with("_") or key in TARGET_KEYS:
			continue
		if key in RENDER_KEYS and headless:
			continue
		if key in MACHINE_KEYS and not gate_frame_time:
			continue
		gated[key] = budget[key]
	return gated


func _print_summary(r: Dictionary, out: String) -> void:
	var f: Dictionary = r["frame_ms"]
	print(
		(
			"frame ms   avg %.2f  p50 %.2f  p95 %.2f  p99 %.2f  max %.2f  (%.0f fps avg)"
			% [
				f["avg"],
				f["p50"],
				f["p95"],
				f["p99"],
				f["max"],
				1000.0 / f["avg"] if f["avg"] > 0 else 0.0
			]
		)
	)
	print(
		(
			"render ms  cpu p95 %.2f  gpu p95 %.2f   process p95 %.2f  physics p95 %.2f"
			% [
				r["render_cpu_ms"]["p95"],
				r["render_gpu_ms"]["p95"],
				r["process_ms"]["p95"],
				r["physics_ms"]["p95"]
			]
		)
	)
	var p: Dictionary = r["peaks"]
	print(
		(
			(
				"peaks      draw calls %d  primitives %d  objects %d  vram %.0f MB"
				+ "  static mem %.0f MB  physics active %d  nodes %d"
			)
			% [
				p["draw_calls"],
				p["primitives"],
				p["objects"],
				p["video_mem_mb"],
				p["static_mem_mb"],
				p["physics_active_objects"],
				p["nodes"]
			]
		)
	)
	print(
		(
			"network    sent %.1f kbps  received %.1f kbps"
			% [r["network_kbps"]["sent"], r["network_kbps"]["received"]]
		)
	)
	print("gated      %s" % ", ".join(r["gated"]))
	for problem: String in r["over_budget_not_gated"]:
		if not problem in r["problems"]:
			var aim: bool = problem.begins_with("target_")
			print(
				(
					"note       %s (%s)"
					% [problem, "aim, never gated" if aim else "not gated on this machine"]
				)
			)
	print(
		(
			"%s; report: %s"
			% [
				"OVER BUDGET: " + "; ".join(r["problems"]) if r["problems"] else "within budget",
				ProjectSettings.globalize_path(out)
			]
		)
	)


func _parse_args(args: PackedStringArray) -> void:
	for arg in args:
		var key := arg.trim_prefix("--").get_slice("=", 0)
		var value := arg.get_slice("=", 1) if "=" in arg else ""
		match key:
			"scene", "out":
				_opts[key] = value
			"frames", "warmup":
				_opts[key] = maxi(1, value.to_int())
			"no-sweep":
				_opts["sweep"] = false
			"gate-frame-time":
				_opts["gate_frame_time"] = true
			"no-gate":
				_opts["gate"] = false
			_:
				push_warning("profile_scene: unknown option %s" % arg)


func _renderer_name() -> String:
	return (
		"%s (%s)"
		% [
			ProjectSettings.get_setting("rendering/renderer/rendering_method"),
			RenderingServer.get_current_rendering_driver_name()
		]
	)


static func _sum(values: PackedFloat64Array) -> float:
	var total := 0.0
	for v in values:
		total += v
	return total


static func _stats(values: PackedFloat64Array) -> Dictionary:
	if values.is_empty():
		return {"avg": 0.0, "p50": 0.0, "p95": 0.0, "p99": 0.0, "max": 0.0}
	var sorted := values.duplicate()
	sorted.sort()
	var pick := func(q: float) -> float:
		return sorted[mini(sorted.size() - 1, int(ceil(q * sorted.size())) - 1)]
	return {
		"avg": _sum(values) / values.size(),
		"p50": pick.call(0.50),
		"p95": pick.call(0.95),
		"p99": pick.call(0.99),
		"max": sorted[sorted.size() - 1],
	}
