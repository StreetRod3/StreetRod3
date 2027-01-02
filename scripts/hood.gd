extends Node3D

## Under the hood, looking down into the engine bay from in front of the car. The engine
## is built up in layers as in Street Rod 2: the engine on its mounts, the camshaft in the
## block, the cylinder heads over it, the intake on the heads, the carburetors and the distributor in the intake, the air cleaner over the
## carburetors, and the plug wires from the distributor cap to the plugs. Each part is
## held by bolts: click a bolt hole, or its bolt in the tray, to thread the bolt in, click
## it again to tighten it, and click a tight bolt to back it out. With all of a part's
## bolts out and nothing on top of it, it lifts off into spare parts. Parts puts a spare into an empty spot,
## its bolts in but loose. Wires pulls the plug wires or puts them back, and Belt the belt
## and what it drives off the front of the engine (fan, generator or alternator,
## pulleys). Tune opens the timing light when the engine will run. On a car with its
## engine in the back the bay is the one under the lid there, seen from behind the car.
##
## Pointing at a part shows its bolts through whatever is in front of them, and clicking it
## turns the camera to where they can be reached.

const _MenuNav := preload("res://scripts/menu_nav.gd")
const _EngineAssembly := preload("res://scripts/engine_assembly.gd")
const _Transaxle := preload("res://scripts/transaxle.gd")
const _RearBay := preload("res://scripts/rear_bay.gd")
const _FrontBay := preload("res://scripts/front_bay.gd")

## Crank height in meters off the shop floor.
const CRANK_Y := 0.55
const FOCUS := Vector3(0.0, 0.82, 0.0)
const FOCUS_REAR := Vector3(-0.12, 0.76, 0.0)
## How far a bolt stands proud of its hole for each turn it still needs, in engine units.
const BOLT_PITCH := 0.06
const BOLT_SPIN := TAU * 0.6
## Hole hot spots, in meters.
const SPOT_RADIUS := 0.035
## A bolt under the pointer takes the click unless a part's own surface is this far in
## front of it, in meters: a bolt that can be seen can be clicked, whatever part's box it
## sits in.
const BOLT_PICK_DEPTH := 0.03
const _LAYER_PARTS := 1
const _LAYER_BOLTS := 2
const _LAYER_SOLID := 4
const _LAYER_BODY := 8
const _LAYER_TRAY := 16
## A part lifts this far off, in engine units, before it is put on the shelf.
const LIFT_PART := 4.0
const LIFT_ENGINE := 10.0
## Out from under an open lid a part comes back and up instead, and the engine goes the way
## it does on the real car: back off the transaxle, down, and out under the apron. Engine
## units, along the engine and up.
const LIFT_PART_REAR := Vector3(-2.4, 0.0, 1.8)
const DROP_ENGINE_REAR: Array[Vector3] = [Vector3(-0.35, 0.0, 0.0), Vector3(-0.35, 0.0, -1.43), Vector3(-7.0, 0.0, -1.43)]
## On a car with its own bay parts come out forward from under the hood, which is taken off
## for the engine. Level and upright, whatever way the engine leans.
const LIFT_PART_FRONT := Vector3(-4.0, 0.0, 3.6)
## Magnetic tray on the left fender where bolts that are out wait: its middle, and rows of
## bolts this many long, enough for every bolt a V8 with three carburetors has.
const TRAY := Vector3(-0.02, 0.985, 0.8)
const TRAY_STEP := 0.062
const TRAY_ROW := 8
const TRAY_ROWS := 3
## On a car with its own bay it lies along the crown of the driver's fender.
const TRAY_FRONT := Vector3(-0.035, 1.062, 0.722)
const TRAY_FRONT_TILT := 3.6
const TRAY_FRONT_ROW := 12
const TRAY_FRONT_ROWS := 2
## A car with its engine in the back has no flat place for it, so there the bolts go on a
## stand by the right rear fender: the middle of its top, and rows of bolts this many long.
const TRAY_REAR := Vector3(-0.1, 0.62, 1.0)
const TRAY_REAR_STEP := 0.05
const TRAY_REAR_ROW := 6
const TRAY_REAR_ROWS := 3

const T_TURN := 0.3
const T_BOLT_OUT := 0.45
const T_BOLT_IN := 0.5
const T_LIFT := 0.9
const T_LIFT_ENGINE := 1.8
const T_PAUSE := 0.15

const CAM_YAW_MIN := -2.8
const CAM_YAW_MAX := 0.3
const CAM_PITCH_MIN := -1.35
const CAM_PITCH_MAX := -0.12
const CAM_DISTANCE_MIN := 0.5
const CAM_DISTANCE_MAX := 2.6
const ZOOM_STEP := 0.1
## Behind a rear engine the camera stays between the fenders and under the open lid.
const CAM_REAR_YAW_MIN := -2.55
const CAM_REAR_YAW_MAX := -0.6
const CAM_REAR_PITCH_MIN := -1.15
## Turning to a part's bolts: how long it takes, how long they stay lit, and how far the
## camera may be from them.
const T_LOOK := 0.6
const T_REVEAL := 3.0
const LOOK_DISTANCE_MAX := 1.4

## Hood parts from the top down: the order they come off in.
const TOP_DOWN: Array[String] = ["air_cleaner", "carb_4", "carb_3", "carb_2", "carb", "distributor", "intake", "covers", "heads", "barrels", "cam", "engine"]
const PART_NAMES := {
	"engine": "Engine",
	"cam": "Camshaft",
	"barrels": "Cylinders",
	"heads": "Cylinder heads",
	"covers": "Valve covers",
	"intake": "Intake manifold",
	"carb": "Carburetor",
	"carb_2": "Second carburetor",
	"carb_3": "Third carburetor",
	"carb_4": "Fourth carburetor",
	"distributor": "Distributor",
	"air_cleaner": "Air cleaner",
	"wires": "Plug wires",
}
const BOLT_NAMES := {
	"engine": ["Right engine mount bolt", "Left engine mount bolt"],
	"heads": ["Right head, front bolt", "Right head, rear bolt", "Left head, front bolt", "Left head, rear bolt"],
	"intake": ["Front intake bolt", "Rear intake bolt"],
	"carb": ["Front carburetor nut", "Rear carburetor nut"],
	"carb_2": ["Front carburetor nut", "Rear carburetor nut"],
	"carb_3": ["Front carburetor nut", "Rear carburetor nut"],
	"carb_4": ["Front carburetor nut", "Rear carburetor nut"],
	"covers": ["Right valve cover, front bolt", "Right valve cover, rear bolt", "Left valve cover, front bolt", "Left valve cover, rear bolt"],
	"distributor": ["Distributor hold-down bolt"],
}

## The flat-four's: it sits with its pulley to the back of the car, and hangs on the
## transaxle by the bolts through its flange.
const BOLT_NAMES_FLAT := {
	"engine": ["Left engine bolt", "Right engine bolt"],
	"heads": ["Left head, rear nut", "Left head, front nut", "Right head, rear nut", "Right head, front nut"],
	"intake": ["Left intake nut", "Right intake nut"],
	"carb": ["Rear carburetor nut", "Front carburetor nut"],
	"carb_2": ["Rear carburetor nut", "Front carburetor nut"],
	"distributor": ["Distributor clamp bolt"],
}

## What a rival's parts are called when the register does not know their engine. There
## is one more than the lines they can fill, so none comes up twice.
const MYSTERY_TERMS: Array[String] = ["Mystery", "Unknown", "Experimental", "Prototype", "Classified", "Unmarked", "Homemade", "Top secret", "One of a kind", "Don't ask"]

const _CREAM := Color(0.95, 0.9, 0.78, 1)
const _RATE := 22050

@onready var _camera: Camera3D = $Camera3D
@onready var _ui: Control = $UI/Root

var _engine: Node3D
var _reflections: ReflectionProbe
## The back of the car round a rear engine.
var _bay: _RearBay
## The car's own engine bay in the front, when its file has one.
var _front: _FrontBay
var _hood_off: bool = false
## The car's sheet metal, when it has its own bay.
var _bay_body: StaticBody3D
var _own_bay: Dictionary = {}
## Per part key: bolt nodes, their materials, where they go, and whether each is backing out.
var _bolts: Dictionary = {}
var _bolt_mats: Dictionary = {}
var _spots: Dictionary = {}
var _loosening: Dictionary = {}
## Click targets: the holes, and each part's bounds (a list of boxes per part).
var _hole_bodies: Dictionary = {}
## Click targets on the bolts in the tray, there only while the bolt is.
var _tray_bodies: Dictionary = {}
## The bolts in the tray, [part key, bolt index] each, by the place they stand in.
var _tray_places: Dictionary = {}
var _part_bodies: Dictionary = {}
## The parts' own surfaces, for what hides a bolt from the camera.
var _solid_bodies: Array[Node3D] = []
## What the mouse is over: [key, bolt index], [key, -1] for a part, or [].
var _hover: Array = []
## The part whose bolts show through what is in front of them, until `_reveal_left` runs out
## or the mouse is on another part.
var _reveal_key: String = ""
var _reveal_left: float = 0.0
var _ghost: StandardMaterial3D
var _look: Tween
var _busy: bool = false
var _orbiting: bool = false
var _yaw: float = -0.95
var _pitch: float = -0.75
var _distance: float = 1.55
var _nav := _MenuNav.new()

var _header: Control
var _bottom: Control
var _engine_label: Label
var _parts_label: Label
var _hint: Label
var _tooltip: Label
var _parts_btn: Button
var _wires_btn: Button
var _front_btn: Button
var _tune_btn: Button
var _done_btn: Button
var _picker: Control
var _picker_rows: VBoxContainer
var _picker_note: Label
var _picker_close: Button

