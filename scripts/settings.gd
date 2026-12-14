extends Control

const _MenuNav := preload("res://scripts/menu_nav.gd")
const _ControlsSetup := preload("res://scripts/controls_setup.gd")
const _GraphicsSetup := preload("res://scripts/graphics_setup.gd")

var _nav := _MenuNav.new()


func _ready() -> void:
	%MasterSlider.value = db_to_linear(AudioServer.get_bus_volume_db(0))
	%MusicCheck.set_pressed_no_signal(GameState.music_enabled)
	%MusicSlider.value = GameState.music_volume
	%ArcadeCheck.set_pressed_no_signal(GameState.arcade_drive)
	%AutoClutchCheck.set_pressed_no_signal(GameState.auto_clutch)
	_show_retro_switch()
	%ImperialCheck.set_pressed_no_signal(GameState.imperial_units)
	%SkipCruiseCheck.set_pressed_no_signal(GameState.skip_cruise)
	if has_node("%NavDrawRouteCheck"):
		%NavDrawRouteCheck.set_pressed_no_signal(GameState.nav_draw_route)
	if has_node("%NavAutoIndicatorsCheck"):
		%NavAutoIndicatorsCheck.set_pressed_no_signal(GameState.nav_auto_indicators)
	if has_node("%NavDestinationArrowCheck"):
		%NavDestinationArrowCheck.set_pressed_no_signal(GameState.nav_destination_arrow)
	if has_node("%MinimapPoliceCheck"):
		%MinimapPoliceCheck.set_pressed_no_signal(GameState.minimap_police)
	GameState.update_music()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var nav_items: Array[Control] = [
		%GraphicsBtn,
		%RetroSwitch,
		%MasterSlider,
		%MusicCheck,
		%MusicSlider,
		%ArcadeCheck,
		%AutoClutchCheck,
		%ImperialCheck,
		%SkipCruiseCheck,
	]
	if has_node("%NavDrawRouteCheck"):
		nav_items.append(%NavDrawRouteCheck)
	if has_node("%NavAutoIndicatorsCheck"):
		nav_items.append(%NavAutoIndicatorsCheck)
	if has_node("%NavDestinationArrowCheck"):
		nav_items.append(%NavDestinationArrowCheck)
	if has_node("%MinimapPoliceCheck"):
		nav_items.append(%MinimapPoliceCheck)
	nav_items.append(%ControlsBtn)
	nav_items.append($Margin/VBox/BackButton)
	_nav.setup(nav_items)


func _unhandled_input(event: InputEvent) -> void:
	if _nav.handle_event(self, event):
		accept_event()


func _on_back_pressed() -> void:
	GameState.save_settings()
	get_tree().change_scene_to_file(GameState.SCENE_MAIN_MENU)


func _on_graphics_pressed() -> void:
	var page := _GraphicsSetup.new()
	page.tree_exited.connect(_show_retro_switch)
	page.open(self, $Margin, %GraphicsBtn)


func _on_retro_switch_pressed() -> void:
	GameState.cycle_retro()
	_show_retro_switch()


func _show_retro_switch() -> void:
	%RetroSwitch.text = GameState.retro_switch_text()


func _on_master_volume_changed(value: float) -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(value))


func _on_music_toggled(pressed: bool) -> void:
	GameState.set_music_enabled(pressed)


func _on_music_volume_changed(value: float) -> void:
	GameState.set_music_volume(value)


func _on_arcade_toggled(pressed: bool) -> void:
	GameState.set_arcade_drive(pressed)


func _on_auto_clutch_toggled(pressed: bool) -> void:
	GameState.set_auto_clutch(pressed)


func _on_imperial_toggled(pressed: bool) -> void:
	GameState.set_imperial_units(pressed)


func _on_skip_cruise_toggled(pressed: bool) -> void:
	GameState.set_skip_cruise(pressed)


func _on_nav_draw_route_toggled(pressed: bool) -> void:
	GameState.set_nav_draw_route(pressed)


func _on_nav_auto_indicators_toggled(pressed: bool) -> void:
	GameState.set_nav_auto_indicators(pressed)


func _on_nav_destination_arrow_toggled(pressed: bool) -> void:
	GameState.set_nav_destination_arrow(pressed)


func _on_minimap_police_toggled(pressed: bool) -> void:
	GameState.set_minimap_police(pressed)


func _on_controls_pressed() -> void:
	_ControlsSetup.new().open(self, $Margin, %ControlsBtn)
