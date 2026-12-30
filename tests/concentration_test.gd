extends SceneTree

## Meals change concentration, overeating drops it below zero, it decays toward
## zero, shows on the garage stats, stays across towns, and is kept in the save.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	state.call("new_game")
	assert(is_equal_approx(float(state.get("concentration")), 0.0), "A new game starts at zero concentration")
	assert(is_equal_approx(float(state.call("concentration_grip")), 0.0))
	var stock_grip := float(state.call("tire_grip"))
	assert(is_equal_approx(float(state.call("drive_grip")), stock_grip), "Zero concentration leaves tire grip alone")

	state.set("money", 40)
	state.call("buy_house_food", "coffee", false)
	assert(is_equal_approx(float(state.get("concentration")), 0.5), "Coffee adds concentration for its $1")
	state.call("buy_house_food", "chicken", false)
	assert(is_equal_approx(float(state.get("concentration")), 3.5), "The chicken dinner adds more, in proportion to its price")
	assert(is_equal_approx(float(state.call("concentration_grip")), 3.0), "Handling uses at most three grip points")
	assert(is_equal_approx(float(state.call("drive_grip")), stock_grip + 3.0))

	state.call("new_game")
	state.set("money", 40)
	state.call("buy_house_food", "chicken", false)
	state.call("buy_house_food", "burger", false)
	assert(bool(state.get("house_meal_overate")), "A chicken dinner and a burger are too much")
	assert(float(state.get("concentration")) < 0.0, "Overeating drops concentration below zero")
	assert(is_equal_approx(float(state.call("concentration_grip")), -3.0), "Handling uses at least minus three grip points")
	assert(float(state.call("drive_grip")) < stock_grip, "Overeating cuts the grip the drive uses")

	var after_overeat := float(state.get("concentration"))
	state.call("decay_meals", 10.0)
	assert(float(state.get("concentration")) > after_overeat, "Concentration walks back toward zero")
	assert(float(state.get("concentration")) < 0.0)
	state.call("decay_meals", 1000.0)
	assert(is_equal_approx(float(state.get("concentration")), 0.0), "Concentration returns to zero")
	assert(is_equal_approx(float(state.get("meal_fullness")), 0.0), "A full stomach empties too")

	state.call("new_game")
	state.set("money", 20)
	state.call("buy_house_food", "pie", true)
	assert(is_equal_approx(float(state.get("concentration")), 0.0), "Takeaway does not change concentration until it is eaten")
	state.call("eat_house_food", 0)
	assert(is_equal_approx(float(state.get("concentration")), 1.0), "Eating takeaway pie raises concentration")

	state.set("location", "st-louis")
	state.set("concentration", 1.5)
	state.set("meal_fullness", 3.0)
	state.set("location", "california")
	assert(is_equal_approx(float(state.get("concentration")), 1.5), "Concentration stays when the town changes")

	var save_dir := "/tmp/concentration-save-test-%d" % OS.get_process_id()
	state.set("save_dir", save_dir)
	state.set("legacy_save_path", "")
	assert(state.call("save_game", 1))
	state.set("concentration", 0.0)
	state.set("meal_fullness", 0.0)
	assert(state.call("load_game", 1))
	assert(is_equal_approx(float(state.get("concentration")), 1.5), "The save keeps concentration")
	assert(is_equal_approx(float(state.get("meal_fullness")), 3.0), "The save keeps a full stomach")
	var path := str(state.call("save_slot_path", 1))
	var parsed: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	parsed.erase("concentration")
	parsed.erase("meal_fullness")
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(parsed))
	f.close()
	assert(state.call("load_game", 1))
	assert(is_equal_approx(float(state.get("concentration")), 0.0), "An older save loads at zero concentration")
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(save_dir)

	state.call("new_game")
	state.set("concentration", -2.5)
	var garage := (load("res://scenes/california/garage.tscn") as PackedScene).instantiate()
	root.add_child(garage)
	await process_frame
	garage.call("_show_stats")
	var stats := garage.get_node("GarageUI/StatsPanel/Panel/Margin/VBox/StatsText") as Label
	assert(stats.text.contains("Concentration: -2.5"), "The car stats show concentration")
	garage.free()

	var arcade: RefCounted = load("res://scripts/arcade_drive.gd").new()
	arcade.call("apply_spec", state.call("race_chassis"), 0.0)
	assert(float(arcade.get("_wheel_grip")) < 1.0, "The arcade drive can take a grip rating below the old floor of 1")

	print("Concentration checks passed.")
	quit()
