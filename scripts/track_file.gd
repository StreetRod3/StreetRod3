class_name TrackFile
extends RefCounted

## Loader and validator for `.trk` race-track graphs.
## See `docs/track-format.md`.

const _TrackTerrain := preload("res://scripts/track_terrain.gd")
const _SceneryModels := preload("res://scripts/scenery_models.gd")

const NODE_START := "start"
const NODE_FINISH := "finish"
const NODE_REGULAR := "regular"

const ROAD_REGULAR := "regular"
const ROAD_NARROW := "narrow"
const ROAD_NARROW_LEFT := "narrow-left"
const ROAD_NARROW_RIGHT := "narrow-right"
const ROAD_NARROW_BOTH := "narrow-both"
const ROAD_NARROW_OBSTACLE := "narrow-obstacle"
const ROAD_NARROW_LEFT_OBSTACLE := "narrow-left-obstacle"
const ROAD_NARROW_RIGHT_OBSTACLE := "narrow-right-obstacle"
const ROAD_NARROW_BOTH_OBSTACLE := "narrow-both-obstacle"
const ROAD_BRIDGE := "bridge"
const ROAD_GRAVEL := "gravel"

const SURFACE_REGULAR := "regular"
const SURFACE_DRY := "dry"
const SURFACE_WET := "wet"
const SURFACE_ICY := "icy"

const DEFAULT_WIDTH := 8.0
## The steepest a node may bank the road, in degrees either way.
const BANK_MAX_DEG := 45.0
## With `auto_bank`, each corner leans so a car at this speed, 108 km/h, needs no grip to take it,
## up to `AUTO_BANK_MAX_DEG`.
const AUTO_BANK_MPS := 30.0
const AUTO_BANK_MAX_DEG := 30.0
const _GRAVITY := 9.81
## How the race rounds a corner, as race_track.gd's `_fillet_cut()` does: the curve starts this
## share of the way along each road, no more than 80 m out, and a turn under ~3.5° stays sharp.
const _CORNER_SHARE := 0.4
const _CORNER_MAX_CUT := 80.0
const _CORNER_MIN_TURN := 0.06

const STYLE_CIRCUIT := "circuit"
const STYLE_STREET := "street"
const STYLE_MOUNTAIN := "mountain"
const STYLE_AQUEDUCT := "aqueduct"
const _STYLES := [STYLE_CIRCUIT, STYLE_STREET, STYLE_MOUNTAIN, STYLE_AQUEDUCT]
const SCENERY_KINDS := [
	"tree", "big_tree", "bare_tree", "pole", "gantry", "dash", "finish", "dark_streak",
	"shrub", "bush", "post", "rock", "boulder_side", "rockfall_left", "rockfall_right", "road_boulder", "road_rock",
	"road_work_sign", "barricade", "speed_sign", "narrows_sign", "curves_sign", "curves_back_sign", "chevron_left", "chevron_right",
	"joint", "gutter", "drain", "stain", "slab", "fin", "dumpster", "grass",
]
## Scenery kinds turned by their `rot`, in degrees counterclockwise seen from above. Every model
## kind (scenery_models.gd) turns too: see `scenery_turns()`.
const TURNING_SCENERY_KINDS := ["grass"]

const _NODE_TYPES := [NODE_START, NODE_FINISH, NODE_REGULAR]
const _ROAD_TYPES := [
	ROAD_REGULAR,
	ROAD_NARROW,
	ROAD_NARROW_LEFT,
	ROAD_NARROW_RIGHT,
	ROAD_NARROW_BOTH,
	ROAD_NARROW_OBSTACLE,
	ROAD_NARROW_LEFT_OBSTACLE,
	ROAD_NARROW_RIGHT_OBSTACLE,
	ROAD_NARROW_BOTH_OBSTACLE,
	ROAD_BRIDGE,
	ROAD_GRAVEL,
]
const _SURFACES := [SURFACE_REGULAR, SURFACE_DRY, SURFACE_WET, SURFACE_ICY]
const ROOF_FLAT := "flat"
const ROOF_HIP := "hip"
const ROOF_GABLE := "gable"
const _ROOFS := [ROOF_FLAT, ROOF_HIP, ROOF_GABLE]
## What a city's `landmarks` may build, each with its sizes when left out: `w` and `d` across a
## box, `r` a round one's radius, `h` its height, in meters.
const LANDMARK_SIZES := {
	"arch": {"h": 100.0},
	"river": {"w": 400.0, "d": 400.0},
	"park": {"w": 40.0, "d": 40.0},
	"lot": {"w": 24.0, "d": 24.0},
	"stadium": {"r": 30.0, "h": 19.0},
	"courthouse": {"w": 20.0, "h": 11.0},
	"church": {"w": 12.0, "d": 22.0, "h": 9.0},
	"smokestack": {"r": 2.0, "h": 36.0},
}
## The arch's legs stand this share of its height apart, outside to outside, and are this
## share of its height across at the foot.
const ARCH_SPAN := 1.05
const ARCH_FOOT := 0.0857


