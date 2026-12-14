class_name Hatch
extends ToggleInteractable
## A sliding pressure hatch between rooms. Press to open or close. The door
## slab is an AnimatableBody3D (it blocks players) that also sits on the
## interact layer so it can be used from either side.

@export var door_body: AnimatableBody3D
@export var open_lift := 2.5


func _ready() -> void:
	verb = "Use"
	on_word = "open"
	off_word = "closed"
	if label == "":
		label = "Hatch"
	moving_node = door_body
	on_offset = Vector3(0, open_lift, 0)
	move_time = 0.6
	super()
