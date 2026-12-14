class_name Locations
extends RefCounted

## The towns. Place scenes, maps, and place assets live under the id.
## The radio and the dumpster stay in assets/locations/common.
## Detroit is reserved for a future town; car popularity already keys off it.

const CALIFORNIA := "california"
const ST_LOUIS := "st-louis"
const DETROIT := "detroit"

const _NAME := {
	CALIFORNIA: "California",
	ST_LOUIS: "St. Louis",
	DETROIT: "Detroit",
}


static func is_known(id: String) -> bool:
	return _NAME.has(id)


static func display_name(id: String) -> String:
	return str(_NAME.get(id, id))


static func other(id: String) -> String:
	if id == CALIFORNIA:
		return ST_LOUIS
	if id == ST_LOUIS:
		return CALIFORNIA
	return ""


static func map_path(id: String) -> String:
	return "res://assets/maps/%s.trk" % id


static func scene(id: String, scene_name: String) -> String:
	return "res://scenes/%s/%s.tscn" % [id, scene_name]


static func asset(id: String, folder: String, file_name: String) -> String:
	return "res://assets/locations/%s/%s/%s" % [id, folder, file_name]


static func is_cruise(path: String) -> bool:
	return path.ends_with("/cruise.tscn")
