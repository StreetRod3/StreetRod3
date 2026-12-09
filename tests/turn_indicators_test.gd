extends SceneTree


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	print("--- Running Turn Indicators Tests ---")
	_test_rear_mirror_indicators()
	_test_cruise_indicator_navigation()
	_test_car_visual_3d_turn_indicators()
	print("--- All Turn Indicators Tests Passed! ---")
	quit(0)


func _test_rear_mirror_indicators() -> void:
	print("Testing rear mirror indicator controls and blinking...")
	var rear_mirror_script: Script = load("res://scripts/rear_mirror.gd")
	var dummy_car := Node3D.new()
	var housing: Control = rear_mirror_script.call("build_housing", dummy_car)
	assert(housing != null, "Rear mirror housing built successfully")

	var left_ind: Control = housing.get_node("Frame/IndicatorLeft") as Control
	var right_ind: Control = housing.get_node("Frame/IndicatorRight") as Control
	assert(left_ind != null, "IndicatorLeft exists on rear mirror frame")
	assert(right_ind != null, "IndicatorRight exists on rear mirror frame")

	# Initial state: inactive
	assert(not bool(left_ind.call("is_indicator_active")), "Left indicator initially inactive")
	assert(not bool(right_ind.call("is_indicator_active")), "Right indicator initially inactive")

	# Activate left
	rear_mirror_script.call("set_indicators_on_housing", housing, true, false)
	assert(bool(left_ind.call("is_indicator_active")), "Left indicator active")
	assert(not bool(right_ind.call("is_indicator_active")), "Right indicator inactive")

	# Activate right
	rear_mirror_script.call("set_indicators_on_housing", housing, false, true)
	assert(not bool(left_ind.call("is_indicator_active")), "Left indicator inactive")
	assert(bool(right_ind.call("is_indicator_active")), "Right indicator active")

	# Both inactive
	rear_mirror_script.call("set_indicators_on_housing", housing, false, false)
	assert(not bool(left_ind.call("is_indicator_active")), "Both indicators inactive")
	assert(not bool(right_ind.call("is_indicator_active")), "Both indicators inactive")

	# Process blinking
	rear_mirror_script.call("set_indicators_on_housing", housing, true, false)
	left_ind.call("_process", 0.1)
	assert(left_ind.visible, "Indicator visible during on phase of blink cycle")
	left_ind.call("_process", 0.25) # total 0.35s > 0.28s -> off phase
	assert(not left_ind.visible, "Indicator hidden during off phase of blink cycle")
	left_ind.call("_process", 0.2) # total 0.55s -> wraps back to on phase
	assert(left_ind.visible, "Indicator visible on next cycle")

	housing.free()
	dummy_car.free()


