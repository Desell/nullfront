# gdlint: disable=max-public-methods
# (QaBot is the one facade of player hooks, one or two per milestone: walk,
# use, pause, helm, console; splitting it would scatter the bot API.)
class_name QaBot
extends Node
## A scripted crew member for QA (docs/QA.md §4). It drives the real player
## controller, interactor and (from M2) the helm and consoles through the real main scene,
## the same way a person does: it walks, looks at a control and presses use.
## Nothing is teleported or set directly unless a step says so.
##
## Used by the scenario runner (tools/godot/qa/qa_scenario.gd), the monkey
## (tools/godot/qa/qa_monkey.gd), input replays and GUT tests. Every action is a
## coroutine: `await bot.walk_to(0, -8)`. Each returns "" on success or a
## short reason on failure, so callers can report what went wrong.
##
## Hooks that only exist from a later milestone (the helm, M2) are looked up
## by name, never by class, so this file still parses before they land.

## Emitted on every press and release, so a recorder can capture taps.
signal pressed(alt: bool)
signal released(alt: bool)
## Emitted when the bot presses the pause key: true paused, false resumed.
## QaWatch listens, to check that nothing moves while paused.
signal pause_changed(paused: bool)

const ARRIVE := 0.35
const WALK_TIMEOUT := 12.0
const FLIGHT_INPUT_SCRIPT := "res://systems/flight/flight_input.gd"

var main: Node
var player: PlayerController
var input := PlayerInput.new()
## Interactables this bot used, by path relative to main (for coverage).
var used: Dictionary = {}
## True after the bot paused the game with the pause key (until it resumes).
var paused := false
## The console the player is in console focus at, or null (M2).
var current_console: Interactable:
	get:
		return player.get("console") as Interactable if has_consoles() else null


func _init(main_scene: Node = null) -> void:
	name = "QaBot"
	if main_scene:
		attach(main_scene)


func attach(main_scene: Node) -> void:
	main = main_scene
	player = main.local_player
	player.input_override = input


func detach() -> void:
	if is_instance_valid(player) and player.input_override == input:
		player.input_override = null


# --- time -------------------------------------------------------------------


func ticks(count: int) -> void:
	for i in count:
		await get_tree().physics_frame


## Waits game seconds (Engine.time_scale may run them faster than real time).
func seconds(duration: float) -> void:
	var elapsed := 0.0
	while elapsed < duration:
		await get_tree().physics_frame
		elapsed += get_physics_process_delta_time()


# --- on foot ----------------------------------------------------------------


## Walks in a straight line to (x, z) in ship space, opening any closed hatch
## the crosshair lands on. Returns "" or why it gave up.
##
## unstick: when blocked for a second, strafe sideways for a moment and carry
## on (the monkey uses it to get round props). Scenarios leave it off, so a
## prop that newly blocks a path fails the scenario instead of being dodged.
func walk_to(
	x: float, z: float, timeout := WALK_TIMEOUT, unstick := false, arrive := ARRIVE
) -> String:
	var target := Vector3(x, 0, z)
	var elapsed := 0.0
	var check_at := 1.0
	var last_pos := player.global_position
	var strafe_left := 0.0
	var strafe_dir := 1.0
	while elapsed < timeout:
		var to := target - player.global_position
		to.y = 0
		if to.length() < arrive:
			input.move = Vector2.ZERO
			return ""
		player.set_look(atan2(-to.x, -to.z), 0.0)
		input.move = Vector2(0, 1)
		if unstick:
			if elapsed >= check_at:
				check_at = elapsed + 1.0
				if player.global_position.distance_to(last_pos) < 0.3:
					strafe_left = 0.7
					strafe_dir = -strafe_dir
				last_pos = player.global_position
			if strafe_left > 0.0:
				strafe_left -= get_physics_process_delta_time()
				input.move = Vector2(strafe_dir, 0.2)
		var target_node := player.interactor.target
		if target_node is Hatch and not (target_node as Hatch).is_on():
			player.interactor.press_primary()
			pressed.emit(false)
			player.interactor.release_all()
			released.emit(false)
		await get_tree().physics_frame
		elapsed += get_physics_process_delta_time()
	input.move = Vector2.ZERO
	return (
		"did not reach (%.2f, %.2f) in %.0f s; stuck at (%.2f, %.2f, %.2f)"
		% [
			x,
			z,
			timeout,
			player.global_position.x,
			player.global_position.y,
			player.global_position.z
		]
	)


