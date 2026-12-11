extends Node3D

const _ShopSounds := preload("res://scripts/shop_sounds.gd")
const _MenuNav := preload("res://scripts/menu_nav.gd")
const _Controller := preload("res://scripts/controller.gd")
const _ControlsSetup := preload("res://scripts/controls_setup.gd")
const _GraphicsSetup := preload("res://scripts/graphics_setup.gd")
const _DrivingHud := preload("res://scripts/driving_hud.gd")
const _CarBump := preload("res://scripts/car_bump.gd")
const _SpeechBubble := preload("res://scenes/speech_bubble.tscn")
const _MulhollandTraffic := preload("res://scripts/mulholland_traffic.gd")
const _RoadPolice := preload("res://scripts/road_race_police.gd")
const _GearShiftPopup := preload("res://scripts/gear_shift_popup.gd")
const _Console := preload("res://scripts/console.gd")
const _Skies := preload("res://scripts/skies.gd")

const RESULT_SPACE_GUARD_MS := 1000
const QUARTER_MILE_M := 402.336
## After a blowout the car pulls towards the flat until it crashes. If it has not crashed this
## long after, or has come to a stop, the race ends as a blowout.
const FLAT_TIRE_RACE_END_S := 6.0
const FLAT_TIRE_STOPPED_MPS := 1.5
const FLAT_TIRE_STOP_GRACE_S := 1.0

const COUNTDOWN_RED_S := 1.2
const COUNTDOWN_RED_ORANGE_S := 1.0
const COUNTDOWN_GREEN_VISIBLE_S := 0.55
## Street Rod 2's cruise races have no lights: "Get ready !", then "Go !" 110 to 212 ticks of its
## 72.8 Hz timer later.
const STREET_START_MIN_S := 110.0 / 72.8
const STREET_START_MAX_S := 212.0 / 72.8
## Across the middle of the road, each in its own lane. The driver's right is -X.
const STREET_LANE_X := 2.0
const NIGHT_AMBIENT := Color(0.78, 0.8, 0.9, 1)
const NIGHT_AMBIENT_ENERGY := 0.85
const NIGHT_LIGHT_SCALE := 0.45
## What one of Mulholland's flat rocks costs a car, in m/s. Street Rod 2 takes off about 10 mph.
const ROAD_ROCK_LOSS_MPS := 3.5

## 0 = red only, 1 = red + orange, 2 = green (race running), 3 = lights hidden
var _countdown_phase: int = 0
var _phase_time: float = 0.0
var _race_started: bool = false

@onready var _player: CharacterBody3D = $PlayerCar
@onready var _opponent: CharacterBody3D = $OpponentCar
@onready var _hud_speed: Label = $RaceUI/Panel/Margin/VBox/SpeedLabel
@onready var _hud_gear: Label = $RaceUI/Panel/Margin/VBox/GearLabel
@onready var _hud_hint: Label = $RaceUI/Panel/Margin/VBox/HintLabel
@onready var _hud_dist: Label = $RaceUI/Panel/Margin/VBox/DistLabel
@onready var _hud_time: Label = $RaceUI/Panel/Margin/VBox/TimeLabel
@onready var _hud_opp: Label = $RaceUI/Panel/Margin/VBox/OppLabel
@onready var _hud_damage: Label = $RaceUI/Panel/Margin/VBox/DamageLabel
@onready var _rpm_meter: Control = $RaceUI/RpmMeter
@onready var _mobile: Control = $RaceUI/MobileControls
@onready var _result: Control = $RaceUI/ResultPanel
@onready var _traffic: Control = $RaceUI/TrafficLights
@onready var _light_red: ColorRect = $RaceUI/TrafficLights/Center/HBox/LightRed
@onready var _light_orange: ColorRect = $RaceUI/TrafficLights/Center/HBox/LightOrange
@onready var _light_green: ColorRect = $RaceUI/TrafficLights/Center/HBox/LightGreen
@onready var _track: Node3D = $RaceTrack
@onready var _ground: StaticBody3D = $Ground
@onready var _finish: Area3D = $FinishLine

@onready var _pause_menu: Control = $RaceUI/PauseMenu
@onready var _pause_main: Control = $RaceUI/PauseMenu/Panel
@onready var _pause_settings: Control = $RaceUI/PauseMenu/SettingsPanel
@onready var _pause_confirm: Control = $RaceUI/PauseMenu/ConfirmPanel
@onready var _pause_master: HSlider = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/MasterSlider
@onready var _pause_music_volume: HSlider = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/MusicSlider
@onready var _pause_music: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/MusicCheck
@onready var _pause_arcade: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/ArcadeCheck
@onready var _pause_auto_clutch: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/AutoClutchCheck
@onready var _pause_retro: Button = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/RetroSwitch
@onready var _pause_imperial: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/ImperialCheck
@onready var _pause_skip_cruise: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/SkipCruiseCheck
@onready var _pause_nav_draw_route: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/NavDrawRouteCheck if has_node("$RaceUI/PauseMenu/SettingsPanel/Margin/VBox/NavDrawRouteCheck") else null
@onready var _pause_nav_auto_indicators: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/NavAutoIndicatorsCheck if has_node("$RaceUI/PauseMenu/SettingsPanel/Margin/VBox/NavAutoIndicatorsCheck") else null
@onready var _pause_nav_destination_arrow: CheckBox = $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/NavDestinationArrowCheck if has_node("$RaceUI/PauseMenu/SettingsPanel/Margin/VBox/NavDestinationArrowCheck") else null

var _race_over: bool = false
var _result_shown_ms: int = 0
var _car_bump: _CarBump = _CarBump.new()
var _fuel_used: bool = false
var _opponent_finished: bool = false
var _is_road: bool = false
## A drive from the track maker: no rival, nothing riding on it, and nothing done to the car is
## kept. Every ending goes back to the track maker.
var _test_drive: bool = false
## On a loop: the laps to drive, how far round the player has gone in all (backing up takes it
## off again), the last place along the lap it was read, and each finished lap's time.
var _laps: int = 1
var _lap_length: float = 0.0
var _progress: float = 0.0
var _last_lap_s: float = 0.0
var _lap_started_at: float = 0.0
var _lap_times: PackedFloat32Array = PackedFloat32Array()
var _street_start: bool = false
var _street_wait_s: float = 0.0
var _start_word: Label
var _elapsed: float = 0.0
## How far from the finish the player's tires blow out, or below zero if they will last.
var _tire_blowout_m: float = -1.0
## Seconds since a tire blew, or below zero while all four are up.
var _flat_tire_s: float = -1.0
var _nav := _MenuNav.new()
var _result_bubble: Control
## Scene the result bubble leads to when clicked. Empty until the race ends.
var _result_scene: String = ""
var _book_offer_root: Control
var _book_offer_panel: PanelContainer
var _book_offer_title: Label
var _book_offer_body: Label
var _book_offer_accept: Button
var _book_offer_decline: Button
var _offered_book: Dictionary = {}
var _offered_stake: int = 0
var _offered_prefix: String = ""
var _traffic_mgr: Node3D = null
var _gear_popup: Control = null
## The ~ prompt, while it is up. The race is paused under it.
var _console: Control = null
var _console_layer: CanvasLayer = null

