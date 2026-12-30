extends Node3D

## St. Louis restaurant. Click the server to order from the menu, here or to go.

const _MenuNav := preload("res://scripts/menu_nav.gd")
const _PlaceDeparture := preload("res://scripts/place_departure.gd")
const _HouseSign := preload("res://scripts/house_of_pleasure_sign.gd")
const _SpeechBubble := preload("res://scenes/speech_bubble.tscn")
const _WALLPAPER := preload("res://assets/locations/st-louis/house-of-pleasure/wallpaper.png")
const _CARPET := preload("res://assets/locations/st-louis/house-of-pleasure/hop-logo.png")
const _TABLE := preload("res://assets/locations/st-louis/house-of-pleasure/table.glb")
const _TABLE2 := preload("res://assets/locations/st-louis/house-of-pleasure/table2.glb")
const _COUNTER := preload("res://assets/locations/st-louis/house-of-pleasure/counter.glb")
const _COUNTER_CORNER := preload("res://assets/locations/st-louis/house-of-pleasure/counter-corner.glb")
## The drive-in order-window waitress. Her legs are cut off below the sill, and the counter hides the cut.
const _PEOPLE := preload("res://assets/locations/st-louis/drive-in/people.glb")
## Larger than life in the old 5.2 m room. Scaled about the cut so it stays behind the counter.
const _SERVER_SCALE := 1.4
const _SERVER_CUT := 0.76
## The room was laid out with 5.2 m walls. The same view now uses 3 m walls, and everything else scales with them.
const _WALL_H := 3.0
const _OLD_WALL_H := 5.2
const _SCALE := _WALL_H / _OLD_WALL_H
## Counter, booths and seller, half again as large as the room scale alone.
const _PROP_GROW := 1.5
## Wide enough for the bigger counter and booths, with the walls still 3 m high.
const _ROOM_W := 11.0

const _CREAM := Color(0.9, 0.84, 0.72)
const _WOOD := Color(0.4, 0.24, 0.14)
const _RED := Color(0.62, 0.12, 0.16)
## Matches the cream field of hop-logo.png.
const _FLOOR := Color(0.920, 0.874, 0.785)
## Logo is 652 by 896. The carpet keeps that shape and sits once, a little toward the camera.
const _CARPET_DEPTH := 4.2
const _CARPET_GROW := 1.25
const _CARPET_Z := 0.55
## Front face of the order counter.
const _COUNTER_FRONT := -3.496
## Straight counter module: origin at the left end, about 1.62 m long, 0.74 m deep.
const _COUNTER_MODULE := 1.619981
const _COUNTER_LIFT := 0.008
## Imported booth bounds, before scale. Table top is 1.587 and the feet are at -0.780.
const _TABLE_SCALE := 0.222
const _TABLE_CENTER := Vector3(2.764, -0.780, 0.0)
## table2.glb imports about 6 cm tall. This brings the booth up to the other booths.
const _TABLE2_SCALE := 14.70
const _TABLE2_CENTER := Vector3(0.0, -0.004815, -0.001092)
const _BOTTOM_BAR := 52.0
const _MENU_EDGE := 120.0
## How far in front of the camera the enlarged menu hangs, the same idea as the garage map.
const _MENU_INSPECT_DISTANCE := 1.35
## Wide enough for a plate name and the Eat here and Takeaway buttons.
const _MENU_W := 4.2
const _MENU_H := 2.6
const _MENU_X := 5.7

@onready var _camera: Camera3D = $Camera3D
@onready var _ui: CanvasLayer = $UI

var _nav := _MenuNav.new()
var _cash: Label
var _status: Label
var _hint: Label
var _back: Button
var _town: Button
var _server: Area3D
var _menu: PanelContainer
var _menu_margin: Control
var _menu_status: Label
var _menu_board: Node3D
var _menu_area: Area3D
var _menu_home := Transform3D.IDENTITY
var _menu_blend := 0.0
var _menu_inspecting := false
var _menu_tween: Tween
var _menu_item_ys: Array[float] = []
var _board_note := ""
var _board_note_left := 0.0
var _say_bubble: Control


