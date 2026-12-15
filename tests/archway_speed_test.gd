extends SceneTree

## St. Louis Archway Speed: map POI, blue/red parts-counter look, shared speed-shop script.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	state.set("location", Locations.ST_LOUIS)
	assert(state.scene_speed_shop() == state.scene_archway_speed())
	assert(state.speed_shop_poi() == state.POI_ARCHWAY_SPEED)

	var track: Dictionary = TrackFile.load_path("res://assets/maps/st-louis.trk")
	assert(track["errors"].is_empty())
	assert(track["pois"].has("archway-speed"))
	assert(TrackFile.cruise_route(track, "garage", "archway-speed").size() >= 2)
	assert(TrackFile.cruise_route(track, "archway-speed", "garage").size() >= 2)

	var garage := (load("res://scenes/st-louis/garage.tscn") as PackedScene).instantiate()
	assert(garage.call("_scene_for_poi", "archway-speed") == state.scene_archway_speed())
	assert(garage.call("_poi_for_scene", state.scene_archway_speed()) == "archway-speed")
	garage.free()

	var cruise := (load("res://scenes/st-louis/cruise.tscn") as PackedScene).instantiate()
	assert(cruise.call("_scene_for_roam", "archway-speed") == state.scene_archway_speed())
	assert(cruise.call("get_destination_display_name", "archway-speed") == "Archway Speed")
	var building := Node3D.new()
	cruise.call("_build_archway_speed", building)
	var exterior_sign := building.get_node("ArchwaySpeedSign") as Node3D
	assert(exterior_sign != null)
	assert(exterior_sign.basis.z.dot(Vector3.BACK) < -0.99)
	assert((exterior_sign.get_node("Title") as Label3D).text == "ARCHWAY SPEED")
	assert((exterior_sign.get_node("Tagline") as Label3D).text == "AUTO PARTS  •  ST. LOUIS")
	cruise.free()

	var store := (load("res://scenes/st-louis/archway_speed.tscn") as PackedScene).instantiate()
	root.add_child(store)
	current_scene = store
	await process_frame
	assert(state.current_scene_path == state.scene_archway_speed())
	var interior_sign := store.get_node("ArchwaySpeedSign") as Node3D
	assert(interior_sign != null)
	assert(interior_sign.basis.z.dot(Vector3.BACK) > 0.99)
	assert((interior_sign.get_node("Title") as Label3D).text == "ARCHWAY SPEED")
	assert((interior_sign.get_node("Tagline") as Label3D).text == "AUTO PARTS  •  ST. LOUIS")
	assert(store.get_node_or_null("KingPoster") == null)
	assert(store.get_node_or_null("KingScenePoster") == null)
	assert(store.get_node_or_null("RoyalRodsSign") == null)
	building.free()
	store.free()

	print("Archway Speed checks passed.")
	quit()
