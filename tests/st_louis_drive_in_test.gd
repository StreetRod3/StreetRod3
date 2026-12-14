extends SceneTree

## Verifies St. Louis 1972 drive-in (Vaelor's Eats) vs California drive-in (Chris's Drive-In).


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")

	# Test 1: St. Louis Drive-In Scene
	state.set("location", "st-louis")
	var stl_packed := load("res://scenes/st-louis/drive-in.tscn") as PackedScene
	assert(stl_packed != null, "St. Louis drive-in scene should exist")
	assert(change_scene_to_packed(stl_packed) == OK)
	await process_frame
	await process_frame

	var stl_scene := current_scene
	assert(stl_scene != null)
	assert(stl_scene.get("venue_name") == "VAELOR'S EATS", "Venue name property should be VAELOR'S EATS")
	assert(stl_scene.call("_is_st_louis") == true, "_is_st_louis should return true")
	assert(stl_scene.call("_get_venue_name") == "VAELOR'S EATS", "_get_venue_name should return VAELOR'S EATS")

	# Find sign labels
	var labels: Array[Label3D] = []
	_find_labels(stl_scene, labels)
	var found_vaelor := false
	var found_drive_in_tag := false
	var found_order := false
	for l: Label3D in labels:
		if l.text == "VAELOR'S EATS":
			found_vaelor = true
		elif l.text == "DRIVE - IN":
			found_drive_in_tag = true
		elif l.text == "ORDER":
			found_order = true
	assert(found_vaelor, "Should find VAELOR'S EATS Label3D")
	assert(found_drive_in_tag, "Should find DRIVE - IN secondary Label3D")
	assert(found_order, "Should find ORDER Label3D")
	print("St. Louis drive-in labels verified: VAELOR'S EATS, DRIVE - IN, ORDER")

	# Verify parked cars in St. Louis (four stalls, weighted from a larger pool each visit)
	var stl_pool: Array = stl_scene.call("_park_pool")
	assert(stl_pool.size() > 4, "St. Louis park pool should be larger than the four stalls")
	assert(stl_scene.call("_location_id") == "st-louis", "St. Louis drive-in location id")
	assert(CarPopularity.weight("st-louis", "ford-f100-1970")
		> CarPopularity.weight("st-louis", "shelby-cobra-1965"))
	var car_visuals: Array[Node] = []
	_find_by_type(stl_scene, "CarVehicleVisual", car_visuals)
	print("St. Louis car visual count: ", car_visuals.size())
	assert(car_visuals.size() == 4, "Should spawn 4 parked cars")

	# Test 2: California Drive-In Scene
	state.set("location", "california")
	var cal_packed := load("res://scenes/california/drive-in.tscn") as PackedScene
	assert(cal_packed != null, "California drive-in scene should exist")
	assert(change_scene_to_packed(cal_packed) == OK)
	await process_frame
	await process_frame

	var cal_scene := current_scene
	assert(cal_scene != null)
	assert(cal_scene.get("venue_name") == "CHRIS'S DRIVE-IN", "Venue name property should be CHRIS'S DRIVE-IN")
	assert(cal_scene.call("_is_st_louis") == false, "_is_st_louis should return false")
	assert(cal_scene.call("_get_venue_name") == "CHRIS'S DRIVE-IN", "_get_venue_name should return CHRIS'S DRIVE-IN")

	labels.clear()
	_find_labels(cal_scene, labels)
	var found_chris := false
	for l: Label3D in labels:
		if l.text == "CHRIS'S DRIVE-IN":
			found_chris = true
	assert(found_chris, "Should find CHRIS'S DRIVE-IN Label3D")
	print("California drive-in label verified: CHRIS'S DRIVE-IN")

	var cal_pool: Array = cal_scene.call("_park_pool")
	assert(cal_pool.size() > 4, "California park pool should be larger than the four stalls")
	assert(cal_scene.call("_location_id") == "california", "California drive-in location id")
	assert(CarPopularity.weight("california", "ford-coupe-1932")
		> CarPopularity.weight("california", "ford-f100-panel-1956"))
	car_visuals.clear()
	_find_by_type(cal_scene, "CarVehicleVisual", car_visuals)
	print("California car visual count: ", car_visuals.size())
	assert(car_visuals.size() == 4, "Should spawn 4 parked cars")

	print("st_louis_drive_in_test: ALL PASSED")
	quit(0)


func _find_labels(node: Node, out: Array[Label3D]) -> void:
	if node is Label3D:
		out.append(node)
	for child in node.get_children():
		_find_labels(child, out)


func _find_by_type(node: Node, type_name: String, out: Array[Node]) -> void:
	if node.get_class() == type_name or node.name.contains(type_name) or (node.get_script() != null and str(node.get_script().resource_path).contains(type_name.to_snake_case())):
		out.append(node)
	for child in node.get_children():
		_find_by_type(child, type_name, out)
