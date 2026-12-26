extends SceneTree

## The paper draws each car's engine and transmission from its file's options, asks what
## that car is worth, and sells that very car, with nothing extra in spare parts.

const _CarFile := preload("res://scripts/car_file.gd")
const CHALLENGER := "dodge-challenger-1970"
const HEMI := "chrysler-426-hemi"


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state := root.get_node("GameState")
	var cars: Array = state.get("USED_CARS")
	for car: Dictionary in cars:
		var path := str(car.get("car_file", ""))
		var spec := _CarFile.load_path(path)
		assert((spec["errors"] as Array).is_empty(), "%s: %s" % [path, spec["errors"]])
		for list: String in (spec["options"] as Dictionary):
			var stock: Dictionary = spec["engine" if list == "engines" else "transmission"]
			assert((spec["options"][list] as Array).has(str(stock["id"])), "%s: the stock one is not among its %s" % [path, list])

	var seen := {}
	for _visit in 200:
		state.call("roll_newspaper_builds")
		var builds: Dictionary = state.get("newspaper_builds")
		for car: Dictionary in cars:
			var id := str(car["id"])
			var key := "%s | %s | %s" % [id, builds[id]["engine"], builds[id]["transmission"]]
			if not seen.has(key):
				seen[key] = int(state.call("newspaper_car_price", id))
				var names: Array = state.call("newspaper_car_part_names", id)
				var engine: Dictionary = state.call("listing_for", "engine", builds[id]["engine"])
				var box: Dictionary = state.call("listing_for", "transmission", builds[id]["transmission"])
				assert(names[0] == engine["name"] and names[1] == box["name"])
	var keys := seen.keys()
	keys.sort()
	for key: String in keys:
		print("%s: $%d" % [key, seen[key]])
	assert(keys.filter(func(key: String) -> bool: return key.begins_with(CHALLENGER)).size() == 6)

	# A car with no options is always the one its file names, at the listed price.
	assert(seen["vw-beetle-1967 | vw-1600 | gb_vw4"] == 600)

	# A failed assert ends only the function it is in, so each has to say it got to its end.
	assert(_buy(state, HEMI, "gb_auto3-chrysler"))
	assert(_buy(state, "chrysler-440", "gb_man4-chrysler"))

	var bad := _CarFile.parse_text('{"make": "Ford", "register": "res://assets/parts/parts.register", "parts": {"engine": "ford-302", "transmission": "gb_man4-ford", "wheels": "wheel-std"}, "options": {"engines": ["v8-350", "no-such"], "gearboxes": []}}')
	print(bad["errors"])
	assert(str(bad["errors"]).contains("v8-350") and str(bad["errors"]).contains("no-such") and str(bad["errors"]).contains("gearboxes"))
	print("newspaper_builds_test: OK")
	quit()


func _buy(state: Node, engine: String, box: String) -> bool:
	state.call("new_game")
	state.set("money", 20000)
	state.get("newspaper_builds")[CHALLENGER] = {"engine": engine, "transmission": box}
	var price := int(state.call("newspaper_car_price", CHALLENGER))
	assert(str(state.call("buy_or_select_car", CHALLENGER)) == "")
	assert(int(state.get("money")) == 20000 - price)
	var id := str(state.get("current_car_id"))
	assert(int(state.call("car_value", id)) == price)
	assert(str(state.get("equipped_engine_id")) == engine)
	assert(str(state.get("equipped_gearbox_id")) == box)
	var slots: Dictionary = state.get("slot_part_ids")
	assert(slots == state.call("_slots_from", state.call("stock_slot_parts", engine, "Chrysler")))
	assert((state.get("equipped_part_ids") as Array).is_empty())
	# The Challenger's own 383 and 4-speed do not turn up as spares.
	for spare: String in ["chrysler-383", "chrysler-440", HEMI]:
		assert(int(state.call("free_spare_count", "engine", spare)) == 0, spare)
	for spare: String in ["gb_man4-chrysler", "gb_auto3-chrysler"]:
		assert(int(state.call("free_spare_count", "transmission", spare)) == 0, spare)
	assert(bool(state.call("engine_runs")))
	return true
