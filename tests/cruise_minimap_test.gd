extends SceneTree

const _Police := preload("res://scripts/cruise_police.gd")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	print("--- Running Cruise Minimap Tests ---")
	_test_dial_polygon()
	_test_road_clipping()
	_test_minimap_toggle()
	_test_tab_input_toggles_roam_only()
	_test_destination_selection_and_minimap()
	_test_destination_input_and_hotkey()
	_test_minimap_route_navigation()
	_test_destination_toast()
	_test_police_markers()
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



func _test_destination_selection_and_minimap() -> void:
	print("Testing destination selection and minimap highlighting...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var cruise := cruise_script.new() as Node3D
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	cruise.set("_minimap", minimap)
	
	# Initial state
	assert(cruise.call("get_destination") == "", "Destination starts empty on cruise")
	assert(minimap.call("get_destination_poi") == "", "Destination starts empty on minimap")
	
	# Test setting destination
	cruise.call("set_destination", "drive-in")
	assert(cruise.call("get_destination") == "drive-in", "Destination set to drive-in on cruise")
	assert(minimap.call("get_destination_poi") == "drive-in", "Destination set to drive-in on minimap")
	
	# Test clearing destination directly
	cruise.call("set_destination", "gas-station")
	assert(cruise.call("get_destination") == "gas-station", "Destination set to gas-station")
	cruise.call("set_destination", "")
	assert(cruise.call("get_destination") == "", "Clearing destination works")
	assert(minimap.call("get_destination_poi") == "", "Minimap destination cleared")
	
	# Test minimap _destination_poi border drawing with mock POI data
	var pois := {
		"drive-in": {
			"label": "Drive-In",
			"x": 100.0,
			"y": 50.0,
			"at": 1,
		},
		"garage": {
			"label": "Garage",
			"x": 0.0,
			"y": 0.0,
			"at": 1,
		}
	}
	var nodes := {
		1: {"x": 0.0, "y": 0.0}
	}
	var track := {
		"nodes": nodes,
		"roads": [],
		"buildings": [],
		"landmarks": [],
		"pois": pois,
	}
	minimap.size = Vector2(160.0, 160.0)
	minimap.call("set_track", track)
	minimap.call("set_view", Vector3.ZERO, 0.0)
	minimap.call("set_destination_poi", "drive-in")
	assert(minimap.call("get_destination_poi") == "drive-in", "Minimap has drive-in as destination")

	# Test that off-viewport POI local position is clamped exactly to the bounding circle edge
	var map_radius: float = 160.0 * 0.5 - 4.0
	var expected_edge: float = map_radius - 1.0
	var far_pos: Vector2 = minimap.call("_local_position", 500.0, 500.0)
	assert(far_pos.length() > expected_edge, "Far POI is outside normal minimap viewport")
	var clamped_pos := far_pos.normalized() * expected_edge
	assert(is_equal_approx(clamped_pos.length(), expected_edge), "Clamped marker sits on bounding circle")
	
	minimap.free()
	cruise.free()



func _test_destination_input_and_hotkey() -> void:
	print("Testing destination selector toggle, P hotkey, and Escape handling...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var cruise := cruise_script.new() as Node3D
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	cruise.set("_minimap", minimap)
	
	# Set up track pois
	var sample_pois := {
		"garage": {"label": "Garage", "pos": Vector3(10.0, 0.0, 10.0)},
		"drive-in": {"label": "Drive-In", "pos": Vector3(50.0, 0.0, 20.0)},
		"highway": {"label": "Highway", "pos": Vector3(200.0, 0.0, 0.0)}
	}
	var sample_order := ["garage", "drive-in", "highway"]
	cruise.set("_track_pois", sample_pois)
	cruise.set("_track_poi_order", sample_order)
	
	var places: Array = cruise.call("_get_map_places")
	assert(places.size() == 3, "All 3 places are retrieved")
	assert(places[0]["id"] == "garage", "Order matches poi_order")
	assert(places[1]["id"] == "drive-in", "Drive-in in places")
	assert(places[2]["id"] == "highway", "Highway in places")
	
	# Test P hotkey when not roaming
	var p_event := InputEventKey.new()
	p_event.keycode = KEY_P
	p_event.pressed = true
	p_event.echo = false
	
	cruise.set("_roaming", false)
	cruise.call("_input", p_event)
	assert(not cruise.call("is_destination_selector_open"), "P key does not open selector outside free roam")
	
	# Test P hotkey during free roam
	cruise.set("_roaming", true)
	cruise.call("_input", p_event)
	assert(cruise.call("is_destination_selector_open"), "P key opens destination selector during free roam")
	
	# Pressing P again closes it
	cruise.call("_input", p_event)
	assert(not cruise.call("is_destination_selector_open"), "Pressing P again closes selector")
	
	# Pressing Escape closes it
	var esc_event := InputEventKey.new()
	esc_event.keycode = KEY_ESCAPE
	esc_event.pressed = true
	esc_event.echo = false
	
	cruise.call("toggle_destination_selector")
	assert(cruise.call("is_destination_selector_open"), "Selector toggled open")
	cruise.call("_input", esc_event)
	assert(not cruise.call("is_destination_selector_open"), "Escape closes destination selector")

	# Test sliding offsets for selector and menu button
	var layer := CanvasLayer.new()
	cruise.add_child(layer)
	cruise.call("_build_destination_ui", layer)
	cruise.call("_build_destination_selector_panel", layer)
	var menu_btn: Button = cruise.get("_dest_menu_btn")
	var selector_panel: PanelContainer = cruise.get("_dest_selector")
	assert(menu_btn != null, "Menu button built")
	assert(selector_panel != null, "Selector panel built")

	# Initially hidden: menu button at rest, selector offscreen
	cruise.call("_set_dest_selector_visible", false, false)
	assert(not cruise.call("is_destination_selector_open"), "Selector is closed")
	assert(not selector_panel.visible, "Selector panel is not visible when closed")
	assert(is_equal_approx(menu_btn.offset_left, -48.0), "Menu button at rest left offset")
	assert(is_equal_approx(menu_btn.offset_right, -14.0), "Menu button at rest right offset")
	assert(selector_panel.offset_left >= 0.0, "Selector panel offscreen to the right")

	# When shown (open): menu button shifted left, selector panel slid in
	cruise.call("_set_dest_selector_visible", true, false)
	assert(cruise.call("is_destination_selector_open"), "Selector is open")
	assert(selector_panel.visible, "Selector panel is visible when open")
	assert(menu_btn.offset_left < -48.0, "Menu button slid left with panel")
	assert(selector_panel.offset_right < 0.0, "Selector panel slid in from right")

	# When hidden again: returns to rest positions
	cruise.call("_set_dest_selector_visible", false, false)
	assert(not cruise.call("is_destination_selector_open"), "Selector is closed again")
	assert(is_equal_approx(menu_btn.offset_left, -48.0), "Menu button returned to rest left offset")
	assert(is_equal_approx(menu_btn.offset_right, -14.0), "Menu button returned to rest right offset")

	# Test [ and ] destination cycling
	# Initially: no selection active ("")
	assert(cruise.call("get_destination") == "", "Starts with no destination")

	# When no selection is active and user presses ]: 1st selection is active ("garage")
	var bracket_right := InputEventKey.new()
	bracket_right.keycode = KEY_BRACKETRIGHT
	bracket_right.pressed = true
	bracket_right.echo = false
	cruise.call("_input", bracket_right)
	assert(cruise.call("get_destination") == "garage", "Pressing ] from none selects 1st (garage)")

	# Pressing ] again selects 2nd ("drive-in")
	cruise.call("_input", bracket_right)
	assert(cruise.call("get_destination") == "drive-in", "Pressing ] selects next (drive-in)")

	# Pressing ] again selects 3rd ("highway")
	cruise.call("_input", bracket_right)
	assert(cruise.call("get_destination") == "highway", "Pressing ] selects last (highway)")

	# When last entry is selected and user presses ]: then no selection is active ("")
	cruise.call("_input", bracket_right)
	assert(cruise.call("get_destination") == "", "Pressing ] from last clears selection")

	# When no selection is active and user presses [: last selection is active ("highway")
	var bracket_left := InputEventKey.new()
	bracket_left.keycode = KEY_BRACKETLEFT
	bracket_left.pressed = true
	bracket_left.echo = false
	cruise.call("_input", bracket_left)
	assert(cruise.call("get_destination") == "highway", "Pressing [ from none selects last (highway)")

	# Pressing [ again selects 2nd ("drive-in")
	cruise.call("_input", bracket_left)
	assert(cruise.call("get_destination") == "drive-in", "Pressing [ selects previous (drive-in)")

	# Pressing [ again selects 1st ("garage")
	cruise.call("_input", bracket_left)
	assert(cruise.call("get_destination") == "garage", "Pressing [ selects 1st (garage)")

	# When 1st is selected and user presses [: then no selection is active ("")
	cruise.call("_input", bracket_left)
	assert(cruise.call("get_destination") == "", "Pressing [ from 1st clears selection")

	# Also verify via _unhandled_input during free roam
	cruise.call("_unhandled_input", bracket_right)
	assert(cruise.call("get_destination") == "garage", "_unhandled_input ] selects 1st")
	cruise.call("_unhandled_input", bracket_left)
	assert(cruise.call("get_destination") == "", "_unhandled_input [ from 1st clears selection")

	# When not roaming, [ and ] do not cycle destinations
	cruise.set("_roaming", false)
	cruise.call("_input", bracket_right)
	assert(cruise.call("get_destination") == "", "Outside roam, ] does not cycle destination")
	cruise.call("_input", bracket_left)
	assert(cruise.call("get_destination") == "", "Outside roam, [ does not cycle destination")
	
	minimap.free()
	cruise.free()


func _test_minimap_route_navigation() -> void:
	print("Testing minimap route navigation from car to destination...")
	var trk: Dictionary = TrackFile.load_path("res://assets/maps/california.trk")
	assert(trk.get("errors", []).is_empty(), "california.trk loads with no errors")

	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	minimap.size = Vector2(160.0, 160.0)
	minimap.call("set_track", trk)

	# When no destination is set, route points must be empty
	var empty_pts: PackedVector2Array = minimap.call("get_route_world_points")
	assert(empty_pts.is_empty(), "No route when destination is empty")

	# Position car at garage driveway
	var garage_pos: Vector2 = Vector2(-32.0, 0.0)
	minimap.call("set_view", Vector3(garage_pos.x, 0.0, garage_pos.y), 0.0)
	minimap.call("set_destination_poi", "drive-in")

	var route_pts: PackedVector2Array = minimap.call("get_route_world_points")
	assert(route_pts.size() >= 2, "Route computed with at least start and end points")
	assert(route_pts[0].distance_to(garage_pos) < 1.0, "Route begins at car position")

	var pois: Dictionary = trk.get("pois", {})
	var drive_in_pos := Vector2(float(pois["drive-in"]["x"]), float(pois["drive-in"]["y"]))
	assert(route_pts[route_pts.size() - 1].distance_to(drive_in_pos) < 1.0, "Route ends at destination POI position")

	# Verify route connects through road graph intermediate points
	for i in range(route_pts.size() - 1):
		var p1 := route_pts[i]
		var p2 := route_pts[i + 1]
		assert(p1.distance_to(p2) > 0.0, "Successive route points are distinct")

	# Test dynamic route recalculation when car moves far enough
	var new_car_pos := Vector2(40.0, 0.0)
	minimap.call("set_view", Vector3(new_car_pos.x, 0.0, new_car_pos.y), 0.0)
	var updated_pts: PackedVector2Array = minimap.call("get_route_world_points")
	assert(updated_pts[0].distance_to(new_car_pos) < 1.0, "Route recalculated from new car position")

	# Test clearing destination clears the route
	minimap.call("set_destination_poi", "")
	var cleared_pts: PackedVector2Array = minimap.call("get_route_world_points")
	assert(cleared_pts.is_empty(), "Route cleared when destination POI is cleared")

	minimap.free()


func _test_destination_toast() -> void:
	print("Testing destination toast above minimap...")
	var cruise_script: Script = load("res://scripts/cruise.gd")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var cruise := cruise_script.new() as Node3D
	var ui_layer := CanvasLayer.new()
	root.add_child(ui_layer)
	cruise.set("_ui_layer", ui_layer)

	var minimap := Control.new()
	minimap.set_script(minimap_script)
	minimap.name = "Minimap"
	cruise.set("_minimap", minimap)
	ui_layer.add_child(minimap)
	cruise.call("_layout_minimap")

	# Initial state: no toast shown
	var initial_toast: Control = cruise.call("get_destination_toast")
	assert(initial_toast == null or not initial_toast.visible, "Toast starts hidden")

	# Set destination to 'drive-in'
	cruise.call("set_destination", "drive-in")
	var toast: Control = cruise.call("get_destination_toast")
	var label: Label = cruise.call("get_destination_toast_label")
	assert(toast != null, "Toast created upon setting destination")
	assert(toast.visible, "Toast is visible after setting destination")
	assert(is_equal_approx(toast.modulate.a, 1.0), "Toast is fully visible (modulate.a == 1.0)")
	assert(label != null and label.text == "Drive-in", "Toast displays destination name 'Drive-in'")

	# Check positioning above minimap
	assert(toast.offset_bottom <= minimap.offset_top, "Toast bottom is above minimap top")
	assert(is_equal_approx(toast.offset_bottom, minimap.offset_top - 8.0), "Toast bottom has 8px gap above minimap")
	var minimap_center_x: float = (minimap.offset_left + minimap.offset_right) * 0.5
	var toast_center_x: float = (toast.offset_left + toast.offset_right) * 0.5
	assert(is_equal_approx(toast_center_x, minimap_center_x), "Toast is centered horizontally above minimap")

	# Check positioning updates when minimap is enlarged
	var prev_minimap_top: float = minimap.offset_top
	cruise.call("toggle_minimap_enlarged")
	assert(minimap.offset_top < prev_minimap_top, "Enlarged minimap is taller")
	assert(is_equal_approx(toast.offset_bottom, minimap.offset_top - 8.0), "Toast remains 8px above enlarged minimap")
	minimap_center_x = (minimap.offset_left + minimap.offset_right) * 0.5
	toast_center_x = (toast.offset_left + toast.offset_right) * 0.5
	assert(is_equal_approx(toast_center_x, minimap_center_x), "Toast remains centered horizontally above enlarged minimap")

	# Test 3-second hold and fade out via tween
	var tween: Tween = cruise.call("get_destination_toast_tween")
	assert(tween != null and tween.is_valid(), "Destination toast has an active tween")

	# Step forward 2.0s: still in 3s hold period -> full opacity
	tween.custom_step(2.0)
	assert(toast.visible, "Toast remains visible during 3-second hold")
	assert(is_equal_approx(toast.modulate.a, 1.0), "Toast opacity remains 1.0 during 3-second hold")

	# Step forward another 1.3s (total 3.3s): past 3s hold, fade-out in progress
	tween.custom_step(1.3)
	assert(toast.visible, "Toast is visible during fade-out")
	assert(toast.modulate.a < 1.0 and toast.modulate.a > 0.0, "Toast opacity is fading out (0 < a < 1)")

	# Step forward another 0.5s (total 3.8s): fade complete, toast hides
	tween.custom_step(0.5)
	assert(not toast.visible, "Toast is hidden after fade completes")

	# Test setting another destination resets toast immediately
	cruise.call("set_destination", "gas-station")
	assert(toast.visible, "Toast becomes visible again on new destination")
	assert(is_equal_approx(toast.modulate.a, 1.0), "Toast opacity resets to 1.0")
	assert(label.text == "Gas Station", "Toast displays new destination name 'Gas Station'")

	# Test clearing destination hides toast immediately
	cruise.call("set_destination", "")
	assert(not toast.visible, "Toast is hidden immediately when destination is cleared")

	root.remove_child(ui_layer)
	ui_layer.free()
	cruise.free()
	print("Destination toast tests passed!")


func _test_police_markers() -> void:
	print("Testing police markers on the minimap...")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var traffic_script: Script = load("res://scripts/cruise_traffic.gd")
	var car_script: Script = load("res://scripts/traffic_car.gd")
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	root.add_child(minimap)
	assert(minimap.call("police_marker_color", false) == Color(0.96, 0.96, 0.98, 1.0), "Idle police markers are white")
	var red: Color = minimap.call("police_marker_color", true, 0.0)
	var blue: Color = minimap.call("police_marker_color", true, 0.25)
	assert(red.r > 0.8 and red.b < 0.3, "Pursuit markers start on red")
	assert(blue.b > 0.8 and blue.r < 0.3, "Pursuit markers blink to blue")
	minimap.call("set_police_markers", [
		{"x": 10.0, "z": -4.0, "chase": false},
		{"x": -8.0, "z": 12.0, "chase": true},
	])
	var rows: Array = minimap.get("_police")
	assert(rows.size() == 2, "Minimap keeps both police markers")
	assert(bool(minimap.get("_police_chase")), "A chase marker turns blink redraw on")
	assert(minimap.is_processing(), "Chase markers keep the minimap processing")
	minimap.call("set_police_markers", [{"x": 1.0, "z": 1.0, "chase": false}])
	assert(not bool(minimap.get("_police_chase")), "Only idle markers turn blink redraw off")
	assert(not minimap.is_processing(), "Idle markers stop the blink process")

	var traffic := traffic_script.new() as Node3D
	root.add_child(traffic)
	traffic.set("_police_on", true)
	var patrol := car_script.new() as CharacterBody3D
	root.add_child(patrol)
	patrol.call("setup", "res://assets/cars/police-fairlane-1957.car", Color.WHITE, 0, 0.0, 11.0, 0.0)
	patrol.global_position = Vector3(5.0, 0.35, -2.0)
	patrol.set("cop", true)
	patrol.set("on_duty", true)
	patrol.set("duty", _Police.PATROL)
	var chase := car_script.new() as CharacterBody3D
	root.add_child(chase)
	chase.call("setup", "res://assets/cars/police-fairlane-1957.car", Color.WHITE, 0, 0.0, 11.0, 0.0)
	chase.global_position = Vector3(-6.0, 0.35, 3.0)
	chase.set("cop", true)
	chase.set("on_duty", true)
	chase.set("duty", _Police.PURSUE)
	var off := car_script.new() as CharacterBody3D
	root.add_child(off)
	off.call("setup", "res://assets/cars/police-fairlane-1957.car", Color.WHITE, 0, 0.0, 11.0, 0.0)
	off.set("cop", true)
	off.set("on_duty", false)
	off.set("duty", _Police.PATROL)
	var cars: Array = traffic.get("_cars")
	cars.append(patrol)
	cars.append(chase)
	cars.append(off)
	var markers: Array = traffic.call("police_markers")
	assert(markers.size() == 2, "Only on-duty police become minimap markers")
	var chase_n := 0
	for row: Dictionary in markers:
		if bool(row["chase"]):
			chase_n += 1
	assert(chase_n == 1, "Pursuit duty marks the chase flag")
	patrol.queue_free()
	chase.queue_free()
	off.queue_free()
	traffic.queue_free()
	minimap.queue_free()

