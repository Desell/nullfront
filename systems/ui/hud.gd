class_name Hud
extends CanvasLayer
## Minimal on-screen HUD (GDD Appendix A: diegetic screens first, small
## corner elements only): a centre dot, the use prompt, a hold bar, the
## debug overlay (F3) and a pause panel (Esc).

var player: PlayerController
var exterior: ExteriorView

@onready var _dot: Label = %Dot
@onready var _prompt: Label = %Prompt
@onready var _hold: ProgressBar = %Hold
@onready var _debug: Label = %Debug
@onready var _pause: Control = %Pause


func _ready() -> void:
	_prompt.text = ""
	_hold.visible = false
	_debug.visible = false
	_pause.visible = false
	%Resume.pressed.connect(set_paused.bind(false))
	%Quit.pressed.connect(func() -> void: get_tree().quit())


func bind(p: PlayerController, ext: ExteriorView) -> void:
	player = p
	exterior = ext


func set_paused(paused: bool) -> void:
	# The ship keeps running (co-op can't pause the world); only input stops.
	_pause.visible = paused
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if paused else Input.MOUSE_MODE_CAPTURED
	if player:
		player.input_suspended = paused
		player.interactor.input_suspended = paused
		if paused:
			player.interactor.release_all()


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


## "[E] Flip  Breaker: Galley lights  [on]", with the keys from the input
## map; adds the alt key for controls that use it (valves).
static func prompt_for(target: Interactable) -> String:
	var text := "[%s]  %s" % [key_name(&"interact"), target.get_prompt()]
	if target.alt_verb != "":
		text += "    [%s] %s" % [key_name(&"interact_alt"), target.alt_verb]
	return text


## Display name of the first keyboard key bound to an action ("E").
static func key_name(action: StringName) -> String:
	for event in InputMap.action_get_events(action):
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


func _process(_delta: float) -> void:
	if player == null:
		return
	var target := player.interactor.target
	_prompt.text = prompt_for(target) if target else ""
	_dot.modulate.a = 1.0 if target else 0.45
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
