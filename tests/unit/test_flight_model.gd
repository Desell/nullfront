extends GutTest
## M2 flight model (FlightBody): determinism, Newtonian motion, limits,
## flight assist, fuel, steering hook and asteroid collisions. Runs the pure
## integrator headless at the game's fixed 60 Hz step.

const DT := 1.0 / 60.0
const MODEL_PATH := "res://data/ship/flight_model.tres"

var model: FlightModel


func before_each() -> void:
	model = (load(MODEL_PATH) as FlightModel).duplicate()


func _in(thrust := Vector3.ZERO, rotate := Vector3.ZERO) -> FlightInput:
	var input := FlightInput.new()
	input.thrust = thrust
	input.rotate = rotate
	return input


func _run(body: FlightBody, input: FlightInput, ticks: int, field: ObstacleField = null) -> void:
	for i in ticks:
		body.step(input, DT, field)


## A scripted 30 s flight that burns, turns, toggles assist and hits rocks.
func _scripted_flight(field: ObstacleField) -> FlightBody:
	var body := FlightBody.new(model)
	for i in 1800:
		var input := FlightInput.new()
		var t := i * DT
		input.thrust = Vector3(sin(t * 0.7), cos(t * 1.3) * 0.5, 1.0 if t < 8.0 else -0.3)
		input.rotate = Vector3(sin(t * 2.1), cos(t * 0.9), sin(t * 3.3) * 0.4)
		input.toggle_assist = i % 600 == 300
		input.full_stop = t > 25.0
		body.step(input, DT, field)
	return body


func _rock_field() -> ObstacleField:
	var field := ObstacleField.new(150.0)
	var rng := RandomNumberGenerator.new()
	rng.seed = 99
	for i in 120:
		field.add(
			Vector3(
				rng.randf_range(-300, 300), rng.randf_range(-150, 150), rng.randf_range(-900, -60)
			),
			rng.randf_range(5, 40)
		)
	return field


# --- Determinism --------------------------------------------------------------


func test_same_inputs_give_bit_identical_state() -> void:
	var a := _scripted_flight(_rock_field())
	var b := _scripted_flight(_rock_field())
	assert_eq(a.position, b.position, "position")
	assert_eq(a.velocity, b.velocity, "velocity")
	assert_eq(a.orientation, b.orientation, "orientation")
	assert_eq(a.angular_velocity, b.angular_velocity, "angular velocity")
	assert_eq(a.fuel.amount, b.fuel.amount, "fuel")
	assert_eq(a.hull, b.hull, "hull")
	assert_eq(a.assist, b.assist, "assist mode")
	assert_ne(a.position, Vector3.ZERO, "and the ship really flew")


func test_scripted_flight_stays_finite_and_normalized() -> void:
	var body := _scripted_flight(_rock_field())
	assert_true(
		(
			body.position.is_finite()
			and body.velocity.is_finite()
			and body.angular_velocity.is_finite()
		)
	)
	assert_almost_eq(body.orientation.length(), 1.0, 1e-5, "orientation stays a unit quaternion")


# --- Newtonian motion (assist off) ---------------------------------------------


func test_main_engine_acceleration_is_thrust_over_mass() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	var mass := body.mass()
	body.step(_in(Vector3(0, 0, 1)), DT)
	assert_almost_eq(body.forward_speed(), model.main_thrust_n / mass * DT, 1e-4)
	var retro := FlightBody.new(model)
	retro.assist = false
	retro.step(_in(Vector3(0, 0, -1)), DT)
	assert_almost_eq(
		-retro.forward_speed(), model.retro_thrust_n / retro.mass() * DT, 1e-4, "retro is weaker"
	)


func test_ship_coasts_forever_without_thrust() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	_run(body, _in(Vector3(0.3, -0.5, 1)), 60)
	var v := body.velocity
	var fuel := body.fuel.amount
	_run(body, _in(), 600)
	assert_eq(body.velocity, v, "Newton's first law: velocity holds")
	assert_eq(body.fuel.amount, fuel, "coasting burns nothing")


func test_spin_persists_without_assist() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	_run(body, _in(Vector3.ZERO, Vector3(0, 1, 0)), 30)
	var rate := body.angular_velocity
	assert_almost_eq(
		-rate.y,
		model.max_torque_nm.y / body.inertia().y * 0.5,
		0.01,
		"yaw rate = torque / inertia * t"
	)
	_run(body, _in(), 300)
	assert_almost_eq(
		body.angular_velocity.y, rate.y, 1e-4, "a spin about a principal axis keeps going"
	)


