extends Node3D

## A short automatic drive between two places on the city map, or a free drive around it.
## The automatic drive follows the route and plans its speed for the corners. The car rides
## on its own springs and shocks: the body leans and dives over wheels that roll and steer,
## and the camera hangs back. Free roam uses the same city and the race car's own driving.
## Other cars drive the streets in a lane and turn off at random. In a free roam, police
## drive with the heat: two cars with none, five when it is full. A cop sees 150 m, a
## crash calls them in from anywhere, and hitting a cop jumps the heat to 150%.
## Heat past a full meter is the hard chase, a couple of seconds after that hit.

const _KING_CAR_TEXTURE := preload("res://assets/locations/california/city/king.png")
const _KING2_CAR_TEXTURE := preload("res://assets/locations/california/city/king2.png")
const _RoyalRodsSign := preload("res://scripts/royal_rods_sign.gd")
const _ArchwaySpeedSign := preload("res://scripts/archway_speed_sign.gd")
const _StreetScenery := preload("res://scripts/street_scenery.gd")
const _CAR_SCENE := preload("res://scenes/car_vehicle_visual.tscn")
const _EngineSound := preload("res://scripts/engine_sound.gd")
const _VehicleDynamics := preload("res://scripts/vehicle_dynamics.gd")
const _CarBodyMotion := preload("res://scripts/car_body_motion.gd")
const _ChaseCamera := preload("res://scripts/chase_camera.gd")
const _HeadLook := preload("res://scripts/head_look.gd")
const _PlayerCar := preload("res://scripts/player_race_car.gd")
const _Dumpster := preload("res://scripts/dumpster.gd")
const _GasPump := preload("res://scripts/gas_pump.gd")
const _RpmMeter := preload("res://scripts/rpm_meter.gd")
const _Controller := preload("res://scripts/controller.gd")
const _TouchControls := preload("res://scripts/race_touch_controls.gd")
const _DrivingHud := preload("res://scripts/driving_hud.gd")
const _StreetLamp := preload("res://scripts/street_lamp.gd")
const _CruiseTraffic := preload("res://scripts/cruise_traffic.gd")
const _Zones := preload("res://scripts/speed_zones.gd")
const _CruiseMinimap := preload("res://scripts/cruise_minimap.gd")
const _CarFile := preload("res://scripts/car_file.gd")
const _RearMirror := preload("res://scripts/rear_mirror.gd")
const _GearShiftPopup := preload("res://scripts/gear_shift_popup.gd")
const _DirectionArrow := preload("res://scripts/direction_arrow.gd")
const _BoxBatch := preload("res://scripts/box_batch.gd")
const _Console := preload("res://scripts/console.gd")
const _GroundMaterial := preload("res://scripts/ground_material.gd")
const _Skies := preload("res://scripts/skies.gd")
const _SpeechBubble := preload("res://scenes/speech_bubble.tscn")
const _Ticket := preload("res://scripts/speeding_ticket.gd")
const _SpeedSign := preload("res://scripts/speed_sign.gd")
const _CAL_HIGHWAY_SIGN := preload("res://assets/locations/california/city/US_1972_Needles_to_St_Louis.glb")
const _STL_HIGHWAY_SIGN := preload("res://assets/locations/st-louis/city/US_1972_St_Louis_to_California.glb")
const _STL_GAS_LOGO_TEX := preload("res://assets/locations/st-louis/gas-station/gas-station-logo.png")
## Unscaled model: panel bottom height and panel height, in meters.
const _HIGHWAY_SIGN_PANEL_BOTTOM := 2.15
const _HIGHWAY_SIGN_PANEL_H := 3.0
## Posts stand this far past the curb. Post thickness. Fixed gantry height to the beam.
const _HIGHWAY_SIGN_OUTSIDE := 0.8
const _HIGHWAY_SIGN_POST := 0.38
const _HIGHWAY_SIGN_POST_H := 6.88
## Model-space Z of the panel's back (rear stiffeners); used to seat the back on the beam.
const _HIGHWAY_SIGN_BACK_Z := -0.06
## The sky over the city at night (GameState.night).
const _NIGHT_SKY := "night-stars"
## The scenery buildings are merged into one mesh per square of this size, in meters, so
## the ones out of view are still skipped.
const _BATCH_CELL := 40.0
## Spawn at least this far from the place just left, toward the street, in meters.
const _ROAM_CLEAR := 8.5
## A stop in front of a place. Faster than this is still driving past.
const _ROAM_STOP := 1.0
## The roam car's body origin sits this far behind the middle of the car.
const _ROAM_NOSE := 1.9

const _BODY_Y := 0.35
const _LOOK_AHEAD := 6.0
## Corner radius through a junction. Kept inside the width of the street.
const _TURN_RADIUS := 14.0
const _FADE_IN_S := 0.28
const _FADE_OUT_S := 0.28
## Longer fades when leaving town past the highway guide sign, and when rolling into the other town.
const _TRAVEL_FADE_IN_S := 2.7
const _TRAVEL_FADE_OUT_S := 2.9
## Arrival stays black this long while the car gets up to speed, then the fade-in begins.
const _TRAVEL_FADE_LEAD_S := 1.5
## Arrival starts this far along the route so the car is already rolling when the picture comes up.
const _TRAVEL_ARRIVE_ALONG := 35.0
const _TOP_SPEED := 26.0
## How the driver pulls away and brakes, in m/s². Brisk, but the car's tires set the corners,
## so better tires make the drive quicker.
const _DRIVE_ACCEL := 6.0
const _DRIVE_BRAKE := 8.0
const _CORNER_GRIP_USE := 0.88
## The road is read this far either side of a point to judge how tight it is, in meters.
const _CURVE_SPAN := 3.0
## Slowest the plan moves at, so the car gets away from a standing start and reaches the end.
const _CREEP_SPEED := 2.0
## Turn rate that shows as a full steering input, in rad/s.
const _FULL_STEER_YAW_RATE := 0.8
const _LONGEST_RIDE_STEP_S := 1.0 / 30.0

const _EDGE_COLOR := Color(0.86, 0.84, 0.78, 1)
const _LANE_COLOR := Color(0.95, 0.86, 0.45, 1)
## Streets at least this wide, from the center to the curb, get two lanes.
const _TWO_LANE_HALF := 6.0
const _LANE_DASH := 3.2
const _LANE_GAP := 2.6
## White line sits this far inside the pavement edge. Its half-width is `_CURB_HALF`.
const _CURB_FROM_EDGE := 0.28
const _CURB_HALF := 0.12
## Joined outer edges meet within this many half-widths of the node. A sharper bend
## is cut straight across the notch.
const _BEND_MITER := 2.5
const _BLOCK_COLOR := Color(0.45, 0.42, 0.38, 1)
const _BUSH_DARK := Color(0.14, 0.32, 0.13)
const _BUSH_MID := Color(0.24, 0.42, 0.17)
## A speed sign stands this far past the crossing street, on the sidewalk.
const _SPEED_SIGN_M := 3.0
## Past this street's curb. The board reaches back toward the road, so the post sits
## far enough out that the whole sign is on the sidewalk.
const _SPEED_SIGN_OUT := 1.4
## Past the curb, in meters. The lamp head reaches back over the gutter.
const _LAMP_SETBACK := 0.95
## The pole's base must sit at least this far off every paved edge.
const _LAMP_CLEAR := 0.4
const _LAMP_EVERY := 18.0
const _BUSH_EVERY := 6.4
## The street drag's trees, on the grass this far past the curb, and about this far apart.
const _TREE_SETBACK := 5.5
const _TREE_EVERY := 36.0
## A park's trees stand on a grid this many meters apart, and this far off its two paths.
const _PARK_TREE_EVERY := 9.0
const _PARK_PATH_CLEAR := 3.5
const _PARK_PATH := Color(0.7, 0.66, 0.56)
## The river's water lies this far under the town, and its stone levee runs this far out to it.
const _RIVER_WATER_Y := -1.8
const _LEVEE_RUN := 12.0
## The Mississippi's mud brown.
const _RIVER_WATER := Color(0.3, 0.27, 0.19)
const _ARCH_STEEL := Color(0.8, 0.81, 0.83)
## The Gateway Arch's weighted catenary, as shares of its height: the middle of its section
## tops out at `_ARCH_TOP`, its feet stand `_ARCH_HALF` either side, and the curve is
## top - a (cosh(c u) - 1) from u = 0 at the top to 1 at a foot. Each leg is an equilateral
## triangle, `_ARCH_CROWN` across at the top and TrackFile.ARCH_FOOT at the ground.
const _ARCH_TOP := 0.9922
const _ARCH_HALF := 0.475
const _ARCH_A := 0.10915
const _ARCH_C := 3.0022
const _ARCH_CROWN := 0.027
const _ARCH_STEPS := 64
const _FRAME_COLOR := Color(0.15, 0.14, 0.13)
const _STOOP_COLOR := Color(0.58, 0.56, 0.52)
const _DOOR_COLORS: Array[Color] = [
	Color(0.34, 0.16, 0.12),
	Color(0.15, 0.28, 0.42),
	Color(0.2, 0.28, 0.22),
	Color(0.42, 0.26, 0.14),
	Color(0.3, 0.14, 0.18),
]
const _SIGN_COLORS: Array[Color] = [
	Color(0.1, 0.24, 0.48),
	Color(0.55, 0.08, 0.1),
	Color(0.12, 0.34, 0.22),
	Color(0.45, 0.2, 0.08),
	Color(0.24, 0.14, 0.36),
]
## Asphalt shingles on a pitched roof, by building.
const _SHINGLE_COLORS: Array[Color] = [
	Color(0.2, 0.2, 0.21),
	Color(0.3, 0.24, 0.19),
	Color(0.23, 0.26, 0.23),
	Color(0.34, 0.32, 0.3),
]
const _SHUTTER_COLORS: Array[Color] = [
	Color(0.11, 0.2, 0.14),
	Color(0.1, 0.1, 0.11),
	Color(0.92, 0.9, 0.84),
	Color(0.3, 0.18, 0.12),
]
## Window frames, fascia and soffit of a house with a pitched roof.
const _HOUSE_TRIM := Color(0.9, 0.89, 0.84)
## A pitched roof reaches this far past the side walls, and a gable this far past its end walls.
const _EAVE := 0.45
const _RAKE := 0.15
## Each place is built with its front on local z = 0. Local -Z faces the street.
const _SHOP_WALL := Color(0.62, 0.58, 0.52)
const _SHOP_DOOR := Color(0.4, 0.43, 0.48)
const _DINER_WALL := Color(0.84, 0.78, 0.68)
const _DINER_RED := Color(0.62, 0.08, 0.09)
const _GAS_BLUE := Color(0.16, 0.32, 0.62)
const _GAS_YELLOW := Color(0.95, 0.78, 0.16)
const _DOOR_SWING := 1.75
const _DOOR_OPEN_S := 1.1

var _car: CharacterBody3D
var _pivot: Node3D
var _camera: Camera3D
var _cam_rest := Transform3D.IDENTITY
var _cam_mode: int = _PlayerCar.CAM_FAR
var _camera_held: bool = false
var _tapped_camera: bool = false
## A view key that went down between steps. Far is 0. -1 is none.
var _tapped_view: int = -1
var _chase_cam: _ChaseCamera = _ChaseCamera.new()
var _head_look: _HeadLook = _HeadLook.new()
var _dynamics: _VehicleDynamics
var _body_motion: _CarBodyMotion = _CarBodyMotion.new()
var _engine: AudioStreamPlayer
var _shade: ColorRect
var _pts: PackedVector3Array = PackedVector3Array()
var _dists: PackedFloat32Array = PackedFloat32Array()
var _length: float = 0.0
## Planned speed at each point of `_pts`, in m/s.
var _plan: PackedFloat32Array = PackedFloat32Array()
var _corner_accel: float = 8.0
var _along: float = 0.0
var _speed: float = 0.0
var _yaw_rate: float = 0.0
var _road_y: float = 0.0
var _fade: float = 1.0
var _fade_in_s: float = _FADE_IN_S
var _fade_out_s: float = _FADE_OUT_S
var _phase: int = 0
var _destination: String = ""
## Distance along the cruise where the highway guide sign stands. Past this, a travel-out fades.
## Below zero means fade only at the end of the road, as other cruises do.
var _fade_along: float = -1.0
## World spot of the highway guide sign, filled while the city is built.
var _highway_sign_at := Vector3.ZERO
## Out of town along the highway, from the gantry toward the road's end.
var _highway_out_dir := Vector3(0.0, 0.0, 1.0)
var _highway_half_w: float = 14.0
var _has_highway_sign := false
## Arrival from the other town: fade in while the car is already rolling.
var _drive_during_fade_in := false
## Seconds of full black left before an arrival fade-in may begin.
var _fade_hold_s: float = 0.0
## Free roam: the car has gone past the highway guide sign and the town is fading out.
var _roam_travel_out := false
var _streets: Array[Dictionary] = []
## Pavement added where two streets meet, so the corner outside the two ribbons still counts
## as road: each is `poly` in the XZ plane and `y`, how far that asphalt sits over the ground.
var _bends: Array[Dictionary] = []
## Every building's footprint, for placing dumpsters clear of them: {"xform": its Transform3D,
## "center": the footprint's middle in its own space, "half": half its width (X) and depth (Z),
## "faces": the faces (as `_face_pos()`) a dumpster may stand against, empty for none}.
var _lots: Array[Dictionary] = []
var _garage_left: Node3D
var _garage_right: Node3D
var _leaving_garage := false
var _finished := false
var _roaming := false
var _roam_car: CharacterBody3D
var _roam_home := ""
var _roam_home_clear := false
var _roam_done := false
var _wrecked := false
var _towed := false
var _roam_doors_shut := false
## Each place's front apron: id, origin, facing, right, half_width, depth.
var _roam_places: Array[Dictionary] = []
## The paved slab in front of each place, as drawn: its place's root, and its middle and half size there.
var _aprons: Array[Dictionary] = []
var _hud_speed: Label
var _hud_gear: Label
var _hud_damage: Label
var _hud_heat: Label
var _hud_hint: Label
var _ticket_bubble: Control
var _cite_hint: Label
## 1 is the cop's line, waiting for a key. 2 is the paper ticket.
var _cite_phase := 0
var _cite_fine := 0
var _cite_speed := 0.0
var _cite_crash := false
var _rpm_meter: Control
var _minimap: Control
var _minimap_scale_step := 0
var _touch: Node
var _ui_layer: CanvasLayer
var _gear_popup: Control
var _dest_menu_btn: Button
var _dest_selector: PanelContainer
var _dest_selector_open := false
var _dest_anim_tween: Tween
var _dest_toast: PanelContainer
var _dest_toast_label: Label
var _dest_toast_tween: Tween
var _destination_poi := ""
var _direction_arrow: Control
var _rear_mirror: Control
var _track_pois: Dictionary = {}
var _track_poi_order: Array = []
## The ~ prompt, while it is up. The city is paused under it.
var _console: Control
var _console_layer: CanvasLayer
## While true, `_add_box()` and the like add to `_batches` instead of making nodes.
var _batching := false
## A dumpster stands this far off its wall, this far in from the corner, and keeps this much room
## round it and its corners this far from a curb.
const _DUMPSTER_WALL_GAP := 0.12
const _DUMPSTER_CORNER := 0.6
const _DUMPSTER_ROOM := 0.1
const _DUMPSTER_CURB_GAP := 1.0
## Merged scenery, keyed by cell x, cell z, and 1 for the pieces that cast shadows.
var _batches: Dictionary = {}
## One StandardMaterial3D per look, shared by every unmerged box that has it.
var _box_materials: Dictionary = {}


func _ready() -> void:
	GameState.update_music()
	var from_roam := GameState.roam_from_poi
	if not from_roam.is_empty():
		GameState.roam_from_poi = ""
		_start_roam(from_roam)
		return
	var destination := GameState.cruise_scene
	var from_poi := GameState.cruise_from_poi
	var to_poi := GameState.cruise_to_poi
	var travel_out := not GameState.travel_to.is_empty()
	_leaving_garage = from_poi == GameState.POI_GARAGE
	GameState.cruise_from_poi = ""
	GameState.cruise_to_poi = ""
	GameState.cruise_scene = ""
	_destination = destination if not destination.is_empty() else GameState.scene_garage()
	if travel_out:
		_fade_out_s = _TRAVEL_FADE_OUT_S
	elif from_poi == GameState.POI_HIGHWAY:
		_fade_in_s = _TRAVEL_FADE_IN_S
		_drive_during_fade_in = true
		_fade_hold_s = _TRAVEL_FADE_LEAD_S
	_build_world()
	_build_fade()
	var track := TrackFile.load_path(Locations.map_path(GameState.location))
	var errors: Array = track.get("errors", [])
	var route: Array[Vector3] = []
	if errors.is_empty():
		route = TrackFile.cruise_route(track, from_poi, to_poi)
	if route.size() < 2:
		for err: String in errors:
			push_error(str(err))
		if errors.is_empty():
			push_error("No city route from %s to %s." % [from_poi, to_poi])
		set_process(false)
		call_deferred(&"_finish")
		return
	_build_city(track)
	_bake(route)
	if travel_out and _has_highway_sign:
		_fade_along = _along_near(_highway_sign_at)
	_build_car()
	_plan_speeds()
	if _drive_during_fade_in:
		_along = minf(_TRAVEL_ARRIVE_ALONG, maxf(_length * 0.2, 0.0))
	_place_car(_along)
	_yaw_rate = 0.0
	_cam_mode = posmod(GameState.driving_camera, 4)
	_apply_auto_camera_mode()
	_add_rear_mirror(_car)
	if GameState.engine_runs():
		_engine = _EngineSound.new()
		_car.add_child(_engine)
		_engine.set_state(900.0, 0.2, false)
		GameState.set_music_dimmed(true)
	if _leaving_garage:
		_set_garage_doors_open()
	_start_traffic(track, _car.global_position)


func _input(event: InputEvent) -> void:
	if _console != null:
		return
	if _cite_phase != 0:
		if not _cite_press(event):
			return
		var vp := get_viewport()
		if vp != null:
			vp.set_input_as_handled()
		if _cite_phase == 1:
			_show_paper()
		else:
			_dismiss_paper()
		return
	if _roaming and not _wrecked and not _towed and not _finished and event is InputEventKey:
		var key := event as InputEventKey
		if key.pressed and not key.echo and key.keycode == KEY_TAB:
			var vp := get_viewport()
			if vp != null:
				vp.set_input_as_handled()
			toggle_minimap_enlarged()
			return
		if key.pressed and not key.echo and key.keycode == KEY_P:
			var vp := get_viewport()
			if vp != null:
				vp.set_input_as_handled()
			toggle_destination_selector()
			return
		if key.pressed and not key.echo and key.keycode == KEY_BRACKETLEFT:
			var vp := get_viewport()
			if vp != null:
				vp.set_input_as_handled()
			cycle_destination_previous()
			return
		if key.pressed and not key.echo and key.keycode == KEY_BRACKETRIGHT:
			var vp := get_viewport()
			if vp != null:
				vp.set_input_as_handled()
			cycle_destination_next()
			return
		if _dest_selector_open and key.pressed and not key.echo and (key.keycode == KEY_ESCAPE or event.is_action_pressed(&"ui_cancel")):
			var vp := get_viewport()
			if vp != null:
				vp.set_input_as_handled()
			_set_dest_selector_visible(false)
			return


func _cite_press(event: InputEvent) -> bool:
	if event is InputEventKey:
		var key := event as InputEventKey
		return key.pressed and not key.echo
	if event is InputEventJoypadButton:
		var button := event as InputEventJoypadButton
		return button.pressed and not button.is_echo()
	return false


func _unhandled_input(event: InputEvent) -> void:
	if _console != null:
		return
	if not _wrecked and not _towed and not _finished and event is InputEventKey:
		var toggle := event as InputEventKey
		if toggle.pressed and not toggle.echo and _Console.is_toggle_key(toggle):
			var console_vp := get_viewport()
			if console_vp != null:
				console_vp.set_input_as_handled()
			_open_console()
			return
	if _wrecked or _towed:
		if event.is_action_pressed(&"ui_accept") or event.is_action_pressed(&"ui_cancel"):
			var wreck_vp := get_viewport()
			if wreck_vp != null:
				wreck_vp.set_input_as_handled()
			if _wrecked:
				_leave_after_wreck()
			else:
				_open_jail()
		return
	if _roaming:
		if not _finished and not _towed and not _wrecked and event is InputEventKey:
			var key := event as InputEventKey
			if key.pressed and not key.echo and key.keycode == KEY_TAB:
				var tab_vp := get_viewport()
				if tab_vp != null:
					tab_vp.set_input_as_handled()
				toggle_minimap_enlarged()
				return
			if key.pressed and not key.echo and key.keycode == KEY_P:
				var p_vp := get_viewport()
				if p_vp != null:
					p_vp.set_input_as_handled()
				toggle_destination_selector()
				return
			if key.pressed and not key.echo and key.keycode == KEY_BRACKETLEFT:
				var bl_vp := get_viewport()
				if bl_vp != null:
					bl_vp.set_input_as_handled()
				cycle_destination_previous()
				return
			if key.pressed and not key.echo and key.keycode == KEY_BRACKETRIGHT:
				var br_vp := get_viewport()
				if br_vp != null:
					br_vp.set_input_as_handled()
				cycle_destination_next()
				return
			if _dest_selector_open and key.pressed and not key.echo and (key.keycode == KEY_ESCAPE or event.is_action_pressed(&"ui_cancel")):
				var esc_vp := get_viewport()
				if esc_vp != null:
					esc_vp.set_input_as_handled()
				_set_dest_selector_visible(false)
				return
		return
	if _finished or not event is InputEventKey:
		return
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	if _Controller.keys_for(_Controller.CAMERA).has(int(key.keycode)):
		_tapped_camera = true
		var cam_vp := get_viewport()
		if cam_vp != null:
			cam_vp.set_input_as_handled()
		return
	var view := _Controller.camera_view_for_key(int(key.keycode))
	if view >= 0:
		_tapped_view = view
		var view_vp := get_viewport()
		if view_vp != null:
			view_vp.set_input_as_handled()
		return
	if key.keycode != KEY_SPACE and key.keycode != KEY_ENTER:
		return
	var skip_vp := get_viewport()
	if skip_vp != null:
		skip_vp.set_input_as_handled()
	_finish()


func _open_console() -> void:
	if _console_layer == null:
		_console_layer = CanvasLayer.new()
		_console_layer.name = "ConsoleLayer"
		_console_layer.layer = 20
		_console_layer.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(_console_layer)
	var console: Control = _Console.new()
	console.call("add_command", "showme", "fix the car: no damage, and every part in 100% condition", _on_showme)
	console.call("add_command", "tiger", "fill the gas tank with premium gas", _on_tiger)
	if _roam_car != null:
		console.call("add_command", "iddqd", "your car can't be hurt: no damage or blown engine (again to turn off)", _on_iddqd)
	console.closed.connect(_on_console_closed, CONNECT_DEFERRED)
	_console = console
	_console_layer.add_child(console)
	get_tree().paused = true


func _on_console_closed() -> void:
	if _console != null:
		_console.queue_free()
		_console = null
	get_tree().paused = false


## The console's `showme`. Lines stay on the prompt, the city waiting under it.
func _on_showme() -> String:
	if _roam_car != null:
		_roam_car.call(&"repair")
	var line := GameState.restore_car_parts()
	if line.begins_with("Every part"):
		return "Your car is fixed, and every part on it is in 100% condition."
	return line


func _on_tiger() -> String:
	return GameState.fill_tank_free()


func _on_iddqd() -> String:
	var on := not bool(_roam_car.get(&"invincible"))
	_roam_car.set(&"invincible", on)
	return "Your car can't be hurt." if on else "Your car can be hurt again."


func _process(delta: float) -> void:
	_update_hud()
	if _minimap != null and _roam_car != null:
		_minimap.call(&"set_view", _roam_car.global_position, _roam_car.rotation.y)
		_update_minimap_police()
	if _direction_arrow != null and _roaming and _roam_car != null:
		_update_direction_arrow(delta)
	if _roaming:
		_update_turn_indicators()
		if _roam_travel_out:
			_fade = minf(_fade + delta / _TRAVEL_FADE_OUT_S, 1.0)
			_paint_fade()
			if _fade >= 1.0:
				_finish_roam_travel()
			return
		_fade = maxf(_fade - delta / _fade_in_s, 0.0)
		_paint_fade()
		if _fade <= 0.0 and _leaving_garage and not _roam_doors_shut:
			_roam_doors_shut = true
			_close_garage_doors()
		if _check_roam_wreck():
			return
		if not _towed and not _roam_done:
			_poll_police()
		if _towed or _roam_done:
			return
		_check_roam_highway_travel()
		_check_roam_arrival()
		return
	_poll_auto_camera()
	if _phase == 0:
		if _drive_during_fade_in:
			_cruise_step(delta)
		# Arrival: keep the screen black until the car is already underway, then fade in.
		if _fade_hold_s > 0.0:
			_fade_hold_s = maxf(_fade_hold_s - delta, 0.0)
			_fade = 1.0
			_paint_fade()
			_ride(delta)
			return
		_fade = maxf(_fade - delta / _fade_in_s, 0.0)
		_paint_fade()
		_ride(delta)
		if _fade <= 0.0:
			_phase = 1
			if _leaving_garage:
				_close_garage_doors()
		return
	if _phase == 1:
		_cruise_step(delta)
		if _along >= _length or (_fade_along >= 0.0 and _along >= _fade_along):
			_phase = 2
			if _fade_along < 0.0:
				_speed = 0.0
		_ride(delta)
		return
	# Fade out while still rolling when leaving past the highway sign.
	if _fade_along >= 0.0 and _along < _length:
		_cruise_step(delta)
	else:
		_speed = 0.0
	_ride(delta)
	_fade = minf(_fade + delta / _fade_out_s, 1.0)
	_paint_fade()
	if _fade >= 1.0:
		_finish()


## Advance along the planned route at the planned speed.
func _cruise_step(delta: float) -> void:
	_speed = maxf(_planned_speed(_along), _CREEP_SPEED)
	_along = minf(_along + _speed * delta, _length)
	_place_car(_along)
	_update_engine()


func _finish() -> void:
	if _finished:
		return
	_finished = true
	set_process(false)
	set_process_unhandled_input(false)
	GameState.set_music_dimmed(false)
	if _engine != null and is_instance_valid(_engine):
		_engine.stop()
	if not GameState.travel_to.is_empty():
		GameState.arrive_travel()
		return
	GameState.current_scene_path = _destination
	get_tree().change_scene_to_file(_destination)


## The road's height where the car is. The suspension reads this for each wheel.
func surface_height(_world: Vector3) -> float:
	return _road_y


## Runs the springs and shocks from how the car is moving, and poses it and the camera.
func _ride(delta: float) -> void:
	if _car == null or _dynamics == null or delta <= 0.0:
		return
	var step := minf(delta, _LONGEST_RIDE_STEP_S)
	var yaw := _car.rotation.y
	var velocity := Vector3(sin(yaw), 0.0, cos(yaw)) * _speed
	_dynamics.sample_surfaces(self, _car.global_transform)
	_body_motion.ride_from_motion(step, velocity, yaw)
	# Not before the first frame: the visuals are fitted to the floor once `_ready` is done.
	_body_motion.capture()
	var steer := atan(_yaw_rate * _dynamics.config.wheelbase_m / maxf(_speed, 1.0))
	_body_motion.pose(delta, _speed, steer, clampf(_yaw_rate / _FULL_STEER_YAW_RATE, -1.0, 1.0), 0.0, clampf(_speed * 110.0, 900.0, 4500.0))
	_place_auto_camera(delta)


