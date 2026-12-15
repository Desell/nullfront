class_name FlightBody
extends RefCounted
## The main ship as a rigid body in the exterior universe: the flight model's
## state and its fixed-step integrator. Pure and deterministic (same model,
## same start, same inputs, same dt => bit-identical state), with no engine
## physics, so the server can run it, tests can drive it headless, and co-op
## (M7) can replicate it.
##
## The interior never moves (GDD §3, decoupled interior/exterior):
## ExteriorView reads `get_transform()` and moves the universe camera instead.
##
## Owner: the server. ShipFlight steps it from the pilot's input; clients
## will receive its state in M7 (ADR 0002, ADR 0009).

## Stick deflection (each axis, 0..1) below which assist treats the axis as
## untouched and holds or cancels drift on it.
const STICK_DEADZONE := 0.01
## Extra separation (m) left between hull and rock after a contact is pushed
## out, so the next step doesn't start touching.
const CONTACT_SKIN := 0.01

## Steps with an impact report this; read it right after step(). Empty when
## nothing was hit, else the strongest hit of the step: {speed: float (m/s
## along the normal), damage: float (hull points), obstacle: int (index in
## the ObstacleField), point: Vector3 (world contact point)}.
var last_impact := {}

## The tuning data this body flies with.
var model: FlightModel
## The propellant tank (Jump Fuel), drawn by every thruster.
var fuel: FuelTank
## World-space position of the centre of mass, in metres.
var position := Vector3.ZERO
## World-space velocity of the centre of mass, in m/s.
var velocity := Vector3.ZERO
## World-from-body rotation.
var orientation := Quaternion.IDENTITY
## Angular velocity in body axes (rad/s): x pitch, y yaw, z roll.
var angular_velocity := Vector3.ZERO
## Flight assist on (the computer holds rotation and cancels drift).
var assist := true
## Hull points left, 0..model.hull_max (placeholder damage model).
var hull := 100.0
## False when the drive circuit has no power: no thrust, no RCS, no assist.
var thrusters_powered := true
## Hook for The Nothing's proximity steering (GDD §3), 0..1: scales the RCS
## torque the helm and assist can use. 1 = full authority. The effect itself
## (what sets it, how it varies) is M9.
var steering_multiplier := 1.0
## Telemetry from the last step, for the HUD and tests: thrust force in
## body axes (N).
var last_force_body := Vector3.ZERO
## RCS torque of the last step in body axes (N·m).
var last_torque_body := Vector3.ZERO
## Propellant burned in the last step (kg).
var last_fuel_used := 0.0
## Steps taken since the start.
var ticks := 0


func _init(flight_model: FlightModel) -> void:
	model = flight_model
	fuel = FuelTank.new(model.propellant_capacity_kg, model.propellant_start_kg)
	assist = model.assist_on_at_start
	hull = model.hull_max


## Dry mass plus propellant aboard, in kg.
func mass() -> float:
	return model.dry_mass_kg + fuel.amount


## Principal moments of inertia for the current mass, in kg·m² (body axes).
func inertia() -> Vector3:
	return model.inertia_for_mass(mass())


func get_transform() -> Transform3D:
	return Transform3D(Basis(orientation), position)


func is_destroyed() -> bool:
	return hull <= 0.0


## Velocity in body axes (x starboard, y up, -z forward).
func body_velocity() -> Vector3:
	return orientation.inverse() * velocity


## Forward speed (m/s, positive toward the bow).
func forward_speed() -> float:
	return -body_velocity().z


func can_thrust() -> bool:
	return thrusters_powered and not fuel.is_empty() and not is_destroyed()