func test_inertia_follows_the_hull_box() -> void:
	var i := model.inertia_for_mass(120000.0)
	assert_almost_eq(i.x, 120000.0 / 12.0 * (9.0 * 9.0 + 50.0 * 50.0), 1.0)
	assert_lt(i.z, i.x, "rolling a long hull is easier than pitching it")


# --- Flight assist and limits ----------------------------------------------------


func test_assist_holds_rotation_rate_limits() -> void:
	for axis in 3:
		var body := FlightBody.new(model)
		var stick := Vector3.ZERO
		stick[axis] = 1.0
		var peak := 0.0
		for i in 300:
			body.step(_in(Vector3.ZERO, stick), DT)
			peak = maxf(peak, body.angular_velocity.abs()[axis])
		var limit := model.assist_max_rate[axis]
		assert_almost_eq(
			absf(body.angular_velocity[axis]),
			limit,
			0.005,
			"axis %d settles at its rate limit" % axis
		)
		assert_lte(peak, limit + 0.005, "axis %d never overshoots" % axis)
		_run(body, _in(), 240)
		assert_almost_eq(
			body.angular_velocity.length(), 0.0, 0.001, "axis %d: assist stops the turn" % axis
		)


func test_combined_turn_stays_bounded() -> void:
	# Pitch + yaw + roll at once: gyroscopic torque can exceed what the RCS
	# can cancel, so assist holds less than every limit, but never runs away.
	var body := FlightBody.new(model)
	var peak := Vector3.ZERO
	for i in 600:
		body.step(_in(Vector3.ZERO, Vector3(1, 1, 1)), DT)
		peak = peak.max(body.angular_velocity.abs())
	assert_lt(peak.length(), (model.assist_max_rate * 1.1).length(), "bounded: %s" % peak)
	_run(body, _in(), 600)
	assert_almost_eq(body.angular_velocity.length(), 0.0, 0.001, "and stops when released")


func test_assist_cancels_drift_but_keeps_forward_speed() -> void:
	var body := FlightBody.new(model)
	body.velocity = Vector3(30, -20, -100)
	_run(body, _in(), 600)
	var v := body.body_velocity()
	assert_almost_eq(v.x, 0.0, 0.05, "sideways drift cancelled")
	assert_almost_eq(v.y, 0.0, 0.05, "vertical drift cancelled")
	assert_almost_eq(-v.z, 100.0, 0.001, "forward speed kept")


func test_assist_linear_off_keeps_drift() -> void:
	model.assist_linear = FlightModel.AssistLinear.OFF
	var body := FlightBody.new(model)
	body.velocity = Vector3(30, -20, -100)
	_run(body, _in(Vector3.ZERO, Vector3(0, 1, 0)), 120)
	_run(body, _in(), 240)
	assert_almost_eq(
		body.velocity.length(), Vector3(30, -20, -100).length(), 0.001, "velocity untouched"
	)
	assert_almost_eq(body.angular_velocity.length(), 0.0, 0.001, "but rotation is still held")


func test_assist_linear_full_stop_mode_stops_with_no_input() -> void:
	model.assist_linear = FlightModel.AssistLinear.FULL_STOP
	var body := FlightBody.new(model)
	body.velocity = Vector3(10, 5, -80)
	_run(body, _in(), 60 * 20)
	assert_almost_eq(body.velocity.length(), 0.0, 0.05)


func test_full_stop_brings_the_ship_to_rest() -> void:
	var body := FlightBody.new(model)
	body.velocity = Vector3(15, 5, -120)
	var stop := _in()
	stop.full_stop = true
	_run(body, stop, 60 * 25)
	assert_almost_eq(body.velocity.length(), 0.0, 0.05)


func test_assist_caps_speed_and_manual_does_not() -> void:
	var body := FlightBody.new(model)
	var peak := 0.0
	for i in 60 * 40:
		body.step(_in(Vector3(0, 0, 1)), DT)
		peak = maxf(peak, body.velocity.length())
	assert_lte(peak, model.assist_max_speed_mps + 0.01, "assist governor holds the cap")
	assert_almost_eq(body.velocity.length(), model.assist_max_speed_mps, 1.0, "and reaches it")
	body.assist = false
	_run(body, _in(Vector3(0, 0, 1)), 120)
	assert_gt(body.velocity.length(), model.assist_max_speed_mps + 10.0, "no cap in manual")
	body.assist = true
	_run(body, _in(), 60 * 30)
	assert_almost_eq(
		body.velocity.length(),
		model.assist_max_speed_mps,
		0.5,
		"assist on again brakes back to the cap"
	)