var _sfx_ratchet: AudioStreamPlayer
var _sfx_snug: AudioStreamPlayer
var _sfx_clunk: AudioStreamPlayer
var _sfx_tink: AudioStreamPlayer
var _sfx_snap: AudioStreamPlayer

## A look under a rival's hood at the drive-in. Nothing here can be unbolted.
var _peek: bool = false
var _peek_name: String = ""
var _peek_color: Color = Color.WHITE
## The car has its engine in the back.
var _rear: bool = false
var _peek_engine: Dictionary = {}
var _peek_hp: float = 0.0
var _peek_slots: Dictionary = {}
## Shuffled `MYSTERY_TERMS` for a rival whose engine is unknown, otherwise empty.
var _peek_terms: Array[String] = []


func _ready() -> void:
	_peek = not GameState.hood_peek.is_empty()
	if _peek:
		_read_peek()
		GameState.current_scene_path = GameState.scene_drive_in()
	else:
		GameState.current_scene_path = GameState.scene_garage()
		if not GameState.has_active_car():
			get_tree().change_scene_to_file.call_deferred(GameState.scene_garage())
			return
	_rear = bool(GameState.hood_peek.get("rear_engine", false)) if _peek else GameState.car_rear_engine(GameState.current_car_id)
	if not _rear:
		_own_bay = _FrontBay.bay_of(GameState.hood_peek)
	GameState.update_music()
	_build_world()
	if _rear:
		_yaw = -1.25
		_pitch = -0.6
		_build_rear_bay()
	elif _build_front_bay():
		# Past the hood's prop.
		_yaw = -0.55
		_pitch = -0.6
	else:
		_build_bay()
	_build_reflections()
	_engine = _EngineAssembly.new()
	_engine.name = "Engine"
	_engine.position = Vector3(0.0, CRANK_Y - _EngineAssembly.CRANK_Z * _EngineAssembly.ENGINE_SCALE, 0.0)
	if _front != null:
		_engine.basis = _FrontBay.engine_basis(_own_bay)
	add_child(_engine)
	if _peek:
		_engine.show_spec(_peek_engine, _peek_slots)
	if _front != null and not str(_own_bay["coil"]).is_empty():
		var there := _engine.transform.affine_inverse() * _front.transform
		_engine.set_wall_coil(there * (_own_bay["coil_lead"] as Vector3), there.basis * (_own_bay["coil_out"] as Vector3))
	_engine.build()
	_refresh_front_bay()
	for key in TOP_DOWN:
		_build_bolts(key)
	_build_sounds()
	_build_ui()
	_update_camera()
	_refresh_ui()
	# Bodies are placed once the meshes have their world transforms.
	if not _peek:
		_refresh_part_bodies.call_deferred()


func _read_peek() -> void:
	_peek_name = str(GameState.hood_peek.get("car_name", "Car"))
	var paint: Variant = GameState.hood_peek.get("color", null)
	_peek_color = paint if paint is Color else Color(0.8, 0.1, 0.1)
	var engine_id := str(GameState.hood_peek.get("engine_id", ""))
	_peek_engine = GameState.listing_by_id(GameState.ENGINES, engine_id)
	if _peek_engine.is_empty() and engine_id != GameState.NO_ENGINE_ID:
		_peek_engine = {"badge": "??? V8"}
		_peek_terms = MYSTERY_TERMS.duplicate()
		_peek_terms.shuffle()
	_peek_hp = float(GameState.hood_peek.get("hp", 0.0))
	_peek_slots.clear()
	var parts: Dictionary = GameState.hood_peek.get("parts", {})
	for key in GameState.HOOD_SLOTS:
		var part_id := str(parts.get(key, GameState.NO_PART_ID))
		if part_id == GameState.NO_PART_ID:
			continue
		var part := GameState.listing_by_id(GameState.PARTS, part_id)
		if not part.is_empty():
			_peek_slots[key] = part


func _process(delta: float) -> void:
	if _picker != null and not _peek:
		_reveal_left = maxf(_reveal_left - delta, 0.0)
		_update_hover()