func _ready() -> void:
	GameState.current_scene_path = GameState.scene_house_of_pleasure()
	GameState.update_music()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	# Far enough back that the wider room and the bigger booths stay in view.
	_camera.position = Vector3(0.0, 3.0 * _SCALE, 9.0 * _SCALE * 1.42)
	_camera.look_at(Vector3(0.0, 1.55, -2.2) * _SCALE, Vector3.UP)
	_build_restaurant()
	_build_ui()


func _process(delta: float) -> void:
	_update_menu_transform()
	if _board_note_left > 0.0:
		_board_note_left -= delta
		if _board_note_left <= 0.0 and _say_bubble != null:
			_say_bubble.visible = false
	_hint.text = _hint_at(GameState.pointer_position(get_viewport()), get_viewport().gui_get_hovered_control())


func _hint_at(screen_pos: Vector2, hovered: Control) -> String:
	var node: Node = hovered
	while node != null:
		if node.has_meta(&"status_hint"):
			return str(node.get_meta(&"status_hint"))
		node = node.get_parent()
	if hovered != null or _menu.visible:
		return ""
	if _menu_inspecting:
		var choice := _menu_choice_at(screen_pos)
		if not choice.is_empty():
			var item := GameState.house_menu_item(str(choice["id"]))
			var plate := str(item.get("name", "this"))
			if bool(choice["takeaway"]):
				return "Take %s away" % plate
			return "Eat %s here" % plate
		return "Put the menu back"
	if _menu_board_at(screen_pos):
		return "Read the menu"
	if _server_at(screen_pos):
		return "Order food from the menu"
	return ""


func _input(event: InputEvent) -> void:
	if _PlaceDeparture.home_pressed(event):
		get_viewport().set_input_as_handled()
		_leave(true)
	elif _PlaceDeparture.cruise_pressed(event):
		get_viewport().set_input_as_handled()
		_leave(false)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if _menu.visible:
			_close_menu()
		elif _menu_inspecting:
			_hang_menu()
		else:
			_leave(true)
		return
	if event is InputEventMouseButton:
		var click := event as InputEventMouseButton
		if click.pressed and click.button_index == MOUSE_BUTTON_LEFT and not _menu.visible:
			if _menu_inspecting:
				get_viewport().set_input_as_handled()
				var choice := _menu_choice_at(click.position)
				if choice.is_empty():
					_hang_menu()
				else:
					_order_from_board(str(choice["id"]), bool(choice["takeaway"]))
				return
			if _menu_board_at(click.position):
				get_viewport().set_input_as_handled()
				_bring_menu_forward()
				return
			if _server_at(click.position):
				get_viewport().set_input_as_handled()
				_open_menu()
				return
	var viewport := get_viewport()
	if _nav.handle_event(self, event) and viewport != null:
		viewport.set_input_as_handled()


func _leave(home: bool) -> void:
	if home:
		GameState.drive_into_garage = true
		GameState.begin_cruise(GameState.POI_HOUSE_OF_PLEASURE, GameState.POI_GARAGE, GameState.scene_garage())
	else:
		GameState.begin_roam(GameState.POI_HOUSE_OF_PLEASURE)