func test_toggle_assist_is_a_pulse() -> void:
	var body := FlightBody.new(model)
	var input := _in()
	input.toggle_assist = true
	body.step(input, DT)
	assert_false(body.assist)
	body.step(input, DT)
	assert_true(body.assist)


func test_inputs_are_clamped() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	body.step(_in(Vector3(0, 0, 50)), DT)
	var clamped := FlightBody.new(model)
	clamped.assist = false
	clamped.step(_in(Vector3(0, 0, 1)), DT)
	assert_eq(body.velocity, clamped.velocity, "a stick past 1 is still full thrust")


# --- Fuel ---------------------------------------------------------------------


func test_fuel_burns_thrust_over_exhaust_velocity() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	var start := body.fuel.amount
	_run(body, _in(Vector3(0, 0, 1)), 60)
	assert_almost_eq(
		start - body.fuel.amount,
		model.main_thrust_n / model.exhaust_velocity_mps,
		0.01,
		"1 s of main engine"
	)
	assert_almost_eq(
		body.mass(), model.dry_mass_kg + body.fuel.amount, 0.001, "burnt propellant is gone mass"
	)


func test_empty_tank_means_no_thrust_and_never_negative() -> void:
	model.propellant_start_kg = 50.0
	var body := FlightBody.new(model)
	body.assist = false
	_run(body, _in(Vector3(0, 0, 1), Vector3(1, 0, 0)), 120)
	assert_eq(body.fuel.amount, 0.0, "tank empties exactly to zero")
	var expected_dv := 50.0 * model.exhaust_velocity_mps / model.dry_mass_kg
	assert_lt(
		body.velocity.length(), expected_dv * 1.05, "delta-v limited by the propellant aboard"
	)
	var v := body.velocity
	var w := body.angular_velocity
	_run(body, _in(Vector3(1, 1, 1), Vector3(1, 1, 1)), 60)
	assert_eq(body.velocity, v, "no propellant, no thrust")
	assert_eq(body.angular_velocity, w, "no propellant, no RCS")
	assert_false(body.can_thrust())


func test_fuel_tank_draw_and_add() -> void:
	var tank := FuelTank.new(100.0, 10.0)
	assert_eq(tank.draw(4.0), 4.0)
	assert_eq(tank.draw(50.0), 6.0, "only what is left")
	assert_eq(tank.amount, 0.0)
	assert_eq(tank.draw(1.0), 0.0)
	assert_eq(tank.add(500.0), 100.0, "only up to capacity")


# --- Steering hook (Nothing proximity, GDD §3) --------------------------------------


func test_steering_multiplier_scales_rcs_authority() -> void:
	var full := FlightBody.new(model)
	full.assist = false
	var half := FlightBody.new(model)
	half.assist = false
	half.steering_multiplier = 0.5
	var none := FlightBody.new(model)
	none.steering_multiplier = 0.0
	var yaw := _in(Vector3.ZERO, Vector3(0, 1, 0))
	_run(full, yaw, 10)
	_run(half, yaw, 10)
	_run(none, yaw, 10)
	assert_almost_eq(
		half.angular_velocity.y,
		full.angular_velocity.y * 0.5,
		1e-5,
		"half authority, half the turn"
	)
	assert_eq(none.angular_velocity, Vector3.ZERO, "no authority, no turn")


func test_ship_flight_multiplies_steering_sources() -> void:
	var flight := ShipFlight.new()
	flight.model = model
	add_child_autofree(flight)
	assert_eq(flight.get_steering_multiplier(), 1.0)
	flight.set_steering_modifier(&"nothing", 0.5)
	flight.set_steering_modifier(&"damage", 0.8)
	assert_almost_eq(flight.get_steering_multiplier(), 0.4, 1e-6)
	flight.set_steering_modifier(&"nothing", 3.0)
	assert_almost_eq(flight.get_steering_multiplier(), 0.8, 1e-6, "clamped to 0..1")
	flight.clear_steering_modifier(&"damage")
	flight.clear_steering_modifier(&"nothing")
	flight.tick(DT, _in())
	assert_eq(flight.body.steering_multiplier, 1.0, "the body gets the product each tick")


