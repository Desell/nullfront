@tool
class_name ShipHull
extends Node3D
## The ship's outer shell: a faceted, chunky starship silhouette (GDD
## Appendix A, docs/art/06-ship-in-flight.png) built around the interior.
##
## Visual only. No collision, no gameplay values: the interior, collision,
## room volumes and flight all live elsewhere, so this node can be swapped for
## a modelled hull (a .glb with the same part names) without touching them.
## Parts are looked up by name in PART_NAMES. Backfaces are culled, so from
## inside the ship the hull is invisible and the windows still show space.
##
## Ship space: -Z is the bow, +Z the stern, Y up. Built when the scene loads
## and never saved into the .tscn.

const PART_NAMES: PackedStringArray = [
	"Hull", "Canopy", "Nacelles", "Fins", "Engines", "Greebles", "Glow"
]
## Hull cross-sections from bow to stern: [z, half width, bottom y, top y,
## chamfer]. The interior (data/ship/ship_layout.tres) fits inside them.
const SECTIONS: Array[Array] = [
	[-37.0, 1.8, 0.8, 2.8, 0.5],
	[-32.0, 3.4, 0.2, 3.6, 0.9],
	[-27.0, 4.6, -0.3, 4.3, 1.2],
	[-21.5, 6.0, -0.7, 4.7, 1.4],
	[-13.0, 6.4, -0.8, 4.6, 1.5],
	[-12.9, 6.9, -0.8, 4.6, 1.5],
	[3.0, 6.9, -0.8, 4.9, 1.5],
	[3.1, 6.6, -0.8, 5.2, 1.5],
	[14.0, 6.6, -0.8, 5.2, 1.5],
	[14.1, 6.9, -0.8, 7.2, 1.5],
	[29.0, 6.9, -0.8, 7.2, 1.5],
	[34.0, 5.2, 0.0, 6.2, 1.5],
]
const NACELLE_X := 11.0
const NACELLE_Y := 2.4
const NACELLE_RADIUS := 2.4
const NACELLE_Z0 := 4.0
const NACELLE_Z1 := 38.0

var _st: Dictionary = {}  # palette entry -> SurfaceTool
var _centers: Dictionary = {}


func _ready() -> void:
	rebuild()


## Names of the parts a replacement hull model must provide.
static func part_names() -> PackedStringArray:
	return PART_NAMES


func get_part(part_name: String) -> MeshInstance3D:
	return get_node_or_null(part_name) as MeshInstance3D


func rebuild() -> void:
	for child: Node in get_children():
		remove_child(child)
		child.queue_free()
	_build_hull()
	_build_canopy()
	_build_nacelles()
	_build_fins()
	_build_engines()
	_build_greebles()
	_build_glow()


# --- Parts -------------------------------------------------------------------


func _build_hull() -> void:
	_begin()
	# Main hull, two-tone: grey body with an olive dorsal band and dark keel.
	_loft(_rings(SECTIONS), "metal_grey")
	# Keel and spine plates.
	_box(Vector3(0, -1.1, 0), Vector3(4.0, 0.7, 54.0), "gunmetal")
	_box(Vector3(0, 5.5, -2.0), Vector3(3.2, 0.5, 14.0), "olive_khaki")
	_box(Vector3(0, 7.5, 21.0), Vector3(5.6, 0.5, 14.0), "olive_khaki")
	# Dark panel bands wrapping the hull at each module join.
	for z: float in [-13.0, 3.05, 14.05, 24.0, -23.0]:
		var top := 4.6 if z < 3.0 else (5.2 if z < 14.0 else 7.2)
		var half := 6.4 if z < -13.0 else (6.9 if z < 14.0 or z > 14.0 else 6.9)
		_box(
			Vector3(0, (top - 0.8) / 2.0, z), Vector3(half * 2.0 + 0.2, top + 0.9, 0.5), "gunmetal"
		)
	# Amber accent panels and hazard blocks on the flanks.
	for sx: float in [-1.0, 1.0]:
		for z: float in [-8.0, 8.0, 20.0, 26.0]:
			_box(Vector3(sx * 6.98, 1.8, z), Vector3(0.2, 1.6, 2.4), "amber")
		_hazard(Vector3(sx * 6.99, 0.0, -17.0), Vector3(0.2, 0.7, 6.0), 0, 8)
	# Armoured blisters over the coolant crawlway annex (both sides for symmetry).
	for sx: float in [-1.0, 1.0]:
		_box(Vector3(sx * 8.1, 0.6, 9.0), Vector3(3.6, 2.4, 3.2), "gunmetal")
		_box(Vector3(sx * 8.1, 1.9, 9.0), Vector3(3.0, 0.3, 2.6), "hazard_yellow")
	# Bow armour wedge and ram prow.
	_loft(
		_rings(
			[
				[-40.5, 0.5, 1.2, 2.4, 0.2],
				[-37.0, 1.4, 0.8, 2.8, 0.4],
				[-33.0, 2.0, 0.4, 3.0, 0.6],
			]
		),
		"gunmetal"
	)
	_commit("Hull")


