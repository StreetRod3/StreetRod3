extends SceneTree

## A hardtop comes off and goes back on in the garage, for money, with the door windows
## down while it is off, and each car, saved game and rival keeps its own.

const CAR := "syrena-sport-1960"
const CAR_FILE := "res://assets/cars/syrena-sport-1960.car"


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state: Node = get_root().get_node("GameState")
	state.call("new_game")
	assert(not bool(state.call("car_has_hardtop")), "The first car's roof stays on")
	assert(not str(state.call("toggle_hardtop")).is_empty(), "There is nothing to take off it")
	var first := str(state.get("current_car_id"))
	state.set("money", 50000)
	var err := str(state.call("buy_or_select_car", CAR))
	assert(err.is_empty(), "buy should succeed: %s" % err)
	var syrena := str(state.get("current_car_id"))
	var spec: Dictionary = state.get("car_spec")
	assert((spec["errors"] as Array).is_empty())
	assert(bool(state.call("car_has_hardtop")) and not bool(state.get("hardtop_off")), "It comes with the hardtop on")
	_check_shown(false)

	var price := int(state.get("HARDTOP_JOB_PRICE"))
	var weight := float((state.call("race_chassis") as Dictionary)["mass"])
	state.set("money", price - 1)
	assert(not str(state.call("toggle_hardtop")).is_empty() and not bool(state.get("hardtop_off")), "The job is not free")
	state.set("money", price)
	assert(str(state.call("toggle_hardtop")).is_empty())
	assert(bool(state.get("hardtop_off")) and int(state.get("money")) == 0)
	var lighter := float((state.call("race_chassis") as Dictionary)["mass"])
	assert(is_equal_approx(weight - lighter, float((spec["hardtop"] as Dictionary)["mass"])), "The hardtop's weight comes off")
	assert(float(state.call("weight_accel")) > 1.0)
	_check_shown(true)

	# It is this car's alone.
	assert(str(state.call("select_owned_car", first)).is_empty())
	assert(not bool(state.get("hardtop_off")))
	assert(str(state.call("select_owned_car", syrena)).is_empty())
	assert(bool(state.get("hardtop_off")))

	# A saved game keeps it, and one from before there were hardtops has it on.
	var saved: Dictionary = JSON.parse_string(JSON.stringify(state.call("_cars_for_save")))
	var row: Dictionary = saved[syrena]
	assert(bool((state.call("_record_from_save", row, CAR) as Dictionary)["hardtop_off"]))
	row.erase("hardtop_off")
	assert(not bool((state.call("_record_from_save", row, CAR) as Dictionary)["hardtop_off"]))

	# A rival's comes over as it was, and weighs less with it off.
	var opp := {"car_id": CAR, "car_file": CAR_FILE, "hardtop_off": true}
	assert(bool((state.call("_opponent_car_record", opp) as Dictionary)["hardtop_off"]))
	assert(float(state.call("opponent_weight_accel", opp)) > 1.0)
	opp["hardtop_off"] = false
	assert(is_equal_approx(float(state.call("opponent_weight_accel", opp)), 1.0))

	state.set("money", price)
	assert(str(state.call("toggle_hardtop")).is_empty() and not bool(state.get("hardtop_off")), "It goes back on")
	_check_shown(false)
	print("hardtop_test: OK")
	quit(0)


## The player's car, and a preview of the same car, show the hardtop and windows or not.
func _check_shown(off: bool) -> void:
	var scene: PackedScene = load("res://scenes/car_vehicle_visual.tscn")
	for preview: bool in [false, true]:
		var car := scene.instantiate() as Node3D
		if preview:
			var none: Array[String] = []
			assert(bool(car.call("prepare_preview", CAR_FILE, Color.RED, Color(0, 0, 0, 0), none, off)))
		get_root().add_child(car)
		for name: String in ["hardtop", "glass_left", "glass_right"]:
			var node := car.find_child(name, true, false) as Node3D
			assert(node != null, "The model has its %s" % name)
			assert(node.visible != off)
		car.free()