func _build_restaurant() -> void:
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.18, 0.12, 0.1)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1.0, 0.9, 0.78)
	env.ambient_light_energy = 0.75
	environment.environment = env
	add_child(environment)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-55, -25, 0)
	light.light_color = Color(1.0, 0.9, 0.75)
	light.light_energy = 0.85
	add_child(light)

	var floor := _box(Vector3(_ROOM_W, 0.2 * _SCALE, 13.0 * _SCALE), Vector3(0, -0.1, 0) * _SCALE, _FLOOR)
	floor.name = "Floor"
	_build_carpet()
	_box(Vector3(_ROOM_W, _WALL_H, 0.25 * _SCALE), Vector3(0, 2.6, -5.2) * _SCALE, _CREAM)
	_wallpaper_wall("LeftWall", Vector3(-_ROOM_W * 0.5, 2.6 * _SCALE, -0.2 * _SCALE))
	_wallpaper_wall("RightWall", Vector3(_ROOM_W * 0.5, 2.6 * _SCALE, -0.2 * _SCALE))
	_box(Vector3(_ROOM_W, 0.28 * _SCALE, 0.1 * _SCALE), Vector3(0, 0.55, -5.02) * _SCALE, _RED)
	var sign := _HouseSign.new()
	sign.scale = Vector3.ONE * _SCALE
	sign.position = Vector3(0, 4.2, -4.98) * _SCALE
	add_child(sign)
	_bar_frame("SignFrame", Vector3(0, 4.2, -5.02) * _SCALE, Vector2(5.2, 1.5) * _SCALE)
	_build_menu_board()
	_label_3d("TAKEAWAY", Vector3(-4.6, 3.9, -4.98) * _SCALE, 32, 0.009 * _SCALE, _RED)
	# Four booths down each side of the counter.
	var table_z: Array[float] = [-2.35, -1.05, 0.25, 1.55]
	for i: int in table_z.size():
		_build_table("TableLeft%d" % i, Vector3(-4.38, 0.0, table_z[i]), _TABLE, _TABLE_SCALE * _SCALE * _PROP_GROW, _TABLE_CENTER)
		_build_table("TableRight%d" % i, Vector3(4.22, 0.0, table_z[i]), _TABLE2, _TABLE2_SCALE * _SCALE * _PROP_GROW, _TABLE2_CENTER, PI * 0.5)
	_build_server()
	_build_counter()
	var counter_front := _counter_front()
	_label_3d("ORDER HERE", Vector3(0.0, 0.52 * _SCALE * _PROP_GROW, counter_front + 0.03 * _SCALE), 36, 0.01 * _SCALE, _CREAM)


## Black, red and gray rails, the same bands as the counter front, top and base.
func _bar_frame(frame_name: String, center: Vector3, inner: Vector2, parent: Node3D = null) -> void:
	var frame := Node3D.new()
	frame.name = frame_name
	frame.position = center
	if parent == null:
		add_child(frame)
	else:
		parent.add_child(frame)
	var bands: Array[Dictionary] = [
		{"color": Color(0.62, 0.61, 0.58), "width": 0.04 * _SCALE},
		{"color": Color(0.55, 0.14, 0.15), "width": 0.08 * _SCALE},
		{"color": Color(0.07, 0.06, 0.06), "width": 0.11 * _SCALE},
	]
	var outset := 0.0
	for band: Dictionary in bands:
		var width := float(band["width"])
		_frame_rail(frame, inner, outset, width, band["color"] as Color)
		outset += width


func _frame_rail(frame: Node3D, inner: Vector2, outset: float, width: float, color: Color) -> void:
	var outer := inner + Vector2.ONE * (outset + width) * 2.0
	var opening := inner + Vector2.ONE * outset * 2.0
	var depth := 0.06 * _SCALE
	var rails: Array[Dictionary] = [
		{"size": Vector3(outer.x, width, depth), "pos": Vector3(0, opening.y * 0.5 + width * 0.5, 0)},
		{"size": Vector3(outer.x, width, depth), "pos": Vector3(0, -opening.y * 0.5 - width * 0.5, 0)},
		{"size": Vector3(width, opening.y, depth), "pos": Vector3(-opening.x * 0.5 - width * 0.5, 0, 0)},
		{"size": Vector3(width, opening.y, depth), "pos": Vector3(opening.x * 0.5 + width * 0.5, 0, 0)},
	]
	for rail: Dictionary in rails:
		var mesh := BoxMesh.new()
		mesh.size = rail["size"] as Vector3
		var instance := MeshInstance3D.new()
		var material := StandardMaterial3D.new()
		material.albedo_color = color
		material.roughness = 0.7
		instance.mesh = mesh
		instance.material_override = material
		instance.position = rail["pos"] as Vector3
		frame.add_child(instance)


