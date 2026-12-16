class_name PlannerScreen
extends CrtScreen
## The bridge Time & Fuel Planner screen (first part of #73): the time and
## propellant a straight burn-and-brake trip to the destination planet picked
## on the star map would cost, set against the fuel aboard. Updates live as
## the ship flies or the pilot picks another planet.
##
## Owner: nobody; it reads the StarMapScreen's pick, the StarSystem and the
## ShipFlight that boot hands to bind() and changes none of them (CrtScreen
## contract). GDD §3 (Time & Fuel Planner), docs/UX.md §5.6.

## Seconds between refreshes.
const REFRESH_SECONDS := 0.25
## Shown when there is no destination.
const NO_DESTINATION := "NO DESTINATION - PICK ONE ON THE STAR MAP"

## The system whose planets can be picked (null: none).
var system: StarSystem
## The ship whose position, mass and fuel the estimate uses.
var flight: ShipFlight
## The chosen destination planet's index, or -1 for none.
var destination := -1

var _rows: GridContainer
var _empty: Label
var _values: Dictionary = {}  # row key -> value Label
var _refresh_left := 0.0


func _ready() -> void:
	super()
	_empty = add_line(tr(NO_DESTINATION))
	_rows = GridContainer.new()
	_rows.name = "Rows"
	_rows.columns = 2
	_rows.add_theme_constant_override(&"h_separation", 32)
	body.add_child(_rows)
	for key: String in ["DESTINATION", "DISTANCE", "TRAVEL TIME", "FUEL COST", "FUEL ABOARD"]:
		var name_label := add_line(tr(key))
		name_label.reparent(_rows)
		var value := add_line("")
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		value.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		value.reparent(_rows)
		_values[key] = value
	_values["STATUS"] = add_line("")
	refresh()


func _process(delta: float) -> void:
	_refresh_left -= delta
	if _refresh_left <= 0.0:
		_refresh_left = REFRESH_SECONDS
		refresh()


## Plans for `new_system` and `ship_flight`, following the picks of
## `star_map`. Called by boot (ARCHITECTURE §5).
func bind(new_system: StarSystem, ship_flight: ShipFlight, star_map: StarMapScreen) -> void:
	system = new_system
	flight = ship_flight
	if star_map:
		star_map.destination_selected.connect(set_destination)
		destination = star_map.selected_planet
	if is_node_ready():
		refresh()


## Plans the trip to planet `index` (-1: none).
func set_destination(index: int) -> void:
	destination = index
	if is_node_ready():
		refresh()


## Redraws every figure from the ship's state now.
func refresh() -> void:
	if _empty == null:
		return
	var planned := (
		system != null
		and flight != null
		and flight.body != null
		and destination >= 0
		and destination < system.planets.size()
	)
	_empty.visible = not planned
	_rows.visible = planned
	var status: Label = _values["STATUS"]
	status.visible = planned
	if not planned:
		return
	var planet: PlanetData = system.planets[destination]
	var gap := Arrival.gap(flight.body.position, planet)
	var trip := TravelEstimate.estimate(flight.body.model, flight.body.mass(), gap)
	var aboard := flight.body.fuel.amount
	_show("DESTINATION", tr("PLANET %d") % (destination + 1))
	_show("DISTANCE", StarMapScreen.distance_text(gap))
	_show("TRAVEL TIME", time_text(trip.seconds))
	_show("FUEL COST", fuel_text(trip.fuel_kg))
	_show("FUEL ABOARD", fuel_text(aboard))
	var enough := trip.fuel_kg <= aboard
	if Arrival.has_arrived(flight.body.position, flight.body.velocity.length(), planet):
		status.text = tr("ARRIVED AT PLANET %d") % (destination + 1)
		status.add_theme_color_override(&"font_color", token(&"ui_cyan"))
		return
	status.text = tr("FUEL OK") if enough else tr("NOT ENOUGH FUEL")
	status.add_theme_color_override(
		&"font_color", readout_color() if enough else token(&"ui_accent")
	)


## The text of the row `key` (for tests and tools).
func get_value(key: String) -> String:
	return (_values[key] as Label).text if _values.has(key) else ""


## A duration as "M:SS", or "H:MM:SS" from an hour up.
static func time_text(seconds: float) -> String:
	var total := roundi(maxf(seconds, 0.0))
	if total >= 3600:
		return "%d:%02d:%02d" % [total / 3600, (total / 60) % 60, total % 60]
	return "%d:%02d" % [total / 60, total % 60]


## Propellant as "1250 KG".
static func fuel_text(kg: float) -> String:
	return "%d KG" % roundi(maxf(kg, 0.0))


func _show(key: String, text: String) -> void:
	(_values[key] as Label).text = text
