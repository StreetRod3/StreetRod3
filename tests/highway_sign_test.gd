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


func _sign_text() -> String:
	var sign := current_scene.find_child("HighwaySign", true, false)
	assert(sign != null, "The highway has a sign over the road")
	for child: Node in sign.get_children():
		if child is Label3D:
			return (child as Label3D).text
	return ""


func _sign_faces() -> Vector3:
	var sign := current_scene.find_child("HighwaySign", true, false) as Node3D
	return -sign.global_transform.basis.z
