@tool
class_name ShipGreybox
extends Node3D
## Builds the ship interior shell (floors, walls, ceilings, ribs, doorway
## frames, windows, hatches and room volumes) from a ShipLayout resource.
##
## The geometry is generated when the scene loads, in the editor too, and is
## never saved into the .tscn: change data/ship/ship_layout.tres to change the
## ship. Solid parts are merged into one mesh per palette colour per space,
## with box collision on the world layer.
##
## Owner: nobody; every peer builds the same shell from the layout data
## (ADR 0004). GDD §3 (four rooms, single hull).

signal space_entered(body: Node3D, space: ShipSpace)

const HATCH_SCENE := "res://scenes/ship/hatch.tscn"
const WINDOW_MATERIAL := "res://assets/materials/exterior_window.tres"
## Physics layer bits: 1 "world" (static shell) and 2 "players"
## (project.godot [layer_names]). The one source of truth for the players
## layer; Ladder reads PLAYERS_LAYER from here.
## Parts a modelled room shell must have, looked up by name.
const SHELL_PARTS: PackedStringArray = ["Shell", "Glass"]
const WORLD_LAYER := 1
const PLAYERS_LAYER := 1 << 1
## Gap between wall ribs and between ceiling beams, in metres.
const RIB_SPACING := 2.4
## Width of a wall rib, in metres.
const RIB_WIDTH := 0.14
## How far a rib stands off the wall, in metres.
const RIB_DEPTH := 0.07
## Gap between floor seams, in metres.
const SEAM_SPACING := 1.5
## Width of a door frame's posts and lintel, in metres (window frames use
## their own, thinner width in _window_frame()).
const FRAME_WIDTH := 0.16
## Length of one hazard stripe on a door post, in metres.
const STRIPE := 0.24

@export var layout: ShipLayout:
	set(value):
		layout = value
		if is_inside_tree():
			rebuild()

## Hatches built for the current layout.
var hatches: Array[Hatch] = []

# Per space, while building: colour name -> Array of [center, size]
var _boxes: Dictionary = {}
## False while a space with a modelled shell is built: only colliders then.
var _visual := true


func _ready() -> void:
	rebuild()


func rebuild() -> void:
	for child: Node in get_children():
		remove_child(child)
		child.queue_free()
	hatches.clear()
	if layout == null:
		return
	for space: ShipSpace in layout.spaces:
		_build_space(space)


## Appends an axis-aligned box (12 triangles, outward faces) to a SurfaceTool.
static func add_box(st: SurfaceTool, center: Vector3, size: Vector3) -> void:
	var h := size / 2
	var faces: Array[Array] = [  # [normal, u, v]
		[Vector3.RIGHT, Vector3.UP, Vector3.BACK],
		[Vector3.LEFT, Vector3.UP, Vector3.FORWARD],
		[Vector3.UP, Vector3.BACK, Vector3.RIGHT],
		[Vector3.DOWN, Vector3.FORWARD, Vector3.RIGHT],
		[Vector3.BACK, Vector3.UP, Vector3.LEFT],
		[Vector3.FORWARD, Vector3.UP, Vector3.RIGHT],
	]
	for face: Array in faces:
		var n: Vector3 = face[0]
		var u: Vector3 = face[1]
		var v: Vector3 = face[2]
		var o := center + n * h
		var du := u * h
		var dv := v * h
		var quad: Array[Vector3] = [o - du - dv, o - du + dv, o + du + dv, o + du - dv]
		st.set_normal(n)
		for idx: int in [0, 1, 2, 0, 2, 3]:  # clockwise = front face in Godot
			st.add_vertex(quad[idx])


## One quad of window glass facing into the room (against `out`), so the glass
## shows the universe from inside and is see-through from outside.
static func add_pane(st: SurfaceTool, center: Vector3, size: Vector3, out: Vector3) -> void:
	var n := -out
	var u := Vector3.UP
	var v := n.cross(u)
	var du := u * size.y / 2
	var dv := v * absf(v.dot(size)) / 2
	var quad: Array[Vector3] = [
		center - du - dv, center - du + dv, center + du + dv, center + du - dv
	]
	st.set_normal(n)
	for idx: int in [0, 1, 2, 0, 2, 3]:
		st.add_vertex(quad[idx])