## Dim “off” lamp colors (same hue, low value).
const _DIM_RED := Color(0.12, 0.05, 0.05, 1)
const _DIM_ORANGE := Color(0.12, 0.08, 0.03, 1)
const _DIM_GREEN := Color(0.04, 0.1, 0.05, 1)
const _ON_RED := Color(1.0, 0.12, 0.12, 1)
const _ON_ORANGE := Color(1.0, 0.58, 0.08, 1)
const _ON_GREEN := Color(0.2, 0.95, 0.28, 1)


func _enter_tree() -> void:
	# Before the cars' own _ready, which reads where they stand.
	if GameState.race_from_sr2():
		$PlayerCar.position.x = -STREET_LANE_X
		$OpponentCar.position.x = STREET_LANE_X


func _ready() -> void:
	# After both cars have moved, so a bump sees this frame's positions.
	process_priority = 1
	process_mode = Node.PROCESS_MODE_ALWAYS
	_player.process_mode = Node.PROCESS_MODE_PAUSABLE
	_opponent.process_mode = Node.PROCESS_MODE_PAUSABLE
	$RaceUI.process_mode = Node.PROCESS_MODE_PAUSABLE
	_pause_menu.process_mode = Node.PROCESS_MODE_WHEN_PAUSED
	GameState.current_scene_path = GameState.SCENE_RACE
	GameState.update_music()
	_is_road = GameState.race_on_track()
	_test_drive = GameState.is_test_drive()
	_street_start = GameState.race_from_sr2()
	_tire_blowout_m = -1.0 if _test_drive else GameState.tire_blowout_distance_m(GameState.race_length_m())
	if _test_drive:
		_bench_rival()
		($RaceUI/PauseMenu/Panel/Margin/VBox/ExitBtn as Button).text = "Back to track maker"
	if not (_is_road and GameState.race_from_sr2()):
		_set_day()
	_setup_race_layout()
	_result.visible = false
	_build_result_bubble()
	_build_book_offer()
	_reset_pause_pages()
	_pause_menu.visible = false
	var opp := GameState.selected_opponent()
	var rival := str(opp.get("name", "Rival"))
	var car_name := str(opp.get("car_name", ""))
	if _test_drive:
		_hud_opp.text = "Test drive"
	elif car_name.is_empty():
		_hud_opp.text = "Opponent: %s" % rival
	else:
		_hud_opp.text = "Opponent: %s (%s)" % [rival, car_name]
	refresh_control_hint()
	refresh_hud()
	_gear_popup = _GearShiftPopup.attach($RaceUI, _player)
	_traffic.visible = true
	if _street_start:
		_build_start_word()
	_refresh_traffic_lights()

	# Apply the player's selected paint color to the shared car visuals.
	var player_pivot := _player.get_node_or_null("CarPivot")
	if player_pivot != null and player_pivot.has_method(&"set_car_body_color"):
		player_pivot.set_car_body_color(GameState.car_color)
	# Defer so the car's mesh scripts have built their meshes first.
	call_deferred(&"_align_race_cars_to_ground")


## Takes the rival out of a test drive: out of sight, far below the course, and still, so it
## never bumps, finishes, or wrecks.
func _bench_rival() -> void:
	_opponent.visible = false
	_opponent.collision_layer = 0
	_opponent.collision_mask = 0
	_opponent.global_position = Vector3(0.0, -1000.0, 0.0)
	_opponent.process_mode = Node.PROCESS_MODE_DISABLED


func is_race_started() -> bool:
	return _race_started


func get_race_track() -> Node:
	if _is_road and _track != null and _track.has_method(&"is_road_course") and _track.is_road_course():
		return _track
	return null


func _setup_race_layout() -> void:
	if not _is_road:
		return
	_ground.visible = false
	_ground.collision_layer = 0
	_ground.collision_mask = 0
	if GameState.race_from_sr2():
		if _Skies.has_file(_track_sky()) and _track_sky() != _Skies.DAY:
			_set_day()
		else:
			_set_night()
	if _track.has_method(&"finish_basis"):
		_finish.global_transform = _track.finish_basis()
	if _track.has_method(&"is_loop") and _track.is_loop():
		_laps = _track.get_laps()
		_lap_length = _track.get_length()
	var col := _finish.get_node_or_null("CollisionShape3D") as CollisionShape3D
	if col != null:
		var box := BoxShape3D.new()
		box.size = Vector3(42, 8, 5)
		col.shape = box
	if GameState.selected_race_type == GameState.RACE_MULHOLLAND or GameState.selected_race_type == GameState.RACE_ROAD:
		var floor_mi: MeshInstance3D = $Ground/MeshInstance3D
		if GameState.selected_race_type == GameState.RACE_MULHOLLAND:
			var files: Array[String] = []
			for car: Dictionary in GameState.USED_CARS:
				var path := str(car.get("car_file", ""))
				if not path.is_empty():
					files.append(path)
			if files.is_empty():
				files.append("res://assets/cars/chevy-styleline-1950.car")
			var traf := _MulhollandTraffic.new()
			traf.name = "MulhollandTraffic"
			add_child(traf)
			traf.setup(_track, _player, _opponent, floor_mi, files)
			_traffic_mgr = traf
		else:
			var cops := _RoadPolice.new()
			cops.name = "RoadPolice"
			add_child(cops)
			if cops.setup(_track, _player, floor_mi):
				_traffic_mgr = cops
			else:
				cops.queue_free()