# --- Collisions (placeholder) -------------------------------------------------------


func _single_rock(z := -200.0, radius := 30.0) -> ObstacleField:
	var field := ObstacleField.new(100.0)
	field.add(Vector3(0, 0, z), radius)
	return field


func test_hitting_a_rock_bounces_and_damages() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	body.velocity = Vector3(0, 0, -20)
	var field := _single_rock()
	watch_signals(self)
	var hits := []
	for i in 60 * 15:
		body.step(_in(), DT, field)
		if not body.last_impact.is_empty():
			hits.append(body.last_impact)
	assert_eq(hits.size(), 1, "one impact")
	assert_gt(body.forward_speed(), -20.0 * model.restitution - 0.5, "bounced back")
	assert_lt(body.forward_speed(), 0.0, "moving away from the rock")
	var expected := (20.0 - model.safe_impact_speed_mps) * model.damage_per_mps
	assert_almost_eq(body.hull, model.hull_max - expected, 0.5, "damage from impact speed")


func test_gentle_bump_does_no_damage() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	body.velocity = Vector3(0, 0, -1.5)
	_run(body, _in(), 60 * 150, _single_rock(-200.0))
	assert_eq(body.hull, model.hull_max)


func test_no_tunnelling_at_extreme_speed() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	body.velocity = Vector3(0, 0, -20000)  # 333 m per tick, rock is 8 m thick
	var field := _single_rock(-600.0, 4.0)
	_run(body, _in(), 10, field)
	assert_gt(body.position.z, -600.0, "stopped at the rock, not through it")
	assert_eq(body.hull, 0.0, "and the hull is gone, clamped at 0")
	assert_true(body.is_destroyed())
	assert_false(body.can_thrust(), "a breached hull has no thrust")


func test_glancing_hit_spins_the_ship() -> void:
	var body := FlightBody.new(model)
	body.assist = false
	body.velocity = Vector3(0, 0, -30)
	var field := ObstacleField.new(100.0)
	field.add(Vector3(12, 0, -200), 8.0)  # catches the bow off-centre
	_run(body, _in(), 60 * 10, field)
	assert_gt(body.angular_velocity.length(), 0.001, "an off-centre hit makes the hull turn")


func test_violent_off_centre_hits_stay_finite_and_spin_is_capped() -> void:
	# Found by tools/godot/bench_flight.gd: a 3 km/s glancing hit used to spin
	# the hull so fast the explicit gyroscopic term blew up to NaN.
	var field := ObstacleField.new(100.0)
	for i in 40:
		field.add(Vector3((i % 5) * 9.0 - 18.0, (i % 3) * 7.0 - 7.0, -300.0 - i * 120.0), 6.0)
	var body := FlightBody.new(model)
	body.assist = false
	body.velocity = Vector3(1.0, 0.5, -3000.0)
	var peak := 0.0
	for i in 600:
		body.step(_in(), DT, field)
		body.hull = model.hull_max  # keep going through every rock
		peak = maxf(peak, body.angular_velocity.length())
	assert_true(
		(
			body.position.is_finite()
			and body.velocity.is_finite()
			and body.angular_velocity.is_finite()
		),
		"no NaN / inf"
	)
	assert_lte(peak, model.max_spin_rate + 1e-4, "spin capped at the model's limit")


func test_sweep_finds_the_first_rock_on_the_path() -> void:
	var field := ObstacleField.new(50.0)
	field.add(Vector3(0, 0, -100), 10.0)
	field.add(Vector3(0, 0, -50), 10.0)
	field.add(Vector3(100, 0, -50), 10.0)
	var hit := field.sweep(Vector3.ZERO, Vector3(0, 0, -200), 1.0)
	assert_true(hit["hit"])
	assert_eq(hit["index"], 1, "nearest along the path")
	assert_almost_eq(float(hit["t"]), 39.0 / 200.0, 1e-5)
	assert_false(field.sweep(Vector3.ZERO, Vector3(0, 0, 200), 1.0)["hit"], "nothing behind")


# --- Second review: contact glue, NaN input ------------------------------------


