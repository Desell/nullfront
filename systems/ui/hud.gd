class_name Hud
extends CanvasLayer
## Minimal on-screen HUD (GDD Appendix A: diegetic screens first, small
## corner elements only): a centre dot, the use prompt, a hold bar, the
## debug overlay (F3) and a pause panel (Esc).
##
## Owner: the local peer only; it reads game state and owns none (UI never
## owns game state, CODING_STANDARDS §7). GDD Appendix A (UI: small corner
## HUD), docs/UX.md.

## Pixels the stick marker moves from the centre at full deflection.
const STICK_MARKER_RANGE := 90.0
## Seconds between nearest-rock scans (a linear scan of every rock).
const NEAREST_REFRESH := 0.25
## Opacity of the centre dot when nothing usable is under it.
const DOT_IDLE_ALPHA := 0.45

## The local player: its target, prompts and debug position.
var player: PlayerController
## For the ship speed in the debug overlay.
var exterior: ExteriorView
## For the flight debug panel (optional).
var flight: ShipFlight
## For the stick marker and pause (optional).
var helm: HelmControl
var _nearest := INF  # metres to the nearest rock, from the last scan
var _nearest_age := 0.0  # seconds until the next scan

@onready var _dot: Label = %Dot
@onready var _prompt: Label = %Prompt
@onready var _hold: ProgressBar = %Hold
@onready var _debug: Label = %Debug
@onready var _pause: Control = %Pause
@onready var _stick: Label = %Stick
@onready var _flight: Label = %Flight


func _ready() -> void:
	_prompt.text = ""
	_hold.visible = false
	_debug.visible = false
	_pause.visible = false
	_stick.visible = false
	_flight.visible = false
	%Resume.pressed.connect(set_paused.bind(false))
	%Quit.pressed.connect(func() -> void: get_tree().quit())


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		set_paused(not _pause.visible)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("debug_overlay"):
		_debug.visible = not _debug.visible
	elif (
		event is InputEventMouseButton
		and event.pressed
		and not _pause.visible
		and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED
	):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _process(_delta: float) -> void:
	if player == null:
		return
	var target := player.interactor.target
	_prompt.text = prompt_for(target) if target else ""
	_dot.modulate.a = 1.0 if target else DOT_IDLE_ALPHA
	var progress := target.get_hold_progress() if target else -1.0
	_hold.visible = progress >= 0.0
	_hold.value = maxf(progress, 0.0)
	if _debug.visible:
		var space := player.current_space.display_name if player.current_space else "-"
		_debug.text = (
			"FPS %d\nPOS %.1f %.1f %.1f\nROOM %s\nSHIP %.0f m/s\nROOMS VISITED %s"
			% [
				Engine.get_frames_per_second(),
				player.global_position.x,
				player.global_position.y,
				player.global_position.z,
				space,
				exterior.speed if exterior else 0.0,
				", ".join(player.visited_spaces)
			]
		)
	_update_flight()


## Gives the HUD what it shows; flight and helm are optional (tests, tools).
func bind(
	p: PlayerController,
	ext: ExteriorView,
	ship_flight: ShipFlight = null,
	ship_helm: HelmControl = null
) -> void:
	player = p
	exterior = ext
	flight = ship_flight
	helm = ship_helm


## Opens or closes the pause panel and suspends or restores input.
func set_paused(paused: bool) -> void:
	# The ship keeps running (co-op can't pause the world); only input stops.
	_pause.visible = paused
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if paused else Input.MOUSE_MODE_CAPTURED
	if helm:
		helm.input_suspended = paused
	if player:
		player.input_suspended = paused
		player.interactor.input_suspended = paused or player.at_helm
		if paused:
			player.interactor.release_all()


## "[E] Flip  Breaker: Galley lights  [on]", with the keys from the input
## map; adds the alt key for controls that use it (valves).
static func prompt_for(target: Interactable) -> String:
	var text := "[%s]  %s" % [key_name(&"interact"), target.get_prompt()]
	if target.alt_verb != "":
		text += "    [%s] %s" % [key_name(&"interact_alt"), target.alt_verb]
	return text


