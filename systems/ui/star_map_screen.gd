class_name StarMapScreen
extends CrtScreen
## The bridge star map screen (first part of #72): a top-down chart of the
## current star system with the ship on it, and how far the ship is from
## the star and each planet, live while it flies. Distances are to the
## body's surface, the gap the pilot has left to close.
##
## Its time and fuel cost, scan state and the
## jump are still to come (#72, #74, #76); until scans exist every body is
## shown unscanned.
##
## The pilot picks a destination planet with the numbered buttons under the
## chart; it is marked on the chart and announced by destination_selected so
## the exterior can label the same planet (SystemBodies).
##
## Owner: nobody; it draws the StarSystem and ShipFlight that boot hands
## to bind() and changes neither (CrtScreen contract). GDD §3 (Bridge:
## system star map), docs/UX.md §5.6.

## Emitted when the pilot picks a destination planet (index into
## system.planets) or clears it (-1).
signal destination_selected(index: int)

## Seconds between distance refreshes.
const REFRESH_SECONDS := 0.25
## Width of the distance list, in pixels.
const LIST_WIDTH := 300.0
## Shown when there is no system to chart.
const NO_DATA := "NO CHART DATA"

## The system charted (null: none).
var system: StarSystem
## Where the ship is (null: no ship mark, no distances).
var flight: ShipFlight

## The chosen destination planet's index, or -1 for none.
var selected_planet := -1

var _chart: StarChart
var _picker: HBoxContainer
var _destination: Label
var _list: GridContainer
var _empty: Label
var _distances: Array[Label] = []  # star first, then planets in order
var _refresh_left := 0.0


func _ready() -> void:
	super()
	var row := HBoxContainer.new()
	row.name = "Map"
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override(&"separation", 24)
	body.add_child(row)
	_chart = StarChart.new()
	_chart.name = "Chart"
	_chart.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_chart.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_chart.font = readout_font()
	_chart.star_color = token(&"ui_accent")
	_chart.body_color = readout_color()
	_chart.anomaly_color = token(&"ui_cyan")
	_chart.orbit_color = token(&"ui_cyan_dim")
	_chart.ship_color = token(&"ui_text")
	row.add_child(_chart)
	_list = GridContainer.new()
	_list.name = "Distances"
	_list.columns = 2
	_list.custom_minimum_size = Vector2(LIST_WIDTH, 0)
	_list.add_theme_constant_override(&"h_separation", 18)
	row.add_child(_list)
	_destination = add_line("")
	_picker = HBoxContainer.new()
	_picker.name = "Picker"
	_picker.add_theme_constant_override(&"separation", 12)
	body.add_child(_picker)
	_empty = add_line(tr(NO_DATA))
	_rebuild()


func _process(delta: float) -> void:
	_refresh_left -= delta
	if _refresh_left <= 0.0:
		_refresh_left = REFRESH_SECONDS
		refresh()


## Charts `new_system` (null: NO CHART DATA) with the ship `ship_flight`
## flies. Called by boot (ARCHITECTURE §5).
func bind(new_system: StarSystem, ship_flight: ShipFlight) -> void:
	system = new_system
	flight = ship_flight
	if is_node_ready():
		_rebuild()


## Picks planet `index` as the destination (-1 clears it; out of range is
## refused) and tells listeners.
func select_planet(index: int) -> void:
	if system == null or index < -1 or index >= system.planets.size():
		push_error("StarMapScreen: no planet %d to select" % index)
		return
	selected_planet = index
	_chart.selected_planet = index
	_chart.arrived = false
	_chart.queue_redraw()
	_show_destination(flight.body.position if flight and flight.body else Vector3.ZERO)
	destination_selected.emit(index)


## The destination buttons' captions, in order (for tests and tools).
func get_picker_texts() -> PackedStringArray:
	var texts := PackedStringArray()
	for button: Node in _picker.get_children():
		texts.append((button as Button).text)
	return texts


## Updates the ship mark and every distance from the ship's pose now.
func refresh() -> void:
	if system == null or _chart == null:
		return
	var at := Vector3.ZERO
	var forward := Vector3.FORWARD
	if flight and flight.body:
		at = flight.body.position
		forward = flight.body.orientation * Vector3.FORWARD
	_chart.set_ship(at, forward)
	var gaps: Array[float] = [at.distance_to(system.star_position) - system.star_radius_m]
	for planet: PlanetData in system.planets:
		gaps.append(at.distance_to(planet.position) - planet.radius_m)
	for i: int in mini(gaps.size(), _distances.size()):
		_distances[i].text = distance_text(gaps[i])
	_show_destination(at)


## Writes the destination line: the pick, or ARRIVED once the ship is there.
func _show_destination(at: Vector3) -> void:
	if selected_planet < 0:
		_destination.text = tr("DESTINATION: NONE")
		return
	var speed := flight.body.velocity.length() if flight and flight.body else 0.0
	var arrived := Arrival.has_arrived(at, speed, system.planets[selected_planet])
	_destination.text = (
		(tr("ARRIVED: PLANET %d") if arrived else tr("DESTINATION: PLANET %d"))
		% (selected_planet + 1)
	)
	if _chart.arrived != arrived:
		_chart.arrived = arrived
		_chart.queue_redraw()


## A distance as the screens write it: "850 M", "42.5 KM", "128 KM".
static func distance_text(metres: float) -> String:
	var m := maxf(metres, 0.0)
	if m < 1000.0:
		return "%d M" % roundi(m)
	if m < 100000.0:
		return "%.1f KM" % (m / 1000.0)
	return "%d KM" % roundi(m / 1000.0)


## Each row of the distance list as "NAME|DISTANCE" (for tests and tools).
func get_rows() -> PackedStringArray:
	var rows := PackedStringArray()
	var cells := _list.get_children() if _list else []
	for i: int in range(0, cells.size() - 1, 2):
		rows.append("%s|%s" % [(cells[i] as Label).text, (cells[i + 1] as Label).text])
	return rows


func _rebuild() -> void:
	for child: Node in _list.get_children():
		_list.remove_child(child)
		child.queue_free()
	_distances.clear()
	for button: Node in _picker.get_children():
		_picker.remove_child(button)
		button.queue_free()
	selected_planet = -1
	_chart.selected_planet = -1
	_destination.text = tr("DESTINATION: NONE")
	var charted := system != null
	_empty.visible = not charted
	_destination.visible = charted
	_chart.get_parent().visible = charted
	_chart.set_system(system)
	if not charted:
		return
	_add_row(tr("STAR"), token(&"ui_accent"), true)
	for i: int in system.planets.size():
		_add_row(tr("PLANET %d") % (i + 1), readout_color(), true)
	for i: int in system.planets.size():
		_add_pick(str(i + 1), i)
	_add_pick(tr("CLEAR"), -1)
	_add_row(tr("ANOMALIES"), token(&"ui_cyan"), false).text = str(system.anomalies.size())
	refresh()


## Adds a list row; returns its value label (a distance when `distance`).
func _add_row(row_name: String, color: Color, distance: bool) -> Label:
	var name_label := add_line(row_name)
	name_label.add_theme_color_override(&"font_color", color)
	name_label.reparent(_list)
	var value := add_line("")
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	value.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	value.reparent(_list)
	if distance:
		_distances.append(value)
	return value


## Adds a destination button that selects planet `index`.
func _add_pick(caption: String, index: int) -> void:
	var pick := add_button(caption)
	pick.reparent(_picker)
	pick.pressed.connect(select_planet.bind(index))
