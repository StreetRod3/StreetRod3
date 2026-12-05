extends SceneTree

## St. Louis is a 1972 suburb: low brick houses under hip and gable roofs, one-story shops,
## and a few flats, none taller than three floors. California keeps its flat-roofed downtown.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var track: Dictionary = TrackFile.load_path(Locations.map_path(Locations.ST_LOUIS))
	assert(track["errors"].is_empty(), "The St. Louis map loads")
	for warning: String in track["warnings"]:
		assert(not warning.begins_with("Building"), "Every St. Louis building reads cleanly")
	var houses := 0
	for raw: Dictionary in track["buildings"]:
		assert(float(raw["h"]) <= 10.0, "No St. Louis building is taller than three floors")
		var roof := str(raw["roof"])
		if roof == TrackFile.ROOF_FLAT:
			continue
		houses += 1
		assert(not raw.has("sign"), "A house under a pitched roof has no shop sign")
		assert(float(raw["h"]) < 4.0, "A house is one story under its roof")
	assert(houses >= 20, "Most of St. Louis is houses")
	var california: Dictionary = TrackFile.load_path(Locations.map_path(Locations.CALIFORNIA))
	for raw: Dictionary in california["buildings"]:
		assert(str(raw["roof"]) == TrackFile.ROOF_FLAT, "California keeps its flat roofs")
	var cruise := (load("res://scripts/cruise.gd") as Script).new() as Node3D
	cruise.call("_road_meshes", track)
	cruise.call("_build_blocks", track)
	var blocks := 0
	for child in cruise.get_children():
		if str(child.name).begins_with("Blocks_"):
			blocks += 1
			assert((child as MeshInstance3D).mesh.get_faces().size() > 0, "Each merged block mesh has faces")
	assert(blocks > 0, "The houses are merged into block meshes")
	var odd := TrackFile.parse_text(JSON.stringify({"buildings": [{"x": 0, "y": 0, "roof": "mansard"}]}))
	assert(str(odd["buildings"][0]["roof"]) == TrackFile.ROOF_FLAT, "An unknown roof falls back to flat")
	assert(not (odd["warnings"] as Array).is_empty(), "An unknown roof is warned about")
	print("st louis suburbs: OK")
	cruise.free()
	quit(0)
