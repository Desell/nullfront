@tool
class_name StarSystemRules
extends Resource
## Every rule and range StarSystemGenerator draws a system from, as data
## (data/star_systems/generation_rules.tres). Distances are in metres,
## angles in degrees, the countdown in system hours.
##
## The ranges are Claude's proposal (docs/decisions/), sized for real-time
## flight: the farthest planet is a few real minutes away at the flight
## assist's cruise cap (data/ship/flight_model.tres). Only the planet count
## (PLAN §3: 3 planets), the countdown (GDD §2: 24–48 system hours) and the
## surface windows (GDD §2: 10, 15 or 20 minutes) come from the design docs.
##
## Owner: data (ADR 0004), read-only at runtime and the same on every peer.

@export_group("Countdown")
## Fewest system hours from arrival until The Nothing arrives.
@export_range(1, 1000, 1, "or_greater") var countdown_hours_min := 24
## Most system hours from arrival until The Nothing arrives.
@export_range(1, 1000, 1, "or_greater") var countdown_hours_max := 48

@export_group("Star")
## Distance from the arrival point (the origin) to the star, smallest.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var arrival_distance_min_m := 60000.0
## Distance from the arrival point to the star, largest.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var arrival_distance_max_m := 80000.0
## Bearing of the star from the arriving ship's bow (-Z), to port or
## starboard at random, smallest. Off to the side, the star lights the
## asteroids and planets ahead from the side rather than from behind them.
@export_range(0.0, 180.0, 0.1) var arrival_bearing_min_deg := 40.0
## Bearing of the star from the bow, largest.
@export_range(0.0, 180.0, 0.1) var arrival_bearing_max_deg := 100.0
## Star radius.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var star_radius_m := 6000.0

@export_group("Planets")
## Fewest planets.
@export_range(1, 20, 1, "or_greater") var planet_count_min := 3
## Most planets.
@export_range(1, 20, 1, "or_greater") var planet_count_max := 3
## Innermost orbit radius allowed.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var orbit_radius_min_m := 14000.0
## Outermost orbit radius allowed.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var orbit_radius_max_m := 50000.0
## Least difference between two planets' orbit radii.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var orbit_gap_min_m := 9000.0
## Largest tilt of an orbit above the system plane, either way.
@export_range(0.0, 90.0, 0.1) var orbit_inclination_max_deg := 8.0
## Smallest planet radius.
@export_range(1.0, 1.0, 1.0, "or_greater", "hide_slider") var planet_radius_min_m := 1500.0
## Largest planet radius.
@export_range(1.0, 1.0, 1.0, "or_greater", "hide_slider") var planet_radius_max_m := 4000.0
## Biomes a planet can have, picked evenly.
@export var biomes: Array[Biome] = []
## Surface windows (real minutes) a planet can offer, shortest first. Each
## planet offers the shortest few; its weather rules out the rest.
@export var landing_window_minutes := PackedInt32Array([10, 15, 20])
## Fewest windows a planet offers (at least the shortest one).
@export_range(1, 10, 1, "or_greater") var landing_windows_min := 1

@export_group("Anomalies")
## Fewest anomalies.
@export_range(0, 50, 1, "or_greater") var anomaly_count_min := 2
## Most anomalies.
@export_range(0, 50, 1, "or_greater") var anomaly_count_max := 4

@export_group("Reach")
## Least gap between any two bodies' surfaces, and between a planet or
## anomaly and the arrival point.
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var clearance_m := 1000.0
## Every planet must be within this straight-line distance of the arrival
## point: 130 km is under 6 real minutes at the 400 m/s cruise cap
## (data/ship/flight_model.tres, assist_max_speed_mps).
@export_range(0.0, 1.0, 1.0, "or_greater", "hide_slider") var max_flight_distance_m := 130000.0


## What is wrong with these rules, one line each; empty when they are fine.
## The checks guarantee that every system they generate has its planets
## apart, clear of the star and the arrival point, and within reach.
func get_problems() -> PackedStringArray:
	var out := PackedStringArray()
	_check_range(out, "countdown_hours", countdown_hours_min, countdown_hours_max)
	_check_range(out, "arrival_distance_m", arrival_distance_min_m, arrival_distance_max_m)
	_check_range(out, "arrival_bearing_deg", arrival_bearing_min_deg, arrival_bearing_max_deg)
	_check_range(out, "planet_count", planet_count_min, planet_count_max)
	_check_range(out, "orbit_radius_m", orbit_radius_min_m, orbit_radius_max_m)
	_check_range(out, "planet_radius_m", planet_radius_min_m, planet_radius_max_m)
	_check_range(out, "anomaly_count", anomaly_count_min, anomaly_count_max)
	if countdown_hours_min < 1:
		out.append("countdown_hours_min must be at least 1")
	if planet_count_min < 1:
		out.append("planet_count_min must be at least 1")
	if planet_radius_min_m <= 0.0:
		out.append("planet_radius_min_m must be above 0")
	if anomaly_count_min < 0:
		out.append("anomaly_count_min must not be negative")
	_check_biomes(out)
	_check_windows(out)
	_check_spacing(out)
	return out


func _check_range(out: PackedStringArray, what: String, low: float, high: float) -> void:
	if low > high:
		out.append("%s: min %s is above max %s" % [what, low, high])


func _check_biomes(out: PackedStringArray) -> void:
	if biomes.is_empty():
		out.append("biomes is empty")
	for biome: Biome in biomes:
		if biome == null or biome.id == &"":
			out.append("biomes has an empty entry or a biome without an id")


func _check_windows(out: PackedStringArray) -> void:
	if landing_window_minutes.is_empty():
		out.append("landing_window_minutes is empty")
		return
	for i: int in landing_window_minutes.size():
		if landing_window_minutes[i] <= 0:
			out.append("landing_window_minutes must be above 0")
		if i > 0 and landing_window_minutes[i] <= landing_window_minutes[i - 1]:
			out.append("landing_window_minutes must be shortest first, without repeats")
	if landing_windows_min < 1 or landing_windows_min > landing_window_minutes.size():
		out.append(
			(
				"landing_windows_min must be 1 to %d (the windows listed)"
				% landing_window_minutes.size()
			)
		)


func _check_spacing(out: PackedStringArray) -> void:
	var widest := planet_radius_max_m
	var spread := orbit_radius_max_m - orbit_radius_min_m
	if (planet_count_max - 1) * orbit_gap_min_m > spread:
		out.append(
			(
				"%d planets need %s m between the orbits, but orbit_radius_m spans only %s m"
				% [planet_count_max, (planet_count_max - 1) * orbit_gap_min_m, spread]
			)
		)
	if orbit_gap_min_m < 2.0 * widest + clearance_m:
		out.append("orbit_gap_min_m must be at least 2 * planet_radius_max_m + clearance_m")
	if orbit_radius_min_m < star_radius_m + widest + clearance_m:
		out.append("orbit_radius_min_m must clear the star: star + planet radius + clearance_m")
	if arrival_distance_min_m - orbit_radius_max_m < widest + clearance_m:
		out.append(
			"arrival_distance_min_m must keep the outermost orbit clear of the arrival point"
		)
	if arrival_distance_max_m + orbit_radius_max_m > max_flight_distance_m:
		out.append(
			"arrival_distance_max_m + orbit_radius_max_m puts planets beyond max_flight_distance_m"
		)