func _build_canopy() -> void:
	_begin()
	# Raised bridge block with a glazed front over the helm.
	var sections: Array[Array] = [
		[-31.0, 1.4, 3.4, 4.2, 0.4],
		[-27.0, 3.6, 4.0, 5.9, 0.9],
		[-18.0, 4.2, 4.5, 6.3, 1.0],
		[-13.0, 4.4, 4.5, 5.6, 0.8],
	]
	_loft(_rings(sections), "gunmetal")
	# Glass: angled wraparound panes (teal, faintly lit) on the canopy front.
	_loft(
		_rings(
			[
				[-30.5, 1.5, 3.8, 4.45, 0.2],
				[-26.5, 3.75, 4.1, 6.1, 0.8],
				[-21.0, 4.3, 4.6, 6.45, 0.9],
			]
		),
		"teal_glow"
	)
	_commit("Canopy")


func _build_nacelles() -> void:
	_begin()
	for sx: float in [-1.0, 1.0]:
		var cx := sx * NACELLE_X
		# Pylons tying the nacelle to the hull.
		_box(Vector3(sx * 8.7, NACELLE_Y, 14.0), Vector3(4.4, 1.2, 14.0), "gunmetal")
		_box(Vector3(sx * 8.4, NACELLE_Y + 1.6, 8.0), Vector3(3.8, 0.5, 6.0), "metal_grey")
		# Body: blunt intake cone, long barrel, stepped stern.
		var rings: Array = [
			_round(NACELLE_Z0 - 4.0, cx, NACELLE_Y, NACELLE_RADIUS * 0.45),
			_round(NACELLE_Z0, cx, NACELLE_Y, NACELLE_RADIUS * 0.95),
			_round(NACELLE_Z0 + 2.0, cx, NACELLE_Y, NACELLE_RADIUS),
			_round(NACELLE_Z1 - 7.0, cx, NACELLE_Y, NACELLE_RADIUS),
			_round(NACELLE_Z1 - 6.9, cx, NACELLE_Y, NACELLE_RADIUS * 1.12),
			_round(NACELLE_Z1 - 2.0, cx, NACELLE_Y, NACELLE_RADIUS * 1.12),
			_round(NACELLE_Z1, cx, NACELLE_Y, NACELLE_RADIUS * 0.85),
		]
		_loft(rings, "metal_grey")
		# Intake nose in dark metal and amber ring.
		_loft(
			[
				_round(NACELLE_Z0 - 5.0, cx, NACELLE_Y, NACELLE_RADIUS * 0.25),
				_round(NACELLE_Z0 - 4.0, cx, NACELLE_Y, NACELLE_RADIUS * 0.5)
			],
			"gunmetal"
		)
		# Hazard-striped rings and armour plates along the barrel.
		for z: float in [12.0, 22.0]:
			_hazard(Vector3(cx, NACELLE_Y + NACELLE_RADIUS * 0.98, z), Vector3(1.6, 0.2, 2.2), 1, 4)
		for z: float in [9.0, 17.0, 25.0]:
			_box(
				Vector3(cx, NACELLE_Y + NACELLE_RADIUS + 0.1, z),
				Vector3(1.8, 0.3, 4.0),
				"olive_khaki"
			)
			_box(
				Vector3(cx + sx * (NACELLE_RADIUS + 0.1), NACELLE_Y, z),
				Vector3(0.3, 1.2, 4.0),
				"amber"
			)
	_commit("Nacelles")


