extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	print("--- Running Navigation Settings Toggles Tests ---")
	var state := root.get_node("GameState")
	_test_gamestate_persistence(state)
	_test_settings_ui(state)
	_test_minimap_draw_route_toggle(state)
	_test_auto_indicators_toggle(state)
	_test_destination_arrow_toggle(state)
	_test_minimap_police_toggle(state)
	print("--- All Navigation Settings Toggles Tests Passed! ---")
	quit(0)


func _test_gamestate_persistence(state: Node) -> void:
	print("Testing GameState navigation properties and persistence...")
	state.call("set_nav_draw_route", false)
	state.call("set_nav_auto_indicators", false)
	state.call("set_nav_destination_arrow", false)
	state.call("set_minimap_police", false)

	assert(not bool(state.get("nav_draw_route")), "nav_draw_route set to false")
	assert(not bool(state.get("nav_auto_indicators")), "nav_auto_indicators set to false")
	assert(not bool(state.get("nav_destination_arrow")), "nav_destination_arrow set to false")
	assert(not bool(state.get("minimap_police")), "minimap_police set to false")

	# Re-read via load_settings
	state.call("load_settings")
	assert(not bool(state.get("nav_draw_route")), "nav_draw_route persisted as false")
	assert(not bool(state.get("nav_auto_indicators")), "nav_auto_indicators persisted as false")
	assert(not bool(state.get("nav_destination_arrow")), "nav_destination_arrow persisted as false")
	assert(not bool(state.get("minimap_police")), "minimap_police persisted as false")

	# Restore to true
	state.call("set_nav_draw_route", true)
	state.call("set_nav_auto_indicators", true)
	state.call("set_nav_destination_arrow", true)
	state.call("set_minimap_police", true)

	assert(bool(state.get("nav_draw_route")), "nav_draw_route reset to true")
	assert(bool(state.get("nav_auto_indicators")), "nav_auto_indicators reset to true")
	assert(bool(state.get("nav_destination_arrow")), "nav_destination_arrow reset to true")
	assert(bool(state.get("minimap_police")), "minimap_police reset to true")

	state.call("load_settings")
	assert(bool(state.get("nav_draw_route")), "nav_draw_route persisted as true")
	assert(bool(state.get("nav_auto_indicators")), "nav_auto_indicators persisted as true")
	assert(bool(state.get("nav_destination_arrow")), "nav_destination_arrow persisted as true")
	assert(bool(state.get("minimap_police")), "minimap_police persisted as true")


func _test_settings_ui(state: Node) -> void:
	print("Testing Settings menu UI checkboxes and signal bindings...")
	var settings_scene: PackedScene = load("res://scenes/settings.tscn")
	var settings_ui: Control = settings_scene.instantiate() as Control
	root.add_child(settings_ui)

	var draw_check := settings_ui.get_node("%NavDrawRouteCheck") as CheckBox
	var ind_check := settings_ui.get_node("%NavAutoIndicatorsCheck") as CheckBox
	var arrow_check := settings_ui.get_node("%NavDestinationArrowCheck") as CheckBox
	var police_check := settings_ui.get_node("%MinimapPoliceCheck") as CheckBox

	assert(draw_check != null, "NavDrawRouteCheck node exists in settings scene")
	assert(ind_check != null, "NavAutoIndicatorsCheck node exists in settings scene")
	assert(arrow_check != null, "NavDestinationArrowCheck node exists in settings scene")
	assert(police_check != null, "MinimapPoliceCheck node exists in settings scene")

	assert(draw_check.button_pressed == bool(state.get("nav_draw_route")), "Initial UI matches GameState.nav_draw_route")
	assert(ind_check.button_pressed == bool(state.get("nav_auto_indicators")), "Initial UI matches GameState.nav_auto_indicators")
	assert(arrow_check.button_pressed == bool(state.get("nav_destination_arrow")), "Initial UI matches GameState.nav_destination_arrow")
	assert(police_check.button_pressed == bool(state.get("minimap_police")), "Initial UI matches GameState.minimap_police")

	# Emulate user clicking checkboxes
	draw_check.button_pressed = false
	draw_check.toggled.emit(false)
	assert(not bool(state.get("nav_draw_route")), "Toggling draw_check sets GameState.nav_draw_route false")

	ind_check.button_pressed = false
	ind_check.toggled.emit(false)
	assert(not bool(state.get("nav_auto_indicators")), "Toggling ind_check sets GameState.nav_auto_indicators false")

	arrow_check.button_pressed = false
	arrow_check.toggled.emit(false)
	assert(not bool(state.get("nav_destination_arrow")), "Toggling arrow_check sets GameState.nav_destination_arrow false")

	police_check.button_pressed = false
	police_check.toggled.emit(false)
	assert(not bool(state.get("minimap_police")), "Toggling police_check sets GameState.minimap_police false")

	# Re-enable
	draw_check.button_pressed = true
	draw_check.toggled.emit(true)
	assert(bool(state.get("nav_draw_route")), "Toggling draw_check sets GameState.nav_draw_route true")

	ind_check.button_pressed = true
	ind_check.toggled.emit(true)
	assert(bool(state.get("nav_auto_indicators")), "Toggling ind_check sets GameState.nav_auto_indicators true")

	arrow_check.button_pressed = true
	arrow_check.toggled.emit(true)
	assert(bool(state.get("nav_destination_arrow")), "Toggling arrow_check sets GameState.nav_destination_arrow true")

	police_check.button_pressed = true
	police_check.toggled.emit(true)
	assert(bool(state.get("minimap_police")), "Toggling police_check sets GameState.minimap_police true")

	settings_ui.free()


