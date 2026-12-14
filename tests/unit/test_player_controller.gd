extends GutTest
## First-person controller: walk, sprint, crouch (and head room), jump, ladder.

const PLAYER_SCENE := "res://scenes/player/player.tscn"

var _player: PlayerController
var _input: PlayerInput


func before_each() -> void:
	_add_box(Vector3(0, -0.1, 0), Vector3(40, 0.2, 40))  # floor
	_player = load(PLAYER_SCENE).instantiate()
	_input = PlayerInput.new()
	_player.input_override = _input
	add_child_autofree(_player)
	await wait_physics_frames(10)


func _add_box(center: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	body.position = center
	add_child_autofree(body)
	return body


func test_stands_on_the_floor() -> void:
	assert_true(_player.is_on_floor())
	assert_almost_eq(_player.global_position.y, 0.0, 0.05)


func test_walks_forward_along_minus_z() -> void:
	_input.move = Vector2(0, 1)
	await wait_seconds(1.0)
	assert_lt(_player.global_position.z, -2.5, "walked about 3.6 m in a second")
	assert_almost_eq(_player.global_position.x, 0.0, 0.05)


func test_sprint_is_faster_than_walking() -> void:
	_input.move = Vector2(0, 1)
	_input.sprint = true
	await wait_seconds(1.0)
	assert_lt(_player.global_position.z, -4.5, "sprint covers more ground")


func test_turning_changes_walk_direction() -> void:
	_player.set_look(deg_to_rad(-90), 0.0)  # face +X
	_input.move = Vector2(0, 1)
	await wait_seconds(0.5)
	assert_gt(_player.global_position.x, 1.0)


func test_pitch_is_clamped() -> void:
	_player.set_look(0.0, deg_to_rad(170))
	assert_almost_eq(_player.get_pitch(), deg_to_rad(_player.max_pitch_degrees), 0.001)


func test_crouch_lowers_the_eyes_and_stands_back_up() -> void:
	var standing_eyes := _player.get_eye_position().y
	_input.crouch = true
	await wait_seconds(0.4)
	assert_true(_player.is_crouching)
	assert_lt(_player.get_eye_position().y, standing_eyes - 0.5)
	_input.crouch = false
	await wait_seconds(0.4)
	assert_false(_player.is_crouching)
	assert_almost_eq(_player.get_eye_position().y, standing_eyes, 0.02)


func test_cannot_stand_up_under_a_low_ceiling() -> void:
	_input.crouch = true
	await wait_seconds(0.4)
	_add_box(Vector3(0, 1.3 + 0.1, 0), Vector3(3, 0.2, 3))  # 1.3 m crawlway ceiling
	await wait_physics_frames(2)
	_input.crouch = false
	await wait_seconds(0.4)
	assert_true(_player.is_crouching, "stays crouched with no head room")


func test_jumps() -> void:
	_input.jump = true
	await wait_seconds(0.2)
	assert_gt(_player.global_position.y, 0.4)
	await wait_seconds(1.2)
	assert_true(_player.is_on_floor(), "and lands again")


func test_climbs_a_ladder() -> void:
	var ladder := Ladder.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.0, 6.0, 1.0)
	shape.shape = box
	shape.position.y = 3.0
	ladder.add_child(shape)
	add_child_autofree(ladder)
	await wait_physics_frames(3)
	assert_eq(_player.ladder, ladder, "touching the ladder")
	_input.move = Vector2(0, 1)
	await wait_seconds(1.0)
	assert_gt(_player.global_position.y, 1.5, "forward climbs up")