func _unhandled_input(event: InputEvent) -> void:
	if _picker == null:
		return
	if event is InputEventKey:
		_handle_key(event as InputEventKey)
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_orbiting = mb.pressed
			_stop_look()
			get_viewport().set_input_as_handled()
			return
		if mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			var dir := -1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0
			_stop_look()
			_distance = clampf(_distance + dir * ZOOM_STEP, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
			_update_camera()
			get_viewport().set_input_as_handled()
			return
		if mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed and not _picker.visible and not _peek:
			var target := _target_at(mb.position)
			if not target.is_empty():
				get_viewport().set_input_as_handled()
				_on_target(target)
		return
	if event is InputEventMagnifyGesture:
		var mg := event as InputEventMagnifyGesture
		if mg.factor > 0.0001:
			_distance = clampf(_distance / mg.factor, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
			_update_camera()
		get_viewport().set_input_as_handled()
		return
	if event is InputEventMouseMotion and _orbiting:
		var mm := event as InputEventMouseMotion
		_yaw = clampf(_yaw - mm.relative.x * 0.005, _yaw_min(), _yaw_max())
		_pitch = clampf(_pitch - mm.relative.y * 0.005, _pitch_min(), CAM_PITCH_MAX)
		_update_camera()
		get_viewport().set_input_as_handled()


func _handle_key(key: InputEventKey) -> void:
	if not key.pressed or key.echo:
		return
	if _nav.handle_event(self, key):
		get_viewport().set_input_as_handled()
		return
	var handled := true
	match key.keycode:
		KEY_ESCAPE:
			if _picker.visible:
				_close_picker()
			else:
				# Mark the key first. Leaving drops this scene, and the viewport is gone after that.
				get_viewport().set_input_as_handled()
				_on_done_pressed()
				return
		KEY_P:
			if not _peek and not _picker.visible:
				_on_parts_pressed()
		KEY_W:
			if not _peek and not _picker.visible:
				_on_wires_pressed()
		KEY_B:
			if not _peek and not _picker.visible:
				_on_front_pressed()
		KEY_T:
			if not _peek and not _picker.visible:
				get_viewport().set_input_as_handled()
				_on_tune_pressed()
				return
		_:
			handled = false
	if handled:
		get_viewport().set_input_as_handled()


func _update_camera() -> void:
	var dir := Basis(Vector3.UP, _yaw) * Basis(Vector3.RIGHT, _pitch) * Vector3.BACK
	var focus := FOCUS_REAR if _rear else FOCUS
	_camera.global_position = focus + dir * _distance
	_camera.look_at(focus, Vector3.UP)
	_refresh_hood()


## The open hood is not drawn while it is between the camera and the engine, nor with the
## engine out.
func _refresh_hood() -> void:
	if _front != null:
		_front.show_hood(not _hood_off and _front.under_hood(_camera.global_position))


## Shows what of the car's own bay goes with the engine in it.
func _refresh_front_bay() -> void:
	if _front == null:
		return
	_hood_off = not _peek and not GameState.has_engine()
	_front.show_coil(not _hood_off and _engine.has_wall_coil())
	_refresh_hood()


func _yaw_min() -> float:
	return CAM_REAR_YAW_MIN if _rear else CAM_YAW_MIN


func _yaw_max() -> float:
	return CAM_REAR_YAW_MAX if _rear else CAM_YAW_MAX


func _pitch_min() -> float:
	return CAM_REAR_PITCH_MIN if _rear else CAM_PITCH_MIN


func _stop_look() -> void:
	if _look != null:
		_look.kill()
		_look = null


## Lights the bolts of part `key` and turns the camera to where the most of the ones still in
## can be clicked, or stays put when that is here. False when there is no such place.
func _show_bolts(key: String) -> bool:
	var left := _bolts_in(key)
	if left.is_empty():
		return false
	_reveal_key = key
	_reveal_left = T_REVEAL
	var from := Vector3(_yaw, _pitch, _distance)
	var near := minf(_distance, LOOK_DISTANCE_MAX)
	var best := from
	var best_count := _bolts_in_reach(key, left)
	var best_turn := 0.0
	if best_count < left.size():
		for yaw_step in 13:
			for pitch_step in 7:
				_yaw = lerpf(_yaw_min(), _yaw_max(), float(yaw_step) / 12.0)
				_pitch = lerpf(_pitch_min(), -0.25, float(pitch_step) / 6.0)
				_distance = near
				_update_camera()
				var count := _bolts_in_reach(key, left)
				var turn := absf(_yaw - from.x) + absf(_pitch - from.y)
				if count > best_count or (count == best_count and count > 0 and best != from and turn < best_turn):
					best = Vector3(_yaw, _pitch, _distance)
					best_count = count
					best_turn = turn
	_yaw = from.x
	_pitch = from.y
	_distance = from.z
	_update_camera()
	_stop_look()
	if best != from:
		_look = create_tween()
		_look.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		_look.tween_method(_look_from, from, best, T_LOOK)
	return best_count > 0


func _look_from(at: Vector3) -> void:
	_yaw = at.x
	_pitch = at.y
	_distance = at.z
	_update_camera()


## How many of part `key`'s bolts `which` a click could reach from where the camera is.
func _bolts_in_reach(key: String, which: Array[int]) -> int:
	var count := 0
	var view := get_viewport().get_visible_rect().grow(-20.0)
	for i in which:
		var at: Vector3 = (_hole_bodies[key][i] as Node3D).global_position
		if _camera.is_position_behind(at):
			continue
		var spot := _camera.unproject_position(at)
		if not view.has_point(spot) or _header.get_global_rect().has_point(spot) or _bottom.get_global_rect().has_point(spot):
			continue
		if _target_at(spot) == [key, i]:
			count += 1
	return count


# --- Bolts -------------------------------------------------------------------------


func _on_bolt(key: String, index: int) -> void:
	if _busy or not GameState.is_hood_part_fitted(key):
		return
	var bolts := GameState.hood_bolts(key)
	if index < 0 or index >= bolts.size():
		return
	var turns: int = bolts[index]
	var loosening: Array = _loosening[key]
	var next := GameState.next_bolt_turns(turns, loosening[index])
	loosening[index] = next < turns and next > 0
	GameState.set_hood_bolt(key, index, next)
	if turns == 0:
		_leave_tray(key, index)
	_busy = true
	_refresh_ui()
	if turns == 0:
		await _thread_in(key, index)
	elif next > 0:
		await _turn_bolt(key, index, turns, next)
	else:
		await _back_out(key, index)
		if is_instance_valid(self):
			await _settle()
	if not is_instance_valid(self):
		return
	_busy = false
	_refresh_ui()
	if turns > 0 and next == 0:
		_show_bolts_left(key)


## Turns to the bolts a part still has in when none of them can be reached from here.
func _show_bolts_left(key: String) -> void:
	if not GameState.is_hood_part_fitted(key):
		return
	var left := _bolts_in(key)
	if not left.is_empty() and _bolts_in_reach(key, left) == 0:
		_show_bolts(key)


## The part's bolts that are in their holes, tight or not.
func _bolts_in(key: String) -> Array[int]:
	var out: Array[int] = []
	var turns := GameState.hood_bolts(key)
	for i in turns.size():
		if turns[i] > 0:
			out.append(i)
	return out


func _turn_bolt(key: String, index: int, from: int, to: int) -> void:
	_play(_sfx_snug if to == GameState.GEARBOX_BOLT_TIGHT else _sfx_ratchet)
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_method(_set_bolt_turns.bind(key, index), float(from), float(to), T_TURN)
	await tw.finished


## Backs the last turn out, then sets the bolt in the tray on the fender.
func _back_out(key: String, index: int) -> void:
	_play(_sfx_ratchet)
	var tw := create_tween()
	tw.tween_method(_set_bolt_turns.bind(key, index), 1.0, -1.5, T_TURN * 1.4)
	await tw.finished
	if not is_instance_valid(self):
		return
	var move := create_tween()
	move.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	move.tween_property(_bolts[key][index], "global_transform", _tray_xform(key, index), T_BOLT_OUT)
	await move.finished
	_play(_sfx_tink)


## Takes the bolt out of the tray and runs it into its hole by hand.
func _thread_in(key: String, index: int) -> void:
	var move := create_tween()
	move.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	move.tween_property(_bolts[key][index], "global_transform", _bolt_xform(key, index, -1.5), T_BOLT_IN)
	await move.finished
	if not is_instance_valid(self):
		return
	_play(_sfx_ratchet)
	var tw := create_tween()
	tw.tween_method(_set_bolt_turns.bind(key, index), -1.5, float(GameState.BOLT_THREADED), T_TURN * 1.8)
	await tw.finished


func _set_bolt_turns(turns: float, key: String, index: int) -> void:
	(_bolts[key][index] as Node3D).global_transform = _bolt_xform(key, index, turns)


## Where a bolt sits with `turns` in. Below zero it is backing out of the hole.
func _bolt_xform(key: String, index: int, turns: float) -> Transform3D:
	var spot: Transform3D = _spots[key][index]
	var proud := (float(GameState.GEARBOX_BOLT_TIGHT) - turns) * BOLT_PITCH
	var local := Transform3D(spot.basis * Basis(Vector3.BACK, turns * BOLT_SPIN), spot.origin + spot.basis.z * proud)
	return _engine.frame.global_transform * local


## Stands a bolt on its head in the first free place in the tray, where it can be clicked.
## It keeps the place until it goes back in or its part comes off.
func _tray_xform(key: String, index: int) -> Transform3D:
	_leave_tray(key, index)
	var place := 0
	while _tray_places.has(place):
		place += 1
	_tray_places[place] = [key, index]
	var basis := Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5)
	var row := TRAY_REAR_ROW if _rear else (TRAY_FRONT_ROW if _front != null else TRAY_ROW)
	var rows := TRAY_REAR_ROWS if _rear else (TRAY_FRONT_ROWS if _front != null else TRAY_ROWS)
	var across := Vector3(float(place % row) - float(row - 1) * 0.5, 0.0, floorf(float(place) / row) - float(rows - 1) * 0.5)
	var at := (TRAY_REAR if _rear else TRAY) + across * (TRAY_REAR_STEP if _rear else TRAY_STEP) + Vector3(0.0, 0.012, 0.0)
	if _front != null:
		var tilt := Basis(Vector3.BACK, deg_to_rad(TRAY_FRONT_TILT))
		at = TRAY_FRONT + tilt * (across * TRAY_STEP + Vector3(0.0, 0.012, 0.0))
		basis = tilt * basis
	var body := _tray_bodies[key][index] as StaticBody3D
	body.global_position = at
	body.collision_layer = _LAYER_TRAY
	return Transform3D(basis.scaled(Vector3.ONE * _EngineAssembly.ENGINE_SCALE), at)


## Frees a bolt's place in the tray, or with no `index` those of all the part's bolts.
func _leave_tray(key: String, index: int = -1) -> void:
	for place: int in _tray_places.keys():
		var bolt: Array = _tray_places[place]
		if str(bolt[0]) == key and (index < 0 or int(bolt[1]) == index):
			_tray_places.erase(place)
	if index >= 0:
		(_tray_bodies[key][index] as StaticBody3D).collision_layer = 0


## Makes the bolts for a part as the car has it, in or out of their holes.
func _build_bolts(key: String) -> void:
	for bolt: Node3D in _bolts.get(key, []):
		(bolt as Node3D).queue_free()
	for body: Node3D in _hole_bodies.get(key, []) + _tray_bodies.get(key, []):
		(body as Node3D).queue_free()
	_bolts.erase(key)
	_bolt_mats.erase(key)
	_spots.erase(key)
	_hole_bodies.erase(key)
	_tray_bodies.erase(key)
	_leave_tray(key)
	if not _part_on(key):
		return
	var spots: Array[Transform3D] = _engine.bolt_spots(key)
	var bolts: Array[Node3D] = []
	var mats: Array[StandardMaterial3D] = []
	var bodies: Array[Node3D] = []
	var tray_bodies: Array[Node3D] = []
	var loosening: Array[bool] = []
	var turns := _bolt_turns(key)
	_spots[key] = spots
	for i in spots.size():
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.78, 0.66, 0.3)
		mat.metallic = 0.8
		mat.roughness = 0.3
		mat.emission = Color(0.95, 0.62, 0.22)
		mat.emission_energy_multiplier = 0.9
		var bolt := _make_bolt(key, mat)
		add_child(bolt)
		bolts.append(bolt)
		mats.append(mat)
		loosening.append(false)
		var body := StaticBody3D.new()
		body.collision_layer = _LAYER_BOLTS
		body.set_meta(&"hood_bolt", [key, i])
		var shape := CollisionShape3D.new()
		var sphere := SphereShape3D.new()
		sphere.radius = SPOT_RADIUS
		shape.shape = sphere
		body.add_child(shape)
		add_child(body)
		body.global_position = _engine.frame.global_transform * (spots[i].origin + spots[i].basis.z * 0.1)
		bodies.append(body)
		tray_bodies.append(_tray_body(key, i, bolt))
	_bolts[key] = bolts
	_bolt_mats[key] = mats
	_loosening[key] = loosening
	_hole_bodies[key] = bodies
	_tray_bodies[key] = tray_bodies
	for i in bolts.size():
		var t: int = turns[i] if i < turns.size() else 0
		bolts[i].global_transform = _tray_xform(key, i) if t <= 0 else _bolt_xform(key, i, float(t))


## What takes the click on `bolt` while it is in the tray: its head on the bottom, and its
## shank standing up from it with some room round it.
func _tray_body(key: String, index: int, bolt: Node3D) -> StaticBody3D:
	var shank := ((bolt.get_child(0) as MeshInstance3D).mesh as CylinderMesh).height * _EngineAssembly.ENGINE_SCALE
	var body := StaticBody3D.new()
	body.collision_layer = 0
	body.collision_mask = 0
	body.set_meta(&"hood_bolt", [key, index])
	# Radius, height, and how far up the middle is.
	for size: Vector3 in [Vector3(0.023, 0.008, 0.0), Vector3(0.012, shank + 0.006, shank * 0.5)]:
		var shape := CollisionShape3D.new()
		var post := CylinderShape3D.new()
		post.radius = size.x
		post.height = size.y
		shape.shape = post
		shape.position.y = size.z
		body.add_child(shape)
	add_child(body)
	return body


## A bolt in engine units, its axis +Z out of the hole: a hex head on a washer, or a wing
## nut for the air cleaner.
func _make_bolt(key: String, mat: Material) -> Node3D:
	var bolt := Node3D.new()
	bolt.name = "Bolt_%s" % key
	# The flat-four's carburetors stand on thin flanges that show from below.
	var shank := 0.1 if _engine.is_flat() and GameState.CARB_SLOTS.has(key) else 0.3
	if key == GameState.SLOT_COVERS:
		# Small ones, in the narrow flange between the cover and its edge.
		_cyl(bolt, 0.015, 0.12, -0.12, mat, 8)
		_cyl(bolt, 0.035, 0.008, 0.0, mat, 16)
		_cyl(bolt, 0.03, 0.045, 0.008, mat, 6)
		return bolt
	_cyl(bolt, 0.03, shank, -shank, mat, 8)
	_cyl(bolt, 0.1, 0.015, 0.0, mat, 16)
	if key == GameState.SLOT_AIR_CLEANER:
		_cyl(bolt, 0.055, 0.09, 0.015, mat, 12)
		for side: float in [-1.0, 1.0]:
			var ear := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(0.12, 0.025, 0.1)
			ear.mesh = box
			ear.material_override = mat
			ear.position = Vector3(0.1 * side, 0.0, 0.08)
			bolt.add_child(ear)
	else:
		_cyl(bolt, 0.075, 0.08, 0.015, mat, 6)
	return bolt