func _test_cruise_indicator_navigation() -> void:
	print("Testing cruise indicator turn detection and activation...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var rear_mirror_script: Script = load("res://scripts/rear_mirror.gd")

	var cruise := cruise_script.new() as Node3D
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	var trk: Dictionary = TrackFile.load_path("res://assets/maps/california.trk")
	minimap.call("set_track", trk)

	var dummy_car := Node3D.new()
	var housing: Control = rear_mirror_script.call("build_housing", dummy_car)
	var left_ind: Control = housing.get_node("Frame/IndicatorLeft") as Control
	var right_ind: Control = housing.get_node("Frame/IndicatorRight") as Control

	cruise.set("_minimap", minimap)
	cruise.set("_rear_mirror", housing)
	cruise.set("_roaming", true)

	var car_root := CharacterBody3D.new()
	# Place car approaching the first junction at (40, 0, 0) heading East (+X)
	# At (10, 0, 0), distance to junction (40, 0) is 30m (> 25m threshold) -> inactive
	car_root.position = Vector3(10.0, 0.0, 0.0)
	car_root.rotation.y = PI * 0.5
	cruise.set("_roam_car", car_root)

	# Initially with no destination, indicators are inactive
	cruise.call("_update_turn_indicators")
	assert(not bool(left_ind.call("is_indicator_active")), "No indicator when destination is empty")
	assert(not bool(right_ind.call("is_indicator_active")), "No indicator when destination is empty")

	# Setting a destination updates indicators automatically
	cruise.call("set_destination", "drive-in")
	assert(cruise.call("get_destination") == "drive-in", "Destination set to drive-in")

	# At 30m before turn (> 25m threshold), indicator should NOT be active yet
	assert(not bool(left_ind.call("is_indicator_active")), "Indicator inactive when >25m away from turn")
	assert(not bool(right_ind.call("is_indicator_active")), "Indicator inactive when >25m away from turn")

	# Move car to (20, 0, 0) — 20m before junction at (40, 0) (<= 25m threshold)
	car_root.position = Vector3(20.0, 0.0, 0.0)
	cruise.call("_update_turn_indicators")
	var left_active: bool = bool(left_ind.call("is_indicator_active"))
	var right_active: bool = bool(right_ind.call("is_indicator_active"))
	assert(left_active or right_active, "Indicator turns on when route within 25m of turn")

	# Clearing destination automatically turns indicators off
	cruise.call("set_destination", "")
	assert(not bool(left_ind.call("is_indicator_active")), "Left indicator off after destination cleared")
	assert(not bool(right_ind.call("is_indicator_active")), "Right indicator off after destination cleared")

	housing.free()
	minimap.free()
	car_root.free()
	dummy_car.free()
	cruise.free()


func _test_car_visual_3d_turn_indicators() -> void:
	print("Testing 3D car visual turn indicators...")
	var car_scene: PackedScene = load("res://scenes/car_vehicle_visual.tscn")
	var visual: Node3D = car_scene.instantiate() as Node3D
	root.add_child(visual)

	var signals := visual.get_node_or_null("TurnSignals") as Node3D
	assert(signals != null, "TurnSignals container node created on CarPivot")
	assert(signals.get_node_or_null("FrontLeft") != null, "FrontLeft turn signal mesh exists")
	assert(signals.get_node_or_null("FrontRight") != null, "FrontRight turn signal mesh exists")
	assert(signals.get_node_or_null("RearLeft") != null, "RearLeft turn signal mesh exists")
	assert(signals.get_node_or_null("RearRight") != null, "RearRight turn signal mesh exists")

	var fl := signals.get_node("FrontLeft") as MeshInstance3D
	var fr := signals.get_node("FrontRight") as MeshInstance3D
	var rl := signals.get_node("RearLeft") as MeshInstance3D
	var rr := signals.get_node("RearRight") as MeshInstance3D

	# Check positioning matches marker locations
	var body := visual.get_node_or_null("CarBody")
	assert(body != null, "CarBody exists on car visual")
	var m_fl := body.find_child("indicator_front_left", true, false) as MeshInstance3D
	var m_fr := body.find_child("indicator_front_right", true, false) as MeshInstance3D
	var m_rl := body.find_child("indicator_rear_left", true, false) as MeshInstance3D
	var m_rr := body.find_child("indicator_rear_right", true, false) as MeshInstance3D
	assert(m_fl != null and m_fr != null and m_rl != null and m_rr != null, "All 4 indicator marker nodes found in CarBody")

	var fl_expected := visual.to_local(m_fl.global_transform * m_fl.get_aabb().get_center())
	var fr_expected := visual.to_local(m_fr.global_transform * m_fr.get_aabb().get_center())
	var rl_expected := visual.to_local(m_rl.global_transform * m_rl.get_aabb().get_center())
	var rr_expected := visual.to_local(m_rr.global_transform * m_rr.get_aabb().get_center())

	assert(fl.position.distance_to(fl_expected) < 0.001, "FrontLeft light placed at indicator_front_left")
	assert(fr.position.distance_to(fr_expected) < 0.001, "FrontRight light placed at indicator_front_right")
	assert(rl.position.distance_to(rl_expected) < 0.001, "RearLeft light placed at indicator_rear_left")
	assert(rr.position.distance_to(rr_expected) < 0.001, "RearRight light placed at indicator_rear_right")

	assert(m_fl.material_override == fl.material_override, "indicator_front_left shares Left turn material")
	assert(m_fr.material_override == fr.material_override, "indicator_front_right shares Right turn material")
	assert(m_rl.material_override == rl.material_override, "indicator_rear_left shares Left turn material")
	assert(m_rr.material_override == rr.material_override, "indicator_rear_right shares Right turn material")

	assert(fl.position.x > 0.0, "FrontLeft light matches user-viewed driver side (+X)")
	assert(fr.position.x < 0.0, "FrontRight light matches user-viewed passenger side (-X)")
	assert(fl.position.z > 0.0, "Front signals are ahead (+Z)")
	assert(rl.position.z < 0.0, "Rear signals are behind (-Z)")

	var mat_left := fl.material_override as StandardMaterial3D
	var mat_right := fr.material_override as StandardMaterial3D
	assert(mat_left != null, "Left material override assigned")
	assert(mat_right != null, "Right material override assigned")
	assert(not mat_left.emission_enabled, "Initially left emission is disabled")
	assert(not mat_right.emission_enabled, "Initially right emission is disabled")

	# Activate left turn
	visual.call("set_turn_indicators", true, false)
	assert(mat_left.emission_enabled, "Left signal lights up when active")
	assert(not mat_right.emission_enabled, "Right signal stays unlit")

	# Blink cycle on _process
	visual.call("_process", 0.3) # 0.3s -> off cycle (> 0.28s)
	assert(not mat_left.emission_enabled, "Left signal dims during off phase of blink")
	visual.call("_process", 0.22) # total 0.52s -> wraps to on phase (< 0.28s)
	assert(mat_left.emission_enabled, "Left signal lights up again on next blink phase")

	# Activate right turn
	visual.call("set_turn_indicators", false, true)
	assert(not mat_left.emission_enabled, "Left signal turned off")
	assert(mat_right.emission_enabled, "Right signal lights up")

	# Turn both off
	visual.call("set_turn_indicators", false, false)
	assert(not mat_left.emission_enabled, "Left signal off")
	assert(not mat_right.emission_enabled, "Right signal off")

	# Test player_race_car integration
	var player_car_script: Script = load("res://scripts/player_race_car.gd")
	var car := CharacterBody3D.new()
	car.set_script(player_car_script)
	visual.reparent(car)
	visual.name = "CarPivot"

	if car.has_method("set_turn_indicators"):
		car.call("set_turn_indicators", true, false)
		assert(mat_left.emission_enabled, "Forwarding via player_race_car activates left indicator")
		car.call("set_turn_indicators", false, false)
		assert(not mat_left.emission_enabled, "Forwarding via player_race_car turns off indicator")

	car.free()
