extends SceneTree

## The enlarged garage map keeps the town name and the travel arrow on screen, above the hint.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	var packed := load("res://scenes/california/garage.tscn") as PackedScene
	assert(change_scene_to_packed(packed) == OK)
	await process_frame
	await process_frame
	var garage := current_scene
	var holder := garage.get("_view_holder") as SubViewportContainer
	holder.stretch = false
	var view := garage.get("_view_port") as SubViewport
	# The window minus the 44 px status bar. Headless does not open the project window.
	view.size = Vector2i(1280, 676)
	await process_frame
	view.size = Vector2i(1280, 676)
	garage.set("_map_blend", 1.0)
	garage.set("_map_inspecting", true)
	garage.call("_update_map_transform")
	var map := garage.get("_map") as Node3D
	var cam := garage.get("_camera") as Camera3D
	var vp := cam.get_viewport().get_visible_rect().size
	var limits: Vector2 = garage.call("_map_legend_limits")
	var hint_clear: float = garage.call("_map_hint_clearance")
	var points: Array[Vector3] = [
		Vector3(0.0, limits.y, -0.02),
		Vector3(0.0, limits.x, -0.02),
		Vector3(0.42, 0.0, -0.04),
		Vector3(-0.42, 0.0, -0.04),
	]
	var ok := true
	for local in points:
		var screen := cam.unproject_position(map.to_global(local))
		var on_screen := screen.x >= 8.0 and screen.x <= vp.x - 8.0
		on_screen = on_screen and screen.y >= 8.0 and screen.y <= vp.y - hint_clear + 2.0
		if not on_screen:
			push_error("Map point %s landed at %s in %s" % [local, screen, vp])
			ok = false
	if not ok:
		quit(1)
		return
	var ids: Array = garage.get("_map_number_ids")
	assert(ids.size() >= 3, "The sheet lists the town's places")
	for i in ids.size():
		var digit := map.find_child("Marker%d" % (i + 1), true, false) as Label3D
		assert(digit != null, "Place %d has its number on the marker" % (i + 1))
		assert(digit.text == str(i + 1), "Marker %d shows that number" % (i + 1))
	print("map inspect fit passed")

	# Test St Louis garage map captions
	state.set("location", Locations.ST_LOUIS)
	var stl_packed := load("res://scenes/st-louis/garage.tscn") as PackedScene
	assert(change_scene_to_packed(stl_packed) == OK)
	await process_frame
	await process_frame
	var stl_garage := current_scene
	var spots: Array = stl_garage.get("_map_spots")
	assert(spots.size() >= 3, "St Louis map has POI spots")
	for spot: Dictionary in spots:
		if spot["id"] == GameState.POI_HIGHWAY:
			continue
		var marker_at: Vector2 = spot["at"]
		var label_at: Vector2 = spot["label"]
		var half: Vector2 = spot["half"]
		# Caption should be to the right of the marker
		assert(label_at.x - half.x >= marker_at.x + 0.016, "Label %s is on the right side of marker %s" % [spot["id"], marker_at])
		assert(absf(label_at.y - marker_at.y) < 0.001, "Label %s is vertically centered with marker" % spot["id"])
	print("st louis map captions on right passed")
	quit()