func _cyl(parent: Node3D, radius: float, height: float, z0: float, mat: Material, sides: int) -> void:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = sides
	mesh.rings = 1
	mi.mesh = mesh
	mi.material_override = mat
	mi.rotation.x = PI * 0.5
	mi.position = Vector3(0.0, 0.0, z0 + height * 0.5)
	parent.add_child(mi)


# --- Parts on and off ------------------------------------------------------------------


## Lifts off every part whose bolts are all out with nothing on top of it, top down, so
## taking the last bolt out of a part can bring the ones under it off after it.
func _settle() -> void:
	var again := true
	while again and is_instance_valid(self):
		again = false
		for key in TOP_DOWN:
			if not GameState.is_hood_part_fitted(key) or not GameState.hood_part_blocker(key).is_empty():
				continue
			# A part with no bolts (the camshaft, the cylinders, a VW's valve covers) waits to be clicked.
			var bolts := GameState.hood_bolts(key)
			if bolts.is_empty() or bolts.max() > 0:
				continue
			await _lift_out(key)
			again = true
			break


func _lift_out(key: String) -> void:
	var cover_turns := GameState.hood_bolts(GameState.SLOT_COVERS)
	var err := GameState.remove_hood_part(key)
	if not err.is_empty():
		_hint.text = err
		return
	var rig: Node3D = _engine.rigs.get(key, null)
	_engine.rigs.erase(key)
	# A camshaft and cylinders still in the block come up with the engine, and so does the
	# belt and what it drives on the front.
	for inside: String in [GameState.SLOT_CAM, GameState.SLOT_BARRELS]:
		if key == GameState.HOOD_ENGINE and _engine.rigs.has(inside):
			(_engine.rigs[inside] as Node3D).reparent(rig, false)
			_engine.rigs.erase(inside)
			_build_bolts(inside)
	if key == GameState.HOOD_ENGINE and _engine.rigs.has(_EngineAssembly.FRONT):
		(_engine.rigs[_EngineAssembly.FRONT] as Node3D).reparent(rig, false)
		_engine.rigs.erase(_EngineAssembly.FRONT)
	# Valve covers left on the heads come off with them, bolts and all.
	if key == GameState.SLOT_HEADS and rig != null and _engine.rigs.has(GameState.SLOT_COVERS):
		(_engine.rigs[GameState.SLOT_COVERS] as Node3D).reparent(rig, false)
		_engine.rigs.erase(GameState.SLOT_COVERS)
		var cover_bolts: Array = _bolts.get(GameState.SLOT_COVERS, [])
		_bolts.erase(GameState.SLOT_COVERS)
		for i in cover_bolts.size():
			if i < cover_turns.size() and cover_turns[i] > 0:
				(cover_bolts[i] as Node3D).reparent(rig)
			else:
				(cover_bolts[i] as Node3D).queue_free()
		_build_bolts(GameState.SLOT_COVERS)
	if key == GameState.SLOT_DISTRIBUTOR:
		_engine.rebuild(_EngineAssembly.WIRES)
	_engine.rebuild_joins(key)
	if key == GameState.SLOT_INTAKE:
		_engine.rebuild(_EngineAssembly.FRONT)
	_hint.text = "Lifting the %s off…" % str(PART_NAMES[key]).to_lower()
	_play(_sfx_clunk)
	if rig != null:
		await _move_part(key, rig, false)
		if not is_instance_valid(self):
			return
		rig.queue_free()
	_build_bolts(key)
	_refresh_part_bodies()
	_hint.text = ""


## Lowers a spare part into an empty spot and starts its bolts.
func _fit(key: String, part_id: String) -> void:
	if _busy:
		return
	var err := GameState.fit_engine(part_id) if key == GameState.HOOD_ENGINE else GameState.fit_hood_part(part_id, key)
	if not err.is_empty():
		_picker_note.text = err
		return
	_close_picker()
	_busy = true
	_refresh_ui()
	var rig: Node3D = _engine.rebuild(key)
	if key == GameState.SLOT_INTAKE:
		# A blower takes the fan off the front, and any other intake puts it back.
		_engine.rebuild(_EngineAssembly.FRONT)
	_build_bolts(key)
	var count := (_bolts.get(key, []) as Array).size()
	for i in count:
		(_bolts[key][i] as Node3D).global_transform = _tray_xform(key, i)
	_hint.text = "Lowering the %s in…" % str(PART_NAMES[key]).to_lower()
	# Heads that came off with their valve covers on bring them back.
	var covers: Node3D = null
	if key == GameState.SLOT_HEADS and rig != null and GameState.is_hood_part_fitted(GameState.SLOT_COVERS):
		covers = _engine.rebuild(GameState.SLOT_COVERS)
	if covers != null:
		covers.reparent(rig, false)
	if rig != null:
		await _move_part(key, rig, true)
		if not is_instance_valid(self):
			return
	if covers != null:
		covers.reparent(rig.get_parent(), false)
		_build_bolts(GameState.SLOT_COVERS)
	_play(_sfx_clunk)
	await _pause(T_PAUSE)
	for i in count:
		if not is_instance_valid(self):
			return
		_leave_tray(key, i)
		await _thread_in(key, i)
	if not is_instance_valid(self):
		return
	_refresh_part_bodies()
	_busy = false
	_hint.text = ""
	_refresh_ui()


## Takes a part's rig off the car, or with `on` brings it back from there: straight up, or
## on a rear-engine car out from under the lid, the engine down and out below with its tin.
func _move_part(key: String, rig: Node3D, on: bool) -> void:
	var engine := key == GameState.HOOD_ENGINE
	var path: Array[Vector3] = [Vector3.ZERO]
	if _front != null:
		if engine:
			_hood_off = true
			_refresh_hood()
		path.append(_upright(Vector3(0.0, 0.0, LIFT_ENGINE) if engine else LIFT_PART_FRONT))
	elif not _rear:
		path.append(Vector3(0.0, 0.0, LIFT_ENGINE if engine else LIFT_PART))
	elif engine:
		path.append_array(DROP_ENGINE_REAR)
	else:
		path.append(LIFT_PART_REAR)
	if on:
		path.reverse()
	var total := 0.0
	for i in path.size() - 1:
		total += path[i].distance_to(path[i + 1])
	var time := T_LIFT_ENGINE if engine else T_LIFT
	var parts: Array[Node3D] = [rig]
	if engine and _bay != null and _bay.tin != null:
		_bay.tin.visible = true
		parts.append(_bay.tin)
	_set_part_offset(path[0], parts)
	var tw := create_tween()
	for i in path.size() - 1:
		var leg := tw.tween_method(_set_part_offset.bind(parts), path[i], path[i + 1], maxf(time * path[i].distance_to(path[i + 1]) / total, 0.2))
		leg.set_trans(Tween.TRANS_SINE).set_ease((Tween.EASE_OUT if on else Tween.EASE_IN) if path.size() == 2 else Tween.EASE_IN_OUT)
	await tw.finished
	if engine and not on and is_instance_valid(self) and _bay != null and _bay.tin != null:
		_bay.tin.visible = false
	if engine and is_instance_valid(self):
		_refresh_front_bay()


## An offset in engine units on a level engine, for one that leans back.
func _upright(offset: Vector3) -> Vector3:
	return offset.rotated(Vector3.UP, -deg_to_rad(float(_own_bay.get("lean", 0.0))))


## Moves an engine part's rig, in engine units, and the bay's tin with it when that comes too.
func _set_part_offset(offset: Vector3, parts: Array[Node3D]) -> void:
	parts[0].position = offset
	if parts.size() > 1:
		_bay.place_tin(_engine.frame.global_transform.basis * offset)


func _pause(seconds: float) -> void:
	if not is_instance_valid(self):
		return
	await get_tree().create_timer(seconds).timeout


# --- Clicking --------------------------------------------------------------------------


## What a click at `screen_pos` is on: a bolt, by its hole or in the tray, or a part.
func _target_at(screen_pos: Vector2) -> Array:
	if _busy:
		return []
	var from := _camera.project_ray_origin(screen_pos)
	var to := from + _camera.project_ray_normal(screen_pos) * 20.0
	var space := get_world_3d().direct_space_state
	var bolt_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_BOLTS))
	var part_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_PARTS))
	var tray_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_TRAY))
	if not tray_hit.is_empty():
		var tray_near := from.distance_to(tray_hit["position"])
		var over := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_SOLID))
		var hole_nearer := not bolt_hit.is_empty() and from.distance_to(bolt_hit["position"]) < tray_near
		if not hole_nearer and (over.is_empty() or tray_near <= from.distance_to(over["position"])):
			return (tray_hit["collider"] as Node).get_meta(&"hood_bolt")
	if not bolt_hit.is_empty():
		var bolt_near := from.distance_to(bolt_hit["position"])
		var sight := PhysicsRayQueryParameters3D.create(from, to, _LAYER_SOLID)
		if _heads_showing():
			sight.exclude = _cover_bodies()
		# A lit bolt shows through the car's sheet metal too, and is felt for behind it.
		if _front != null and _bay_body != null:
			sight.exclude = sight.exclude + [_bay_body.get_rid()]
		var solid_hit := space.intersect_ray(sight)
		if solid_hit.is_empty() or bolt_near <= from.distance_to(solid_hit["position"]) + BOLT_PICK_DEPTH:
			var bolt := bolt_hit.get("collider") as Node
			if bolt != null and bolt.has_meta(&"hood_bolt"):
				return bolt.get_meta(&"hood_bolt")
	if not part_hit.is_empty():
		# The car's body over a part keeps a click on it from going through.
		var body_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_BODY))
		if not body_hit.is_empty() and from.distance_to(body_hit["position"]) < from.distance_to(part_hit["position"]):
			return []
	var node: Node = part_hit.get("collider") as Node if not part_hit.is_empty() else null
	if node != null and node.has_meta(&"hood_part"):
		return [str(node.get_meta(&"hood_part")), -1]
	return []


