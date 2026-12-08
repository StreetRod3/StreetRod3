extends Control

const _RANGE_METERS := 70.0
const _MIN_ROAD_PX := 3.0
## Matches the driveway width the city is built with, in meters.
const _DRIVEWAY_WIDTH := 9.0
const _BACKGROUND := Color(0.055, 0.065, 0.075, 0.55)
const _ROAD_EDGE := Color(0.72, 0.72, 0.68, 0.9)
const _ROAD_FILL := Color(0.24, 0.27, 0.29, 1.0)
const _PLAYER_COLOR := Color(1.0, 0.88, 0.32, 1.0)
## Landmarks by kind. Water, parks and lots are cut to the dial; the rest show whole or not at all.
const _LANDMARK_COLORS := {
	"river": Color(0.2, 0.3, 0.38, 1.0),
	"park": Color(0.2, 0.36, 0.18, 1.0),
	"lot": Color(0.3, 0.31, 0.32, 1.0),
	"arch": Color(0.85, 0.86, 0.9, 1.0),
	"stadium": Color(0.78, 0.76, 0.72, 1.0),
	"courthouse": Color(0.78, 0.74, 0.64, 1.0),
	"church": Color(0.42, 0.2, 0.17, 1.0),
	"smokestack": Color(0.36, 0.18, 0.14, 1.0),
}
const _GROUND_KINDS: Array[String] = ["river", "park", "lot"]
const _POI_COLORS := {
	"garage": Color(0.32, 0.76, 1.0, 1.0),
	"drive-in": Color(1.0, 0.38, 0.31, 1.0),
	"gas-station": Color(1.0, 0.78, 0.25, 1.0),
	"royal-rods": Color(0.54, 0.9, 0.48, 1.0),
	"highway": Color(0.85, 0.85, 0.9, 1.0),
}

var _streets: Array[Dictionary] = []
var _buildings: Array = []
var _landmarks: Array = []
var _pois: Dictionary = {}
var _center := Vector2.ZERO
var _heading := 0.0
var _scale := 1.0
var _map_center := Vector2.ZERO
var _map_radius := 0.0
var _destination_poi: String = ""
var _initialized := false


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	resized.connect(queue_redraw)


func set_track(track: Dictionary) -> void:
	_streets = _collect_streets(track)
	_buildings = track.get("buildings", [])
	_landmarks = track.get("landmarks", [])
	_pois = track.get("pois", {})
	_initialized = true
	queue_redraw()


func _collect_streets(track: Dictionary) -> Array[Dictionary]:
	var streets: Array[Dictionary] = []
	var seen := {}
	var nodes: Dictionary = track.get("nodes", {})
	for road: Dictionary in track.get("roads", []):
		var from_id := int(road["from"])
		var to_id := int(road["to"])
		var key := "%d-%d" % [mini(from_id, to_id), maxi(from_id, to_id)]
		if seen.has(key) or not nodes.has(from_id) or not nodes.has(to_id):
			continue
		seen[key] = true
		streets.append({
			"a": Vector2(float(nodes[from_id]["x"]), float(nodes[from_id]["y"])),
			"b": Vector2(float(nodes[to_id]["x"]), float(nodes[to_id]["y"])),
			"width": float(road["width"]),
		})
	var pois: Dictionary = track.get("pois", {})
	for poi_id: String in pois:
		var poi: Dictionary = pois[poi_id]
		var join: Dictionary = nodes.get(int(poi["at"]), {})
		if join.is_empty():
			continue
		streets.append({
			"a": Vector2(float(poi["x"]), float(poi["y"])),
			"b": Vector2(float(join["x"]), float(join["y"])),
			"width": _DRIVEWAY_WIDTH,
		})
	return streets


func set_view(position: Vector3, yaw: float) -> void:
	var new_center := Vector2(position.x, position.z)
	if _center.distance_squared_to(new_center) < 0.64 and absf(wrapf(yaw - _heading, -PI, PI)) < 0.035:
		return
	_center = new_center
	_heading = yaw
	queue_redraw()


func _draw() -> void:
	var diameter := minf(size.x, size.y)
	if diameter <= 0.0:
		return
	_map_center = size * 0.5
	_map_radius = diameter * 0.5 - 4.0
	_scale = (_map_radius - 7.0) / _RANGE_METERS

	draw_circle(_map_center, _map_radius - 1.0, _BACKGROUND)

	draw_set_transform(_map_center, _heading)
	if _initialized:
		_draw_grounds()
		_draw_roads()
		_draw_buildings()
		_draw_landmarks()
	draw_set_transform(Vector2.ZERO)

	_draw_player()
	var ui_scale := maxf(minf(size.x, size.y) / 156.0, 0.5)
	draw_arc(_map_center, _map_radius - 1.0, 0.0, TAU, 64, Color(0.78, 0.8, 0.78, 0.9), 2.0 * ui_scale, true)

	if _initialized:
		draw_set_transform(_map_center, _heading)
		_draw_pois()
		draw_set_transform(Vector2.ZERO)


func _dial_polygon(radius: float, segments: int = 64) -> PackedVector2Array:
	var dial := PackedVector2Array()
	for i: int in segments:
		var a := TAU * float(i) / float(segments)
		dial.append(Vector2(cos(a), sin(a)) * radius)
	return dial


