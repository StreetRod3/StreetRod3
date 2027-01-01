extends SceneTree

## The paper builds each car from its file's options, now and then as a hot rod, asks what
## that car is worth, and sells that very car, with nothing extra in spare parts.

const _CarFile := preload("res://scripts/car_file.gd")
const VISITS := 60
const REGISTER := '"register": "res://assets/parts/parts.register", "parts": {"engine": "ford-302", "transmission": "gb_man4-ford", "wheels": "wheel-std"}'

var _state: Node
var _specs := {}


func _initialize() -> void:
	call_deferred("_run")


## A failed assert ends only the function it is in, which then gives false.
func _run() -> void:
	_state = root.get_node("GameState")
	_state.call("new_game")
	var ok := _check_files() and _check_papers() and _check_six_pack() and _check_errors()
	print("newspaper_builds_test: %s" % ("OK" if ok else "FAILED"))
	quit(0 if ok else 1)


func _spec(car_id: String) -> Dictionary:
	if not _specs.has(car_id):
		_specs[car_id] = _CarFile.load_path(str(_state.call("car_file_path", car_id)))
	return _specs[car_id]


func _part(id: String) -> Dictionary:
	return _state.call("listing_for", "part", id)


## Every car file is good, and the stock car is one of those the paper may sell.
func _check_files() -> bool:
	for car: Dictionary in _state.get("USED_CARS"):
		var id := str(car["id"])
		var spec := _spec(id)
		assert((spec["errors"] as Array).is_empty(), "%s: %s" % [id, spec["errors"]])
		var options: Dictionary = spec["options"]
		var engines: Array = options["engines"]
		var plain := {"id": str(spec["engine"]["id"]), "parts": [] as Array[String]}
		assert(engines.is_empty() or engines.has(plain), "%s: engines" % id)
		var boxes: Array = options["transmissions"]
		assert(boxes.is_empty() or boxes.has(str(spec["transmission"]["id"])), "%s: transmissions" % id)
		var stock: Dictionary = _state.call("stock_slot_parts", str(spec["engine"]["id"]), str(spec["make"]))
		for slot: String in options["parts"]:
			assert((options["parts"][slot] as Array).has(str(stock[slot])), "%s: %s" % [id, slot])
	return true


func _check_papers() -> bool:
	var seen := {}
	var bought := {}
	for _visit in VISITS:
		_state.call("roll_newspaper_builds")
		var builds: Dictionary = _state.get("newspaper_builds")
		for id: String in builds:
			var rec: Dictionary = builds[id]["record"]
			assert(_check_build(id, rec, bool(builds[id]["hot_rod"])))
			var kind := "%s%s" % [id, " HOT ROD" if builds[id]["hot_rod"] else ""]
			if not seen.has(kind):
				seen[kind] = {"n": 0, "low": 1000000, "high": 0, "parts": ""}
			var row: Dictionary = seen[kind]
			var price := int(builds[id]["price"])
			row["n"] += 1
			row["low"] = mini(row["low"], price)
			if price > int(row["high"]):
				row["high"] = price
				row["parts"] = ", ".join((_state.call("newspaper_car_part_names", id) as Array).slice(0, 12))
			# One of each kind goes to the garage.
			if not bought.has(kind):
				bought[kind] = true
				assert(_buy(id), kind)
	var kinds := seen.keys()
	kinds.sort()
	for kind: String in kinds:
		var row: Dictionary = seen[kind]
		print("%s x%d: $%d to $%d, dearest: %s" % [kind, row["n"], row["low"], row["high"], row["parts"]])
	assert(kinds.has("ford-coupe-1932 HOT ROD") and not kinds.has("packard-clipper-1955 HOT ROD"))
	return true


