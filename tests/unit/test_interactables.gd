extends GutTest
## Interactables: server-authoritative requests, range checks and each kind
## (press, toggle/breaker, hold, valve, helm).

const FakePlayer := preload("res://tests/unit/fake_player.gd")
const HelmScene := preload("res://scenes/props/helm.tscn")

const BREAKER_SCENE := preload("res://scenes/props/breaker.tscn")

var _player: Node3D


## A stand-in player for peer 1 (solo / host) at the origin.
func before_each() -> void:
	_player = Node3D.new()
	_player.set_script(FakePlayer)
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


func test_breakers_cut_the_drive_and_the_helm_loses_thrust() -> void:
	var grid := PowerGrid.new()
	add_child_autofree(grid)
	var breaker: Breaker = BREAKER_SCENE.instantiate()
	breaker.circuit = load("res://data/ship/circuits/drive.tres")
	breaker.position = Vector3(0.5, 1.0, -1)
	add_child_autofree(breaker)
	var helm: HelmControl = HelmScene.instantiate()
	helm.position = Vector3(0, 0, -1.2)
	add_child_autofree(helm)
	var flight := ShipFlight.new()
	flight.model = load("res://data/ship/flight_model.tres")
	flight.helm = helm
	add_child_autofree(flight)
	# Wired the way Ship wires it (flight doesn't depend on the ship module).
	grid.circuit_changed.connect(
		func(id: StringName, powered: bool) -> void:
			if id == &"drive":
				flight.drive_powered = powered
	)
	await wait_process_frames(2)
	assert_true(grid.is_powered(&"drive"), "breaker starts on")

	helm.request(Interactable.Action.PRIMARY_START)
	assert_eq(helm.get_pilot(), 1, "solo player takes the helm")
	var burn := FlightInput.new()
	burn.thrust = Vector3(0, 0, 1)
	helm.server_set_input(1, burn)
	flight.tick(1.0 / 60.0)
	assert_gt(flight.body.forward_speed(), 0.0, "thrust with power")

	breaker.request(Interactable.Action.PRIMARY_START)
	assert_false(grid.is_powered(&"drive"), "breaker off cuts the circuit")
	var speed := flight.body.forward_speed()
	flight.tick(1.0 / 60.0)
	assert_eq(flight.body.forward_speed(), speed, "no power, no thrust: the ship coasts")
	assert_false(flight.body.can_thrust())


func test_helm_has_one_pilot_at_a_time() -> void:
	var helm: HelmControl = HelmScene.instantiate()
	helm.position = Vector3(0, 0, -1.2)
	add_child_autofree(helm)
	var other := Node3D.new()
	other.set_script(FakePlayer)
	other.peer_id = 2
	add_child_autofree(other)
	await wait_process_frames(1)
	watch_signals(helm)
	helm._server_receive(Interactable.Action.PRIMARY_START, 2)
	assert_eq(helm.get_pilot(), 2, "peer 2 takes the helm")
	helm.request(Interactable.Action.PRIMARY_START)
	assert_eq(helm.get_pilot(), 2, "peer 1 can't take it while it is crewed")
	var steer := FlightInput.new()
	steer.rotate = Vector3(1, 0, 0)
	helm.server_set_input(1, steer)
	assert_eq(helm.take_pilot_input().rotate, Vector3.ZERO, "only the pilot's input counts")
	helm.server_set_input(2, steer)
	assert_eq(helm.take_pilot_input().rotate, Vector3(1, 0, 0))
	helm._server_receive(Interactable.Action.PRIMARY_START, 2)
	assert_eq(helm.get_pilot(), 0, "pilot lets go")
	assert_eq(helm.take_pilot_input().rotate, Vector3.ZERO, "nobody flies, no input")
	assert_signal_emit_count(helm, "pilot_changed", 2)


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


func test_power_grid_skips_what_it_cannot_use() -> void:
	# A breaker with no circuit and a non-lamp in the consumers group are
	# skipped (each with a push_warning), never counted or crashed on.
	var grid := PowerGrid.new()
	add_child_autofree(grid)
	var loose: Breaker = BREAKER_SCENE.instantiate()
	loose.position = Vector3(0, 1.0, -1)
	add_child_autofree(loose)
	var stranger := Node3D.new()
	stranger.add_to_group(PowerGrid.CONSUMERS_GROUP)
	add_child_autofree(stranger)
	await wait_process_frames(2)
	assert_false(grid.get_breakers().has(loose), "a breaker without a circuit is ignored")
	grid.refresh()
	assert_false(grid.is_powered(&""), "and powers nothing")