## Every race runs under a photographed sky, the track's own (set in the track maker) or the day
## sky, except Street Rod 2's cruise races on a track that sets none, which get `_set_night()`.
func _set_day() -> void:
	var world_env: WorldEnvironment = $WorldEnvironment
	var env: Environment = world_env.environment.duplicate()
	var sun: DirectionalLight3D = $DirectionalLight3D
	var sky := _track_sky()
	_Skies.light(env, sky, sun)
	_Skies.use(env, sky, sun.global_basis)
	world_env.environment = env


## The sky the race's track asks for, or the day sky.
func _track_sky() -> String:
	if _is_road and _track != null and _track.has_method(&"get_sky"):
		return str(_track.get_sky())
	return _Skies.DAY


## Street Rod 2 runs its cruise races under a black sky, with everything on the ground bright and flat.
func _set_night() -> void:
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.004, 0.005, 0.015)
	sky_mat.sky_horizon_color = Color(0.03, 0.035, 0.07)
	sky_mat.ground_bottom_color = Color(0.01, 0.01, 0.02)
	sky_mat.ground_horizon_color = Color(0.03, 0.035, 0.07)
	sky_mat.sun_angle_max = 0.0
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var world_env: WorldEnvironment = $WorldEnvironment
	var env: Environment = world_env.environment.duplicate()
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = NIGHT_AMBIENT
	env.ambient_light_energy = NIGHT_AMBIENT_ENERGY
	world_env.environment = env
	var moon: DirectionalLight3D = $DirectionalLight3D
	moon.light_energy *= NIGHT_LIGHT_SCALE


func _align_race_cars_to_ground() -> void:
	# Wheels sit on height 0. A road course then lifts the whole car by the track's z.
	var floor_mi: MeshInstance3D = $Ground/MeshInstance3D
	for car: CharacterBody3D in [_player, _opponent]:
		if _test_drive and car == _opponent:
			continue
		var pivot: Node = car.get_node_or_null("CarPivot")
		if pivot != null and pivot.has_method(&"align_wheels_to_floor"):
			pivot.align_wheels_to_floor(floor_mi)


func _physics_process(delta: float) -> void:
	if get_tree().paused or _race_over or not _race_started:
		return
	# A test drive's rival is benched below the start, and the bump works across the ground
	# only, so on a loop the player would run into it at the line.
	if not _test_drive:
		var hit := _car_bump.resolve(_player, _opponent)
		var hurt_player: bool = _player.take_hit(hit.x)
		var hurt_rival: bool = _opponent.take_hit(hit.y)
		if hurt_player or hurt_rival:
			_play_crunch(maxf(hit.x, hit.y))
	if _traffic_mgr != null and _traffic_mgr.has_method(&"tick"):
		_traffic_mgr.tick(delta)
	if _traffic_mgr != null and _traffic_mgr.has_method(&"police_ticketed") and bool(_traffic_mgr.call(&"police_ticketed")):
		_show_ticket_loss()
		return
	_check_wrecks()


func _process(delta: float) -> void:
	if get_tree().paused or _race_over:
		return
	if _player.has_method(&"get_gear_label"):
		_hud_gear.text = "Gear: %s" % _player.get_gear_label()
	_update_rpm_meter()
	if _race_started and not _race_over and _player.has_method(&"is_engine_blown") and _player.is_engine_blown():
		_show_engine_blown()
		return
	if _race_started and _check_wrecks():
		return
	if _race_started:
		_scrape_road_rocks()
	if not _race_started:
		_advance_countdown(delta)
		return
	if _countdown_phase == 2:
		_phase_time += delta
		if _phase_time >= COUNTDOWN_GREEN_VISIBLE_S:
			_countdown_phase = 3
			_traffic.visible = false
			if _start_word != null:
				_start_word.visible = false

	_elapsed += delta
	_hud_time.text = "Time: %.2f s" % _elapsed
	_show_speed_and_distance()
	if _test_drive:
		_hud_damage.text = "Damage: %d%%" % roundi(_player.damage_amount() * 100.0)
	else:
		_hud_damage.text = "Damage: %d%% · Rival: %d%%" % [roundi(_player.damage_amount() * 100.0), roundi(_opponent.damage_amount() * 100.0)]
	if _tire_blowout_m >= 0.0 and not _player.invincible and _distance_to_finish() <= _tire_blowout_m:
		_blow_tire()
	if _flat_tire_s >= 0.0:
		_flat_tire_s += delta
		if _flat_tire_s >= FLAT_TIRE_RACE_END_S or (_flat_tire_s >= FLAT_TIRE_STOP_GRACE_S and absf(_player.get_forward_speed()) < FLAT_TIRE_STOPPED_MPS):
			_show_tire_blowout()
		# The line doesn't count on a flat: the race is already lost.
		return
	_maybe_finish_by_progress()


func _build_start_word() -> void:
	_street_wait_s = randf_range(STREET_START_MIN_S, STREET_START_MAX_S)
	_countdown_phase = 1
	_traffic.visible = false
	_start_word = Label.new()
	_start_word.add_theme_font_size_override(&"font_size", 56)
	_start_word.add_theme_color_override(&"font_outline_color", Color.BLACK)
	_start_word.add_theme_constant_override(&"outline_size", 10)
	_start_word.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_start_word.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_start_word.anchor_right = 1.0
	_start_word.anchor_top = 0.3
	_start_word.anchor_bottom = 0.45
	$RaceUI.add_child(_start_word)


func _start_race() -> void:
	_countdown_phase = 2
	_phase_time = 0.0
	_race_started = true
	if not _fuel_used and not _test_drive:
		_fuel_used = true
		GameState.consume_race_fuel()
	_refresh_traffic_lights()


func _advance_countdown(delta: float) -> void:
	_phase_time += delta
	if _street_start:
		if _phase_time >= _street_wait_s:
			_start_race()
		return
	if _countdown_phase == 0:
		if _phase_time >= COUNTDOWN_RED_S:
			_countdown_phase = 1
			_phase_time = 0.0
			_refresh_traffic_lights()
	elif _countdown_phase == 1:
		if _phase_time >= COUNTDOWN_RED_ORANGE_S:
			_start_race()


