class_name InputGlyphs
extends RefCounted
## Names of the inputs bound to an action, read from the input map, for
## prompts and on-screen hints (docs/UX.md §1.3: glyphs come from the
## bindings, never hard-coded keys). Keyboard keys only for now; gamepad
## glyph sets are still to build (UX.md §2.1).
##
## Owner: nobody; static lookups only.


## Display name of the first keyboard key bound to an action ("E").
static func key_name(action: StringName) -> String:
	for event: InputEvent in InputMap.action_get_events(action):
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
