class_name FlightInput
extends RefCounted
## One physics tick of pilot intent at the helm. HelmControl fills it from
## the input map; tests and bots fill it in directly.

## Translation, each -1..1: x starboard, y up, z forward (bow).
var thrust := Vector3.ZERO
## Rotation, each -1..1: x pitch up, y yaw right, z roll right.
var rotate := Vector3.ZERO
## One-tick pulse for FlightBody: flip flight assist on/off.
var toggle_assist := false
## How many times the pilot has pressed the assist toggle since taking the
## helm. Sent every tick, so a toggle survives lost packets; the server
## turns a change in the count into toggle_assist pulses.
var assist_presses := 0
## Held: flight assist brakes to a full stop (needs assist on).
var full_stop := false


func duplicate() -> FlightInput:
	var copy := FlightInput.new()
	copy.thrust = thrust
	copy.rotate = rotate
	copy.toggle_assist = toggle_assist
	copy.full_stop = full_stop
	copy.assist_presses = assist_presses
	return copy


## Compact form for sending to the server.
func to_array() -> Array:
	return [thrust, rotate, assist_presses, full_stop]


static func from_array(data: Array) -> FlightInput:
	var input := FlightInput.new()
	if data.size() == 4 and data[0] is Vector3 and data[1] is Vector3 and data[2] is int:
		input.thrust = (data[0] as Vector3).clampf(-1.0, 1.0)
		input.rotate = (data[1] as Vector3).clampf(-1.0, 1.0)
		input.assist_presses = data[2]
		input.full_stop = bool(data[3])
	return input
