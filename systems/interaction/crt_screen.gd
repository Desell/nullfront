class_name CrtScreen
extends Control
## Base for every diegetic console screen (star map, Time & Fuel Planner,
## loadout terminal): green / teal CRT readouts on dark glass, inside a
## logo-style frame (docs/BRANDING.md: cyan outline with an angled cut,
## white title, square corners; focus is a thicker white outline with the
## forward chevron on its left).
##
## Screens extend it and add their controls to `body` (or to their own
## scene, with this as the root). Every control is reachable with mouse,
## keyboard and gamepad through Godot's focus (docs/UX.md §2.4); the Leave
## button is the visible way back.
##
## Owner: nobody; it shows what it is given and emits leave_requested.
## Contract for every screen built on it (ARCHITECTURE §7, "Console screen
## content"):
## * Content is a view of server-owned domain state (a picked destination,
##   a plan): it draws from that state on every peer, so the whole crew sees
##   the same ship state.
## * An action that changes shared state is a request to the server, sent
##   from the content to the domain node that owns the state (signal up to
##   the owning scene or boot, which calls the domain node's request API);
##   the screen never changes shared state itself.
## * Focus, cursor and scroll position are local UI on the user's peer and
##   are not replicated.
## * Domain data reaches content through a `bind()` that boot or the owning
##   scene calls (ARCHITECTURE §5), not by searching the tree.
## GDD Appendix A (UI: diegetic CRT screens), docs/BRANDING.md, docs/UX.md.

## Emitted when the user picks the Leave button.
signal leave_requested

## The one UI Theme: BRANDING's ui_* colour tokens (type "Tokens").
const UI_THEME := "res://assets/ui/ui_theme.tres"
## Theme type that holds the colour tokens.
const TOKENS := &"Tokens"
## Input action that leaves console focus (shown on the Leave button).
const LEAVE_ACTION := Console.LEAVE_ACTION
## Margin from the viewport edge to the frame, in pixels.
const FRAME_INSET := 16.0
## Frame outline width, in pixels.
const FRAME_WIDTH := 3.0
## Size of the angled cut on the frame's top-right corner, in pixels.
const FRAME_CUT := 36.0
## Inner padding between frame and content, in pixels.
const PADDING := 28
## Header text size (title, user), in pixels.
const HEADER_FONT_SIZE := 40
## Readout text size, in pixels (focused at 1080p this is ~45 px, UX §3.3).
const BODY_FONT_SIZE := 28
## Normal and focused outline widths of buttons, in pixels (BRANDING: focus
## is 2 px wider).
const OUTLINE_WIDTH := 2
const FOCUS_OUTLINE_WIDTH := 4
## Forward chevron marking the focused control: size and gap, in pixels.
const CHEVRON_SIZE := 14.0
const CHEVRON_GAP := 10.0
## Scanline spacing in pixels and darkness (0..1). Static, never animated.
const SCANLINE_STEP := 4
const SCANLINE_ALPHA := 0.12
## Monospace faces for readouts, first found wins (the brand body font is
## still to choose, BRANDING "Shapes and type").
const MONO_FONTS: PackedStringArray = ["DejaVu Sans Mono", "Liberation Mono", "monospace"]

## Header title: the console's GDD name ("Star map").
@export var title := ""
## Plain readout lines shown in the body (screens with their own controls
## leave it empty).
@export var lines: PackedStringArray = []

## Container screens add their content to.
var body: VBoxContainer
## The Leave button (always present: the visible way back).
var leave_button: Button

var _title_label: Label
var _user_label: Label
var _font: SystemFont
var _focused: Control = null


func _ready() -> void:
	theme = load(UI_THEME) as Theme
	if theme == null:
		push_error("CrtScreen: no UI theme at %s" % UI_THEME)
		theme = Theme.new()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_font = SystemFont.new()
	_font.font_names = MONO_FONTS
	_build()
	set_user("")
	get_viewport().gui_focus_changed.connect(_on_focus_changed)


## Sets the header title (the console's GDD name).
func set_title(text: String) -> void:
	title = text
	if _title_label:
		_title_label.text = tr(text).to_upper()


## Shows who uses the console ("" = nobody: STANDBY).
func set_user(user: String) -> void:
	if _user_label:
		_user_label.text = tr("STANDBY") if user == "" else tr("IN USE: %s") % user.to_upper()


## Text shown in the header's user slot.
func get_user_text() -> String:
	return _user_label.text if _user_label else ""


## Puts focus on the most likely control: the first focusable one in the
## body, else Leave (UX.md §2.4; never a destructive one, screens order
## their controls so).
func focus_default() -> void:
	var first := _first_focusable(body)
	(first if first else leave_button).grab_focus()


## Back on this screen (F / B in console focus): a screen with a sub-panel
## or a confirmation open closes or cancels it and returns true. The base
## has none and returns false, so Back leaves the console (UX.md §2.4).
## Screens override it.
func back() -> bool:
	return false


## Drops focus and its chevron (console focus ended).
func clear_focus() -> void:
	var focused := get_viewport().gui_get_focus_owner()
	if focused:
		focused.release_focus()
	_on_focus_changed(null)


## A token colour from the UI theme ("ui_cyan").
func token(token_name: StringName) -> Color:
	return get_theme_color(token_name, TOKENS)


## Monospace font of the readouts.
func readout_font() -> Font:
	return _font


## CRT readout colour: green text (palette "screen_green").
func readout_color() -> Color:
	return Palette.color("screen_green")


