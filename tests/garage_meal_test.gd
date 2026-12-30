extends SceneTree

## St. Louis garage desk plate lists takeaway food, and Eat now removes one entry.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	state.set("location", Locations.CALIFORNIA)
	var california := (load("res://scenes/california/garage.tscn") as PackedScene).instantiate()
	root.add_child(california)
	await process_frame
	assert(california.get_node_or_null("InteractDesk/InteractMeal") == null, "California's desk has no meal plate")
	california.free()

	state.call("new_game")
	state.set("location", Locations.ST_LOUIS)
	var packed: Array = state.get("equipment")
	packed.clear()
	packed.append("pie")
	packed.append("coffee")
	var garage := (load("res://scenes/st-louis/garage.tscn") as PackedScene).instantiate()
	var meal := garage.get_node_or_null("InteractDesk/InteractMeal") as Node3D
	assert(meal != null, "The meal plate is in the St. Louis garage scene")
	assert(meal.get_node_or_null("Plate") != null, "The plate mesh is in the scene")
	root.add_child(garage)
	await process_frame
	meal = garage.get_node("InteractDesk/InteractMeal") as Node3D
	var paper := (garage.get_node("InteractDesk/InteractNewspaper/Sheet") as Node3D).global_position
	var vodka := (garage.get_node("InteractDesk/InteractVodka") as Node3D).global_position
	assert(meal.global_position.distance_to(paper) < 0.7, "The meal sits next to the papers")
	assert(meal.global_position.distance_to(vodka) < 0.7, "The meal sits next to the bottle")
	garage.call("_show_food_board")
	var board := garage.get_node("GarageUI/FoodBoard") as Control
	assert(board != null and board.visible, "Clicking the plate prints the food list")
	var eats := board.find_children("*", "Button", true, false)
	var eat_now := 0
	for button: Node in eats:
		if (button as Button).text == "Eat now":
			eat_now += 1
	assert(eat_now == 2, "Each food entry has Eat now")
	garage.call("_eat_food", 0)
	assert((state.get("equipment") as Array) == ["coffee"], "Eat now removes that plate")
	assert(is_equal_approx(float(state.get("concentration")), 1.0), "Eating the pie raises concentration with its price")
	eat_now = 0
	for button: Node in board.find_children("*", "Button", true, false):
		if (button as Button).text == "Eat now":
			eat_now += 1
	assert(eat_now == 1, "The list drops the plate that was eaten")
	garage.free()
	print("Garage meal checks passed.")
	quit()