func _build_table(table_name: String, pos: Vector3, model: PackedScene, model_scale: float, center: Vector3, yaw: float = 0.0) -> void:
	var holder := Node3D.new()
	holder.name = table_name
	holder.position = pos
	holder.rotation.y = yaw
	holder.set_meta("model", model.resource_path)
	var booth := model.instantiate() as Node3D
	booth.scale = Vector3.ONE * model_scale
	# Center the booth on the holder and stand its feet on the floor.
	booth.position = Vector3(-center.x, -center.y, -center.z) * model_scale
	holder.add_child(booth)
	add_child(holder)


func _counter_front() -> float:
	var back := -2.927751
	var depth := 0.910828
	return back + depth * _PROP_GROW


func _build_counter() -> void:
	var counter := Node3D.new()
	counter.name = "Counter"
	add_child(counter)
	var front_z := _COUNTER_FRONT - 0.370265
	var start_x := -_COUNTER_MODULE
	# One row: corner, straight, straight, corner.
	_add_counter_piece(counter, _COUNTER, Vector3(start_x, _COUNTER_LIFT, front_z), 0.0)
	_add_counter_piece(counter, _COUNTER, Vector3(start_x + _COUNTER_MODULE, _COUNTER_LIFT, front_z), 0.0)
	var run_start := start_x - 0.002264
	var run_end := start_x + _COUNTER_MODULE + 1.617718
	_add_counter_piece(counter, _COUNTER_CORNER, Vector3(run_start - 1.19909, _COUNTER_LIFT, front_z + 0.370265 - 0.769007), -PI * 0.5)
	_add_counter_piece(counter, _COUNTER_CORNER, Vector3(run_end + 0.80976, _COUNTER_LIFT, front_z + 0.370265 - 0.378964), 0.0)
	var counter_scale := _SCALE * _PROP_GROW
	counter.scale = Vector3.ONE * counter_scale
	# The bigger counter grows back through the wall. Slide it forward until the corners touch again.
	var back := -2.927751
	counter.position.z = back - back * _PROP_GROW


func _add_counter_piece(counter: Node3D, model: PackedScene, pos: Vector3, yaw: float) -> void:
	var piece := model.instantiate() as Node3D
	piece.position = pos
	piece.rotation.y = yaw
	piece.set_meta("model", model.resource_path)
	counter.add_child(piece)


func _build_server() -> void:
	_server = Area3D.new()
	_server.name = "Server"
	_server.position = Vector3(0.0, 0.0, -4.62) * _SCALE
	_server.collision_layer = 1
	_server.collision_mask = 0
	add_child(_server)
	var crowd := _PEOPLE.instantiate()
	var waitress := crowd.get_node("Waitress") as Node3D
	waitress.get_parent().remove_child(waitress)
	# The figure leaves the imported scene, which owns it and its meshes.
	waitress.owner = null
	for child in waitress.find_children("*", "", true, false):
		child.owner = null
	waitress.set_meta("model", _PEOPLE.resource_path)
	var server_scale := _SERVER_SCALE * _SCALE * _PROP_GROW
	waitress.scale = Vector3.ONE * server_scale
	# Keep the cut at the same place on the scaled figure, under the scaled counter.
	waitress.position.y = _SERVER_CUT * _SCALE - _SERVER_CUT * server_scale
	_server.add_child(waitress)
	crowd.free()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.9, 1.3, 0.9) * _SCALE * _PROP_GROW
	collision.shape = shape
	collision.position = Vector3(0.0, 1.35, 0.16) * _SCALE * _PROP_GROW
	_server.add_child(collision)


