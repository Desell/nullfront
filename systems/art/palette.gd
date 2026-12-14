@tool
class_name Palette
extends RefCounted
## Nullfront art palette (GDD Appendix A).
##
## Reads assets/materials/palette/palette.json, the one source of truth shared
## with the Blender tools. Every palette entry has a flat-shaded material at
## assets/materials/palette/<name>.tres. Blender materials named "pal_<name>"
## are swapped for that material on import (see addons/nullfront_pipeline).

const PALETTE_JSON := "res://assets/materials/palette/palette.json"
const MATERIAL_DIR := "res://assets/materials/palette"
const SHADER_PATH := "res://assets/materials/flat_shaded.gdshader"
## Prefix that marks a Blender material as a palette slot.
const BLENDER_PREFIX := "pal_"
## Entries reserved for The Nothing and its effects (GDD Appendix A).
const VOID_GROUP := "void"

static var _entries: Dictionary = {}


## All palette entries, keyed by name. Each value has hex, roughness,
## metallic, emission and group.
static func entries() -> Dictionary:
	if _entries.is_empty():
		var text := FileAccess.get_file_as_string(PALETTE_JSON)
		var parsed: Variant = JSON.parse_string(text)
		if typeof(parsed) != TYPE_DICTIONARY or not parsed.has("colors"):
			push_error("Palette: could not parse %s" % PALETTE_JSON)
			return {}
		_entries = parsed["colors"]
	return _entries


static func names() -> PackedStringArray:
	var result := PackedStringArray(entries().keys())
	result.sort()
	return result


static func has(entry_name: String) -> bool:
	return entries().has(entry_name)


static func color(entry_name: String) -> Color:
	return Color.html(entries()[entry_name]["hex"])


static func is_void(entry_name: String) -> bool:
	return entries()[entry_name].get("group", "") == VOID_GROUP


static func material_path(entry_name: String) -> String:
	return "%s/%s.tres" % [MATERIAL_DIR, entry_name]


static func material(entry_name: String) -> ShaderMaterial:
	return load(material_path(entry_name)) as ShaderMaterial


## Maps a Blender material name such as "pal_metal_grey" or
## "pal_metal_grey.001" to its palette entry name, or "" if it is not one.
static func entry_from_blender_name(material_name: String) -> String:
	if not material_name.begins_with(BLENDER_PREFIX):
		return ""
	var entry_name := material_name.trim_prefix(BLENDER_PREFIX)
	var dot := entry_name.find(".")
	if dot != -1:
		entry_name = entry_name.substr(0, dot)
	return entry_name if has(entry_name) else ""


## Builds a fresh flat-shaded material for an entry (used by the generator).
static func build_material(entry_name: String) -> ShaderMaterial:
	var entry: Dictionary = entries()[entry_name]
	var mat := ShaderMaterial.new()
	mat.shader = load(SHADER_PATH)
	mat.resource_name = entry_name
	mat.set_shader_parameter("albedo", color(entry_name))
	mat.set_shader_parameter("roughness", float(entry["roughness"]))
	mat.set_shader_parameter("metallic", float(entry["metallic"]))
	mat.set_shader_parameter("emission_energy", float(entry["emission"]))
	return mat
