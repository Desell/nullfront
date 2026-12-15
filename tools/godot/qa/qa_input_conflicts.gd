class_name QaInputConflicts
extends RefCounted
## Finds input bindings that clash (docs/QA.md §4, town hall A10, #61): two
## actions read in the same input context that share a key, mouse button,
## pad button or stick direction. Which actions each context reads is data,
## in CONTEXTS_PATH; "global" actions count in every context.
##
## Modifiers are ignored: Godot fires an action bound to E on Shift+E too,
## so Shift+E and E clash. The same input in two different contexts is fine
## (W walks on foot and thrusts at the helm; pad B crouches and leaves the
## helm, UX.md §2.2). Carry-over between contexts (the use key that takes the
## helm also rolls) is not checked here; test_helm_flight.gd covers that.

const CONTEXTS_PATH := "res://tools/godot/qa/input_contexts.json"
const PROJECT_FILE := "res://project.godot"


## The contexts file, or {} (with an error saying why) when it can't be read.
static func load_contexts(path := CONTEXTS_PATH) -> Dictionary:
	if not FileAccess.file_exists(path):
		push_error("QaInputConflicts: no contexts file at %s" % path)
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK:
		push_error(
			(
				"QaInputConflicts: %s line %d: %s"
				% [path, json.get_error_line(), json.get_error_message()]
			)
		)
		return {}
	if not json.data is Dictionary:
		push_error("QaInputConflicts: %s is not a JSON object" % path)
		return {}
	return json.data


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
				if not owner.has(id):
					owner[id] = action
				elif owner[id] != action:
					out.append(
						(
							"%s: %s is bound to %s and %s"
							% [context, event.as_text(), owner[id], action]
						)
					)
	return out


## The project's own actions: those in project.godot's [input] section.
## Godot's built-in ui_* actions are left out unless the project changes them.
static func project_actions() -> Array[String]:
	var config := ConfigFile.new()
	if config.load(PROJECT_FILE) != OK or not config.has_section("input"):
		push_error("QaInputConflicts: can't read the [input] section of %s" % PROJECT_FILE)
		return []
	var out: Array[String] = []
	out.assign(config.get_section_keys("input"))
	return out


## Project actions that no context lists, actions listed that the input map
## doesn't have, and actions listed more than once. `actions` defaults to
## project_actions().
static func unlisted_or_missing(data: Dictionary, actions: Array[String] = []) -> Array[String]:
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
	for action: String in actions if not actions.is_empty() else project_actions():
		if not seen.has(action):
			out.append("%s is in the input map but in no context" % action)
	return out


## Identity of the physical input an event stands for ("" for kinds that
## can't clash, such as mouse motion). Modifiers and devices are ignored:
## Shift+E counts as E, and every pad counts.
static func binding_id(event: InputEvent) -> String:
	if event is InputEventKey:
		var key := event as InputEventKey
		var code := key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
		return "key:%d" % code if code != KEY_NONE else "label:%d" % key.key_label
	if event is InputEventMouseButton:
		return "mouse:%d" % (event as InputEventMouseButton).button_index
	if event is InputEventJoypadButton:
		return "pad:%d" % (event as InputEventJoypadButton).button_index
	if event is InputEventJoypadMotion:
		var motion := event as InputEventJoypadMotion
		return "axis:%d:%d" % [motion.axis, signf(motion.axis_value)]
	return ""