static func load_path(path: String) -> Dictionary:
	var empty := _empty_result()
	if path.is_empty():
		empty.errors.append("Track path is empty.")
		return empty
	if not FileAccess.file_exists(path):
		empty.errors.append("Track file not found: %s" % path)
		return empty
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		empty.errors.append("Could not open track file: %s" % path)
		return empty
	var text := file.get_as_text()
	file.close()
	return parse_text(text, path)


static func parse_text(text: String, source: String = "") -> Dictionary:
	var result := _empty_result()
	result.source = source
	var json := JSON.new()
	var err := json.parse(text)
	if err != OK:
		result.errors.append("Invalid JSON in %s (line %d): %s" % [
			source if not source.is_empty() else "<memory>",
			json.get_error_line(),
			json.get_error_message(),
		])
		return result
	if typeof(json.data) != TYPE_DICTIONARY:
		result.errors.append("Track root must be a JSON object.")
		return result
	var root: Dictionary = json.data
	result.name = str(root.get("name", ""))
	result.style = str(root.get("style", STYLE_CIRCUIT))
	result.jumps = bool(root.get("jumps", false))
	result.auto_bank = bool(root.get("auto_bank", false))
	result.loop = bool(root.get("loop", false))
	result.laps = maxi(int(root.get("laps", 1)), 1)
	result.sky = str(root.get("sky", "day"))
	if not _STYLES.has(result.style):
		result.errors.append("Unknown track style `%s`." % result.style)
	_parse_nodes(root, result)
	_parse_roads(root, result)
	_parse_pois(root, result)
	_parse_buildings(root, result)
	_parse_landmarks(root, result)
	_parse_scenery(root, result)
	result.terrain = _TrackTerrain.from_file(root.get("terrain"), result.errors)
	if result.errors.is_empty():
		_build_race_path(result)
	return result


## Track `x` is world X, track `y` is world Z, track `z` is height (world Y).
static func world_position(node: Dictionary) -> Vector3:
	return Vector3(float(node.get("x", 0.0)), float(node.get("z", 0.0)), float(node.get("y", 0.0)))


static func _empty_result() -> Dictionary:
	return {
		"source": "",
		"name": "",
		"nodes": {}, # id -> node dict
		"node_order": [], # ids in file order
		"roads": [],
		"start_id": 0,
		"finish_ids": [],
		"path_ids": [],
		"pois": {}, # poi id -> poi dict
		"poi_order": [],
		"buildings": [], # scenery boxes: x, y, w, d, h, color, sign, roof
		"landmarks": [], # a city's set pieces: kind, x, y, and the sizes in LANDMARK_SIZES
		"style": STYLE_CIRCUIT,
		"jumps": false, # cars can leave the road where it drops away
		"auto_bank": false, # every corner banks by how tight it is, over the nodes' own banks
		"loop": false, # the course comes back round to the start, which is also the finish
		"laps": 1, # times round a loop
		"sky": "day", # a sky in skies.gd
		"scenery": [], # what stands beside a street track: kind, x, y
		"terrain": null, # painted ground, a track_terrain.gd; empty when nothing is painted
		"errors": [],
		"warnings": [],
	}