## Advances the ship by one fixed step of `dt` seconds.
func step(input: FlightInput, dt: float, obstacles: ObstacleField = null) -> void:
	ticks += 1
	last_impact = {}
	input = input.sanitized()  # NaN would poison the state for good
	if input.toggle_assist:
		assist = not assist
	var m := mass()
	var inertia_body := model.inertia_for_mass(m)
	var torque := Vector3.ZERO
	var force := Vector3.ZERO
	if can_thrust():
		torque = _rotation_torque(input, dt, inertia_body)
		force = _linear_force(input, dt, m)
		# Propellant: every newton of thrust (RCS torque via its lever arm)
		# costs 1 / exhaust velocity kg per second.
		var thrust_total := (
			absf(force.x)
			+ absf(force.y)
			+ absf(force.z)
			+ (absf(torque.x) + absf(torque.y) + absf(torque.z)) / model.rcs_lever_arm_m
		)
		var wanted := thrust_total / model.exhaust_velocity_mps * dt
		var got := fuel.draw(wanted)
		last_fuel_used = got
		if got < wanted:
			# Tank ran dry part way through the step: only that share fires.
			var share := got / wanted if wanted > 0.0 else 0.0
			force *= share
			torque *= share
	else:
		last_fuel_used = 0.0
	last_force_body = force
	last_torque_body = torque

	# Rotation: Euler's equations in body axes, then integrate the quaternion.
	var spin := angular_velocity
	var gyro := spin.cross(inertia_body * spin)
	angular_velocity += (torque - gyro) / inertia_body * dt
	angular_velocity = angular_velocity.limit_length(model.max_spin_rate)
	var turn := angular_velocity * dt
	var angle := turn.length()
	if angle > 0.0:
		# Rotation-vector quaternion, built by hand (no axis normalization check).
		var s := sin(angle * 0.5) / angle
		orientation = (
			(orientation * Quaternion(turn.x * s, turn.y * s, turn.z * s, cos(angle * 0.5)))
			. normalized()
		)

	# Translation: semi-implicit Euler, swept against obstacles.
	velocity += (orientation * force) / m * dt
	var motion := velocity * dt
	if obstacles and obstacles.size() > 0:
		# Turning can swing a hull sphere into a rock (rotation isn't swept):
		# push every overlap out first, then sweep this tick's motion.
		if _resolve_overlaps(obstacles, m):
			motion = velocity * dt
		motion = _sweep_and_collide(motion, obstacles, m)
	position += motion


## RCS torque (body axes) for this tick, within the thrusters' limits.
func _rotation_torque(input: FlightInput, dt: float, inertia_body: Vector3) -> Vector3:
	# Input is pitch up / yaw right / roll right; body axes turn the other way
	# for yaw and roll (+Y yaw is nose left, +Z roll is starboard up).
	var stick := Vector3(input.rotate.x, -input.rotate.y, -input.rotate.z).clampf(-1.0, 1.0)
	var limit := model.max_torque_nm * clampf(steering_multiplier, 0.0, 1.0)
	if not assist:
		return stick * limit
	var target := stick * model.assist_max_rate
	var wanted := (
		(target - angular_velocity) * inertia_body / maxf(model.assist_rotation_response_s, dt)
	)
	return wanted.clamp(-limit, limit)


## Thruster force (body axes) for this tick, within the thrusters' limits.
func _linear_force(input: FlightInput, dt: float, m: float) -> Vector3:
	var stick := Vector3(input.thrust.x, input.thrust.y, -input.thrust.z).clampf(-1.0, 1.0)
	var force := Vector3.ZERO
	if not assist:
		for axis: int in 3:
			force[axis] = stick[axis] * model.thrust_capacity(axis, stick[axis] > 0.0)
		return force
	var v_body := body_velocity()
	var response := maxf(model.assist_linear_response_s, dt)
	for axis: int in 3:
		var hold := false
		if input.full_stop:
			hold = true
		elif absf(stick[axis]) > STICK_DEADZONE:
			force[axis] = stick[axis] * model.thrust_capacity(axis, stick[axis] > 0.0)
			continue
		elif model.assist_linear == FlightModel.AssistLinear.FULL_STOP:
			hold = true
		elif model.assist_linear == FlightModel.AssistLinear.DRIFT_CANCEL and axis != 2:
			hold = true
		if hold:
			force[axis] = -v_body[axis] * m / response
	# Speed governor: no thrust past the cap, and brake back down to it.
	var cap := model.assist_max_speed_mps
	var speed := v_body.length()
	if cap > 0.0 and speed > 0.0:
		var dir := v_body / speed
		var predicted := speed + force.dot(dir) / m * dt
		if predicted > cap:
			force -= dir * ((predicted - cap) * m / dt)
	for axis: int in 3:
		force[axis] = clampf(
			force[axis], -model.thrust_capacity(axis, false), model.thrust_capacity(axis, true)
		)
	return force