func _build_fins() -> void:
	_begin()
	for sx: float in [-1.0, 1.0]:
		var cx := sx * NACELLE_X
		var top := NACELLE_Y + NACELLE_RADIUS
		# Swept fin on top of each nacelle.
		_plate_x(
			cx - 0.2,
			0.4,
			[
				Vector2(22.0, top - 0.2),
				Vector2(37.0, top - 0.2),
				Vector2(40.5, top + 5.5),
				Vector2(33.0, top + 5.5)
			],
			"olive_khaki"
		)
		# Stub wing outboard, swept back.
		_plate_y(
			NACELLE_Y - 0.2,
			0.4,
			[
				Vector2(cx + sx * 1.8, NACELLE_Z0 + 6.0),
				Vector2(cx + sx * 1.8, NACELLE_Z0 + 20.0),
				Vector2(cx + sx * 7.5, NACELLE_Z0 + 22.0),
				Vector2(cx + sx * 7.5, NACELLE_Z0 + 14.0),
			],
			"gunmetal"
		)
		# Twin dorsal tail fins on the cargo block.
		_plate_x(
			sx * 3.0 - 0.2,
			0.4,
			[Vector2(18.0, 7.2), Vector2(31.0, 7.2), Vector2(34.0, 11.5), Vector2(27.0, 11.5)],
			"metal_grey"
		)
	_commit("Fins")


func _build_engines() -> void:
	_begin()
	# Main stern engine bank: three big bells on the stern face.
	for x: float in [-3.4, 0.0, 3.4]:
		_loft(
			[
				_round(33.5, x, 3.0, 1.4),
				_round(35.0, x, 3.0, 1.6),
				_round(36.5, x, 3.0, 2.0),
			],
			"gunmetal"
		)
		_loft([_round(36.5, x, 3.0, 1.7), _round(36.7, x, 3.0, 1.5)], "amber_glow")
	# Nacelle nozzles.
	for sx: float in [-1.0, 1.0]:
		var cx := sx * NACELLE_X
		_loft(
			[
				_round(NACELLE_Z1 - 0.5, cx, NACELLE_Y, NACELLE_RADIUS * 0.9),
				_round(NACELLE_Z1 + 1.6, cx, NACELLE_Y, NACELLE_RADIUS * 1.25),
			],
			"gunmetal"
		)
		_loft(
			[
				_round(NACELLE_Z1 + 1.6, cx, NACELLE_Y, NACELLE_RADIUS * 1.0),
				_round(NACELLE_Z1 + 1.9, cx, NACELLE_Y, NACELLE_RADIUS * 0.9),
			],
			"amber_glow"
		)
	_commit("Engines")