static func _parse_nodes(root: Dictionary, result: Dictionary) -> void:
	if not root.has("nodes") or typeof(root["nodes"]) != TYPE_ARRAY:
		result.errors.append("Track must contain a `nodes` array.")
		return
	for raw: Variant in root["nodes"]:
		if typeof(raw) != TYPE_DICTIONARY:
			result.errors.append("Each node must be a JSON object.")
			continue
		var node: Dictionary = raw
		if not node.has("id"):
			result.errors.append("Node is missing `id`.")
			continue
		var id := int(node["id"])
		if result.nodes.has(id):
			result.errors.append("Duplicate node id %d." % id)
			continue
		if not node.has("x") or not node.has("y"):
			result.errors.append("Node %d must have numeric `x` and `y`." % id)
			continue
		var ntype := str(node.get("type", NODE_REGULAR)).strip_edges().to_lower()
		if ntype.is_empty():
			ntype = NODE_REGULAR
		if not _NODE_TYPES.has(ntype):
			result.warnings.append("Node %d has unknown type `%s`; using regular." % [id, ntype])
			ntype = NODE_REGULAR
		var parsed := {
			"id": id,
			"x": float(node["x"]),
			"y": float(node["y"]),
			"z": _node_height(node, id, result),
			"type": ntype,
			"left": float(node.get("left", 0.0)),
			"right": float(node.get("right", 0.0)),
			"rail": bool(node.get("rail", false)),
			"sharp": bool(node.get("sharp", false)),
			"bank": _node_bank(node, id, result),
		}
		result.nodes[id] = parsed
		result.node_order.append(id)
		if ntype == NODE_START:
			if result.start_id != 0:
				result.warnings.append("Multiple start nodes; keeping id %d." % result.start_id)
			else:
				result.start_id = id
		elif ntype == NODE_FINISH:
			result.finish_ids.append(id)
	if result.nodes.is_empty():
		result.errors.append("Track has no valid nodes.")
	if result.start_id == 0 and not result.node_order.is_empty():
		result.start_id = int(result.node_order[0])
		result.warnings.append("No start node; using first node %d." % result.start_id)
	if result.finish_ids.is_empty() and not result.node_order.is_empty():
		var last_id := int(result.node_order[result.node_order.size() - 1])
		result.finish_ids.append(last_id)
		# A loop finishes on its start, so it has no finish node.
		if not result.loop:
			result.warnings.append("No finish node; using last node %d." % last_id)


## How far the road leans across at a node, in degrees: above 0 the driver's left edge is
## higher, for a bend to the right. Missing or not a number is flat; past `BANK_MAX_DEG` is held to it.
static func _node_bank(node: Dictionary, id: int, result: Dictionary) -> float:
	if not node.has("bank"):
		return 0.0
	var raw: Variant = node["bank"]
	if typeof(raw) != TYPE_FLOAT and typeof(raw) != TYPE_INT:
		result.warnings.append("Node %d has a non-numeric `bank`; using 0." % id)
		return 0.0
	var bank := float(raw)
	if absf(bank) > BANK_MAX_DEG:
		result.warnings.append("Node %d banks %s degrees; held to %d." % [id, str(bank), int(BANK_MAX_DEG)])
		bank = clampf(bank, -BANK_MAX_DEG, BANK_MAX_DEG)
	return bank


## The bank `auto_bank` gives the corner at `corner`, coming from `before` and going on to `after`
## (planar x, y), in degrees: into the turn, as steep as a car at `AUTO_BANK_MPS` needs to go round
## the curve the race makes there with no grip, up to `AUTO_BANK_MAX_DEG`. 0 on a straight.
static func auto_bank_deg(before: Vector2, corner: Vector2, after: Vector2) -> float:
	var into := corner - before
	var out := after - corner
	if into.length() < 0.05 or out.length() < 0.05:
		return 0.0
	var turn := acos(clampf(into.normalized().dot(out.normalized()), -1.0, 1.0))
	if turn < _CORNER_MIN_TURN:
		return 0.0
	var cut := minf(_CORNER_MAX_CUT, minf(into.length(), out.length()) * _CORNER_SHARE)
	# The circle that meets both roads `cut` from the corner.
	var radius := cut / tan(turn * 0.5)
	var lean := minf(rad_to_deg(atan(AUTO_BANK_MPS * AUTO_BANK_MPS / (_GRAVITY * maxf(radius, 0.1)))), AUTO_BANK_MAX_DEG)
	# The map's +Y is ahead and -X the driver's right, so a right turn crosses positive, and leaning
	# into it lifts the left edge: a bank above 0.
	return lean * signf(into.cross(out))


## Missing `z`, or a value that is not a number, is ground level.
static func _node_height(node: Dictionary, id: int, result: Dictionary) -> float:
	if not node.has("z"):
		return 0.0
	var raw: Variant = node["z"]
	if typeof(raw) != TYPE_FLOAT and typeof(raw) != TYPE_INT:
		result.warnings.append("Node %d has a non-numeric `z`; using 0." % id)
		return 0.0
	return float(raw)