## Adds a readout line to the body and returns it.
func add_line(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_override(&"font", _font)
	label.add_theme_font_size_override(&"font_size", BODY_FONT_SIZE)
	label.add_theme_color_override(&"font_color", readout_color())
	body.add_child(label)
	return label


## Adds a button in the screen's style to the body and returns it.
func add_button(text: String) -> Button:
	var button := _make_button(text)
	body.add_child(button)
	return button


func _draw() -> void:
	var rect := Rect2(Vector2.ZERO, size)
	draw_rect(rect, token(&"ui_ink"))
	var shade := Color(0, 0, 0, SCANLINE_ALPHA)
	# One draw command for every scanline (one per row would be ~150 canvas
	# objects per screen, PR #107 performance review).
	var scan := PackedVector2Array()
	for y: int in range(0, int(size.y), SCANLINE_STEP):
		scan.append(Vector2(0, y))
		scan.append(Vector2(size.x, y))
	draw_multiline(scan, shade)
	var r := rect.grow(-FRAME_INSET)
	var frame := PackedVector2Array(
		[
			r.position,
			Vector2(r.end.x - FRAME_CUT, r.position.y),
			Vector2(r.end.x, r.position.y + FRAME_CUT),
			r.end,
			Vector2(r.position.x, r.end.y),
			r.position,
		]
	)
	draw_polyline(frame, token(&"ui_cyan"), FRAME_WIDTH)
	if _focused and is_instance_valid(_focused) and _focused.is_visible_in_tree():
		_draw_chevron(_focused.get_global_rect())


## Forward chevron (BRANDING: the mark's arrow, pointing right) left of a
## rect, in white like the focus outline.
func _draw_chevron(target: Rect2) -> void:
	var tip := Vector2(target.position.x - CHEVRON_GAP, target.get_center().y)
	var tail := tip.x - CHEVRON_SIZE
	var half := CHEVRON_SIZE * 0.6
	var points := PackedVector2Array(
		[
			Vector2(tail, tip.y - half),
			Vector2(tail + CHEVRON_SIZE * 0.45, tip.y - half),
			tip,
			Vector2(tail + CHEVRON_SIZE * 0.45, tip.y + half),
			Vector2(tail, tip.y + half),
			Vector2(tip.x - CHEVRON_SIZE * 0.55, tip.y),
		]
	)
	draw_colored_polygon(points, token(&"ui_text"))


func _build() -> void:
	var margin := MarginContainer.new()
	margin.name = "Margin"
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var pad := int(FRAME_INSET) + PADDING
	for side: String in ["left", "top", "right", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, pad)
	add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override(&"separation", 18)
	margin.add_child(column)

	var header := HBoxContainer.new()
	header.name = "Header"
	column.add_child(header)
	# The title (a short GDD name) always shows whole; the user slot takes
	# what is left, and a long name (real peer ids before M7 names) ends in
	# "…" inside the frame. Two equal halves cut "TIME & FUEL PLANNER".
	_title_label = _header_label(tr(title).to_upper(), token(&"ui_text"))
	header.add_child(_title_label)
	_user_label = _header_label("", token(&"ui_cyan"))
	_user_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_user_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_user_label.clip_text = true
	_user_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	header.add_child(_user_label)

	var rule := ColorRect.new()
	rule.color = token(&"ui_cyan")
	rule.custom_minimum_size = Vector2(0, OUTLINE_WIDTH)
	column.add_child(rule)

	body = VBoxContainer.new()
	body.name = "Body"
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override(&"separation", 12)
	column.add_child(body)
	for line: String in lines:
		add_line(tr(line))

	var footer := HBoxContainer.new()
	footer.name = "Footer"
	footer.alignment = BoxContainer.ALIGNMENT_END
	column.add_child(footer)
	leave_button = _make_button("[%s] %s" % [InputGlyphs.key_name(LEAVE_ACTION), tr("Leave")])
	leave_button.name = "Leave"
	leave_button.pressed.connect(leave_requested.emit)
	footer.add_child(leave_button)


func _header_label(text: String, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_override(&"font", _font)
	label.add_theme_font_size_override(&"font_size", HEADER_FONT_SIZE)
	label.add_theme_color_override(&"font_color", color)
	return label


func _make_button(text: String) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_ALL
	button.add_theme_font_override(&"font", _font)
	button.add_theme_font_size_override(&"font_size", BODY_FONT_SIZE)
	for state: StringName in [&"font_color", &"font_hover_color", &"font_pressed_color"]:
		button.add_theme_color_override(state, readout_color())
	button.add_theme_color_override(&"font_focus_color", token(&"ui_text"))
	var normal := _outline_box(token(&"ui_cyan"), OUTLINE_WIDTH)
	# Hover looks like normal: nothing is hover-only (UX §2.4).
	button.add_theme_stylebox_override(&"normal", normal)
	button.add_theme_stylebox_override(&"hover", normal)
	button.add_theme_stylebox_override(&"pressed", _outline_box(token(&"ui_text"), OUTLINE_WIDTH))
	button.add_theme_stylebox_override(
		&"focus", _outline_box(token(&"ui_text"), FOCUS_OUTLINE_WIDTH, false)
	)
	return button


func _outline_box(color: Color, width: int, filled := true) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.draw_center = filled
	box.bg_color = token(&"ui_ink")
	box.border_color = color
	box.set_border_width_all(width)
	box.set_corner_radius_all(0)
	box.content_margin_left = 18
	box.content_margin_right = 18
	box.content_margin_top = 8
	box.content_margin_bottom = 8
	return box


func _first_focusable(node: Node) -> Control:
	for child: Node in node.get_children():
		var control := child as Control
		if control and control.focus_mode == Control.FOCUS_ALL and control.is_visible_in_tree():
			return control
		var inner := _first_focusable(child)
		if inner:
			return inner
	return null


func _on_focus_changed(control: Control) -> void:
	_focused = control
	queue_redraw()