func _build_space(space: ShipSpace) -> void:
	var root := Node3D.new()
	root.name = String(space.id)
	add_child(root)
	_boxes = {}
	_visual = space.shell == null
	var body := StaticBody3D.new()
	body.name = "Collision"
	body.collision_layer = WORLD_LAYER
	body.collision_mask = 0
	root.add_child(body)

	var t := layout.wall_thickness
	var r := space.rect
	# Floor and ceiling slabs, a wall thickness past the walls on every side.
	var slab_size := Vector3(r.size.x + 2 * t, t, r.size.y + 2 * t)
	var c := space.center()
	_solid(body, space.floor_color, c + Vector3(0, -t / 2, 0), slab_size)
	_solid(body, space.ceiling_color, c + Vector3(0, space.height + t / 2, 0), slab_size)
	_floor_seams(space)
	_ceiling_beams(space)

	var panes: Array[Array] = []  # [center: Vector3, size: Vector3, out: Vector3]
	for side: ShipSpace.Side in [
		ShipSpace.Side.NORTH, ShipSpace.Side.SOUTH, ShipSpace.Side.WEST, ShipSpace.Side.EAST
	]:
		if space.outline.is_empty() or side == ShipSpace.Side.SOUTH:
			_build_wall(body, space, side, panes)
	if not space.outline.is_empty():
		_build_outline_walls(body, space)
	if space.shell != null:
		root.add_child(_shell_node(space))
	if _visual:
		root.add_child(_merge_boxes(space))
	if not panes.is_empty():
		root.add_child(_window_mesh(panes))
	root.add_child(_space_volume(space))
	for side: int in space.hatch_sides:
		_add_hatch(root, space, side as ShipSpace.Side)


# --- Walls -------------------------------------------------------------------


## Frame for one side: where the wall plane is, which way is out, which axis
## runs along it.
func _side_frame(space: ShipSpace, side: ShipSpace.Side) -> Dictionary:
	match side:
		ShipSpace.Side.NORTH:
			return {
				"plane": space.min_z(),
				"out": Vector3.FORWARD,
				"along": Vector3.RIGHT,
				"a0": space.min_x(),
				"a1": space.max_x()
			}
		ShipSpace.Side.SOUTH:
			return {
				"plane": space.max_z(),
				"out": Vector3.BACK,
				"along": Vector3.RIGHT,
				"a0": space.min_x(),
				"a1": space.max_x()
			}
		ShipSpace.Side.WEST:
			return {
				"plane": space.min_x(),
				"out": Vector3.LEFT,
				"along": Vector3.BACK,
				"a0": space.min_z(),
				"a1": space.max_z()
			}
		_:
			return {
				"plane": space.max_x(),
				"out": Vector3.RIGHT,
				"along": Vector3.BACK,
				"a0": space.min_z(),
				"a1": space.max_z()
			}


## World point on a side: `a` along the wall, height `y`, `d` metres outward
## from the wall plane (negative = into the room).
func _side_point(f: Dictionary, a: float, y: float, d: float) -> Vector3:
	var along: Vector3 = f["along"]
	var out: Vector3 = f["out"]
	var p := along * a + Vector3.UP * y
	# Put the plane coordinate on the out axis.
	p += out.abs() * float(f["plane"]) + out * d
	return p


## Box size for a piece on a side: `length` along the wall, `h` tall, `depth` across.
func _side_size(f: Dictionary, length: float, h: float, depth: float) -> Vector3:
	var along: Vector3 = f["along"]
	return along.abs() * length + Vector3.UP * h + (Vector3.ONE - along.abs() - Vector3.UP) * depth


