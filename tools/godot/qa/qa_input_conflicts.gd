class_name QaInputConflicts
extends RefCounted
## Finds input bindings that clash (docs/QA.md §4, town hall A10, #61): two
## actions read in the same input context that share a key, mouse button,
## pad button or stick direction. Which actions each context reads is data,
## in CONTEXTS_PATH; "global" actions count in every context.
##
## The same input in two different contexts is fine (W walks on foot and
## thrusts at the helm; pad B crouches and leaves the helm, UX.md §2.2).

const CONTEXTS_PATH := "res://tools/godot/qa/input_contexts.json"


## The contexts file, or {} when it can't be read.
static func load_contexts(path := CONTEXTS_PATH) -> Dictionary:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return data if data is Dictionary else {}


## "context: <input> is bound to a and b" for every clash in the input map.
static func conflicts(data: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var global: Array = data.get("global", [])
	var contexts: Dictionary = data.get("contexts", {})
	for context: String in contexts:
		var owner := {}  # binding id -> first action that uses it
		for action: Variant in global + (contexts[context] as Array):
			if not InputMap.has_action(StringName(action)):
				continue  # unlisted_or_missing() reports it
			for event in InputMap.action_get_events(StringName(action)):
				var id := binding_id(event)
				if id == "":
					continue
				if owner.has(id) and owner[id] != action:
					out.append(
						(
							"%s: %s is bound to %s and %s"
							% [context, event.as_text(), owner[id], action]
						)
					)
				elif not owner.has(id):
					owner[id] = action
	return out


## Actions in the input map that no context lists, actions listed that the
## map doesn't have, and actions listed more than once.
static func unlisted_or_missing(data: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var seen := {}
	var lists: Array = [data.get("global", [])]
	lists.append_array((data.get("contexts", {}) as Dictionary).values())
	for list: Array in lists:
		for action: Variant in list:
			if seen.has(str(action)):
				out.append("%s is listed more than once" % action)
			seen[str(action)] = true
			if not InputMap.has_action(StringName(action)):
				out.append("%s is listed but not in the input map" % action)
	var ignored: Array = data.get("ignored_prefixes", [])
	for action: StringName in InputMap.get_actions():
		if ignored.any(func(p: String) -> bool: return str(action).begins_with(p)):
			continue
		if not seen.has(str(action)):
			out.append("%s is in the input map but in no context" % action)
	return out


## Identity of the physical input an event stands for ("" for kinds that
## can't clash, such as mouse motion). Devices are ignored: every pad counts.
static func binding_id(event: InputEvent) -> String:
	if event is InputEventKey:
		var key := event as InputEventKey
		var code := key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
		return "key:%d:%d" % [code, key.get_modifiers_mask()]
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		return "mouse:%d:%d" % [button.button_index, button.get_modifiers_mask()]
	if event is InputEventJoypadButton:
		return "pad:%d" % (event as InputEventJoypadButton).button_index
	if event is InputEventJoypadMotion:
		var motion := event as InputEventJoypadMotion
		return "axis:%d:%d" % [motion.axis, signf(motion.axis_value)]
	return ""