## Walks to a point anywhere in the ship: through the doorways between
## layout spaces (the ship layout is the map), then straight to the point.
## Props inside a room can still block the last leg; unstick helps there.
func route_to(point: Vector3, unstick := true, arrive := ARRIVE) -> String:
	var layout: ShipLayout = main.ship.get_layout()
	var path := _space_path(
		layout, _space_near(layout, player.global_position), _space_near(layout, point)
	)
	for i in path.size() - 1:
		var door := _doorway(path[i], path[i + 1])
		var inward := (path[i + 1].center() - path[i].center()).normalized()
		inward = (
			Vector3(signf(inward.x), 0, 0)
			if absf(inward.x) > absf(inward.z)
			else Vector3(0, 0, signf(inward.z))
		)
		for p: Vector3 in [door - inward * 0.8, door + inward * 0.8]:
			var why := await walk_to(p.x, p.z, 10.0, unstick)
			if why != "":
				return why
	return await walk_to(point.x, point.z, 10.0, unstick, arrive)


func _space_near(layout: ShipLayout, point: Vector3) -> ShipSpace:
	var best: ShipSpace = null
	var best_d := INF
	for space: ShipSpace in layout.spaces:
		var r := space.rect
		var d := Vector2(point.x, point.z).distance_to(
			Vector2(clampf(point.x, r.position.x, r.end.x), clampf(point.z, r.position.y, r.end.y))
		)
		if d < best_d:
			best_d = d
			best = space
	return best


## Breadth-first path of spaces from a to b through shared doorways.
func _space_path(layout: ShipLayout, a: ShipSpace, b: ShipSpace) -> Array[ShipSpace]:
	var came_from := {a: null}
	var queue: Array[ShipSpace] = [a]
	while not queue.is_empty():
		var space: ShipSpace = queue.pop_front()
		if space == b:
			break
		for side: ShipSpace.Side in [
			ShipSpace.Side.NORTH, ShipSpace.Side.SOUTH, ShipSpace.Side.WEST, ShipSpace.Side.EAST
		]:
			for opening: Dictionary in layout.openings(space, side):
				var other: ShipSpace = opening["other"]
				if not came_from.has(other):
					came_from[other] = space
					queue.append(other)
	var path: Array[ShipSpace] = []
	if not came_from.has(b):
		return [a]
	var node: ShipSpace = b
	while node != null:
		path.push_front(node)
		node = came_from[node]
	return path


## Middle of the doorway between two touching spaces, on the floor.
func _doorway(a: ShipSpace, b: ShipSpace) -> Vector3:
	var x0 := maxf(a.min_x(), b.min_x())
	var x1 := minf(a.max_x(), b.max_x())
	var z0 := maxf(a.min_z(), b.min_z())
	var z1 := minf(a.max_z(), b.max_z())
	return Vector3((x0 + x1) * 0.5, 0, (z0 + z1) * 0.5)


## Turns to look at a point (ship space).
func look_at_point(point: Vector3) -> void:
	var to := point - player.get_eye_position()
	player.set_look(atan2(-to.x, -to.z), atan2(to.y, Vector2(to.x, to.z).length()))


## Looks at an interactable and presses use (alt = the alt action, F).
## hold_seconds > 0 keeps the button down that long (hold buttons, valves).
func use(target: Interactable, offset := Vector3.ZERO, hold_seconds := 0.0, alt := false) -> String:
	if target == null:
		return "no such interactable"
	look_at_point(target.global_position + offset)
	await ticks(3)
	if player.interactor.target != target:
		var seen := player.interactor.target
		return "crosshair is on %s, not %s" % [str(seen.name) if seen else "nothing", target.name]
	if alt:
		player.interactor.press_alt()
	else:
		player.interactor.press_primary()
	pressed.emit(alt)
	if hold_seconds > 0.0:
		await seconds(hold_seconds)
	player.interactor.release_all()
	released.emit(alt)
	used[str(main.get_path_to(target))] = true
	return ""