func _poll_auto_camera() -> void:
	var held := _Controller.action_down(_Controller.CAMERA)
	var view := _Controller.camera_view(_tapped_view)
	_tapped_view = -1
	if view >= 0:
		_set_auto_camera_mode(view)
	elif (held and not _camera_held) or _tapped_camera:
		_set_auto_camera_mode((_cam_mode + 1) % 4)
	_camera_held = held
	_tapped_camera = false


func _set_auto_camera_mode(mode: int) -> void:
	if mode == _cam_mode:
		return
	_cam_mode = mode
	GameState.driving_camera = _cam_mode
	_apply_auto_camera_mode()


func _auto_camera_slot() -> String:
	match _cam_mode:
		_PlayerCar.CAM_CLOSE:
			return "close"
		_PlayerCar.CAM_COCKPIT:
			return "cockpit"
		_PlayerCar.CAM_BUMPER:
			return "bumper"
		_:
			return "far"


func _apply_auto_camera_mode() -> void:
	if _camera == null or _car == null or _pivot == null:
		return
	var slot := _auto_camera_slot()
	var defaults: Dictionary = _CarFile.DEFAULT_CAMERAS[slot]
	var pos: Vector3 = defaults["position"]
	var pitch_deg := float(defaults["pitch"])
	var fov_deg := float(defaults["fov"])
	var cameras: Variant = GameState.car_spec.get("cameras", {})
	if typeof(cameras) == TYPE_DICTIONARY and (cameras as Dictionary).has(slot):
		var entry: Variant = (cameras as Dictionary)[slot]
		if typeof(entry) == TYPE_DICTIONARY:
			var cam_dict: Dictionary = entry
			var raw_pos: Variant = cam_dict.get("position", null)
			if raw_pos is Vector3:
				pos = raw_pos
			pitch_deg = float(cam_dict.get("pitch", pitch_deg))
			fov_deg = float(cam_dict.get("fov", fov_deg))
	if slot == "cockpit":
		pos.y -= GameState.car_seat_drop()
	var local_pos := Vector3(_pivot.position.x + pos.x, pos.y - _BODY_Y, _pivot.position.z + pos.z)
	_cam_rest = Transform3D(Basis.from_euler(Vector3(deg_to_rad(pitch_deg), PI, 0.0)), local_pos)
	_camera.fov = fov_deg
	_camera.top_level = true
	_camera.current = true
	_chase_cam.settle(_car.rotation.y)
	_place_auto_camera(0.0)


func _place_auto_camera(delta: float) -> void:
	if _camera == null or _car == null or _pivot == null:
		return
	_head_look.update(delta)
	var rest := _head_look.apply(_cam_rest)
	if _cam_mode == _PlayerCar.CAM_COCKPIT or _cam_mode == _PlayerCar.CAM_BUMPER:
		_camera.global_transform = _car.global_transform * _body_motion.lean_in_car_space() * rest
		return
	var yaw := _car.rotation.y
	var velocity := Vector3(sin(yaw), 0.0, cos(yaw)) * _speed
	_chase_cam.place(_camera, _car, _pivot.position, rest, velocity, delta)


func _start_roam(from_poi: String) -> void:
	_roaming = true
	_roam_home = from_poi
	_minimap_scale_step = posmod(GameState.minimap_scale_step, 3)
	_destination_poi = ""
	_leaving_garage = from_poi == GameState.POI_GARAGE
	if from_poi == GameState.POI_HIGHWAY:
		_fade_in_s = _TRAVEL_FADE_IN_S
	_build_world()
	_build_fade()
	var track := TrackFile.load_path(Locations.map_path(GameState.location))
	var errors: Array = track.get("errors", [])
	if not errors.is_empty():
		for err: String in errors:
			push_error(str(err))
		_enter_roam_place(GameState.POI_GARAGE)
		return
	_build_city(track)
	if _leaving_garage:
		_set_garage_doors_open()
	_build_hud(track)
	_build_roam_car(track, from_poi)
	if _roam_car != null:
		_add_rear_mirror(_roam_car)
		_gear_popup = _GearShiftPopup.attach(_ensure_ui_layer(), _roam_car)
	if _touch != null and _roam_car != null:
		_roam_car.set(&"_touch", _touch)
	if _roam_car != null:
		_start_traffic(track, _roam_car.global_position, true)
	if GameState.engine_runs():
		GameState.set_music_dimmed(true)


func _start_traffic(track: Dictionary, avoid: Vector3, with_police := false) -> void:
	var files: Array[String] = []
	for car: Dictionary in GameState.USED_CARS:
		var path := str(car.get("car_file", ""))
		if not path.is_empty():
			files.append(path)
	if files.is_empty():
		files.append("res://assets/cars/chevy-styleline-1950.car")
	var traffic := _CruiseTraffic.new()
	traffic.name = "Traffic"
	add_child(traffic)
	traffic.setup(track, avoid, _floor, files, with_police)


## The apron in front of a place. Local -Z of the building faces the street.
func _note_roam_front(place_id: String, root: Node3D) -> void:
	var facing := -root.global_transform.basis.z
	facing.y = 0.0
	if facing.length_squared() < 0.0001:
		facing = Vector3(0.0, 0.0, 1.0)
	else:
		facing = facing.normalized()
	var right := root.global_transform.basis.x
	right.y = 0.0
	if right.length_squared() < 0.0001:
		right = Vector3(1.0, 0.0, 0.0)
	else:
		right = right.normalized()
	var origin := root.global_position
	origin.y = 0.0
	_roam_places.append({
		"id": place_id,
		"origin": origin,
		"facing": facing,
		"right": right,
		"half_width": _front_half_width(place_id),
		"depth": _front_depth(place_id),
	})


func _front_half_width(place_id: String) -> float:
	match place_id:
		GameState.POI_GARAGE:
			return 6.2
		GameState.POI_DRIVE_IN:
			return 8.8
		GameState.POI_GAS_STATION:
			return 5.4
		_:
			return 6.5


func _front_depth(place_id: String) -> float:
	match place_id:
		GameState.POI_GARAGE:
			return 8.0
		GameState.POI_DRIVE_IN:
			return 6.3
		GameState.POI_GAS_STATION:
			return 5.6
		_:
			return 6.5


func _build_roam_car(track: Dictionary, from_poi: String) -> void:
	var spawn := _roam_spawn(track, from_poi)
	var body := CharacterBody3D.new()
	body.name = "PlayerCar"
	body.set_script(_PlayerCar)
	body.collision_layer = 2
	body.collision_mask = 1
	var pos: Vector3 = spawn["pos"]
	body.position = pos
	body.rotation.y = float(spawn["yaw"])
	var pivot := _CAR_SCENE.instantiate() as Node3D
	pivot.name = "CarPivot"
	pivot.position = Vector3(0.0, 0.0, 1.9)
	body.add_child(pivot)
	var shape := CollisionShape3D.new()
	shape.name = "CollisionShape3D"
	var box := BoxShape3D.new()
	box.size = Vector3(1.6, 0.5, 3.8)
	shape.shape = box
	shape.position = Vector3(0.0, 0.0, 1.9)
	body.add_child(shape)
	var sound := AudioStreamPlayer.new()
	sound.name = "EngineSound"
	sound.set_script(_EngineSound)
	body.add_child(sound)
	var cam := Camera3D.new()
	cam.name = "RaceCamera"
	cam.position = Vector3(0.0, 2.2, -8.5)
	cam.rotation_degrees = Vector3(-14.0, 180.0, 0.0)
	cam.current = true
	body.add_child(cam)
	var dyn := Node.new()
	dyn.name = "VehicleDynamics"
	dyn.set_script(_VehicleDynamics)
	body.add_child(dyn)
	add_child(body)
	_roam_car = body
	body.call(&"set_mark_paving", self)
	if from_poi == GameState.POI_HIGHWAY and GameState.roam_travel_speed > 0.0:
		body.call(&"set_initial_motion", GameState.roam_travel_speed, float(spawn["yaw"]), GameState.roam_travel_gear)
		GameState.roam_travel_speed = 0.0
		GameState.roam_travel_lane_offset = 0.0
		GameState.roam_travel_rel_yaw = 0.0
		GameState.roam_travel_gear = 0
	if _floor != null and pivot.has_method(&"align_wheels_to_floor"):
		pivot.call(&"align_wheels_to_floor", _floor)


## On the driveway, facing the street, and clear of the apron that opens the place just left.
## From the highway, the car rolls in past the guide sign toward town.
func _roam_spawn(track: Dictionary, from_poi: String) -> Dictionary:
	if from_poi == GameState.POI_HIGHWAY:
		return _roam_spawn_highway(track)
	var pois: Dictionary = track["pois"]
	var poi: Dictionary = pois.get(from_poi, {})
	if poi.is_empty():
		var order: Array = track["poi_order"]
		poi = pois[str(order[0])]
	var stop := TrackFile.world_position(poi)
	var join := TrackFile.world_position(track["nodes"][int(poi["at"])])
	var to_street := join - stop
	to_street.y = 0.0
	var gap := to_street.length()
	if gap < 0.5:
		to_street = Vector3(0.0, 0.0, 1.0)
		gap = 1.0
	else:
		to_street /= gap
	var along := clampf(gap * 0.35, _ROAM_CLEAR, maxf(gap - 4.0, _ROAM_CLEAR))
	var pos := stop + to_street * along
	pos.y = 0.35
	return {"pos": pos, "yaw": atan2(to_street.x, to_street.z)}


## Just beyond the guide sign on the highway, facing into town.
func _roam_spawn_highway(track: Dictionary) -> Dictionary:
	if _has_highway_sign:
		var into_town := -_highway_out_dir
		var in_right := Vector3.UP.cross(into_town).normalized()
		var road_yaw := atan2(into_town.x, into_town.z)
		var spawn_yaw := wrapf(road_yaw + GameState.roam_travel_rel_yaw, -PI, PI)
		var offset := in_right * GameState.roam_travel_lane_offset
		var pos := _highway_sign_at + _highway_out_dir * 12.0 + offset
		pos.y = 0.35
		return {"pos": pos, "yaw": spawn_yaw}
	var pois: Dictionary = track["pois"]
	var poi: Dictionary = pois.get(GameState.POI_HIGHWAY, {})
	if poi.is_empty():
		return {"pos": Vector3(0.0, 0.35, 0.0), "yaw": 0.0}
	var stop := TrackFile.world_position(poi)
	var join := TrackFile.world_position(track["nodes"][int(poi["at"])])
	var into_town := join - stop
	into_town.y = 0.0
	if into_town.length_squared() < 0.01:
		into_town = Vector3(0.0, 0.0, 1.0)
	else:
		into_town = into_town.normalized()
	var in_right := Vector3.UP.cross(into_town).normalized()
	var road_yaw := atan2(into_town.x, into_town.z)
	var spawn_yaw := wrapf(road_yaw + GameState.roam_travel_rel_yaw, -PI, PI)
	var offset := in_right * GameState.roam_travel_lane_offset
	var pos := stop + into_town * 8.0 + offset
	pos.y = 0.35
	return {"pos": pos, "yaw": spawn_yaw}


func _check_roam_arrival() -> void:
	if _roam_done or _roam_travel_out or _roam_car == null:
		return
	var here := _roam_center()
	if not _roam_home_clear and not _parked_at(_roam_home, here):
		_roam_home_clear = true
	if absf(float(_roam_car.call(&"get_forward_speed"))) > _ROAM_STOP:
		return
	var place := _roam_place_at(here)
	if place.is_empty() or (place == _roam_home and not _roam_home_clear):
		return
	_enter_roam_place(place)


## Past the St. Louis / California guide sign on the way out of town: fade and change cities.
func _check_roam_highway_travel() -> void:
	if _roam_done or _roam_travel_out or not _roam_behind_highway_sign():
		return
	_roam_travel_out = true
	if _roam_car != null:
		_roam_car.call(&"stop_mouse_driving")


## True when the car is on the highway beyond the guide sign, heading out of town.
func _roam_behind_highway_sign() -> bool:
	if not _has_highway_sign or _roam_car == null:
		return false
	var here := _roam_center()
	var rel := here - _highway_sign_at
	rel.y = 0.0
	var along := rel.dot(_highway_out_dir)
	if along < 1.5:
		return false
	var side := (rel - _highway_out_dir * along).length()
	if side > _highway_half_w + 2.0:
		return false
	var forward := _roam_car.global_transform.basis.z
	forward.y = 0.0
	if forward.length_squared() < 0.0001:
		return false
	forward = forward.normalized()
	return forward.dot(_highway_out_dir) > 0.15


func _finish_roam_travel() -> void:
	if _roam_done:
		return
	_roam_done = true
	set_process(false)
	set_process_unhandled_input(false)
	var travel_speed := 0.0
	var travel_lane_offset := 0.0
	var travel_rel_yaw := 0.0
	var travel_gear := 0
	if _roam_car != null:
		travel_speed = float(_roam_car.call(&"get_forward_speed"))
		travel_gear = int(_roam_car.call(&"get_gear_index"))
		if _has_highway_sign:
			var here := _roam_center()
			var rel := here - _highway_sign_at
			rel.y = 0.0
			var out_right := Vector3.UP.cross(_highway_out_dir).normalized()
			travel_lane_offset = clampf(rel.dot(out_right), -_highway_half_w, _highway_half_w)
			var car_yaw := _roam_car.rotation.y
			var road_yaw := atan2(_highway_out_dir.x, _highway_out_dir.z)
			travel_rel_yaw = clampf(angle_difference(road_yaw, car_yaw), -PI * 0.25, PI * 0.25)
		_roam_car.call(&"stop_mouse_driving")
		_roam_car.set_physics_process(false)
	GameState.set_music_dimmed(false)
	var dest := Locations.other(GameState.location)
	if dest.is_empty():
		return
	GameState.location = dest
	GameState.roam_travel_speed = maxf(travel_speed, 0.0)
	GameState.roam_travel_lane_offset = travel_lane_offset
	GameState.roam_travel_rel_yaw = travel_rel_yaw
	GameState.roam_travel_gear = travel_gear
	GameState.begin_roam(GameState.POI_HIGHWAY)


func _roam_center() -> Vector3:
	var pos := _roam_car.global_position if _roam_car.is_inside_tree() else _roam_car.position
	var fwd := _roam_car.global_transform.basis.z if _roam_car.is_inside_tree() else _roam_car.transform.basis.z
	var center := pos + fwd * _ROAM_NOSE
	center.y = 0.0
	return center


func _roam_place_at(here: Vector3) -> String:
	var best := ""
	var best_ahead := INF
	for spot: Dictionary in _roam_places:
		if not _point_in_front(spot, here):
			continue
		if _scene_for_roam(str(spot["id"])).is_empty():
			continue
		var origin: Vector3 = spot["origin"]
		var facing: Vector3 = spot["facing"]
		var ahead := Vector3(here.x - origin.x, 0.0, here.z - origin.z).dot(facing)
		if ahead >= best_ahead:
			continue
		best_ahead = ahead
		best = str(spot["id"])
	return best


func _parked_at(place_id: String, here: Vector3) -> bool:
	for spot: Dictionary in _roam_places:
		if str(spot["id"]) != place_id:
			continue
		return _point_in_front(spot, here)
	return false


## `ahead` runs from the front wall toward the street. The wall itself does not count.
func _point_in_front(spot: Dictionary, here: Vector3) -> bool:
	var origin: Vector3 = spot["origin"]
	var facing: Vector3 = spot["facing"]
	var right: Vector3 = spot["right"]
	var rel := Vector3(here.x - origin.x, 0.0, here.z - origin.z)
	var side := rel.dot(right)
	var ahead := rel.dot(facing)
	if absf(side) > float(spot["half_width"]):
		return false
	return ahead >= 0.4 and ahead <= float(spot["depth"])


func _enter_roam_place(place_id: String) -> void:
	var scene := _scene_for_roam(place_id)
	if scene.is_empty() or _roam_done:
		return
	_roam_done = true
	set_process(false)
	if _roam_car != null:
		_roam_car.call(&"stop_mouse_driving")
		_roam_car.set_physics_process(false)
	GameState.set_music_dimmed(false)
	GameState.roam_from_poi = ""
	if place_id == GameState.POI_GARAGE:
		GameState.drive_into_garage = true
	GameState.current_scene_path = scene
	get_tree().change_scene_to_file(scene)


func _scene_for_roam(place_id: String) -> String:
	if place_id == GameState.POI_GARAGE:
		return GameState.scene_garage()
	if place_id == GameState.POI_DRIVE_IN:
		return GameState.scene_drive_in()
	if place_id == GameState.POI_GAS_STATION:
		return GameState.scene_gas_station()
	if place_id == GameState.POI_ROYAL_RODS:
		return GameState.scene_royal_rods()
	if place_id == GameState.POI_ARCHWAY_SPEED:
		return GameState.scene_archway_speed()
	return ""


func _ensure_ui_layer() -> CanvasLayer:
	if _ui_layer == null:
		_ui_layer = CanvasLayer.new()
		_ui_layer.name = "CruiseUI"
		_ui_layer.layer = 10
		add_child(_ui_layer)
	return _ui_layer


func _add_rear_mirror(car: Node3D) -> void:
	if car == null:
		return
	var layer := _ensure_ui_layer()
	var mirror: Control = _RearMirror.build_housing(car)
	_rear_mirror = mirror
	layer.add_child(mirror)
	layer.move_child(mirror, 0)


## The race cluster while the player is driving. A scripted cruise stays clear.
func _build_hud(track: Dictionary) -> void:
	var layer := _ensure_ui_layer()
	var panel := PanelContainer.new()
	panel.name = "Panel"
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.offset_left = -332.0
	panel.offset_top = 12.0
	panel.offset_right = -12.0
	panel.offset_bottom = 348.0
	panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	layer.add_child(panel)
	var margin := MarginContainer.new()
	margin.name = "Margin"
	margin.add_theme_constant_override(&"margin_left", 12)
	margin.add_theme_constant_override(&"margin_top", 12)
	margin.add_theme_constant_override(&"margin_right", 12)
	margin.add_theme_constant_override(&"margin_bottom", 12)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.name = "VBox"
	box.add_theme_constant_override(&"separation", 6)
	margin.add_child(box)
	_hud_speed = _hud_line("Speed: 0 km/h")
	_hud_speed.name = "SpeedLabel"
	_hud_gear = _hud_line("Gear: —")
	_hud_gear.name = "GearLabel"
	_hud_damage = _hud_line("Damage: 0%")
	_hud_damage.name = "DamageLabel"
	_hud_heat = _hud_line("Heat: 0%")
	_hud_heat.name = "HeatLabel"
	_hud_hint = _hud_line(_drive_hint())
	_hud_hint.name = "HintLabel"
	_hud_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_hud_hint.custom_minimum_size = Vector2(280.0, 0.0)
	box.add_child(_hud_speed)
	box.add_child(_hud_gear)
	box.add_child(_hud_damage)
	box.add_child(_hud_heat)
	box.add_child(_hud_hint)
	var meter := Control.new()
	meter.name = "RpmMeter"
	meter.set_script(_RpmMeter)
	meter.anchor_left = 0.5
	meter.anchor_right = 0.5
	meter.anchor_top = 1.0
	meter.anchor_bottom = 1.0
	meter.offset_left = -180.0
	meter.offset_top = -196.0
	meter.offset_right = 180.0
	meter.offset_bottom = -16.0
	meter.grow_horizontal = Control.GROW_DIRECTION_BOTH
	meter.grow_vertical = Control.GROW_DIRECTION_BEGIN
	meter.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(meter)
	_rpm_meter = meter
	var touch := Control.new()
	touch.name = "MobileControls"
	touch.set_script(_TouchControls)
	layer.add_child(touch)
	_DrivingHud.apply(panel, meter)
	_touch = touch
	_minimap = Control.new()
	_minimap.name = "Minimap"
	_minimap.set_script(_CruiseMinimap)
	_minimap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_minimap.z_index = 1
	_minimap.call(&"set_track", track)
	layer.add_child(_minimap)
	_layout_minimap()
	get_viewport().size_changed.connect(_layout_minimap)
	_track_pois = track.get("pois", {})
	_track_poi_order = track.get("poi_order", [])
	_build_destination_ui(layer)
	if _direction_arrow == null or not is_instance_valid(_direction_arrow):
		_direction_arrow = _DirectionArrow.new()
		layer.add_child(_direction_arrow)
		_direction_arrow.call(&"set_destination", _destination_poi)


func _update_minimap_police() -> void:
	if _minimap == null or not _minimap.has_method(&"set_police_markers"):
		return
	var traffic := get_node_or_null("Traffic")
	var markers: Array = []
	if traffic != null and traffic.has_method(&"police_markers"):
		markers = traffic.call(&"police_markers")
	_minimap.call(&"set_police_markers", markers)


func _layout_minimap() -> void:
	if _minimap == null:
		return
	var vp := get_viewport()
	var viewport_size := vp.get_visible_rect().size if vp != null else Vector2(1280.0, 720.0)
	var mobile := OS.has_feature("mobile") or viewport_size.x <= 900.0 or viewport_size.x < viewport_size.y
	var base_map_size := 128.0 if mobile else 156.0
	var bottom_margin := 212.0 if mobile else 16.0
	var multiplier := 1.0
	match _minimap_scale_step:
		1:
			multiplier = 2.0
		2:
			multiplier = 3.0
	var map_size := base_map_size * multiplier
	_minimap.anchor_left = 1.0
	_minimap.anchor_right = 1.0
	_minimap.anchor_top = 1.0
	_minimap.anchor_bottom = 1.0
	_minimap.offset_left = -map_size - 16.0
	_minimap.offset_right = -16.0
	_minimap.offset_top = -bottom_margin - map_size
	_minimap.offset_bottom = -bottom_margin
	_minimap.size = Vector2(map_size, map_size)
	_minimap.queue_redraw()
	_layout_destination_toast()


func is_minimap_enlarged() -> bool:
	return _minimap_scale_step > 0


func get_minimap_scale_step() -> int:
	return _minimap_scale_step


func toggle_minimap_enlarged() -> void:
	_minimap_scale_step = (_minimap_scale_step + 1) % 3
	GameState.minimap_scale_step = _minimap_scale_step
	_layout_minimap()


const _DEST_MENU_REST_LEFT := -48.0
const _DEST_MENU_REST_RIGHT := -14.0
const _DEST_PANEL_WIDTH := 216.0
const _DEST_PANEL_MARGIN_RIGHT := 14.0
const _DEST_SLIDE_DURATION := 0.22


func _build_destination_ui(layer: CanvasLayer) -> void:
	_build_destination_toast(layer)
	if _dest_menu_btn != null:
		return

	var btn := Button.new()
	btn.name = "DestinationMenuButton"
	btn.anchor_left = 1.0
	btn.anchor_right = 1.0
	btn.anchor_top = 0.5
	btn.anchor_bottom = 0.5
	btn.offset_left = _DEST_MENU_REST_LEFT
	btn.offset_right = _DEST_MENU_REST_RIGHT
	btn.offset_top = -17.0
	btn.offset_bottom = 17.0
	btn.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	btn.grow_vertical = Control.GROW_DIRECTION_BOTH
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	btn.tooltip_text = "Select Destination (P)"
	btn.z_index = 2

	var normal_sb := StyleBoxFlat.new()
	normal_sb.bg_color = Color(0.1, 0.12, 0.15, 0.6)
	normal_sb.set_corner_radius_all(6)
	normal_sb.border_color = Color(0.6, 0.65, 0.7, 0.35)
	normal_sb.set_border_width_all(1)

	var hover_sb := StyleBoxFlat.new()
	hover_sb.bg_color = Color(0.2, 0.24, 0.3, 0.8)
	hover_sb.set_corner_radius_all(6)
	hover_sb.border_color = Color(0.8, 0.85, 0.9, 0.6)
	hover_sb.set_border_width_all(1)

	var pressed_sb := StyleBoxFlat.new()
	pressed_sb.bg_color = Color(0.06, 0.08, 0.1, 0.9)
	pressed_sb.set_corner_radius_all(6)
	pressed_sb.border_color = Color(1.0, 0.9, 0.3, 0.8)
	pressed_sb.set_border_width_all(1)

	var empty_sb := StyleBoxEmpty.new()

	btn.add_theme_stylebox_override(&"normal", normal_sb)
	btn.add_theme_stylebox_override(&"hover", hover_sb)
	btn.add_theme_stylebox_override(&"pressed", pressed_sb)
	btn.add_theme_stylebox_override(&"focus", empty_sb)

	btn.draw.connect(_draw_menu_stripes.bind(btn))
	btn.mouse_entered.connect(btn.queue_redraw)
	btn.mouse_exited.connect(btn.queue_redraw)
	btn.pressed.connect(toggle_destination_selector)

	layer.add_child(btn)
	_dest_menu_btn = btn


func _draw_menu_stripes(btn: Button) -> void:
	var sz := btn.size
	var stripe_w := 3.0
	var stripe_h := 16.0
	var gap := 3.5
	var total_w := 3.0 * stripe_w + 2.0 * gap
	var start_x := (sz.x - total_w) * 0.5
	var top_y := (sz.y - stripe_h) * 0.5
	var color := Color(1.0, 1.0, 1.0, 0.95) if btn.is_hovered() else Color(0.85, 0.88, 0.92, 0.8)
	for i: int in 3:
		var rx := start_x + float(i) * (stripe_w + gap)
		btn.draw_rect(Rect2(rx, top_y, stripe_w, stripe_h), color, true)


func toggle_destination_selector() -> void:
	if not _roaming or _wrecked or _towed or _finished:
		return
	if _dest_selector_open:
		_set_dest_selector_visible(false)
	else:
		_open_destination_selector()


func _open_destination_selector() -> void:
	var layer := _ensure_ui_layer()
	if _dest_selector == null:
		_build_destination_selector_panel(layer)
	_update_destination_selector_items()
	_set_dest_selector_visible(true)


func _build_destination_selector_panel(layer: CanvasLayer) -> void:
	var panel := PanelContainer.new()
	panel.name = "DestinationSelector"
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.anchor_top = 0.5
	panel.anchor_bottom = 0.5
	panel.offset_left = 0.0
	panel.offset_right = _DEST_PANEL_WIDTH
	panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	panel.z_index = 3
	panel.visible = false

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.08, 0.09, 0.12, 0.92)
	style.set_corner_radius_all(8)
	style.border_color = Color(0.4, 0.45, 0.5, 0.75)
	style.set_border_width_all(1)
	style.content_margin_left = 12
	style.content_margin_top = 10
	style.content_margin_right = 12
	style.content_margin_bottom = 10
	panel.add_theme_stylebox_override(&"panel", style)

	var vbox := VBoxContainer.new()
	vbox.name = "VBox"
	vbox.add_theme_constant_override(&"separation", 6)
	panel.add_child(vbox)

	var header := HBoxContainer.new()
	header.name = "Header"
	var title := Label.new()
	title.text = "DESTINATIONS"
	title.name = "Title"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override(&"font_size", 13)
	title.add_theme_color_override(&"font_color", Color(0.9, 0.92, 0.95, 1.0))
	header.add_child(title)

	var close_btn := Button.new()
	close_btn.name = "CloseBtn"
	close_btn.text = "✕"
	close_btn.flat = true
	close_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	close_btn.pressed.connect(func() -> void: _set_dest_selector_visible(false))
	header.add_child(close_btn)
	vbox.add_child(header)

	var sep := HSeparator.new()
	vbox.add_child(sep)

	var items_box := VBoxContainer.new()
	items_box.name = "ItemsBox"
	items_box.add_theme_constant_override(&"separation", 4)
	vbox.add_child(items_box)

	layer.add_child(panel)
	_dest_selector = panel


