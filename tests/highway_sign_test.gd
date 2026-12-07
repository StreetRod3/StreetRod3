extends SceneTree

## The highway out of California is signed for the road to St. Louis.
## Leaving town past that sign starts the travel fade; arriving fades in from the other highway.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	await _open("california")
	assert(_sign_text() == "ST. LOUIS", "The California highway is signed St. Louis")
	assert(_sign_faces().x < -0.5, "The St. Louis sign is turned a half turn about the vertical")
	await _open("st-louis")
	assert(_sign_text() == "CALIFORNIA", "The St. Louis highway is signed California")
	assert(_sign_faces().x > 0.5, "The California sign faces drivers leaving town")

	await _open_travel("california")
	var out := current_scene
	var fade_along := float(out.get("_fade_along"))
	var length := float(out.get("_length"))
	assert(fade_along >= 0.0, "Travel out fades past the highway sign")
	assert(fade_along < length, "The sign is before the end of the highway")
	assert(is_equal_approx(float(out.get("_fade_out_s")), 2.9), "Travel out uses the longer fade")

	await _open_arrival("st-louis")
	var arrival := current_scene
	assert(is_equal_approx(float(arrival.get("_fade_in_s")), 2.7), "Driving in from the highway fades in")
	assert(bool(arrival.get("_drive_during_fade_in")), "Arrival fades in while the car is rolling")
	assert(float(arrival.get("_fade_hold_s")) > 0.0, "Arrival stays black until the car is underway")
	assert(float(arrival.get("_along")) > 0.0, "Arrival starts with the car already along the highway")

	await _open_roam("california")
	var roam := current_scene
	assert(bool(roam.get("_has_highway_sign")), "Free roam builds the highway guide sign")
	var sign_at: Vector3 = roam.get("_highway_sign_at")
	var out_dir: Vector3 = roam.get("_highway_out_dir")
	var car := roam.get("_roam_car") as Node3D
	assert(car != null, "Free roam has a car")
	car.global_position = sign_at + out_dir * 8.0 + Vector3(0.0, 0.35, 0.0)
	car.rotation.y = atan2(out_dir.x, out_dir.z)
	assert(bool(roam.call("_roam_behind_highway_sign")), "Past the sign on the way out counts as behind it")
	roam.call("_check_roam_highway_travel")
	assert(bool(roam.get("_roam_travel_out")), "Going behind the sign starts travel out of town")

	await _open_roam_from_highway("st-louis")
	var arrived := current_scene
	assert(bool(arrived.get("_roaming")), "Travel from free roam continues in free roam")
	assert(str(arrived.get("_roam_home")) == "highway", "Arrival starts on the new town's highway")
	assert(is_equal_approx(float(arrived.get("_fade_in_s")), 2.7), "Arrival from the highway fades in")
	assert(not bool(arrived.call("_roam_behind_highway_sign")), "Arrival faces into town, not back out")
	print("highway sign test passed")
	quit()


func _open(city: String) -> void:
	var state := root.get_node("GameState")
	state.set("location", city)
	state.set("travel_to", "")
	state.set("cruise_from_poi", "garage")
	state.set("cruise_to_poi", "highway")
	state.set("cruise_scene", "")
	var packed := load(Locations.scene(city, "cruise")) as PackedScene
	assert(change_scene_to_packed(packed) == OK)
	await process_frame
	await process_frame


func _open_travel(city: String) -> void:
	var state := root.get_node("GameState")
	state.set("location", city)
	state.set("travel_to", Locations.other(city))
	state.set("cruise_from_poi", "garage")
	state.set("cruise_to_poi", "highway")
	state.set("cruise_scene", "")
	var packed := load(Locations.scene(city, "cruise")) as PackedScene
	assert(change_scene_to_packed(packed) == OK)
	await process_frame
	await process_frame


func _open_arrival(city: String) -> void:
	var state := root.get_node("GameState")
	state.set("location", city)
	state.set("travel_to", "")
	state.set("cruise_from_poi", "highway")
	state.set("cruise_to_poi", "garage")
	state.set("cruise_scene", Locations.scene(city, "garage"))
	var packed := load(Locations.scene(city, "cruise")) as PackedScene
	assert(change_scene_to_packed(packed) == OK)
	await process_frame
	await process_frame


func _open_roam(city: String) -> void:
	var state := root.get_node("GameState")
	state.set("location", city)
	state.set("travel_to", "")
	state.set("cruise_from_poi", "")
	state.set("cruise_to_poi", "")
	state.set("cruise_scene", "")
	state.set("roam_from_poi", "garage")
	var packed := load(Locations.scene(city, "cruise")) as PackedScene
	assert(change_scene_to_packed(packed) == OK)
	await process_frame
	await process_frame


func _open_roam_from_highway(city: String) -> void:
	var state := root.get_node("GameState")
	state.set("location", city)
	state.set("travel_to", "")
	state.set("cruise_from_poi", "")
	state.set("cruise_to_poi", "")
	state.set("cruise_scene", "")
	state.set("roam_from_poi", "highway")
	var packed := load(Locations.scene(city, "cruise")) as PackedScene
	assert(change_scene_to_packed(packed) == OK)
	await process_frame
	await process_frame


func _sign_text() -> String:
	var sign := current_scene.find_child("HighwaySign", true, false)
	assert(sign != null, "The highway has a sign over the road")
	var dest := str(sign.get_meta(&"highway_dest", ""))
	if dest == Locations.ST_LOUIS:
		return "ST. LOUIS"
	if dest == Locations.CALIFORNIA:
		return "CALIFORNIA"
	return ""


func _sign_faces() -> Vector3:
	var sign := current_scene.find_child("HighwaySign", true, false) as Node3D
	# Model +Z is the printed face.
	return sign.global_transform.basis.z