func _build_wall(
	body: StaticBody3D, space: ShipSpace, side: ShipSpace.Side, panes: Array[Array]
) -> void:
	var f := _side_frame(space, side)
	var t := layout.wall_thickness
	var h := space.height
	var holes: Array[Dictionary] = []  # {from, to, y0, y1, kind}
	for opening: Dictionary in layout.openings(space, side):
		holes.append(
			{
				"from": opening["from"],
				"to": opening["to"],
				"y0": 0.0,
				"y1": opening["height"],
				"kind": "door"
			}
		)
	for window: ShipWindow in space.windows:
		if window.side == side:
			holes.append(
				{
					"from": window.center - window.width / 2,
					"to": window.center + window.width / 2,
					"y0": window.sill,
					"y1": window.sill + window.height,
					"kind": "window"
				}
			)

	# North/south walls run a thickness past the ends to close the corners.
	var a0: float = f["a0"]
	var a1: float = f["a1"]
	if side == ShipSpace.Side.NORTH or side == ShipSpace.Side.SOUTH:
		a0 -= t
		a1 += t
	var cuts: Array[float] = [a0, a1]
	for hole: Dictionary in holes:
		cuts.append(clampf(hole["from"], a0, a1))
		cuts.append(clampf(hole["to"], a0, a1))
	cuts.sort()

	for i: int in cuts.size() - 1:
		var from := cuts[i]
		var to := cuts[i + 1]
		if to - from < 0.001:
			continue
		var mid := (from + to) / 2
		var spans: Array[Array] = [[0.0, h]]  # [y0, y1] pairs
		for hole: Dictionary in holes:
			if mid > hole["from"] and mid < hole["to"]:
				spans = _cut_span(spans, float(hole["y0"]), float(hole["y1"]))
		for span: Array in spans:
			var y0: float = span[0]
			var y1: float = minf(span[1], h)
			if y1 - y0 < 0.001:
				continue
			_solid(
				body,
				space.wall_color,
				_side_point(f, mid, (y0 + y1) / 2, t / 2),
				_side_size(f, to - from, y1 - y0, t)
			)

	# Ribs on the inside of the wall, kept clear of the holes.
	var n := int(floor((float(f["a1"]) - float(f["a0"])) / RIB_SPACING))
	for k: int in range(1, n + 1):
		var a := float(f["a0"]) + (float(f["a1"]) - float(f["a0"])) * k / (n + 1)
		var clear := true
		for hole: Dictionary in holes:
			if a > float(hole["from"]) - 0.3 and a < float(hole["to"]) + 0.3:
				clear = false
		if clear:
			_detail(
				"gunmetal",
				_side_point(f, a, h / 2, -RIB_DEPTH / 2),
				_side_size(f, RIB_WIDTH, h, RIB_DEPTH)
			)
	# Kick plate along the floor.
	_detail(
		"gunmetal",
		_side_point(f, (float(f["a0"]) + float(f["a1"])) / 2, 0.06, -0.02),
		_side_size(f, float(f["a1"]) - float(f["a0"]), 0.12, 0.04)
	)

	for hole: Dictionary in holes:
		if hole["kind"] == "door":
			_door_frame(space, f, hole)
		else:
			_window_frame(body, space, f, hole, panes)


## The [y0, y1] spans left after removing the band y0..y1 (windows can stack).
static func _cut_span(spans: Array[Array], y0: float, y1: float) -> Array[Array]:
	var result: Array[Array] = []
	for span: Array in spans:
		var lo: float = span[0]
		var hi: float = span[1]
		if y1 <= lo or y0 >= hi:
			result.append(span)
			continue
		if y0 > lo:
			result.append([lo, y0])
		if y1 < hi:
			result.append([y1, hi])
	return result


## Yellow/black striped posts and a lintel around a doorway, on this side.
func _door_frame(space: ShipSpace, f: Dictionary, hole: Dictionary) -> void:
	var from: float = hole["from"]
	var to: float = hole["to"]
	var top: float = hole["y1"]
	if top >= space.height - 0.01 and to - from >= (float(f["a1"]) - float(f["a0"])) - 0.01:
		return  # the whole side is open (corridor end): the room side frames it
	for post_a: float in [from - FRAME_WIDTH / 2, to + FRAME_WIDTH / 2]:
		var y := 0.0
		var stripe := 0
		while y < top:
			var seg := minf(STRIPE, top - y)
			var color := "hazard_yellow" if stripe % 2 == 0 else "hazard_black"
			_detail(
				color,
				_side_point(f, post_a, y + seg / 2, -0.04),
				_side_size(f, FRAME_WIDTH, seg, 0.08)
			)
			y += seg
			stripe += 1
	_detail(
		"gunmetal",
		_side_point(f, (from + to) / 2, top + FRAME_WIDTH / 2, -0.04),
		_side_size(f, to - from + 2 * FRAME_WIDTH, FRAME_WIDTH, 0.08)
	)