func _update_destination_selector_items() -> void:
	if _dest_selector == null:
		return
	var items_box := _dest_selector.get_node_or_null("VBox/ItemsBox") as VBoxContainer
	if items_box == null:
		return
	for child: Node in items_box.get_children():
		child.queue_free()

	var places: Array[Dictionary] = _get_map_places()
	for place: Dictionary in places:
		var pid := str(place["id"])
		var pname := str(place["name"])
		var pcolor: Color = place["color"]
		var is_selected := pid == _destination_poi

		var btn := Button.new()
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		btn.custom_minimum_size = Vector2(0.0, 28.0)
		btn.text = "  %s%s" % [pname, "  ✓" if is_selected else ""]

		var img := Image.create(12, 12, false, Image.FORMAT_RGBA8)
		img.fill(Color(0.05, 0.06, 0.08, 1.0))
		for y: int in range(1, 11):
			for x: int in range(1, 11):
				img.set_pixel(x, y, pcolor)
		btn.icon = ImageTexture.create_from_image(img)

		if is_selected:
			var sel_sb := StyleBoxFlat.new()
			sel_sb.bg_color = Color(0.2, 0.26, 0.35, 0.85)
			sel_sb.set_corner_radius_all(4)
			sel_sb.border_color = Color(1.0, 0.9, 0.3, 0.9)
			sel_sb.set_border_width_all(1)
			btn.add_theme_stylebox_override(&"normal", sel_sb)

		btn.pressed.connect(func() -> void:
			if _destination_poi == pid:
				set_destination("")
			else:
				set_destination(pid)
			_set_dest_selector_visible(false)
		)
		items_box.add_child(btn)

	if not _destination_poi.is_empty():
		var clear_sep := HSeparator.new()
		items_box.add_child(clear_sep)
		var clear_btn := Button.new()
		clear_btn.text = "Clear Destination"
		clear_btn.alignment = HORIZONTAL_ALIGNMENT_CENTER
		clear_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		clear_btn.custom_minimum_size = Vector2(0.0, 26.0)
		clear_btn.pressed.connect(func() -> void:
			set_destination("")
			_set_dest_selector_visible(false)
		)
		items_box.add_child(clear_btn)


func _get_map_places() -> Array[Dictionary]:
	var places: Array[Dictionary] = []
	var seen := {}
	var poi_color_map := {
		"garage": Color(0.32, 0.76, 1.0, 1.0),
		"drive-in": Color(1.0, 0.38, 0.31, 1.0),
		"gas-station": Color(1.0, 0.78, 0.25, 1.0),
		"royal-rods": Color(0.54, 0.9, 0.48, 1.0),
		"archway-speed": Color(0.28, 0.48, 0.86, 1.0),
		"highway": Color(0.85, 0.85, 0.9, 1.0),
	}
	for pid: Variant in _track_poi_order:
		var id_str := str(pid)
		if seen.has(id_str):
			continue
		seen[id_str] = true
		var poi: Dictionary = _track_pois.get(id_str, {})
		var place_name := str(poi.get("name", id_str.capitalize()))
		places.append({
			"id": id_str,
			"name": place_name,
			"color": poi_color_map.get(id_str, Color(0.9, 0.9, 0.9, 1.0)),
		})
	for id_str: String in _track_pois:
		if seen.has(id_str):
			continue
		seen[id_str] = true
		var poi: Dictionary = _track_pois[id_str]
		var place_name := str(poi.get("name", id_str.capitalize()))
		places.append({
			"id": id_str,
			"name": place_name,
			"color": poi_color_map.get(id_str, Color(0.9, 0.9, 0.9, 1.0)),
		})
	return places


func _set_dest_selector_visible(is_vis: bool, animate: bool = true) -> void:
	_dest_selector_open = is_vis
	if _dest_selector == null:
		return
	if _dest_anim_tween != null and _dest_anim_tween.is_valid():
		_dest_anim_tween.kill()
		_dest_anim_tween = null

	var panel_shown_right := -_DEST_PANEL_MARGIN_RIGHT
	var panel_shown_left := panel_shown_right - _DEST_PANEL_WIDTH
	var panel_hidden_left := 0.0
	var panel_hidden_right := _DEST_PANEL_WIDTH

	var btn_shift := _DEST_PANEL_WIDTH + 8.0
	var btn_shown_left := _DEST_MENU_REST_LEFT - btn_shift
	var btn_shown_right := _DEST_MENU_REST_RIGHT - btn_shift
	var btn_hidden_left := _DEST_MENU_REST_LEFT
	var btn_hidden_right := _DEST_MENU_REST_RIGHT

	if is_vis:
		_dest_selector.visible = true
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		if not animate or not is_inside_tree():
			_dest_selector.offset_left = panel_shown_left
			_dest_selector.offset_right = panel_shown_right
			if _dest_menu_btn != null:
				_dest_menu_btn.offset_left = btn_shown_left
				_dest_menu_btn.offset_right = btn_shown_right
			return
		var tween := create_tween()
		tween.set_parallel(true)
		tween.set_trans(Tween.TRANS_QUAD)
		tween.set_ease(Tween.EASE_OUT)
		tween.tween_property(_dest_selector, "offset_left", panel_shown_left, _DEST_SLIDE_DURATION)
		tween.tween_property(_dest_selector, "offset_right", panel_shown_right, _DEST_SLIDE_DURATION)
		if _dest_menu_btn != null:
			tween.tween_property(_dest_menu_btn, "offset_left", btn_shown_left, _DEST_SLIDE_DURATION)
			tween.tween_property(_dest_menu_btn, "offset_right", btn_shown_right, _DEST_SLIDE_DURATION)
		_dest_anim_tween = tween
	else:
		if not animate or not is_inside_tree():
			_dest_selector.visible = false
			_dest_selector.offset_left = panel_hidden_left
			_dest_selector.offset_right = panel_hidden_right
			if _dest_menu_btn != null:
				_dest_menu_btn.offset_left = btn_hidden_left
				_dest_menu_btn.offset_right = btn_hidden_right
			return
		var tween := create_tween()
		tween.set_parallel(true)
		tween.set_trans(Tween.TRANS_QUAD)
		tween.set_ease(Tween.EASE_IN)
		tween.tween_property(_dest_selector, "offset_left", panel_hidden_left, _DEST_SLIDE_DURATION)
		tween.tween_property(_dest_selector, "offset_right", panel_hidden_right, _DEST_SLIDE_DURATION)
		if _dest_menu_btn != null:
			tween.tween_property(_dest_menu_btn, "offset_left", btn_hidden_left, _DEST_SLIDE_DURATION)
			tween.tween_property(_dest_menu_btn, "offset_right", btn_hidden_right, _DEST_SLIDE_DURATION)
		tween.chain().tween_callback(func() -> void:
			if not _dest_selector_open and _dest_selector != null:
				_dest_selector.visible = false
		)
		_dest_anim_tween = tween


func is_destination_selector_open() -> bool:
	return _dest_selector_open


func get_destination_display_name(poi_id: String) -> String:
	if poi_id.is_empty():
		return ""
	if _track_pois.has(poi_id):
		var poi: Dictionary = _track_pois[poi_id]
		if poi.has("name"):
			return str(poi["name"])
		if poi.has("label"):
			return str(poi["label"])
	match poi_id:
		GameState.POI_GARAGE:
			return "Garage"
		GameState.POI_DRIVE_IN:
			return "Drive-in"
		GameState.POI_GAS_STATION:
			return "Gas Station"
		GameState.POI_ROYAL_RODS:
			return "Royal Rods"
		GameState.POI_ARCHWAY_SPEED:
			return "Archway Speed"
		GameState.POI_HIGHWAY:
			return "Highway"
	return poi_id.capitalize()


func _build_destination_toast(layer: CanvasLayer = null) -> void:
	if _dest_toast != null and is_instance_valid(_dest_toast):
		return
	var target_layer: CanvasLayer = layer if layer != null else _ensure_ui_layer()
	if target_layer == null:
		return

	var toast := PanelContainer.new()
	toast.name = "DestinationToast"
	toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
	toast.z_index = 3
	toast.visible = false
	toast.modulate.a = 0.0

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.0, 0.0, 0.0, 0.0)
	style.border_color = Color(0.0, 0.0, 0.0, 0.0)
	style.set_border_width_all(1)
	style.set_corner_radius_all(6)
	style.content_margin_left = 12.0
	style.content_margin_right = 12.0
	style.content_margin_top = 4.0
	style.content_margin_bottom = 4.0
	toast.add_theme_stylebox_override(&"panel", style)

	var vbox := VBoxContainer.new()
	vbox.name = "VBox"
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_theme_constant_override(&"separation", 1)

	var name_label := Label.new()
	name_label.name = "DestLabel"
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.add_theme_font_size_override(&"font_size", 30)
	name_label.add_theme_color_override(&"font_color", Color(1.0, 1.0, 1.0, 1.0))
	vbox.add_child(name_label)

	toast.add_child(vbox)
	target_layer.add_child(toast)

	_dest_toast = toast
	_dest_toast_label = name_label
	_layout_destination_toast()


func _layout_destination_toast() -> void:
	if _dest_toast == null or not is_instance_valid(_dest_toast):
		return
	var vp := get_viewport()
	var viewport_size: Vector2 = vp.get_visible_rect().size if vp != null else Vector2(1280.0, 720.0)
	var mobile: bool = OS.has_feature("mobile") or viewport_size.x <= 900.0 or viewport_size.x < viewport_size.y
	var base_map_size: float = 128.0 if mobile else 156.0
	var bottom_margin: float = 212.0 if mobile else 16.0
	var multiplier: float = 1.0
	match _minimap_scale_step:
		1:
			multiplier = 2.0
		2:
			multiplier = 3.0
	var map_size: float = base_map_size * multiplier

	var map_top_y: float
	var map_center_x: float
	if _minimap != null and is_instance_valid(_minimap):
		map_top_y = _minimap.offset_top
		map_center_x = (_minimap.offset_left + _minimap.offset_right) * 0.5
	else:
		map_top_y = -bottom_margin - map_size
		map_center_x = -16.0 - map_size * 0.5

	var text_w: float = 0.0
	if _dest_toast_label != null and is_instance_valid(_dest_toast_label):
		text_w = _dest_toast_label.get_minimum_size().x
	var toast_min: Vector2 = _dest_toast.get_combined_minimum_size()
	var toast_w: float = maxf(maxf(120.0, toast_min.x), text_w + 28.0)
	var toast_h: float = maxf(32.0, toast_min.y)

	_dest_toast.anchor_left = 1.0
	_dest_toast.anchor_right = 1.0
	_dest_toast.anchor_top = 1.0
	_dest_toast.anchor_bottom = 1.0
	_dest_toast.offset_left = map_center_x - toast_w * 0.5
	_dest_toast.offset_right = map_center_x + toast_w * 0.5
	_dest_toast.offset_top = map_top_y - 8.0 - toast_h
	_dest_toast.offset_bottom = map_top_y - 8.0


func _show_destination_toast(poi_id: String) -> void:
	if _dest_toast_tween != null and _dest_toast_tween.is_valid():
		_dest_toast_tween.kill()
		_dest_toast_tween = null

	if poi_id.is_empty():
		if _dest_toast != null and is_instance_valid(_dest_toast):
			_dest_toast.visible = false
			_dest_toast.modulate.a = 0.0
		return

	if _dest_toast == null or not is_instance_valid(_dest_toast):
		_build_destination_toast()

	if _dest_toast == null or not is_instance_valid(_dest_toast):
		return

	var display_name := get_destination_display_name(poi_id)
	if _dest_toast_label != null and is_instance_valid(_dest_toast_label):
		_dest_toast_label.text = display_name

	_layout_destination_toast()
	_dest_toast.modulate.a = 1.0
	_dest_toast.visible = true

	var tween_node: Node = null
	if is_inside_tree():
		tween_node = self
	elif _dest_toast.is_inside_tree():
		tween_node = _dest_toast

	if tween_node != null:
		var tween := tween_node.create_tween()
		tween.tween_interval(3.0)
		tween.tween_property(_dest_toast, "modulate:a", 0.0, 0.6)
		tween.tween_callback(func() -> void:
			if is_instance_valid(_dest_toast):
				_dest_toast.visible = false
		)
		_dest_toast_tween = tween


func get_destination_toast() -> Control:
	return _dest_toast


func get_destination_toast_label() -> Label:
	return _dest_toast_label


func get_destination_toast_tween() -> Tween:
	return _dest_toast_tween


func set_destination(poi_id: String) -> void:
	_destination_poi = poi_id
	if _minimap != null:
		if _roam_car != null:
			var car_pos := _roam_car.global_position if _roam_car.is_inside_tree() else _roam_car.position
			var car_rot_y := _roam_car.rotation.y
			_minimap.call(&"set_view", car_pos, car_rot_y)
		_minimap.call(&"set_destination_poi", poi_id)
	if _direction_arrow != null:
		_direction_arrow.call(&"set_destination", poi_id)
	if _dest_selector_open:
		_update_destination_selector_items()
	if _destination_poi.is_empty():
		_set_turn_indicators(false, false)
	else:
		_update_turn_indicators()
	_show_destination_toast(_destination_poi)


func get_direction_arrow() -> Control:
	return _direction_arrow


func get_destination() -> String:
	return _destination_poi


func _destination_target_position() -> Vector3:
	if _destination_poi.is_empty():
		return Vector3.ZERO
	if _destination_poi == GameState.POI_HIGHWAY and _has_highway_sign:
		return _highway_sign_at
	for spot: Dictionary in _roam_places:
		if str(spot.get("id", "")) == _destination_poi:
			return spot.get("origin", Vector3.ZERO)
	if _track_pois.has(_destination_poi):
		return TrackFile.world_position(_track_pois[_destination_poi])
	return Vector3.ZERO


func _update_direction_arrow(delta: float) -> void:
	if _direction_arrow == null or not is_instance_valid(_direction_arrow):
		return
	if not GameState.nav_destination_arrow or _destination_poi.is_empty():
		_direction_arrow.visible = false
		return
	var target_pos := _destination_target_position()
	var car_pos: Vector3 = _roam_center()
	var cam: Camera3D = get_viewport().get_camera_3d() if get_viewport() != null else null
	if cam == null and _roam_car != null:
		cam = _roam_car.get_node_or_null("RaceCamera") as Camera3D
	if cam != null and is_instance_valid(cam):
		_direction_arrow.call(&"update_target", car_pos, target_pos, cam, delta)
	elif _roam_car != null:
		var car_fwd: Vector3 = _roam_car.global_transform.basis.z
		car_fwd.y = 0.0
		if car_fwd.length_squared() > 0.0001:
			car_fwd = car_fwd.normalized()
		else:
			car_fwd = Vector3.MODEL_FRONT
		var car_rgt := car_fwd.cross(Vector3.UP).normalized()
		_direction_arrow.call(&"update_with_vectors", car_pos, target_pos, car_fwd, car_rgt, delta)


func _set_turn_indicators(left_on: bool, right_on: bool) -> void:
	if _rear_mirror != null and is_instance_valid(_rear_mirror):
		_RearMirror.set_indicators_on_housing(_rear_mirror, left_on, right_on)
	if _roam_car != null and is_instance_valid(_roam_car):
		if _roam_car.has_method(&"set_turn_indicators"):
			_roam_car.call(&"set_turn_indicators", left_on, right_on)
		var car_pivot := _roam_car.get_node_or_null("CarPivot")
		if car_pivot != null and car_pivot.has_method(&"set_turn_indicators"):
			car_pivot.call(&"set_turn_indicators", left_on, right_on)
	if _car != null and is_instance_valid(_car):
		var car_pivot := _car.get_node_or_null("CarPivot")
		if car_pivot != null and car_pivot.has_method(&"set_turn_indicators"):
			car_pivot.call(&"set_turn_indicators", left_on, right_on)


func _update_turn_indicators() -> void:
	if not GameState.nav_auto_indicators or _destination_poi.is_empty() or _roam_car == null or _minimap == null:
		_set_turn_indicators(false, false)
		return

	var route: PackedVector2Array = _minimap.call(&"get_route_world_points")
	if route.size() < 2:
		# Destination is active but no turns / directly at target
		_set_turn_indicators(false, false)
		return

	var car_pos_3d: Vector3 = _roam_center()
	var car_pos := Vector2(car_pos_3d.x, car_pos_3d.z)
	var car_fwd_3d: Vector3 = _roam_car.global_transform.basis.z if _roam_car.is_inside_tree() else _roam_car.transform.basis.z
	var car_fwd := Vector2(car_fwd_3d.x, car_fwd_3d.z)
	if car_fwd.length_squared() > 0.0001:
		car_fwd = car_fwd.normalized()
	else:
		car_fwd = Vector2(0.0, 1.0)
	var car_rgt := Vector2(-car_fwd.y, car_fwd.x)

	# Scan route vertices to detect upcoming turn along route (about 25 meters before turn)
	var left_turn := false
	var right_turn := false
	const TURN_LOOKAHEAD_DIST := 25.0

	for i: int in range(1, route.size() - 1):
		var corner: Vector2 = route[i]
		var d_to_corner: float = car_pos.distance_to(corner)
		if d_to_corner > TURN_LOOKAHEAD_DIST:
			continue
		var to_corner: Vector2 = (corner - car_pos).normalized()
		# Corner must be roughly in front of car
		if to_corner.dot(car_fwd) < 0.15:
			continue
		var v_in: Vector2 = (corner - route[i - 1]).normalized()
		var v_out: Vector2 = (route[i + 1] - corner).normalized()
		var cross_val: float = v_in.x * v_out.y - v_in.y * v_out.x
		var dot_val: float = v_in.dot(v_out)
		# A turn exists when incoming and outgoing road segments bend significantly
		if absf(cross_val) > 0.35 and dot_val < 0.85:
			var turn_dot: float = v_out.dot(car_rgt)
			if turn_dot > 0.15:
				right_turn = true
				break
			elif turn_dot < -0.15:
				left_turn = true
				break

	# If no specific upcoming corner is within 25m along a multi-segment route,
	# but destination is selected, check if heading differs from general route direction
	if not left_turn and not right_turn:
		# Check next immediate target point on route if within 25m
		var target_pt: Vector2 = route[1]
		var to_target: Vector2 = (target_pt - car_pos).normalized()
		var side_dot: float = to_target.dot(car_rgt)
		var fwd_dot: float = to_target.dot(car_fwd)
		if fwd_dot > 0.2 and absf(side_dot) > 0.35 and car_pos.distance_to(target_pt) <= TURN_LOOKAHEAD_DIST:
			if side_dot > 0.0:
				right_turn = true
			else:
				left_turn = true

	_set_turn_indicators(left_turn, right_turn)


func cycle_destination_previous() -> void:
	var places: Array[Dictionary] = _get_map_places()
	if places.is_empty():
		set_destination("")
		return
	var current_idx := -1
	for i: int in places.size():
		if str(places[i]["id"]) == _destination_poi:
			current_idx = i
			break
	if current_idx == -1:
		# When no selection is active and user presses [, last selection is active
		set_destination(str(places[places.size() - 1]["id"]))
	elif current_idx == 0:
		# When 1st is selected and user presses [, then no selection is active
		set_destination("")
	else:
		set_destination(str(places[current_idx - 1]["id"]))


func cycle_destination_next() -> void:
	var places: Array[Dictionary] = _get_map_places()
	if places.is_empty():
		set_destination("")
		return
	var current_idx := -1
	for i: int in places.size():
		if str(places[i]["id"]) == _destination_poi:
			current_idx = i
			break
	if current_idx == -1:
		# When no selection is active and user presses ], first selection is active
		set_destination(str(places[0]["id"]))
	elif current_idx == places.size() - 1:
		# When last entry is selected and user presses ], then no selection is active
		set_destination("")
	else:
		set_destination(str(places[current_idx + 1]["id"]))


func _hud_line(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


func _drive_hint() -> String:
	var automatic := bool(GameState.get_equipped_gearbox().get("automatic", false))
	return _Controller.driving_hint(automatic, not automatic and not GameState.auto_clutch) + "\nStop in front of a place to go in"


func _update_hud() -> void:
	if _hud_speed == null:
		return
	if _roaming and _roam_car != null and _roam_car.has_method(&"get_forward_speed"):
		var speed := absf(float(_roam_car.call(&"get_forward_speed")))
		_hud_speed.text = "Speed: %s" % GameState.speed_text(speed * 3.6)
		_hud_gear.text = "Gear: %s" % str(_roam_car.call(&"get_gear_label"))
		_hud_damage.text = "Damage: %d%%" % roundi(float(_roam_car.call(&"damage_amount")) * 100.0)
		var traffic := get_node_or_null("Traffic")
		if _hud_heat != null and traffic != null and traffic.has_method(&"heat_text"):
			_hud_heat.text = str(traffic.call(&"heat_text"))
			var hot := traffic.has_method(&"heat_amount") and float(traffic.call(&"heat_amount")) > 0.0
			if hot:
				_hud_heat.add_theme_color_override(&"font_color", Color(0.86, 0.24, 0.16))
			else:
				_hud_heat.remove_theme_color_override(&"font_color")
		if _rpm_meter != null and _rpm_meter.has_method(&"set_reading"):
			var in_cockpit := _roam_car.has_method(&"is_cockpit_camera") and bool(_roam_car.call(&"is_cockpit_camera"))
			_rpm_meter.visible = GameState.hud_shows(_DrivingHud.RPM) and not in_cockpit
			if _rpm_meter.visible:
				var short_gear := str(_roam_car.call(&"get_short_gear_label")) if _roam_car.has_method(&"get_short_gear_label") else str(_roam_car.call(&"get_gear_label"))
				_rpm_meter.call(
					&"set_reading",
					float(_roam_car.call(&"get_rpm")),
					float(_roam_car.call(&"get_rpm_shift_start")),
					float(_roam_car.call(&"get_rpm_redline")),
					float(_roam_car.call(&"get_rpm_critical")),
					bool(_roam_car.call(&"is_engine_blown")),
					speed * 3.6,
					short_gear,
					GameState.imperial_units
				)
		return


func _check_roam_wreck() -> bool:
	if _wrecked or _roam_done or _roam_car == null:
		return _wrecked
	if not _roam_car.has_method(&"is_wrecked") or not bool(_roam_car.call(&"is_wrecked")):
		return false
	_wrecked = true
	_roam_done = true
	_roam_car.call(&"stop_mouse_driving")
	_roam_car.set_physics_process(false)
	var engine := _roam_car.get_node_or_null("EngineSound") as AudioStreamPlayer
	if engine != null:
		engine.stop()
	GameState.set_music_dimmed(false)
	GameState.wreck_active_car()
	_fade = 1.0
	_paint_fade()
	_screen_message("Lucky you weren't killed, 'cause the car is totaled.", "WreckLabel")
	return true


func _poll_police() -> void:
	var traffic := get_node_or_null("Traffic")
	if traffic == null or _roam_car == null:
		return
	var harm := float(_roam_car.get("reported_hit"))
	if harm > 0.0:
		_roam_car.set("reported_hit", 0.0)
		if traffic.has_method(&"note_player_harm"):
			traffic.call(&"note_player_harm", harm, _roam_center())
	if _cite_phase > 0 or not traffic.has_method(&"take_stop"):
		return
	var stop: Dictionary = traffic.call(&"take_stop", GameState.money)
	if stop.is_empty():
		return
	GameState.money -= int(stop["paid"])
	if traffic.has_method(&"halt_police"):
		traffic.call(&"halt_police", true)
	if bool(stop["broke"]):
		_begin_jail()
		return
	_cite_fine = int(stop["amount"])
	_cite_speed = float(stop["speed"])
	_cite_crash = bool(stop["crash"])
	_cite_phase = 1
	if _roam_car.has_method(&"cite"):
		_roam_car.call(&"cite")
	var cop: Node3D = null
	if traffic.has_method(&"nearest_cop"):
		cop = traffic.call(&"nearest_cop")
	_show_ticket(cop)


## The cop's line. It stays until a key, which opens the paper.
func _show_ticket(cop: Node3D) -> void:
	if _ticket_bubble != null:
		_ticket_bubble.queue_free()
	var bubble := _SpeechBubble.instantiate() as Control
	bubble.name = "TicketBubble"
	var line := "You crossed the line pal, it'll be %d bucks of fine" % _cite_fine
	bubble.call(&"set_line", line, Vector2(760, 56), 26)
	var cam := get_viewport().get_camera_3d()
	var anchor: Node3D = cop
	if cop != null:
		var roof := cop.get_node_or_null("RoofLight") as Node3D
		if roof != null:
			anchor = roof
	if cam != null and anchor != null:
		bubble.call(&"follow_node", cam, anchor, Vector3(0.0, 0.55, 0.0))
	else:
		bubble.call(&"show_centered")
	_ensure_ui_layer().add_child(bubble)
	bubble.call(&"place")
	_ticket_bubble = bubble
	_show_cite_hint()


func _show_paper() -> void:
	_cite_phase = 2
	if _ticket_bubble != null:
		_ticket_bubble.queue_free()
		_ticket_bubble = null
	var paper := _Ticket.new() as Control
	paper.name = "SpeedingTicket"
	var limit := 11.0
	var traffic := get_node_or_null("Traffic")
	if traffic != null and traffic.has_method(&"pace_limit"):
		limit = float(traffic.call(&"pace_limit"))
	paper.call(&"fill", GameState.driver_name, _cite_fine, _cite_speed, limit, _cite_crash)
	_ensure_ui_layer().add_child(paper)
	_show_cite_hint()


func _dismiss_paper() -> void:
	_cite_phase = 0
	var paper := get_node_or_null("CruiseUI/SpeedingTicket")
	if paper != null:
		paper.queue_free()
	if _cite_hint != null:
		_cite_hint.queue_free()
		_cite_hint = null
	var traffic := get_node_or_null("Traffic")
	if traffic != null and traffic.has_method(&"halt_police"):
		traffic.call(&"halt_police", false)
	if _roam_car != null and _roam_car.has_method(&"end_cite"):
		_roam_car.call(&"end_cite")


func _show_cite_hint() -> void:
	if _cite_hint != null:
		return
	var label := Label.new()
	label.name = "CiteHint"
	label.text = "Press any key"
	label.anchor_left = 0.5
	label.anchor_right = 0.5
	label.anchor_top = 1.0
	label.anchor_bottom = 1.0
	label.offset_left = -140.0
	label.offset_right = 140.0
	label.offset_top = -48.0
	label.offset_bottom = -16.0
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_color_override(&"font_color", Color(0.95, 0.9, 0.78))
	label.add_theme_font_size_override(&"font_size", 18)
	_ensure_ui_layer().add_child(label)
	_cite_hint = label


func _begin_jail() -> void:
	_towed = true
	_roam_done = true
	if _roam_car != null:
		_roam_car.call(&"stop_mouse_driving")
		_roam_car.set_physics_process(false)
		var engine := _roam_car.get_node_or_null("EngineSound") as AudioStreamPlayer
		if engine != null:
			engine.stop()
	GameState.set_music_dimmed(false)
	_open_jail()


func _open_jail() -> void:
	if GameState.jailed:
		return
	GameState.jailed = true
	GameState.roam_from_poi = ""
	GameState.cruise_from_poi = ""
	GameState.cruise_to_poi = ""
	GameState.cruise_scene = ""
	get_tree().change_scene_to_file(GameState.scene_drive_in())


func _screen_message(text: String, node_name: String) -> void:
	var layer := CanvasLayer.new()
	layer.layer = 30
	layer.name = node_name + "Layer"
	add_child(layer)
	var label := Label.new()
	label.name = node_name
	label.text = text
	label.set_anchors_preset(Control.PRESET_FULL_RECT)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_color_override(&"font_color", Color(0.95, 0.9, 0.78))
	label.add_theme_font_size_override(&"font_size", 28)
	layer.add_child(label)


func _leave_after_wreck() -> void:
	GameState.drive_into_garage = false
	GameState.current_scene_path = GameState.scene_garage()
	get_tree().change_scene_to_file(GameState.scene_garage())


func _add_lot(root: Node3D, center: Vector3, size: Vector2, faces: Array[int]) -> void:
	_lots.append({"xform": root.transform, "center": center, "half": size * 0.5, "faces": faces})


## A dumpster (dumpster.gd) by each building that wants one, against the wall of those it may
## stand by that is farthest from a street, back to the wall near a corner, where it is clear
## of every building, the streets and the other dumpsters.
func _build_dumpsters() -> void:
	var placed: Array[Transform3D] = []
	var bin_half := Vector2(_Dumpster.SIZE.x, _Dumpster.SIZE.z) * 0.5
	for lot: Dictionary in _lots:
		var faces: Array[int] = []
		faces.assign(lot["faces"])
		if faces.is_empty():
			continue
		var xform: Transform3D = lot["xform"]
		var center: Vector3 = lot["center"]
		var half: Vector2 = lot["half"]
		var spots: Array[Transform3D] = []
		for face in faces:
			var length := half.y * 2.0 if face < 2 else half.x * 2.0
			var reach := maxf(length * 0.5 - bin_half.x - _DUMPSTER_CORNER, 0.0)
			for along: float in [reach, -reach]:
				var spot := center + _face_pos(half.x * 2.0, half.y * 2.0, face, along, 0.0, bin_half.y + _DUMPSTER_WALL_GAP)
				var outward := _face_pos(2.0, 2.0, face, 0.0, 0.0, 0.0)
				spots.append(xform * Transform3D(Basis(Vector3.UP, atan2(outward.x, outward.z)), spot))
		spots.sort_custom(func(a: Transform3D, b: Transform3D) -> bool: return _nearest_curb(Vector2(a.origin.x, a.origin.z)) > _nearest_curb(Vector2(b.origin.x, b.origin.z)))
		for spot in spots:
			if _dumpster_fits(spot, bin_half, placed):
				placed.append(spot)
				var bin := _Dumpster.new()
				bin.name = "Dumpster%d" % placed.size()
				bin.transform = spot
				add_child(bin)
				break


func _dumpster_fits(spot: Transform3D, bin_half: Vector2, placed: Array[Transform3D]) -> bool:
	var room := bin_half + Vector2.ONE * _DUMPSTER_ROOM
	for x: float in [-1.0, 1.0]:
		for z: float in [-1.0, 1.0]:
			var corner := spot * Vector3(x * room.x, 0.0, z * room.y)
			if _nearest_curb(Vector2(corner.x, corner.z)) < _DUMPSTER_CURB_GAP:
				return false
	for lot: Dictionary in _lots:
		var xform: Transform3D = lot["xform"]
		var box := Transform3D(xform.basis, xform * (lot["center"] as Vector3))
		if _boxes_overlap(spot, room, box, lot["half"] as Vector2):
			return false
	for other in placed:
		if _boxes_overlap(spot, room, other, bin_half):
			return false
	return true


## Whether two boxes on the ground overlap, each turned only about Y with `half` its half width
## along its X and half depth along its Z (separating axes).
static func _boxes_overlap(a: Transform3D, a_half: Vector2, b: Transform3D, b_half: Vector2) -> bool:
	var axes: Array[Vector3] = [a.basis.x, a.basis.z, b.basis.x, b.basis.z]
	var gap := b.origin - a.origin
	for axis in axes:
		var n := Vector3(axis.x, 0.0, axis.z).normalized()
		var reach_a := absf(n.dot(a.basis.x.normalized())) * a_half.x + absf(n.dot(a.basis.z.normalized())) * a_half.y
		var reach_b := absf(n.dot(b.basis.x.normalized())) * b_half.x + absf(n.dot(b.basis.z.normalized())) * b_half.y
		if absf(n.dot(gap)) > reach_a + reach_b:
			return false
	return true


func _add_solid(parent: Node3D, size: Vector3, pos: Vector3, barrier := false) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	if barrier:
		body.set_meta(&"track_obstacle", true)
	body.position = pos
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	parent.add_child(body)


func _add_solid_round(parent: Node3D, radius: float, height: float, pos: Vector3) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1
	body.collision_mask = 0
	body.set_meta(&"track_obstacle", true)
	body.position = pos
	var shape := CollisionShape3D.new()
	var round := CylinderShape3D.new()
	round.radius = radius
	round.height = height
	shape.shape = round
	body.add_child(shape)
	parent.add_child(body)


func _add_solid_world(pos: Vector3, size: Vector3) -> void:
	var holder := Node3D.new()
	holder.name = "GroundBody"
	add_child(holder)
	_add_solid(holder, size, pos)


func _build_world() -> void:
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color = Color(0.5, 0.52, 0.55)
	env.ambient_light_energy = 0.55
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42.0, -35.0, 0.0)
	sun.light_energy = 1.1
	sun.shadow_enabled = true
	# The default 100 m draws much of the city a second time for shadows.
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	# The starry sky's entry in skies.gd sets the night's dimmer light and ambient.
	var sky := _NIGHT_SKY if GameState.night else _Skies.DAY
	_Skies.light(env, sky, sun)
	_Skies.use(env, sky, sun.basis)