func _refresh_traffic_lights() -> void:
	if _start_word != null:
		_start_word.text = "Go!" if _race_started else "Get ready!"
	match _countdown_phase:
		0:
			_light_red.color = _ON_RED
			_light_orange.color = _DIM_ORANGE
			_light_green.color = _DIM_GREEN
		1:
			_light_red.color = _ON_RED
			_light_orange.color = _ON_ORANGE
			_light_green.color = _DIM_GREEN
		2, 3:
			_light_red.color = _DIM_RED
			_light_orange.color = _DIM_ORANGE
			_light_green.color = _ON_GREEN


func _on_finish_area_body_entered(body: Node3D) -> void:
	if _race_over or not _race_started or _on_loop():
		return
	if body == _player:
		if _flat_tire_s < 0.0:
			_finish_player()
	elif body == _opponent:
		_opponent_finished = true


func _distance_to_finish() -> float:
	if _on_loop():
		return maxf(0.0, _lap_length * float(_laps) - _progress)
	if _is_road and _track.has_method(&"remaining_distance"):
		return _track.remaining_distance(_player.global_position)
	return maxf(0.0, QUARTER_MILE_M - _player.global_position.z)


## Ends the race on distance covered, so a car past the line finishes even where it missed the
## finish area, as a car backing up and wandering wide can. Either way across the line counts.
func _maybe_finish_by_progress() -> void:
	if _race_over:
		return
	if not _is_road:
		if _opponent.global_position.z >= QUARTER_MILE_M:
			_opponent_finished = true
		if _player.global_position.z >= QUARTER_MILE_M:
			_finish_player()
		return
	if _track == null:
		return
	if _on_loop():
		_count_laps()
		if _distance_to_finish() <= 1.0:
			_finish_player()
		return
	var p_rem: float = _track.remaining_distance(_player.global_position)
	var o_rem := INF
	if _opponent.has_method(&"get_path_s"):
		o_rem = maxf(0.0, _track.get_length() - _opponent.get_path_s())
	if o_rem <= 1.0:
		_opponent_finished = true
	if p_rem <= 1.0:
		_finish_player()


func _on_loop() -> bool:
	return _is_road and _lap_length > 0.0


## Adds how far the player went round since the last frame. Across the line, the place along the
## lap jumps between its end and 0, which is a short step forward or back, not a lap.
func _count_laps() -> void:
	var s: float = _track.lap_s(_player.global_position)
	var step := s - _last_lap_s
	if step < -_lap_length * 0.5:
		step += _lap_length
	elif step > _lap_length * 0.5:
		step -= _lap_length
	_last_lap_s = s
	var laps_before := floori(_progress / _lap_length)
	_progress += step
	var laps_now := floori(_progress / _lap_length)
	if laps_now > laps_before and laps_now > _lap_times.size():
		_lap_times.append(_elapsed - _lap_started_at)
		_lap_started_at = _elapsed


## "Lap 2 of 3", or "" off a loop or on a one-lap loop.
func _lap_text() -> String:
	if not _on_loop() or _laps <= 1:
		return ""
	return "Lap %d of %d" % [clampi(floori(_progress / _lap_length) + 1, 1, _laps), _laps]


func _update_rpm_meter() -> void:
	if _rpm_meter == null or not _rpm_meter.has_method(&"set_reading"):
		return
	var in_cockpit: bool = _player != null and _player.has_method(&"is_cockpit_camera") and bool(_player.is_cockpit_camera())
	_rpm_meter.visible = GameState.hud_shows(_DrivingHud.RPM) and not in_cockpit
	if not _rpm_meter.visible:
		return
	if not _player.has_method(&"get_rpm"):
		return
	_rpm_meter.set_reading(
		_player.get_rpm(),
		_player.get_rpm_shift_start(),
		_player.get_rpm_redline(),
		_player.get_rpm_critical(),
		_player.is_engine_blown(),
		absf(_player.get_forward_speed()) * 3.6,
		_player.get_short_gear_label(),
		GameState.imperial_units
	)


func _finish_player() -> void:
	if _race_over:
		return
	_race_over = true
	if _test_drive:
		_park_cars()
		var text := "Finished in %.2f s." % _elapsed
		if _lap_times.size() > 1:
			var best := _lap_times[0]
			for lap: float in _lap_times:
				best = minf(best, lap)
			text = "%d laps in %.2f s.\nBest lap %.2f s." % [_lap_times.size(), _elapsed, best]
		_end_test_drive(text)
		return
	GameState.drift_engine_tune_after_race()
	GameState.wear_parts_after_race()
	GameState.wear_parts_from_crashes(_player.damage_amount())
	_show_result(not _opponent_finished)


## True when a car has been totaled and the race has ended for it.
func _check_wrecks() -> bool:
	if _race_over:
		return true
	if _player.is_wrecked():
		_show_wreck()
		return true
	if _is_road and _track.has_method(&"over_the_edge") and _track.over_the_edge(_player.global_position):
		_show_wreck()
		return true
	if _opponent.is_wrecked():
		_show_rival_wreck()
		return true
	return false


## Street Rod 2's flat rocks on the road: a car over one is jolted and loses some speed.
func _scrape_road_rocks() -> void:
	if not _is_road or not _track.has_method(&"take_road_rock"):
		return
	if _track.take_road_rock(_player.global_position) != Vector3.INF:
		_player.scrape_road(ROAD_ROCK_LOSS_MPS)
		_play_crunch(ROAD_ROCK_LOSS_MPS)


func _play_crunch(speed_change: float) -> void:
	var crunch := AudioStreamPlayer.new()
	crunch.stream = _ShopSounds.stream("thud")
	crunch.volume_db = lerpf(-12.0, 4.0, clampf(speed_change / 10.0, 0.0, 1.0))
	crunch.finished.connect(crunch.queue_free)
	add_child(crunch)
	crunch.play()


func _show_engine_blown() -> void:
	_race_over = true
	_halt_cars()
	if _test_drive:
		_end_test_drive("You blew the engine!\nNothing is kept on a test drive.")
		return
	_end_race_ui()
	GameState.wear_parts_from_crashes(_player.damage_amount())
	GameState.remove_engine()
	var payout := GameState.apply_race_stake(false)
	var text := "You blew the engine!"
	if GameState.apply_pink_slips(false) == GameState.PINK_LOST:
		text += "\n" + _took_your_car()
	text += _lost_bucks_line(payout)
	_show_bubble(text, GameState.scene_garage())