## Deepest any hull sphere sits inside any rock right now (m).
func _penetration(body: FlightBody, field: ObstacleField) -> float:
	var deepest := 0.0
	var basis := Basis(body.orientation)
	for sphere: Vector4 in model.hull_spheres:
		var center := body.position + basis * Vector3(sphere.x, sphere.y, sphere.z)
		for i: int in field.overlapping(center, sphere.w):
			var depth := sphere.w + field.radii[i] - center.distance_to(field.centers[i])
			deepest = maxf(deepest, depth)
	return deepest


func test_spinning_ship_scraping_a_rock_keeps_moving_and_stays_out() -> void:
	# Review 2, finding 1: a hull sphere swinging into a rock froze the ship's
	# translation and sank ~9 m in before a late, hull-breaching hit.
	var field := ObstacleField.new(100.0)
	field.add(Vector3(16, 0, -150), 10.0)  # beside the path: only the spin reaches it
	var body := FlightBody.new(model)
	body.assist = false
	body.velocity = Vector3(0, 0, -60)
	body.angular_velocity = Vector3(0, 0.8, 0)
	var deepest := 0.0
	var frozen := 0
	for i in 60 * 8:
		var before := body.position
		body.step(_in(), DT, field)
		deepest = maxf(deepest, _penetration(body, field))
		var moved := body.position.distance_to(before)
		if body.last_impact.is_empty() and moved < 0.5 * body.velocity.length() * DT:
			frozen += 1
	assert_lt(deepest, 0.05, "never inside the rock after a step")
	assert_eq(frozen, 0, "translation never freezes without an impact")
	assert_gt(body.position.length(), 200.0, "and the ship flies on")


func test_weaving_through_the_real_field_never_glues() -> void:
	var field_node := AsteroidField.new()
	var field := field_node.build_field()
	# Start on the field's near side, flying (-Z) through its middle.
	var entry := field_node.field_center + Vector3(0, 0, field_node.field_radius * 0.5)
	field_node.free()
	var deepest := 0.0
	var frozen := 0
	for run in 6:
		var body := FlightBody.new(model)
		body.assist = run % 2 == 0
		body.position = entry + Vector3(run * 40.0 - 100.0, 0, 0)
		for i in 60 * 30:
			var t := i * DT
			var input := _in(
				Vector3(sin(t * 0.5 + run), 0.0, 0.6),
				Vector3(sin(t * 0.8) * 0.5, cos(t * 0.3 + run), 0.3)
			)
			var before := body.position
			body.step(input, DT, field)
			body.hull = model.hull_max  # keep flying through everything
			deepest = maxf(deepest, _penetration(body, field))
			var moved := body.position.distance_to(before)
			if (
				body.last_impact.is_empty()
				and moved < 0.5 * body.velocity.length() * DT
				and body.velocity.length() > 5.0
			):
				frozen += 1
	assert_lt(deepest, 0.05, "no hull sphere left inside a rock")
	assert_eq(frozen, 0, "no glued ticks")


func test_nan_input_is_neutral_and_never_poisons_the_state() -> void:
	# Review 2, finding 2: NaN passes clampf; from a client it corrupted the ship.
	var packet := FlightInput.from_array([Vector3(NAN, 0, 1), Vector3(0, NAN, 0), 0, false])
	assert_eq(packet.thrust, Vector3.ZERO, "malformed packet is neutral input")
	assert_eq(packet.rotate, Vector3.ZERO)
	assert_eq(
		FlightInput.from_array([Vector3(INF, 0, 0), Vector3.ZERO, 0, false]).thrust, Vector3.ZERO
	)
	var body := FlightBody.new(model)
	var bad := _in(Vector3(NAN, 0, 1), Vector3(0, INF, NAN))
	_run(body, bad, 120)
	assert_true(
		(
			body.position.is_finite()
			and body.velocity.is_finite()
			and body.angular_velocity.is_finite()
		),
		"state stays finite"
	)
	_run(body, _in(Vector3(0, 0, 1)), 60)
	assert_gt(body.forward_speed(), 0.0, "and still flies")


func test_ship_flight_without_a_model_falls_back_to_the_defaults() -> void:
	# ShipFlight warns (push_warning) and keeps flying with FlightModel's
	# defaults, so a scene missing its data still runs.
	var flight := ShipFlight.new()
	add_child_autofree(flight)
	assert_not_null(flight.body, "a body is built without a model")
	assert_eq(flight.body.model.dry_mass_kg, FlightModel.new().dry_mass_kg, "default model")
	flight.tick(1.0 / 60.0, FlightInput.new())
	assert_true(flight.body.position.is_finite(), "it steps")
