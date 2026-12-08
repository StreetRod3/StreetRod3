extends SceneTree


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	print("--- Running Cruise Minimap Tests ---")
	_test_dial_polygon()
	_test_road_clipping()
	_test_minimap_toggle()
	_test_tab_input_toggles_roam_only()
	print("--- All Cruise Minimap Tests Passed! ---")
	quit(0)


func _test_dial_polygon() -> void:
	print("Testing minimap dial polygon creation...")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	
	var dial: PackedVector2Array = minimap.call("_dial_polygon", 75.0, 64)
	assert(dial.size() == 64, "Dial polygon has 64 vertices")
	for pt: Vector2 in dial:
		assert(is_equal_approx(pt.length(), 75.0), "Each dial vertex is at radius 75.0")
	
	minimap.free()


func _test_road_clipping() -> void:
	print("Testing road clipping does not bleed past bounding circle...")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	
	var radius := 100.0
	var dial: PackedVector2Array = minimap.call("_dial_polygon", radius, 64)
	
	# Test various roads that cross or extend beyond the bounding circle
	var test_segments := [
		[Vector2(-200.0, 0.0), Vector2(200.0, 0.0), 30.0],       # Long horizontal avenue cutting right through center
		[Vector2(0.0, -150.0), Vector2(0.0, 150.0), 20.0],       # Long vertical street
		[Vector2(-150.0, -150.0), Vector2(150.0, 150.0), 25.0],   # Diagonal road
		[Vector2(0.0, 80.0), Vector2(120.0, 80.0), 25.0],        # Road starting inside and exiting near circle edge
		[Vector2(-120.0, 85.0), Vector2(120.0, 85.0), 20.0],     # Oblique road crossing tangent to edge
	]
	
	for seg: Array in test_segments:
		var a: Vector2 = seg[0]
		var b: Vector2 = seg[1]
		var width: float = seg[2]
		var delta := b - a
		var dir := delta.normalized()
		var norm := Vector2(-dir.y, dir.x)
		var half_w := width * 0.5
		var side := norm * half_w
		var cap := dir * half_w
		var quad := PackedVector2Array([
			a - cap - side,
			a - cap + side,
			b + cap + side,
			b + cap - side,
		])
		
		var clipped_parts: Array[PackedVector2Array] = Geometry2D.intersect_polygons(quad, dial)
		assert(clipped_parts.size() > 0, "Road intersecting dial produces clipped polygon parts")
		for part: PackedVector2Array in clipped_parts:
			for pt: Vector2 in part:
				# Radius of every single vertex must not exceed dial radius
				assert(pt.length() <= radius + 0.001, "Vertex at distance %f exceeds radius %f" % [pt.length(), radius])
	
	minimap.free()


func _test_minimap_toggle() -> void:
	print("Testing minimap enlargement 3-step toggle (normal, x2, x3)...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var cruise := cruise_script.new() as Node3D
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	cruise.set("_minimap", minimap)
	
	# Step 0: Normal
	assert(not cruise.call("is_minimap_enlarged"), "Minimap starts in normal view")
	assert(cruise.call("get_minimap_scale_step") == 0, "Step starts at 0 (normal)")
	cruise.call("_layout_minimap")
	var normal_size: Vector2 = minimap.size
	assert(normal_size.x > 0.0 and normal_size.y > 0.0, "Minimap has non-zero size")
	
	# Step 1: x2
	cruise.call("toggle_minimap_enlarged")
	assert(cruise.call("is_minimap_enlarged"), "Minimap is enlarged at step 1")
	assert(cruise.call("get_minimap_scale_step") == 1, "Step is 1 (x2)")
	var x2_size: Vector2 = minimap.size
	assert(is_equal_approx(x2_size.x, normal_size.x * 2.0), "Step 1 width is 2 times bigger")
	assert(is_equal_approx(x2_size.y, normal_size.y * 2.0), "Step 1 height is 2 times bigger")
	
	# Step 2: x3
	cruise.call("toggle_minimap_enlarged")
	assert(cruise.call("is_minimap_enlarged"), "Minimap is enlarged at step 2")
	assert(cruise.call("get_minimap_scale_step") == 2, "Step is 2 (x3)")
	var x3_size: Vector2 = minimap.size
	assert(is_equal_approx(x3_size.x, normal_size.x * 3.0), "Step 2 width is 3 times bigger")
	assert(is_equal_approx(x3_size.y, normal_size.y * 3.0), "Step 2 height is 3 times bigger")
	
	# Cycle back: Normal
	cruise.call("toggle_minimap_enlarged")
	assert(not cruise.call("is_minimap_enlarged"), "Minimap toggles back to normal view")
	assert(cruise.call("get_minimap_scale_step") == 0, "Step cycles back to 0")
	assert(is_equal_approx(minimap.size.x, normal_size.x), "Minimap width restored to normal")
	assert(is_equal_approx(minimap.size.y, normal_size.y), "Minimap height restored to normal")
	
	minimap.free()
	cruise.free()


func _test_tab_input_toggles_roam_only() -> void:
	print("Testing Tab key input during free roam...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var cruise := cruise_script.new() as Node3D
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	cruise.set("_minimap", minimap)
	cruise.call("_layout_minimap")
	
	var tab_event := InputEventKey.new()
	tab_event.keycode = KEY_TAB
	tab_event.pressed = true
	tab_event.echo = false
	
	# When NOT roaming, Tab does not toggle minimap
	cruise.set("_roaming", false)
	cruise.call("_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 0, "Tab does not toggle minimap outside free roam")
	
	# When roaming, Tab cycles through normal -> x2 -> x3 -> normal
	cruise.set("_roaming", true)
	cruise.call("_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 1, "Tab toggles minimap to x2 during free roam")
	
	cruise.call("_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 2, "Tab toggles minimap to x3 during free roam")
	
	cruise.call("_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 0, "Tab toggles minimap back to normal during free roam")
	
	# Test via _unhandled_input as well
	cruise.call("_unhandled_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 1, "_unhandled_input also toggles to x2 during free roam")
	
	cruise.call("_unhandled_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 2, "_unhandled_input toggles to x3 during free roam")
	
	cruise.call("_unhandled_input", tab_event)
	assert(cruise.call("get_minimap_scale_step") == 0, "_unhandled_input toggles back to normal")
	
	minimap.free()
	cruise.free()
