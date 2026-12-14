class_name Ladder
extends Area3D
## A climbable ladder. While a player's body is inside this area it climbs
## instead of walking. The area's +Z axis points away from the rungs, toward
## where the climber stands.


func _ready() -> void:
	collision_layer = 0
	collision_mask = 1 << 1  # players
	monitoring = true
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node3D) -> void:
	if body is PlayerController:
		body.ladder = self


func _on_body_exited(body: Node3D) -> void:
	if body is PlayerController and body.ladder == self:
		body.ladder = null