static func _parse_roads(root: Dictionary, result: Dictionary) -> void:
	if not root.has("roads") or typeof(root["roads"]) != TYPE_ARRAY:
		result.errors.append("Track must contain a `roads` array.")
		return
	for raw: Variant in root["roads"]:
		if typeof(raw) != TYPE_DICTIONARY:
			result.errors.append("Each road must be a JSON object.")
			continue
		var road: Dictionary = raw
		if not road.has("from") or not road.has("to"):
			result.errors.append("Road is missing `from` or `to`.")
			continue
		var from_id := int(road["from"])
		var to_id := int(road["to"])
		if not result.nodes.has(from_id) or not result.nodes.has(to_id):
			result.errors.append("Road %d -> %d references an unknown node." % [from_id, to_id])
			continue
		if from_id == to_id:
			result.errors.append("Road %d -> %d starts and ends on the same node." % [from_id, to_id])
			continue
		var rtype := str(road.get("type", ROAD_REGULAR)).strip_edges().to_lower()
		if rtype.is_empty():
			rtype = ROAD_REGULAR
		if rtype == ROAD_NARROW:
			rtype = ROAD_NARROW_BOTH
		elif rtype == ROAD_NARROW_OBSTACLE:
			rtype = ROAD_NARROW_BOTH_OBSTACLE
		if not _ROAD_TYPES.has(rtype):
			result.warnings.append(
				"Road %d -> %d has unknown type `%s`; using regular." % [from_id, to_id, rtype]
			)
			rtype = ROAD_REGULAR
		var surface := str(road.get("surface", SURFACE_REGULAR)).strip_edges().to_lower()
		if surface.is_empty():
			surface = SURFACE_REGULAR
		if not _SURFACES.has(surface):
			result.warnings.append(
				"Road %d -> %d has unknown surface `%s`; using regular." % [from_id, to_id, surface]
			)
			surface = SURFACE_REGULAR
		var width := DEFAULT_WIDTH
		if road.has("width"):
			width = float(road["width"])
		if width <= 0.0:
			result.warnings.append(
				"Road %d -> %d has non-positive width; using %.1f." % [from_id, to_id, DEFAULT_WIDTH]
			)
			width = DEFAULT_WIDTH
		var parsed := {
			"from": from_id,
			"to": to_id,
			"width": width,
			"type": rtype,
			"surface": surface,
		}
		if road.has("speed"):
			var raw_speed: Variant = road["speed"]
			if (typeof(raw_speed) != TYPE_INT and typeof(raw_speed) != TYPE_FLOAT) or int(raw_speed) <= 0:
				result.warnings.append(
					"Road %d -> %d has a bad speed limit; leaving it off." % [from_id, to_id]
				)
			else:
				parsed["speed"] = int(raw_speed)
		result.roads.append(parsed)


static func _build_race_path(result: Dictionary) -> void:
	var outgoing: Dictionary = {}
	for road: Dictionary in result.roads:
		var from_id: int = road["from"]
		if not outgoing.has(from_id):
			outgoing[from_id] = []
		outgoing[from_id].append(road)
	var finish_set: Dictionary = {}
	if result.loop:
		# Round and back to the start, which ends the lap. The path ends on the start again.
		finish_set[int(result.start_id)] = true
	else:
		for fid: int in result.finish_ids:
			finish_set[int(fid)] = true
	var path: Array[int] = []
	var used: Dictionary = {}
	var current: int = int(result.start_id)
	path.append(current)
	var guard := 0
	while guard < result.roads.size() + 2:
		guard += 1
		if finish_set.has(current) and path.size() > 1:
			break
		var choices: Array = outgoing.get(current, [])
		var next_road: Dictionary = {}
		for road: Dictionary in choices:
			var key := "%d>%d" % [road["from"], road["to"]]
			if used.has(key):
				continue
			next_road = road
			break
		if next_road.is_empty():
			break
		var key := "%d>%d" % [next_road["from"], next_road["to"]]
		used[key] = true
		current = int(next_road["to"])
		path.append(current)
	if path.size() < 2:
		result.errors.append("Could not walk a race path from start to finish.")
		return
	if result.loop:
		if path[path.size() - 1] != int(result.start_id) or path.size() < 4:
			result.errors.append("A loop needs at least three nodes and a road from the last back to the start.")
			return
	elif not finish_set.has(path[path.size() - 1]):
		result.warnings.append("Race path does not end on a finish node.")
	result.path_ids = path


