extends SceneTree

## St. Louis House of Pleasure: restaurant POI, five-item menu, takeaway flavor.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	state.set("location", Locations.ST_LOUIS)
	assert(state.scene_house_of_pleasure() == "res://scenes/st-louis/house_of_pleasure.tscn")
	assert(state.HOUSE_MENU.size() == 5)
	var previous := -1
	for item: Dictionary in state.HOUSE_MENU:
		var price := int(item["price"])
		assert(price > previous, "Menu is ordered lightest to heaviest by price")
		previous = price

	var track: Dictionary = TrackFile.load_path("res://assets/maps/st-louis.trk")
	assert(track["errors"].is_empty())
	assert(track["pois"].has("house-of-pleasure"))
	assert(str(track["pois"]["house-of-pleasure"]["name"]) == "House of Pleasure")
	assert(TrackFile.cruise_route(track, "garage", "house-of-pleasure").size() >= 2)

	var garage := (load("res://scenes/st-louis/garage.tscn") as PackedScene).instantiate()
	assert(garage.call("_scene_for_poi", "house-of-pleasure") == state.scene_house_of_pleasure())
	assert(garage.call("_poi_for_scene", state.scene_house_of_pleasure()) == "house-of-pleasure")
	garage.free()

	var cruise := (load("res://scenes/st-louis/cruise.tscn") as PackedScene).instantiate()
	assert(cruise.call("_scene_for_roam", "house-of-pleasure") == state.scene_house_of_pleasure())
	assert(cruise.call("get_destination_display_name", "house-of-pleasure") == "House of Pleasure")
	var building := Node3D.new()
	cruise.call("_build_house_of_pleasure", building)
	var exterior_sign := building.get_node("HouseOfPleasureSign") as Node3D
	assert(exterior_sign != null)
	assert((exterior_sign.get_node("Title") as Label3D).text == "HOUSE OF PLEASURE")
	cruise.free()
	building.free()

	state.money = 20
	state.driver_name = "Chris"
	var here := str(state.call("buy_house_food", "coffee", false))
	assert(here.contains("coffee"), "Eating here names the coffee")
	assert(state.money == 19)
	assert((state.get("equipment") as Array).is_empty(), "Eating here leaves the equipment empty")
	assert(is_equal_approx(float(state.get("concentration")), 0.5), "Coffee raises concentration a little")
	var packed := str(state.call("buy_house_food", "chicken", true))
	assert(packed.contains("to go") or packed.contains("Takeaway") or packed.contains("bag"), "Takeaway flavor mentions going")
	assert(state.money == 13)
	assert((state.get("equipment") as Array) == ["chicken"], "Takeaway puts the plate in the equipment")
	assert(str(state.call("house_takeaway_line", "chicken")) == "Here's your fried chicken dinner, Chris")
	state.driver_name = ""
	assert(str(state.call("house_takeaway_line", "chicken")) == "Here's your fried chicken dinner", "With no license name the takeaway line has no comma")
	state.driver_name = "Chris"
	state.money = 0
	var broke := str(state.call("buy_house_food", "coffee", true))
	assert(broke == "Not enough cash.")
	assert(state.money == 0)
	assert((state.get("equipment") as Array) == ["chicken"], "A refused takeaway is not packed")
	assert(str(state.call("buy_house_food", "missing", false)) == "That is not on the menu.")
	assert(state.call("save_game", 1))
	state.set("equipment", [])
	assert(state.call("load_game", 1))
	assert((state.get("equipment") as Array) == ["chicken"], "Takeaway plates stay in the save")
	(state.get("equipment") as Array).clear()

	var place := (load("res://scenes/st-louis/house_of_pleasure.tscn") as PackedScene).instantiate()
	root.add_child(place)
	current_scene = place
	await process_frame
	assert(state.current_scene_path == state.scene_house_of_pleasure())
	assert(place.get_node("HouseOfPleasureSign") != null)
	assert(place.get_node("SignFrame") != null, "The bar name has a frame")
	assert(place.get_node("MenuBoard/MenuFrame") != null, "The menu has a frame")
	assert(place.get_node("MenuBoard/EatHere0") != null, "Each plate has Eat here")
	assert(place.get_node("MenuBoard/Takeaway4") != null, "Each plate has Takeaway")
	place.set("_menu_blend", 1.0)
	place.set("_menu_inspecting", true)
	place.call("_update_menu_transform")
	var menu_board := place.get_node("MenuBoard") as Node3D
	var menu_cam := place.get_node("Camera3D") as Camera3D
	assert(menu_board.global_position.distance_to(menu_cam.global_position) < 2.0, "The menu comes forward to be read")
	place.set("_menu_blend", 0.0)
	place.set("_menu_inspecting", false)
	place.call("_update_menu_transform")
	state.money = 10
	(state.get("equipment") as Array).clear()
	place.call("_order_from_board", "pie")
	assert(state.money == 8, "Ordering from the menu takes the pie's price")
	assert(str(place.get("_board_note")) == "Slice of pie was delicious!")
	assert((state.get("equipment") as Array).is_empty(), "Eating from the menu does not pack the plate")
	var bubble := place.get_node("UI/SpeechBubble") as Control
	assert(bubble != null and bubble.visible, "The delicious line is in the speech bubble")
	state.money = 10
	state.driver_name = "Chris"
	place.call("_order_from_board", "pie", true)
	assert(state.money == 8, "Takeaway from the menu takes the pie's price")
	assert((state.get("equipment") as Array) == ["pie"], "Takeaway from the menu packs the pie")
	assert(str(place.get("_board_note")) == "Here's your slice of pie, Chris")
	assert(bubble.visible, "The server's takeaway line is in the speech bubble")
	state.money = 1
	place.call("_order_from_board", "chicken")
	assert(state.money == 1, "A plate dearer than the bankroll is not charged")
	assert(str(place.get("_board_note")) == "Not enough cash.")
	var sign_board := place.get_node("HouseOfPleasureSign/Board") as MeshInstance3D
	var tagline := place.get_node("HouseOfPleasureSign/Tagline") as Label3D
	assert(tagline.text == "RESTAURANT  •  TAKEAWAY")
	var board_half := (sign_board.mesh as BoxMesh).size.y * 0.5
	assert(absf(tagline.position.y) + 0.18 < board_half, "The tagline sits on the red board")
	var server := place.get_node("Server") as Area3D
	assert(server != null)
	var waitress := server.get_node("Waitress") as Node3D
	assert(waitress != null, "The server is the drive-in waitress")
	assert(str(waitress.get_meta("model")) == "res://assets/locations/st-louis/drive-in/people.glb")
	assert(waitress.scale.x > 0.5, "The server is scaled with the room")
	var left_wall := place.get_node("LeftWall") as MeshInstance3D
	assert(is_equal_approx((left_wall.mesh as BoxMesh).size.y, 3.0), "The walls are 3 m high")
	var counter := place.get_node("Counter") as Node3D
	assert(counter != null, "The modular counter is in the room")
	var straights := 0
	var corners := 0
	for piece: Node in counter.get_children():
		var model_path := str(piece.get_meta("model"))
		if model_path.ends_with("counter.glb"):
			straights += 1
		elif model_path.ends_with("counter-corner.glb"):
			corners += 1
	assert(straights == 2 and corners == 2, "The counter is one row: corner, straight, straight, corner")
	for side: String in ["Left", "Right"]:
		for i: int in 4:
			var table_name := "Table%s%d" % [side, i]
			var table := place.get_node(table_name) as Node3D
			assert(table != null, "%s is in the room" % table_name)
			assert(table.get_child_count() == 1, "%s uses the diner booth model" % table_name)
			assert(table.position.x < 0.0 if side == "Left" else table.position.x > 0.0, "%s is on its side of the counter" % table_name)
			var model_path := "res://assets/locations/st-louis/house-of-pleasure/table.glb" if side == "Left" else "res://assets/locations/st-louis/house-of-pleasure/table2.glb"
			assert(str(table.get_meta("model")) == model_path, "%s uses %s" % [table_name, model_path])
	for wall_name: String in ["LeftWall", "RightWall"]:
		var wall := place.get_node(wall_name) as MeshInstance3D
		assert(wall != null, "%s is in the room" % wall_name)
		var mat := wall.material_override as StandardMaterial3D
		assert(mat != null and mat.albedo_texture != null, "%s wears the wallpaper" % wall_name)
		assert(mat.albedo_texture.resource_path == "res://assets/locations/st-louis/house-of-pleasure/wallpaper.png")
	var floor := place.get_node("Floor") as MeshInstance3D
	var floor_mat := floor.material_override as StandardMaterial3D
	assert(floor_mat.albedo_color.is_equal_approx(Color(0.920, 0.874, 0.785)), "The floor matches the carpet field")
	var carpet := place.get_node("Carpet") as MeshInstance3D
	assert(carpet != null, "The logo is the carpet")
	assert(is_equal_approx(carpet.position.x, 0.0), "The carpet is centered across the room")
	assert(carpet.position.z > 0.0, "The carpet sits closer to the camera than the room center")
	var carpet_depth := (carpet.mesh as PlaneMesh).size.y
	assert(carpet_depth > 4.2 * 3.0 / 5.2, "The carpet is larger than the room-scaled logo")
	var counter_front := float(place.call("_counter_front"))
	assert(carpet.position.z - carpet_depth * 0.5 >= counter_front, "The whole carpet sits in front of the counter")
	assert(is_equal_approx((counter.scale as Vector3).x, 3.0 / 5.2 * 1.5), "The counter is 1.5 times the room scale")
	var carpet_mat := carpet.material_override as StandardMaterial3D
	assert(carpet_mat.albedo_texture.resource_path == "res://assets/locations/st-louis/house-of-pleasure/hop-logo.png")
	assert(not carpet_mat.texture_repeat, "The carpet logo is not repeated")
	var plane := carpet.mesh as PlaneMesh
	assert(plane.size.x < plane.size.y, "The carpet keeps the logo's portrait shape")
	place.call("_open_menu")
	assert((place.get("_menu") as PanelContainer).visible)
	state.money = 10
	(state.get("equipment") as Array).clear()
	place.call("_order", "pie", false)
	assert(state.money == 8)
	assert(str((place.get("_menu_status") as Label).text).contains("pie") or str((place.get("_menu_status") as Label).text).contains("Pie"))
	assert((state.get("equipment") as Array).is_empty(), "Eating from the server leaves the equipment empty")
	place.call("_order", "burger", true)
	assert(state.money == 4)
	assert((state.get("equipment") as Array) == ["burger"], "Takeaway from the server packs the burger")
	assert(str(place.get("_board_note")) == "Here's your cheeseburger, Chris")
	place.free()

	print("House of Pleasure checks passed.")
	quit()