func _build_menu_board() -> void:
	var center := Vector3(_MENU_X, 2.95, -5.02) * _SCALE
	_menu_board = Node3D.new()
	_menu_board.name = "MenuBoard"
	_menu_board.position = center
	add_child(_menu_board)
	_box(Vector3(_MENU_W, _MENU_H, 0.08) * _SCALE, Vector3(0.0, 0.0, -0.03 * _SCALE), _WOOD, Vector3.ZERO, _menu_board)
	_bar_frame("MenuFrame", Vector3.ZERO, Vector2(_MENU_W, _MENU_H) * _SCALE, _menu_board)
	_label_3d("MENU", Vector3(0.0, 1.05 * _SCALE, 0.04 * _SCALE), 36, 0.01 * _SCALE, _CREAM, _menu_board)
	var y := 0.55 * _SCALE
	_menu_item_ys.clear()
	var row := 0
	for item: Dictionary in GameState.HOUSE_MENU:
		_menu_item_ys.append(y)
		_menu_label("%s  $%d" % [str(item["name"]), int(item["price"])], Vector3(-1.95 * _SCALE, y, 0.04 * _SCALE))
		_menu_button("EatHere%d" % row, "Eat here", Vector3(0.82 * _SCALE, y, 0.05 * _SCALE))
		_menu_button("Takeaway%d" % row, "Takeaway", Vector3(1.58 * _SCALE, y, 0.05 * _SCALE))
		y -= 0.4 * _SCALE
		row += 1
	_menu_area = Area3D.new()
	_menu_area.name = "MenuArea"
	_menu_area.collision_layer = 1
	_menu_area.collision_mask = 0
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	var frame := 2.0 * (0.04 + 0.08 + 0.11) * _SCALE
	shape.size = Vector3(_MENU_W * _SCALE + frame, _MENU_H * _SCALE + frame, 0.12)
	collision.shape = shape
	_menu_area.add_child(collision)
	_menu_board.add_child(_menu_area)
	_menu_home = _menu_board.global_transform


func _menu_label(text: String, pos: Vector3) -> void:
	var label := Label3D.new()
	label.text = text
	label.position = pos
	label.font_size = 24
	label.pixel_size = 0.006 * _SCALE
	label.modulate = _CREAM
	label.shaded = false
	label.outline_size = 10
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_menu_board.add_child(label)


func _menu_button(node_name: String, text: String, pos: Vector3) -> void:
	var button := Node3D.new()
	button.name = node_name
	button.position = pos
	_menu_board.add_child(button)
	_box(Vector3(0.70, 0.24, 0.02) * _SCALE, Vector3.ZERO, _RED, Vector3.ZERO, button)
	var label := Label3D.new()
	label.text = text
	label.position = Vector3(0.0, 0.0, 0.02 * _SCALE)
	label.font_size = 22
	label.pixel_size = 0.006 * _SCALE
	label.modulate = _CREAM
	label.shaded = false
	label.outline_size = 8
	button.add_child(label)