static func normalize_road_type(rtype: String) -> String:
	var t := rtype.strip_edges().to_lower()
	if t == ROAD_NARROW:
		return ROAD_NARROW_BOTH
	if t == ROAD_NARROW_OBSTACLE:
		return ROAD_NARROW_BOTH_OBSTACLE
	return t


static func narrows_left(rtype: String) -> bool:
	var t := normalize_road_type(rtype)
	return (
		t == ROAD_NARROW_LEFT
		or t == ROAD_NARROW_BOTH
		or t == ROAD_NARROW_LEFT_OBSTACLE
		or t == ROAD_NARROW_BOTH_OBSTACLE
	)


static func narrows_right(rtype: String) -> bool:
	var t := normalize_road_type(rtype)
	return (
		t == ROAD_NARROW_RIGHT
		or t == ROAD_NARROW_BOTH
		or t == ROAD_NARROW_RIGHT_OBSTACLE
		or t == ROAD_NARROW_BOTH_OBSTACLE
	)


static func obstacle_left(rtype: String) -> bool:
	var t := normalize_road_type(rtype)
	return t == ROAD_NARROW_LEFT_OBSTACLE or t == ROAD_NARROW_BOTH_OBSTACLE


static func obstacle_right(rtype: String) -> bool:
	var t := normalize_road_type(rtype)
	return t == ROAD_NARROW_RIGHT_OBSTACLE or t == ROAD_NARROW_BOTH_OBSTACLE


## Driveable extents from the centerline: `x` = left, `y` = right, both positive.
static func driveable_extents(full_width: float, rtype: String) -> Vector2:
	var width := maxf(full_width, 1.0)
	var half := width * 0.5
	var inset := width / 3.0
	var left := half
	var right := half
	if narrows_left(rtype):
		left = maxf(half - inset, 0.4)
	if narrows_right(rtype):
		right = maxf(half - inset, 0.4)
	return Vector2(left, right)


## World points from one point of interest to another: the driveway, the street nodes, then the destination driveway.
## Empty when either id is missing or no directed roads connect their street nodes.
static func cruise_route(result: Dictionary, from_poi: String, to_poi: String) -> Array[Vector3]:
	var points: Array[Vector3] = []
	var pois: Dictionary = result.get("pois", {})
	if not pois.has(from_poi) or not pois.has(to_poi):
		return points
	var origin: Dictionary = pois[from_poi]
	var dest: Dictionary = pois[to_poi]
	var street := _street_path(result, int(origin["at"]), int(dest["at"]))
	if street.is_empty():
		return points
	_append_route_point(points, world_position(origin))
	var nodes: Dictionary = result["nodes"]
	for nid in street:
		_append_route_point(points, world_position(nodes[nid]))
	_append_route_point(points, world_position(dest))
	return points


static func _append_route_point(points: Array[Vector3], point: Vector3) -> void:
	if points.is_empty() or points[points.size() - 1].distance_squared_to(point) > 0.04:
		points.append(point)


## Directed street nodes from `from_id` to `to_id`, including both ends. Empty when no road reaches.
static func _street_path(result: Dictionary, from_id: int, to_id: int) -> Array[int]:
	var path: Array[int] = []
	var nodes: Dictionary = result.get("nodes", {})
	if not nodes.has(from_id) or not nodes.has(to_id):
		return path
	if from_id == to_id:
		path.append(from_id)
		return path
	var outgoing: Dictionary = {}
	for road: Dictionary in result.get("roads", []):
		var fid: int = int(road["from"])
		if not outgoing.has(fid):
			outgoing[fid] = []
		(outgoing[fid] as Array).append(int(road["to"]))
	var prev: Dictionary = {}
	var queue: Array[int] = [from_id]
	var seen := {from_id: true}
	var head := 0
	var found := false
	while head < queue.size():
		var current: int = queue[head]
		head += 1
		for nxt: int in outgoing.get(current, []):
			var next_id := int(nxt)
			if seen.has(next_id):
				continue
			seen[next_id] = true
			prev[next_id] = current
			if next_id == to_id:
				found = true
				break
			queue.append(next_id)
		if found:
			break
	if not found:
		return path
	var walk := to_id
	while true:
		path.append(walk)
		if walk == from_id:
			break
		walk = int(prev[walk])
	path.reverse()
	return path


