@tool
extends EditorPlugin
## Registers the Nullfront scene import rules for every glTF/.blend import.

const PalettePostImport := preload("res://addons/nullfront_pipeline/palette_post_import.gd")

var _post_import: EditorScenePostImportPlugin


func _enter_tree() -> void:
	_post_import = PalettePostImport.new()
	add_scene_post_import_plugin(_post_import)


func _exit_tree() -> void:
	if _post_import:
		remove_scene_post_import_plugin(_post_import)
		_post_import = null
