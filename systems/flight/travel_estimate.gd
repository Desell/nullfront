class_name TravelEstimate
extends RefCounted
## What a straight burn-and-brake trip of a given distance costs the ship,
## from its flight model: accelerate on the main engine, cruise at the
## flight-assist speed cap if the trip is long enough to reach it, then brake
## on the retro thrusters. Ship mass is held at what it is now, so the figures
## are estimates (the planner shows them as such).
##
## Owner: nobody; pure maths on a FlightModel. GDD §3 (Time & Fuel Planner),
## §4 (Jump Fuel).

## Trip time in seconds (0 when there is no trip or the ship can't thrust).
var seconds := 0.0
## Propellant the trip burns, in kg.
var fuel_kg := 0.0
## Fastest speed the trip reaches, in m/s.
var peak_speed_mps := 0.0


## Estimates a trip of `distance_m` for a ship of `mass_kg` flying with
## `model`. Returns an all-zero estimate for a distance of 0 or less, or a
## ship with no main or retro thrust.
static func estimate(model: FlightModel, mass_kg: float, distance_m: float) -> TravelEstimate:
	var result := TravelEstimate.new()
	if model == null or mass_kg <= 0.0 or distance_m <= 0.0:
		return result
	if model.main_thrust_n <= 0.0 or model.retro_thrust_n <= 0.0:
		return result
	var accel := model.main_thrust_n / mass_kg
	var brake := model.retro_thrust_n / mass_kg
	var peak := sqrt(2.0 * distance_m * accel * brake / (accel + brake))
	if model.assist_max_speed_mps > 0.0:
		peak = minf(peak, model.assist_max_speed_mps)
	var accel_s := peak / accel
	var brake_s := peak / brake
	var accel_m := 0.5 * peak * accel_s
	var brake_m := 0.5 * peak * brake_s
	var cruise_s := maxf(distance_m - accel_m - brake_m, 0.0) / peak
	result.peak_speed_mps = peak
	result.seconds = accel_s + cruise_s + brake_s
	result.fuel_kg = (
		(model.main_thrust_n * accel_s + model.retro_thrust_n * brake_s)
		/ model.exhaust_velocity_mps
	)
	return result