func _build_city(track: Dictionary) -> void:
	var ground := _build_ground(track)
	add_child(ground)
	var ground_box := ground.mesh as BoxMesh
	if ground_box != null:
		_add_solid_world(ground.position, ground_box.size)
	var road_mat := _GroundMaterial.two_sided_asphalt()
	var roads := MeshInstance3D.new()
	var edges := MeshInstance3D.new()
	var lanes := MeshInstance3D.new()
	var built := _road_meshes(track)
	roads.mesh = built[0]
	edges.mesh = built[1]
	lanes.mesh = built[2]
	roads.material_override = road_mat
	var edge_mat := StandardMaterial3D.new()
	edge_mat.albedo_color = _EDGE_COLOR
	edge_mat.roughness = 0.8
	edge_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	edges.material_override = edge_mat
	var lane_mat := StandardMaterial3D.new()
	lane_mat.albedo_color = _LANE_COLOR
	lane_mat.roughness = 0.7
	lane_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	lanes.material_override = lane_mat
	add_child(roads)
	add_child(edges)
	add_child(lanes)
	_build_places(track)
	_build_blocks(track)
	_build_landmarks(track)
	_build_streetscape(track)
	_build_dumpsters()
	_build_speed_signs(track)
	_build_highway_sign(track)
	_floor = ground


var _floor: MeshInstance3D
## The town's grass, in the XZ plane.
var _ground_area := Rect2()


func _build_ground(track: Dictionary) -> MeshInstance3D:
	var min_x := 0.0
	var max_x := 0.0
	var min_z := 0.0
	var max_z := 0.0
	var first := true
	var points: Array[Vector3] = []
	for id: int in track["nodes"]:
		points.append(TrackFile.world_position(track["nodes"][id]))
	for pid: String in track["poi_order"]:
		points.append(TrackFile.world_position(track["pois"][pid]))
	for point in points:
		if first:
			min_x = point.x
			max_x = point.x
			min_z = point.z
			max_z = point.z
			first = false
		else:
			min_x = minf(min_x, point.x)
			max_x = maxf(max_x, point.x)
			min_z = minf(min_z, point.z)
			max_z = maxf(max_z, point.z)
	var pad := 40.0
	var area := Rect2(min_x - pad, min_z - pad, max_x - min_x + pad * 2.0, max_z - min_z + pad * 2.0)
	# A river right across the town cuts the ground back to its near bank.
	for landmark: Dictionary in track.get("landmarks", []):
		if str(landmark["kind"]) != "river":
			continue
		var water := TrackFile.landmark_footprint(landmark)
		var middle := area.get_center()
		if water.position.y <= area.position.y and water.end.y >= area.end.y:
			if water.get_center().x > middle.x and water.position.x < area.end.x:
				area.size.x = maxf(water.position.x - area.position.x, 1.0)
			elif water.get_center().x <= middle.x and water.end.x > area.position.x:
				area = Rect2(water.end.x, area.position.y, maxf(area.end.x - water.end.x, 1.0), area.size.y)
		elif water.position.x <= area.position.x and water.end.x >= area.end.x:
			if water.get_center().y > middle.y and water.position.y < area.end.y:
				area.size.y = maxf(water.position.y - area.position.y, 1.0)
			elif water.get_center().y <= middle.y and water.end.y > area.position.y:
				area = Rect2(area.position.x, water.end.y, area.size.x, maxf(area.end.y - water.end.y, 1.0))
	_ground_area = area
	var box := BoxMesh.new()
	box.size = Vector3(area.size.x, 1.0, area.size.y)
	box.material = _GroundMaterial.grass()
	var ground := MeshInstance3D.new()
	ground.mesh = box
	ground.position = Vector3(area.get_center().x, -0.5, area.get_center().y)
	return ground


func _road_meshes(track: Dictionary) -> Array:
	var asphalt := SurfaceTool.new()
	var marks := SurfaceTool.new()
	var lanes := SurfaceTool.new()
	asphalt.begin(Mesh.PRIMITIVE_TRIANGLES)
	marks.begin(Mesh.PRIMITIVE_TRIANGLES)
	lanes.begin(Mesh.PRIMITIVE_TRIANGLES)
	_bends.clear()
	var segments: Array[Dictionary] = []
	var links: Dictionary = {}
	var seen := {}
	var nodes: Dictionary = track["nodes"]
	for road: Dictionary in track["roads"]:
		var a_id := int(road["from"])
		var b_id := int(road["to"])
		var key := "%d-%d" % [mini(a_id, b_id), maxi(a_id, b_id)]
		if seen.has(key):
			continue
		seen[key] = true
		var half := maxf(float(road["width"]) * 0.5, 1.0)
		_add_street(segments, links, a_id, b_id, TrackFile.world_position(nodes[a_id]), TrackFile.world_position(nodes[b_id]), half)
	for pid: String in track["poi_order"]:
		var poi: Dictionary = track["pois"][pid]
		var stop := TrackFile.world_position(poi)
		var at_id := int(poi["at"])
		var join := TrackFile.world_position(nodes[at_id])
		if stop.distance_squared_to(join) > 0.25:
			_add_street(segments, links, -1, at_id, stop, join, 4.5)
	for segment in segments:
		var a: Vector3 = segment["a"]
		var b: Vector3 = segment["b"]
		var half_w := float(segment["half"])
		_add_ribbon(asphalt, a, b, half_w, _street_lift(segment))
		var span := Vector3(b.x - a.x, 0.0, b.z - a.z)
		var length := span.length()
		if length < 0.2:
			continue
		var dir := span / length
		var side := dir.cross(Vector3.UP)
		var inset := maxf(half_w - _CURB_FROM_EDGE, _CURB_HALF * 2.0)
		var a_node := int(segment["a_node"])
		var b_node := int(segment["b_node"])
		for sign_i in 2:
			var sign := -1.0 if sign_i == 0 else 1.0
			var side_dir := side * sign
			var trim_a := _curb_trim(links, a_node, side_dir)
			var trim_b := _curb_trim(links, b_node, side_dir)
			if trim_a + trim_b + 0.3 >= length:
				continue
			var shift := side_dir * inset
			_add_ribbon(marks, a + dir * trim_a + shift, b - dir * trim_b + shift, _CURB_HALF, 0.05)
		if half_w >= _TWO_LANE_HALF:
			var stop_a := _junction_half(links, a_node, dir)
			var stop_b := _junction_half(links, b_node, -dir)
			_add_lane_dashes(lanes, a, b, stop_a, stop_b)
	_join_bends(asphalt, marks, links)
	_streets = segments
	asphalt.generate_normals()
	marks.generate_normals()
	lanes.generate_normals()
	return [asphalt.commit(), marks.commit(), lanes.commit()]


## A speed-limit sign on the right, just past a junction. A junction is a node where
## three or more streets meet.
func _build_speed_signs(track: Dictionary) -> void:
	var nodes: Dictionary = track["nodes"]
	var streets: Array[Dictionary] = []
	var seen := {}
	for road: Dictionary in track["roads"]:
		var a_id := int(road["from"])
		var b_id := int(road["to"])
		var key := "%d-%d" % [mini(a_id, b_id), maxi(a_id, b_id)]
		if seen.has(key) or not nodes.has(a_id) or not nodes.has(b_id):
			continue
		seen[key] = true
		var a := TrackFile.world_position(nodes[a_id])
		var b := TrackFile.world_position(nodes[b_id])
		var span := Vector3(b.x - a.x, 0.0, b.z - a.z)
		if span.length_squared() < 1.0:
			continue
		var half := maxf(float(road.get("width", 16.0)) * 0.5, 1.0)
		var mph := _Zones.mph_of(road)
		streets.append({"a": a, "b": b, "a_id": a_id, "b_id": b_id, "mph": mph, "half": half})
	var joined := _segment_counts(streets)
	for street: Dictionary in streets:
		_speed_sign_from(streets, joined, street, true)
		_speed_sign_from(streets, joined, street, false)


func _segment_counts(streets: Array[Dictionary]) -> Dictionary:
	var counts: Dictionary = {}
	for street: Dictionary in streets:
		for end_id: int in [int(street["a_id"]), int(street["b_id"])]:
			counts[end_id] = int(counts.get(end_id, 0)) + 1
	return counts


func _speed_sign_from(streets: Array[Dictionary], joined: Dictionary, street: Dictionary, from_a: bool) -> void:
	var from_id := int(street["a_id"] if from_a else street["b_id"])
	if int(joined.get(from_id, 0)) < 3:
		return
	var from: Vector3 = street["a"] if from_a else street["b"]
	var to: Vector3 = street["b"] if from_a else street["a"]
	var span := Vector3(to.x - from.x, 0.0, to.z - from.z)
	var length := span.length()
	if length < _SPEED_SIGN_M + 1.0:
		return
	var dir := span / length
	var right := dir.cross(Vector3.UP)
	if right.length_squared() < 0.001:
		return
	right = right.normalized()
	var along := _crossing_half(streets, from_id, dir) + _SPEED_SIGN_M
	if along > length * 0.5:
		along = length * 0.5
	var spot := from + dir * along + right * (float(street["half"]) + _SPEED_SIGN_OUT)
	spot.y = 0.0
	_add_speed_sign(spot, atan2(dir.x, dir.z), int(street["mph"]))


## How far a crossing street's pavement reaches along `travel` from this corner.
func _crossing_half(streets: Array[Dictionary], node_id: int, travel: Vector3) -> float:
	var widest := 0.0
	for other: Dictionary in streets:
		var a_id := int(other["a_id"])
		var b_id := int(other["b_id"])
		if a_id != node_id and b_id != node_id:
			continue
		var a: Vector3 = other["a"]
		var b: Vector3 = other["b"]
		var away := (b - a) if a_id == node_id else (a - b)
		away.y = 0.0
		if away.length_squared() < 0.01:
			continue
		away = away.normalized()
		if absf(away.dot(travel)) > 0.85:
			continue
		widest = maxf(widest, float(other["half"]))
	return widest


## A guide sign over the highway, naming the town that road leads to.
## The GLB keeps the panel; model posts are stripped and a curb-to-curb gantry is built instead.
func _build_highway_sign(track: Dictionary) -> void:
	var dest := Locations.other(GameState.location)
	if dest.is_empty():
		return
	var packed: PackedScene = _CAL_HIGHWAY_SIGN if GameState.location == Locations.CALIFORNIA else _STL_HIGHWAY_SIGN
	var pois: Dictionary = track["pois"]
	if not pois.has(GameState.POI_HIGHWAY):
		return
	var poi: Dictionary = pois[GameState.POI_HIGHWAY]
	var nodes: Dictionary = track["nodes"]
	var end_id := int(poi["at"])
	if not nodes.has(end_id):
		return
	var end := TrackFile.world_position(nodes[end_id])
	var from := Vector3.ZERO
	var width := 28.0
	var found := false
	for road: Dictionary in track["roads"]:
		var a_id := int(road["from"])
		var b_id := int(road["to"])
		if a_id != end_id and b_id != end_id:
			continue
		var other := b_id if a_id == end_id else a_id
		if not nodes.has(other):
			continue
		from = TrackFile.world_position(nodes[other])
		width = float(road.get("width", width))
		found = true
		break
	if not found:
		return
	var span := from.direction_to(end)
	span.y = 0.0
	if span.length_squared() < 0.01:
		return
	var dir := span.normalized()
	var length := from.distance_to(end)
	var at := from + dir * minf(48.0, length * 0.35)
	at.y = 0.0
	_highway_sign_at = at
	_highway_out_dir = dir
	_highway_half_w = width * 0.5
	_has_highway_sign = true
	var root := Node3D.new()
	root.name = "HighwaySign"
	root.set_meta(&"highway_dest", dest)
	# Model +Z is the printed face. Point that at drivers leaving town.
	var face := -dir
	var side := Vector3.UP.cross(face).normalized()
	if side.length_squared() < 0.01:
		return
	root.basis = Basis(side, Vector3.UP, face)
	root.position = at
	add_child(root)
	var model := packed.instantiate() as Node3D
	_strip_highway_sign_legs(model)
	# Natural panel width; beam crosses the middle of the sign.
	var panel_bottom := _HIGHWAY_SIGN_POST_H - _HIGHWAY_SIGN_PANEL_H * 0.5
	model.position.y = panel_bottom - _HIGHWAY_SIGN_PANEL_BOTTOM
	# Back against the beam (+Z faces drivers); hang over the outbound right lane.
	# Root +X is right of outbound travel.
	model.position.x = _highway_half_w * 0.5
	model.position.z = _HIGHWAY_SIGN_POST * 0.5 - _HIGHWAY_SIGN_BACK_Z
	root.add_child(model)
	_add_highway_sign_gantry(root)


## Drop the model's own posts and brackets; the gantry replaces them.
func _strip_highway_sign_legs(model: Node3D) -> void:
	var drop: Array[Node] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var n := str(node.name)
		if n.begins_with("Post") or n.begins_with("Bracket"):
			drop.append(node)
	for node: Node in drop:
		node.free()


## Steel posts outside each curb and a beam over the road at the panel's mid-height.
func _add_highway_sign_gantry(root: Node3D) -> void:
	var half := _highway_half_w + _HIGHWAY_SIGN_OUTSIDE
	var post := _HIGHWAY_SIGN_POST
	var post_h := _HIGHWAY_SIGN_POST_H
	var steel := Color(0.62, 0.64, 0.66)
	_add_box(root, Vector3(post, post_h, post), Vector3(half, post_h * 0.5, 0.0), steel, 0.55, 0.35)
	_add_box(root, Vector3(post, post_h, post), Vector3(-half, post_h * 0.5, 0.0), steel, 0.55, 0.35)
	_add_box(root, Vector3(half * 2.0 + post, post, post), Vector3(0.0, post_h, 0.0), steel, 0.55, 0.35)


func _add_speed_sign(at: Vector3, yaw: float, mph: int) -> void:
	var sign := Node3D.new()
	sign.set_script(_SpeedSign)
	sign.name = "SpeedLimit%d" % get_child_count()
	add_child(sign)
	sign.call(&"setup", at, yaw, mph)


func _add_street(segments: Array[Dictionary], links: Dictionary, a_id: int, b_id: int, a: Vector3, b: Vector3, half: float) -> void:
	var span := Vector3(b.x - a.x, 0.0, b.z - a.z)
	if span.length_squared() < 0.01:
		return
	var dir := span.normalized()
	segments.append({
		"a": a,
		"b": b,
		"half": half,
		"a_node": a_id,
		"b_node": b_id,
	})
	var lift := _street_lift(segments[segments.size() - 1])
	_note_link(links, a_id, dir, half, a, lift)
	_note_link(links, b_id, -dir, half, b, lift)


## Poles just outside the curb, shrubs on the grass, and the street drag's trees behind those.
func _build_streetscape(track: Dictionary) -> void:
	var blocks: Array = (track.get("buildings", []) as Array).duplicate()
	var parks: Array[Rect2] = []
	for landmark: Dictionary in track.get("landmarks", []):
		var area := TrackFile.landmark_footprint(landmark)
		if str(landmark["kind"]) == "park":
			parks.append(area)
			continue
		blocks.append({"x": area.get_center().x, "y": area.get_center().y, "w": area.size.x, "d": area.size.y})
	var keep_out: Array[Vector3] = []
	for pid: String in track["poi_order"]:
		keep_out.append(TrackFile.world_position(track["pois"][pid]))
	var lamps: Array[Dictionary] = []
	var dark_bush: Array[Transform3D] = []
	var mid_bush: Array[Transform3D] = []
	var trees: Array[Vector2] = []
	var big_trees: Array[Vector2] = []
	var bare_trees: Array[Vector2] = []
	var lamp_cells := {}
	var bush_cells := {}
	var tree_cells := {}
	for segment in _streets:
		if int(segment["a_node"]) < 0:
			continue
		var a: Vector3 = segment["a"]
		var b: Vector3 = segment["b"]
		var half := float(segment["half"])
		var span := Vector3(b.x - a.x, 0.0, b.z - a.z)
		var length := span.length()
		if length < 14.0:
			continue
		var dir := span / length
		var side := dir.cross(Vector3.UP)
		if side.length_squared() < 0.001:
			continue
		side = side.normalized()
		var margin := half + 2.0
		var usable := length - margin * 2.0
		if usable < 4.0:
			continue
		var lamp_count := maxi(int(floor(usable / _LAMP_EVERY)) + 1, 1)
		var lamp_step := usable / float(lamp_count)
		for i in lamp_count:
			var center := a + dir * (margin + lamp_step * (float(i) + 0.5))
			for sign: float in [-1.0, 1.0]:
				var outward := side * sign
				var pos := center + outward * (half + _LAMP_SETBACK)
				pos.y = 0.0
				if not _claim_cell(lamp_cells, pos, 5.0):
					continue
				if _lot_blocked(Vector2(pos.x, pos.z), 0.5, blocks, keep_out):
					continue
				if _on_pavement(Vector2(pos.x, pos.z), _LAMP_CLEAR):
					continue
				lamps.append({"at": pos, "toward": -outward})
		var bush_count := maxi(int(floor(usable / _BUSH_EVERY)) + 1, 1)
		var bush_step := usable / float(bush_count)
		for i in bush_count:
			var center := a + dir * (margin + bush_step * (float(i) + 0.5))
			for sign_i in 2:
				var sign := -1.0 if sign_i == 0 else 1.0
				var outward := side * sign
				for ring_i in 2:
					if ring_i == 1 and (i + sign_i) % 2 == 1:
						continue
					var setback := 2.25 if ring_i == 0 else 4.15
					var n := _facade_hash(int(center.x * 3.0) + sign_i, int(center.z * 3.0), ring_i, i)
					var pos := center + outward * (half + setback) + dir * (float(n % 5) - 2.0) * 0.22
					pos.y = 0.0
					if not _claim_cell(bush_cells, pos, 2.2):
						continue
					var radius := 0.58 + float(n % 4) * 0.1
					if _lot_blocked(Vector2(pos.x, pos.z), radius + 0.2, blocks, keep_out):
						continue
					if _on_pavement(Vector2(pos.x, pos.z), radius):
						continue
					var pile: Array[Transform3D] = dark_bush if n % 2 == 0 else mid_bush
					_place_bush(pile, pos, radius, 0.0)
					_place_bush(pile, pos + outward * 0.22 + dir * 0.28, radius * 0.72, 0.05)
					_place_bush(pile, pos - dir * 0.16, radius * 0.55, radius * 0.35)
		if usable < 16.0:
			continue
		var tree_count := maxi(int(floor(usable / _TREE_EVERY)), 1)
		var tree_step := usable / float(tree_count)
		for i in tree_count:
			var center := a + dir * (margin + tree_step * (float(i) + 0.5))
			for sign_i in 2:
				var n := _facade_hash(int(center.x * 2.0) + sign_i, int(center.z * 2.0), i, sign_i)
				if n % 3 == 0:
					continue
				var sign := -1.0 if sign_i == 0 else 1.0
				var pos := center + side * sign * (half + _TREE_SETBACK)
				pos.y = 0.0
				if not _claim_cell(tree_cells, pos, 8.0):
					continue
				if _lot_blocked(Vector2(pos.x, pos.z), 3.6, blocks, keep_out, 20.0):
					continue
				var spot := Vector2(pos.x, pos.z)
				var kind := n % 5
				if kind == 0:
					bare_trees.append(spot)
				elif kind == 1:
					big_trees.append(spot)
				else:
					trees.append(spot)
	# A park is planted all over, clear of the two paths across its middle.
	for area: Rect2 in parks:
		var across := int(floor(area.size.x / _PARK_TREE_EVERY))
		var along := int(floor(area.size.y / _PARK_TREE_EVERY))
		var middle := area.get_center()
		for i in across:
			for j in along:
				var n := _facade_hash(int(area.position.x) + i, int(area.position.y) + j, 7, 3)
				if n % 4 == 0:
					continue
				var jitter := Vector2(float(n % 5) - 2.0, float((n / 5) % 5) - 2.0) * 0.7
				var spot := area.position + Vector2((float(i) + 0.5) * _PARK_TREE_EVERY, (float(j) + 0.5) * _PARK_TREE_EVERY) + jitter
				if absf(spot.x - middle.x) < _PARK_PATH_CLEAR or absf(spot.y - middle.y) < _PARK_PATH_CLEAR:
					continue
				if _on_pavement(spot, 3.0) or _lot_blocked(spot, 3.6, blocks, keep_out, 20.0):
					continue
				if not _claim_cell(tree_cells, Vector3(spot.x, 0.0, spot.y), 6.0):
					continue
				match n % 5:
					0:
						bare_trees.append(spot)
					1, 2:
						big_trees.append(spot)
					_:
						trees.append(spot)
	var root := Node3D.new()
	root.name = "Streetscape"
	add_child(root)
	var lamp_multi := MultiMesh.new()
	lamp_multi.transform_format = MultiMesh.TRANSFORM_3D
	lamp_multi.mesh = _StreetLamp.lamp_mesh(GameState.night)
	lamp_multi.instance_count = lamps.size()
	var lamp_draw := MultiMeshInstance3D.new()
	lamp_draw.name = "Lamps"
	lamp_draw.multimesh = lamp_multi
	root.add_child(lamp_draw)
	for i in lamps.size():
		var spec := lamps[i]
		var lamp := Node3D.new()
		lamp.set_script(_StreetLamp)
		root.add_child(lamp)
		lamp.call(&"setup", spec["at"], spec["toward"], lamp_multi, i, GameState.night)
	# Leaf cards, as the trees' crowns (street_scenery.gd), in each bush's green.
	var bushes: Array[Transform3D] = dark_bush.duplicate()
	bushes.append_array(mid_bush)
	var greens: Array[Color] = []
	# The leaf shader takes instance colors as they are, so in linear light.
	for i in dark_bush.size():
		greens.append(_BUSH_DARK.srgb_to_linear())
	for i in mid_bush.size():
		greens.append(_BUSH_MID.srgb_to_linear())
	_add_multimesh(root, _StreetScenery.bush_leaf_mesh(), _StreetScenery.bush_leaves(), bushes, false, greens)
	# Their trunks are solid, and snap in a hard enough hit (tree_grove.gd).
	_StreetScenery.add_flat_trees(root, trees, big_trees, bare_trees)


func _place_bush(pile: Array[Transform3D], pos: Vector3, radius: float, lift: float) -> void:
	if _on_pavement(Vector2(pos.x, pos.z), radius):
		return
	pile.append(_bush_transform(pos, radius, lift))


## How far a street's asphalt sits over the ground. A driveway sits a little higher.
func _street_lift(segment: Dictionary) -> float:
	return 0.03 if int(segment["a_node"]) >= 0 else 0.04


