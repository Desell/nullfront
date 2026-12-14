extends GutTest
## Interactables: server-authoritative requests, range checks and each kind
## (press, toggle/breaker, hold, valve, drive lever).

const BREAKER_SCENE := preload("res://scenes/props/breaker.tscn")

var _player: Node3D


## A stand-in player for peer 1 (solo / host) at the origin.
func before_each() -> void:
	_player = Node3D.new()
	_player.set_script(load("res://tests/unit/fake_player.gd"))
	add_child_autofree(_player)


func _make(script_path: String, at := Vector3(0, 1.6, -1)) -> Interactable:
	var node: Interactable = load(script_path).new()
	node.position = at
	add_child_autofree(node)
	return node


func test_toggle_flips_on_press_and_tells_listeners() -> void:
	var toggle := _make("res://systems/interaction/toggle_interactable.gd") as ToggleInteractable
	watch_signals(toggle)
	assert_false(toggle.is_on())
	toggle.request(Interactable.Action.PRIMARY_START)
	assert_true(toggle.is_on(), "first press turns it on")
	toggle.request(Interactable.Action.PRIMARY_END)
	toggle.request(Interactable.Action.PRIMARY_START)
	assert_false(toggle.is_on(), "second press turns it off")
	assert_signal_emit_count(toggle, "toggled", 2)


func test_requests_from_out_of_range_are_ignored() -> void:
	var toggle := (
		_make("res://systems/interaction/toggle_interactable.gd", Vector3(0, 1.6, -10))
		as ToggleInteractable
	)
	toggle.request(Interactable.Action.PRIMARY_START)
	assert_false(toggle.is_on(), "the server refuses a player 10 m away")


func test_requests_from_unknown_peers_are_ignored() -> void:
	var toggle := _make("res://systems/interaction/toggle_interactable.gd") as ToggleInteractable
	toggle._server_receive(Interactable.Action.PRIMARY_START, 7)
	assert_false(toggle.is_on(), "peer 7 has no player, so nothing happens")


func test_disabled_interactable_does_nothing() -> void:
	var toggle := _make("res://systems/interaction/toggle_interactable.gd") as ToggleInteractable
	toggle.enabled = false
	toggle.request(Interactable.Action.PRIMARY_START)
	assert_false(toggle.is_on())


func test_press_button_counts_presses() -> void:
	var button := _make("res://systems/interaction/press_interactable.gd") as PressInteractable
	watch_signals(button)
	button.request(Interactable.Action.PRIMARY_START)
	button.request(Interactable.Action.PRIMARY_START)
	assert_eq(int(button.state["presses"]), 2)
	assert_signal_emit_count(button, "pressed", 2)
	assert_signal_emitted_with_parameters(button, "pressed", [1])


func test_hold_completes_only_after_hold_time() -> void:
	var hold := _make("res://systems/interaction/hold_interactable.gd") as HoldInteractable
	hold.hold_time = 0.25
	hold.request(Interactable.Action.PRIMARY_START)
	assert_true(bool(hold.state["holding"]))
	assert_false(hold.is_on())
	await wait_seconds(0.4)
	assert_true(hold.is_on(), "held long enough, it flips")
	assert_false(bool(hold.state["holding"]))


func test_hold_released_early_does_not_flip() -> void:
	var hold := _make("res://systems/interaction/hold_interactable.gd") as HoldInteractable
	hold.hold_time = 0.5
	hold.request(Interactable.Action.PRIMARY_START)
	await wait_seconds(0.2)
	hold.request(Interactable.Action.PRIMARY_END)
	await wait_seconds(0.5)
	assert_false(hold.is_on(), "let go before the bar filled")
	assert_eq(hold.get_hold_progress(), -1.0, "no bar after letting go")


func test_hold_stops_when_player_walks_away() -> void:
	var hold := _make("res://systems/interaction/hold_interactable.gd") as HoldInteractable
	hold.hold_time = 0.3
	hold.request(Interactable.Action.PRIMARY_START)
	_player.position = Vector3(0, 0, 20)
	await wait_seconds(0.5)
	assert_false(hold.is_on())
	assert_false(bool(hold.state["holding"]))


func test_valve_opens_while_held_and_closes_with_alt() -> void:
	var valve := _make("res://systems/interaction/valve_interactable.gd") as ValveInteractable
	valve.turn_rate = 2.0
	valve.request(Interactable.Action.PRIMARY_START)
	await wait_seconds(0.25)
	valve.request(Interactable.Action.PRIMARY_END)
	var opened := valve.get_opening()
	assert_between(opened, 0.2, 0.9, "turned part way open")
	await wait_seconds(0.2)
	assert_eq(valve.get_opening(), opened, "stays put once let go")
	valve.request(Interactable.Action.ALT_START)
	await wait_seconds(0.8)
	assert_eq(valve.get_opening(), 0.0, "closes fully and clamps at 0")


func test_breakers_drive_the_power_grid_and_the_lever() -> void:
	var grid := PowerGrid.new()
	add_child_autofree(grid)
	var breaker: Breaker = BREAKER_SCENE.instantiate()
	breaker.circuit = load("res://data/ship/circuits/drive.tres")
	breaker.position = Vector3(0.5, 1.0, -1)
	add_child_autofree(breaker)
	var lever: DriveLever = load("res://scenes/props/drive_lever.tscn").instantiate()
	lever.power_grid = grid
	lever.position = Vector3(-0.5, 0.0, -1)
	add_child_autofree(lever)
	await wait_process_frames(2)
	assert_true(grid.is_powered(&"drive"), "breaker starts on")

	lever.request(Interactable.Action.PRIMARY_START)
	assert_true(lever.is_on(), "lever engages with power")

	breaker.request(Interactable.Action.PRIMARY_START)
	assert_false(grid.is_powered(&"drive"), "breaker off cuts the circuit")
	assert_false(lever.is_on(), "losing power drops the lever out")

	watch_signals(lever)
	lever.request(Interactable.Action.PRIMARY_START)
	assert_false(lever.is_on(), "no power, no drive")
	assert_signal_emitted(lever, "refused")


func test_circuit_lights_follow_their_breaker() -> void:
	var grid := PowerGrid.new()
	add_child_autofree(grid)
	var breaker: Breaker = BREAKER_SCENE.instantiate()
	breaker.circuit = load("res://data/ship/circuits/lights_galley.tres")
	breaker.position = Vector3(0, 1.0, -1)
	add_child_autofree(breaker)
	var lamp: Node3D = add_child_autofree(load("res://scenes/props/cage_lamp.tscn").instantiate())
	var light: CircuitLight = lamp.get_node("Light")
	light.circuit_id = &"lights_galley"
	await wait_process_frames(2)
	assert_true(light.visible)
	breaker.request(Interactable.Action.PRIMARY_START)
	assert_false(light.visible, "lamp goes dark with its breaker")
	assert_false(light.bulb.visible, "and so does its bulb")


func test_state_changes_are_server_only() -> void:
	var toggle := _make("res://systems/interaction/toggle_interactable.gd") as ToggleInteractable
	assert_eq(toggle.get_multiplayer_authority(), 1, "the server owns every interactable")
