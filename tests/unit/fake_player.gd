extends Node3D
## Minimal stand-in for PlayerController in interaction tests.

var peer_id := 1


func _enter_tree() -> void:
	add_to_group(&"players")


func get_eye_position() -> Vector3:
	return global_position + Vector3(0, 1.6, 0)