## The top of the paving here, over the ground, so skid marks lie on it and not under it.
func paved_height(world: Vector3) -> float:
	for apron: Dictionary in _aprons:
		var root := apron["root"] as Node3D
		if not is_instance_valid(root):
			continue
		var local := root.global_transform.affine_inverse() * world
		var middle: Vector3 = apron["middle"]
		var half: Vector3 = apron["half"]
		if absf(local.x - middle.x) <= half.x and absf(local.z - middle.z) <= half.z:
			return (root.global_transform * Vector3(local.x, middle.y + half.y, local.z)).y
	var point := Vector2(world.x, world.z)
	var top := 0.0
	for segment: Dictionary in _streets:
		var a: Vector3 = segment["a"]
		var b: Vector3 = segment["b"]
		if _gap_to_segment(point, Vector2(a.x, a.z), Vector2(b.x, b.z)) <= float(segment["half"]):
			top = maxf(top, _street_lift(segment))
	for bend: Dictionary in _bends:
		var poly: PackedVector2Array = bend["poly"]
		if Geometry2D.is_point_in_polygon(point, poly):
			top = maxf(top, float(bend["y"]))
	return top


## A disc overlaps a paved street or a driveway.
func _on_pavement(point: Vector2, clearance: float) -> bool:
	for segment: Dictionary in _streets:
		var a: Vector3 = segment["a"]
		var b: Vector3 = segment["b"]
		var gap := _gap_to_segment(point, Vector2(a.x, a.z), Vector2(b.x, b.z))
		if gap < float(segment["half"]) + clearance:
			return true
	for bend: Dictionary in _bends:
		var poly: PackedVector2Array = bend["poly"]
		if _gap_to_poly(point, poly) <= clearance:
			return true
	return false


func _bush_transform(pos: Vector3, radius: float, lift: float) -> Transform3D:
	var basis := Basis.IDENTITY.scaled(Vector3(radius, radius * 0.78, radius))
	return Transform3D(basis, pos + Vector3(0.0, radius * 0.5 + lift, 0.0))


func _claim_cell(taken: Dictionary, pos: Vector3, cell: float) -> bool:
	var key := "%d:%d" % [int(round(pos.x / cell)), int(round(pos.z / cell))]
	if taken.has(key):
		return false
	taken[key] = true
	return true


func _lot_blocked(point: Vector2, pad: float, blocks: Array, keep_out: Array[Vector3], place_reach: float = 12.0) -> bool:
	for spot: Vector3 in keep_out:
		if Vector2(spot.x, spot.z).distance_to(point) < place_reach:
			return true
	for raw: Dictionary in blocks:
		var hx := float(raw["w"]) * 0.5 + pad
		var hz := float(raw["d"]) * 0.5 + pad
		if absf(point.x - float(raw["x"])) < hx and absf(point.y - float(raw["y"])) < hz:
			return true
	return false


## One MultiMesh per `_BATCH_CELL` square, so the ones out of view are skipped. `colors`, if
## given, has one per transform, for a material that takes its albedo from vertex color.
func _add_multimesh(parent: Node3D, mesh: Mesh, mat: Material, xforms: Array[Transform3D], shadow: bool, colors: Array[Color] = []) -> void:
	var cells: Dictionary = {}
	for i in xforms.size():
		var xform := xforms[i]
		var key := Vector2i(floori(xform.origin.x / _BATCH_CELL), floori(xform.origin.z / _BATCH_CELL))
		if not cells.has(key):
			var fresh: Array[int] = []
			cells[key] = fresh
		var held: Array[int] = cells[key]
		held.append(i)
	for key: Vector2i in cells:
		var held: Array[int] = cells[key]
		_add_multimesh_cell(parent, mesh, mat, xforms, colors, held, shadow)


func _add_multimesh_cell(parent: Node3D, mesh: Mesh, mat: Material, xforms: Array[Transform3D], colors: Array[Color], picks: Array[int], shadow: bool) -> void:
	if picks.is_empty():
		return
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = not colors.is_empty()
	multi.mesh = mesh
	multi.instance_count = picks.size()
	for slot in picks.size():
		multi.set_instance_transform(slot, xforms[picks[slot]])
		if multi.use_colors:
			multi.set_instance_color(slot, colors[picks[slot]])
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.material_override = mat
	if not shadow:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)


func _note_link(links: Dictionary, node_id: int, dir: Vector3, half: float, at: Vector3, lift: float) -> void:
	if node_id < 0:
		return
	if not links.has(node_id):
		links[node_id] = []
	(links[node_id] as Array).append({
		"dir": dir,
		"half": half,
		"at": at,
		"lift": lift,
	})


## Distance along a road before its curb meets the curb of a street on `side_dir`.
func _curb_trim(links: Dictionary, node_id: int, side_dir: Vector3) -> float:
	if node_id < 0 or not links.has(node_id):
		return 0.0
	var widest := 0.0
	var found := false
	for raw: Dictionary in links[node_id]:
		var entry: Dictionary = raw
		var dir: Vector3 = entry["dir"]
		if dir.dot(side_dir) <= 0.5:
			continue
		widest = maxf(widest, float(entry["half"]))
		found = true
	if not found:
		return 0.0
	return maxf(widest - _CURB_FROM_EDGE - _CURB_HALF, 0.0)


## How far a center line must stop so it does not run across the side street.
func _junction_half(links: Dictionary, node_id: int, along: Vector3) -> float:
	if node_id < 0 or not links.has(node_id):
		return 0.0
	var along_flat := Vector3(along.x, 0.0, along.z)
	if along_flat.length_squared() < 0.0001:
		return 0.0
	along_flat = along_flat.normalized()
	var widest := 0.0
	for raw: Dictionary in links[node_id]:
		var entry: Dictionary = raw
		var dir: Vector3 = entry["dir"]
		if absf(dir.dot(along_flat)) > 0.85:
			continue
		widest = maxf(widest, float(entry["half"]))
	return widest


func _add_lane_dashes(st: SurfaceTool, a: Vector3, b: Vector3, trim_a: float, trim_b: float) -> void:
	var span := Vector3(b.x - a.x, 0.0, b.z - a.z)
	var length := span.length()
	if length < trim_a + trim_b + _LANE_DASH:
		return
	var dir := span / length
	var cursor := trim_a
	var end := length - trim_b
	while cursor < end - 0.2:
		var dash_end := minf(cursor + _LANE_DASH, end)
		_add_ribbon(st, a + dir * cursor, a + dir * dash_end, 0.1, 0.06)
		cursor = dash_end + _LANE_GAP


func _add_ribbon(st: SurfaceTool, a: Vector3, b: Vector3, half_w: float, lift: float) -> void:
	var flat := Vector3(b.x - a.x, 0.0, b.z - a.z)
	if flat.length_squared() < 0.01:
		return
	var side := flat.normalized().cross(Vector3.UP) * half_w
	var y := lift
	var a_l := Vector3(a.x, y, a.z) - side
	var a_r := Vector3(a.x, y, a.z) + side
	var b_l := Vector3(b.x, y, b.z) - side
	var b_r := Vector3(b.x, y, b.z) + side
	st.set_uv(Vector2(0.0, 0.0))
	st.add_vertex(a_l)
	st.set_uv(Vector2(1.0, 0.0))
	st.add_vertex(a_r)
	st.set_uv(Vector2(1.0, 1.0))
	st.add_vertex(b_r)
	st.set_uv(Vector2(0.0, 0.0))
	st.add_vertex(a_l)
	st.set_uv(Vector2(1.0, 1.0))
	st.add_vertex(b_r)
	st.set_uv(Vector2(0.0, 1.0))
	st.add_vertex(b_l)


## Two streets meeting at a node leave a notch between their outer edges. Those edges are
## run out to where they meet, and the white line is carried around that corner. Three or
## more streets already cover the crossing, and a straight pair already shares an edge.
func _join_bends(asphalt: SurfaceTool, marks: SurfaceTool, links: Dictionary) -> void:
	for node_id: int in links:
		var entries: Array = links[node_id]
		if entries.size() != 2:
			continue
		var first: Dictionary = entries[0]
		var second: Dictionary = entries[1]
		_join_bend(asphalt, marks, first, second)


func _join_bend(asphalt: SurfaceTool, marks: SurfaceTool, first: Dictionary, second: Dictionary) -> void:
	var d0: Vector3 = first["dir"]
	var d1: Vector3 = second["dir"]
	var h0 := float(first["half"])
	var h1 := float(second["half"])
	var at: Vector3 = first["at"]
	var n0 := d0.cross(Vector3.UP)
	var n1 := d1.cross(Vector3.UP)
	if n0.length_squared() < 0.0001 or n1.length_squared() < 0.0001:
		return
	n0 = n0.normalized()
	n1 = n1.normalized()
	var lift := maxf(float(first["lift"]), float(second["lift"]))
	var limit := maxf(h0, h1) * _BEND_MITER
	# Left of one street against right of the other. The pair that meets behind both
	# end caps is the outside of the bend; the other pair meets on the overlap.
	for sign_i in 2:
		var sign0 := -1.0 if sign_i == 0 else 1.0
		var sign1 := -sign0
		var edge0 := at + n0 * (sign0 * h0)
		var edge1 := at + n1 * (sign1 * h1)
		var hit := _line_meet(edge0, d0, edge1, d1)
		if hit.is_empty():
			continue
		if float(hit["t0"]) >= -0.02 or float(hit["t1"]) >= -0.02:
			continue
		var meet: Vector3 = hit["point"]
		var inset0 := maxf(h0 - _CURB_FROM_EDGE, _CURB_HALF * 2.0)
		var inset1 := maxf(h1 - _CURB_FROM_EDGE, _CURB_HALF * 2.0)
		var curb0 := at + n0 * (sign0 * inset0)
		var curb1 := at + n1 * (sign1 * inset1)
		if meet.distance_to(at) > limit:
			_add_up_tri(asphalt, edge0, at, edge1, lift)
			_remember_bend(edge0, at, edge1, lift)
			_add_ribbon(marks, curb0, curb1, _CURB_HALF, 0.05)
			return
		# The miter triangle is only the part past the two end caps. The wedge from those
		# caps back to the node is the rest of the corner.
		_add_up_tri(asphalt, edge0, meet, edge1, lift)
		_add_up_tri(asphalt, edge0, at, edge1, lift)
		_remember_bend(edge0, meet, edge1, lift)
		_remember_bend(edge0, at, edge1, lift)
		var curb_hit := _line_meet(curb0, d0, curb1, d1)
		if curb_hit.is_empty() or float(curb_hit["t0"]) >= -0.02 or float(curb_hit["t1"]) >= -0.02:
			_add_ribbon(marks, curb0, curb1, _CURB_HALF, 0.05)
			return
		var curb_meet: Vector3 = curb_hit["point"]
		if curb_meet.distance_to(at) > limit:
			_add_ribbon(marks, curb0, curb1, _CURB_HALF, 0.05)
			return
		_add_edge_corner(marks, curb0, curb_meet, curb1)
		return


func _remember_bend(a: Vector3, b: Vector3, c: Vector3, y: float) -> void:
	_bends.append({
		"poly": PackedVector2Array([Vector2(a.x, a.z), Vector2(b.x, b.z), Vector2(c.x, c.z)]),
		"y": y,
	})


## Where `origin0 + dir0 * t0` meets `origin1 + dir1 * t1` in the XZ plane. Empty when the
## lines are parallel. A negative `t` is behind that edge's end, back past the node.
func _line_meet(origin0: Vector3, dir0: Vector3, origin1: Vector3, dir1: Vector3) -> Dictionary:
	var cross := dir0.x * dir1.z - dir0.z * dir1.x
	if absf(cross) < 0.0001:
		return {}
	var dx := origin1.x - origin0.x
	var dz := origin1.z - origin0.z
	var t0 := (dx * dir1.z - dz * dir1.x) / cross
	var t1 := (dx * dir0.z - dz * dir0.x) / cross
	return {"t0": t0, "t1": t1, "point": origin0 + dir0 * t0}


func _add_up_tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, y: float) -> void:
	var p0 := Vector3(a.x, y, a.z)
	var p1 := Vector3(b.x, y, b.z)
	var p2 := Vector3(c.x, y, c.z)
	var span := (p1 - p0).cross(p2 - p0)
	if span.length_squared() < 0.0000001:
		return
	if span.y < 0.0:
		var swap := p1
		p1 = p2
		p2 = swap
	st.set_uv(Vector2(0.0, 0.0))
	st.add_vertex(p0)
	st.set_uv(Vector2(1.0, 0.0))
	st.add_vertex(p1)
	st.set_uv(Vector2(0.5, 1.0))
	st.add_vertex(p2)


## The white line around a bend, from `a` through the corner `b` to `c`, kept at `_CURB_HALF`.
func _add_edge_corner(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3) -> void:
	var ab := Vector3(b.x - a.x, 0.0, b.z - a.z)
	var bc := Vector3(c.x - b.x, 0.0, c.z - b.z)
	if ab.length_squared() < 0.0001 or bc.length_squared() < 0.0001:
		return
	ab = ab.normalized()
	bc = bc.normalized()
	var left_ab := ab.cross(Vector3.UP)
	var left_bc := bc.cross(Vector3.UP)
	var half := _CURB_HALF
	var y := 0.05
	var a_l := Vector3(a.x, y, a.z) + left_ab * half
	var a_r := Vector3(a.x, y, a.z) - left_ab * half
	var c_l := Vector3(c.x, y, c.z) + left_bc * half
	var c_r := Vector3(c.x, y, c.z) - left_bc * half
	var left_hit := _line_meet(a_l, ab, c_l, bc)
	var right_hit := _line_meet(a_r, ab, c_r, bc)
	var b_l := Vector3.ZERO
	var b_r := Vector3.ZERO
	var sharp := left_hit.is_empty() or right_hit.is_empty()
	if not sharp:
		var left_pt: Vector3 = left_hit["point"]
		var right_pt: Vector3 = right_hit["point"]
		b_l = Vector3(left_pt.x, y, left_pt.z)
		b_r = Vector3(right_pt.x, y, right_pt.z)
		if b_l.distance_squared_to(Vector3(b.x, y, b.z)) > half * half * 16.0:
			sharp = true
	if sharp:
		var left_sum := left_ab + left_bc
		if left_sum.length_squared() < 0.01:
			_add_ribbon(st, a, c, half, y)
			return
		var left := left_sum.normalized()
		b_l = Vector3(b.x, y, b.z) + left * half
		b_r = Vector3(b.x, y, b.z) - left * half
	_add_up_tri(st, a_l, a_r, b_r, y)
	_add_up_tri(st, a_l, b_r, b_l, y)
	_add_up_tri(st, b_l, b_r, c_r, y)
	_add_up_tri(st, b_l, c_r, c_l, y)


func _gap_to_poly(point: Vector2, poly: PackedVector2Array) -> float:
	if Geometry2D.is_point_in_polygon(point, poly):
		return 0.0
	var best := INF
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i + 1) % poly.size()]
		best = minf(best, _gap_to_segment(point, a, b))
	return best


func _build_places(track: Dictionary) -> void:
	var nodes: Dictionary = track["nodes"]
	for pid: String in track["poi_order"]:
		if pid == GameState.POI_HIGHWAY:
			continue
		var poi: Dictionary = track["pois"][pid]
		var stop := TrackFile.world_position(poi)
		var join := TrackFile.world_position(nodes[int(poi["at"])])
		var away := stop - join
		away.y = 0.0
		if away.length_squared() < 0.25:
			away = Vector3(0.0, 0.0, 1.0)
		else:
			away = away.normalized()
		var root := Node3D.new()
		root.name = str(poi["name"])
		var place_id := str(poi["id"])
		if place_id == "drive-in" or place_id == "gas-station":
			_place_alongside(root, stop, away)
		else:
			root.position = stop + away * 4.0
			root.rotation.y = atan2(away.x, away.z)
		add_child(root)
		_note_roam_front(place_id, root)
		match place_id:
			"garage":
				_build_garage(root)
				_add_lot(root, Vector3(-0.4, 0.0, 4.5), Vector2(11.5, 9.0), [0, 1, 2])
			"drive-in":
				_build_drive_in(root)
				_add_lot(root, Vector3(0.0, 0.0, 3.2), Vector2(16.4, 6.4), [0, 1, 2])
			"gas-station":
				_build_gas_station(root)
				_add_lot(root, Vector3(0.0, 0.0, 2.8), Vector2(10.4, 5.6), [0, 1, 2])
			GameState.POI_ROYAL_RODS:
				_build_royal_rods(root)
				# Its murals are on the sides.
				_add_lot(root, Vector3(0.0, 0.0, 4.2), Vector2(11.6, 8.2), [2])
			GameState.POI_ARCHWAY_SPEED:
				_build_archway_speed(root)
				_add_lot(root, Vector3(0.0, 0.0, 4.2), Vector2(11.6, 8.2), [2])
			_:
				_add_box(root, Vector3(9.0, 4.2, 7.0), Vector3(0.0, 2.1, 3.5), Color(0.35, 0.35, 0.38))
				_add_lot(root, Vector3(0.0, 0.0, 3.5), Vector2(9.0, 7.0), [])


## The front faces the lane. Local +X runs with the car, left to right across that front.
## A custom shop on the west side of the street up to the drive-in. Local -Z faces that street.
func _build_royal_rods(root: Node3D) -> void:
	_add_solid(root, Vector3(11.6, 4.6, 8.2), Vector3(0.0, 2.3, 4.2), true)
	var wall := Color(0.76, 0.7, 0.6)
	var burgundy := Color(0.48, 0.07, 0.09)
	var gold := Color(1.0, 0.82, 0.28)
	var bay := Color(0.4, 0.42, 0.46)
	_add_apron(root, Vector3(11.6, 0.06, 5.2), Vector3(0.0, 0.03, -2.3), Color(0.5, 0.49, 0.46), 0.92)
	_add_box(root, Vector3(11.6, 4.3, 8.0), Vector3(0.0, 2.15, 4.2), wall, 0.88)
	_add_box(root, Vector3(12.1, 0.2, 8.5), Vector3(0.0, 4.4, 4.2), Color(0.22, 0.2, 0.2), 0.86)
	_add_box(root, Vector3(11.6, 0.22, 0.06), Vector3(0.0, 3.9, 0.16), burgundy, 0.45)
	_add_box(root, Vector3(3.8, 3.05, 0.1), Vector3(-3.15, 1.58, 0.16), bay, 0.5, 0.22)
	for i in 5:
		var rib_y := 0.45 + float(i) * 0.52
		_add_box(root, Vector3(3.5, 0.06, 0.04), Vector3(-3.15, rib_y, 0.1), Color(0.62, 0.64, 0.68), 0.4, 0.45)
	# The visible car widths leave 0.4 m margins on each end of the 8 m walls.
	_add_royal_rods_mural(root, _KING_CAR_TEXTURE, -1.0, 7.2 / 1966.0)
	_add_royal_rods_mural(root, _KING2_CAR_TEXTURE, 1.0, 7.2 / 2087.0)
	_add_box(root, Vector3(1.1, 2.15, 0.1), Vector3(-0.15, 1.12, 0.16), Color(0.16, 0.1, 0.09), 0.5)
	_add_box(root, Vector3(0.08, 0.22, 0.04), Vector3(0.22, 1.08, 0.09), gold, 0.35, 0.65)
	_add_box(root, Vector3(4.2, 2.3, 0.08), Vector3(3.15, 1.85, 0.16), Color(0.72, 0.74, 0.76), 0.32, 0.55)
	_add_box(root, Vector3(3.9, 2.0, 0.04), Vector3(3.15, 1.85, 0.1), Color(0.45, 0.62, 0.78), 0.08, 0.1)
	var metal := Color(0.2, 0.2, 0.22)
	_add_box(root, Vector3(0.1, 1.2, 0.1), Vector3(-3.5, 5.05, 0.25), metal, 0.4, 0.65)
	_add_box(root, Vector3(0.1, 1.2, 0.1), Vector3(3.5, 5.05, 0.25), metal, 0.4, 0.65)
	_add_box(root, Vector3(9.2, 2.6, 0.12), Vector3(0.0, 5.85, 0.2), wall)
	var sign := _RoyalRodsSign.new()
	sign.position = Vector3(0.0, 5.7, 0.1)
	sign.rotation.y = PI
	sign.scale = Vector3.ONE * 1.35
	root.add_child(sign)
	_add_light(root, Vector3(0.0, 4.5, -1.6), Color(1.0, 0.78, 0.4), 0.85, 12.0)


## Midwest parts counter storefront: off-white, royal blue fascia, red stripe.
func _build_archway_speed(root: Node3D) -> void:
	_add_solid(root, Vector3(11.6, 4.6, 8.2), Vector3(0.0, 2.3, 4.2), true)
	var wall := Color(0.9, 0.88, 0.82)
	var blue := Color(0.12, 0.28, 0.62)
	var red := Color(0.78, 0.12, 0.14)
	var bay := Color(0.4, 0.42, 0.46)
	_add_apron(root, Vector3(11.6, 0.06, 5.2), Vector3(0.0, 0.03, -2.3), Color(0.55, 0.55, 0.54), 0.92)
	_add_box(root, Vector3(11.6, 4.3, 8.0), Vector3(0.0, 2.15, 4.2), wall, 0.88)
	_add_box(root, Vector3(12.1, 0.2, 8.5), Vector3(0.0, 4.4, 4.2), blue, 0.86)
	_add_box(root, Vector3(11.6, 0.12, 0.06), Vector3(0.0, 4.05, 0.16), red, 0.45)
	_add_box(root, Vector3(11.6, 0.28, 0.06), Vector3(0.0, 3.82, 0.16), blue, 0.45)
	_add_box(root, Vector3(3.8, 3.05, 0.1), Vector3(-3.15, 1.58, 0.16), bay, 0.5, 0.22)
	for i in 5:
		var rib_y := 0.45 + float(i) * 0.52
		_add_box(root, Vector3(3.5, 0.06, 0.04), Vector3(-3.15, rib_y, 0.1), Color(0.62, 0.64, 0.68), 0.4, 0.45)
	_add_box(root, Vector3(0.1, 3.6, 7.6), Vector3(-5.82, 2.2, 4.2), blue, 0.55)
	_add_box(root, Vector3(0.1, 3.6, 7.6), Vector3(5.82, 2.2, 4.2), blue, 0.55)
	_add_box(root, Vector3(0.04, 0.12, 7.2), Vector3(-5.76, 3.85, 4.2), red, 0.4)
	_add_box(root, Vector3(0.04, 0.12, 7.2), Vector3(5.76, 3.85, 4.2), red, 0.4)
	_add_box(root, Vector3(1.1, 2.15, 0.1), Vector3(-0.15, 1.12, 0.16), Color(0.2, 0.22, 0.28), 0.5)
	_add_box(root, Vector3(0.08, 0.22, 0.04), Vector3(0.22, 1.08, 0.09), Color(0.85, 0.75, 0.25), 0.35, 0.65)
	_add_box(root, Vector3(4.2, 2.3, 0.08), Vector3(3.15, 1.85, 0.16), Color(0.72, 0.74, 0.76), 0.32, 0.55)
	_add_box(root, Vector3(3.9, 2.0, 0.04), Vector3(3.15, 1.85, 0.1), Color(0.45, 0.62, 0.78), 0.08, 0.1)
	var metal := Color(0.2, 0.2, 0.22)
	_add_box(root, Vector3(0.1, 1.2, 0.1), Vector3(-3.5, 5.05, 0.25), metal, 0.4, 0.65)
	_add_box(root, Vector3(0.1, 1.2, 0.1), Vector3(3.5, 5.05, 0.25), metal, 0.4, 0.65)
	_add_box(root, Vector3(9.2, 2.6, 0.12), Vector3(0.0, 5.85, 0.2), wall)
	var sign := _ArchwaySpeedSign.new()
	sign.position = Vector3(0.0, 5.7, 0.1)
	sign.rotation.y = PI
	sign.scale = Vector3.ONE * 1.35
	root.add_child(sign)
	_add_light(root, Vector3(0.0, 4.5, -1.6), Color(0.95, 0.96, 1.0), 0.9, 12.0)


func _add_royal_rods_mural(root: Node3D, texture: Texture2D, side: float, pixel_size: float) -> void:
	var mural := Sprite3D.new()
	mural.texture = texture
	mural.pixel_size = pixel_size
	mural.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	mural.shaded = false
	mural.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mural.rotation.y = side * PI / 2.0
	mural.position = Vector3(side * 5.82, 2.15, 4.2)
	root.add_child(mural)


func _place_alongside(root: Node3D, stop: Vector3, away: Vector3) -> void:
	root.rotation.y = atan2(-away.z, away.x)
	var side := Vector3(-away.z, 0.0, away.x)
	root.position = stop - away * 4.0 + side * 7.2


func _build_garage(root: Node3D) -> void:
	_add_solid(root, Vector3(11.5, 5.4, 9.0), Vector3(-0.4, 2.7, 4.5), true)
	_add_apron(root, Vector3(8.4, 0.06, 4.6), Vector3(-0.3, 0.03, -2.2), Color(0.55, 0.54, 0.5), 0.92)
	_add_box(root, Vector3(3.5, 5.2, 0.32), Vector3(-4.25, 2.6, 0.0), _SHOP_WALL)
	_add_box(root, Vector3(2.0, 5.2, 0.32), Vector3(4.2, 2.6, 0.0), _SHOP_WALL)
	_add_box(root, Vector3(0.32, 5.2, 8.8), Vector3(-5.84, 2.6, 4.4), _SHOP_WALL)
	_add_box(root, Vector3(0.32, 5.2, 8.8), Vector3(5.04, 2.6, 4.4), _SHOP_WALL)
	_add_box(root, Vector3(11.2, 5.2, 0.32), Vector3(-0.4, 2.6, 8.8), _SHOP_WALL)
	_add_box(root, Vector3(5.9, 0.72, 0.32), Vector3(0.35, 4.84, 0.0), _SHOP_WALL)
	_add_box(root, Vector3(11.8, 0.24, 9.3), Vector3(-0.4, 5.44, 4.45), Color(0.34, 0.32, 0.28), 0.92)
	_garage_left = _garage_door(root, -1.05, -1.0)
	_garage_right = _garage_door(root, 1.75, 1.0)
	_add_light(root, Vector3(0.3, 3.4, -4.5), Color(1.0, 0.95, 0.86), 0.7, 14.0)


## `hinge_sign` is -1 for the left leaf and +1 for the right. The hinge is the outer edge.
func _garage_door(root: Node3D, center_x: float, hinge_sign: float) -> Node3D:
	var half := 1.35
	var hinge := Node3D.new()
	hinge.position = Vector3(center_x + hinge_sign * half, 0.0, -0.2)
	root.add_child(hinge)
	var leaf := -hinge_sign * half
	_add_box(hinge, Vector3(2.7, 4.5, 0.1), Vector3(leaf, 2.25, 0.0), _SHOP_DOOR, 0.42, 0.28)
	for i in 4:
		var rib_y := -1.5 + float(i) * 1.0
		_add_box(hinge, Vector3(2.35, 0.07, 0.04), Vector3(leaf, 2.25 + rib_y, -0.07), Color(0.62, 0.64, 0.68), 0.35, 0.5)
	var handle_x := leaf - hinge_sign * 1.15
	_add_box(hinge, Vector3(0.06, 0.42, 0.05), Vector3(handle_x, 2.05, -0.1), Color(0.18, 0.18, 0.2), 0.32, 0.75)
	return hinge


func _set_garage_doors_open() -> void:
	if _garage_left == null or _garage_right == null:
		return
	_garage_left.rotation.y = _DOOR_SWING
	_garage_right.rotation.y = -_DOOR_SWING


func _close_garage_doors() -> void:
	if _garage_left == null or _garage_right == null:
		return
	var doors := create_tween()
	doors.set_parallel(true)
	doors.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	doors.tween_property(_garage_left, "rotation:y", 0.0, _DOOR_OPEN_S)
	doors.tween_property(_garage_right, "rotation:y", 0.0, _DOOR_OPEN_S)


