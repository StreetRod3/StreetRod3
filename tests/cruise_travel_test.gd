extends SceneTree

## Tests seamless continuity of position, speed, direction and gear
## when traveling between locations in free roam mode.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	print("--- Running Cruise Travel Tests ---")
	_test_car_set_initial_motion()
	_test_highway_travel_handover()
	print("--- All Cruise Travel Tests Passed! ---")
	quit(0)


func _test_car_set_initial_motion() -> void:
	print("Testing player_race_car set_initial_motion...")
	var car_script: Script = load("res://scripts/player_race_car.gd")
	var car := CharacterBody3D.new()
	car.set_script(car_script)
	root.add_child(car)
	
	car.call("set_initial_motion", 26.5, 0.75, 2)
	assert(is_equal_approx(float(car.call("get_forward_speed")), 26.5), "Initial forward speed is set")
	assert(is_equal_approx(float(car.get("rotation").y), 0.75), "Initial heading yaw is set")
	assert(int(car.call("get_gear_index")) == 2, "Initial gear is set")
	assert(not bool(car.call("is_stalled")), "Car is not stalled")
	
	var planar: Vector3 = car.call("planar_velocity")
	var expected_planar := Vector3(sin(0.75), 0.0, cos(0.75)) * 26.5
	assert(planar.is_equal_approx(expected_planar), "Planar velocity matches heading and speed")
	
	car.queue_free()


func _test_highway_travel_handover() -> void:
	print("Testing cruise highway travel handover calculations...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var car_script: Script = load("res://scripts/player_race_car.gd")
	# Source town (California): heading East (+X) out of town
	var src_cruise := cruise_script.new() as Node3D
	root.add_child(src_cruise)
	src_cruise.set("_roaming", true)
	src_cruise.set("_has_highway_sign", true)
	var src_sign_at := Vector3(300.0, 0.0, 0.0)
	var src_out_dir := Vector3(1.0, 0.0, 0.0)
	src_cruise.set("_highway_sign_at", src_sign_at)
	src_cruise.set("_highway_out_dir", src_out_dir)
	src_cruise.set("_highway_half_w", 14.0)
	
	var car := CharacterBody3D.new()
	car.set_script(car_script)
	src_cruise.add_child(car)
	
	# Right-hand lane offset: out_right = Vector3.UP.cross(src_out_dir) = (0, 0, -1)
	var src_out_right := Vector3.UP.cross(src_out_dir).normalized()
	var lane_offset := 4.5
	car.global_position = src_sign_at + src_out_dir * 8.0 + src_out_right * lane_offset
	car.rotation.y = atan2(src_out_dir.x, src_out_dir.z)
	car.call("set_initial_motion", 30.0, car.rotation.y, 3)
	src_cruise.set("_roam_car", car)
	
	assert(bool(src_cruise.call("_roam_behind_highway_sign")), "Car is behind highway sign heading out")
	
	# Destination town (St. Louis): heading West (-X) out of town, so into_town is (+X)
	var dst_cruise := cruise_script.new() as Node3D
	root.add_child(dst_cruise)
	dst_cruise.set("_roaming", true)
	dst_cruise.set("_has_highway_sign", true)
	var dst_sign_at := Vector3(-200.0, 0.0, 0.0)
	var dst_out_dir := Vector3(-1.0, 0.0, 0.0)
	dst_cruise.set("_highway_sign_at", dst_sign_at)
	dst_cruise.set("_highway_out_dir", dst_out_dir)
	dst_cruise.set("_highway_half_w", 14.0)
	
	# Check spawn calculation with handover parameters
	var state := root.get_node("GameState")
	state.set("roam_travel_speed", 30.0)
	state.set("roam_travel_lane_offset", lane_offset)
	state.set("roam_travel_rel_yaw", 0.0)
	state.set("roam_travel_gear", 3)
	
	var spawn: Dictionary = dst_cruise.call("_roam_spawn_highway", {})
	var spawn_pos: Vector3 = spawn["pos"]
	var spawn_yaw: float = float(spawn["yaw"])
	
	var dst_into_town := -dst_out_dir # (+1, 0, 0)
	var dst_in_right := Vector3.UP.cross(dst_into_town).normalized() # (0, 0, -1)
	var expected_pos := dst_sign_at + dst_out_dir * 12.0 + dst_in_right * lane_offset
	expected_pos.y = 0.35
	assert(spawn_pos.is_equal_approx(expected_pos), "Spawn position correctly applies lane offset on destination highway")
	
	var expected_yaw := atan2(dst_into_town.x, dst_into_town.z)
	assert(is_equal_approx(spawn_yaw, expected_yaw), "Spawn heading yaw enters into town matching inbound highway direction")
	
	src_cruise.queue_free()
	dst_cruise.queue_free()
