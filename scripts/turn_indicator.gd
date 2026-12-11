extends Control

var _is_left := false
var _active := false
var _blink_timer: float = 0.0


func setup(is_left: bool) -> void:
	_is_left = is_left
	_active = false
	_blink_timer = 0.0
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	queue_redraw()


func set_indicator_active(active: bool) -> void:
	_active = active
	if not active:
		_blink_timer = 0.0
		visible = false
	else:
		visible = true
	queue_redraw()


func is_indicator_active() -> bool:
	return _active


func _process(delta: float) -> void:
	if _active:
		_blink_timer += delta
		var should_be_visible := fmod(_blink_timer, 0.5) < 0.28
		if visible != should_be_visible:
			visible = should_be_visible
			queue_redraw()
	else:
		_blink_timer = 0.0
		if visible:
			visible = false
			queue_redraw()


func _draw() -> void:
	if not visible:
		return
	var w := size.x
	var h := size.y
	# Draw glowing emerald/amber turn chevron arrow
	var col_glow := Color(0.1, 0.95, 0.3, 0.45)
	var col_fill := Color(0.2, 1.0, 0.4, 0.95)
	var col_core := Color(0.9, 1.0, 0.9, 1.0)
	var pts := PackedVector2Array()
	if _is_left:
		# Points pointing Left: <
		pts.append(Vector2(w * 0.15, h * 0.5))
		pts.append(Vector2(w * 0.55, h * 0.15))
		pts.append(Vector2(w * 0.55, h * 0.35))
		pts.append(Vector2(w * 0.85, h * 0.35))
		pts.append(Vector2(w * 0.85, h * 0.65))
		pts.append(Vector2(w * 0.55, h * 0.65))
		pts.append(Vector2(w * 0.55, h * 0.85))
	else:
		# Points pointing Right: >
		pts.append(Vector2(w * 0.85, h * 0.5))
		pts.append(Vector2(w * 0.45, h * 0.15))
		pts.append(Vector2(w * 0.45, h * 0.35))
		pts.append(Vector2(w * 0.15, h * 0.35))
		pts.append(Vector2(w * 0.15, h * 0.65))
		pts.append(Vector2(w * 0.45, h * 0.65))
		pts.append(Vector2(w * 0.45, h * 0.85))

	draw_colored_polygon(pts, col_fill)
	draw_polyline(pts, col_glow, 2.5, true)
	if _is_left:
		draw_line(Vector2(w * 0.3, h * 0.5), Vector2(w * 0.8, h * 0.5), col_core, 1.5)
	else:
		draw_line(Vector2(w * 0.7, h * 0.5), Vector2(w * 0.2, h * 0.5), col_core, 1.5)