## A worn tire blows, on a random corner, as in Street Rod 2: the car pulls hard towards it until
## it crashes, and the race is lost either way.
func _blow_tire() -> void:
	_tire_blowout_m = -1.0
	_flat_tire_s = 0.0
	var bang := AudioStreamPlayer.new()
	bang.stream = _ShopSounds.stream("blowout")
	bang.finished.connect(bang.queue_free)
	add_child(bang)
	bang.play()
	_player.blow_tire(randi_range(0, 3))


## The car rode out the blowout without crashing.
func _show_tire_blowout() -> void:
	_race_over = true
	_halt_cars()
	_end_race_ui()
	GameState.wear_parts_from_crashes(_player.damage_amount())
	var payout := GameState.apply_race_stake(false)
	var text := "You blew a tire!\nThat set of tires is finished."
	if GameState.apply_pink_slips(false) == GameState.PINK_LOST:
		text += "\n" + _took_your_car()
	text += _lost_bucks_line(payout)
	_show_bubble(text, GameState.scene_garage())


## A cop wrote a ticket. The race is lost and the bet is paid, the same as losing at the line.
func _show_ticket_loss() -> void:
	if _race_over:
		return
	_race_over = true
	_result_shown_ms = Time.get_ticks_msec()
	_halt_cars()
	_end_race_ui()
	GameState.wear_parts_from_crashes(_player.damage_amount())
	var payout := GameState.apply_race_stake(false)
	var text := "You got a ticket!"
	var next := GameState.scene_drive_in()
	if GameState.apply_pink_slips(false) == GameState.PINK_LOST:
		text += "\n" + _took_your_car()
		next = GameState.scene_garage()
	elif payout >= 0:
		text += "\nYou lost the race!"
	_show_bubble(text + _lost_bucks_line(payout), next)


func _show_wreck() -> void:
	if _race_over:
		return
	_race_over = true
	_halt_cars()
	if _test_drive:
		_end_test_drive("You wrecked it.\nNothing is kept on a test drive.")
		return
	_end_race_ui()
	# A wrecked car can't be handed over, so pink slips are void.
	GameState.race_pink_slips = false
	var payout := GameState.apply_race_stake(false)
	GameState.wreck_active_car()
	_show_bubble("Lucky you weren't killed, 'cause the car is totaled." + _lost_bucks_line(payout), GameState.scene_garage())


## The rival's car is totaled, so the race is won. On pink slips the player keeps whatever
## parts were on the wreck; either way any money stake is still paid.
func _show_rival_wreck() -> void:
	_race_over = true
	_result_shown_ms = Time.get_ticks_msec()
	GameState.drift_engine_tune_after_race()
	GameState.wear_parts_after_race()
	GameState.wear_parts_from_crashes(_player.damage_amount())
	_player.begin_park(0.0)
	_end_race_ui()
	GameState.note_race_win()
	var prefix := "%s's car is totaled!" % str(GameState.selected_opponent().get("name", "The rival"))
	var salvaged := GameState.salvage_wrecked_opponent_car()
	if not salvaged and _try_offer_book_instead(prefix):
		return
	var payout := GameState.apply_race_stake(true)
	var text := prefix
	if salvaged:
		text += "\nYou salvaged the parts from the wreck."
	if payout > 0:
		text += "\nYou just won %d bucks!" % payout
	elif not salvaged:
		text += "\nYou just won the race!"
	_show_bubble(text, GameState.scene_drive_in())


func _show_result(player_won: bool) -> void:
	_result_shown_ms = Time.get_ticks_msec()
	_park_cars()
	_end_race_ui()
	if player_won:
		GameState.note_race_win()
		if not GameState.race_pink_slips and _try_offer_book_instead(""):
			return
	var payout := GameState.apply_race_stake(player_won)
	var pink := GameState.apply_pink_slips(player_won)
	if player_won:
		if pink == GameState.PINK_WON:
			_show_bubble("You just won a helluva car!", GameState.scene_garage())
		elif payout > 0:
			_show_bubble("You just won %d bucks!" % payout, GameState.scene_drive_in())
		else:
			_show_bubble("You just won the race!", GameState.scene_drive_in())
		return
	if pink == GameState.PINK_LOST:
		_show_bubble(_took_your_car() + _lost_bucks_line(payout), GameState.scene_garage())
	elif payout < 0:
		_show_bubble("You lost %d bucks!" % -payout, GameState.scene_drive_in())
	else:
		_show_bubble("You lost the race!", GameState.scene_drive_in())


func _took_your_car() -> String:
	return "%s took your car!" % GameState.opponent_pronoun(GameState.selected_opponent(), "subject").capitalize()


func _lost_bucks_line(payout: int) -> String:
	if payout >= 0:
		return ""
	return "\nYou lost %d bucks!" % -payout


## The player is out of the race where they are, and the rival pulls over.
func _halt_cars() -> void:
	_player.halt()
	if _opponent.has_method(&"begin_park"):
		_opponent.begin_park(4.2)


func _park_cars() -> void:
	if _player.has_method(&"begin_park"):
		_player.begin_park(0.0)
	if _opponent.has_method(&"begin_park"):
		_opponent.begin_park(4.2)


func _end_race_ui() -> void:
	# Every ending comes through here before the car is wrecked or handed over, so the blown
	# set is gone whichever way the race ended.
	if _flat_tire_s >= 0.0:
		_flat_tire_s = -1.0
		GameState.blow_tires()
	_player.stop_mouse_driving()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_resume_race()
	if _mobile != null:
		_mobile.visible = false
	if _rpm_meter != null:
		_rpm_meter.visible = false


func _build_result_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	_result.add_child(bubble)
	bubble.call("show_centered")
	_result_bubble = bubble
	_result.gui_input.connect(_on_result_input)