static func _parse_pois(root: Dictionary, result: Dictionary) -> void:
	if not root.has("pois"):
		return
	if typeof(root["pois"]) != TYPE_ARRAY:
		result.errors.append("Track `pois` must be an array.")
		return
	for raw: Variant in root["pois"]:
		if typeof(raw) != TYPE_DICTIONARY:
			result.errors.append("Each point of interest must be a JSON object.")
			continue
		var poi: Dictionary = raw
		var pid := str(poi.get("id", "")).strip_edges()
		if pid.is_empty():
			result.errors.append("Point of interest is missing `id`.")
			continue
		if result.pois.has(pid):
			result.errors.append("Duplicate point of interest `%s`." % pid)
			continue
		if not poi.has("at"):
			result.errors.append("Point of interest `%s` must name the street node it is attached to (`at`)." % pid)
			continue
		var at := int(poi["at"])
		if not result.nodes.has(at):
			result.errors.append("Point of interest `%s` is attached to unknown street node %d." % [pid, at])
			continue
		var street: Dictionary = result.nodes[at]
		var px := float(street["x"])
		var py := float(street["y"])
		if poi.has("x") or poi.has("y"):
			if not poi.has("x") or not poi.has("y"):
				result.errors.append("Point of interest `%s` needs both `x` and `y`, or neither." % pid)
				continue
			px = float(poi["x"])
			py = float(poi["y"])
		var named := str(poi.get("name", pid)).strip_edges()
		if named.is_empty():
			named = pid
		var parsed := {
			"id": pid,
			"name": named,
			"at": at,
			"x": px,
			"y": py,
			"z": _node_height(poi, at, result),
		}
		result.pois[pid] = parsed
		result.poi_order.append(pid)


static func _parse_buildings(root: Dictionary, result: Dictionary) -> void:
	if not root.has("buildings"):
		return
	if typeof(root["buildings"]) != TYPE_ARRAY:
		result.errors.append("Track `buildings` must be an array.")
		return
	var index := 0
	for raw: Variant in root["buildings"]:
		index += 1
		if typeof(raw) != TYPE_DICTIONARY:
			result.errors.append("Building %d must be a JSON object." % index)
			continue
		var building: Dictionary = raw
		if not building.has("x") or not building.has("y"):
			result.errors.append("Building %d must have numeric `x` and `y`." % index)
			continue
		var parsed := {
			"x": float(building["x"]),
			"y": float(building["y"]),
			"w": _building_size(building, "w", 10.0, index, result),
			"d": _building_size(building, "d", 8.0, index, result),
			"h": _building_size(building, "h", 6.0, index, result),
		}
		if building.has("color") and typeof(building["color"]) == TYPE_ARRAY:
			var rgb: Array = building["color"]
			if rgb.size() >= 3:
				parsed["color"] = Color(float(rgb[0]), float(rgb[1]), float(rgb[2]))
		var sign := _building_sign(building, index, result)
		if not sign.is_empty():
			parsed["sign"] = sign
		parsed["roof"] = _building_roof(building, index, result)
		result.buildings.append(parsed)


static func _building_roof(building: Dictionary, index: int, result: Dictionary) -> String:
	if not building.has("roof"):
		return ROOF_FLAT
	var raw: Variant = building["roof"]
	if typeof(raw) != TYPE_STRING or not _ROOFS.has(str(raw)):
		result.warnings.append("Building %d `roof` must be flat, hip or gable; using flat." % index)
		return ROOF_FLAT
	return str(raw)


static func _building_sign(building: Dictionary, index: int, result: Dictionary) -> String:
	if not building.has("sign"):
		return ""
	var raw: Variant = building["sign"]
	if typeof(raw) != TYPE_STRING:
		result.warnings.append("Building %d `sign` must be a string." % index)
		return ""
	return str(raw).strip_edges()


