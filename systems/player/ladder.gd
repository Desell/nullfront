class_name Ladder
extends Area3D
## A climbable ladder. While a player's body is inside this area it climbs
## instead of walking. The area's +Z axis points away from the rungs, toward
## where the climber stands.
##
## Owner: nobody; it only tells the touching player (local physics).
## GDD §3 (first-person in the ship); docs/PLAN.md M1 (ladders and hatches).


func _ready() -> void:
	collision_layer = 0
	collision_mask = ShipGreybox.PLAYERS_LAYER
	monitoring = true
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node3D) -> void:
	var player := body as PlayerController
	if player:
		player.ladder = self


func _on_body_exited(body: Node3D) -> void:
	var player := body as PlayerController
	if player and player.ladder == self:
		player.ladder = null