func _bring_menu_forward() -> void:
	if _menu_board == null or _menu_inspecting:
		return
	_menu_inspecting = true
	if _menu_tween != null:
		_menu_tween.kill()
	_menu_tween = create_tween()
	_menu_tween.tween_property(self, "_menu_blend", 1.0, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _hang_menu() -> void:
	if not _menu_inspecting:
		return
	_menu_inspecting = false
	if _menu_tween != null:
		_menu_tween.kill()
	_menu_tween = create_tween()
	_menu_tween.tween_property(self, "_menu_blend", 0.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func _update_menu_transform() -> void:
	if _menu_board == null:
		return
	if _menu_blend <= 0.0001:
		if not _menu_inspecting:
			_menu_board.global_transform = _menu_home
		return
	var fit := _menu_inspect_fit()
	var face := _menu_home.interpolate_with(_menu_face_transform(), _menu_blend)
	var grown := lerpf(1.0, fit.x, _menu_blend)
	face.basis = face.basis.orthonormalized().scaled(Vector3(grown, grown, grown))
	face.origin += _camera.global_transform.basis.y * lerpf(0.0, fit.y, _menu_blend)
	_menu_board.global_transform = face


func _menu_face_transform() -> Transform3D:
	var cam_xf := _camera.global_transform
	var pos := cam_xf.origin - cam_xf.basis.z * _MENU_INSPECT_DISTANCE
	# The board faces +Z. looking_at aims -Z at the camera, so turn it around.
	var face := Transform3D.IDENTITY.translated(pos).looking_at(cam_xf.origin, Vector3.UP)
	face.basis = face.basis.rotated(face.basis.y, PI)
	return face


func _menu_board_size() -> Vector2:
	var frame := 2.0 * (0.04 + 0.08 + 0.11) * _SCALE
	return Vector2(_MENU_W * _SCALE + frame, _MENU_H * _SCALE + frame)


## Scale and upward shift that keep the framed menu on screen, above the bottom bar.
func _menu_inspect_fit() -> Vector2:
	var vp := _camera.get_viewport().get_visible_rect().size
	var half_px := maxf(vp.y * 0.5, 1.0)
	var half_h := _MENU_INSPECT_DISTANCE * tan(deg_to_rad(_camera.fov) * 0.5)
	var half_w := half_h * vp.x / maxf(vp.y, 1.0)
	var top_px := 20.0
	var bottom_px := _BOTTOM_BAR + 16.0
	var top_limit := half_h * (1.0 - top_px / half_px)
	var bottom_limit := half_h * (1.0 - bottom_px / half_px)
	var board := _menu_board_size()
	var scale := (top_limit + bottom_limit) / board.y
	scale = minf(scale, (half_w * 2.0 - 0.08) / board.x)
	var shift := -bottom_limit + board.y * 0.5 * scale
	return Vector2(scale, shift)


func _menu_hit(screen_pos: Vector2) -> Dictionary:
	var from := _camera.project_ray_origin(screen_pos)
	var to := from + _camera.project_ray_normal(screen_pos) * 100.0
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.collide_with_areas = true
	query.collide_with_bodies = false
	return get_world_3d().direct_space_state.intersect_ray(query)


func _menu_board_at(screen_pos: Vector2) -> bool:
	return _menu_hit(screen_pos).get("collider") == _menu_area


## The Eat here or Takeaway button under the pointer. Empty on the title, the frame, or off the board.
func _menu_choice_at(screen_pos: Vector2) -> Dictionary:
	var hit := _menu_hit(screen_pos)
	if hit.get("collider") != _menu_area or _menu_board == null:
		return {}
	var local := _menu_board.to_local(hit["position"] as Vector3)
	var half_h := 0.12 * _SCALE
	var half_w := 0.35 * _SCALE
	for i: int in _menu_item_ys.size():
		if absf(local.y - _menu_item_ys[i]) > half_h:
			continue
		var item_id := str(GameState.HOUSE_MENU[i]["id"])
		if absf(local.x - 0.82 * _SCALE) <= half_w:
			return {"id": item_id, "takeaway": false}
		if absf(local.x - 1.58 * _SCALE) <= half_w:
			return {"id": item_id, "takeaway": true}
	return {}


func _order_from_board(item_id: String, takeaway: bool = false) -> void:
	var before := GameState.money
	var result := GameState.buy_house_food(item_id, takeaway)
	_refresh_cash()
	if GameState.money == before:
		_show_board_note(result)
		return
	_hang_menu()
	if takeaway:
		_show_seller_line(GameState.house_takeaway_line(item_id))
		return
	if GameState.house_meal_overate:
		_show_board_note(result)
		return
	var item := GameState.house_menu_item(item_id)
	_show_board_note("%s was delicious!" % str(item.get("name", "The plate")))


func _show_board_note(text: String) -> void:
	_board_note = text
	_board_note_left = 3.0
	if _say_bubble == null:
		return
	_say_bubble.call("show_at_width", 0.25)
	_say_bubble.call("set_line", text, Vector2(520, 56), 26)
	_say_bubble.visible = true
	_say_bubble.call("place")


func _show_seller_line(text: String) -> void:
	_board_note = text
	_board_note_left = 3.0
	if _say_bubble == null or _server == null:
		return
	_say_bubble.call("follow_node", _camera, _server, Vector3(0.0, 1.2, 0.0))
	_say_bubble.call("set_line", text, Vector2(760, 56), 26)
	_say_bubble.visible = true
	_say_bubble.call("place")


func _server_at(screen_pos: Vector2) -> bool:
	var from := _camera.project_ray_origin(screen_pos)
	var to := from + _camera.project_ray_normal(screen_pos) * 100.0
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.collide_with_areas = true
	query.collide_with_bodies = false
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return hit.get("collider") == _server


func _open_menu() -> void:
	_menu.visible = true
	_menu_margin.visible = true
	_menu_status.text = "Pick something from the lightest to the heaviest."
	_refresh_cash()
	var buttons: Array = [_back, _town]
	for child: Node in _menu.find_children("*", "Button", true, false):
		buttons.append(child)
	_nav.setup(buttons)


func _close_menu() -> void:
	_menu.visible = false
	_menu_margin.visible = false
	_nav.setup([_back, _town])


func _order(item_id: String, takeaway: bool) -> void:
	var before := GameState.money
	var flavor := GameState.buy_house_food(item_id, takeaway)
	_refresh_cash()
	if GameState.money == before:
		_menu_status.text = flavor
		return
	if takeaway:
		_close_menu()
		_show_seller_line(GameState.house_takeaway_line(item_id))
		return
	_menu_status.text = flavor
	_status.text = flavor


func _build_ui() -> void:
	_say_bubble = _SpeechBubble.instantiate() as Control
	_say_bubble.name = "SpeechBubble"
	_say_bubble.visible = false
	_ui.add_child(_say_bubble)
	_say_bubble.call("show_at_width", 0.25)
	var bar := Control.new()
	bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bar.offset_top = -52.0
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(bar)
	var background := ColorRect.new()
	background.color = Color(0.16, 0.08, 0.08, 0.95)
	background.set_anchors_preset(Control.PRESET_FULL_RECT)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_child(background)
	_cash = Label.new()
	_cash.position = Vector2(18, 13)
	_cash.add_theme_font_size_override(&"font_size", 22)
	bar.add_child(_cash)
	_refresh_cash()
	var hint_layer := CanvasLayer.new()
	hint_layer.layer = 2
	_ui.add_child(hint_layer)
	_hint = Label.new()
	_hint.name = "StatusHint"
	_hint.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_hint.offset_left = 250.0
	_hint.offset_right = -_PlaceDeparture.label_inset()
	_hint.offset_top = -52.0
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_hint.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hint.add_theme_color_override(&"font_color", Color(0.95, 0.9, 0.78))
	_hint.add_theme_font_size_override(&"font_size", 20)
	hint_layer.add_child(_hint)
	var depart := _PlaceDeparture.add_to(bar)
	_back = depart["back"] as Button
	_town = depart["town"] as Button
	_back.set_meta(&"status_hint", "Return to the garage (G)")
	_town.set_meta(&"status_hint", "Cruise around town (D)")
	_back.pressed.connect(_leave.bind(true))
	_town.pressed.connect(_leave.bind(false))

	_menu_margin = Control.new()
	_menu_margin.name = "MenuMargin"
	_menu_margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	_menu_margin.offset_bottom = -_BOTTOM_BAR
	_menu_margin.mouse_filter = Control.MOUSE_FILTER_STOP
	_menu_margin.visible = false
	_menu_margin.gui_input.connect(_on_menu_margin_input)
	_ui.add_child(_menu_margin)
	_menu = PanelContainer.new()
	_menu.name = "FoodMenu"
	_menu.set_anchors_preset(Control.PRESET_FULL_RECT)
	_menu.offset_left = _MENU_EDGE
	_menu.offset_right = -_MENU_EDGE
	_menu.offset_top = 80.0
	_menu.offset_bottom = -(_BOTTOM_BAR + 40.0)
	_menu.visible = false
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.16, 0.1, 0.09, 0.98)
	style.border_color = Color(0.72, 0.42, 0.28)
	style.set_border_width_all(2)
	_menu.add_theme_stylebox_override(&"panel", style)
	_ui.add_child(_menu)
	var margin := MarginContainer.new()
	for edge: StringName in [&"margin_left", &"margin_right", &"margin_top", &"margin_bottom"]:
		margin.add_theme_constant_override(edge, 16)
	_menu.add_child(margin)
	var column := VBoxContainer.new()
	column.add_theme_constant_override(&"separation", 10)
	margin.add_child(column)
	var title := Label.new()
	title.text = "House of Pleasure"
	title.add_theme_font_size_override(&"font_size", 26)
	column.add_child(title)
	var note := Label.new()
	note.text = "Five plates, lightest first. Eat here, or take it with you."
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(note)
	for item: Dictionary in GameState.HOUSE_MENU:
		var row := HBoxContainer.new()
		row.add_theme_constant_override(&"separation", 8)
		column.add_child(row)
		var plate := Label.new()
		plate.text = "%s  —  $%d" % [str(item["name"]), int(item["price"])]
		plate.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(plate)
		var here := Button.new()
		here.text = "Eat here"
		here.set_meta(&"food_id", str(item["id"]))
		here.set_meta(&"status_hint", "Eat %s here" % str(item["name"]))
		here.pressed.connect(_order.bind(str(item["id"]), false))
		row.add_child(here)
		var packed := Button.new()
		packed.text = "Takeaway"
		packed.set_meta(&"food_id", str(item["id"]))
		packed.set_meta(&"status_hint", "Take %s away" % str(item["name"]))
		packed.pressed.connect(_order.bind(str(item["id"]), true))
		row.add_child(packed)
	_menu_status = Label.new()
	_menu_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(_menu_status)
	_status = _menu_status
	var close := Button.new()
	close.text = "Close menu (Esc)"
	close.set_meta(&"status_hint", "Close the menu (Esc)")
	close.pressed.connect(_close_menu)
	column.add_child(close)
	_nav.setup([_back, _town])


func _on_menu_margin_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var click := event as InputEventMouseButton
		if click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
			_close_menu()
			_menu_margin.accept_event()


func _refresh_cash() -> void:
	_cash.text = "Bankroll: $%d" % GameState.money


func _wallpaper_wall(wall_name: String, pos: Vector3) -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.25, _OLD_WALL_H, 10.0) * _SCALE
	var instance := MeshInstance3D.new()
	instance.name = wall_name
	instance.mesh = mesh
	instance.material_override = _wallpaper_material()
	instance.position = pos
	add_child(instance)