## Moves the hull spheres along `motion`; on the earliest hit, stops there,
## applies a collision impulse and damage. Returns the motion actually made.
func _sweep_and_collide(motion: Vector3, obstacles: ObstacleField, m: float) -> Vector3:
	var basis := Basis(orientation)
	var best_t := INF
	var best_sphere := -1
	var best_obstacle := -1
	for s: int in model.hull_spheres.size():
		var candidate := model.hull_spheres[s]
		var center := position + basis * Vector3(candidate.x, candidate.y, candidate.z)
		var hit := obstacles.sweep(center, motion, candidate.w)
		if hit["hit"] and float(hit["t"]) < best_t:
			best_t = hit["t"]
			best_sphere = s
			best_obstacle = hit["index"]
	if best_sphere < 0:
		return motion
	var sphere := model.hull_spheres[best_sphere]
	var offset := basis * Vector3(sphere.x, sphere.y, sphere.z)
	var at := position + motion * best_t
	var hull_center := at + offset
	var rock := obstacles.centers[best_obstacle]
	var normal := (hull_center - rock).normalized()
	if normal == Vector3.ZERO:
		normal = -velocity.normalized() if velocity != Vector3.ZERO else Vector3.UP
	var reach := sphere.w + obstacles.radii[best_obstacle]
	var depth := reach - hull_center.distance_to(rock)
	if depth > 0.0:
		at += normal * (depth + CONTACT_SKIN)
	_impact(offset - normal * sphere.w, normal, m, best_obstacle, at)
	return at - position


## Pushes every hull sphere out of every rock it overlaps, and applies one
## impulse for the deepest contact that is still closing. Returns true when
## anything overlapped.
func _resolve_overlaps(obstacles: ObstacleField, m: float) -> bool:
	var basis := Basis(orientation)
	var push := Vector3.ZERO
	var best_depth := 0.0
	var best_r := Vector3.ZERO
	var best_normal := Vector3.ZERO
	var best_obstacle := -1
	var omega := basis * angular_velocity
	for sphere: Vector4 in model.hull_spheres:
		var offset := basis * Vector3(sphere.x, sphere.y, sphere.z)
		var center := position + offset
		for i: int in obstacles.overlapping(center, sphere.w):
			var to := center + push - obstacles.centers[i]
			var dist := to.length()
			var normal := to / dist if dist > 0.0 else Vector3.UP
			var depth := sphere.w + obstacles.radii[i] - dist
			if depth <= 0.0:
				continue
			push += normal * (depth + CONTACT_SKIN)
			var r := offset - normal * sphere.w
			if (velocity + omega.cross(r)).dot(normal) < 0.0 and depth > best_depth:
				best_depth = depth
				best_r = r
				best_normal = normal
				best_obstacle = i
	if push == Vector3.ZERO:
		return false
	position += push
	if best_obstacle >= 0:
		_impact(best_r, best_normal, m, best_obstacle, position)
	return true


## Collision impulse at contact `r` (from the centre of mass, world axes)
## with outward `normal`, plus placeholder hull damage.
func _impact(r: Vector3, normal: Vector3, m: float, obstacle: int, at: Vector3) -> void:
	var basis := Basis(orientation)
	var omega := basis * angular_velocity
	var closing := (velocity + omega.cross(r)).dot(normal)
	if closing >= 0.0:
		return
	var inv_inertia := Vector3.ONE / model.inertia_for_mass(m)
	var ang_term := basis * ((basis.inverse() * r.cross(normal)) * inv_inertia)
	var denom := 1.0 / m + normal.dot(ang_term.cross(r))
	var j := -(1.0 + model.restitution) * closing / denom
	velocity += normal * (j / m)
	omega += basis * ((basis.inverse() * r.cross(normal * j)) * inv_inertia)
	angular_velocity = (basis.inverse() * omega).limit_length(model.max_spin_rate)
	var impact_speed := -closing
	var damage := maxf(impact_speed - model.safe_impact_speed_mps, 0.0) * model.damage_per_mps
	hull = maxf(hull - damage, 0.0)
	if last_impact.is_empty() or damage > float(last_impact["damage"]):
		last_impact = {
			"speed": impact_speed, "damage": damage, "obstacle": obstacle, "point": at + r
		}