func _build_drive_in(root: Node3D) -> void:
	var is_stl := GameState.location == Locations.ST_LOUIS
	_add_solid(root, Vector3(16.4, 3.5, 6.4), Vector3(0.0, 1.75, 3.2), true)
	_add_apron(root, Vector3(17.2, 0.06, 6.4), Vector3(0.0, 0.03, -3.0), Color(0.14, 0.14, 0.15), 0.94)
	for i in 5:
		var x := -6.0 + float(i) * 3.0
		_add_box(root, Vector3(0.08, 0.02, 4.4), Vector3(x, 0.07, -2.6), Color(0.72, 0.72, 0.68), 0.6)
	if is_stl:
		_add_box_mat(root, Vector3(16.4, 3.3, 6.2), Vector3(0.0, 1.65, 3.1), _brick_material())
		_add_box(root, Vector3(17.0, 0.16, 6.8), Vector3(0.0, 3.4, 3.15), Color(0.14, 0.28, 0.22), 0.7)
		_add_box(root, Vector3(16.4, 0.14, 0.06), Vector3(0.0, 3.12, -0.04), Color(0.88, 0.85, 0.76), 0.45)
		_add_box(root, Vector3(16.4, 0.16, 0.06), Vector3(0.0, 0.12, -0.04), Color(0.88, 0.85, 0.76), 0.5)
	else:
		_add_box(root, Vector3(16.4, 3.3, 6.2), Vector3(0.0, 1.65, 3.1), _DINER_WALL)
		_add_box(root, Vector3(17.0, 0.16, 6.8), Vector3(0.0, 3.4, 3.15), Color(0.09, 0.08, 0.09), 0.7)
		_add_box(root, Vector3(16.4, 0.14, 0.06), Vector3(0.0, 3.12, -0.04), _DINER_RED, 0.45)
		_add_box(root, Vector3(16.4, 0.16, 0.06), Vector3(0.0, 0.12, -0.04), Color(0.38, 0.06, 0.07), 0.5)
	for i in 4:
		_diner_window(root, -6.0 + float(i) * 2.8, 2.2)
	_diner_window(root, 5.7, 2.5)
	_add_box(root, Vector3(2.2, 0.08, 0.5), Vector3(5.7, 1.02, -0.28), Color(0.72, 0.75, 0.78) if is_stl else Color(0.5, 0.28, 0.14), 0.55)
	_add_box(root, Vector3(2.3, 0.5, 0.06), Vector3(5.7, 3.42, -0.12), Color(0.07, 0.04, 0.03))
	var amber := Color(1.0, 0.62, 0.12)
	_add_box(root, Vector3(2.1, 0.04, 0.03), Vector3(5.7, 3.6, -0.16), amber, 0.3, 0.0, amber, 2.4)
	_add_box(root, Vector3(2.1, 0.04, 0.03), Vector3(5.7, 3.24, -0.16), amber, 0.3, 0.0, amber, 2.4)
	_add_label(root, "ORDER", Vector3(5.7, 3.42, -0.18), 36, 0.01, Color(2.6, 1.7, 0.35), Color(0.85, 0.32, 0.05), 5)
	_diner_awning(root)
	_diner_sign(root)


func _diner_window(root: Node3D, x: float, width: float) -> void:
	_add_box(root, Vector3(width, 1.55, 0.06), Vector3(x, 1.8, -0.02), Color(0.74, 0.75, 0.78), 0.32, 0.65)
	_add_box(root, Vector3(width - 0.14, 1.38, 0.04), Vector3(x, 1.8, -0.06), Color(0.5, 0.66, 0.78), 0.08, 0.12)


func _diner_awning(root: Node3D) -> void:
	var count := 14
	var x0 := -7.3
	var x1 := 3.9
	var stripe_w := (x1 - x0) / float(count)
	var is_stl := GameState.location == Locations.ST_LOUIS
	var green := Color(0.14, 0.28, 0.22)
	for i in count:
		var color: Color = green if is_stl else (_DINER_RED if i % 2 == 0 else Color(0.92, 0.9, 0.86))
		var x := x0 + stripe_w * (float(i) + 0.5)
		_add_box(root, Vector3(stripe_w + 0.02, 0.05, 1.25), Vector3(x, 2.58, -0.58), color, 0.55, 0.0, Color.BLACK, 0.0, Vector3(-0.28, 0.0, 0.0))
		if is_stl:
			_add_box(root, Vector3(0.04, 0.07, 1.25), Vector3(x0 + stripe_w * float(i), 2.59, -0.58), Color(0.1, 0.2, 0.16), 0.4, 0.0, Color.BLACK, 0.0, Vector3(-0.28, 0.0, 0.0))