func _build_book_offer() -> void:
	_book_offer_root = Control.new()
	_book_offer_root.name = "BookOffer"
	_book_offer_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_book_offer_root.visible = false
	_book_offer_root.mouse_filter = Control.MOUSE_FILTER_STOP
	$RaceUI.add_child(_book_offer_root)
	var dim := ColorRect.new()
	dim.color = Color(0.02, 0.015, 0.03, 0.62)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	_book_offer_root.add_child(dim)
	_book_offer_panel = PanelContainer.new()
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.12, 0.09, 0.07, 0.96)
	style.border_color = Color(0.55, 0.12, 0.1)
	style.set_border_width_all(2)
	style.content_margin_left = 4.0
	style.content_margin_right = 4.0
	style.content_margin_top = 4.0
	style.content_margin_bottom = 4.0
	_book_offer_panel.add_theme_stylebox_override(&"panel", style)
	_book_offer_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	_book_offer_root.add_child(_book_offer_panel)
	var margin := MarginContainer.new()
	margin.add_theme_constant_override(&"margin_left", 20)
	margin.add_theme_constant_override(&"margin_right", 20)
	margin.add_theme_constant_override(&"margin_top", 16)
	margin.add_theme_constant_override(&"margin_bottom", 16)
	_book_offer_panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 10)
	margin.add_child(box)
	_book_offer_title = Label.new()
	_book_offer_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_book_offer_title.add_theme_font_size_override(&"font_size", 22)
	_book_offer_title.add_theme_color_override(&"font_color", Color(0.95, 0.9, 0.78))
	box.add_child(_book_offer_title)
	_book_offer_body = Label.new()
	_book_offer_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_book_offer_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_book_offer_body.custom_minimum_size = Vector2(420, 48)
	_book_offer_body.add_theme_color_override(&"font_color", Color(0.9, 0.84, 0.72))
	box.add_child(_book_offer_body)
	_book_offer_accept = Button.new()
	_book_offer_accept.name = "TakeBookBtn"
	_book_offer_accept.custom_minimum_size = Vector2(420, 42)
	_book_offer_accept.pressed.connect(_on_book_offer_decided.bind(true))
	box.add_child(_book_offer_accept)
	_book_offer_decline = Button.new()
	_book_offer_decline.name = "TakeCashBtn"
	_book_offer_decline.custom_minimum_size = Vector2(420, 42)
	_book_offer_decline.pressed.connect(_on_book_offer_decided.bind(false))
	box.add_child(_book_offer_decline)


func _try_offer_book_instead(prefix_text: String) -> bool:
	var stake := maxi(GameState.race_stake, 0)
	if stake <= 0:
		return false
	var book := GameState.roll_race_book_offer(stake)
	if book.is_empty():
		return false
	GameState.race_stake = 0
	_show_book_offer(book, stake, prefix_text)
	return true


func _show_book_offer(book: Dictionary, stake: int, prefix_text: String = "") -> void:
	_offered_book = book
	_offered_stake = stake
	_offered_prefix = prefix_text
	_result_shown_ms = Time.get_ticks_msec()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var rival := str(GameState.selected_opponent().get("name", "The rival"))
	var title := str(book.get("title", "Book"))
	var book_id := str(book.get("id", ""))
	var effect := GameState.book_effect_text(book)
	_book_offer_title.text = "%s makes an offer" % rival
	var lines: Array[String] = []
	if not prefix_text.is_empty():
		lines.append(prefix_text)
	lines.append("\"Instead of the $%d, how about taking my copy of '%s'?\"" % [stake, title])
	if not effect.is_empty():
		lines.append(effect)
	if GameState.owns_book(book_id):
		lines.append("(Already on your bookshelf — duplicate copies don't stack the bonus.)")
	_book_offer_body.text = "\n\n".join(lines)
	_book_offer_accept.text = "Take \"%s\"" % title
	_book_offer_decline.text = "Take the $%d" % stake
	var size := _book_offer_panel.get_combined_minimum_size()
	_book_offer_panel.set_anchors_preset(Control.PRESET_CENTER)
	_book_offer_panel.offset_left = -size.x * 0.5
	_book_offer_panel.offset_right = size.x * 0.5
	_book_offer_panel.offset_top = -size.y * 0.5
	_book_offer_panel.offset_bottom = size.y * 0.5
	_book_offer_root.visible = true
	_nav.setup([_book_offer_accept, _book_offer_decline])


func _on_book_offer_decided(take_book: bool) -> void:
	if _book_offer_root == null or not _book_offer_root.visible:
		return
	_book_offer_root.visible = false
	_nav.clear()
	var book := _offered_book
	var stake := _offered_stake
	var prefix := _offered_prefix
	_offered_book = {}
	_offered_stake = 0
	_offered_prefix = ""
	_result_shown_ms = Time.get_ticks_msec()
	var msg := ""
	if take_book:
		var book_id := str(book.get("id", ""))
		var title := str(book.get("title", "Book"))
		GameState.add_book(book_id)
		msg = "You got \"%s\"!" % title
	else:
		GameState.money += stake
		msg = "You just won %d bucks!" % stake
	if not prefix.is_empty():
		msg = prefix + "\n" + msg
	_show_bubble(msg, GameState.scene_drive_in())


func _show_bubble(text: String, next_scene: String) -> void:
	_result_bubble.call("set_line", text, Vector2(320, 56), 26)
	_result_scene = next_scene
	_result.visible = true
	_result_bubble.call("place")


func _on_result_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
		get_viewport().set_input_as_handled()
		_leave_result()


func _leave_result() -> void:
	if _result_scene.is_empty():
		return
	var next_scene := _result_scene
	_result_scene = ""
	get_tree().paused = false
	GameState.current_scene_path = next_scene
	get_tree().change_scene_to_file(next_scene)


func _input(event: InputEvent) -> void:
	if _book_offer_root != null and _book_offer_root.visible:
		if event is InputEventKey and (event as InputEventKey).keycode == KEY_SPACE and Time.get_ticks_msec() - _result_shown_ms < RESULT_SPACE_GUARD_MS:
			var viewport := get_viewport()
			if viewport != null:
				viewport.set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if _book_offer_root != null and _book_offer_root.visible:
		if event.is_action_pressed(&"ui_cancel"):
			var viewport := get_viewport()
			if viewport != null:
				viewport.set_input_as_handled()
			_on_book_offer_decided(false)
			return
		if _nav.handle_event(self, event):
			var viewport := get_viewport()
			if viewport != null:
				viewport.set_input_as_handled()
		return
	if _result.visible:
		# Space is the hand brake a moment ago, so it does not skip past the result.
		if event is InputEventKey and (event as InputEventKey).keycode == KEY_SPACE and Time.get_ticks_msec() - _result_shown_ms < RESULT_SPACE_GUARD_MS:
			return
		if event.is_action_pressed(&"ui_accept") or event.is_action_pressed(&"ui_cancel"):
			get_viewport().set_input_as_handled()
			_leave_result()
		return
	if _race_over or _console != null:
		return
	if event is InputEventKey and not _pause_menu.visible and not get_tree().paused:
		var key := event as InputEventKey
		if key.pressed and not key.echo and _Console.is_toggle_key(key):
			get_viewport().set_input_as_handled()
			_open_console()
			return
	if event.is_action_pressed(&"ui_cancel"):
		_handle_escape()
		var viewport := get_viewport()
		if viewport != null:
			viewport.set_input_as_handled()
		return
	if _pause_menu.visible:
		if _nav.handle_event(self, event):
			var viewport := get_viewport()
			if viewport != null:
				viewport.set_input_as_handled()


