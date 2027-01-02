extends SceneTree

## A car whose file lists its factory paint is only ever in one of those schemes, in the
## paper and with a rival, and both of its paints go with it when it is bought, lost, won,
## and saved. Any other car's accent is left unpainted.

const CAR := "studebaker-starliner-1953"
const PLAIN := "chevy-impala-1967"

var _state: Node
var _schemes: Array[Dictionary] = []


func _initialize() -> void:
	call_deferred("_run")


## A failed assert ends only the function it is in, which then gives false.
func _run() -> void:
	_state = root.get_node("GameState")
	_state.call("new_game")
	var presets: Array = CarFile.load_path(_file(CAR))["model"]["accent"]["presets"]
	for preset: Dictionary in presets:
		_schemes.append({"body": preset["body"], "accent": preset["body"] if bool(preset["accent_is_body"]) else preset["accent"]})
	var ok := _check_paper() and _check_rival() and _check_car()
	print("factory_paint_test: %s" % ("OK" if ok else "FAILED"))
	quit(0 if ok else 1)


func _file(id: String) -> String:
	return str(_state.call("car_file_path", id))


func _listed(body: Color, accent: Color) -> bool:
	for scheme in _schemes:
		if (scheme["body"] as Color).is_equal_approx(body) and (scheme["accent"] as Color).is_equal_approx(accent):
			return true
	return false


func _check_paper() -> bool:
	assert(_schemes.size() > 20, "The Starliner has its factory paints")
	var seen := {}
	for i in 40:
		_state.call("roll_newspaper_colors")
		var body: Color = _state.call("newspaper_color", CAR)
		var accent: Color = _state.call("newspaper_accent", CAR)
		assert(_listed(body, accent), "Not a factory paint: %s over %s" % [accent, body])
		seen[[body, accent]] = true
		assert((_state.call("newspaper_accent", PLAIN) as Color).a == 0.0, "Other cars' accents are not painted")
	assert(seen.size() > 8, "The paper has it in many paints, not %d" % seen.size())
	_state.set("money", 100000)
	_state.call("buy_or_select_car", CAR)
	assert((_state.get("car_color") as Color).is_equal_approx(_state.call("newspaper_color", CAR)), "It comes in the ad's paint")
	assert((_state.get("car_cove_color") as Color).is_equal_approx(_state.call("newspaper_accent", CAR)), "With the ad's roof")
	return true


## The player's car goes to a rival, through a save, and back.
func _check_rival() -> bool:
	_state.call("_meet_opponent", "Tester")
	var rivals: Array = _state.get("opponents")
	var opp: Dictionary = rivals[0]
	opp["car_file"] = _file(CAR)
	opp["car_id"] = CAR
	_state.call("_paint_opponent", opp)
	assert(_listed(opp["color"], _state.call("opponent_accent", opp)), "A rival's is in a factory paint")
	var body: Color = opp["color"]
	var accent: Color = opp["accent"]
	var saved: Variant = JSON.parse_string(JSON.stringify({"opponents": _state.call("_opponents_for_save")}))
	_state.call("_load_saved_opponents", saved)
	opp = (_state.get("opponents") as Array)[0]
	assert((opp["color"] as Color).is_equal_approx(body) and (opp["accent"] as Color).is_equal_approx(accent), "It is saved")
	var won: Dictionary = _state.call("_opponent_car_record", opp)
	assert((won["cove_color"] as Color).is_equal_approx(accent), "And comes with the car when it is won")
	# An older save has no accent.
	opp.erase("accent")
	assert((_state.call("opponent_accent", opp) as Color).a == 0.0)
	return true


## On the model: the roof and the upholstery are marked, the rims take the paint, and the
## lamps are their own until they flash.
func _check_car() -> bool:
	var car := (load("res://scenes/car_vehicle_visual.tscn") as PackedScene).instantiate() as Node3D
	var paint := Color(0.2, 0.5, 0.3)
	assert(bool(car.call("prepare_preview", _file(CAR), paint, Color.WHITE)))
	root.add_child(car)
	car.call("set_car_body_color", paint)
	var inst := car.get_node(^"CarBody").get_child(0) as Node3D
	assert(absf(inst.scale.x - 1.0) < 0.001, "The car is drawn its real size, not %s" % inst.scale.x)
	var body := car.find_child(CAR, true, false) as MeshInstance3D
	var mat := body.get_surface_override_material(0) as ShaderMaterial
	assert(float(mat.get_shader_parameter("use_upholstery")) == 1.0 and float(mat.get_shader_parameter("use_accent")) == 1.0)
	assert((mat.get_shader_parameter("accent_color") as Color).is_equal_approx(Color.WHITE))
	var rims := 0
	for node in car.get_node(^"WheelFrontLeft").find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		for i in mesh_instance.mesh.get_surface_count():
			if mesh_instance.mesh.surface_get_material(i).resource_name == "body paint":
				rims += 1
				assert((mesh_instance.get_active_material(i) as StandardMaterial3D).albedo_color.is_equal_approx(paint), "The rim is the car's color")
	assert(rims == 1, "The wheel has its painted rim")
	var lamp := car.find_child("indicator_front_left", true, false) as MeshInstance3D
	var other := car.find_child("indicator_front_right", true, false) as MeshInstance3D
	assert(lamp.material_override == null, "The lamps are as in the model")
	car.set("_turn_left_active", true)
	car.set("_turn_blink_timer", 0.0)
	car.call("_update_turn_signal_materials")
	assert(lamp.material_override != null and other.material_override == null, "And the left one flashes")
	car.free()
	return true
