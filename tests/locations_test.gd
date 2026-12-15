extends SceneTree

## Each town has a speed shop: Royal Rods in California, Archway Speed in St. Louis.
## California's highway leaves from the east edge and St. Louis's from the west.
## Old scene paths follow the loaded town.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	assert(str(state.get("location")) == "california")
	assert(str(state.call("_migrate_scene_path", "res://scenes/garage.tscn")) == "res://scenes/california/garage.tscn")
	assert(str(state.call("_migrate_scene_path", "res://scenes/opponent_select.tscn")) == "res://scenes/california/drive-in.tscn")
	state.set("location", "st-louis")
	assert(str(state.call("_migrate_scene_path", "res://scenes/gas_station.tscn")) == "res://scenes/st-louis/gas_station.tscn")
	assert(str(state.call("_migrate_scene_path", "res://scenes/royal_rods.tscn")) == "res://scenes/california/royal_rods.tscn")
	assert(str(state.call("_migrate_scene_path", "res://scenes/archway_speed.tscn")) == "res://scenes/st-louis/archway_speed.tscn")
	assert(str(state.call("scene_garage")) == "res://scenes/st-louis/garage.tscn")
	assert(str(state.call("scene_speed_shop")) == "res://scenes/st-louis/archway_speed.tscn")
	assert(str(state.call("speed_shop_poi")) == "archway-speed")
	state.set("location", "california")
	assert(str(state.call("scene_speed_shop")) == "res://scenes/california/royal_rods.tscn")
	assert(str(state.call("speed_shop_poi")) == "royal-rods")

	var california: Dictionary = TrackFile.load_path("res://assets/maps/california.trk")
	var st_louis: Dictionary = TrackFile.load_path("res://assets/maps/st-louis.trk")
	assert(california["errors"].is_empty(), "California loads")
	assert(st_louis["errors"].is_empty(), "St. Louis loads")
	for pid: String in ["garage", "drive-in", "gas-station", "highway"]:
		assert(california["pois"].has(pid), "California has %s" % pid)
		assert(st_louis["pois"].has(pid), "St. Louis has %s" % pid)
	assert(california["pois"].has("royal-rods"), "Royal Rods stays in California")
	assert(not st_louis["pois"].has("royal-rods"), "St. Louis has no Royal Rods")
	assert(st_louis["pois"].has("archway-speed"), "Archway Speed is in St. Louis")
	assert(not california["pois"].has("archway-speed"), "California has no Archway Speed")
	assert(str(st_louis["pois"]["archway-speed"]["name"]) == "Archway Speed")
	assert(float(california["pois"]["highway"]["x"]) > 232.0, "California's highway is off the east edge")
	assert(float(st_louis["pois"]["highway"]["x"]) < -108.0, "St. Louis's highway is off the west edge")
	assert(_highway_width(california) >= 24.0, "California's highway is wider than the streets")
	assert(_highway_width(st_louis) >= 24.0, "St. Louis's highway is wider than the streets")
	assert(float(california["nodes"][97]["x"]) - 232.0 >= 100.0, "California's highway runs long")
	assert(-108.0 - float(st_louis["nodes"][97]["x"]) >= 100.0, "St. Louis's highway runs long")
	var cal_route := TrackFile.cruise_route(california, "garage", "highway")
	var stl_route := TrackFile.cruise_route(st_louis, "garage", "highway")
	assert(cal_route.size() >= 4 and cal_route[cal_route.size() - 1].x > 232.0, "The California drive ends out the east side")
	assert(stl_route.size() >= 4 and stl_route[stl_route.size() - 1].x < -108.0, "The St. Louis drive ends out the west side")
	var cal_in := TrackFile.cruise_route(california, "highway", "garage")
	var stl_in := TrackFile.cruise_route(st_louis, "highway", "garage")
	assert(cal_in.size() >= 4 and cal_in[0].x > 232.0, "The drive into California comes in from the east side")
	assert(stl_in.size() >= 4 and stl_in[0].x < -108.0, "The drive into St. Louis comes in from the west side")
	assert(Locations.other("california") == "st-louis")
	assert(Locations.display_name("st-louis") == "St. Louis")

	var save_dir := "/tmp/locations-save-test-%d" % OS.get_process_id()
	state.set("save_dir", save_dir)
	state.set("legacy_save_path", "")
	state.set("location", "st-louis")
	state.set("current_scene_path", "res://scenes/california/garage.tscn")
	assert(state.call("save_game", 1))
	state.set("location", "california")
	state.set("current_scene_path", state.scene_garage())
	assert(state.call("load_game", 1))
	assert(str(state.get("location")) == "st-louis", "A save keeps the town")
	assert(str(state.get("current_scene_path")) == "res://scenes/st-louis/garage.tscn", "Loading opens that town's garage")
	var info: Dictionary = state.call("save_slot_info", 1)
	assert(str(info.get("location")) == "st-louis")
	var path := str(state.call("save_slot_path", 1))
	var parsed: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	parsed.erase("location")
	parsed["current_scene_path"] = "res://scenes/garage.tscn"
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(parsed))
	f.close()
	state.set("location", "st-louis")
	assert(state.call("load_game", 1))
	assert(str(state.get("location")) == "california", "A save with no town is California")
	assert(str(state.get("current_scene_path")) == "res://scenes/california/garage.tscn")
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(save_dir)

	state.set("skip_cruise", false)
	state.set("location", "california")
	state.set("travel_to", "st-louis")
	state.call("arrive_travel")
	assert(str(state.get("location")) == "st-louis", "Arriving makes the other town current")
	assert(str(state.get("cruise_from_poi")) == "highway", "The car drives in from the new town's highway")
	assert(str(state.get("cruise_to_poi")) == "garage", "and on to its garage")
	assert(str(state.get("cruise_scene")) == "res://scenes/st-louis/garage.tscn", "The drive in opens the new town's garage")
	assert(bool(state.get("drive_into_garage")), "The car rolls into that garage")
	print("locations_test passed!")
	quit()


func _highway_width(track: Dictionary) -> float:
	var width := 0.0
	for road: Dictionary in track["roads"]:
		if int(road["from"]) == 97 or int(road["to"]) == 97:
			width = maxf(width, float(road["width"]))
	return width