## Whether the heads' bolts show through what is in front of them. An inline engine's are
## under its valve cover, which can stay on: then they turn through it.
func _heads_showing() -> bool:
	if _reveal_left > 0.0:
		return _reveal_key == GameState.SLOT_HEADS
	return not _hover.is_empty() and str(_hover[0]) == GameState.SLOT_HEADS


func _cover_bodies() -> Array[RID]:
	var out: Array[RID] = []
	for body in _solid_bodies:
		if str(body.get_meta(&"solid_part", "")) == GameState.SLOT_COVERS:
			out.append(body.get_rid())
	return out


func _on_target(target: Array) -> void:
	var key := str(target[0])
	var index := int(target[1])
	if index >= 0:
		_on_bolt(key, index)
		return
	if key == _EngineAssembly.WIRES:
		_on_wires_pressed()
		return
	if key == _EngineAssembly.FRONT:
		_on_front_pressed()
		return
	# A part left free with its bolts out, as an older save can have it, lifts off when
	# clicked.
	var bolts := GameState.hood_bolts(key)
	if not _busy and GameState.hood_part_blocker(key).is_empty() and (bolts.is_empty() or bolts.max() <= 0):
		if bolts.is_empty():
			# A part with no bolts lifts out itself, which settling leaves to the click.
			await _lift_now(key)
		else:
			await _settle_now()
		return
	_hint.text = _part_hint(key)
	# The bolts to back out next: its own, or those of the part that has to come off first.
	var next := key
	for step in TOP_DOWN.size():
		var over := GameState.hood_part_blocker(next)
		if not PART_NAMES.has(over) or over == _EngineAssembly.WIRES:
			break
		next = over
	# What is in the way has no bolts to find (a VW's valve covers): it comes off itself.
	if not _busy and next != key and GameState.hood_bolts(next).is_empty() and GameState.hood_part_blocker(next).is_empty():
		await _lift_now(next)
		return
	_show_bolts(next)


func _part_hint(key: String) -> String:
	var blocker := GameState.hood_part_blocker(key)
	if blocker == "wires":
		return "Pull the plug wires off before the %s can come out." % str(PART_NAMES[key]).to_lower()
	if blocker == "front":
		return "Pull the %s off first." % GameState.front_drive_name()
	if not blocker.is_empty():
		return "Take the %s off first." % str(PART_NAMES[blocker]).to_lower()
	if key == GameState.SLOT_HEADS and GameState.is_hood_part_fitted(GameState.SLOT_COVERS):
		if GameState.engine_head_count() == 1:
			return "Back its bolts out and it lifts off with the valve cover on, or take the cover off first."
		return "Back their bolts out and they lift off with the valve covers on, or take the covers off first."
	return "Back its bolts out and it lifts off."


func _update_hover() -> void:
	var target: Array = []
	var vp := get_viewport()
	if not _picker.visible and not _orbiting and vp.gui_get_hovered_control() == null:
		target = _target_at(GameState.pointer_position(vp))
	if target != _hover:
		_hover = target
		for key: String in _bolt_mats.keys():
			var mats: Array = _bolt_mats[key]
			for i in mats.size():
				(mats[i] as StandardMaterial3D).emission_enabled = _hover.size() == 2 and str(_hover[0]) == key and int(_hover[1]) == i
	var shown := _reveal_key if _reveal_left > 0.0 else ""
	if shown.is_empty() and not _hover.is_empty():
		shown = str(_hover[0])
	for key: String in _bolt_mats.keys():
		for mat: StandardMaterial3D in _bolt_mats[key]:
			var pass_on: Material = _ghost if key == shown else null
			if mat.next_pass != pass_on:
				mat.next_pass = pass_on
	if _hover.is_empty():
		_tooltip.visible = false
		return
	_tooltip.text = _target_text(_hover)
	_tooltip.visible = true
	_tooltip.reset_size()
	_tooltip.position = GameState.pointer_position(vp) + Vector2(18.0, 14.0)


func _target_text(target: Array) -> String:
	var key := str(target[0])
	var index := int(target[1])
	if index < 0:
		if key == _EngineAssembly.WIRES:
			return "Plug wires — pull them off"
		if key == _EngineAssembly.FRONT:
			return "%s — pull them off" % _upper_first(GameState.front_drive_name())
		var bolted := not GameState.hood_bolts(key).is_empty()
		return "%s — %s%s" % [PART_NAMES[key], _part_name(key), " (click to find its bolts)" if bolted else ""]
	var turns: int = GameState.hood_bolts(key)[index]
	var label := _wing_nut_name(index) if key == GameState.SLOT_AIR_CLEANER else str((BOLT_NAMES_FLAT if _engine.is_flat() else BOLT_NAMES)[key][index])
	if key == GameState.SLOT_HEADS and GameState.engine_head_count() == 1:
		label = ["Head, front bolt", "Head, rear bolt"][index % 2]
	elif key == GameState.SLOT_COVERS and GameState.engine_head_count() == 1:
		label = ["Valve cover, front bolt", "Valve cover, rear bolt"][index % 2]
	if turns == 0:
		return "%s — thread it in" % label
	if _loosening[key][index] or turns >= GameState.GEARBOX_BOLT_TIGHT:
		return "%s — loosen" % label
	return "%s — tighten" % label


## One air cleaner's wing nut, front to back along the carburetors.
func _wing_nut_name(index: int) -> String:
	var nuts := GameState.hood_bolt_count(GameState.SLOT_AIR_CLEANER)
	if nuts == 1:
		return "Air cleaner wing nut"
	if _engine.is_flat():
		return "%s air cleaner wing nut" % ("Left" if index == 0 else "Right")
	return "%s air cleaner wing nut" % ("Front" if index == 0 else ("Rear" if index == nuts - 1 else "Middle"))


func _part_name(key: String) -> String:
	if key == GameState.HOOD_ENGINE:
		return str(GameState.get_equipped_engine().get("name", "Engine"))
	return str(GameState.slot_part(key).get("name", "none"))


## Click boxes around each part, from its meshes' bounds.
func _refresh_part_bodies() -> void:
	_recapture_reflections()
	for bodies: Array in _part_bodies.values():
		for body: Node3D in bodies:
			(body as Node3D).queue_free()
	_part_bodies.clear()
	for body in _solid_bodies:
		body.queue_free()
	_solid_bodies.clear()
	for key: String in _engine.rigs.keys():
		var rig: Node3D = _engine.rigs[key]
		if not is_instance_valid(rig):
			continue
		var solid := _solid_body(rig)
		solid.set_meta(&"solid_part", key)
		_solid_bodies.append(solid)
		# The heads are one part but a box each, so the one box does not take in the
		# whole top of the engine between them, and so are the cylinders and the covers of
		# an engine with a pair on each side; the front drive a box for each piece (belt,
		# fan, generator, pulleys), so it does not cover the front of the engine.
		var pieces: Array = [rig]
		if key in [GameState.SLOT_HEADS, GameState.SLOT_BARRELS, GameState.SLOT_COVERS]:
			pieces = rig.get_children().filter(func(piece: Node) -> bool: return str(piece.name) != "Pistons")
		# A blower's too: its belt runs down the front past the crank.
		if key == _EngineAssembly.FRONT or (key == GameState.SLOT_INTAKE and _engine.has_blower()):
			pieces = rig.find_children("*", "MeshInstance3D", true, false)
		var bodies: Array[Node3D] = []
		for piece: Node in pieces:
			var box := _world_bounds(piece)
			if box.size == Vector3.ZERO:
				continue
			var body := StaticBody3D.new()
			body.set_meta(&"hood_part", key)
			var shape := CollisionShape3D.new()
			var bshape := BoxShape3D.new()
			bshape.size = box.size
			shape.shape = bshape
			body.add_child(shape)
			add_child(body)
			body.global_position = box.get_center()
			bodies.append(body)
		if not bodies.is_empty():
			_part_bodies[key] = bodies
	# Parts lower down are under the ones on top: keep only their hot spots' bodies on
	# top by shrinking the engine's to its lower half, where nothing sits over it.
	if _part_bodies.has(GameState.HOOD_ENGINE):
		var body: StaticBody3D = _part_bodies[GameState.HOOD_ENGINE][0]
		var shape := (body.get_child(0) as CollisionShape3D).shape as BoxShape3D
		shape.size.y *= 0.5
		body.global_position.y -= shape.size.y * 0.5


## Every mesh under `node` as one collision surface in world space, on the layer only the
## bolts' line of sight looks at.
func _solid_body(node: Node) -> StaticBody3D:
	var faces := PackedVector3Array()
	for mi in node.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh != null and m.is_visible_in_tree():
			faces.append_array(m.global_transform * m.mesh.get_faces())
	var body := StaticBody3D.new()
	body.collision_layer = _LAYER_SOLID
	body.collision_mask = 0
	if not faces.is_empty():
		var shape := CollisionShape3D.new()
		var surface := ConcavePolygonShape3D.new()
		surface.set_faces(faces)
		surface.backface_collision = true
		shape.shape = surface
		body.add_child(shape)
	add_child(body)
	return body


func _world_bounds(node: Node) -> AABB:
	var out := AABB()
	var started := false
	for mi in node.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		var local := m.get_aabb()
		var xf := m.global_transform
		var box := AABB(xf * local.position, Vector3.ZERO)
		for i in 8:
			box = box.expand(xf * local.get_endpoint(i))
		if started:
			out = out.merge(box)
		else:
			out = box
			started = true
	return out


