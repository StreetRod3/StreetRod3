extends SceneTree

## California vs Missouri plate styles from where a car was bought.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var Plate := load("res://scripts/license_plate.gd")
	assert(Plate.style_for_location(Locations.CALIFORNIA) == Plate.STYLE_CA)
	assert(Plate.style_for_location(Locations.ST_LOUIS) == Plate.STYLE_MO)
	assert(Plate.style_for_location(Locations.DETROIT) == Plate.STYLE_CA)
	assert(Plate.normalize_style("") == Plate.STYLE_CA)
	assert(Plate.normalize_style("nope") == Plate.STYLE_CA)
	assert(Plate.normalize_style(Plate.STYLE_MO) == Plate.STYLE_MO)

	var ca: ShaderMaterial = Plate.material("123 ABC", false, Plate.STYLE_CA)
	var mo: ShaderMaterial = Plate.material("123 ABC", false, Plate.STYLE_MO)
	assert(ca != null, "California plate material should build")
	assert(mo != null, "Missouri plate material should build")
	assert(ca != mo, "California and Missouri plates are different materials")

	var state: Node = get_root().get_node("GameState")
	state.call("new_game")
	assert(state.get("car_bought_at") == Locations.CALIFORNIA)
	assert(state.call("active_plate_style") == Plate.STYLE_CA)

	state.set("location", Locations.ST_LOUIS)
	var err: String = str(state.call("buy_or_select_car", state.get("DEFAULT_CAR_ID")))
	# new_game already owns the default car; buy another listed car if that fails.
	if not err.is_empty():
		var cars: Array = state.get("USED_CARS")
		assert(not cars.is_empty(), "USED_CARS should be loaded")
		var other := ""
		for row: Dictionary in cars:
			var id := str(row.get("id", ""))
			if id != state.get("DEFAULT_CAR_ID"):
				other = id
				break
		assert(not other.is_empty())
		state.set("money", 999999)
		err = str(state.call("buy_or_select_car", other))
	assert(err.is_empty(), "buy should succeed: %s" % err)
	assert(state.get("car_bought_at") == Locations.ST_LOUIS)
	assert(state.call("active_plate_style") == Plate.STYLE_MO)

	# Travelling does not change plates on a car already owned.
	state.set("location", Locations.CALIFORNIA)
	assert(state.call("active_plate_style") == Plate.STYLE_MO)

	print("license_plate_test: ok")
	quit(0)
