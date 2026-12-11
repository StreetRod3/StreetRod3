extends SceneTree


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	print("--- Running Direction Arrow Tests ---")
	_test_direction_arrow_instantiation()
	_test_destination_visibility()
	_test_angle_calculations()
	_test_smoothing()
	_test_camera_update()
	_test_horizontal_orientation()
	_test_cruise_integration()
	print("--- All Direction Arrow Tests Passed! ---")
	quit(0)


func _test_direction_arrow_instantiation() -> void:
	print("Testing DirectionArrow instantiation and defaults...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	assert(arrow != null, "Arrow instantiated successfully")
	assert(arrow.visible == false, "Arrow starts hidden")
	assert(arrow.call("get_destination") == "", "Arrow starts with empty destination")
	assert(arrow.call("is_pointing") == false, "Arrow is not pointing without target")
	assert(arrow.anchor_left == 0.5 and arrow.anchor_right == 0.5, "Arrow is horizontally centered")
	assert(arrow.anchor_top == 0.0 and arrow.anchor_bottom == 0.0, "Arrow anchors to top of viewport")
	assert(arrow.size == Vector2(300.0, 300.0), "Arrow size is enlarged 3x to 300x300")
	assert(arrow.offset_left == -150.0 and arrow.offset_right == 150.0, "Arrow horizontally centered with 300 width")
	assert(arrow.offset_top == 190.0 and arrow.offset_bottom == 490.0, "Arrow offset positioned lower below rear mirror")
	arrow.free()


func _test_destination_visibility() -> void:
	print("Testing DirectionArrow visibility with destination changes...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	root.add_child(arrow)

	# Setting non-empty destination shows the arrow
	arrow.call("set_destination", "gas-station")
	assert(arrow.visible == true, "Arrow becomes visible when destination is set")
	assert(arrow.call("get_destination") == "gas-station", "Destination matches")

	# Clearing destination hides the arrow
	arrow.call("set_destination", "")
	assert(arrow.visible == false, "Arrow hidden when destination is cleared")
	assert(arrow.call("get_destination") == "", "Destination is empty")
	assert(arrow.call("is_pointing") == false, "is_pointing returns false when cleared")

	arrow.free()


func _test_angle_calculations() -> void:
	print("Testing directional angles in all four quadrants...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	root.add_child(arrow)
	arrow.call("set_destination", "target")

	var car_pos := Vector3.ZERO
	var fwd := Vector3(0.0, 0.0, 1.0) # Forward is +Z
	var rgt := Vector3(1.0, 0.0, 0.0) # Right is +X

	# 1. Ahead: Target at (0, 0, 50)
	arrow.call("update_with_vectors", car_pos, Vector3(0.0, 0.0, 50.0), fwd, rgt, 0.0)
	var angle_ahead: float = float(arrow.call("get_target_angle"))
	assert(is_zero_approx(angle_ahead), "Ahead angle should be 0.0, got: %f" % angle_ahead)
	assert(arrow.call("is_pointing") == true, "Arrow is pointing")

	# 2. Right: Target at (50, 0, 0)
	arrow.call("update_with_vectors", car_pos, Vector3(50.0, 0.0, 0.0), fwd, rgt, 0.0)
	var angle_right: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(angle_right, -PI * 0.5), "Right angle should be -PI/2 (flipped left-right), got: %f" % angle_right)

	# 3. Left: Target at (-50, 0, 0)
	arrow.call("update_with_vectors", car_pos, Vector3(-50.0, 0.0, 0.0), fwd, rgt, 0.0)
	var angle_left: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(angle_left, PI * 0.5), "Left angle should be +PI/2 (flipped left-right), got: %f" % angle_left)

	# 4. Behind: Target at (0, 0, -50)
	arrow.call("update_with_vectors", car_pos, Vector3(0.0, 0.0, -50.0), fwd, rgt, 0.0)
	var angle_behind: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(absf(angle_behind), PI), "Behind angle should be +/-PI, got: %f" % angle_behind)

	# 5. Diagonal ahead-right: Target at (20, 0, 20)
	arrow.call("update_with_vectors", car_pos, Vector3(20.0, 0.0, 20.0), fwd, rgt, 0.0)
	var angle_diag_r: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(angle_diag_r, -PI * 0.25), "Ahead-right angle should be -PI/4, got: %f" % angle_diag_r)

	# 6. Diagonal ahead-left: Target at (-20, 0, 20)
	arrow.call("update_with_vectors", car_pos, Vector3(-20.0, 0.0, 20.0), fwd, rgt, 0.0)
	var angle_diag_l: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(angle_diag_l, PI * 0.25), "Ahead-left angle should be +PI/4, got: %f" % angle_diag_l)

	arrow.free()