# --- UI ----------------------------------------------------------------------------------


func _on_parts_pressed() -> void:
	if _busy:
		return
	_open_picker()


func _on_wires_pressed() -> void:
	if _busy:
		return
	var err := GameState.set_plug_wires(not GameState.plug_wires)
	if not err.is_empty():
		_hint.text = err
		return
	_play(_sfx_snap)
	_engine.rebuild(_EngineAssembly.WIRES)
	_refresh_part_bodies()
	_hint.text = "Plug wires on." if GameState.plug_wires else "Plug wires off."
	_refresh_ui()
	# The wires held the distributor and heads down; with their bolts already out they
	# come off now.
	if not GameState.plug_wires:
		await _settle_now()


## Pulls the belt and what it drives off the front of the engine, or puts them back.
func _on_front_pressed() -> void:
	if _busy:
		return
	var err := GameState.set_front_drive(not GameState.front_drive)
	if not err.is_empty():
		_hint.text = err
		return
	_play(_sfx_snap)
	_engine.rebuild(_EngineAssembly.FRONT)
	_refresh_part_bodies()
	var what := _upper_first(GameState.front_drive_name())
	_hint.text = "%s on." % what if GameState.front_drive else "%s off." % what
	_refresh_ui()
	# What was under the shroud with its bolts already out comes off now.
	if not GameState.front_drive:
		await _settle_now()


static func _upper_first(text: String) -> String:
	return text.left(1).to_upper() + text.substr(1)


## Lifts off whatever is free to come off, keeping the screen busy while it goes.
func _settle_now() -> void:
	_busy = true
	_refresh_ui()
	await _settle()
	if not is_instance_valid(self):
		return
	_busy = false
	_refresh_ui()


func _lift_now(key: String) -> void:
	_busy = true
	_refresh_ui()
	await _lift_out(key)
	# What was under it with its bolts already out comes off now.
	if is_instance_valid(self):
		await _settle()
	if not is_instance_valid(self):
		return
	_busy = false
	_refresh_ui()


func _on_tune_pressed() -> void:
	if _busy:
		return
	var trouble := GameState.engine_trouble()
	if not trouble.is_empty():
		_hint.text = "It won't start. %s" % trouble
		return
	_nav.clear()
	get_tree().change_scene_to_file(GameState.SCENE_TUNE)


func _on_done_pressed() -> void:
	if _busy:
		return
	_nav.clear()
	if _peek:
		GameState.hood_peek.clear()
		GameState.current_scene_path = GameState.scene_drive_in()
		get_tree().change_scene_to_file(GameState.scene_drive_in())
		return
	get_tree().change_scene_to_file(GameState.scene_garage())


func _part_on(key: String) -> bool:
	if not _peek:
		return GameState.is_hood_part_fitted(key)
	if key == GameState.HOOD_ENGINE:
		return not _peek_engine.is_empty()
	var part: Variant = _peek_slots.get(key, {})
	return part is Dictionary and not (part as Dictionary).is_empty()


func _bolt_turns(key: String) -> Array[int]:
	if not _peek:
		return GameState.hood_bolts(key)
	var turns: Array[int] = []
	for _i: int in _engine.bolt_spots(key).size():
		turns.append(GameState.GEARBOX_BOLT_TIGHT)
	return turns


## Empty spots the spare parts could go into now.
func _open_spots() -> Array[String]:
	var out: Array[String] = []
	if not GameState.has_engine():
		return [GameState.HOOD_ENGINE]
	for key in GameState.active_slots():
		if GameState.HOOD_SLOTS.has(key) and not GameState.is_hood_part_fitted(key):
			out.append(key)
	return out


func _open_picker() -> void:
	for child in _picker_rows.get_children():
		_picker_rows.remove_child(child)
		child.free()
	var spots := _open_spots()
	for key in spots:
		var heading := _ui_label(str(PART_NAMES[key]), 18)
		heading.add_theme_color_override(&"font_color", Color(0.95, 0.75, 0.45))
		_picker_rows.add_child(heading)
		var trouble := GameState.hood_spot_trouble(key)
		if not trouble.is_empty():
			_picker_rows.add_child(_ui_label(trouble, 15))
			continue
		var spares: Array[Dictionary] = []
		if key == GameState.HOOD_ENGINE:
			spares = GameState.spare_engines()
		else:
			for part in GameState.spare_slot_parts(key):
				if (not GameState.CARB_SLOTS.has(key) or GameState.carb_fits_intake(part)) \
						and GameState.part_fit_trouble(part).is_empty():
					spares.append(part)
		if spares.is_empty():
			_picker_rows.add_child(_ui_label("None in spare parts. The newspaper sells them.", 15))
		for part in spares:
			_picker_rows.add_child(_picker_row(key, part))
	if not GameState.has_engine() and (not _rear or not GameState.fitted_mounts().is_empty()):
		_add_mounts_rows()
	if spots.is_empty():
		_picker_note.text = "Everything is on. Take a part off to put a different one on."
	else:
		_picker_note.text = "Pick a part to put in."
	_picker.visible = true
	_sync_nav()


func _picker_row(key: String, part: Dictionary) -> HBoxContainer:
	var detail := "%s   %.0f hp" % [GameState.fits_text(part), float(part.get("hp", 0.0))] if key == GameState.HOOD_ENGINE else GameState.part_detail(part)
	var trouble := ""
	if key == GameState.HOOD_ENGINE:
		# An engine of another make shows what it needs before it is picked.
		trouble = GameState.engine_fit_trouble(part)
		if not trouble.is_empty():
			detail += "\n" + trouble
	if key == GameState.SLOT_HEADS:
		var covers := GameState.listing_by_id(GameState.PARTS, str(GameState.covers_still_on(str(part.get("id", ""))).get("id", "")))
		if not covers.is_empty():
			detail += "\nStill with the %s on" % str(covers.get("name", "valve covers"))
	var row := _picker_button_row(str(part.get("name", "Part")), detail, "Fit", _fit.bind(key, str(part.get("id", ""))))
	if not trouble.is_empty():
		(row.get_child(1) as Button).disabled = true
	return row


func _picker_button_row(title: String, detail: String, action: String, pressed: Callable) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override(&"separation", 12)
	var label := _ui_label("%s\n%s" % [title, detail], 16)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(label)
	var button := Button.new()
	button.text = action
	button.custom_minimum_size = Vector2(72, 0)
	button.pressed.connect(pressed)
	row.add_child(button)
	return row


## With the engine out the frame is bare: engine mounts for another make's engine go on
## or come off there.
func _add_mounts_rows() -> void:
	var heading := _ui_label("Engine mounts", 18)
	heading.add_theme_color_override(&"font_color", Color(0.95, 0.75, 0.45))
	_picker_rows.add_child(heading)
	var fitted := GameState.fitted_mounts()
	var spares := GameState.spare_mounts()
	if fitted.is_empty() and spares.is_empty():
		_picker_rows.add_child(_ui_label("For an engine of another make. Royal Rods sells them.", 15))
		return
	for part in fitted:
		_picker_rows.add_child(_picker_button_row(str(part.get("name", "Engine mounts")), "%s · on the car" % GameState.fits_text(part), "Take off", _mounts.bind(str(part.get("id", "")), false)))
	for part in spares:
		var detail := GameState.fits_text(part)
		var trouble := GameState.mounts_fit_trouble(part)
		if not trouble.is_empty():
			detail += "\n" + trouble
		var row := _picker_button_row(str(part.get("name", "Engine mounts")), detail, "Fit", _mounts.bind(str(part.get("id", "")), true))
		(row.get_child(1) as Button).disabled = not trouble.is_empty()
		_picker_rows.add_child(row)


## Bolts engine mounts onto the bare frame, or takes them off into spare parts.
func _mounts(part_id: String, on: bool) -> void:
	if _busy:
		return
	var err := GameState.fit_mounts(part_id) if on else GameState.remove_mounts(part_id)
	if not err.is_empty():
		_picker_note.text = err
		return
	_play(_sfx_clunk)
	var fits := GameState.fits_text(GameState.listing_by_id(GameState.PARTS, part_id))
	_open_picker()
	_picker_note.text = ("Mounts for a %s are on the frame." if on else "Mounts for a %s are in spare parts.") % fits
	_refresh_ui()


func _close_picker() -> void:
	_picker.visible = false
	_sync_nav()


func _sync_nav() -> void:
	if _peek:
		_nav.setup([_done_btn])
		return
	if _picker.visible:
		_nav.setup(_nav.collect_buttons(_picker))
	else:
		_nav.setup([_parts_btn, _wires_btn, _front_btn, _tune_btn, _done_btn])


func _refresh_ui() -> void:
	if _peek:
		_refresh_peek_ui()
		return
	if GameState.has_engine():
		var engine := GameState.get_equipped_engine()
		_engine_label.text = "%s · %.0f hp" % [str(engine.get("name", "Engine")), GameState.engine_power_hp]
	else:
		_engine_label.text = "No engine"
	var lines: Array[String] = []
	var active := GameState.active_slots()
	for key: String in ["engine"] + GameState.HOOD_SLOTS:
		if not GameState.is_hood_part_fitted(key):
			if key == GameState.HOOD_ENGINE or active.has(key):
				lines.append("%s: none" % PART_NAMES[key])
			continue
		var name := _part_name(key)
		if key == GameState.HOOD_ENGINE:
			name = "bolts" if _engine.is_flat() else "mounts"
		lines.append("%s: %s (%s)" % [PART_NAMES[key], name, _bolt_state(key)])
	for part in GameState.fitted_mounts():
		lines.append("Engine mounts: %s" % GameState.fits_text(part))
	if GameState.has_engine():
		lines.append("Plug wires: %s" % ("on" if GameState.plug_wires else "off"))
		lines.append("%s: %s" % [_upper_first(GameState.front_drive_name()), "on" if GameState.front_drive else "off"])
	_parts_label.text = "\n".join(lines)
	_wires_btn.text = "Wires off (W)" if GameState.plug_wires else "Wires on (W)"
	_front_btn.text = "Belt off (B)" if GameState.front_drive else "Belt on (B)"
	for b: Button in [_parts_btn, _wires_btn, _front_btn, _tune_btn, _done_btn]:
		(b as Button).disabled = _busy
	if _busy:
		return
	if _hint.text.is_empty() or _hint.text.ends_with("…"):
		var trouble := GameState.engine_trouble()
		_hint.text = "Ready to run. Tune sets the timing." if trouble.is_empty() else trouble