func _open_console() -> void:
	if _console_layer == null:
		_console_layer = CanvasLayer.new()
		_console_layer.name = "ConsoleLayer"
		_console_layer.layer = 10
		_console_layer.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(_console_layer)
	var console: Control = _Console.new()
	console.call("add_command", "showme", "fix the car: no damage, no flat, every part in 100% condition", _on_showme)
	console.call("add_command", "tiger", "fill the gas tank with premium gas", _on_tiger)
	console.call("add_command", "iddqd", "your car can't be hurt: no damage, no blown engine or tire (again to turn off)", _on_iddqd)
	console.call("add_command", "sleepytime", "the rival falls asleep and coasts to a stop", _on_sleepytime)
	console.call("add_command", "wreckit", "the rival's car is totaled, and the race is yours", _on_wreckit)
	console.closed.connect(_on_console_closed, CONNECT_DEFERRED)
	_console = console
	_console_layer.add_child(console)
	get_tree().paused = true


func _on_console_closed() -> void:
	if _console != null:
		_console.queue_free()
		_console = null
	get_tree().paused = false


## The console's `showme`. Lines stay on the prompt, the race waiting under it.
func _on_showme() -> String:
	_player.repair()
	_flat_tire_s = -1.0
	var line := "Your car is fixed."
	if not _test_drive:
		line = GameState.restore_car_parts()
		if line.begins_with("Every part"):
			line = "Your car is fixed, and every part on it is in 100% condition."
		# Fresh tires don't blow.
		_tire_blowout_m = GameState.tire_blowout_distance_m(GameState.race_length_m())
	return line


func _on_tiger() -> String:
	if _test_drive:
		return "Gas is free on a test drive."
	return GameState.fill_tank_free()


func _on_iddqd() -> String:
	_player.invincible = not _player.invincible
	return "Your car can't be hurt." if _player.invincible else "Your car can be hurt again."


func _on_sleepytime() -> String:
	if _test_drive:
		return "There is no rival on a test drive."
	if _opponent.is_wrecked():
		return "The rival's car is already totaled."
	if _opponent_finished:
		return "The rival has already finished."
	if _opponent.is_asleep():
		return "The rival is already asleep."
	_opponent.fall_asleep()
	return "%s falls asleep at the wheel." % _rival_name()


func _on_wreckit() -> String:
	if _test_drive:
		return "There is no rival on a test drive."
	if _opponent.is_wrecked():
		return "The rival's car is already totaled."
	_opponent.wreck()
	return "%s's car is totaled." % _rival_name()


func _rival_name() -> String:
	return str(GameState.selected_opponent().get("name", "The rival"))


func _handle_escape() -> void:
	if _pause_confirm.visible:
		_hide_pause_confirm()
		return
	if _pause_settings.visible:
		_close_pause_settings()
		return
	if _pause_menu.visible:
		_resume_race()
		return
	_open_pause_menu()


func _open_pause_menu() -> void:
	_reset_pause_pages()
	_pause_menu.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = true
	_sync_pause_nav()


func _resume_race() -> void:
	get_tree().paused = false
	_reset_pause_pages()
	_pause_menu.visible = false
	_nav.clear()


func _reset_pause_pages() -> void:
	_pause_main.visible = true
	_pause_settings.visible = false
	_pause_confirm.visible = false


func _sync_pause_nav() -> void:
	if _pause_confirm.visible:
		_nav.setup([
			$RaceUI/PauseMenu/ConfirmPanel/Margin/VBox/CancelBtn,
			$RaceUI/PauseMenu/ConfirmPanel/Margin/VBox/LeaveBtn,
		])
	elif _pause_settings.visible:
		var pause_nav_items: Array[Control] = [
			$RaceUI/PauseMenu/SettingsPanel/Margin/VBox/GraphicsBtn,
			_pause_retro,
			_pause_master,
			_pause_music,
			_pause_music_volume,
			_pause_arcade,
			_pause_auto_clutch,
			_pause_imperial,
			_pause_skip_cruise,
		]
		var vbox := $RaceUI/PauseMenu/SettingsPanel/Margin/VBox
		if vbox.has_node("NavDrawRouteCheck"):
			pause_nav_items.append(vbox.get_node("NavDrawRouteCheck") as Control)
		if vbox.has_node("NavAutoIndicatorsCheck"):
			pause_nav_items.append(vbox.get_node("NavAutoIndicatorsCheck") as Control)
		if vbox.has_node("NavDestinationArrowCheck"):
			pause_nav_items.append(vbox.get_node("NavDestinationArrowCheck") as Control)
		pause_nav_items.append($RaceUI/PauseMenu/SettingsPanel/Margin/VBox/ControlsBtn)
		pause_nav_items.append($RaceUI/PauseMenu/SettingsPanel/Margin/VBox/BackBtn)
		_nav.setup(pause_nav_items)
	elif _pause_menu.visible:
		_nav.setup([
			$RaceUI/PauseMenu/Panel/Margin/VBox/ResumeBtn,
			$RaceUI/PauseMenu/Panel/Margin/VBox/SettingsBtn,
			$RaceUI/PauseMenu/Panel/Margin/VBox/ExitBtn,
		])
	else:
		_nav.clear()


func _on_pause_resume_pressed() -> void:
	_resume_race()


func _on_pause_settings_pressed() -> void:
	_pause_main.visible = false
	_pause_confirm.visible = false
	_pause_settings.visible = true
	_refresh_pause_settings()
	_sync_pause_nav()


func _on_pause_settings_back_pressed() -> void:
	_close_pause_settings()


func _close_pause_settings() -> void:
	GameState.save_settings()
	_pause_settings.visible = false
	_pause_main.visible = true
	_sync_pause_nav()