func _build_greebles() -> void:
	_begin()
	# Sensor mast and dish at the bow.
	_box(Vector3(0, 6.9, -22.0), Vector3(0.2, 1.4, 0.2), "gunmetal")
	_box(Vector3(0, 7.7, -22.0), Vector3(1.4, 0.3, 1.0), "metal_grey")
	_box(Vector3(2.4, 6.8, -16.0), Vector3(0.15, 1.6, 0.15), "gunmetal")
	_box(Vector3(-2.4, 6.5, -16.0), Vector3(0.15, 1.0, 0.15), "gunmetal")
	# Dorsal vents and armour plates along the spine.
	for i: int in 6:
		var z := -10.0 + i * 4.0
		_box(Vector3(-2.2, 5.1, z), Vector3(1.8, 0.25, 2.4), "gunmetal")
		_box(Vector3(2.2, 5.1, z), Vector3(1.8, 0.25, 2.4), "olive_khaki")
	# Cargo block: top plates and the aft cargo ramp outline.
	for i: int in 4:
		var z := 16.0 + i * 3.4
		_box(Vector3(-3.8, 7.35, z), Vector3(1.8, 0.3, 2.6), "gunmetal")
		_box(Vector3(3.8, 7.35, z), Vector3(1.8, 0.3, 2.6), "gunmetal")
	_hazard(Vector3(0, 1.0, 34.3), Vector3(6.0, 0.7, 0.3), 2, 10)
	# Landing skids under the hull.
	for sx: float in [-1.0, 1.0]:
		_box(Vector3(sx * 4.0, -1.6, 22.0), Vector3(0.6, 1.0, 5.0), "gunmetal")
		_box(Vector3(sx * 4.0, -2.2, 22.0), Vector3(1.4, 0.3, 7.0), "hazard_black")
		_box(Vector3(sx * 4.0, -1.6, -10.0), Vector3(0.6, 1.0, 5.0), "gunmetal")
		_box(Vector3(sx * 4.0, -2.2, -10.0), Vector3(1.4, 0.3, 7.0), "hazard_black")
	# Floodlight housings on the bow flanks.
	for sx: float in [-1.0, 1.0]:
		_box(Vector3(sx * 5.4, 1.2, -25.0), Vector3(0.7, 0.7, 1.0), "gunmetal")
	_commit("Greebles")


func _build_glow() -> void:
	_begin()
	# Lit parts: floodlight lenses, nav lights and engine strips.
	for sx: float in [-1.0, 1.0]:
		_box(Vector3(sx * 5.4, 1.2, -25.6), Vector3(0.5, 0.5, 0.15), "amber_glow")
		_box(
			Vector3(sx * (NACELLE_X + 7.1), NACELLE_Y - 0.4, NACELLE_Z0 + 10.5),
			Vector3(0.3, 0.3, 0.3),
			"alert_red" if sx < 0 else "teal_glow"
		)
		_box(
			Vector3(sx * (NACELLE_X + NACELLE_RADIUS + 0.3), NACELLE_Y, 36.0),
			Vector3(0.1, 0.5, 3.0),
			"teal_glow"
		)
		_box(Vector3(sx * 3.2, 6.4, -22.0), Vector3(0.6, 0.2, 2.0), "teal_glow")
	_commit("Glow")


# --- Mesh helpers ------------------------------------------------------------


func _begin() -> void:
	_st.clear()
	_centers.clear()


## Octagonal ring (4 points when the chamfer is 0), wound around the Z axis.
func _ring(z: float, half_w: float, y0: float, y1: float, ch: float) -> Array[Vector3]:
	var ring: Array[Vector3] = []
	if ch < 0.01:
		ring.assign(
			[
				Vector3(-half_w, y1, z),
				Vector3(half_w, y1, z),
				Vector3(half_w, y0, z),
				Vector3(-half_w, y0, z)
			]
		)
		return ring
	(
		ring
		. assign(
			[
				Vector3(-(half_w - ch), y1, z),
				Vector3(half_w - ch, y1, z),
				Vector3(half_w, y1 - ch, z),
				Vector3(half_w, y0 + ch, z),
				Vector3(half_w - ch, y0, z),
				Vector3(-(half_w - ch), y0, z),
				Vector3(-half_w, y0 + ch, z),
				Vector3(-half_w, y1 - ch, z),
			]
		)
	)
	return ring


func _rings(sections: Array) -> Array:
	var out: Array = []
	for s: Array in sections:
		out.append(_ring(s[0], s[1], s[2], s[3], s[4]))
	return out