func _window_frame(
	body: StaticBody3D, _space: ShipSpace, f: Dictionary, hole: Dictionary, panes: Array[Array]
) -> void:
	var from: float = hole["from"]
	var to: float = hole["to"]
	var y0: float = hole["y0"]
	var y1: float = hole["y1"]
	var w := 0.12
	var depth := layout.wall_thickness + 0.1
	var d := layout.wall_thickness / 2 - 0.05
	_detail(
		"gunmetal",
		_side_point(f, from - w / 2, (y0 + y1) / 2, d),
		_side_size(f, w, y1 - y0 + 2 * w, depth)
	)
	_detail(
		"gunmetal",
		_side_point(f, to + w / 2, (y0 + y1) / 2, d),
		_side_size(f, w, y1 - y0 + 2 * w, depth)
	)
	_detail(
		"gunmetal",
		_side_point(f, (from + to) / 2, y0 - w / 2, d),
		_side_size(f, to - from, w, depth)
	)
	_detail(
		"gunmetal",
		_side_point(f, (from + to) / 2, y1 + w / 2, d),
		_side_size(f, to - from, w, depth)
	)
	# Glass: blocks players, shows the exterior.
	var center := _side_point(f, (from + to) / 2, (y0 + y1) / 2, layout.wall_thickness / 2)
	var size := _side_size(f, to - from, y1 - y0, 0.04)
	panes.append([center, size, f["out"]])
	_collider(body, center, _side_size(f, to - from, y1 - y0, layout.wall_thickness))


func _floor_seams(space: ShipSpace) -> void:
	var r := space.rect
	var x := r.position.x + SEAM_SPACING
	while x < r.end.x - 0.1:
		_detail("gunmetal", Vector3(x, 0.002, r.get_center().y), Vector3(0.04, 0.004, r.size.y))
		x += SEAM_SPACING
	var z := r.position.y + SEAM_SPACING
	while z < r.end.y - 0.1:
		_detail("gunmetal", Vector3(r.get_center().x, 0.002, z), Vector3(r.size.x, 0.004, 0.04))
		z += SEAM_SPACING


func _ceiling_beams(space: ShipSpace) -> void:
	var r := space.rect
	var along_x := r.size.x >= r.size.y  # beams cross the short way
	var length := r.size.x if along_x else r.size.y
	var n := int(floor(length / RIB_SPACING))
	for k: int in range(1, n + 1):
		var a := (r.position.x if along_x else r.position.y) + length * k / (n + 1)
		if along_x:
			_detail(
				"gunmetal",
				Vector3(a, space.height - 0.09, r.get_center().y),
				Vector3(0.16, 0.18, r.size.y)
			)
		else:
			_detail(
				"gunmetal",
				Vector3(r.get_center().x, space.height - 0.09, a),
				Vector3(r.size.x, 0.18, 0.16)
			)


# --- Pieces ------------------------------------------------------------------


## Colliders for the walls of a non-box room: one slab per outline edge, set
## outward of the outline. The south edge is built by _build_wall.
func _build_outline_walls(body: StaticBody3D, space: ShipSpace) -> void:
	var t := layout.wall_thickness
	var pts := space.outline
	for i: int in pts.size():
		var a := pts[i]
		var b := pts[(i + 1) % pts.size()]
		if is_equal_approx(a.y, space.max_z()) and is_equal_approx(b.y, space.max_z()):
			continue
		var dir := (b - a).normalized()
		var out := Vector2(dir.y, -dir.x)  # clockwise outline: left of the edge is outside
		var mid := (a + b) / 2 + out * t / 2
		var size := Vector3(a.distance_to(b) + 2 * t, space.height, t)
		_collider(body, Vector3(mid.x, space.height / 2, mid.y), size, atan2(-dir.y, dir.x))