func _diner_sign(root: Node3D) -> void:
	var is_stl := GameState.location == Locations.ST_LOUIS
	var metal := Color(0.2, 0.2, 0.22)
	_add_box(root, Vector3(0.1, 1.35, 0.1), Vector3(-4.8, 4.25, 0.1), metal, 0.4, 0.65)
	_add_box(root, Vector3(0.1, 1.35, 0.1), Vector3(4.8, 4.25, 0.1), metal, 0.4, 0.65)
	_add_box(root, Vector3(11.4, 1.4, 0.14), Vector3(0.0, 4.25, 0.02), Color(0.04, 0.02, 0.03))
	if is_stl:
		var tube := Color(0.2, 0.9, 1.0)
		_add_box(root, Vector3(10.2, 0.9, 0.04), Vector3(0.0, 4.25, -0.08), Color(0.04, 0.14, 0.16), 0.4, 0.0, Color(0.08, 0.4, 0.45), 0.9)
		_add_box(root, Vector3(10.8, 0.06, 0.04), Vector3(0.0, 4.88, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_box(root, Vector3(10.8, 0.06, 0.04), Vector3(0.0, 3.62, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_box(root, Vector3(0.06, 1.32, 0.04), Vector3(-5.4, 4.25, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_box(root, Vector3(0.06, 1.32, 0.04), Vector3(5.4, 4.25, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_label(root, "VAELOR'S EATS", Vector3(0.0, 4.35, -0.14), 46, 0.0115, Color(1.2, 2.4, 2.5), Color(0.1, 0.6, 0.7), 8)
		_add_label(root, "DRIVE - IN", Vector3(0.0, 3.82, -0.14), 28, 0.007, Color(2.6, 1.9, 0.4), Color(0.9, 0.4, 0.05), 5)
		var bulbs: Array[Color] = [
			Color(0.2, 0.9, 1.0),
			Color(1.0, 0.82, 0.28),
			Color(0.2, 0.9, 1.0),
			Color(1.0, 0.82, 0.28),
		]
		for i in 9:
			var color: Color = bulbs[i % bulbs.size()]
			var bx := -4.4 + float(i) * 1.1
			_add_sphere(root, 0.07, Vector3(bx, 5.05, -0.08), color, 0.3, 0.0, color, 2.2)
		_add_light(root, Vector3(0.0, 4.4, -1.2), Color(0.25, 0.85, 0.95), 1.3, 10.0)
	else:
		var tube := Color(1.0, 0.15, 0.28)
		_add_box(root, Vector3(10.2, 0.9, 0.04), Vector3(0.0, 4.25, -0.08), Color(0.45, 0.03, 0.07), 0.4, 0.0, Color(1.0, 0.12, 0.22), 0.9)
		_add_box(root, Vector3(10.8, 0.06, 0.04), Vector3(0.0, 4.88, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_box(root, Vector3(10.8, 0.06, 0.04), Vector3(0.0, 3.62, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_box(root, Vector3(0.06, 1.32, 0.04), Vector3(-5.4, 4.25, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_box(root, Vector3(0.06, 1.32, 0.04), Vector3(5.4, 4.25, -0.1), tube, 0.3, 0.0, tube, 2.8)
		_add_label(root, "CHRIS'S DRIVE-IN", Vector3(0.0, 4.25, -0.14), 48, 0.012, Color(2.4, 1.45, 1.55), Color(0.85, 0.08, 0.16), 8)
		var bulbs: Array[Color] = [
			Color(1.0, 0.16, 0.18),
			Color(1.0, 0.84, 0.22),
			Color(0.25, 0.95, 1.0),
			Color(0.35, 1.0, 0.42),
			Color(1.0, 0.38, 0.86),
		]
		for i in 9:
			var color: Color = bulbs[i % bulbs.size()]
			var bx := -4.4 + float(i) * 1.1
			_add_sphere(root, 0.07, Vector3(bx, 5.05, -0.08), color, 0.3, 0.0, color, 2.2)
		_add_light(root, Vector3(0.0, 4.4, -1.2), Color(1.0, 0.35, 0.45), 1.3, 10.0)


func _build_gas_station(root: Node3D) -> void:
	var is_stl := GameState.location == Locations.ST_LOUIS
	_add_solid(root, Vector3(10.4, 4.8, 5.6), Vector3(0.0, 2.4, 2.8), true)
	var brick := _brick_material()
	_add_apron(root, Vector3(9.2, 0.06, 5.2), Vector3(0.2, 0.03, -2.4), Color(0.58, 0.56, 0.52), 0.9)
	_add_box_mat(root, Vector3(10.2, 3.2, 0.28), Vector3(0.0, 1.6, 0.0), brick)
	_add_box_mat(root, Vector3(0.28, 3.2, 5.5), Vector3(-5.0, 1.6, 2.75), brick)
	_add_box_mat(root, Vector3(0.28, 3.2, 5.5), Vector3(5.0, 1.6, 2.75), brick)
	_add_box_mat(root, Vector3(10.2, 3.2, 0.28), Vector3(0.0, 1.6, 5.5), brick)
	var trim_col := Color(0.12, 0.26, 0.2) if is_stl else _GAS_BLUE
	var door_col := Color(0.18, 0.32, 0.24) if is_stl else Color(0.2, 0.4, 0.78)
	if is_stl:
		_add_box(root, Vector3(1.7, 1.35, 0.06), Vector3(-3.55, 1.75, -0.16), Color(0.12, 0.16, 0.14), 0.5)
		_add_label(root, "BURGERS", Vector3(-3.55, 1.95, -0.21), 18, 0.005, Color(1.0, 0.82, 0.24), Color(0.1, 0.1, 0.1), 3)
		_add_label(root, "& SODA", Vector3(-3.55, 1.55, -0.21), 16, 0.0048, Color(0.92, 0.9, 0.85), Color(0.1, 0.1, 0.1), 3)
	else:
		_add_box(root, Vector3(1.7, 1.35, 0.06), Vector3(-3.55, 1.75, -0.16), _GAS_YELLOW, 0.5)
	_add_box(root, Vector3(3.4, 1.7, 0.08), Vector3(-0.7, 1.9, -0.16), trim_col, 0.4)
	_add_box(root, Vector3(3.1, 1.4, 0.04), Vector3(-0.7, 1.9, -0.21), Color(0.62, 0.8, 0.9), 0.1, 0.08)
	_add_box(root, Vector3(1.25, 2.25, 0.08), Vector3(2.75, 1.15, -0.16), door_col, 0.42)
	_add_box(root, Vector3(0.7, 0.85, 0.03), Vector3(2.75, 1.55, -0.21), Color(0.7, 0.84, 0.95), 0.12, 0.08)
	_add_label(root, "OFFICE", Vector3(2.75, 1.55, -0.24), 20, 0.0065, Color(0.9, 0.95, 1.0), Color(0.08, 0.16, 0.35), 3)
	_add_box(root, Vector3(10.5, 0.12, 0.14), Vector3(0.0, 3.18, -0.1), trim_col, 0.5)
	var tiles := Color(0.42, 0.32, 0.24)
	_add_box(root, Vector3(10.6, 0.14, 3.2), Vector3(0.0, 4.2, 1.45), tiles, 0.86, 0.0, Color.BLACK, 0.0, Vector3(-0.7, 0.0, 0.0))
	_add_box(root, Vector3(10.6, 0.14, 3.2), Vector3(0.0, 4.2, 3.95), tiles, 0.86, 0.0, Color.BLACK, 0.0, Vector3(0.7, 0.0, 0.0))
	_add_box(root, Vector3(10.7, 0.1, 0.2), Vector3(0.0, 5.15, 2.7), Color(0.28, 0.29, 0.31), 0.7)
	for side_i in 2:
		var side := -1.0 if side_i == 0 else 1.0
		var sx := 5.28 * side
		_add_box(root, Vector3(0.1, 0.7, 3.0), Vector3(sx, 4.15, 1.45), trim_col, 0.5, 0.0, Color.BLACK, 0.0, Vector3(-0.7, 0.0, 0.0))
		_add_box(root, Vector3(0.1, 0.7, 3.0), Vector3(sx, 4.15, 3.95), trim_col, 0.5, 0.0, Color.BLACK, 0.0, Vector3(0.7, 0.0, 0.0))
	_gas_pump(root, Vector3(-1.5, 0.08, -2.3), "regular")
	_gas_pump(root, Vector3(0.7, 0.08, -2.3), "super")
	_gas_sign(root)


## The gas station scene's pump (gas_pump.gd) on a concrete island, its front to the street.
func _gas_pump(root: Node3D, pos: Vector3, id: String) -> void:
	_add_box(root, Vector3(1.1, 0.1, 0.8), pos + Vector3(0.0, 0.05, 0.0), Color(0.78, 0.76, 0.72), 0.55)
	var model := _GasPump.make(id)
	if model == null:
		return
	model.name = "Pump" + id.capitalize()
	model.position = pos + Vector3(0.0, 0.1, 0.0)
	model.rotation.y = PI
	root.add_child(model)


func _gas_sign(root: Node3D) -> void:
	var board := Color(0.04, 0.08, 0.06)
	var is_stl := GameState.location == Locations.ST_LOUIS
	_add_cylinder(root, 0.09, 6.0, Vector3(6.5, 3.0, -0.35), Color(0.38, 0.26, 0.16), 0.75)
	if is_stl:
		_add_box(root, Vector3(2.6, 1.8, 0.1), Vector3(6.5, 5.55, -0.35), Color(0.12, 0.24, 0.18), 0.35, 0.0, Color(0.1, 0.45, 0.3), 0.25)
		_add_box(root, Vector3(2.54, 1.74, 0.11), Vector3(6.5, 5.55, -0.35), Color(0.08, 0.08, 0.08), 0.6)

		var logo_mat := StandardMaterial3D.new()
		logo_mat.albedo_texture = _STL_GAS_LOGO_TEX
		logo_mat.roughness = 0.4
		logo_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var quad_mesh := QuadMesh.new()
		quad_mesh.size = Vector2(2.5, 1.7)
		quad_mesh.material = logo_mat

		var front_quad := MeshInstance3D.new()
		front_quad.name = "LogoFront"
		front_quad.mesh = quad_mesh
		front_quad.position = Vector3(6.5, 5.55, -0.29)
		front_quad.rotation.y = PI
		root.add_child(front_quad)

		var back_quad := MeshInstance3D.new()
		back_quad.name = "LogoBack"
		back_quad.mesh = quad_mesh
		back_quad.position = Vector3(6.5, 5.55, -0.41)
		root.add_child(back_quad)

		_add_sphere(root, 0.08, Vector3(6.5, 6.65, -0.4), Color(1.0, 0.9, 0.6), 0.3, 0.0, Color(1.0, 0.85, 0.45), 1.8)
		_add_light(root, Vector3(6.5, 5.6, -1.3), Color(1.0, 0.82, 0.4), 0.9, 8.0)
	else:
		var glow := Color(1.4, 1.05, 0.2)
		var green := Color(0.15, 0.72, 0.22)
		_add_box(root, Vector3(2.4, 1.75, 0.1), Vector3(6.5, 5.55, -0.35), _GAS_YELLOW, 0.35, 0.0, glow, 0.3)
		_add_box(root, Vector3(2.05, 1.4, 0.06), Vector3(6.5, 5.55, -0.44), board)
		_add_label(root, "Chris'", Vector3(6.85, 5.9, -0.5), 40, 0.01, glow, board, 5)
		_add_label(root, "Gas", Vector3(6.85, 5.25, -0.5), 46, 0.011, glow, board, 5)
		_add_box(root, Vector3(0.62, 0.16, 0.05), Vector3(5.75, 5.78, -0.5), green, 0.4, 0.0, Color(0.25, 1.0, 0.4), 0.55, Vector3(0.0, 0.0, 0.62))
		_add_box(root, Vector3(0.62, 0.16, 0.05), Vector3(5.75, 5.32, -0.5), green, 0.4, 0.0, Color(0.25, 1.0, 0.4), 0.55, Vector3(0.0, 0.0, -0.62))
		_add_sphere(root, 0.08, Vector3(6.5, 6.55, -0.4), Color(1.0, 0.9, 0.6), 0.3, 0.0, Color(1.0, 0.85, 0.45), 1.8)
		_add_light(root, Vector3(6.5, 5.6, -1.3), Color(1.0, 0.82, 0.4), 0.9, 8.0)


func _brick_material() -> StandardMaterial3D:
	var image := Image.create(16, 8, false, Image.FORMAT_RGB8)
	var mortar := Color(0.76, 0.7, 0.62)
	var a := Color(0.62, 0.24, 0.16)
	var b := Color(0.48, 0.18, 0.13)
	for y in 8:
		for x in 16:
			var row := int(y / 4)
			var shifted := (x + (8 if row % 2 == 1 else 0)) % 16
			var in_brick := (y % 4) < 3 and shifted < 15
			var color := mortar
			if in_brick:
				color = a if (int(x / 4) + row) % 2 == 0 else b
			image.set_pixel(x, y, color)
	var tex := ImageTexture.create_from_image(image)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = tex
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	mat.uv1_scale = Vector3(2.4, 1.5, 2.4)
	mat.roughness = 0.9
	return mat


func _add_box(parent: Node3D, size: Vector3, pos: Vector3, albedo: Color, rough: float = 0.82, metal: float = 0.0, emission: Color = Color.BLACK, energy: float = 0.0, rot: Vector3 = Vector3.ZERO, shadow: bool = true) -> void:
	if _batching:
		var batch := _batch_for(parent, shadow and size.y >= 0.1)
		batch.set_look(albedo, rough, metal, emission, energy)
		batch.add_box(size, parent.transform * Transform3D(Basis.from_euler(rot), pos))
		return
	_add_box_mat(parent, size, pos, _shared_material(albedo, rough, metal, emission, energy), rot, shadow)


## Boxes that look alike share one material, so they can be drawn together.
func _shared_material(albedo: Color, rough: float, metal: float, emission: Color, energy: float) -> StandardMaterial3D:
	var key := [albedo, rough, metal, emission if energy > 0.0 else Color.BLACK, energy]
	var mat: StandardMaterial3D = _box_materials.get(key)
	if mat != null:
		return mat
	mat = StandardMaterial3D.new()
	mat.albedo_color = albedo
	mat.roughness = rough
	mat.metallic = metal
	if energy > 0.0:
		mat.emission_enabled = true
		mat.emission = emission
		mat.emission_energy_multiplier = energy
	_box_materials[key] = mat
	return mat


## The merged mesh for the cell `parent` stands in. `parent` is a direct child of this scene.
func _batch_for(parent: Node3D, shadow: bool) -> _BoxBatch:
	var key := Vector3i(floori(parent.position.x / _BATCH_CELL), floori(parent.position.z / _BATCH_CELL), 1 if shadow else 0)
	var batch: _BoxBatch = _batches.get(key)
	if batch == null:
		batch = _BoxBatch.new()
		_batches[key] = batch
	return batch


## Turns every batch into a mesh in the scene. Each cell draws in two calls: what casts
## shadows, and the facade trim that does not.
func _flush_batches() -> void:
	for key: Vector3i in _batches:
		var batch: _BoxBatch = _batches[key]
		var mesh := batch.commit()
		if mesh == null:
			continue
		var mi := MeshInstance3D.new()
		mi.name = "Blocks_%d_%d_%s" % [key.x, key.y, "solid" if key.z == 1 else "trim"]
		mi.mesh = mesh
		if key.z == 0:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
	_batches.clear()


## The slab in front of a place, noted so skid marks can lie on top of it.
func _add_apron(root: Node3D, size: Vector3, pos: Vector3, albedo: Color, rough: float) -> void:
	_add_box(root, size, pos, albedo, rough)
	_aprons.append({"root": root, "middle": pos, "half": size * 0.5})


func _add_box_mat(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot: Vector3 = Vector3.ZERO, shadow: bool = true) -> void:
	if _batching:
		var batch := _batch_for(parent, shadow and size.y >= 0.1)
		batch.set_look_from(mat)
		batch.add_box(size, parent.transform * Transform3D(Basis.from_euler(rot), pos))
		return
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	mi.rotation = rot
	if not shadow or size.y < 0.1:
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)


func _add_sphere(parent: Node3D, radius: float, pos: Vector3, albedo: Color, rough: float, metal: float, emission: Color = Color.BLACK, energy: float = 0.0) -> void:
	var mi := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = radius
	mesh.height = radius * 2.0
	mesh.radial_segments = 12
	mesh.rings = 8
	var mat := StandardMaterial3D.new()
	mat.albedo_color = albedo
	mat.roughness = rough
	mat.metallic = metal
	if energy > 0.0:
		mat.emission_enabled = true
		mat.emission = emission
		mat.emission_energy_multiplier = energy
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)


func _add_cylinder(parent: Node3D, radius: float, height: float, pos: Vector3, albedo: Color, rough: float) -> void:
	if _batching:
		var batch := _batch_for(parent, true)
		batch.set_look(albedo, rough, 0.0)
		batch.add_post(radius, radius, height, 10, parent.transform * Transform3D(Basis.IDENTITY, pos - Vector3.UP * height * 0.5))
		return
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 10
	var mat := StandardMaterial3D.new()
	mat.albedo_color = albedo
	mat.roughness = rough
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)


func _add_label(parent: Node3D, text: String, pos: Vector3, font_size: int, pixel: float, color: Color, outline: Color, outline_px: int) -> void:
	var label := Label3D.new()
	label.text = text
	label.font_size = font_size
	label.pixel_size = pixel
	label.modulate = color
	label.outline_modulate = outline
	label.outline_size = outline_px
	label.shaded = false
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.alpha_cut = Label3D.ALPHA_CUT_DISCARD
	label.position = pos
	label.rotation.y = PI
	parent.add_child(label)


func _add_light(parent: Node3D, pos: Vector3, color: Color, energy: float, range_m: float) -> void:
	var light := OmniLight3D.new()
	light.position = pos
	light.light_color = color
	light.light_energy = energy
	light.omni_range = range_m
	light.shadow_enabled = false
	parent.add_child(light)


func _build_blocks(track: Dictionary) -> void:
	var glass := _glass_material(false)
	var lit := _glass_material(true)
	var frame := _facade_material(_FRAME_COLOR, 0.55, 0.2)
	var trim := _facade_material(_HOUSE_TRIM, 0.6, 0.0)
	var doors: Array[Material] = []
	for color in _DOOR_COLORS:
		doors.append(_facade_material(color, 0.5, 0.04))
	var signs: Array[Material] = []
	for color in _SIGN_COLORS:
		signs.append(_facade_material(color, 0.45, 0.0))
	var index := 0
	_batching = true
	for raw: Dictionary in track.get("buildings", []):
		var block: Dictionary = raw
		if str(block.get("sign", "")) == "POLICE":
			_build_police_station(block)
		else:
			_build_city_building(block, index, glass, lit, frame, trim, doors, signs)
		index += 1
	_batching = false
	_flush_batches()


## Across the drive-in's road, on the south side. The front faces that road, and the
## lot in front runs out to the curb.
func _build_police_station(block: Dictionary) -> void:
	var wide := float(block["w"])
	var deep := float(block["d"])
	var tall := float(block["h"])
	var stone := Color(0.62, 0.64, 0.66)
	var root := Node3D.new()
	root.name = "PoliceStation"
	root.position = Vector3(float(block["x"]), 0.0, float(block["y"]))
	add_child(root)
	_add_lot(root, Vector3.ZERO, Vector2(wide, deep), [])
	_add_solid(root, Vector3(wide, tall, deep), Vector3(0.0, tall * 0.5, 0.0), true)
	_add_box(root, Vector3(wide, tall, deep), Vector3(0.0, tall * 0.5, 0.0), stone, 0.88)
	_add_box(root, Vector3(wide + 0.3, 0.35, deep + 0.3), Vector3(0.0, tall + 0.16, 0.0), stone.darkened(0.28), 0.9)
	var blue := Color(0.12, 0.22, 0.55)
	_add_box(root, Vector3(wide, 0.7, 0.16), Vector3(0.0, tall - 0.55, deep * 0.5 + 0.02), blue, 0.45)
	_add_facade_label(root, "POLICE", Vector3(0.0, tall - 0.55, deep * 0.5 + 0.16), 2, 64, 0.012, Color(0.95, 0.93, 0.86), blue.darkened(0.4))
	_add_box(root, Vector3(4.2, 3.1, 0.12), Vector3(-3.4, 1.7, deep * 0.5 + 0.04), Color(0.2, 0.24, 0.3), 0.55)
	_police_window(root, wide, deep, 2, 3.2, 1.7, 3.6, 2.2)
	_add_box(root, Vector3(1.4, 1.4, 0.08), Vector3(0.0, 1.15, deep * 0.5 + 0.06), Color(0.16, 0.18, 0.22), 0.5)
	for face: int in [0, 1]:
		for along: float in [-deep * 0.22, deep * 0.22]:
			_police_window(root, wide, deep, face, along, 1.85, 1.35, 1.65)
	for along: float in [-wide * 0.28, 0.0, wide * 0.28]:
		_police_window(root, wide, deep, 3, along, 1.85, 1.45, 1.65)
	var lamp := Color(0.25, 0.45, 1.0)
	_add_box(root, Vector3(0.35, 0.35, 0.35), Vector3(0.0, tall + 1.15, 0.0), lamp, 0.3, 0.0, lamp, 1.4)
	_add_box(root, Vector3(0.12, 0.85, 0.12), Vector3(0.0, tall + 0.58, 0.0), Color(0.15, 0.16, 0.18), 0.4)
	var face_z := deep * 0.5
	var to_curb := _nearest_curb(Vector2(root.position.x, root.position.z + face_z + 0.4))
	var apron_d := clampf(to_curb + 0.4, 2.4, 8.0)
	_add_apron(root, Vector3(wide + 2.0, 0.06, apron_d), Vector3(0.0, 0.03, face_z + apron_d * 0.5), Color(0.45, 0.45, 0.43), 0.94)


## Glass with a frame and jail bars. `face` is 0 +X, 1 -X, 2 +Z, 3 -Z.
func _police_window(root: Node3D, wide: float, deep: float, face: int, along: float, y: float, win_w: float, win_h: float) -> void:
	var frame := Color(0.16, 0.17, 0.19)
	var glass := Color(0.55, 0.7, 0.82)
	var bar := Color(0.2, 0.21, 0.24)
	_add_box(root, _face_size(face, win_w + 0.14, win_h + 0.14, 0.06), _face_pos(wide, deep, face, along, y, 0.02), frame, 0.4, 0.35)
	_add_box(root, _face_size(face, win_w, win_h, 0.04), _face_pos(wide, deep, face, along, y, 0.05), glass, 0.12, 0.05)
	var count := maxi(int(floor(win_w / 0.26)), 4)
	for i in count:
		var bx := -win_w * 0.5 + win_w * (float(i) + 0.5) / float(count)
		_add_box(root, _face_size(face, 0.04, win_h - 0.08, 0.03), _face_pos(wide, deep, face, along + bx, y, 0.1), bar, 0.32, 0.8)
	_add_box(root, _face_size(face, win_w - 0.06, 0.04, 0.03), _face_pos(wide, deep, face, along, y, 0.1), bar, 0.32, 0.8)


## The city's set pieces from the map's `landmarks` (docs/track-format.md).
func _build_landmarks(track: Dictionary) -> void:
	var index := 0
	_batching = true
	for raw: Dictionary in track.get("landmarks", []):
		var landmark: Dictionary = raw
		var root := Node3D.new()
		root.name = "%s%d" % [str(landmark["kind"]).capitalize(), index]
		root.position = Vector3(float(landmark["x"]), 0.0, float(landmark["y"]))
		add_child(root)
		match str(landmark["kind"]):
			"arch":
				_build_arch(root, float(landmark["h"]))
			"river":
				_build_river(root, TrackFile.landmark_footprint(landmark))
			"park":
				_build_park(root, float(landmark["w"]), float(landmark["d"]))
			"lot":
				_build_parking_lot(root, float(landmark["w"]), float(landmark["d"]))
			"stadium":
				_build_stadium(root, float(landmark["r"]), float(landmark["h"]))
			"courthouse":
				_build_courthouse(root, float(landmark["w"]), float(landmark["h"]))
			"church":
				_build_church(root, float(landmark["w"]), float(landmark["d"]), float(landmark["h"]), index)
			"smokestack":
				_build_smokestack(root, float(landmark["r"]), float(landmark["h"]))
		index += 1
	_batching = false
	_flush_batches()


## The Gateway Arch, its legs north and south of the root. Stainless steel, as one mesh of
## three faces swept along the curve. Only its feet are solid; a car drives under it.
func _build_arch(root: Node3D, tall: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var east := Vector3.RIGHT
	var rings: Array[PackedVector3Array] = []
	var tangents: Array[Vector3] = []
	for i in _ARCH_STEPS + 1:
		var u := lerpf(-1.0, 1.0, float(i) / float(_ARCH_STEPS))
		var middle := Vector3(0.0, tall * (_ARCH_TOP - _ARCH_A * (cosh(_ARCH_C * u) - 1.0)), tall * _ARCH_HALF * u)
		var tangent := Vector3(0.0, -tall * _ARCH_A * _ARCH_C * sinh(_ARCH_C * u), tall * _ARCH_HALF).normalized()
		var outward := Vector3(0.0, tangent.z, -tangent.y)
		var side := tall * _ARCH_CROWN * sqrt(cosh(_ARCH_C * u))
		var inner := middle - outward * side * sqrt(3.0) / 6.0
		var ring := PackedVector3Array([
			inner + east * side * 0.5,
			inner - east * side * 0.5,
			middle + outward * side * sqrt(3.0) / 3.0,
		])
		rings.append(ring)
		tangents.append(tangent)
	for i in _ARCH_STEPS:
		for k in 3:
			var a0 := rings[i][k]
			var b0 := rings[i][(k + 1) % 3]
			var a1 := rings[i + 1][k]
			var b1 := rings[i + 1][(k + 1) % 3]
			var center := (rings[i][0] + rings[i][1] + rings[i][2]) / 3.0
			var normal := (b0 - a0).cross(tangents[i]).normalized()
			if normal.dot((a0 + b0) * 0.5 - center) < 0.0:
				normal = -normal
			for corner: Vector3 in [a0, b0, b1, a0, b1, a1]:
				st.set_normal(normal)
				st.add_vertex(corner)
	var steel := StandardMaterial3D.new()
	steel.albedo_color = _ARCH_STEEL
	steel.metallic = 0.85
	steel.roughness = 0.24
	steel.cull_mode = BaseMaterial3D.CULL_DISABLED
	var arch := MeshInstance3D.new()
	arch.name = "Arch"
	arch.mesh = st.commit()
	arch.material_override = steel
	root.add_child(arch)
	var foot := tall * TrackFile.ARCH_FOOT
	for end: float in [-1.0, 1.0]:
		var at := Vector3(0.0, 4.0, tall * _ARCH_HALF * end)
		_add_solid(root, Vector3(foot, 8.0, foot), at, true)
		_add_lot(root, Vector3(at.x, 0.0, at.z), Vector2(foot, foot), [])


## The river past the near bank of the town's ground, its cobbled levee sloping down to the
## water from a low wall that keeps cars out, and the far shore's trees.
func _build_river(root: Node3D, water: Rect2) -> void:
	var middle := water.get_center()
	# Toward the town, from the bank.
	var inland := Vector2.ZERO
	var bank := 0.0
	if _ground_area.end.x <= water.position.x + 0.5:
		inland = Vector2.LEFT
		bank = water.position.x
	elif _ground_area.position.x >= water.end.x - 0.5:
		inland = Vector2.RIGHT
		bank = water.end.x
	elif _ground_area.end.y <= water.position.y + 0.5:
		inland = Vector2.UP
		bank = water.position.y
	elif _ground_area.position.y >= water.end.y - 0.5:
		inland = Vector2.DOWN
		bank = water.end.y
	var surface := MeshInstance3D.new()
	surface.name = "Water"
	var plane := PlaneMesh.new()
	plane.size = water.size
	surface.mesh = plane
	var wet := StandardMaterial3D.new()
	wet.albedo_color = _RIVER_WATER
	wet.roughness = 0.42
	wet.metallic_specular = 0.3
	surface.material_override = wet
	surface.position = Vector3(0.0, _RIVER_WATER_Y, 0.0)
	root.add_child(surface)
	if inland == Vector2.ZERO:
		return
	var across_x := inland.x != 0.0
	var length := water.size.y if across_x else water.size.x
	# The wall and levee run only along the town's own grass.
	var town_from := _ground_area.position.y if across_x else _ground_area.position.x
	var town_to := _ground_area.end.y if across_x else _ground_area.end.x
	var town_mid := (town_from + town_to) * 0.5
	var town_len := town_to - town_from
	var out := Vector3(-inland.x, 0.0, -inland.y)
	var bank_at := Vector3(bank - middle.x, 0.0, town_mid - middle.y) if across_x else Vector3(town_mid - middle.x, 0.0, bank - middle.y)
	var drop := absf(_RIVER_WATER_Y) + 0.8
	var slope := atan2(drop, _LEVEE_RUN)
	var levee_len := sqrt(drop * drop + _LEVEE_RUN * _LEVEE_RUN)
	var cobble := Color(0.46, 0.44, 0.4)
	var levee_at := bank_at + out * _LEVEE_RUN * 0.5 + Vector3.UP * (-drop * 0.5 - 0.2)
	var levee_size := Vector3(levee_len, 0.4, town_len) if across_x else Vector3(town_len, 0.4, levee_len)
	var tilt := Vector3(0.0, 0.0, -slope * out.x) if across_x else Vector3(slope * out.z, 0.0, 0.0)
	_add_box(root, levee_size, levee_at, cobble, 0.95, 0.0, Color.BLACK, 0.0, tilt)
	var stone := Color(0.62, 0.6, 0.55)
	var wall_at := bank_at - out * 0.4 + Vector3.UP * 0.45
	var wall_size := Vector3(0.5, 0.9, town_len) if across_x else Vector3(town_len, 0.9, 0.5)
	_add_box(root, wall_size, wall_at, stone, 0.9)
	_add_solid(root, wall_size + Vector3.UP * 1.2, wall_at + Vector3.UP * 0.6, true)
	var far := MeshInstance3D.new()
	far.name = "FarShore"
	var shore := BoxMesh.new()
	var shore_deep := 600.0
	shore.size = Vector3(shore_deep, 1.0, length) if across_x else Vector3(length, 1.0, shore_deep)
	shore.material = _GroundMaterial.grass()
	far.mesh = shore
	var far_edge := Vector3((water.size.x * 0.5 + shore_deep * 0.5) * out.x, -0.5, (water.size.y * 0.5 + shore_deep * 0.5) * out.z)
	far.position = far_edge
	root.add_child(far)
	var trees: Array[Vector2] = []
	var big: Array[Vector2] = []
	var shore_line := (water.size.x if across_x else water.size.y) * 0.5 + 14.0
	var count := int(town_len * 1.6 / 11.0)
	for i in count:
		var n := _facade_hash(i, 11, 5, 2)
		var run := -town_len * 0.8 + float(i) * 11.0 + float(n % 7) - 3.0
		var back := shore_line + float(n % 13)
		var spot := Vector2(middle.x + back * out.x, middle.y + run) if across_x else Vector2(middle.x + run, middle.y + back * out.z)
		if n % 3 == 0:
			big.append(spot)
		else:
			trees.append(spot)
	var empty: Array[Vector2] = []
	var grove := Node3D.new()
	grove.name = "ShoreTrees"
	add_child(grove)
	_StreetScenery.add_flat_trees(grove, trees, big, empty)


## Grass and two gravel paths crossing at the middle. Its trees are planted with the street trees.
func _build_park(root: Node3D, wide: float, deep: float) -> void:
	_add_box(root, Vector3(2.6, 0.04, deep - 1.0), Vector3(0.0, 0.02, 0.0), _PARK_PATH, 0.95, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	_add_box(root, Vector3(wide - 1.0, 0.04, 2.6), Vector3(0.0, 0.02, 0.0), _PARK_PATH, 0.95, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)


## A downtown surface lot where a building came down: asphalt, painted stalls along two sides,
## and the attendant's booth.
func _build_parking_lot(root: Node3D, wide: float, deep: float) -> void:
	_add_apron(root, Vector3(wide, 0.06, deep), Vector3(0.0, 0.03, 0.0), Color(0.19, 0.19, 0.2), 0.94)
	var paint := Color(0.86, 0.85, 0.8)
	var stalls := int(floor((wide - 2.0) / 2.8))
	for row: float in [-1.0, 1.0]:
		for i in stalls + 1:
			var x := -float(stalls) * 1.4 + float(i) * 2.8
			_add_box(root, Vector3(0.12, 0.02, 4.8), Vector3(x, 0.07, row * (deep * 0.5 - 2.9)), paint, 0.6, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	var booth := Vector3(wide * 0.5 - 1.6, 0.0, 0.0)
	_add_box(root, Vector3(1.8, 2.3, 1.8), booth + Vector3.UP * 1.15, Color(0.9, 0.88, 0.8), 0.7)
	_add_box(root, Vector3(2.2, 0.16, 2.2), booth + Vector3.UP * 2.38, Color(0.55, 0.12, 0.1), 0.6)
	_add_box(root, Vector3(0.06, 0.8, 1.2), booth + Vector3(-0.92, 1.5, 0.0), Color(0.45, 0.6, 0.72), 0.12, 0.1)
	_add_solid(root, Vector3(1.8, 2.4, 1.8), booth + Vector3.UP * 1.2, true)
	_add_lot(root, booth, Vector2(1.8, 1.8), [])


## Busch Memorial Stadium: a round concrete bowl with tall slots in its wall, a crown of
## arches along its rim echoing the Arch, and the field inside.
func _build_stadium(root: Node3D, radius: float, tall: float) -> void:
	var count := 48
	var chord := TAU * radius / float(count)
	var concrete := Color(0.84, 0.82, 0.78)
	var slot := Color(0.2, 0.2, 0.22)
	var seats := Color(0.5, 0.12, 0.12)
	var rake := 14.0
	var pitch := atan2(tall - 3.0, rake)
	for i in count:
		var turn := TAU * float(i) / float(count)
		var out := Vector3(sin(turn), 0.0, cos(turn))
		var spin := Vector3(0.0, turn, 0.0)
		_add_box(root, Vector3(chord + 0.1, tall, 1.2), out * radius + Vector3.UP * tall * 0.5, concrete, 0.85, 0.0, Color.BLACK, 0.0, spin)
		_add_box(root, Vector3(chord * 0.42, tall * 0.62, 0.1), out * (radius + 0.64) + Vector3.UP * tall * 0.46, slot, 0.7, 0.0, Color.BLACK, 0.0, spin, false)
		var rim := out * (radius + 0.1)
		var side := Vector3(cos(turn), 0.0, -sin(turn)) * chord * 0.5
		for end: float in [-1.0, 1.0]:
			_add_box(root, Vector3(0.3, 2.8, 0.3), rim + side * end + Vector3.UP * (tall + 1.4), concrete, 0.8, 0.0, Color.BLACK, 0.0, spin)
		_add_box(root, Vector3(chord * 0.6, 0.3, 0.3), rim + Vector3.UP * (tall + 3.1), concrete, 0.8, 0.0, Color.BLACK, 0.0, spin)
		for end: float in [-1.0, 1.0]:
			_add_box(root, Vector3(chord * 0.32, 0.3, 0.3), rim + side * end * 0.72 + Vector3.UP * (tall + 2.85), concrete, 0.8, 0.0, Color.BLACK, 0.0, spin + Vector3(0.0, 0.0, -0.5 * end))
		var stand := out * (radius - 0.6 - rake * 0.5) + Vector3.UP * (1.5 + (tall - 3.0) * 0.5)
		_add_box(root, Vector3(chord * (radius - rake * 0.5) / radius + 0.2, 0.5, sqrt(rake * rake + (tall - 3.0) * (tall - 3.0))), stand, seats, 0.8, 0.0, Color.BLACK, 0.0, Vector3(-pitch, turn, 0.0))
	var field := MeshInstance3D.new()
	field.name = "Field"
	var disc := CylinderMesh.new()
	disc.top_radius = radius - rake
	disc.bottom_radius = radius - rake
	disc.height = 0.1
	disc.radial_segments = 48
	var turf := StandardMaterial3D.new()
	turf.albedo_color = Color(0.2, 0.44, 0.18)
	turf.roughness = 0.95
	field.mesh = disc
	field.material_override = turf
	field.position = Vector3.UP * 0.05
	root.add_child(field)
	_add_solid_round(root, radius + 0.7, tall, Vector3.UP * tall * 0.5)
	_add_lot(root, Vector3.ZERO, Vector2.ONE * radius * 2.0, [])


## The Old Courthouse: a limestone cross under low gables, a portico of columns at each end,
## and a drum and dark dome over the middle.
func _build_courthouse(root: Node3D, wide: float, tall: float) -> void:
	var limestone := Color(0.86, 0.83, 0.74)
	var dome := Color(0.24, 0.3, 0.29)
	var roof := Color(0.4, 0.4, 0.4)
	var dark := Color(0.16, 0.16, 0.18)
	var reach := wide - 2.6
	var arm := wide * 0.42
	for turn: float in [0.0, PI * 0.5]:
		var spin := Basis(Vector3.UP, turn)
		var size := spin * Vector3(reach, tall, arm)
		_add_box(root, size.abs(), Vector3.UP * tall * 0.5, limestone, 0.85)
		_add_box(root, (spin * Vector3(reach + 0.5, 0.5, arm + 0.5)).abs(), Vector3.UP * (tall + 0.25), limestone.darkened(0.1), 0.85)
		var at := Transform3D(spin, Vector3.UP * (tall + 0.5))
		_add_roof(root, reach + 0.5, arm + 0.5, arm * 0.24, (reach + 0.5) * 0.5, at, roof, true, false)
		_add_roof(root, reach + 0.5, arm + 0.5, arm * 0.24, (reach + 0.5) * 0.5, at, limestone, false, true)
		_add_solid(root, size.abs(), Vector3.UP * tall * 0.5, true)
		for end: float in [-1.0, 1.0]:
			var front := spin * Vector3(end * (wide * 0.5 - 0.7), 0.0, 0.0)
			var across := spin * Vector3(0.0, 0.0, 1.0)
			for k in 4:
				var offset := (float(k) - 1.5) * arm * 0.28
				_add_cylinder(root, 0.32, tall - 0.6, front + across * offset + Vector3.UP * (tall - 0.6) * 0.5, limestone.lightened(0.05), 0.8)
			for k in 3:
				var offset := (float(k) - 1.0) * arm * 0.3
				var face := spin * Vector3(end * reach * 0.5, 0.0, 0.0)
				var glass := (spin * Vector3(0.1, tall * 0.42, 1.1)).abs()
				_add_box(root, glass, face + spin * Vector3(end * 0.05, 0.0, 0.0) + across * offset + Vector3.UP * tall * 0.4, dark, 0.4, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	var drum_r := wide * 0.17
	var drum_h := tall * 0.55
	_add_cylinder(root, drum_r, drum_h, Vector3.UP * (tall + drum_h * 0.5), limestone, 0.82)
	for k in 12:
		var a := TAU * float(k) / 12.0
		_add_cylinder(root, 0.2, drum_h - 0.6, Vector3(sin(a), 0.0, cos(a)) * (drum_r + 0.4) + Vector3.UP * (tall + drum_h * 0.5), limestone.lightened(0.05), 0.8)
	_add_cylinder(root, drum_r + 0.7, 0.4, Vector3.UP * (tall + drum_h), limestone.darkened(0.1), 0.85)
	_add_sphere(root, drum_r * 1.02, Vector3.UP * (tall + drum_h + 0.2), dome, 0.45, 0.4)
	var lantern := tall + drum_h + 0.2 + drum_r
	_add_cylinder(root, 0.6, 2.2, Vector3.UP * (lantern + 1.0), limestone, 0.8)
	_add_sphere(root, 0.7, Vector3.UP * (lantern + 2.4), dome, 0.45, 0.4)
	_add_lot(root, Vector3.ZERO, Vector2(wide, wide), [])


## A brick church, its nave under a steep gable, with its bell tower and spire at the end
## nearest a street.
func _build_church(root: Node3D, wide: float, deep: float, tall: float, index: int) -> void:
	var bricks: Array[Color] = [Color(0.5, 0.22, 0.17), Color(0.62, 0.32, 0.22), Color(0.72, 0.64, 0.52)]
	var brick: Color = bricks[index % bricks.size()]
	var slate := Color(0.22, 0.23, 0.25)
	var spire_color := Color(0.3, 0.46, 0.4) if index % 2 == 0 else slate
	var dark := Color(0.12, 0.12, 0.15)
	var long_x := wide >= deep
	var length := wide if long_x else deep
	var span := deep if long_x else wide
	var axis := Vector3.RIGHT if long_x else Vector3.BACK
	var center := Vector2(root.position.x, root.position.z)
	var front := 1.0
	var ahead := Vector2(axis.x, axis.z) * length * 0.5
	if _nearest_curb(center - ahead) < _nearest_curb(center + ahead):
		front = -1.0
	_add_lot(root, Vector3.ZERO, Vector2(wide, deep), [])
	_add_solid(root, Vector3(wide, tall, deep), Vector3.UP * tall * 0.5, true)
	_add_box(root, Vector3(wide, tall, deep), Vector3.UP * tall * 0.5, brick, 0.9)
	var turn := Basis.IDENTITY if long_x else Basis(Vector3.UP, PI * 0.5)
	var at := Transform3D(turn, Vector3.UP * tall)
	_add_roof(root, length + 0.3, span + 0.8, span * 0.55, (length + 0.3) * 0.5, at, slate, true, false)
	_add_roof(root, length + 0.3, span + 0.8, span * 0.55, (length + 0.3) * 0.5, at, brick, false, true)
	var side := Vector3(-axis.z, 0.0, axis.x)
	var tower := span * 0.46
	var windows := int(floor(length / 3.4))
	for k in windows:
		var along := -length * 0.5 + 3.4 * (float(k) + 0.5)
		if along * front > length * 0.5 - tower - 0.6:
			continue
		for s: float in [-1.0, 1.0]:
			var pane := (turn * Vector3(1.0, tall * 0.5, 0.08)).abs()
			_add_box(root, pane, axis * along + side * s * (span * 0.5 + 0.03) + Vector3.UP * tall * 0.5, dark, 0.3, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	var tower_h := tall * 2.3
	var foot := axis * front * (length * 0.5 - tower * 0.5)
	_add_box(root, Vector3(tower, tower_h, tower), foot + Vector3.UP * tower_h * 0.5, brick.darkened(0.05), 0.9)
	_add_solid(root, Vector3(tower, tower_h, tower), foot + Vector3.UP * tower_h * 0.5, true)
	_add_box(root, Vector3(tower + 0.3, 0.3, tower + 0.3), foot + Vector3.UP * tower_h, brick.darkened(0.25), 0.9)
	for face in 4:
		var louver := _face_pos(tower, tower, face, 0.0, tower_h - 2.2, 0.03)
		_add_box(root, _face_size(face, tower * 0.4, 2.0, 0.06), foot + louver, dark, 0.5, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	var door_face := 0
	if long_x:
		door_face = 0 if front > 0.0 else 1
	else:
		door_face = 2 if front > 0.0 else 3
	_add_box(root, _face_size(door_face, 1.6, 2.8, 0.08), foot + _face_pos(tower, tower, door_face, 0.0, 1.4, 0.04), Color(0.3, 0.14, 0.1), 0.6, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	_add_box(root, _face_size(door_face, 1.3, 1.3, 0.06), foot + _face_pos(tower, tower, door_face, 0.0, tall * 0.72, 0.04), Color(0.35, 0.28, 0.5), 0.3, 0.0, Color.BLACK, 0.0, Vector3.ZERO, false)
	var spire := Transform3D(Basis.IDENTITY, foot + Vector3.UP * (tower_h + 0.15))
	_add_roof(root, tower, tower, tower * 2.6, 0.0, spire, spire_color, true, true)
	var peak := foot + Vector3.UP * (tower_h + 0.15 + tower * 2.6)
	var gold := Color(0.78, 0.66, 0.3)
	_add_box(root, Vector3(0.12, 1.4, 0.12), peak + Vector3.UP * 0.7, gold, 0.4, 0.6)
	_add_box(root, (turn * Vector3(0.12, 0.12, 0.7)).abs(), peak + Vector3.UP * 0.95, gold, 0.4, 0.6)


## The brewery's round brick chimney, narrowing to a dark band at the top.
func _build_smokestack(root: Node3D, radius: float, tall: float) -> void:
	var brick := Color(0.52, 0.24, 0.17)
	var batch := _batch_for(root, true)
	batch.set_look(brick, 0.9, 0.0)
	batch.add_post(radius, radius * 0.66, tall, 14, root.transform)
	batch.set_look(Color(0.16, 0.15, 0.15), 0.85, 0.0)
	batch.add_post(radius * 0.7, radius * 0.7, 1.4, 14, root.transform * Transform3D(Basis.IDENTITY, Vector3.UP * (tall - 1.2)))
	_add_box(root, Vector3.ONE * radius * 2.6, Vector3.UP * 0.9, brick.darkened(0.15), 0.9)
	_add_solid_round(root, radius + 0.3, tall, Vector3.UP * tall * 0.5)
	_add_lot(root, Vector3.ZERO, Vector2.ONE * radius * 2.6, [])


## A scenery box dressed as a building. One entrance on the nearest street, two on some lots.
## Under a hip or gable roof it is a house: white trim, and shutters if it has no sign.
func _build_city_building(block: Dictionary, index: int, glass: Material, lit: Material, frame: Material, trim: Material, doors: Array[Material], signs: Array[Material]) -> void:
	var wide := float(block["w"])
	var deep := float(block["d"])
	var tall := float(block["h"])
	var wall := _BLOCK_COLOR
	if block.has("color"):
		wall = block["color"]
	var sign := ""
	if block.has("sign"):
		sign = str(block["sign"])
	var roof := str(block.get("roof", TrackFile.ROOF_FLAT))
	var pitched := roof != TrackFile.ROOF_FLAT
	var root := Node3D.new()
	root.position = Vector3(float(block["x"]), 0.0, float(block["y"]))
	add_child(root)
	var entrances := _entrance_faces(Vector2(root.position.x, root.position.z), wide * 0.5, deep * 0.5, index)
	# Shops put out their trash, and so does every third of the rest, never by a door.
	var bins: Array[int] = []
	if not sign.is_empty() or index % 3 == 0:
		for face in 4:
			if not entrances.has(face):
				bins.append(face)
	_add_lot(root, Vector3.ZERO, Vector2(wide, deep), bins)
	_add_solid(root, Vector3(wide, tall, deep), Vector3(0.0, tall * 0.5, 0.0), true)
	_add_box(root, Vector3(wide, tall, deep), Vector3(0.0, tall * 0.5, 0.0), wall, 0.9)
	_add_box(root, Vector3(wide + 0.08, 0.72, deep + 0.08), Vector3(0.0, 0.36, 0.0), wall.darkened(0.24), 0.92)
	if pitched:
		_add_pitched_roof(root, wide, deep, tall, roof == TrackFile.ROOF_GABLE, wall, index)
		frame = trim
	else:
		var board := wall.darkened(0.16)
		for side_x in 2:
			for side_z in 2:
				var sx := -1.0 if side_x == 0 else 1.0
				var sz := -1.0 if side_z == 0 else 1.0
				_add_facade_box(root, Vector3(0.22, tall, 0.22), Vector3(sx * wide * 0.5, tall * 0.5, sz * deep * 0.5), board, 0.88)
		_add_city_roof(root, wide, deep, tall, wall, index, glass, frame)
	var shutters := pitched and sign.is_empty()
	for face in 4:
		_dress_facade(root, wide, deep, tall, face, entrances.has(face), index, sign, wall, glass, lit, frame, doors, signs, shutters)


## Shingles over eaves boxed in white, with a brick chimney on some houses and a TV aerial on others.
## The ridge runs along the longer side. A gable's end walls go up to it in the wall's color.
func _add_pitched_roof(root: Node3D, wide: float, deep: float, tall: float, gable: bool, wall: Color, index: int) -> void:
	var long_x := wide >= deep
	var length := (wide if long_x else deep) + (_RAKE if gable else _EAVE) * 2.0
	var span := (deep if long_x else wide) + _EAVE * 2.0
	var rise := span * (0.36 if gable else 0.2)
	var ridge := length * 0.5 if gable else maxf(length - span, 0.0) * 0.5
	var turn := Basis.IDENTITY if long_x else Basis(Vector3.UP, PI * 0.5)
	var shingle: Color = _SHINGLE_COLORS[index % _SHINGLE_COLORS.size()]
	var eaves := Vector3(length, 0.2, span) if long_x else Vector3(span, 0.2, length)
	_add_facade_box(root, eaves, Vector3(0.0, tall - 0.1, 0.0), _HOUSE_TRIM, 0.6)
	var at := Transform3D(turn, Vector3(0.0, tall, 0.0))
	if gable:
		_add_roof(root, length, span, rise, ridge, at, shingle, true, false)
		_add_roof(root, length, span, rise, ridge, at, wall.darkened(0.06), false, true)
	else:
		_add_roof(root, length, span, rise, ridge, at, shingle, true, true)
	if index % 2 == 0:
		var stack := turn * Vector3(maxf(ridge, length * 0.2) * 0.55, 0.0, span * 0.12)
		var high := rise + 0.75
		_add_box(root, Vector3(0.62, high, 0.62), Vector3(stack.x, tall + high * 0.5, stack.z), wall.darkened(0.12), 0.9)
		_add_facade_box(root, Vector3(0.74, 0.1, 0.74), Vector3(stack.x, tall + high + 0.05, stack.z), wall.darkened(0.35), 0.9)
	if index % 3 == 1:
		var metal := Color(0.32, 0.32, 0.34)
		var mast := turn * Vector3(-maxf(ridge, length * 0.2) * 0.5, 0.0, 0.0)
		var top := tall + rise + 1.8
		var foot := tall + rise * 0.5
		_add_facade_box(root, Vector3(0.05, top - foot, 0.05), Vector3(mast.x, (top + foot) * 0.5, mast.z), metal, 0.35, 0.7)
		for bar: int in 3:
			var reach := 1.4 - 0.25 * float(bar)
			var arm := Vector3(0.035, 0.035, reach) if long_x else Vector3(reach, 0.035, 0.035)
			_add_facade_box(root, arm, Vector3(mast.x, top - 0.05 - 0.28 * float(bar), mast.z), metal, 0.35, 0.7)


func _add_roof(parent: Node3D, length: float, span: float, rise: float, ridge: float, at: Transform3D, albedo: Color, sides: bool, ends: bool) -> void:
	var batch: _BoxBatch = _batch_for(parent, true) if _batching else _BoxBatch.new()
	batch.set_look(albedo, 0.9, 0.0)
	batch.add_roof(length, span, rise, ridge, parent.transform * at if _batching else at, sides, ends)
	if _batching:
		return
	var mi := MeshInstance3D.new()
	mi.mesh = batch.commit()
	parent.add_child(mi)


func _add_city_roof(root: Node3D, wide: float, deep: float, tall: float, wall: Color, index: int, glass: Material, frame: Material) -> void:
	var parapet := wall.darkened(0.22)
	var cap := wall.darkened(0.45)
	_add_box(root, Vector3(wide + 0.5, 0.16, deep + 0.5), Vector3(0.0, tall + 0.04, 0.0), cap, 0.93)
	var lip_y := tall + 0.34
	_add_box(root, Vector3(wide + 0.1, 0.48, 0.14), Vector3(0.0, lip_y, deep * 0.5 - 0.05), parapet, 0.9)
	_add_box(root, Vector3(wide + 0.1, 0.48, 0.14), Vector3(0.0, lip_y, -deep * 0.5 + 0.05), parapet, 0.9)
	_add_box(root, Vector3(0.14, 0.48, deep - 0.1), Vector3(wide * 0.5 - 0.05, lip_y, 0.0), parapet, 0.9)
	_add_box(root, Vector3(0.14, 0.48, deep - 0.1), Vector3(-wide * 0.5 + 0.05, lip_y, 0.0), parapet, 0.9)
	if tall >= 10.0 and index % 2 == 0:
		var hut := wall.darkened(0.08)
		var hx := wide * 0.14
		var hz := deep * 0.06
		_add_box(root, Vector3(2.5, 1.65, 2.2), Vector3(hx, tall + 0.96, hz), hut, 0.88)
		_add_box_mat(root, Vector3(0.9, 0.72, 0.05), Vector3(hx, tall + 1.08, hz + 1.14), frame, Vector3.ZERO, false)
		_add_box_mat(root, Vector3(0.68, 0.5, 0.03), Vector3(hx, tall + 1.08, hz + 1.18), glass, Vector3.ZERO, false)
		_add_box_mat(root, Vector3(0.05, 0.72, 0.9), Vector3(hx + 1.29, tall + 1.08, hz), frame, Vector3.ZERO, false)
		_add_box_mat(root, Vector3(0.03, 0.5, 0.68), Vector3(hx + 1.33, tall + 1.08, hz), glass, Vector3.ZERO, false)
	if tall >= 12.0 and index % 3 == 0:
		var tank := Color(0.62, 0.64, 0.66)
		_add_cylinder(root, 0.48, 1.05, Vector3(-wide * 0.22, tall + 0.7, -deep * 0.12), tank, 0.32)
		_add_facade_box(root, Vector3(1.1, 0.07, 1.1), Vector3(-wide * 0.22, tall + 1.26, -deep * 0.12), tank.darkened(0.12), 0.4, 0.35)
	if index % 5 == 2 and (tall < 12.0 or index % 3 != 0):
		var metal := Color(0.32, 0.32, 0.34)
		var ax := -wide * 0.28
		var az := -deep * 0.18
		_add_facade_box(root, Vector3(0.05, 1.7, 0.05), Vector3(ax, tall + 0.95, az), metal, 0.35, 0.7)
		_add_facade_box(root, Vector3(1.25, 0.035, 0.035), Vector3(ax, tall + 1.65, az), metal, 0.35, 0.7)
		_add_facade_box(root, Vector3(0.85, 0.035, 0.035), Vector3(ax, tall + 1.4, az), metal, 0.35, 0.7)


## `face` is 0 +X, 1 -X, 2 +Z, 3 -Z. `entrance` is a side with the door, and the shop front when this building has a sign.
## `shutters` hangs a pair by each window where they clear the door and the corners.
func _dress_facade(root: Node3D, wide: float, deep: float, tall: float, face: int, entrance: bool, index: int, sign: String, wall: Color, glass: Material, lit: Material, frame: Material, doors: Array[Material], signs: Array[Material], shutters: bool = false) -> void:
	var span := deep if face < 2 else wide
	var cols := 3 if span < 9.2 else 5
	var rows := _floor_count(tall)
	var margin := clampf(span * 0.11, 0.5, 1.05)
	var step := (span - margin * 2.0) / float(cols)
	var win_w := minf(step * 0.58, 1.45)
	var shop := entrance and not sign.is_empty()
	var awning := shop and index % 3 != 2
	for row in rows:
		var ground := row == 0
		var win_h := 1.5 if ground and shop else (1.12 if ground else 1.18)
		var y := 1.68 if ground and shop else (1.72 if ground else _upper_window_y(tall, rows, row))
		if y + win_h * 0.5 > tall - 0.4:
			win_h = (tall - 0.4 - y) * 2.0
		if win_h < 0.45:
			continue
		if not ground:
			var band := wall.lightened(0.1)
			_add_facade_box(root, _face_size(face, span + 0.04, 0.1, 0.06), _face_pos(wide, deep, face, 0.0, y - win_h * 0.5 - 0.16, 0.03), band, 0.8)
		for col in cols:
			var along := -span * 0.5 + margin + step * (float(col) + 0.5)
			var door_gap := 0.72 if shop else 0.52
			if entrance and ground and absf(along) < win_w * 0.5 + door_gap:
				continue
			var warm := _facade_hash(index, face, row, col) % 4 == 0
			_add_window(root, wide, deep, face, along, y, win_w, win_h, frame, lit if warm else glass)
			if shutters:
				_add_shutters(root, wide, deep, face, span, along, y, win_w, win_h, entrance, index)
			var shade_roll := 7 if shop else 3
			if _facade_hash(index, face, row, col) % shade_roll == 0:
				var shade := Color(0.72, 0.62, 0.46)
				_add_facade_box(root, _face_size(face, win_w - 0.1, win_h * 0.36, 0.02), _face_pos(wide, deep, face, along, y + win_h * 0.2, 0.12), shade, 0.7)
	if rows == 1 and tall >= 4.9:
		var high_y := tall - 0.95
		var high_h := 0.5
		if high_y - high_h * 0.5 > 3.55:
			for col in cols:
				var along := -span * 0.5 + margin + step * (float(col) + 0.5)
				var warm := _facade_hash(index, face, 9, col) % 4 == 0
				_add_window(root, wide, deep, face, along, high_y, win_w * 0.85, high_h, frame, lit if warm else glass)
	if entrance:
		_add_street_door(root, wide, deep, face, tall, index, sign, awning, glass, frame, doors, signs)


func _add_shutters(root: Node3D, wide: float, deep: float, face: int, span: float, along: float, y: float, win_w: float, win_h: float, entrance: bool, index: int) -> void:
	var leaf_w := 0.3
	var inner := absf(along) - win_w * 0.5 - 0.1 - leaf_w
	var outer := absf(along) + win_w * 0.5 + 0.1 + leaf_w
	if outer > span * 0.5 - 0.12 or (entrance and inner < 0.66):
		return
	var color: Color = _SHUTTER_COLORS[index % _SHUTTER_COLORS.size()]
	for side: float in [-1.0, 1.0]:
		var at := along + side * (win_w * 0.5 + 0.1 + leaf_w * 0.5)
		_add_facade_box(root, _face_size(face, leaf_w, win_h + 0.1, 0.04), _face_pos(wide, deep, face, at, y, 0.04), color, 0.7)


func _add_window(root: Node3D, wide: float, deep: float, face: int, along: float, y: float, win_w: float, win_h: float, frame: Material, glass: Material) -> void:
	_add_box_mat(root, _face_size(face, win_w + 0.14, win_h + 0.14, 0.05), _face_pos(wide, deep, face, along, y, 0.03), frame, Vector3.ZERO, false)
	_add_box_mat(root, _face_size(face, win_w, win_h, 0.03), _face_pos(wide, deep, face, along, y, 0.075), glass, Vector3.ZERO, false)
	_add_box_mat(root, _face_size(face, 0.05, win_h, 0.03), _face_pos(wide, deep, face, along, y, 0.1), frame, Vector3.ZERO, false)
	_add_box_mat(root, _face_size(face, win_w, 0.045, 0.03), _face_pos(wide, deep, face, along, y, 0.1), frame, Vector3.ZERO, false)


func _add_street_door(root: Node3D, wide: float, deep: float, face: int, tall: float, index: int, sign: String, awning: bool, glass: Material, frame: Material, doors: Array[Material], signs: Array[Material]) -> void:
	var home := sign.is_empty()
	var door_w := 0.92 if home else 1.12
	var door_h := 2.05 if home else 2.15
	var y := 0.1 + door_h * 0.5
	var leaf: Material = doors[index % doors.size()]
	var door_color: Color = _DOOR_COLORS[index % _DOOR_COLORS.size()]
	_add_box_mat(root, _face_size(face, door_w + 0.16, door_h + 0.1, 0.07), _face_pos(wide, deep, face, 0.0, y + 0.02, 0.03), frame, Vector3.ZERO, false)
	_add_box_mat(root, _face_size(face, door_w, door_h, 0.06), _face_pos(wide, deep, face, 0.0, y, 0.06), leaf, Vector3.ZERO, false)
	if home:
		_add_facade_box(root, _face_size(face, door_w - 0.22, 0.62, 0.025), _face_pos(wide, deep, face, 0.0, 1.55, 0.095), door_color.lightened(0.1), 0.48)
		_add_facade_box(root, _face_size(face, door_w - 0.22, 0.62, 0.025), _face_pos(wide, deep, face, 0.0, 0.72, 0.095), door_color.lightened(0.1), 0.48)
	else:
		_add_box_mat(root, _face_size(face, door_w - 0.26, 0.52, 0.025), _face_pos(wide, deep, face, 0.0, 1.68, 0.095), glass, Vector3.ZERO, false)
		_add_facade_box(root, _face_size(face, door_w - 0.26, 0.7, 0.025), _face_pos(wide, deep, face, 0.0, 0.72, 0.095), door_color.lightened(0.12), 0.48)
	var handle := 0.32 if home else 0.36
	if index % 2 == 1:
		handle = -handle
	_add_facade_box(root, _face_size(face, 0.05, 0.16, 0.04), _face_pos(wide, deep, face, handle, 1.05, 0.11), Color(0.78, 0.66, 0.32), 0.28, 0.85)
	var stoop_w := door_w + 0.35 if home else door_w + 0.55
	_add_facade_box(root, _face_size(face, stoop_w, 0.1, 0.7 if home else 0.85), _face_pos(wide, deep, face, 0.0, 0.05, 0.4 if home else 0.48), _STOOP_COLOR, 0.92)
	if home:
		return
	if not awning and tall >= 4.8:
		_add_box_mat(root, _face_size(face, door_w, 0.28, 0.03), _face_pos(wide, deep, face, 0.0, 2.52, 0.07), glass, Vector3.ZERO, false)
	var lamp := Color(1.0, 0.86, 0.55)
	for side: float in [-1.0, 1.0]:
		_add_box(root, _face_size(face, 0.1, 0.16, 0.07), _face_pos(wide, deep, face, side * 0.82, 2.02, 0.1), lamp, 0.3, 0.0, lamp, 0.7, Vector3.ZERO, false)
	if awning:
		_add_awning(root, wide, deep, face, deep if face < 2 else wide, 2.92, _SIGN_COLORS[index % _SIGN_COLORS.size()])
	if tall < 4.6:
		return
	var sign_y := 3.35
	if sign_y + 0.3 > tall - 0.35:
		return
	var board: Material = signs[index % signs.size()]
	var board_color: Color = _SIGN_COLORS[index % _SIGN_COLORS.size()]
	_add_box_mat(root, _face_size(face, 2.35, 0.5, 0.07), _face_pos(wide, deep, face, 0.0, sign_y, 0.1), board, Vector3.ZERO, false)
	_add_facade_label(root, sign, _face_pos(wide, deep, face, 0.0, sign_y, 0.18), face, 52, 0.011, Color(0.98, 0.94, 0.86), board_color.darkened(0.45))


func _add_awning(root: Node3D, wide: float, deep: float, face: int, span: float, y: float, color: Color) -> void:
	var stripes := 7
	var cloth := span - 0.9
	var width := cloth / float(stripes)
	var cream := Color(0.92, 0.88, 0.8)
	var start := -cloth * 0.5 + width * 0.5
	for i in stripes:
		var shade: Color = color if i % 2 == 0 else cream
		var along := start + width * float(i)
		_add_facade_box(root, _face_size(face, width + 0.02, 0.05, 0.9), _face_pos(wide, deep, face, along, y, 0.52), shade, 0.62)
	_add_facade_box(root, _face_size(face, cloth, 0.1, 0.05), _face_pos(wide, deep, face, 0.0, y - 0.1, 0.94), color.darkened(0.18), 0.55)


func _floor_count(tall: float) -> int:
	if tall < 5.6:
		return 1
	if tall < 8.6:
		return 2
	if tall < 11.6:
		return 3
	if tall < 14.6:
		return 4
	return 5


func _upper_window_y(tall: float, rows: int, row: int) -> float:
	var count := rows - 1
	var y0 := 3.45
	var y1 := tall - 0.8
	if count <= 1:
		return (y0 + y1) * 0.5
	var t := (float(row - 1) + 0.5) / float(count)
	return lerpf(y0, y1, t)


## The nearest street face, plus the next street face on every fourth building.
func _entrance_faces(center: Vector2, half_w: float, half_d: float, index: int) -> Array[int]:
	var points: Array[Vector2] = [
		Vector2(center.x + half_w, center.y),
		Vector2(center.x - half_w, center.y),
		Vector2(center.x, center.y + half_d),
		Vector2(center.x, center.y - half_d),
	]
	var best := 0
	var second := -1
	var best_gap := 1000.0
	var second_gap := 1000.0
	for i in 4:
		var gap := _nearest_curb(points[i])
		if gap < best_gap:
			second = best
			second_gap = best_gap
			best = i
			best_gap = gap
		elif gap < second_gap:
			second = i
			second_gap = gap
	var faces: Array[int] = [best]
	if second >= 0 and second_gap < 10.0 and index % 4 == 1:
		faces.append(second)
	return faces


func _nearest_curb(point: Vector2) -> float:
	var best := 80.0
	for segment in _streets:
		var a: Vector3 = segment["a"]
		var b: Vector3 = segment["b"]
		var gap := _gap_to_segment(point, Vector2(a.x, a.z), Vector2(b.x, b.z)) - float(segment["half"])
		if gap < best:
			best = gap
	for bend: Dictionary in _bends:
		var poly: PackedVector2Array = bend["poly"]
		best = minf(best, _gap_to_poly(point, poly))
	return best


func _face_pos(wide: float, deep: float, face: int, along: float, up: float, out: float) -> Vector3:
	match face:
		0:
			return Vector3(wide * 0.5 + out, up, along)
		1:
			return Vector3(-wide * 0.5 - out, up, along)
		2:
			return Vector3(along, up, deep * 0.5 + out)
		_:
			return Vector3(along, up, -deep * 0.5 - out)


func _face_size(face: int, along: float, up: float, thick: float) -> Vector3:
	if face < 2:
		return Vector3(thick, up, along)
	return Vector3(along, up, thick)


func _facade_hash(index: int, face: int, row: int, col: int) -> int:
	var n := index * 73856093 ^ face * 19349663 ^ row * 83492791 ^ col * 15485863
	n = n ^ (n >> 13)
	return absi(n)


func _glass_material(lit: bool) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.metallic = 0.06
	if lit:
		mat.albedo_color = Color(1.0, 0.84, 0.5)
		mat.roughness = 0.38
		mat.emission_enabled = true
		mat.emission = Color(1.0, 0.68, 0.28)
		mat.emission_energy_multiplier = 0.38
	else:
		mat.albedo_color = Color(0.58, 0.74, 0.86)
		mat.roughness = 0.14
		mat.emission_enabled = true
		mat.emission = Color(0.5, 0.68, 0.82)
		mat.emission_energy_multiplier = 0.05
	return mat


func _facade_material(color: Color, rough: float, metal: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = rough
	mat.metallic = metal
	return mat


func _add_facade_box(parent: Node3D, size: Vector3, pos: Vector3, albedo: Color, rough: float, metal: float = 0.0) -> void:
	_add_box(parent, size, pos, albedo, rough, metal, Color.BLACK, 0.0, Vector3.ZERO, false)


func _add_facade_label(parent: Node3D, text: String, pos: Vector3, face: int, font_size: int, pixel: float, color: Color, outline: Color) -> void:
	var label := Label3D.new()
	label.text = text
	label.font_size = font_size
	label.pixel_size = pixel
	label.modulate = color
	label.outline_modulate = outline
	label.outline_size = 4
	label.shaded = false
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.alpha_cut = Label3D.ALPHA_CUT_DISCARD
	label.position = pos
	match face:
		0:
			label.rotation.y = PI * 0.5
		1:
			label.rotation.y = -PI * 0.5
		2:
			label.rotation.y = 0.0
		_:
			label.rotation.y = PI
	parent.add_child(label)


func _build_car() -> void:
	# A body so the suspension has a car to read the road for. It touches nothing.
	_car = CharacterBody3D.new()
	_car.name = "Car"
	_car.collision_layer = 0
	_car.collision_mask = 0
	add_child(_car)
	_pivot = _CAR_SCENE.instantiate() as Node3D
	_pivot.position = Vector3(0.0, 0.0, 1.9)
	_car.add_child(_pivot)
	_camera = Camera3D.new()
	_camera.top_level = true
	_camera.fov = 66.0
	_cam_rest = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-12.0), PI, 0.0)), Vector3(0.0, 3.1, -9.5))
	_car.add_child(_camera)
	_camera.current = true
	_dynamics = _VehicleDynamics.new()
	_dynamics.name = "VehicleDynamics"
	_car.add_child(_dynamics)
	_dynamics.apply_setup(GameState.race_chassis(), GameState.tire_grip())
	_lay_out_wheels()
	_body_motion.shows_fuel = true
	_body_motion.setup(_pivot, _dynamics)
	if _pivot.has_method(&"align_wheels_to_floor") and _floor != null:
		_pivot.call_deferred(&"align_wheels_to_floor", _floor)


func _lay_out_wheels() -> void:
	var points: Array[Vector3] = []
	for wname in _CarBodyMotion.WHEEL_NAMES:
		var wheel := _pivot.get_node_or_null(NodePath(wname)) as Node3D
		if wheel == null:
			_dynamics.layout_about(Vector3(_pivot.position.x, 0.0, _pivot.position.z))
			return
		points.append(_car.to_local(wheel.global_position))
	_dynamics.set_wheel_positions(points)


## The fastest the car can be at each point of the route: slow enough for the corners, and
## able to brake for them and to stop at the end.
func _plan_speeds() -> void:
	_corner_accel = _dynamics.grip_accel() * _CORNER_GRIP_USE
	var count := _pts.size()
	_plan.resize(count)
	for i in count:
		_plan[i] = _corner_limit(_dists[i])
	_plan[0] = 0.0
	_plan[count - 1] = 0.0
	for i in range(1, count):
		_plan[i] = minf(_plan[i], sqrt(_plan[i - 1] * _plan[i - 1] + 2.0 * _DRIVE_ACCEL * (_dists[i] - _dists[i - 1])))
	for i in range(count - 2, -1, -1):
		_plan[i] = minf(_plan[i], sqrt(_plan[i + 1] * _plan[i + 1] + 2.0 * _DRIVE_BRAKE * (_dists[i + 1] - _dists[i])))


func _corner_limit(distance: float) -> float:
	var a := _sample(maxf(distance - _CURVE_SPAN, 0.0))
	var mid := _sample(distance)
	var b := _sample(minf(distance + _CURVE_SPAN, _length))
	var into := Vector2(mid.x - a.x, mid.z - a.z)
	var out := Vector2(b.x - mid.x, b.z - mid.z)
	if into.length_squared() < 0.01 or out.length_squared() < 0.01:
		return _TOP_SPEED
	var curve := absf(into.angle_to(out)) / _CURVE_SPAN
	if curve < 0.001:
		return _TOP_SPEED
	return minf(_TOP_SPEED, sqrt(_corner_accel / curve))


func _planned_speed(distance: float) -> float:
	var s := clampf(distance, 0.0, _length)
	var i := 0
	while i + 1 < _dists.size() and _dists[i + 1] < s:
		i += 1
	var j := mini(i + 1, _plan.size() - 1)
	var span: float = _dists[j] - _dists[i]
	return lerpf(_plan[i], _plan[j], (s - _dists[i]) / span if span > 0.0001 else 0.0)


func _bake(points: Array[Vector3]) -> void:
	var rounded := _round_corners(points)
	_pts = PackedVector3Array()
	_dists = PackedFloat32Array()
	_pts.append(rounded[0])
	_dists.append(0.0)
	var total := 0.0
	for i in range(1, rounded.size()):
		var a: Vector3 = rounded[i - 1]
		var b: Vector3 = rounded[i]
		var span := Vector2(b.x - a.x, b.z - a.z).length()
		var steps := maxi(int(ceil(span / 2.0)), 1)
		for step in range(1, steps + 1):
			var p := a.lerp(b, float(step) / float(steps))
			var prev := _pts[_pts.size() - 1]
			total += Vector2(p.x - prev.x, p.z - prev.z).length()
			_pts.append(p)
			_dists.append(total)
	_length = total
	_shift_into_right_lane()


func _shift_into_right_lane() -> void:
	if _pts.size() < 2:
		return
	var offset := 0.0
	var shifted := PackedVector3Array()
	shifted.resize(_pts.size())
	for i in _pts.size():
		var half := _half_near(_pts[i])
		var target := half * 0.5 if half >= _TWO_LANE_HALF else 0.0
		if i > 0:
			var ds: float = _dists[i] - _dists[i - 1]
			var step := ds * 0.4
			if target > offset:
				offset = minf(offset + step, target)
			else:
				offset = maxf(offset - step, target)
		var tangent := _tangent_at(i)
		# This side of the tangent is the right lane in the chase view.
		var right := Vector3(-tangent.z, 0.0, tangent.x)
		shifted[i] = _pts[i] + right * offset
	_pts = shifted
	var total := 0.0
	_dists[0] = 0.0
	for i in range(1, _pts.size()):
		var prev := _pts[i - 1]
		var here := _pts[i]
		total += Vector2(here.x - prev.x, here.z - prev.z).length()
		_dists[i] = total
	_length = total


func _tangent_at(index: int) -> Vector3:
	var before := _pts[maxi(index - 1, 0)]
	var after := _pts[mini(index + 1, _pts.size() - 1)]
	var span := Vector3(after.x - before.x, 0.0, after.z - before.z)
	if span.length_squared() < 0.0001:
		return Vector3(0.0, 0.0, 1.0)
	return span.normalized()


func _half_near(point: Vector3) -> float:
	var best := 0.0
	var best_d := 12.0
	var flat := Vector2(point.x, point.z)
	for segment in _streets:
		var a: Vector3 = segment["a"]
		var b: Vector3 = segment["b"]
		var gap := _gap_to_segment(flat, Vector2(a.x, a.z), Vector2(b.x, b.z))
		if gap < best_d:
			best_d = gap
			best = float(segment["half"])
	return best


func _gap_to_segment(point: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var len2 := ab.length_squared()
	if len2 < 0.0001:
		return point.distance_to(a)
	var t := clampf((point - a).dot(ab) / len2, 0.0, 1.0)
	return point.distance_to(a + ab * t)


## How far along the baked cruise a world point lies, by nearest path sample.
func _along_near(point: Vector3) -> float:
	if _pts.is_empty():
		return 0.0
	var best_i := 0
	var best_d := INF
	var flat := Vector2(point.x, point.z)
	for i in _pts.size():
		var here := _pts[i]
		var d := flat.distance_squared_to(Vector2(here.x, here.z))
		if d < best_d:
			best_d = d
			best_i = i
	return _dists[best_i]


func _sample(distance: float) -> Vector3:
	var s := clampf(distance, 0.0, _length)
	var i := 0
	while i + 1 < _dists.size() and _dists[i + 1] < s:
		i += 1
	var j := mini(i + 1, _pts.size() - 1)
	var span: float = _dists[j] - _dists[i]
	var t := 0.0
	if span > 0.0001:
		t = (s - _dists[i]) / span
	return _pts[i].lerp(_pts[j], t)


## Replace each kink with a circular arc so the car steers through the junction.
func _round_corners(points: Array[Vector3]) -> Array[Vector3]:
	var rounded: Array[Vector3] = []
	if points.is_empty():
		return rounded
	rounded.append(points[0])
	for i in range(1, points.size() - 1):
		var prev: Vector3 = points[i - 1]
		var corner: Vector3 = points[i]
		var nxt: Vector3 = points[i + 1]
		var in_v := Vector3(corner.x - prev.x, 0.0, corner.z - prev.z)
		var out_v := Vector3(nxt.x - corner.x, 0.0, nxt.z - corner.z)
		var in_len := in_v.length()
		var out_len := out_v.length()
		if in_len < 1.0 or out_len < 1.0:
			rounded.append(corner)
			continue
		var in_dir := in_v / in_len
		var out_dir := out_v / out_len
		var dot := clampf(in_dir.dot(out_dir), -1.0, 1.0)
		if dot > 0.985:
			rounded.append(corner)
			continue
		var deflection := acos(dot)
		if deflection > PI - 0.2:
			rounded.append(corner)
			continue
		var radius := _TURN_RADIUS
		var tangent := radius * tan(deflection * 0.5)
		var limit := minf(in_len, out_len) * 0.45
		if tangent > limit and deflection > 0.001:
			tangent = limit
			radius = tangent / tan(deflection * 0.5)
		var p0 := corner - in_dir * tangent
		var p2 := corner + out_dir * tangent
		var cross := in_dir.x * out_dir.z - in_dir.z * out_dir.x
		var left := Vector3(-in_dir.z, 0.0, in_dir.x)
		if cross < 0.0:
			left = -left
		var center := p0 + left * radius
		var start_angle := atan2(p0.x - center.x, p0.z - center.z)
		var end_angle := atan2(p2.x - center.x, p2.z - center.z)
		var sweep := angle_difference(start_angle, end_angle)
		rounded.append(p0)
		var steps := maxi(int(ceil(absf(sweep) * radius / 2.0)), 4)
		for s in range(1, steps):
			var ang := start_angle + sweep * float(s) / float(steps)
			rounded.append(Vector3(
				center.x + sin(ang) * radius,
				corner.y,
				center.z + cos(ang) * radius
			))
		rounded.append(p2)
	rounded.append(points[points.size() - 1])
	return rounded


func _place_car(distance: float) -> void:
	if _car == null:
		return
	var pos := _sample(distance)
	var behind := _sample(maxf(distance - 2.0, 0.0))
	var ahead := _sample(minf(distance + _LOOK_AHEAD, _length))
	var flat := Vector2(ahead.x - behind.x, ahead.z - behind.z)
	var delta := get_process_delta_time()
	if flat.length_squared() > 0.0001:
		var yaw := atan2(flat.x, flat.y)
		if delta > 0.0:
			var turning := wrapf(yaw - _car.rotation.y, -PI, PI) / delta
			_yaw_rate = lerpf(_yaw_rate, turning, 1.0 - exp(-8.0 * delta))
		_car.rotation.y = yaw
	_road_y = pos.y
	_car.position = Vector3(pos.x, pos.y + _BODY_Y, pos.z)


func _update_engine() -> void:
	if _engine == null:
		return
	var pace := clampf(_speed / _TOP_SPEED, 0.0, 1.0)
	_engine.set_state(lerpf(900.0, 2600.0, pace), lerpf(0.25, 0.7, pace), false)


func _build_fade() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 20
	add_child(layer)
	_shade = ColorRect.new()
	_shade.color = Color(0.0, 0.0, 0.0, 1.0)
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_shade)


func _paint_fade() -> void:
	if _shade != null:
		_shade.color.a = _fade