func _test_smoothing() -> void:
	print("Testing smooth rotation interpolation (lerp_angle)...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	root.add_child(arrow)
	arrow.call("set_destination", "target")

	var car_pos := Vector3.ZERO
	var fwd := Vector3(0.0, 0.0, 1.0)
	var rgt := Vector3(1.0, 0.0, 0.0)

	# Snap to 0
	arrow.call("update_with_vectors", car_pos, Vector3(0.0, 0.0, 50.0), fwd, rgt, 0.0)
	assert(is_zero_approx(float(arrow.call("get_current_angle"))), "Initial angle is 0")

	# Rotate towards right (-PI/2) with small delta
	arrow.call("update_with_vectors", car_pos, Vector3(50.0, 0.0, 0.0), fwd, rgt, 0.02)
	var smoothed_angle: float = float(arrow.call("get_current_angle"))
	assert(smoothed_angle < 0.0 and smoothed_angle > -PI * 0.5, "Smoothed angle moved toward target, got: %f" % smoothed_angle)

	arrow.free()


func _test_camera_update() -> void:
	print("Testing update_target using Camera3D orientation...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	root.add_child(arrow)
	arrow.call("set_destination", "poi")

	var cam := Camera3D.new()
	root.add_child(cam)
	# Camera at (0, 2, -5) looking towards +Z
	cam.position = Vector3(0.0, 2.0, -5.0)
	cam.rotation_degrees = Vector3(-15.0, 180.0, 0.0)

	var car_pos := Vector3.ZERO
	# Target to the right in camera view (screen right is -X for a camera facing +Z)
	var target_right := Vector3(-100.0, 0.0, 0.0)
	arrow.call("update_target", car_pos, target_right, cam, 0.0)
	var angle_rgt: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(angle_rgt, -PI * 0.5), "Camera looking +Z sees target at -X as -PI/2, got: %f" % angle_rgt)

	# Target to the left in camera view (screen left is +X for a camera facing +Z)
	var target_left := Vector3(100.0, 0.0, 0.0)
	arrow.call("update_target", car_pos, target_left, cam, 0.0)
	var angle_lft: float = float(arrow.call("get_target_angle"))
	assert(is_equal_approx(angle_lft, PI * 0.5), "Camera looking +Z sees target at +X as +PI/2, got: %f" % angle_lft)

	cam.free()
	arrow.free()


func _test_horizontal_orientation() -> void:
	print("Testing horizontal (parallel to ground) orientation...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	root.add_child(arrow)
	arrow.call("set_destination", "target")

	# Check pivot rotation is around Y axis
	var car_pos := Vector3.ZERO
	var fwd := Vector3(0.0, 0.0, 1.0)
	var rgt := Vector3(1.0, 0.0, 0.0)
	arrow.call("update_with_vectors", car_pos, Vector3(50.0, 0.0, 0.0), fwd, rgt, 0.0)

	var pivot := arrow.get_node_or_null("Viewport/ArrowWorld/ArrowPivot") as Node3D
	assert(pivot != null, "ArrowPivot exists")
	assert(is_equal_approx(pivot.rotation.y, -PI * 0.5), "Pivot rotates around Y axis (yaw)")
	assert(is_zero_approx(pivot.rotation.x), "Pivot X rotation is 0")
	assert(is_zero_approx(pivot.rotation.z), "Pivot Z rotation is 0")

	# Check child model instance exists and is scaled properly
	var mesh_inst := pivot.get_child(0) as Node3D
	assert(mesh_inst != null, "Arrow mesh instance exists")
	assert(mesh_inst.scale.length_squared() > 1.0, "Model is scaled to visible size")

	# Check camera is positioned below looking up
	var cam_inst := arrow.get_node_or_null("Viewport/ArrowWorld/ArrowCamera") as Camera3D
	assert(cam_inst != null, "ArrowCamera exists")
	assert(cam_inst.position.y < 0.0, "Camera is positioned below origin (viewed from below)")
	assert(cam_inst.rotation_degrees.x > 0.0, "Camera is tilted upwards towards origin")

	var screen_center := cam_inst.unproject_position(pivot.global_position)

	# When target is to the right (pivot rotation = -PI/2): front pointer end is flipped left-right
	arrow.call("update_with_vectors", car_pos, Vector3(50.0, 0.0, 0.0), fwd, rgt, 0.0)
	var tip_world_right := pivot.global_transform * (mesh_inst.transform * Vector3(0.0, 0.0, -0.06))
	var screen_right := cam_inst.unproject_position(tip_world_right)
	assert(screen_right.x < screen_center.x, "Pointer front projects to the LEFT on screen when flipped")

	# When target is to the left (pivot rotation = +PI/2): front pointer end is flipped left-right
	arrow.call("update_with_vectors", car_pos, Vector3(-50.0, 0.0, 0.0), fwd, rgt, 0.0)
	var tip_world_left := pivot.global_transform * (mesh_inst.transform * Vector3(0.0, 0.0, -0.06))
	var screen_left := cam_inst.unproject_position(tip_world_left)
	assert(screen_left.x > screen_center.x, "Pointer front projects to the RIGHT on screen when flipped")

	# When target is straight ahead: front pointer end points UP (ahead on screen)
	arrow.call("update_with_vectors", car_pos, Vector3(0.0, 0.0, 50.0), fwd, rgt, 0.0)
	var tip_world_ahead := pivot.global_transform * (mesh_inst.transform * Vector3(0.0, 0.0, -0.06))
	var screen_ahead := cam_inst.unproject_position(tip_world_ahead)
	assert(screen_ahead.y < screen_center.y, "Pointer front projects UP (ahead) on screen when target is ahead")

	arrow.free()


func _test_cruise_integration() -> void:
	print("Testing cruise integration and target position resolution...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var cruise := cruise_script.new() as Node3D
	var arrow: Control = arrow_script.new()
	cruise.set("_direction_arrow", arrow)
	cruise.add_child(arrow)

	# Test set_destination updates arrow
	cruise.call("set_destination", "drive-in")
	assert(cruise.call("get_destination") == "drive-in", "Cruise destination set")
	assert(arrow.call("get_destination") == "drive-in", "Arrow destination updated")
	assert(arrow.visible == true, "Arrow is visible")

	# Test get_direction_arrow()
	assert(cruise.call("get_direction_arrow") == arrow, "get_direction_arrow returns instance")

	# Test target position resolution
	var pois := {
		"drive-in": {"x": 120.0, "y": 80.0, "z": 0.0, "at": 1},
		"gas-station": {"x": -50.0, "y": 30.0, "z": 0.0, "at": 2}
	}
	cruise.set("_track_pois", pois)
	cruise.set("_roam_places", [
		{"id": "drive-in", "origin": Vector3(120.0, 0.0, 80.0)}
	])
	cruise.set("_has_highway_sign", true)
	cruise.set("_highway_sign_at", Vector3(500.0, 0.0, 200.0))

	# 1. Drive-in resolves from roam places
	cruise.call("set_destination", "drive-in")
	var target_pos_drivein: Vector3 = cruise.call("_destination_target_position")
	assert(target_pos_drivein == Vector3(120.0, 0.0, 80.0), "Resolved drive-in target from roam_places")

	# 2. Highway resolves to highway sign
	cruise.call("set_destination", "highway")
	var target_pos_hwy: Vector3 = cruise.call("_destination_target_position")
	assert(target_pos_hwy == Vector3(500.0, 0.0, 200.0), "Resolved highway target from highway sign")

	# 3. Gas-station resolves from track_pois
	cruise.call("set_destination", "gas-station")
	var target_pos_gas: Vector3 = cruise.call("_destination_target_position")
	assert(target_pos_gas == Vector3(-50.0, 0.0, 30.0), "Resolved gas-station target from track_pois")

	# 4. Clear destination
	cruise.call("set_destination", "")
	assert(arrow.visible == false, "Arrow hidden when cleared")
	assert(cruise.call("_destination_target_position") == Vector3.ZERO, "Empty target returns ZERO")

	cruise.free()