func _refresh_peek_ui() -> void:
	var has_engine := not _peek_engine.is_empty()
	var mystery := not _peek_terms.is_empty()
	var engine_name := _peek_terms[0] if mystery else str(_peek_engine.get("name", "Engine"))
	var power := "???" if mystery else "%.0f" % _peek_hp
	_engine_label.text = "%s · %s hp" % [engine_name, power] if has_engine else "No engine"
	var lines: Array[String] = ["Engine: %s" % engine_name if has_engine else "Engine: none"]
	for key in GameState.HOOD_SLOTS:
		var part: Variant = _peek_slots.get(key, {})
		if not part is Dictionary or (part as Dictionary).is_empty():
			continue
		var part_name := _peek_terms[lines.size()] if mystery else str((part as Dictionary).get("name", "none"))
		lines.append("%s: %s" % [PART_NAMES[key], part_name])
	if has_engine:
		lines.append("Plug wires: on")
	_parts_label.text = "\n".join(lines)
	_hint.text = "Close the hood when you've seen enough."
	_parts_btn.visible = false
	_wires_btn.visible = false
	_front_btn.visible = false
	_tune_btn.visible = false
	_done_btn.text = "Close"
	_done_btn.disabled = false


func _bolt_state(key: String) -> String:
	var bolts := GameState.hood_bolts(key)
	# The camshaft, the cylinders and a VW's valve covers have none.
	if bolts.is_empty():
		return "in place"
	if bolts.min() >= GameState.GEARBOX_BOLT_TIGHT:
		return "tight"
	if bolts.max() == 0:
		return "bolts out"
	return "loose"


func _build_ui() -> void:
	var header := PanelContainer.new()
	_header = header
	header.add_theme_stylebox_override(&"panel", _panel_style())
	header.position = Vector2(16, 16)
	header.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(header)
	var info := VBoxContainer.new()
	info.add_theme_constant_override(&"separation", 4)
	header.add_child(info)
	var title_name := _peek_name if _peek else GameState.car_name
	info.add_child(_ui_label("Under the hood — %s" % title_name, 22))
	_engine_label = _ui_label("", 17)
	info.add_child(_engine_label)
	_parts_label = _ui_label("", 15)
	info.add_child(_parts_label)

	var bottom := PanelContainer.new()
	_bottom = bottom
	bottom.add_theme_stylebox_override(&"panel", _panel_style())
	bottom.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.offset_left = 16.0
	bottom.offset_right = -16.0
	bottom.offset_top = -72.0
	bottom.offset_bottom = -16.0
	_ui.add_child(bottom)
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override(&"separation", 12)
	bottom.add_child(bar)
	_hint = _ui_label("", 18)
	_hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bar.add_child(_hint)
	_parts_btn = _button("Parts (P)", _on_parts_pressed, bar)
	_wires_btn = _button("Wires (W)", _on_wires_pressed, bar)
	_front_btn = _button("Belt (B)", _on_front_pressed, bar)
	_tune_btn = _button("Tune (T)", _on_tune_pressed, bar)
	_done_btn = _button("Done", _on_done_pressed, bar)
	_done_btn.custom_minimum_size = Vector2(96, 0)

	_tooltip = _ui_label("", 18)
	_tooltip.visible = false
	_tooltip.add_theme_color_override(&"font_shadow_color", Color(0, 0, 0, 0.9))
	_tooltip.add_theme_constant_override(&"shadow_offset_x", 2)
	_tooltip.add_theme_constant_override(&"shadow_offset_y", 2)
	_ui.add_child(_tooltip)

	_build_picker()
	_sync_nav()


func _button(text: String, handler: Callable, parent: Control) -> Button:
	var b := Button.new()
	b.text = text
	b.pressed.connect(handler)
	parent.add_child(b)
	return b


func _build_picker() -> void:
	_picker = Control.new()
	_picker.name = "Picker"
	_picker.set_anchors_preset(Control.PRESET_FULL_RECT)
	_picker.mouse_filter = Control.MOUSE_FILTER_STOP
	_picker.visible = false
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.05, 0.06, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_picker.add_child(dim)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override(&"panel", _panel_style())
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.offset_left = -280.0
	panel.offset_right = 280.0
	panel.offset_top = -230.0
	panel.offset_bottom = 230.0
	_picker.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 10)
	panel.add_child(box)
	var title := _ui_label("Spare parts", 22)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	_picker_note = _ui_label("", 16)
	_picker_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_picker_note)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(scroll)
	# Room on the right for the scroll bar beside the Fit buttons.
	var margin := MarginContainer.new()
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	margin.add_theme_constant_override(&"margin_right", 12)
	scroll.add_child(margin)
	_picker_rows = VBoxContainer.new()
	_picker_rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_picker_rows.add_theme_constant_override(&"separation", 10)
	margin.add_child(_picker_rows)
	_picker_close = Button.new()
	_picker_close.text = "Forget it"
	_picker_close.pressed.connect(_close_picker)
	box.add_child(_picker_close)
	_ui.add_child(_picker)


func _ui_label(text: String, font_size: int) -> Label:
	var label := Label.new()
	label.text = text
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override(&"font_size", font_size)
	label.add_theme_color_override(&"font_color", _CREAM)
	return label


func _panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.12, 0.09, 0.07, 0.92)
	style.border_color = Color(0.55, 0.12, 0.1, 1.0)
	style.set_border_width_all(2)
	style.content_margin_left = 14.0
	style.content_margin_right = 14.0
	style.content_margin_top = 10.0
	style.content_margin_bottom = 10.0
	return style


# --- Scene building ----------------------------------------------------------------------


func _build_world() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.05, 0.045, 0.04)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.5, 0.45)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	_shop_reflections(env)
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)
	# Trouble light hung from the open hood, and a cool fill from the shop.
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(-0.5, 1.5, 0.2) if _rear else (Vector3(-0.1, 1.4, 0.25) if not _own_bay.is_empty() else Vector3(-0.2, 1.75, 0.25))
	lamp.light_color = Color(1.0, 0.88, 0.7)
	lamp.light_energy = 1.6
	lamp.omni_range = 3.5
	lamp.shadow_enabled = true
	add_child(lamp)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-1.8, 1.4, 1.4)
	fill.light_color = Color(0.7, 0.78, 0.95)
	fill.light_energy = 0.8
	fill.omni_range = 5.0
	add_child(fill)
	# What shows a part's bolts through the engine.
	_ghost = StandardMaterial3D.new()
	_ghost.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_ghost.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_ghost.albedo_color = Color(1.0, 0.72, 0.2, 0.45)
	_ghost.no_depth_test = true


## Chrome and polished metal need something to reflect: a dim shop, lighter overhead, with
## fluorescent tubes on the ceiling and the open door (shaders/shop_sky.gdshader).
static func _shop_reflections(env: Environment) -> void:
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/shop_sky.gdshader")
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.sky = sky
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY


## A probe over the bay so chrome and polished parts (the blower case, chrome air cleaners)
## show the engine and bay around them as well as the shop; the sky alone left a mirror
## finish one flat tone. It captures once, and again whenever the engine changes.
func _build_reflections() -> void:
	_reflections = ReflectionProbe.new()
	_reflections.position = Vector3(-0.35, 1.05, 0.0) if _rear else Vector3(0.0, 0.98, 0.0)
	_reflections.size = Vector3(2.4, 2.2, 3.0)
	_reflections.box_projection = true
	_reflections.update_mode = ReflectionProbe.UPDATE_ONCE
	_reflections.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	add_child(_reflections)


func _recapture_reflections() -> void:
	if _reflections != null:
		# Setting its cull mask marks it for another capture (its intensity does not).
		_reflections.cull_mask = _reflections.cull_mask