func _build_carpet() -> void:
	var depth := _CARPET_DEPTH * _SCALE * _CARPET_GROW
	var width := depth * float(_CARPET.get_width()) / float(_CARPET.get_height())
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(width, depth)
	var carpet := MeshInstance3D.new()
	carpet.name = "Carpet"
	carpet.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_texture = _CARPET
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	material.texture_repeat = false
	material.roughness = 0.92
	carpet.material_override = material
	carpet.position = Vector3(0.0, 0.012 * _SCALE, _CARPET_Z)
	add_child(carpet)


func _wallpaper_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = _WALLPAPER
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	material.roughness = 0.88
	# One sheet of the print is about 2.4 m tall on the wall, and it tiles.
	material.uv1_triplanar = true
	material.uv1_world_triplanar = true
	material.uv1_scale = Vector3(0.42, 0.42, 0.42) / _SCALE
	return material


func _box(size: Vector3, pos: Vector3, color: Color, rot: Vector3 = Vector3.ZERO, parent: Node3D = null) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var instance := MeshInstance3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.82
	instance.mesh = mesh
	instance.material_override = material
	instance.position = pos
	instance.rotation = rot
	if parent == null:
		add_child(instance)
	else:
		parent.add_child(instance)
	return instance


func _label_3d(text: String, pos: Vector3, font_size: int, pixel_size: float, color: Color, parent: Node3D = null) -> void:
	var label := Label3D.new()
	label.text = text
	label.position = pos
	label.font_size = font_size
	label.pixel_size = pixel_size
	label.modulate = color
	label.shaded = false
	label.outline_size = 10
	if parent == null:
		add_child(label)
	else:
		parent.add_child(label)