## What is on the car goes together.
func _check_build(id: String, rec: Dictionary, hot_rod: bool) -> bool:
	var spec := _spec(id)
	var make := str(spec["make"])
	var slots: Dictionary = rec["slot_parts"]
	var engine: Dictionary = _state.call("listing_for", "engine", str(rec["engine_id"]))
	var family := str(engine["family"])
	var stock: Dictionary = _state.call("stock_slot_parts", str(rec["engine_id"]), make)
	var label := "%s %s" % [id, slots]
	var driveline: String = _state.call("driveline_make", make)
	var box_makes: Array = _state.call("gearbox_makes", make)
	assert(engine["make"] == make and box_makes.has(_state.call("listing_for", "transmission", str(rec["gearbox_id"]))["make"]), label)
	var special := 0
	for slot: String in slots:
		var part := _part(str(slots[slot]))
		special += int(slots[slot] != stock[slot])
		if part.is_empty():
			assert(slots[slot] == "none", label)
			continue
		assert(part["slot"] == _state.call("spot_kind", slot), label)
		assert(str(part.get("family", family)) == family and str(part.get("make", driveline)) == driveline and not part.has("shop"), label)
	var intake := _part(str(slots["intake"]))
	for i in 4:
		var carb := _part(str(slots[["carb", "carb_2", "carb_3", "carb_4"][i]]))
		assert(carb.is_empty() == (i >= int(intake["carbs"])), label)
		assert(carb.is_empty() or carb["barrels"] == intake["barrels"], label)
	var dual := bool(_part(str(slots["exhaust"])).get("dual", false))
	assert((slots["muffler_left"] == slots["muffler"]) if dual else slots["muffler_left"] == "none", label)
	if dual and str(family) in ["chevy-stovebolt", "chrysler-slant6"]:
		assert(_part(str(slots["manifold"]))["style"] == "split", label)
	# A save leaves it as it is.
	assert(_state.call("_slots_from", slots) == slots, label)
	assert(not hot_rod or special + int(rec["wheel_id"] != spec["wheels"]["part"]) >= 3, label)
	return true


func _buy(id: String) -> bool:
	var builds: Dictionary = _state.get("newspaper_builds")
	var build: Dictionary = builds[id]
	var rec: Dictionary = build["record"]
	_state.call("new_game")
	_state.set("money", 20000)
	assert(str(_state.call("buy_or_select_car", id)) == "")
	assert(int(_state.get("money")) == 20000 - int(build["price"]))
	assert(int(_state.call("car_value", str(_state.get("current_car_id")))) == int(build["price"]))
	assert(str(_state.get("equipped_engine_id")) == rec["engine_id"])
	assert(str(_state.get("equipped_gearbox_id")) == rec["gearbox_id"])
	assert(str(_state.get("equipped_wheel_id")) == rec["wheel_id"])
	assert(_state.get("slot_part_ids") == rec["slot_parts"])
	assert(bool(_state.call("engine_runs")))
	for part_id: String in (rec["slot_parts"] as Dictionary).values():
		if part_id != "none":
			assert(str(_state.call("part_fit_trouble", _part(part_id))) == "", part_id)
			assert(int(_state.call("free_spare_count", "part", part_id)) == 0, part_id)
	for engine: Dictionary in _state.get("ENGINES"):
		assert(int(_state.call("free_spare_count", "engine", str(engine["id"]))) == 0, engine["id"])
	return true


## The 440 Six Pack comes with three two-barrels, and only the 440 has it from the factory.
func _check_six_pack() -> bool:
	var options: Dictionary = _spec("dodge-challenger-1970")["options"]
	var found := 0
	for _try in 200:
		var rec: Dictionary = _state.call("_draw_build", "dodge-challenger-1970", options, false)["record"]
		if rec["slot_parts"]["intake"] == "intake-wedge-sixpack":
			found += 1
			assert(rec["engine_id"] == "chrysler-440")
			for slot: String in ["carb", "carb_2", "carb_3"]:
				assert(rec["slot_parts"][slot] == "carb-2bbl")
	assert(found > 0)
	return true


func _check_errors() -> bool:
	for case: Array in [
		['{"engines": ["v8-350"]}', "is for a GM"],
		['{"engines": ["no-such"]}', "was not found"],
		['{"engines": [{"id": "ford-302", "parts": ["intake-flathead-3x2"]}]}', "does not fit the engine"],
		['{"gearboxes": []}', "only engines, transmissions, parts, hot_rod"],
		['{"parts": {"intake": ["intake"]}}', "Car options parts has no"],
		['{"parts": {"springs": ["shocks-gas"]}}', "does not go in the springs slot"],
		['{"hot_rod": {"chance": 0.5, "engines": ["v8-350"]}}', "is for a GM"],
	]:
		var bad := _CarFile.parse_text('{"make": "Ford", %s, "options": %s}' % [REGISTER, case[0]])
		assert(str(bad["errors"]).contains(case[1]), "%s: %s" % [case[0], bad["errors"]])
	return true