## Display name of the first keyboard key bound to an action ("E").
static func key_name(action: StringName) -> String:
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventKey:
			var key := event as InputEventKey
			if key.physical_keycode == KEY_NONE:
				return OS.get_keycode_string(key.keycode)
			if DisplayServer.get_name() == "headless":
				return OS.get_keycode_string(key.physical_keycode)
			# Bound by position: show the label on this keyboard layout.
			return OS.get_keycode_string(
				DisplayServer.keyboard_get_keycode_from_physical(key.physical_keycode)
			)
	return String(action)


## Debug flight panel text for a ship (nearest: distance to a rock, m).
static func flight_debug_text(ship_flight: ShipFlight, nearest := INF) -> String:
	var b := ship_flight.body
	var v := b.body_velocity()
	var w := b.angular_velocity * (180.0 / PI)
	var lines: Array[String] = [
		(
			"// FLIGHT  %s%s"
			% [
				"ASSIST" if b.assist else "MANUAL (NEWTONIAN)",
				"" if b.can_thrust() else "  THRUST OFFLINE"
			]
		),
		"SPEED   %8.1f m/s" % b.velocity.length(),
		"VEL     fwd %7.1f  stb %6.1f  up %6.1f" % [-v.z, v.x, v.y],
		"ROT     pit %6.1f  yaw %6.1f  rol %6.1f deg/s" % [w.x, -w.y, -w.z],
		(
			"THRUST  %7.0f kN   RCS %7.0f kN*m"
			% [b.last_force_body.length() / 1000.0, b.last_torque_body.length() / 1000.0]
		),
		"MASS    %8.1f t" % (b.mass() / 1000.0),
		"FUEL    %8.1f kg  (%d%%)" % [b.fuel.amount, roundi(b.fuel.fraction() * 100.0)],
		"HULL    %8.1f / %d" % [b.hull, roundi(b.model.hull_max)],
		"STEER   x%.2f" % b.steering_multiplier,
		"POS     %.0f %.0f %.0f" % [b.position.x, b.position.y, b.position.z],
		"ROCK    %s" % ("-" if nearest == INF else "%.0f m" % nearest),
		"SIM     %d us/tick" % ship_flight.last_step_usec,
	]
	return "\n".join(lines)


## Flight key help, with the bindings from the input map.
static func flight_keys_text() -> String:
	var k := func(action: StringName) -> String: return key_name(action)
	return (
		(
			"[%s/%s] fwd/back  [%s/%s] strafe  [%s/%s] up/down\n"
			% [
				k.call(&"flight_forward"),
				k.call(&"flight_back"),
				k.call(&"flight_strafe_left"),
				k.call(&"flight_strafe_right"),
				k.call(&"flight_up"),
				k.call(&"flight_down")
			]
		)
		+ (
			"[mouse] pitch/yaw  [%s/%s] roll  [%s] assist  [%s] full stop\n"
			% [
				k.call(&"flight_roll_left"),
				k.call(&"flight_roll_right"),
				k.call(&"flight_assist_toggle"),
				k.call(&"flight_full_stop")
			]
		)
		+ "[%s] leave helm" % k.call(&"flight_leave_helm")
	)


## Flight debug panel (top right): shown while flying, or with the debug
## overlay. A placeholder for tuning, not the final helm UI (that is the
## diegetic helm screens).
func _update_flight() -> void:
	var flying := helm != null and helm.is_local_pilot()
	_stick.visible = flying
	if flying:
		_stick.position = _stick_home() + Vector2(helm.stick.x, -helm.stick.y) * STICK_MARKER_RANGE
	_flight.visible = flight != null and (flying or _debug.visible)
	if _flight.visible:
		_nearest_age -= get_process_delta_time()
		if _nearest_age <= 0.0:
			# Linear scan of every rock: a few times a second is plenty.
			_nearest_age = NEAREST_REFRESH
			_nearest = (
				flight.obstacles.nearest_surface_distance(flight.body.position)
				if flight.obstacles
				else INF
			)
		_flight.text = (
			flight_debug_text(flight, _nearest) + ("\n\n" + flight_keys_text() if flying else "")
		)


func _stick_home() -> Vector2:
	return get_viewport().get_visible_rect().size / 2.0 - _stick.size / 2.0
