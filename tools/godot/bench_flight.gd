extends SceneTree
## Measures what the M2 flight model costs per physics tick, against the
## physics budget in docs/PERFORMANCE.md §2 (2.0 ms of the 16.7 ms frame).
##
##   godot --headless --path . -s res://tools/godot/bench_flight.gd
##   godot --headless --path . -s res://tools/godot/bench_flight.gd -- --ticks=20000 --rocks=2000
##
## 1. FlightBody.step alone, inside the real asteroid field (put back in the
##    middle whenever it leaves), in three runs: cruising with assist, weaving,
##    and a worst case at 3 km/s with assist off (long sweeps). Reports
##    mean / p50 / p99 / max µs.
## 2. The real main scene with the pilot at the helm, flying through the field:
##    whole-frame CPU time (headless: no rendering) and the flight step's share.
## Prints the headroom left in the physics budget. CPU time depends on the
## machine: compare runs on the same machine, and note which one in reports.

const PHYSICS_BUDGET_MS := 2.0
const SCRIPT_BUDGET_MS := 3.0
const DT := 1.0 / 60.0

var _ticks := 20000
var _rocks := 0


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--ticks="):
			_ticks = int(arg.get_slice("=", 1))
		elif arg.begins_with("--rocks="):
			_rocks = int(arg.get_slice("=", 1))
	_run.call_deferred()


func _run() -> void:
	var universe: Node3D = load("res://scenes/exterior/universe.tscn").instantiate()
	var field_node: AsteroidField = universe.get_node("Asteroids")
	if _rocks > 0:
		field_node.count = _rocks
	root.add_child(universe)
	var field: ObstacleField = field_node.field
	var model: FlightModel = load("res://data/ship/flight_model.tres")
	print(
		(
			"bench_flight: %d asteroids, %d hull spheres, %d ticks per run (%s)"
			% [field.size(), model.hull_spheres.size(), _ticks, OS.get_processor_name()]
		)
	)

	var worst_p99 := 0.0
	for run: String in ["cruise", "weave", "fast_manual"]:
		var stats := _bench_body(
			run, model, field, field_node.field_center, field_node.field_radius
		)
		worst_p99 = maxf(worst_p99, stats["p99"])
		print(
			(
				"  %-12s mean %6.1f us  p50 %6.1f  p99 %6.1f  max %7.1f   impacts %d  hull %.0f"
				% [
					run,
					stats["mean"],
					stats["p50"],
					stats["p99"],
					stats["max"],
					stats["impacts"],
					stats["hull"]
				]
			)
		)
	print(
		(
			"  flight step p99 = %.3f ms of the %.1f ms physics budget (%.1f%%), headroom %.3f ms"
			% [
				worst_p99 / 1000.0,
				PHYSICS_BUDGET_MS,
				worst_p99 / 10.0 / PHYSICS_BUDGET_MS,
				PHYSICS_BUDGET_MS - worst_p99 / 1000.0
			]
		)
	)
	universe.queue_free()
	await process_frame
	await _bench_scene()
	quit()


## Each run starts in the middle of the field and is put back there whenever
## it flies out, so every tick sweeps through rocks, not empty space.
func _bench_body(
	run: String, model: FlightModel, field: ObstacleField, center: Vector3, radius: float
) -> Dictionary:
	var body := FlightBody.new(model)
	body.position = center
	if run == "fast_manual":
		body.assist = false
		body.velocity = Vector3(0, 0, -3000)
	var times := PackedFloat64Array()
	times.resize(_ticks)
	var impacts := 0
	for i in _ticks:
		var input := FlightInput.new()
		var t := i * DT
		match run:
			"cruise":
				input.thrust = Vector3(0, 0, 0.4)
			"weave":
				input.thrust = Vector3(sin(t * 0.5), 0.0, 0.6)
				input.rotate = Vector3(sin(t * 0.8) * 0.4, cos(t * 0.3) * 0.6, sin(t) * 0.3)
		if body.position.distance_to(center) > radius * 0.8:
			body.position = center
		if body.is_destroyed():
			body.hull = model.hull_max  # keep flying into rocks: collisions are the cost we want
		var start := Time.get_ticks_usec()
		body.step(input, DT, field)
		times[i] = Time.get_ticks_usec() - start
		if not body.last_impact.is_empty():
			impacts += 1
	var sorted := times.duplicate()
	sorted.sort()
	var total := 0.0
	for v in times:
		total += v
	return {
		"mean": total / _ticks,
		"p50": sorted[_ticks / 2],
		"p99": sorted[int(_ticks * 0.99)],
		"max": sorted[-1],
		"impacts": impacts,
		"hull": body.hull,
	}


func _bench_scene() -> void:
	var main: Node3D = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	for i in 10:
		await physics_frame
	var helm: HelmControl = main.ship.helm
	helm.set_state({"pilot": main.local_player.peer_id})
	var input := FlightInput.new()
	helm.input_override = input
	var frame_ms := PackedFloat64Array()
	var flight_us := PackedFloat64Array()
	# Skip the first second (loading spike, physics catching up). Godot's
	# Performance monitors refresh about once a second, so time whole frames
	# instead: headless, a frame's wall time is its CPU work (no GPU, no vsync).
	for i in 60:
		await process_frame
	var last := Time.get_ticks_usec()
	for i in 1200:
		var t := i / 60.0
		input.thrust = Vector3(sin(t * 0.5), 0.0, 0.8)
		input.rotate = Vector3(sin(t * 0.8) * 0.4, cos(t * 0.3) * 0.6, 0.0)
		await process_frame
		var now := Time.get_ticks_usec()
		frame_ms.append((now - last) / 1000.0)
		last = now
		flight_us.append(main.ship.flight.last_step_usec)
	frame_ms.sort()
	flight_us.sort()
	var body: FlightBody = main.ship.flight.body
	print(
		(
			"  main scene, 1200 frames at the helm (%.0f m flown, %.0f m/s, hull %.0f):"
			% [body.position.length(), body.velocity.length(), body.hull]
		)
	)
	print(
		(
			"    whole frame CPU (headless) p50 %.2f ms  p99 %.2f ms   flight step p50 %.0f us  p99 %.0f us"
			% [
				frame_ms[frame_ms.size() / 2],
				frame_ms[int(frame_ms.size() * 0.99)],
				flight_us[flight_us.size() / 2],
				flight_us[int(flight_us.size() * 0.99)]
			]
		)
	)
	main.queue_free()
