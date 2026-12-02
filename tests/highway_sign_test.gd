extends SceneTree

## The highway out of California is signed for the road to St. Louis.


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
	print("highway sign test passed")
	quit()


func _open(city: String) -> void:
	var state := root.get_node("GameState")
	state.set("location", city)
	state.set("cruise_from_poi", "garage")
	state.set("cruise_to_poi", "highway")
	state.set("cruise_scene", "")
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