## The modelled look of a room: its Shell, with the window material on its Glass.
func _shell_node(space: ShipSpace) -> Node3D:
	var node: Node3D = space.shell.instantiate()
	node.name = "ModelShell"
	for part_name: String in SHELL_PARTS:
		var part := node.find_child(part_name, true, false) as MeshInstance3D
		if part == null:
			push_warning("ShipGreybox: %s shell has no %s part" % [space.id, part_name])
			continue
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if part_name == "Glass":
			part.material_override = load(WINDOW_MATERIAL)
	PaintedLook.apply(node)
	return node


## Visible and solid.
func _solid(body: StaticBody3D, color: String, center: Vector3, size: Vector3) -> void:
	_detail(color, center, size)
	_collider(body, center, size)


## Visible only.
func _detail(color: String, center: Vector3, size: Vector3) -> void:
	if not _visual:
		return
	if not _boxes.has(color):
		_boxes[color] = []
	_boxes[color].append([center, size])


func _collider(body: StaticBody3D, center: Vector3, size: Vector3, yaw := 0.0) -> void:
	var shape := CollisionShape3D.new()
	shape.rotation.y = yaw
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = center
	body.add_child(shape)


func _merge_boxes(_space: ShipSpace) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	var colors := _boxes.keys()
	colors.sort()
	for color: String in colors:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for box: Array in _boxes[color]:
			add_box(st, box[0], box[1])
		st.commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, Palette.material(color))
		mesh.surface_set_name(mesh.get_surface_count() - 1, color)
	var instance := MeshInstance3D.new()
	instance.name = "Shell"
	instance.mesh = mesh
	return instance


func _window_mesh(panes: Array[Array]) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for pane: Array in panes:
		add_pane(st, pane[0], pane[1], pane[2])
	var instance := MeshInstance3D.new()
	instance.name = "Windows"
	instance.mesh = st.commit()
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	instance.material_override = load(WINDOW_MATERIAL)
	return instance


# --- Hatches and volumes ----------------------------------------------------


func _add_hatch(root: Node3D, space: ShipSpace, side: ShipSpace.Side) -> void:
	var openings := layout.openings(space, side)
	if openings.is_empty():
		push_warning("ShipGreybox: %s has a hatch on a side with no doorway" % space.id)
		return
	var opening: Dictionary = openings[0]
	var f := _side_frame(space, side)
	var scene := load(HATCH_SCENE) as PackedScene
	# Untyped: in the editor the Hatch script is not a tool script, so the
	# instance is not a Hatch there; it is in the game.
	var hatch: Node3D = scene.instantiate()
	hatch.name = "Hatch_%s" % ShipSpace.Side.keys()[side].capitalize()
	hatch.set("label", "Hatch: %s" % (opening["other"] as ShipSpace).display_name)
	var along := (float(opening["from"]) + float(opening["to"])) / 2
	hatch.position = _side_point(f, along, 0.0, -0.15)
	hatch.rotation.y = 0.0 if (f["along"] as Vector3).x != 0.0 else PI / 2
	root.add_child(hatch)
	if hatch is Hatch:
		hatches.append(hatch)


func _space_volume(space: ShipSpace) -> Area3D:
	var area := Area3D.new()
	area.name = "Volume"
	area.collision_layer = 0
	area.collision_mask = PLAYERS_LAYER
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(space.rect.size.x, space.height, space.rect.size.y)
	shape.shape = box
	shape.position = space.center() + Vector3(0, space.height / 2, 0)
	area.add_child(shape)
	area.body_entered.connect(
		func(body: Node3D) -> void:
			# Duck-typed (CODING_STANDARDS §3 exception, per §1): `ship` may not use
			# `player` (ARCHITECTURE §4); PlayerController has enter_space().
			if body.has_method("enter_space"):
				body.enter_space(space)
			space_entered.emit(body, space)
	)
	return area
