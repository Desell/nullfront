class_name StarChart
extends Control
## Top-down chart of a star system for the star map screen: the star, each
## planet on its orbit, the anomalies and the ship, drawn flat in the CRT
## style (docs/UX.md §5.6). Up on the chart is -Z, the way the ship faced
## when it arrived; the chart is framed once per system on the arrival
## point and every body, and a ship outside that frame is pinned to its edge.
##
## Nothing is scanned yet (#74), so planets and anomalies are outlines
## (BRANDING: outline = unknown), and planets differ by shape and number,
## not colour alone.
##
## Owner: nobody; it draws what StarMapScreen gives it and owns no state.
## GDD §3 (Bridge: system star map), docs/UX.md §5.6.

## Space kept free inside the control's edge, in pixels.
const MARGIN := 26.0
## Half-size of the star mark, in pixels.
const STAR_SIZE := 15.0
## Half-size of a planet mark, in pixels.
const PLANET_SIZE := 12.0
## Half-size of an anomaly mark, in pixels.
const ANOMALY_SIZE := 6.0
## Length of the ship chevron, in pixels.
const SHIP_SIZE := 18.0
## Outline width of marks, in pixels.
const LINE_WIDTH := 2.0
## Orbit line width, in pixels.
const ORBIT_WIDTH := 1.0
## Points per drawn orbit.
const ORBIT_POINTS := 72
## Label text size, in pixels.
const LABEL_FONT_SIZE := 22
## Gap between a mark and its label, in pixels.
const LABEL_GAP := 6.0
## Corners of each planet's mark, by planet index (wraps): shape, not
## colour, tells the planets apart (UX §5.6).
const PLANET_SIDES: PackedInt32Array = [4, 3, 5, 6]

## The system drawn (null: an empty chart).
var system: StarSystem
## Index of the destination planet, drawn bracketed (-1: none).
var selected_planet := -1
## True once the ship has arrived at the destination: its ring is filled.
var arrived := false
## Ship position in universe space, in metres.
var ship_position := Vector3.ZERO
## Ship forward direction in universe space.
var ship_forward := Vector3.FORWARD
## Font for labels (set by the screen; null uses the theme's).
var font: Font
## Colours: star, planets, anomalies, orbits, the ship.
var star_color := Color.ORANGE
var body_color := Color.GREEN
var anomaly_color := Color.CYAN
var orbit_color := Color.DARK_CYAN
var ship_color := Color.WHITE

var _center := Vector2.ZERO  # chart centre in universe (x, z), metres
var _extent := 1.0  # metres from the centre to the nearest chart edge


## Draws `value` (null: nothing) and frames the chart on it.
func set_system(value: StarSystem) -> void:
	system = value
	_frame()
	queue_redraw()


## Moves the ship mark.
func set_ship(position_m: Vector3, forward: Vector3) -> void:
	ship_position = position_m
	ship_forward = forward
	queue_redraw()


## Chart pixel of a universe-space point (top-down: x right, -z up).
func to_chart(point: Vector3) -> Vector2:
	return size / 2.0 + (Vector2(point.x, point.z) - _center) * _pixels_per_metre()


func _draw() -> void:
	if system == null:
		return
	var label_font := font if font else get_theme_default_font()
	var star := to_chart(system.star_position)
	for planet: PlanetData in system.planets:
		var radius := (to_chart(planet.position) - star).length()
		draw_arc(star, radius, 0.0, TAU, ORBIT_POINTS, orbit_color, ORBIT_WIDTH, true)
	draw_colored_polygon(_polygon(star, STAR_SIZE, 8, 0.0), star_color)
	_label(label_font, star, STAR_SIZE, tr("STAR"), star_color)
	for anomaly: AnomalyData in system.anomalies:
		var at := to_chart(anomaly.position)
		_outline(_polygon(at, ANOMALY_SIZE, 4, 0.0), anomaly_color)
	for i: int in system.planets.size():
		var at := to_chart(system.planets[i].position)
		var sides := PLANET_SIDES[i % PLANET_SIDES.size()]
		_outline(_polygon(at, PLANET_SIZE, sides, -PI / 2.0), body_color)
		_label(label_font, at, PLANET_SIZE, str(i + 1), body_color)
		if i == selected_planet:
			draw_colored_polygon(_polygon(at, PLANET_SIZE * 0.5, sides, -PI / 2.0), body_color)
			draw_arc(at, PLANET_SIZE * 1.7, 0.0, TAU, 32, ship_color, LINE_WIDTH * 1.5, true)
			if arrived:
				draw_arc(at, PLANET_SIZE * 2.2, 0.0, TAU, 32, star_color, LINE_WIDTH * 2.0, true)
	_draw_ship(label_font)


func _draw_ship(label_font: Font) -> void:
	var inner := Rect2(Vector2.ZERO, size).grow(-MARGIN / 2.0)
	var at := to_chart(ship_position)
	at = Vector2(
		clampf(at.x, inner.position.x, inner.end.x), clampf(at.y, inner.position.y, inner.end.y)
	)
	var heading := Vector2(ship_forward.x, ship_forward.z)
	heading = heading.normalized() if heading.length() > 0.001 else Vector2.UP
	var side := heading.orthogonal()
	var tip := at + heading * SHIP_SIZE * 0.6
	var tail := at - heading * SHIP_SIZE * 0.4
	var points := PackedVector2Array(
		[
			tip,
			tail + side * SHIP_SIZE * 0.4,
			at - heading * SHIP_SIZE * 0.15,
			tail - side * SHIP_SIZE * 0.4
		]
	)
	draw_colored_polygon(points, ship_color)
	_label(label_font, at, SHIP_SIZE * 0.5, tr("SHIP"), ship_color)


func _outline(points: PackedVector2Array, color: Color) -> void:
	var closed := points.duplicate()
	closed.append(points[0])
	draw_polyline(closed, color, LINE_WIDTH, true)


func _label(label_font: Font, at: Vector2, mark_size: float, text: String, color: Color) -> void:
	var where := at + Vector2(mark_size + LABEL_GAP, LABEL_FONT_SIZE * 0.35)
	draw_string(label_font, where, text, HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_FONT_SIZE, color)


## A regular polygon: `sides` corners on a circle, the first at `start`.
func _polygon(at: Vector2, radius: float, sides: int, start: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i: int in sides:
		var angle := start + TAU * i / sides
		points.append(at + Vector2(cos(angle), sin(angle)) * radius)
	return points


## Frames the chart on the arrival point (the origin) and every body.
func _frame() -> void:
	if system == null:
		_center = Vector2.ZERO
		_extent = 1.0
		return
	var bounds := Rect2(Vector2.ZERO, Vector2.ZERO)
	bounds = bounds.expand(_flat(system.star_position))
	for planet: PlanetData in system.planets:
		bounds = bounds.expand(_flat(planet.position))
	for anomaly: AnomalyData in system.anomalies:
		bounds = bounds.expand(_flat(anomaly.position))
	_center = bounds.get_center()
	_extent = maxf(maxf(bounds.size.x, bounds.size.y) / 2.0, 1.0)


func _pixels_per_metre() -> float:
	return maxf(minf(size.x, size.y) / 2.0 - MARGIN, 1.0) / _extent


func _flat(point: Vector3) -> Vector2:
	return Vector2(point.x, point.z)
