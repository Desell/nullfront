extends "res://systems/boot/main.gd"
## Fixture for the QA harness self-test: the real main scene with one error
## raised while it boots, which a QA run must report as a failure.


func _ready() -> void:
	super()
	push_error("qa fixture: deliberate boot error")
