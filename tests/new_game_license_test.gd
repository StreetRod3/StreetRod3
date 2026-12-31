extends SceneTree

## New game on the garage clock opens the Driver's Name screen. Back leaves the
## game in progress, and Continue starts over with the name from the license.


func _initialize() -> void:
	call_deferred("_run")


func _wait_scene() -> void:
	await process_frame
	await process_frame


func _run() -> void:
	var state := root.get_node("GameState")
	var save_dir := "/tmp/new-game-license-test-%d-%d" % [OS.get_process_id(), Time.get_ticks_usec()]
	state.set("save_dir", save_dir)
	state.set("legacy_save_path", "")
	state.call("new_game")
	state.set("driver_name", "McGee")
	state.set("money", 1800)

	var garage_scene := load(str(state.call("scene_garage"))) as PackedScene
	assert(change_scene_to_packed(garage_scene) == OK)
	await _wait_scene()
	var garage := current_scene
	assert(garage != null and garage.scene_file_path == str(state.call("scene_garage")))

	garage.call("_on_clock_new_pressed")
	await _wait_scene()
	assert(current_scene != null and current_scene.scene_file_path == str(state.get("SCENE_DRIVER_LICENSE")), "Garage New game opens the Driver's Name screen")
	assert(str(state.get("driver_name")) == "McGee", "Opening the license leaves the game in progress")
	assert(int(state.get("money")) == 1800, "Opening the license keeps the bankroll")
	assert(str(state.get("driver_license_back")) == str(state.call("scene_garage")), "Back is set to the garage")

	current_scene.call("_on_back_pressed")
	await _wait_scene()
	assert(current_scene != null and current_scene.scene_file_path == str(state.call("scene_garage")), "Back from the license returns to the garage")
	assert(str(state.get("driver_name")) == "McGee", "Back leaves the name as it was")
	assert(int(state.get("money")) == 1800, "Back leaves the bankroll as it was")

	current_scene.call("_on_clock_new_pressed")
	await _wait_scene()
	assert(current_scene.scene_file_path == str(state.get("SCENE_DRIVER_LICENSE")))
	var name_edit := current_scene.get_node("Card/NameEdit") as LineEdit
	name_edit.text = "Pat"
	current_scene.call("_on_name_changed", "Pat")
	current_scene.call("_on_continue_pressed")
	await _wait_scene()
	assert(current_scene.scene_file_path == str(state.call("scene_garage")), "Continue from the license starts in the garage")
	assert(str(state.get("driver_name")) == "Pat", "Continue keeps the name from the license")
	assert(int(state.get("money")) == 2500, "Continue starts a new bankroll")

	var menu_scene := load(str(state.get("SCENE_MAIN_MENU"))) as PackedScene
	assert(change_scene_to_packed(menu_scene) == OK)
	await _wait_scene()
	current_scene.call("_on_new_game_pressed")
	await _wait_scene()
	assert(current_scene.scene_file_path == str(state.get("SCENE_DRIVER_LICENSE")), "Main menu New Game still opens the Driver's Name screen")
	assert(str(state.get("driver_license_back")) == str(state.get("SCENE_MAIN_MENU")))
	current_scene.call("_on_back_pressed")
	await _wait_scene()
	assert(current_scene.scene_file_path == str(state.get("SCENE_MAIN_MENU")), "Back from a menu New Game returns to the main menu")

	print("new_game_license_test: OK")
	quit(0)