func _round(z: float, cx: float, cy: float, r: float) -> Array[Vector3]:
	var ring: Array[Vector3] = []
	for i: int in 8:
		var a := TAU * (float(i) + 0.5) / 8.0
		ring.append(Vector3(cx + cos(a) * r, cy + sin(a) * r, z))
	return ring


## Flat plate from a convex (z, y) outline, extruded `thickness` along X.
func _plate_x(x: float, thickness: float, outline: Array[Vector2], color: String) -> void:
	var front: Array[Vector3] = []
	var back: Array[Vector3] = []
	for p: Vector2 in outline:
		front.append(Vector3(x, p.y, p.x))
		back.append(Vector3(x + thickness, p.y, p.x))
	_loft([front, back], color)


## Flat plate from a convex (x, z) outline, extruded `thickness` along Y.
func _plate_y(y: float, thickness: float, outline: Array[Vector2], color: String) -> void:
	var low: Array[Vector3] = []
	var high: Array[Vector3] = []
	for p: Vector2 in outline:
		low.append(Vector3(p.x, y, p.y))
		high.append(Vector3(p.x, y + thickness, p.y))
	_loft([low, high], color)


## Lofts a closed solid through rings of equal point counts. Triangle winding
## is fixed against the solid's centre, so any ring order works.
func _loft(rings: Array, color: String) -> void:
	var st := _tool(color)
	var all := PackedVector3Array()
	for ring: Array in rings:
		for p: Vector3 in ring:
			all.append(p)
	var c := Vector3.ZERO
	for p: Vector3 in all:
		c += p
	c /= float(all.size())
	var n: int = rings[0].size()
	for i: int in rings.size() - 1:
		var a: Array = rings[i]
		var b: Array = rings[i + 1]
		for j: int in n:
			var k := (j + 1) % n
			_tri(st, a[j], a[k], b[k], c)
			_tri(st, a[j], b[k], b[j], c)
	for idx: int in [0, rings.size() - 1]:
		var r: Array = rings[idx]
		for j: int in range(1, n - 1):
			_tri(st, r[0], r[j], r[j + 1], c)


func _tri(st: SurfaceTool, a: Vector3, b: Vector3, d: Vector3, center: Vector3) -> void:
	var normal := (b - a).cross(d - a)
	if normal.length_squared() < 0.00001:
		return
	var mid := (a + b + d) / 3.0
	# Godot's front faces wind clockwise, so this cross product points inward.
	if normal.dot(mid - center) > 0.0:
		var t := b
		b = d
		d = t
	st.add_vertex(a)
	st.add_vertex(b)
	st.add_vertex(d)


func _box(center: Vector3, size: Vector3, color: String) -> void:
	ShipGreybox.add_box(_tool(color), center, size)


## Alternating hazard-yellow and black blocks along an axis of `size`.
## axis: 0 = X, 1 = Z (for flat plates), 2 = X again (stern strip).
func _hazard(center: Vector3, size: Vector3, axis: int, count: int) -> void:
	var along := Vector3.BACK if axis == 0 else (Vector3.RIGHT if axis == 2 else Vector3.BACK)
	var length := absf(along.dot(size))
	var step := length / float(count)
	for i: int in count:
		var offset := -length / 2.0 + step * (float(i) + 0.5)
		var s := size
		if axis == 2:
			s.x = step
		else:
			s.z = step
		_box(center + along * offset, s, "hazard_yellow" if i % 2 == 0 else "hazard_black")


func _tool(color: String) -> SurfaceTool:
	if not _st.has(color):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		_st[color] = st
	return _st[color]


func _commit(part_name: String) -> void:
	var mesh := ArrayMesh.new()
	var colors := _st.keys()
	colors.sort()
	for color: String in colors:
		var st: SurfaceTool = _st[color]
		st.commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, Palette.material(color))
		mesh.surface_set_name(mesh.get_surface_count() - 1, color)
	var instance := MeshInstance3D.new()
	instance.name = part_name
	instance.mesh = mesh
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(instance)
	_begin()
