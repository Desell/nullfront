class_name Hatch
extends ToggleInteractable
## A sliding pressure hatch between rooms. Press to open or close. The door
## slab is an AnimatableBody3D (it blocks players) that also sits on the
## interact layer so it can be used from either side.
##
## Owner: the server (state `on` = open, ToggleInteractable). GDD §3.

## Seconds the door takes to open or close.
const MOVE_TIME := 0.6

## The sliding door slab.
@export var door_body: AnimatableBody3D
## How far the door slides up when open, in metres.
@export_range(0.0, 5.0, 0.05, "or_greater", "suffix:m") var open_lift := 2.5


func _ready() -> void:
	verb = "Use"
	on_word = "open"
	off_word = "closed"
	if label == "":
		label = "Hatch"
	moving_node = door_body
	on_offset = Vector3(0, open_lift, 0)
	move_time = MOVE_TIME
	super()