func _draw_roads() -> void:
	var reach := _map_radius - 1.0
	var dial := _dial_polygon(reach, 64)
	# Edges first, then fills, so junctions and driveways merge into one paved shape.
	for pass_index: int in 2:
		var color := _ROAD_EDGE if pass_index == 0 else _ROAD_FILL
		var extra_width := 2.0 if pass_index == 0 else 0.0
		for street: Dictionary in _streets:
			var a: Vector2 = _local_position(street["a"].x, street["a"].y)
			var b: Vector2 = _local_position(street["b"].x, street["b"].y)
			var delta := b - a
			var len_sq := delta.length_squared()
			if len_sq < 0.0001:
				continue
			var width := maxf(float(street["width"]) * _scale, _MIN_ROAD_PX) + extra_width
			var half_w := width * 0.5
			var closest := Geometry2D.get_closest_point_to_segment(Vector2.ZERO, a, b)
			if closest.length_squared() > (reach + half_w) * (reach + half_w):
				continue
			var length := sqrt(len_sq)
			var dir := delta / length
			var norm := Vector2(-dir.y, dir.x)
			var side := norm * half_w
			var cap := dir * half_w
			var quad := PackedVector2Array([
				a - cap - side,
				a - cap + side,
				b + cap + side,
				b + cap - side,
			])
			if (a - cap).length() + half_w <= reach and (b + cap).length() + half_w <= reach:
				draw_colored_polygon(quad, color)
			else:
				for part: PackedVector2Array in Geometry2D.intersect_polygons(quad, dial):
					draw_colored_polygon(part, color)


func _draw_buildings() -> void:
	for building: Dictionary in _buildings:
		var center := _local_position(float(building["x"]), float(building["y"]))
		var half_size := Vector2(float(building["w"]), float(building["d"])) * _scale * 0.5
		if center.length() + half_size.length() > _map_radius - 7.0:
			continue
		var color: Color = building.get("color", Color(0.42, 0.4, 0.36, 1.0))
		draw_rect(Rect2(center - half_size, half_size * 2.0), color.darkened(0.18), true)


func _draw_grounds() -> void:
	var dial := _dial_polygon(_map_radius - 1.0, 64)
	for landmark: Dictionary in _landmarks:
		var kind := str(landmark["kind"])
		if not _GROUND_KINDS.has(kind):
			continue
		var area := TrackFile.landmark_footprint(landmark)
		var shape := PackedVector2Array([
			_local_position(area.position.x, area.position.y),
			_local_position(area.end.x, area.position.y),
			_local_position(area.end.x, area.end.y),
			_local_position(area.position.x, area.end.y),
		])
		for part: PackedVector2Array in Geometry2D.intersect_polygons(shape, dial):
			draw_colored_polygon(part, _LANDMARK_COLORS[kind])


func _draw_landmarks() -> void:
	for landmark: Dictionary in _landmarks:
		var kind := str(landmark["kind"])
		if _GROUND_KINDS.has(kind):
			continue
		var color: Color = _LANDMARK_COLORS.get(kind, Color(0.6, 0.58, 0.54, 1.0))
		var area := TrackFile.landmark_footprint(landmark)
		var center := _local_position(area.get_center().x, area.get_center().y)
		var half_size := area.size * _scale * 0.5
		if center.length() + half_size.length() > _map_radius - 7.0:
			continue
		if kind == "stadium" or kind == "smokestack":
			draw_circle(center, half_size.x, color)
		else:
			draw_rect(Rect2(center - half_size, half_size * 2.0), color, true)


func set_destination_poi(poi_id: String) -> void:
	if _destination_poi == poi_id:
		return
	_destination_poi = poi_id
	queue_redraw()


func get_destination_poi() -> String:
	return _destination_poi


func get_poi_color(poi_id: String) -> Color:
	return _POI_COLORS.get(poi_id, Color(0.9, 0.9, 0.9, 1.0))


func _draw_pois() -> void:
	var ui_scale := maxf(minf(size.x, size.y) / 156.0, 0.5)
	var half_size := 4.0 * ui_scale
	var edge_distance := _map_radius - 1.0
	for poi_id: String in _pois:
		var poi: Dictionary = _pois[poi_id]
		var relative := _local_position(float(poi["x"]), float(poi["y"]))
		var marker_center := relative
		if relative.length() > edge_distance:
			marker_center = relative.normalized() * edge_distance
		var marker := Rect2(marker_center - Vector2(half_size, half_size), Vector2(half_size * 2.0, half_size * 2.0))
		draw_rect(marker.grow(1.5 * ui_scale), Color(0.04, 0.05, 0.06, 1.0), true)
		draw_rect(marker, _POI_COLORS.get(poi_id, Color(0.9, 0.9, 0.9, 1.0)), true)
		if poi_id == _destination_poi:
			var border := marker.grow(2.5 * ui_scale)
			draw_rect(border.grow(1.0 * ui_scale), Color(0.04, 0.05, 0.06, 0.95), false, 1.0 * ui_scale)
			draw_rect(border, Color(1.0, 0.92, 0.25, 1.0), false, 2.0 * ui_scale)
			draw_rect(marker.grow(0.5 * ui_scale), Color(0.04, 0.05, 0.06, 0.95), false, 1.0 * ui_scale)


func _draw_player() -> void:
	var ui_scale := maxf(minf(size.x, size.y) / 156.0, 0.5)
	var forward := Vector2.UP
	var side := Vector2.RIGHT
	var tip := _map_center + forward * (9.0 * ui_scale)
	var rear := _map_center - forward * (5.5 * ui_scale)
	var half_w := 5.0 * ui_scale
	draw_colored_polygon(
		PackedVector2Array([tip, rear + side * half_w, rear - side * half_w]),
		_PLAYER_COLOR
	)
	draw_polyline(
		PackedVector2Array([tip, rear + side * half_w, rear - side * half_w, tip]),
		Color(0.08, 0.09, 0.1, 1.0),
		1.2 * ui_scale,
		true
	)


func _local_position(world_x: float, world_z: float) -> Vector2:
	return Vector2(-(world_x - _center.x) * _scale, -(world_z - _center.y) * _scale)