## The bay around the engine: floor, frame rails, inner fenders, radiator and its support,
## the fenders and cowl in the car's paint, and the hood propped open.
func _build_bay() -> void:
	var concrete := _mat(Color(0.32, 0.31, 0.3), 0.0, 0.9)
	var under := _mat(Color(0.08, 0.075, 0.07), 0.2, 0.8)
	var paint := _mat(_body_color(), 0.3, 0.4)
	var frame := _mat(Color(0.1, 0.1, 0.1), 0.4, 0.6)
	var core := _mat(Color(0.12, 0.12, 0.11), 0.5, 0.7)
	var tray := _mat(Color(0.6, 0.6, 0.62), 0.8, 0.3)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(9.0, 9.0)
	floor.mesh = plane
	floor.material_override = concrete
	add_child(floor)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(2.4, 0.12, 0.08), Vector3(0.1, 0.32, 0.46 * side), frame)
		# Inner fender, the fender top, and the wheel well below it.
		_box(Vector3(1.6, 0.5, 0.03), Vector3(-0.1, 0.62, 0.66 * side), under)
		_box(Vector3(1.9, 0.05, 0.24), Vector3(-0.15, 0.95, 0.8 * side), paint)
		_box(Vector3(1.9, 0.5, 0.03), Vector3(-0.15, 0.72, 0.92 * side), paint)
	# Radiator support and radiator ahead of the engine, firewall and cowl behind it.
	_box(Vector3(0.06, 0.62, 1.3), Vector3(-0.78, 0.62, 0.0), under)
	_box(Vector3(0.07, 0.48, 1.0), Vector3(-0.72, 0.63, 0.0), core)
	_box(Vector3(0.08, 0.06, 1.88), Vector3(-0.8, 0.95, 0.0), paint)
	_box(Vector3(0.04, 0.7, 1.3), Vector3(0.78, 0.6, 0.0), under)
	_box(Vector3(0.4, 0.05, 1.86), Vector3(0.98, 0.97, 0.0), paint)
	# The hood, hinged at the cowl and propped up.
	var hood := Node3D.new()
	hood.position = Vector3(0.78, 0.98, 0.0)
	hood.rotation.z = deg_to_rad(-68.0)
	add_child(hood)
	var panel := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(1.55, 0.03, 1.8)
	panel.mesh = mesh
	panel.material_override = paint
	panel.position = Vector3(-0.78, 0.0, 0.0)
	hood.add_child(panel)
	var lining := MeshInstance3D.new()
	var lmesh := BoxMesh.new()
	lmesh.size = Vector3(1.4, 0.01, 1.6)
	lining.mesh = lmesh
	lining.material_override = under
	lining.position = Vector3(-0.78, -0.02, 0.0)
	hood.add_child(lining)
	# Parts tray on the left fender for the bolts that are out.
	_box(Vector3(TRAY_STEP * (TRAY_ROW + 0.5), 0.012, TRAY_STEP * (TRAY_ROWS + 0.6)), TRAY, tray)


## The back of a rear-engine car round its engine (`rear_bay.gd`), its lid open, and the
## transaxle ahead of the engine. The player's car is up on stands, so the engine can come
## out from below.
func _build_rear_bay() -> void:
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12.0, 12.0)
	floor.mesh = plane
	floor.material_override = _mat(Color(0.32, 0.31, 0.3), 0.0, 0.9)
	add_child(floor)
	_bay = _RearBay.new()
	_bay.name = "RearBay"
	add_child(_bay)
	_bay.build(CRANK_Y, GameState.hood_peek)
	if _peek:
		floor.position.y = _bay.position.y
	else:
		var stand := _mat(Color(0.45, 0.06, 0.05), 0.3, 0.5)
		for at: Vector3 in _bay.stand_points():
			var post := MeshInstance3D.new()
			var cone := CylinderMesh.new()
			cone.top_radius = 0.025
			cone.bottom_radius = 0.11
			cone.height = at.y
			cone.radial_segments = 4
			post.mesh = cone
			post.material_override = stand
			post.position = Vector3(at.x, at.y * 0.5, at.z)
			add_child(post)
		_build_tray_stand()
		if not GameState.has_engine() and _bay.tin != null:
			_bay.tin.visible = false
	# A rival's transaxle is taken to be in.
	if _peek or (GameState.has_gearbox() and _Transaxle.is_transaxle(GameState.get_equipped_gearbox())):
		# Neither end of the axles is in what shows, so a rival's are not looked up.
		var transaxle := _Transaxle.build(["transaxle_", "axle_retainer"], [], false)
		add_child(transaxle)
		transaxle.position = Vector3(_Transaxle.FACE_MM * 0.001, CRANK_Y, 0.0)
	_add_bay_solid.call_deferred()


## The car's own engine bay, on a car whose file has one. False when there is none.
func _build_front_bay() -> bool:
	if _own_bay.is_empty():
		return false
	_front = _FrontBay.new()
	_front.name = "FrontBay"
	add_child(_front)
	if not _front.build(Vector3(0.0, CRANK_Y - _EngineAssembly.CRANK_Z * _EngineAssembly.ENGINE_SCALE, 0.0), GameState.hood_peek):
		_front.queue_free()
		_front = null
		_own_bay = {}
		return false
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12.0, 12.0)
	floor.mesh = plane
	floor.material_override = _mat(Color(0.32, 0.31, 0.3), 0.0, 0.9)
	floor.position.y = _front.position.y
	add_child(floor)
	if not _peek:
		var tray := _box(Vector3(TRAY_STEP * (TRAY_FRONT_ROW + 0.5), 0.012, TRAY_STEP * (TRAY_FRONT_ROWS + 0.4)), TRAY_FRONT, _mat(Color(0.3, 0.31, 0.33), 0.6, 0.55))
		tray.rotation.z = deg_to_rad(TRAY_FRONT_TILT)
	_add_bay_solid.call_deferred()
	return true


## The stand the bolts wait on: a tray with a rim on a post, its foot on the floor.
func _build_tray_stand() -> void:
	var red := _mat(Color(0.5, 0.05, 0.04), 0.2, 0.4)
	var steel := _mat(Color(0.6, 0.6, 0.62), 0.8, 0.3)
	var size := Vector2(TRAY_REAR_ROW + 0.8, TRAY_REAR_ROWS + 0.8) * TRAY_REAR_STEP
	_box(Vector3(size.x, 0.012, size.y), TRAY_REAR, steel)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(size.x + 0.02, 0.035, 0.01), TRAY_REAR + Vector3(0.0, 0.01, (size.y * 0.5 + 0.005) * side), red)
		_box(Vector3(0.01, 0.035, size.y), TRAY_REAR + Vector3((size.x * 0.5 + 0.005) * side, 0.01, 0.0), red)
	_box(Vector3(0.035, TRAY_REAR.y, 0.035), Vector3(TRAY_REAR.x, TRAY_REAR.y * 0.5, TRAY_REAR.z), steel)
	_box(Vector3(size.x, 0.03, 0.05), Vector3(TRAY_REAR.x, 0.02, TRAY_REAR.z), red)
	_box(Vector3(0.05, 0.03, size.y * 1.4), Vector3(TRAY_REAR.x, 0.02, TRAY_REAR.z), red)


## The car's body as a surface: it hides bolts, and stops clicks on what is behind it.
func _add_bay_solid() -> void:
	var faces := _front.solid_faces(FOCUS) if _front != null else _bay.solid_faces()
	if faces.is_empty():
		return
	var body := StaticBody3D.new()
	body.collision_layer = _LAYER_SOLID | _LAYER_BODY
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var surface := ConcavePolygonShape3D.new()
	surface.set_faces(faces)
	surface.backface_collision = true
	shape.shape = surface
	body.add_child(shape)
	add_child(body)
	_bay_body = body


func _body_color() -> Color:
	if _peek:
		return _peek_color
	return GameState.car_color


func _box(size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	add_child(mi)
	return mi


func _mat(color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = roughness
	return mat


# --- Sounds --------------------------------------------------------------------------------


func _build_sounds() -> void:
	_sfx_ratchet = _sfx(_wav(_ratchet_samples(5, 0.3, 2600.0, 0.7)))
	_sfx_snug = _sfx(_wav(_snug_samples()))
	_sfx_clunk = _sfx(_wav(_clunk_samples()))
	_sfx_tink = _sfx(_wav(_tink_samples()))
	_sfx_snap = _sfx(_wav(_ratchet_samples(1, 0.12, 900.0, 0.8)))


func _sfx(stream: AudioStreamWAV) -> AudioStreamPlayer:
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = -6.0
	add_child(player)
	return player


func _play(player: AudioStreamPlayer) -> void:
	if player != null:
		player.play()


func _wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(samples.size() * 2)
	for i in samples.size():
		data.encode_s16(i * 2, int(clampf(samples[i], -1.0, 1.0) * 32767.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = _RATE
	wav.stereo = false
	wav.data = data
	return wav


## Pawl clicks of a ratchet wrench, `clicks` of them spread over `length` seconds.
func _ratchet_samples(clicks: int, length: float, pitch: float, level: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(int(length * _RATE))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var span := int(0.014 * _RATE)
	for c in clicks:
		var start := int((float(c) + 0.1) / float(clicks) * out.size())
		for k in span:
			var i := start + k
			if i >= out.size():
				break
			var t := float(k) / _RATE
			var env := exp(-t * 480.0)
			out[i] += (rng.randf_range(-1.0, 1.0) * 0.55 + sin(TAU * pitch * t) * 0.45) * env * level
	return out


## The last click of a bolt pulling up tight: two clicks, then a heavier one.
func _snug_samples() -> PackedFloat32Array:
	var out := _ratchet_samples(2, 0.32, 2600.0, 0.7)
	var hit := _ratchet_samples(1, 0.16, 1500.0, 1.0)
	var at := int(0.2 * _RATE)
	for k in hit.size():
		if at + k < out.size():
			out[at + k] += hit[k]
	return out


## Iron on iron: a part seating on its studs, or coming off them.
func _clunk_samples() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(int(0.45 * _RATE))
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in out.size():
		var t := float(i) / _RATE
		var body := (sin(TAU * 72.0 * t) * 0.7 + sin(TAU * 151.0 * t) * 0.35) * exp(-t * 14.0)
		var knock := rng.randf_range(-1.0, 1.0) * exp(-t * 90.0) * 0.6
		var ring := sin(TAU * 1240.0 * t) * exp(-t * 26.0) * 0.12
		out[i] = (body + knock + ring) * 0.8
	return out


## A bolt dropped into the steel tray.
func _tink_samples() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(int(0.4 * _RATE))
	for bounce in 2:
		var at := int((0.0 if bounce == 0 else 0.09) * _RATE)
		var level := 0.5 if bounce == 0 else 0.2
		for k in out.size() - at:
			var t := float(k) / _RATE
			var env := exp(-t * 34.0) * level
			out[at + k] += (sin(TAU * 2650.0 * t) + sin(TAU * 4100.0 * t) * 0.6 + sin(TAU * 6200.0 * t) * 0.3) * env * 0.5
	return out