func _refresh_pause_settings() -> void:
	_pause_master.set_value_no_signal(db_to_linear(AudioServer.get_bus_volume_db(0)))
	_pause_music.set_pressed_no_signal(GameState.music_enabled)
	_pause_music_volume.set_value_no_signal(GameState.music_volume)
	_pause_arcade.set_pressed_no_signal(GameState.arcade_drive)
	_pause_auto_clutch.set_pressed_no_signal(GameState.auto_clutch)
	_show_retro_switch()
	_pause_imperial.set_pressed_no_signal(GameState.imperial_units)
	_pause_skip_cruise.set_pressed_no_signal(GameState.skip_cruise)
	var vbox := $RaceUI/PauseMenu/SettingsPanel/Margin/VBox
	if vbox.has_node("NavDrawRouteCheck"):
		(vbox.get_node("NavDrawRouteCheck") as CheckBox).set_pressed_no_signal(GameState.nav_draw_route)
	if vbox.has_node("NavAutoIndicatorsCheck"):
		(vbox.get_node("NavAutoIndicatorsCheck") as CheckBox).set_pressed_no_signal(GameState.nav_auto_indicators)
	if vbox.has_node("NavDestinationArrowCheck"):
		(vbox.get_node("NavDestinationArrowCheck") as CheckBox).set_pressed_no_signal(GameState.nav_destination_arrow)


func _on_pause_graphics_pressed() -> void:
	var page := _GraphicsSetup.new()
	page.tree_exited.connect(_show_retro_switch)
	page.open(self, _pause_settings, $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/GraphicsBtn)


func _on_pause_retro_switch_pressed() -> void:
	GameState.cycle_retro()
	_show_retro_switch()


func _show_retro_switch() -> void:
	_pause_retro.text = GameState.retro_switch_text()


## The HUD as set on the graphics page. Also called when that page closes.
func refresh_hud() -> void:
	_DrivingHud.apply($RaceUI/Panel, _rpm_meter)
	if _rpm_meter != null and _player != null and _player.has_method(&"is_cockpit_camera") and _player.is_cockpit_camera():
		_rpm_meter.visible = false
	if _gear_popup != null:
		var hud_scale := clampf(GameState.hud_size, _DrivingHud.SMALLEST, 1.0)
		_gear_popup.scale = Vector2(hud_scale, hud_scale)
	if _mobile != null and _mobile.has_method(&"refresh"):
		_mobile.call(&"refresh")


func _on_pause_master_volume_changed(value: float) -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(value))


func _on_pause_music_toggled(pressed: bool) -> void:
	GameState.set_music_enabled(pressed)


func _on_pause_music_volume_changed(value: float) -> void:
	GameState.set_music_volume(value)


func _on_pause_arcade_toggled(pressed: bool) -> void:
	GameState.set_arcade_drive(pressed)


func _on_pause_auto_clutch_toggled(pressed: bool) -> void:
	GameState.set_auto_clutch(pressed)
	refresh_control_hint()


func _on_pause_imperial_toggled(pressed: bool) -> void:
	GameState.set_imperial_units(pressed)
	_show_speed_and_distance()


func _on_pause_skip_cruise_toggled(pressed: bool) -> void:
	GameState.set_skip_cruise(pressed)


func _on_pause_nav_draw_route_toggled(pressed: bool) -> void:
	GameState.set_nav_draw_route(pressed)


func _on_pause_nav_auto_indicators_toggled(pressed: bool) -> void:
	GameState.set_nav_auto_indicators(pressed)


func _on_pause_nav_destination_arrow_toggled(pressed: bool) -> void:
	GameState.set_nav_destination_arrow(pressed)


## Also called when the controls page closes.
func refresh_control_hint() -> void:
	var clutch: bool = _player.has_method(&"uses_clutch") and _player.uses_clutch()
	_hud_hint.text = _Controller.driving_hint(_player.has_method(&"is_automatic_gearbox") and _player.is_automatic_gearbox(), clutch)


func _on_pause_controls_pressed() -> void:
	_ControlsSetup.new().open(self, _pause_settings, $RaceUI/PauseMenu/SettingsPanel/Margin/VBox/ControlsBtn)




func _show_speed_and_distance() -> void:
	_hud_dist.text = "To finish: %s" % GameState.race_distance_text(_distance_to_finish())
	var lap := _lap_text()
	if not lap.is_empty():
		_hud_dist.text = "%s · %s" % [lap, _hud_dist.text]
	_hud_speed.text = "Speed: %s" % GameState.speed_text(absf(_player.get_forward_speed()) * 3.6)


func _on_pause_exit_pressed() -> void:
	if _test_drive:
		_race_over = true
		_park_cars()
		_end_race_ui()
		_leave_test_drive()
		return
	_pause_main.visible = false
	_pause_settings.visible = false
	_pause_confirm.visible = true
	_sync_pause_nav()


func _on_pause_confirm_cancel_pressed() -> void:
	_hide_pause_confirm()


func _hide_pause_confirm() -> void:
	_pause_confirm.visible = false
	_pause_main.visible = true
	_sync_pause_nav()


func _on_pause_confirm_leave_pressed() -> void:
	_forfeit_race()


## Leaving mid-race loses it, as the confirm box warns: the bet is paid and, at pink slips,
## the rival takes the car. With nothing riding on it, the player just goes home.
func _forfeit_race() -> void:
	_race_over = true
	_result_shown_ms = Time.get_ticks_msec()
	GameState.wear_parts_from_crashes(_player.damage_amount())
	_park_cars()
	_end_race_ui()
	var payout := GameState.apply_race_stake(false)
	var lost_car := GameState.apply_pink_slips(false) == GameState.PINK_LOST
	if not lost_car and payout >= 0:
		_leave_race()
		return
	var text := "You gave up the race."
	if lost_car:
		text += "\n" + _took_your_car()
	_show_bubble(text + _lost_bucks_line(payout), GameState.scene_garage())


## A test drive's ending: a line, then back to the track maker. The car keeps nothing from it.
func _end_test_drive(text: String) -> void:
	_result_shown_ms = Time.get_ticks_msec()
	_end_race_ui()
	_show_bubble(text, GameState.SCENE_TRACK_MAKER)


func _leave_test_drive() -> void:
	get_tree().paused = false
	GameState.current_scene_path = GameState.SCENE_TRACK_MAKER
	get_tree().change_scene_to_file(GameState.SCENE_TRACK_MAKER)


func _leave_race() -> void:
	get_tree().paused = false
	GameState.current_scene_path = GameState.scene_garage()
	get_tree().change_scene_to_file(GameState.scene_garage())