## Holds raw on-foot input for a while (move -1..1, sprint, crouch; jump is
## pressed again every tick) without walking anywhere: for checks like
## "nothing moves while paused".
func hold_input(
	move: Vector2, duration: float, sprint := false, crouch := false, jump := false
) -> void:
	input.move = move
	input.sprint = sprint
	input.crouch = crouch
	var elapsed := 0.0
	while elapsed < duration:
		input.jump = jump  # the player clears it each tick, like just_pressed
		await get_tree().physics_frame
		elapsed += get_physics_process_delta_time()
	input.move = Vector2.ZERO
	input.sprint = false
	input.crouch = false
	input.jump = false


# --- pause ------------------------------------------------------------------


## Presses and lets go of the pause key, as a person does (the game decides
## what pause means). Toggles `paused`. "" or why not.
##
## The key is flushed before the pause is reported: a parsed event otherwise
## waits for the next frame, which can be several physics ticks away, and the
## watch would check a game that hasn't paused yet.
func press_pause() -> String:
	for pressed_now: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = &"pause"
		event.pressed = pressed_now
		Input.parse_input_event(event)
		Input.flush_buffered_events()
	paused = not paused
	pause_changed.emit(paused)
	await ticks(2)
	return ""


func pause() -> String:
	return "already paused" if paused else await press_pause()


func resume() -> String:
	return "not paused" if not paused else await press_pause()


# --- helm (M2) ----------------------------------------------------------------


## The helm, or null before M2.
func helm() -> Interactable:
	return main.ship.get("helm") as Interactable


func has_flight() -> bool:
	return helm() != null and ResourceLoader.exists(FLIGHT_INPUT_SCRIPT)


## Uses the helm like a person would (walk there first). "" when flying.
func take_helm(offset := Vector3(0, 1.0, 0)) -> String:
	var h := helm()
	if h == null:
		return "this build has no helm"
	if int(h.call("get_pilot")) == player.peer_id:
		return ""
	var why := await use(h, offset)
	if why != "":
		return why
	return "" if int(h.call("get_pilot")) == player.peer_id else "the helm refused the pilot"


## Flies with fixed stick input for a while (thrust and rotate, each -1..1).
func fly(thrust: Vector3, rotate: Vector3, duration: float) -> String:
	var h := helm()
	if h == null:
		return "this build has no helm"
	if int(h.call("get_pilot")) != player.peer_id:
		return "not at the helm"
	var flight_input: RefCounted = load(FLIGHT_INPUT_SCRIPT).new()
	flight_input.set("thrust", thrust)
	flight_input.set("rotate", rotate)
	h.set("input_override", flight_input)
	await seconds(duration)
	h.set("input_override", null)
	return ""


func leave_helm() -> String:
	var h := helm()
	if h == null:
		return "this build has no helm"
	if int(h.call("get_pilot")) != player.peer_id:
		return ""
	h.request(Interactable.Action.PRIMARY_START)
	await ticks(2)
	return "" if int(h.call("get_pilot")) == 0 else "still at the helm"


# --- consoles (M2) -----------------------------------------------------------


## True when the build has consoles (console focus, M2 #71).
func has_consoles() -> bool:
	return "console" in player


## Uses a console like a person would (look, press use). "" when in focus.
func use_console(target: Interactable, offset := Vector3(0, 1.22, 0)) -> String:
	if not has_consoles():
		return "this build has no consoles"
	if target == null:
		return "no such console"
	var why := await use(target, offset)
	if why != "":
		return why
	await ticks(2)
	return "" if current_console == target else "the console refused the player"


## Taps an input action through the real input path (screen navigation in
## console focus: move_*, interact, console_confirm, console_leave).
func tap_action(action: StringName) -> void:
	for pressed_now: bool in [true, false]:
		var event := InputEventAction.new()
		event.action = action
		event.pressed = pressed_now
		Input.parse_input_event(event)
		Input.flush_buffered_events()
		await ticks(1)


## Leaves console focus with the leave key, as a person does: Back steps
## back through the screen's levels, so it presses until out (at most
## `presses` times). "" when on foot.
func leave_console(presses := 5) -> String:
	if not has_consoles():
		return "this build has no consoles"
	for i in presses:
		if current_console == null:
			return ""
		await tap_action(&"console_leave")
		await ticks(2)
	return "" if current_console == null else "still at %s" % current_console.name


# --- lookup -----------------------------------------------------------------


## Every interactable in the ship, for the monkey and coverage reports.
func interactables() -> Array[Interactable]:
	var out: Array[Interactable] = []
	var stack: Array[Node] = [main.ship]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is Interactable:
			out.append(node)
		stack.append_array(node.get_children())
	return out