static func _parse_landmarks(root: Dictionary, result: Dictionary) -> void:
	if not root.has("landmarks"):
		return
	if typeof(root["landmarks"]) != TYPE_ARRAY:
		result.errors.append("Track `landmarks` must be an array.")
		return
	var index := 0
	for raw: Variant in root["landmarks"]:
		index += 1
		if typeof(raw) != TYPE_DICTIONARY:
			result.errors.append("Landmark %d must be a JSON object." % index)
			continue
		var item: Dictionary = raw
		if not item.has("x") or not item.has("y"):
			result.errors.append("Landmark %d must have numeric `x` and `y`." % index)
			continue
		var kind := str(item.get("kind", ""))
		if not LANDMARK_SIZES.has(kind):
			result.warnings.append("Landmark %d has unknown kind `%s`; leaving it out." % [index, kind])
			continue
		var parsed := {"kind": kind, "x": float(item["x"]), "y": float(item["y"])}
		var sizes: Dictionary = LANDMARK_SIZES[kind]
		for key: String in sizes:
			parsed[key] = _landmark_size(item, key, float(sizes[key]), index, result)
		result.landmarks.append(parsed)


static func _landmark_size(item: Dictionary, key: String, fallback: float, index: int, result: Dictionary) -> float:
	if not item.has(key):
		return fallback
	var raw: Variant = item[key]
	if (typeof(raw) != TYPE_INT and typeof(raw) != TYPE_FLOAT) or float(raw) <= 0.0:
		result.warnings.append("Landmark %d `%s` must be a positive number; using %.1f." % [index, key, fallback])
		return fallback
	return float(raw)


## The ground a parsed landmark stands on, in track meters: x and y across, the arch's legs
## included, and a round one's square.
static func landmark_footprint(landmark: Dictionary) -> Rect2:
	var center := Vector2(float(landmark["x"]), float(landmark["y"]))
	var size := Vector2.ZERO
	match str(landmark["kind"]):
		"arch":
			var tall := float(landmark["h"])
			size = Vector2(tall * ARCH_FOOT, tall * ARCH_SPAN)
		"stadium", "smokestack":
			size = Vector2.ONE * float(landmark["r"]) * 2.0
		"courthouse":
			size = Vector2.ONE * float(landmark["w"])
		_:
			size = Vector2(float(landmark["w"]), float(landmark["d"]))
	return Rect2(center - size * 0.5, size)


static func _parse_scenery(root: Dictionary, result: Dictionary) -> void:
	if not root.has("scenery"):
		return
	if typeof(root["scenery"]) != TYPE_ARRAY:
		result.errors.append("Track `scenery` must be an array.")
		return
	var index := 0
	for raw: Variant in root["scenery"]:
		index += 1
		if typeof(raw) != TYPE_DICTIONARY:
			result.errors.append("Scenery %d must be a JSON object." % index)
			continue
		var item: Dictionary = raw
		if not item.has("x") or not item.has("y"):
			result.errors.append("Scenery %d must have numeric `x` and `y`." % index)
			continue
		var kind := str(item.get("kind", ""))
		if not is_scenery_kind(kind):
			result.warnings.append("Scenery %d has unknown kind `%s`; leaving it out." % [index, kind])
			continue
		var parsed := { "kind": kind, "x": float(item["x"]), "y": float(item["y"]) }
		if item.has("to"):
			parsed["to"] = float(item["to"])
		if item.has("rot"):
			parsed["rot"] = float(item["rot"])
		if item.has("elevation"):
			parsed["elevation"] = float(item["elevation"])
		result.scenery.append(parsed)


## A kind the scenery list may hold: one of `SCENERY_KINDS` or a model kind (scenery_models.gd).
static func is_scenery_kind(kind: String) -> bool:
	return SCENERY_KINDS.has(kind) or _SceneryModels.has_kind(kind)


## Whether a kind of scenery hangs in the air, lifted by its `elevation` (scenery_models.gd).
static func scenery_floats(kind: String) -> bool:
	return _SceneryModels.floats(kind)


## Whether a kind of scenery is turned by its `rot`.
static func scenery_turns(kind: String) -> bool:
	return TURNING_SCENERY_KINDS.has(kind) or _SceneryModels.has_kind(kind)


static func _building_size(building: Dictionary, key: String, fallback: float, index: int, result: Dictionary) -> float:
	if not building.has(key):
		return fallback
	var value := float(building[key])
	if value <= 0.0:
		result.warnings.append("Building %d has non-positive `%s`; using %.1f." % [index, key, fallback])
		return fallback
	return value


static func find_road(result: Dictionary, from_id: int, to_id: int) -> Dictionary:
	for road: Dictionary in result.roads:
		if int(road["from"]) == from_id and int(road["to"]) == to_id:
			return road
	return {}