func _test_minimap_draw_route_toggle(state: Node) -> void:
	print("Testing minimap route drawing toggle effect...")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var minimap: Control = Control.new()
	minimap.set_script(minimap_script)
	minimap.size = Vector2(200.0, 200.0)
	var trk: Dictionary = TrackFile.load_path("res://assets/maps/california.trk")
	minimap.call("set_track", trk)
	minimap.call("set_destination_poi", "drive-in")

	var route: PackedVector2Array = minimap.call("get_route_world_points")
	assert(route.size() >= 2, "Route points are computed regardless of draw toggle")

	# When nav_draw_route is false, _draw_route exits early without calling draw commands
	state.set("nav_draw_route", false)
	minimap.call("_draw_route")

	state.set("nav_draw_route", true)
	minimap.free()


func _test_auto_indicators_toggle(state: Node) -> void:
	print("Testing cruise automatic turn indicators toggle...")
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
	# Position within 25m of junction (40, 0)
	car_root.position = Vector3(20.0, 0.0, 0.0)
	car_root.rotation.y = PI * 0.5
	cruise.set("_roam_car", car_root)
	cruise.call("set_destination", "drive-in")

	# Enabled: indicator should turn on
	state.set("nav_auto_indicators", true)
	cruise.call("_update_turn_indicators")
	var active_when_enabled := bool(left_ind.call("is_indicator_active")) or bool(right_ind.call("is_indicator_active"))
	assert(active_when_enabled, "Indicator is active when nav_auto_indicators is true")

	# Disabled: indicator should immediately turn off
	state.set("nav_auto_indicators", false)
	cruise.call("_update_turn_indicators")
	var active_when_disabled := bool(left_ind.call("is_indicator_active")) or bool(right_ind.call("is_indicator_active"))
	assert(not active_when_disabled, "Indicator is disabled when nav_auto_indicators is false")

	state.set("nav_auto_indicators", true)
	housing.free()
	minimap.free()
	car_root.free()
	dummy_car.free()
	cruise.free()


func _test_destination_arrow_toggle(state: Node) -> void:
	print("Testing destination arrow toggle...")
	var arrow_script: Script = load("res://scripts/direction_arrow.gd")
	var arrow: Control = arrow_script.new()
	root.add_child(arrow)

	# With toggle on
	state.set("nav_destination_arrow", true)
	arrow.set_destination("drive-in")
	assert(arrow.visible, "Arrow visible when nav_destination_arrow is true and destination set")

	# With toggle off
	state.set("nav_destination_arrow", false)
	arrow.refresh_visibility()
	assert(not arrow.visible, "Arrow hidden when nav_destination_arrow is false")

	# set_destination with toggle off keeps it hidden
	arrow.set_destination("gas-station")
	assert(not arrow.visible, "Arrow remains hidden when set_destination called with toggle false")

	# Turn toggle back on
	state.set("nav_destination_arrow", true)
	arrow.refresh_visibility()
	assert(arrow.visible, "Arrow restored to visible when nav_destination_arrow set back to true")

	arrow.free()


func _test_minimap_police_toggle(state: Node) -> void:
	print("Testing minimap police visibility toggle...")
	var minimap_script: Script = load("res://scripts/cruise_minimap.gd")
	var minimap := Control.new()
	minimap.set_script(minimap_script)
	root.add_child(minimap)
	state.set("minimap_police", true)
	minimap.call("set_police_markers", [{"x": 4.0, "z": -2.0, "chase": true}])
	assert(minimap.is_processing(), "Chase police keep blink process on when visible")
	state.set("minimap_police", false)
	minimap.call("set_police_markers", [{"x": 4.0, "z": -2.0, "chase": true}])
	assert(not minimap.is_processing(), "Hidden police stop the blink process")
	minimap.call("_draw_police")
	state.set("minimap_police", true)
	minimap.queue_free()
