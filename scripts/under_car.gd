extends Node3D

## On the creeper under the car, which sits on jack stands, looking up at the whole
## underside with the front of the car to the right. Click the exhaust manifolds, the
## exhaust pipes, a muffler, or the rear end to swap it for a spare. The exhaust can
## come off and leave the headers open, and a muffler can come off and leave its pipe
## ending open where the muffler bolted on. A dual exhaust has a muffler on each side.
## The springs and shocks are at all four corners, and they swap as a set.

const _MenuNav := preload("res://scripts/menu_nav.gd")
const _EngineAssembly := preload("res://scripts/engine_assembly.gd")
const _Transaxle := preload("res://scripts/transaxle.gd")
const _GearboxModel := preload("res://scripts/gearbox_model.gd")
const _OwnUnderside := preload("res://scripts/own_underside.gd")
const _CarScene := preload("res://scenes/car_vehicle_visual.tscn")

## Engine models are built about four and a half times real size.
const ENGINE_SCALE := 0.22
## Rear face of the block and the crank center, in engine model units once it is stood up.
const ENGINE_REAR_X := 1.5
const ENGINE_CRANK_Y := -0.36
## Heights off the floor, in meters, with the car up on stands and the wheels hanging.
const CRANK_Y := 1.01
const AXLE_Y := 0.71
## A car shown by its own model (`_own`) is lower under its floor, and stands this much higher.
const OWN_LIFT := 0.24
## How far behind the middle of the engine its block ends, with no engine in it to tell.
const OWN_FLANGE := 0.33
## How tall its mufflers are beside the usual ones, to go between its floor and the ground.
const OWN_MUFFLER_TALL := 0.8
const PIPE_Y := 0.85
const FRAME_Y := 0.94
const PAN_Y := 1.08
## The engine bay seen from below, open up to just over the manifolds: its roof, and how far
## it runs ahead of the front axle and back past the engine.
const BAY_Y := 1.38
const BAY_AHEAD := 0.02
const BAY_BEHIND := 0.1
const BAY_HALF := 0.54
const WHEEL_R := 0.34
const TRACK_HALF := 0.74
const FRAME_HALF := 0.48
const BODY_HALF := 0.86
## The back of the bell housing cast on the Ford flathead's block (tools/make_flathead.py,
## inches), which is where the transmission starts.
const _FH_BELL_BACK := 15.3
## Engine model nodes that come off with the belt (`GameState.front_drive`): the
## flathead's belt, generator, fan and pulleys, and the small-block's pulleys and bracket.
const _FRONT_NODES: Array[String] = ["belt", "generator", "pulley_generator", "pulley_pump", "fan_", "upper_pulley", "alternator", "accessory_bracket"]
## Exhaust ports along each head, and how far out from the crank line the heads are.
const PORT_COUNT := 4
const PORT_STEP := 0.13
const HEAD_Z := 0.235
## The pipes run back at this spread, and the mufflers hang this far either side of the
## tunnel. A single exhaust's muffler is on the right.
const PIPE_Z := 0.3
const MUFFLER_Z := 0.3
## The car's right side is -Z: it faces -X with +Y up.
const RIGHT := -1.0
const MUFFLER_LEN := 0.62
## Camera distance below the parts it looks up at, and how far it can tilt off straight up.
const CAM_DISTANCE := 2.35
const CAM_DISTANCE_MIN := 0.6
const CAM_DISTANCE_MAX := 3.0
const ZOOM_STEP := 0.15
const TILT_MAX := 0.7
## Height the camera looks up at: about where the pipes and the axle hang.
const FOCUS_Y := 0.85
## Starting tilt across the car, so the parts show some depth.
const TILT_SIDE := 0.3
## A six starts further over, from its left, where its manifold hangs close beside the block.
const TILT_SIDE_SIX := -0.5
## A part lowers this far off its mounts, then slides out from under the car.
const LOWER := 0.17
const SLIDE_OUT := 1.9
## How far outside the manifolds and the pipes a click still picks them.
const MANIFOLD_MARGIN := 0.04
const PIPE_MARGIN := 0.008

const T_UNBOLT := 0.35
const T_LOWER := 0.5
const T_SLIDE := 0.7
const T_PAUSE := 0.15

## What is changed here: the parts under the car, and the engine's that are reached from it.
const SLOTS: Array[String] = GameState.UNDER_CAR_SLOTS + GameState.HOOD_SLOTS_FROM_BELOW
const SLOT_NAMES := {
	"manifold": "Exhaust manifolds",
	"exhaust": "Exhaust",
	"muffler": "Muffler",
	"muffler_left": "Left muffler",
	"differential": "Rear end",
	"springs": "Springs",
	"shocks": "Shocks",
	"covers": "Valve covers",
}
const SLOT_PLURALS := {
	"manifold": "exhaust manifolds",
	"exhaust": "exhausts",
	"muffler": "mufflers",
	"muffler_left": "mufflers",
	"differential": "rear ends",
	"springs": "springs",
	"shocks": "shocks",
	"covers": "valve covers",
}
const SLOT_KEYS := {
	"manifold": "1",
	"exhaust": "2",
	"muffler": "3",
	"muffler_left": "4",
	"differential": "5",
	"springs": "6",
	"shocks": "7",
	"covers": "8",
}
const _SLOT_KEYCODES := {
	KEY_1: "manifold",
	KEY_2: "exhaust",
	KEY_3: "muffler",
	KEY_4: "muffler_left",
	KEY_5: "differential",
	KEY_6: "springs",
	KEY_7: "shocks",
	KEY_8: "covers",
}

const _IRON := Color(0.22, 0.2, 0.19)
const _RUST := Color(0.2, 0.13, 0.1)
const _CHROME := Color(0.82, 0.83, 0.85)
const _CERAMIC := Color(0.7, 0.7, 0.68)
const _ALUMINIZED := Color(0.6, 0.6, 0.58)
const _STEEL := Color(0.55, 0.56, 0.58)
const _UNDERBODY := Color(0.09, 0.085, 0.08)
const _SOOT := Color(0.05, 0.045, 0.04)
const _CREAM := Color(0.95, 0.9, 0.78, 1)
const _HOVER := Color(0.95, 0.62, 0.22)
const _SPRING_COLORS := {
	"stock": Color(0.14, 0.14, 0.14),
	"heavy": Color(0.62, 0.1, 0.08),
	"lowering": Color(0.1, 0.25, 0.6),
	"racing": Color(0.85, 0.72, 0.1),
	"gasser": Color(0.92, 0.92, 0.9),
}
const _SHOCK_COLORS := {
	"stock": Color(0.3, 0.3, 0.3),
	"gas": Color(0.8, 0.62, 0.08),
	"racing": Color(0.7, 0.1, 0.1),
	"drag": Color(0.1, 0.35, 0.75),
}
## Leaves in a rear leaf spring, by the spring's style.
const _SPRING_LEAVES := {"stock": 2, "heavy": 3, "lowering": 3, "racing": 4, "gasser": 3}
const _COIL_RADIUS := 0.055
const _COIL_TURNS := 5
const _SHOCK_Z := 0.6
const _RATE := 22050

@onready var _camera: Camera3D = $Camera3D
@onready var _ui: Control = $UI/Root

var _wheelbase := 2.6
var _front_x := -1.3
var _rear_x := 1.3
## Rear face of the engine block, where the bellhousing starts.
var _engine_rear := -0.35
var _muffler_x := 0.5
## A car with its engine in the back, on a transaxle: `_engine_rear` is where they meet, the
## engine behind it.
var _rear: bool = false
## The car's own model, when its file has an `underside`.
var _own: _OwnUnderside
var _focus := Vector3.ZERO
var _distance := CAM_DISTANCE
## Tilt across the car and along it, in radians off straight up.
var _tilt_side := TILT_SIDE
var _tilt_length := 0.0
var _looking: bool = false
var _busy: bool = false
var _hover: String = ""
## Part rigs by slot. Built in world space under a node that only moves to animate.
var _rigs := {}
var _zones: Array[StaticBody3D] = []
var _nav := _MenuNav.new()

var _part_labels := {}
var _stats_label: Label
var _hint: Label
var _tooltip: Label
var _slot_btns := {}
var _done_btn: Button
var _picker: Control
var _picker_slot: String = ""
var _picker_title: Label
var _picker_rows: VBoxContainer
var _picker_note: Label

var _sfx_ratchet: AudioStreamPlayer
var _sfx_snug: AudioStreamPlayer
var _sfx_clunk: AudioStreamPlayer


func _ready() -> void:
	GameState.current_scene_path = GameState.scene_garage()
	GameState.update_music()
	if not GameState.has_active_car():
		get_tree().change_scene_to_file.call_deferred(GameState.scene_garage())
		return
	_lay_out()
	_build_world()
	_build_chassis()
	_build_engine()
	_build_driveline()
	for slot in SLOTS:
		_rebuild_rig(slot)
	_build_zones()
	_build_sounds()
	_build_ui()
	_update_camera()
	_refresh_ui()


func _process(_delta: float) -> void:
	if _picker == null:
		return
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
			_looking = mb.pressed
			get_viewport().set_input_as_handled()
			return
		if _picker.visible:
			return
		if mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			var dir := -1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0
			_distance = clampf(_distance + dir * ZOOM_STEP, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
			_update_camera()
			get_viewport().set_input_as_handled()
			return
		if mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed:
			var slot := _slot_at(mb.position)
			if not slot.is_empty():
				get_viewport().set_input_as_handled()
				_open_picker(slot)
		return
	if event is InputEventMagnifyGesture:
		var mg := event as InputEventMagnifyGesture
		if mg.factor > 0.0001:
			_distance = clampf(_distance / mg.factor, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
			_update_camera()
		get_viewport().set_input_as_handled()
		return
	if event is InputEventMouseMotion and _looking:
		var mm := event as InputEventMouseMotion
		_tilt_length = clampf(_tilt_length - mm.relative.x * 0.005, -TILT_MAX, TILT_MAX)
		_tilt_side = clampf(_tilt_side + mm.relative.y * 0.005, -TILT_MAX, TILT_MAX)
		_update_camera()
		get_viewport().set_input_as_handled()


func _handle_key(key: InputEventKey) -> void:
	if not key.pressed:
		return
	if _picker.visible:
		if key.echo:
			return
		if _nav.handle_event(self, key):
			get_viewport().set_input_as_handled()
		elif key.keycode == KEY_ESCAPE:
			_close_picker()
			get_viewport().set_input_as_handled()
		return
	if key.echo:
		return
	if key.keycode == KEY_ESCAPE:
		# Mark the key first. Leaving drops this scene, and the viewport is gone after that.
		get_viewport().set_input_as_handled()
		_on_done_pressed()
		return
	elif _SLOT_KEYCODES.has(key.keycode):
		_open_picker(str(_SLOT_KEYCODES[key.keycode]))
	else:
		return
	get_viewport().set_input_as_handled()


# --- Camera ----------------------------------------------------------------------


func _update_camera() -> void:
	var dir := Basis(Vector3.RIGHT, _tilt_side) * Basis(Vector3.BACK, _tilt_length) * Vector3.DOWN
	_camera.global_position = _focus + dir * _distance
	# Looking straight up with the front of the car off to the right of the screen.
	_camera.look_at(_focus, Vector3.FORWARD)


# --- Picking parts -------------------------------------------------------------


func _slot_at(screen_pos: Vector2) -> String:
	if _busy:
		return ""
	var from := _camera.project_ray_origin(screen_pos)
	var to := from + _camera.project_ray_normal(screen_pos) * 10.0
	var query := PhysicsRayQueryParameters3D.create(from, to)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return ""
	var node := hit.get("collider") as Node
	if node == null or not node.has_meta(&"under_car_slot"):
		return ""
	var slot := str(node.get_meta(&"under_car_slot"))
	if _is_six() and not GameState.has_dual_exhaust():
		# A six's single muffler hangs on the left, where the dual's left one would.
		if slot == GameState.SLOT_MUFFLER_LEFT:
			slot = GameState.SLOT_MUFFLER
		elif slot == GameState.SLOT_MUFFLER:
			return ""
	return slot if _slots_here().has(slot) else ""


func _update_hover() -> void:
	var slot := ""
	var vp := get_viewport()
	if not _picker.visible and not _looking and vp.gui_get_hovered_control() == null:
		slot = _slot_at(GameState.pointer_position(vp))
	if slot != _hover:
		_light_rig(_hover, false)
		_hover = slot
		_light_rig(_hover, true)
	if _hover.is_empty():
		_tooltip.visible = false
		return
	_tooltip.text = _slot_hint(_hover)
	_tooltip.visible = true
	_tooltip.reset_size()
	_tooltip.position = GameState.pointer_position(vp) + Vector2(18.0, 14.0)


func _light_rig(slot: String, lit: bool) -> void:
	if slot.is_empty() or not _rigs.has(slot):
		return
	for node in (_rigs[slot] as Node3D).find_children("*", "MeshInstance3D", true, false):
		var mat := (node as MeshInstance3D).material_override as StandardMaterial3D
		if mat == null:
			continue
		mat.emission_enabled = lit
		mat.emission = _HOVER
		mat.emission_energy_multiplier = 0.12


func _slot_hint(slot: String) -> String:
	var part := GameState.slot_part(slot)
	if part.is_empty():
		return "%s — none, click to fit one" % _slot_name(slot)
	return "%s — %s" % [_slot_name(slot), str(part.get("name", "Part"))]


## Which side a muffler slot hangs on: a dual exhaust's two either side, and a single
## exhaust's on the right, but on the six's left, under its manifold.
func _muffler_side(slot: String) -> float:
	if slot == GameState.SLOT_MUFFLER_LEFT:
		return -RIGHT
	return -RIGHT if _is_six() and not GameState.has_dual_exhaust() else RIGHT


## The muffler of a dual exhaust is the right-hand one.
func _slot_name(slot: String) -> String:
	if slot == GameState.SLOT_MANIFOLD and GameState.exhaust_in_one():
		return "Exhaust"
	if slot == GameState.SLOT_MUFFLER and GameState.has_dual_exhaust():
		return "Right muffler"
	return str(SLOT_NAMES[slot])


func _open_picker(slot: String) -> void:
	if _busy or slot.is_empty() or not _slots_here().has(slot):
		return
	_picker_slot = slot
	_picker_title.text = "Spare %s" % SLOT_PLURALS[slot]
	for child in _picker_rows.get_children():
		_picker_rows.remove_child(child)
		child.free()
	var fitted := GameState.slot_part(slot)
	var spares := GameState.spare_slot_parts(slot)
	for part in spares:
		_picker_rows.add_child(_picker_row(str(part.get("name", "Part")), GameState.part_detail(part), "Fit", str(part.get("id", ""))))
	if GameState.REMOVABLE_SLOTS.has(slot) and not GameState.HOOD_SLOTS.has(slot) and not fitted.is_empty():
		if slot == GameState.SLOT_EXHAUST:
			_picker_rows.add_child(_picker_row("Take the exhaust off", "Open headers: loud, and the mufflers come off too", "Remove", ""))
		else:
			_picker_rows.add_child(_picker_row("Take the muffler off", "Open pipe: loud, and no faster", "Remove", ""))
	var lines: Array[String] = ["Nothing on the car now." if fitted.is_empty() else "On the car: %s" % str(fitted.get("name", "Part"))]
	if spares.is_empty():
		lines.append("No spare %s. The newspaper sells them." % SLOT_PLURALS[slot])
	if GameState.spot_kind(slot) == GameState.SLOT_MUFFLER:
		if GameState.slot_part(GameState.SLOT_EXHAUST).is_empty():
			lines.append("Put an exhaust on first: a muffler needs a pipe to hang on.")
		elif GameState.has_dual_exhaust():
			lines.append("Each muffler on a dual exhaust gives half its gain.")
	_picker_note.text = "\n".join(lines)
	_picker.visible = true
	_tooltip.visible = false
	_sync_nav()


func _picker_row(title: String, detail: String, action: String, part_id: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override(&"separation", 12)
	var label := Label.new()
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.text = "%s\n%s" % [title, detail]
	label.add_theme_color_override(&"font_color", _CREAM)
	row.add_child(label)
	var btn := Button.new()
	btn.text = action
	btn.custom_minimum_size = Vector2(84, 0)
	btn.pressed.connect(_swap.bind(_picker_slot, part_id))
	row.add_child(btn)
	return row


func _close_picker() -> void:
	_picker.visible = false
	_sync_nav()


func _sync_nav() -> void:
	if _picker.visible:
		_nav.setup(_nav.collect_buttons(_picker))
	else:
		_nav.clear()


## Takes the part in `slot` down and puts `part_id` up in its place. An empty id takes
## the part off and leaves the slot empty. The mufflers hang on the exhaust, so they come
## down with it, and any that stay on go back up with the new one.
func _swap(slot: String, part_id: String) -> void:
	if _busy:
		return
	var err := GameState.remove_slot_part(slot) if part_id.is_empty() else GameState.fit_slot_part(part_id, slot)
	if not err.is_empty():
		_picker_note.text = err
		return
	_close_picker()
	_busy = true
	_light_rig(_hover, false)
	_hover = ""
	_refresh_ui()
	var affected: Array[String] = [slot]
	if slot == GameState.SLOT_EXHAUST:
		affected.append_array([GameState.SLOT_MUFFLER, GameState.SLOT_MUFFLER_LEFT])
	var old: Array[Node3D] = []
	for each in affected:
		if _rigs.has(each):
			old.append(_rigs[each])
			_rigs.erase(each)
	if not old.is_empty():
		_hint.text = "Unbolting the %s…" % _slot_name(slot).to_lower()
		_play(_sfx_ratchet)
		await _pause(T_UNBOLT)
		_play(_sfx_ratchet)
		await _pause(T_UNBOLT)
		await _move_rigs(old, Vector3(0.0, -LOWER, 0.0), T_LOWER)
		_play(_sfx_clunk)
		await _move_rigs(old, Vector3(0.0, -LOWER, SLIDE_OUT), T_SLIDE)
		if not is_instance_valid(self):
			return
		for rig in old:
			rig.queue_free()
	var fresh: Array[Node3D] = []
	for each in affected:
		var rig := _rebuild_rig(each)
		if rig != null:
			rig.position = Vector3(0.0, -LOWER, -SLIDE_OUT)
			fresh.append(rig)
	if not fresh.is_empty():
		_hint.text = "Putting the %s up…" % str(GameState.slot_part(slot).get("name", "part")).to_lower()
		await _pause(T_PAUSE)
		await _move_rigs(fresh, Vector3(0.0, -LOWER, 0.0), T_SLIDE)
		await _move_rigs(fresh, Vector3.ZERO, T_LOWER)
		_play(_sfx_clunk)
		await _pause(T_PAUSE)
		_play(_sfx_ratchet)
		await _pause(T_UNBOLT)
		_play(_sfx_snug)
		await _pause(T_UNBOLT)
	if not is_instance_valid(self):
		return
	_busy = false
	_build_zones()
	_refresh_ui()


## Moves the rigs together, each to `to` off its place on the car.
func _move_rigs(rigs: Array[Node3D], to: Vector3, duration: float) -> void:
	if not is_instance_valid(self):
		return
	var tw := create_tween()
	tw.set_parallel(true)
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	for rig in rigs:
		if is_instance_valid(rig):
			tw.tween_property(rig, "position", to, duration)
	await tw.finished


func _pause(seconds: float) -> void:
	if not is_instance_valid(self):
		return
	await get_tree().create_timer(seconds).timeout


func _on_done_pressed() -> void:
	if _busy:
		return
	_nav.clear()
	get_tree().change_scene_to_file(GameState.scene_garage())


# --- UI ----------------------------------------------------------------------


func _refresh_ui() -> void:
	var active := _slots_here()
	for slot in SLOTS:
		var part := GameState.slot_part(slot)
		var label: Label = _part_labels[slot]
		label.visible = active.has(slot)
		label.text = "%s: %s" % [_slot_name(slot), "none" if part.is_empty() else str(part.get("name", "Part"))]
		var btn: Button = _slot_btns[slot]
		btn.visible = active.has(slot)
		btn.disabled = _busy
		btn.text = "%s (%s)" % [_slot_name(slot).replace("Exhaust manifolds", "Manifolds"), SLOT_KEYS[slot]]
	_stats_label.text = "%.0f hp · %s" % [GameState.engine_power_hp, GameState.speed_text(GameState.get_effective_vmax_kmh())]
	_done_btn.disabled = _busy
	if _busy:
		return
	var tip := "Click a part to change it. The wheel zooms; right-drag tilts the view."
	if GameState.has_engine() and GameState.slot_part(GameState.SLOT_MANIFOLD).is_empty():
		_hint.text = ("The engine has no exhaust and won't run without it. " if GameState.exhaust_in_one() else "The engine has no exhaust manifolds and won't run without them. ") + tip
		return
	if GameState.exhaust_in_one():
		_hint.text = tip
		return
	if GameState.slot_part(GameState.SLOT_EXHAUST).is_empty():
		_hint.text = "The headers are open with no exhaust on. " + tip
		return
	for slot in GameState.muffler_slots():
		if GameState.slot_part(slot).is_empty():
			_hint.text = "A pipe ends open where its muffler would bolt on. " + tip
			return
	_hint.text = tip


func _build_ui() -> void:
	var header := PanelContainer.new()
	header.add_theme_stylebox_override(&"panel", _panel_style())
	header.position = Vector2(16, 16)
	header.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(header)
	var info := VBoxContainer.new()
	info.add_theme_constant_override(&"separation", 4)
	header.add_child(info)
	info.add_child(_ui_label("Under the car — %s" % GameState.car_name, 22))
	for slot in SLOTS:
		var line := _ui_label("", 16)
		_part_labels[slot] = line
		info.add_child(line)
	_stats_label = _ui_label("", 16)
	info.add_child(_stats_label)

	var bottom := PanelContainer.new()
	bottom.add_theme_stylebox_override(&"panel", _panel_style())
	bottom.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.offset_left = 16.0
	bottom.offset_right = -16.0
	bottom.offset_top = -100.0
	bottom.offset_bottom = -16.0
	_ui.add_child(bottom)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override(&"separation", 6)
	bottom.add_child(rows)
	_hint = _ui_label("", 18)
	_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	rows.add_child(_hint)
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override(&"separation", 12)
	rows.add_child(bar)
	for slot in SLOTS:
		var btn := Button.new()
		btn.focus_mode = Control.FOCUS_NONE
		btn.pressed.connect(_open_picker.bind(slot))
		bar.add_child(btn)
		_slot_btns[slot] = btn
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(gap)
	_done_btn = Button.new()
	_done_btn.text = "Done"
	_done_btn.focus_mode = Control.FOCUS_NONE
	_done_btn.custom_minimum_size = Vector2(96, 0)
	_done_btn.pressed.connect(_on_done_pressed)
	bar.add_child(_done_btn)

	_tooltip = _ui_label("", 18)
	_tooltip.visible = false
	_tooltip.add_theme_color_override(&"font_shadow_color", Color(0, 0, 0, 0.9))
	_tooltip.add_theme_constant_override(&"shadow_offset_x", 2)
	_tooltip.add_theme_constant_override(&"shadow_offset_y", 2)
	_ui.add_child(_tooltip)

	_build_picker()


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
	panel.offset_left = -270.0
	panel.offset_right = 270.0
	panel.offset_top = -200.0
	panel.offset_bottom = 200.0
	_picker.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 10)
	panel.add_child(box)
	_picker_title = _ui_label("", 22)
	_picker_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_picker_title)
	_picker_note = _ui_label("", 16)
	_picker_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_picker_note)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(scroll)
	_picker_rows = VBoxContainer.new()
	_picker_rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_picker_rows.add_theme_constant_override(&"separation", 10)
	scroll.add_child(_picker_rows)
	var close := Button.new()
	close.text = "Forget it"
	close.pressed.connect(_close_picker)
	box.add_child(close)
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


# --- The car -------------------------------------------------------------------


## Axles from the car's wheelbase. The engine sits just behind the front axle.
func _lay_out() -> void:
	var chassis: Variant = GameState.car_spec.get("chassis", {})
	if typeof(chassis) == TYPE_DICTIONARY:
		_wheelbase = clampf(float((chassis as Dictionary).get("wheelbase", _wheelbase)), 2.2, 3.4)
	_front_x = -_wheelbase * 0.5
	_rear_x = _wheelbase * 0.5
	_engine_rear = _front_x + 0.95
	_muffler_x = _rear_x - 0.35 - MUFFLER_LEN * 0.5
	_rear = _Transaxle.in_car()
	if _rear:
		_engine_rear = _rear_x + _Transaxle.AXLE.x
		# Between the front of the frame's tube and the tailpipes.
		_focus = Vector3(_rear_x + 0.08, FOCUS_Y, 0.0)
		return
	if not (GameState.car_spec.get("underside", {}) as Dictionary).is_empty():
		_own = _OwnUnderside.new()
		_own.name = "OwnUnderside"
		add_child(_own)
		if _own.build(Vector3(_rear_x, AXLE_Y + OWN_LIFT, 0.0)):
			_engine_rear = _own_flange().origin.x
		else:
			_own.queue_free()
			_own = null
	if _is_six():
		_tilt_side = TILT_SIDE_SIX
	# Halfway between the front of the manifolds and the back of the rear end cover.
	_focus = Vector3((_engine_rear - 0.6 + _rear_x + 0.25) * 0.5 - 0.1, FOCUS_Y, 0.0)


func _build_world() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.05, 0.045, 0.04)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.5, 0.45)
	env.ambient_light_energy = 0.45
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)
	# Trouble lights down on the floor under each part, and the shop lights beyond.
	var spots: Array[float] = [_engine_rear - 0.3, _muffler_x, _rear_x]
	if _rear:
		spots = [_front_x + 0.3, _rear_x - 0.35, _rear_x + 0.6]
	for spot in spots:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(spot, 0.3, 0.45 if _is_six() else -0.45)
		lamp.light_color = Color(1.0, 0.86, 0.66)
		lamp.light_energy = 0.9
		lamp.omni_range = 1.7
		lamp.shadow_enabled = true
		add_child(lamp)
	if _own != null:
		# Its frame stands well down off the floor, and shades the far side of it.
		for spot: float in [_engine_rear - 0.1, _rear_x - 0.3]:
			var lamp := OmniLight3D.new()
			lamp.position = Vector3(spot, 0.15, 0.5)
			lamp.light_color = Color(1.0, 0.9, 0.75)
			lamp.light_energy = 0.9
			lamp.omni_range = 2.2
			add_child(lamp)
	for side: float in [-1.0, 1.0]:
		var fill := OmniLight3D.new()
		fill.position = Vector3(0.0, 0.5, 2.4 * side)
		fill.light_color = Color(0.7, 0.78, 0.95)
		fill.light_energy = 0.8
		fill.omni_range = 4.0
		add_child(fill)


## Floor, floor pan, frame, body sides in the car's paint, wheels, and jack stands.
func _build_chassis() -> void:
	var concrete := _mat(Color(0.32, 0.31, 0.3), 0.0, 0.9)
	var under := _mat(_UNDERBODY, 0.2, 0.8)
	var frame := _mat(Color(0.12, 0.12, 0.12), 0.4, 0.6)
	var paint := _mat(GameState.car_color, 0.3, 0.4)
	var chrome := _mat(_CHROME, 0.9, 0.15)
	var rubber := _mat(Color(0.05, 0.05, 0.05), 0.0, 0.9)
	var rim := _mat(Color(0.45, 0.45, 0.47), 0.7, 0.35)
	var stand := _mat(Color(0.36, 0.1, 0.07), 0.3, 0.5)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12.0, 8.0)
	floor.mesh = plane
	floor.material_override = concrete
	add_child(floor)
	if _rear and bool(GameState.car_spec.get("under_body", false)):
		_build_own_chassis(frame, stand)
		return
	if _own != null:
		for side: float in [-1.0, 1.0]:
			for top in _own.route("stands", side):
				_jack_stand(top, stand)
		return
	if _rear:
		_build_rear_chassis(under, frame, paint, chrome, rubber, rim, stand)
		return
	var front := _front_x - 0.85
	var back := _rear_x + 1.05
	var length := back - front
	var mid := (front + back) * 0.5
	var bay_front := _front_x - BAY_AHEAD
	var bay_back := _engine_rear + BAY_BEHIND
	var bay := bay_back - bay_front
	var bay_mid := (bay_front + bay_back) * 0.5
	_box(self, Vector3(bay_front - front, 0.03, BODY_HALF * 2.0), Vector3((front + bay_front) * 0.5, PAN_Y, 0.0), under)
	_box(self, Vector3(back - bay_back, 0.03, BODY_HALF * 2.0), Vector3((bay_back + back) * 0.5, PAN_Y, 0.0), under)
	_box(self, Vector3(bay, 0.03, BAY_HALF * 2.0), Vector3(bay_mid, BAY_Y, 0.0), under)
	for end: float in [bay_front, bay_back]:
		_box(self, Vector3(0.02, BAY_Y - PAN_Y, BAY_HALF * 2.0), Vector3(end, (BAY_Y + PAN_Y) * 0.5, 0.0), under)
	for side: float in [-1.0, 1.0]:
		_box(self, Vector3(bay, 0.03, BODY_HALF - BAY_HALF), Vector3(bay_mid, PAN_Y, (BODY_HALF + BAY_HALF) * 0.5 * side), under)
		_box(self, Vector3(bay, BAY_Y - PAN_Y, 0.02), Vector3(bay_mid, (BAY_Y + PAN_Y) * 0.5, BAY_HALF * side), under)
	# Transmission tunnel down the middle of the pan.
	_box(self, Vector3(_rear_x - _engine_rear, 0.06, 0.3), Vector3((_engine_rear + _rear_x) * 0.5, PAN_Y - 0.04, 0.0), under)
	for side: float in [-1.0, 1.0]:
		_box(self, Vector3(length - 0.5, 0.1, 0.08), Vector3(mid, FRAME_Y, FRAME_HALF * side), frame)
		# Rocker: undercoated inside, the paint only on its outer skin.
		_box(self, Vector3(length, 0.2, 0.04), Vector3(mid, PAN_Y - 0.06, BODY_HALF * side), under)
		_box(self, Vector3(length, 0.24, 0.01), Vector3(mid, PAN_Y - 0.06, (BODY_HALF + 0.025) * side), paint)
		for axle_x: float in [_front_x, _rear_x]:
			_cylinder_z(self, WHEEL_R, 0.2, Vector3(axle_x, AXLE_Y, TRACK_HALF * side), rubber)
			_cylinder_z(self, WHEEL_R * 0.62, 0.205, Vector3(axle_x, AXLE_Y, TRACK_HALF * side), rim)
		# Jack stands under the frame, behind each axle.
		for stand_x: float in [_front_x + 0.35, _rear_x + 0.5]:
			_jack_stand(Vector3(stand_x, FRAME_Y - 0.05, FRAME_HALF * side), stand)
	# Bumpers at both ends, unless one is stripped.
	if not GameState.bumper_stripped("front"):
		_box(self, Vector3(0.1, 0.1, BODY_HALF * 2.0), Vector3(front, PAN_Y - 0.08, 0.0), chrome)
	if not GameState.bumper_stripped("rear"):
		_box(self, Vector3(0.1, 0.1, BODY_HALF * 2.0), Vector3(back, PAN_Y - 0.08, 0.0), chrome)
	# Front crossmember under the engine and the rear one ahead of the tank.
	_box(self, Vector3(0.12, 0.08, FRAME_HALF * 2.0), Vector3(_front_x + 0.1, FRAME_Y - 0.02, 0.0), frame)
	_box(self, Vector3(0.1, 0.08, FRAME_HALF * 2.0), Vector3(_rear_x + 0.45, FRAME_Y, 0.0), frame)
	# Gas tank behind the axle.
	_box(self, Vector3(0.42, 0.18, 0.9), Vector3(_rear_x + 0.72, PAN_Y - 0.12, 0.0), _mat(Color(0.18, 0.18, 0.17), 0.5, 0.5))
	# Front suspension: lower control arms out to the spindles.
	for side: float in [-1.0, 1.0]:
		_tube(self, Vector3(_front_x + 0.15, FRAME_Y - 0.06, FRAME_HALF * 0.7 * side), Vector3(_front_x, AXLE_Y - 0.08, (TRACK_HALF - 0.12) * side), 0.025, frame)
		_tube(self, Vector3(_front_x - 0.15, FRAME_Y - 0.06, FRAME_HALF * 0.7 * side), Vector3(_front_x, AXLE_Y - 0.08, (TRACK_HALF - 0.12) * side), 0.025, frame)


## A jack stand with its top at `top`.
func _jack_stand(top: Vector3, mat: Material) -> void:
	var post := MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.top_radius = 0.025
	cone.bottom_radius = 0.09
	cone.height = top.y
	cone.radial_segments = 4
	post.mesh = cone
	post.material_override = mat
	post.position = Vector3(top.x, top.y * 0.5, top.z)
	add_child(post)


## A Beetle from below: the floor pan with its tunnel between the front axle's two tubes and
## the back torsion bars' tube, the frame's horns round the transaxle, the engine's bay open
## to the lid, and a fender over each wheel.
func _build_rear_chassis(under: Material, frame: Material, paint: Material, chrome: Material, rubber: Material, rim: Material, stand: Material) -> void:
	var tube := _on_transaxle(_Transaxle.TUBE)
	var beam_x := _front_x - 0.13
	var pan_y := AXLE_Y - 0.055
	var pan_from := _front_x + 0.32
	var pan_to := tube.x - 0.02
	var mid := (pan_from + pan_to) * 0.5
	var length := pan_to - pan_from
	_box(self, Vector3(length, 0.02, 1.16), Vector3(mid, pan_y, 0.0), under)
	# The tunnel's cover plate, and the ribs pressed in the pan.
	_box(self, Vector3(length + 0.1, 0.03, 0.17), Vector3(mid, pan_y - 0.008, 0.0), frame)
	_box(self, Vector3(length + 0.1, 0.18, 0.15), Vector3(mid, pan_y + 0.1, 0.0), under)
	for side: float in [-1.0, 1.0]:
		for at: float in [0.22, 0.34, 0.46]:
			_box(self, Vector3(length * 0.36, 0.012, 0.035), Vector3(mid - length * 0.24, pan_y - 0.012, at * side), under)
			_box(self, Vector3(length * 0.36, 0.012, 0.035), Vector3(mid + length * 0.24, pan_y - 0.012, at * side), under)
		# Running board, and the sill over it.
		_box(self, Vector3(length - 0.1, 0.025, 0.2), Vector3(mid, pan_y + 0.04, 0.69 * side), rubber)
		_box(self, Vector3(length + 0.2, 0.14, 0.02), Vector3(mid, pan_y + 0.12, 0.6 * side), paint)
		for axle_x: float in [_front_x, _rear_x]:
			_cylinder_z(self, WHEEL_R, 0.15, Vector3(axle_x, AXLE_Y, TRACK_HALF * side), rubber)
			_cylinder_z(self, WHEEL_R * 0.66, 0.155, Vector3(axle_x, AXLE_Y, TRACK_HALF * side), rim)
			_cylinder_z(self, 0.13, 0.05, Vector3(axle_x, AXLE_Y, 0.625 * side), frame)
			_build_fender(axle_x, side, paint)
		_jack_stand(Vector3(tube.x, tube.y - 0.036, 0.43 * side), stand)
		_jack_stand(Vector3(beam_x, AXLE_Y - 0.11, 0.3 * side), stand)
		# The horns, arching over the axle to the ends of the strap under the housing.
		var across := Vector3(1.0, 1.0, side)
		var horn: Array[Vector3] = [_on_transaxle(Vector3(_Transaxle.TUBE.x, -0.05, 0.13 * side))]
		for p in _Transaxle.HORN:
			horn.append(_on_transaxle(p * across))
		_pipe(self, horn, _Transaxle.HORN_R, frame)
		_box(self, _Transaxle.HORN_PLATE, _on_transaxle(_Transaxle.HORN_PLATE_AT * across), frame)
		_tube(self, _on_transaxle(Vector3(0.52, -0.074, 0.15 * side)), _on_transaxle(Vector3(0.545, -0.074, 0.15 * side)), 0.018, frame)
		# The bay's side, and the front trunk's.
		_box(self, Vector3(1.25, 0.5, 0.02), Vector3(_rear_x + 0.2, AXLE_Y + 0.43, 0.56 * side), under)
		_box(self, Vector3(0.95, 0.3, 0.02), Vector3(_front_x - 0.12, AXLE_Y + 0.33, 0.5 * side), under)
		# Steering: a tie rod out to each front wheel.
		_tube(self, Vector3(beam_x + 0.17, AXLE_Y + 0.02, 0.06 * side), Vector3(_front_x + 0.1, AXLE_Y - 0.03, 0.57 * side), 0.011, frame)
	_cylinder_z(self, 0.036, 1.06, tube, frame)
	_box(self, Vector3(0.012, 0.1, 0.36), _on_transaxle(Vector3(0.52, -0.074, 0.0)), frame)
	# The front axle: two tubes held together, and the frame's head out to them.
	for y: float in [-0.075, 0.075]:
		_cylinder_z(self, 0.032, 0.92, Vector3(beam_x, AXLE_Y + y, 0.0), frame)
	for z: float in [-0.44, -0.2, 0.2, 0.44]:
		_box(self, Vector3(0.05, 0.24, 0.02), Vector3(beam_x, AXLE_Y, z), frame)
	_box(self, Vector3(pan_from - beam_x + 0.04, 0.12, 0.26), Vector3((beam_x + pan_from) * 0.5, AXLE_Y + 0.01, 0.0), frame)
	# The front trunk's floor with the spare's well, and the nose.
	_box(self, Vector3(1.05, 0.02, 1.0), Vector3(_front_x - 0.1, AXLE_Y + 0.2, 0.0), under)
	_box(self, Vector3(0.36, 0.2, 0.62), Vector3(_front_x - 0.42, AXLE_Y + 0.12, 0.0), under)
	_box(self, Vector3(0.02, 0.3, 1.06), Vector3(_front_x - 0.63, AXLE_Y + 0.16, 0.0), paint)
	# Over the transaxle the shelf behind the back seat, then the bay up to the lid.
	_box(self, Vector3(0.62, 0.02, 1.12), Vector3(_rear_x - 0.1, AXLE_Y + 0.42, 0.0), under)
	_box(self, Vector3(0.7, 0.02, 1.12), Vector3(_rear_x + 0.55, AXLE_Y + 0.69, 0.0), under)
	_box(self, Vector3(0.02, 0.3, 1.12), Vector3(_rear_x + 0.21, AXLE_Y + 0.56, 0.0), under)
	# The apron under the lid; the tailpipes come out below it.
	_box(self, Vector3(0.02, 0.18, 1.2), Vector3(_engine_rear + 0.66, AXLE_Y + 0.02, 0.0), paint)
	if not GameState.bumper_stripped("front"):
		_box(self, Vector3(0.06, 0.09, 1.4), Vector3(_front_x - 0.82, AXLE_Y + 0.02, 0.0), chrome)
	if not GameState.bumper_stripped("rear"):
		_box(self, Vector3(0.06, 0.09, 1.4), Vector3(_engine_rear + 0.82, AXLE_Y + 0.02, 0.0), chrome)


## A car whose model is finished underneath: the model itself, on its wheels, less the tin
## that goes with the engine when that is out. The front axle and the brakes are drawn here.
func _build_own_chassis(frame: Material, stand: Material) -> void:
	var car := _CarScene.instantiate() as Node3D
	add_child(car)
	var axle := Vector3.ZERO
	for mount: Dictionary in (GameState.car_spec.get("wheels", {}) as Dictionary).get("mounts", []):
		if str(mount.get("node", "")).begins_with("WheelBack"):
			axle = Vector3(0.0, (mount["position"] as Vector3).y, (mount["position"] as Vector3).z)
	# Its nose is +Z in its own space and -X here.
	var turn := Basis(Vector3.UP, -PI * 0.5)
	car.transform = Transform3D(turn, Vector3(_rear_x, AXLE_Y, 0.0) - turn * axle)
	var tin := car.find_child(str((GameState.car_spec.get("engine_lid", {}) as Dictionary).get("tin", "")), true, false) as Node3D
	if tin != null:
		tin.visible = GameState.has_engine()
	var tube := _on_transaxle(_Transaxle.TUBE)
	var beam_x := _front_x - 0.13
	var out := _Transaxle.shortened()
	for y: float in [-0.075, 0.075]:
		_cylinder_z(self, 0.032, 0.92 - out * 2.0, Vector3(beam_x, AXLE_Y + y, 0.0), frame)
	for z: float in [-0.44 + out, -0.2, 0.2, 0.44 - out]:
		_box(self, Vector3(0.05, 0.24, 0.02), Vector3(beam_x, AXLE_Y, z), frame)
	for side: float in [-1.0, 1.0]:
		for axle_x: float in [_front_x, _rear_x]:
			_cylinder_z(self, 0.13, 0.05, Vector3(axle_x, AXLE_Y, (0.625 - out) * side), frame)
		_tube(self, Vector3(beam_x + 0.17, AXLE_Y + 0.02, 0.06 * side), Vector3(_front_x + 0.1, AXLE_Y - 0.03, (0.57 - out) * side), 0.011, frame)
		_jack_stand(Vector3(tube.x, tube.y - 0.036, (0.43 - out) * side), stand)
		_jack_stand(Vector3(beam_x, AXLE_Y - 0.11, 0.3 * side), stand)


## Half a ball drawn out over a wheel, in the car's paint.
func _build_fender(axle_x: float, side: float, paint: Material) -> void:
	var fender := MeshInstance3D.new()
	var dome := SphereMesh.new()
	dome.radius = 1.0
	dome.height = 1.0
	dome.is_hemisphere = true
	dome.radial_segments = 40
	dome.rings = 12
	fender.mesh = dome
	var skin := paint.duplicate() as StandardMaterial3D
	skin.cull_mode = BaseMaterial3D.CULL_DISABLED
	fender.material_override = skin
	fender.transform = Transform3D(Basis(Vector3(0.48, 0.0, 0.0), Vector3(0.0, 0.42, 0.0), Vector3(0.0, 0.0, 0.27)), Vector3(axle_x, AXLE_Y + 0.02, 0.61 * side))
	add_child(fender)


## The transaxle's place in the car: turned end for end, its nose to the front.
func _transaxle_xform() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI), Vector3(_engine_rear, AXLE_Y - _Transaxle.AXLE.y, 0.0))


## A point of the transaxle (transaxle.gd), placed.
func _on_transaxle(p: Vector3) -> Vector3:
	return _transaxle_xform() * p


## The slots with something to change on this screen: a front engine's valve covers are the
## hood screen's.
func _slots_here() -> Array[String]:
	var family := GameState.engine_family(GameState.get_equipped_engine())
	return GameState.active_slots().filter(func(slot: String) -> bool: return slot != GameState.SLOT_COVERS or GameState.slot_from_below(slot, family))


func _build_engine() -> void:
	if not GameState.has_engine():
		return
	var path := str(GameState.get_equipped_engine().get("model", ""))
	if path.is_empty():
		return
	var packed := load(path) as PackedScene
	if packed == null:
		push_warning("Engine model missing: %s" % path)
		return
	var engine := packed.instantiate() as Node3D
	if engine == null:
		return
	# A flathead's and a small-block's exhaust is the manifold slot's, drawn with it; and
	# with the belt off, what it drives is off too.
	var off: Array[String] = []
	if _is_flathead() or _is_sbc() or _is_six() or _is_flat():
		off.append("exhaust")
	var flat := _EngineAssembly.flat_of(GameState.get_equipped_engine())
	if flat != null:
		# The heater hoses go with the exhaust, the covers are a slot here, and the
		# cylinders are a part.
		for nodes: Array[String] in [flat.nodes_heater, flat.nodes_covers, flat.nodes_barrels, flat.nodes_pistons]:
			off.append_array(nodes)
	if not GameState.front_drive:
		off.append_array(_FRONT_NODES)
	# Covers changed under the hood are drawn as the car has them, on the engine.
	var sb := _small_block()
	var covers := GameState.slot_part(GameState.SLOT_COVERS)
	if sb != null:
		off.append_array(sb.nodes_on_covers())
	var six := _six_layout()
	if six != null:
		off.append_array(six.nodes_covers)
	# A six's intake hangs beside its exhaust, in sight: the car's own, if it is not the stock one.
	var intake := str(GameState.slot_part(GameState.SLOT_INTAKE).get("model", "")) if six != null else ""
	if not intake.is_empty():
		off.append_array(["intake", "carb", "air_cleaner"])
	for node in engine.find_children("*", "MeshInstance3D", true, false):
		for prefix in off:
			if str(node.name).begins_with(prefix):
				node.get_parent().remove_child(node)
				node.free()
				break
	add_child(engine)
	engine.transform = _engine_xform()
	if not intake.is_empty():
		_flat_nodes(self, intake, ["intake"])
	if sb != null and not sb.nodes_covers.is_empty() and not covers.is_empty():
		var own := sb.cover_model(covers)
		var model := _flat_nodes(self, path if own.is_empty() else own, sb.nodes_on_covers())
		if model != null:
			_EngineAssembly.finish_covers(model, covers)
	if six != null and not six.nodes_covers.is_empty() and not covers.is_empty():
		var own := six.cover_model(covers)
		var model := _flat_nodes(self, path if own.is_empty() else own, six.nodes_covers)
		if model != null:
			_EngineAssembly.finish_covers(model, covers)
	var barrels := GameState.slot_part(GameState.SLOT_BARRELS)
	if flat != null and not barrels.is_empty():
		_flat_nodes(self, str(barrels.get("model", _EngineAssembly.VW_MODEL)), flat.nodes_barrels + flat.nodes_pistons)


## Whether `engine` (the fitted one when empty) is a Ford flathead.
func _is_flathead(engine: Dictionary = {}) -> bool:
	if engine.is_empty():
		if not GameState.has_engine():
			return false
		engine = GameState.get_equipped_engine()
	return GameState.engine_family(engine) == _EngineAssembly.FH_FAMILY


## Whether `engine` (the fitted one when empty) is an inline six drawn from its own model
## (the Stovebolt or the slant six). Its exhaust is all on its left.
func _is_six(engine: Dictionary = {}) -> bool:
	return _six_layout(engine) != null


## The six layout of `engine` (the fitted one when empty), or null.
func _six_layout(engine: Dictionary = {}) -> _EngineAssembly.SixLayout:
	if engine.is_empty():
		if not GameState.has_engine():
			return null
		engine = GameState.get_equipped_engine()
	return _EngineAssembly.six_of(engine)


## Whether the fitted engine is a flat-four (the VW).
func _is_flat() -> bool:
	return GameState.has_engine() and _EngineAssembly.flat_of(GameState.get_equipped_engine()) != null


## The six a manifold part is drawn on: the fitted engine when it is of the part's family,
## else the first engine listed of it; null for the others'.
func _part_six(part: Dictionary) -> _EngineAssembly.SixLayout:
	var family := GameState.engine_family(part)
	var fitted := _six_layout()
	if fitted != null and fitted.family == family:
		return fitted
	for engine: Dictionary in GameState.ENGINES:
		if GameState.engine_family(engine) == family:
			return _EngineAssembly.six_of(engine)
	return null


## Whether `engine` (the fitted one when empty) is a small-block drawn from its own model
## (the Chevy's or the Ford's).
func _is_sbc(engine: Dictionary = {}) -> bool:
	return _small_block(engine) != null


## The small-block layout of `engine` (the fitted one when empty), or null. Its exhaust is
## the manifold slot's, from its model or the headers' own.
func _small_block(engine: Dictionary = {}) -> _EngineAssembly.SmallBlock:
	if engine.is_empty():
		if not GameState.has_engine():
			return null
		engine = GameState.get_equipped_engine()
	return _EngineAssembly.small_block_of(engine)


## The small-block a manifold part is drawn on: the fitted engine when it is of the part's
## family, else the first engine listed of it; null for the others'.
func _part_layout(part: Dictionary) -> _EngineAssembly.SmallBlock:
	var family := GameState.engine_family(part)
	var fitted := _small_block()
	if fitted != null and fitted.family == family:
		return fitted
	for engine: Dictionary in GameState.ENGINES:
		if GameState.engine_family(engine) == family and _EngineAssembly.small_block_of(engine) != null:
			return _EngineAssembly.small_block_of(engine)
	return null


## Engine model units to this scene, as the engine is placed: stood up, its block's back
## face (a flathead's bell housing) at `_engine_rear`.
func _engine_xform(flathead: bool = _is_flathead(), sb: _EngineAssembly.SmallBlock = _small_block(), six: _EngineAssembly.SixLayout = _six_layout()) -> Transform3D:
	if _own != null:
		return _own.engine_xform(ENGINE_SCALE)
	var rear_x := _block_back_x(flathead, sb, six)
	var basis := Basis(Vector3.RIGHT, -PI * 0.5).scaled(Vector3.ONE * ENGINE_SCALE)
	if _rear:
		return _transaxle_xform() * Transform3D(basis, Vector3(-rear_x * ENGINE_SCALE, -ENGINE_CRANK_Y * ENGINE_SCALE, 0.0))
	return Transform3D(basis, Vector3(_engine_rear - rear_x * ENGINE_SCALE, CRANK_Y - ENGINE_CRANK_Y * ENGINE_SCALE, 0.0))


## Where an engine's block ends at the back, in engine units.
func _block_back_x(flathead: bool, sb: _EngineAssembly.SmallBlock, six: _EngineAssembly.SixLayout) -> float:
	var rear_x := ENGINE_REAR_X
	var flat := _EngineAssembly.flat_of(GameState.get_equipped_engine()) if _is_flat() else null
	if flat != null:
		rear_x = flat.point(Vector3(flat.block_back, 0.0, 0.0)).x
	elif flathead:
		rear_x = _EngineAssembly.fh(Vector3(_FH_BELL_BACK, 0.0, 0.0)).x
	elif sb != null:
		rear_x = _EngineAssembly.fh(Vector3(sb.block_back, 0.0, 0.0)).x
	elif six != null:
		rear_x = _EngineAssembly.fh(Vector3(six.block_back, 0.0, 0.0)).x
	return rear_x


## The crank's middle at the back of the block in the car's own bay, +X along the crank to
## the back.
func _own_flange() -> Transform3D:
	var engine := _own.engine_xform(1.0)
	var back := OWN_FLANGE
	if GameState.has_engine():
		back = _block_back_x(_is_flathead(), _small_block(), _six_layout()) * ENGINE_SCALE
	return engine * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(back, 0.0, ENGINE_CRANK_Y * ENGINE_SCALE))


## Where the flathead's exhaust outlet of manifold style `style` is on the scene's `side`, placed.
func _fh_outlet(style: String, side: float) -> Vector3:
	var both: Array = _EngineAssembly.FH_OUTLETS.get(style, _EngineAssembly.FH_OUTLETS["log"])
	var p: Vector3 = both[0] if side == RIGHT else both[1]
	return _engine_xform(true) * _EngineAssembly.fh(p)


## A point of the flathead in inches on the scene's `side` (its right is -Z), placed.
func _fh_point(p: Vector3, side: float) -> Vector3:
	return _engine_xform(true) * _EngineAssembly.fh(Vector3(p.x, -side * p.y, p.z))


## A point of the fitted six in inches from its block's middle, placed.
func _six_point(p: Vector3) -> Vector3:
	var six := _six_layout()
	return _engine_xform(false, null, six) * six.point(p)


## The six's exhaust outlets for its manifold part's style, front to back, placed.
func _six_outlets() -> Array[Vector3]:
	var style := str(GameState.slot_part(GameState.SLOT_MANIFOLD).get("style", "log"))
	var outlets := _six_layout().outlets
	var out: Array[Vector3] = []
	for p: Vector3 in outlets.get(style, outlets["log"]):
		out.append(_six_point(p))
	return out


## A point of the fitted small-block in inches on the right bank (x before the bank's
## offset), moved to the scene's `side`'s bank and placed.
func _sb_point(p: Vector3, side: float) -> Vector3:
	var sb := _small_block()
	return _engine_xform(false, sb) * _EngineAssembly.fh(Vector3(sb.bank_x(-side, p.x), -side * p.y, p.z))


## Where the fitted small-block's exhaust outlet of manifold style `style` is on the scene's
## `side`, placed: each bank's own, as its layout has them.
func _sb_outlet(style: String, side: float) -> Vector3:
	var sb := _small_block()
	var both: Array = sb.outlets.get(style, sb.outlets["log"])
	var p: Vector3 = both[0] if -side > 0.0 else both[1]
	return _engine_xform(false, sb) * _EngineAssembly.fh(p)


## Gearbox (seen from below, it is changed on the lift), driveshaft, and axle housing.
## With a transaxle, the gearbox and the strap it hangs in; the axles are the final drive's.
func _build_driveline() -> void:
	if _rear:
		var keep: Array[String] = ["transaxle_"]
		var box := _Transaxle.build(keep if GameState.has_gearbox() else _Transaxle.STRAP, _Transaxle.COVERS)
		add_child(box)
		box.transform = _transaxle_xform()
		return
	var steel := _mat(_STEEL, 0.7, 0.35)
	var iron := _mat(_IRON, 0.5, 0.6)
	if _own != null:
		# Its back axle and the back length of its shaft are its own, and so is the front one
		# with its own make's gearbox or none. Another gearbox ends somewhere else.
		if not GameState.has_gearbox():
			_own.take(self, "driveshaft")
			return
		var fitted := GameState.get_equipped_gearbox()
		if _GearboxModel.has_model(fitted):
			var box := _GearboxModel.build(fitted, [], false)
			add_child(box)
			box.transform = _own_flange()
			_own.take_driveshaft(self, box.transform * _GearboxModel.measure_of(fitted).joint)
			return
		var line := Node3D.new()
		line.transform = _own_flange()
		add_child(line)
		_tube(self, line.transform * Vector3(_build_gearbox(line, 0.0, 0.0), 0.0, 0.0), _own.point(_own.bearing()), 0.036, _mat(Color(0.1, 0.1, 0.1), 0.3, 0.45))
		return
	var tail := _engine_rear + 0.2
	if GameState.has_gearbox():
		tail = _build_gearbox(self, _engine_rear, CRANK_Y)
	var pinion := Vector3(_rear_x - 0.31, AXLE_Y + 0.02, 0.0)
	_tube(self, Vector3(tail, CRANK_Y, 0.0), pinion, 0.038, steel)
	# Axle tubes out to the brake drums. The center section is the rear end part.
	for side: float in [-1.0, 1.0]:
		_tube(self, Vector3(_rear_x, AXLE_Y, 0.1 * side), Vector3(_rear_x, AXLE_Y, (TRACK_HALF - 0.12) * side), 0.042, iron)
		_cylinder_z(self, 0.15, 0.08, Vector3(_rear_x, AXLE_Y, (TRACK_HALF - 0.12) * side), iron)


## The gearbox under `parent` behind a block that ends at `from` with its crank at `y`, and
## where it ends.
func _build_gearbox(parent: Node3D, from: float, y: float) -> float:
	var box := GameState.get_equipped_gearbox()
	if _GearboxModel.has_model(box):
		# Its mount stands on a crossmember only its own car has.
		var drawn := _GearboxModel.build(box, _GearboxModel.MOUNT)
		parent.add_child(drawn)
		drawn.position = Vector3(from, y, 0.0)
		return from + _GearboxModel.measure_of(box).joint.x
	var case_color := _IRON if bool(box.get("automatic", false)) else Color(0.62, 0.62, 0.6)
	var case_mat := _mat(case_color, 0.55, 0.45)
	_cylinder_x(parent, 0.17, 0.12, 0.24, from, case_mat, y, 0.0, 24)
	_box(parent, Vector3(0.36, 0.19, 0.18), Vector3(from + 0.42, y - 0.01, 0.0), case_mat)
	_cylinder_x(parent, 0.07, 0.05, 0.24, from + 0.6, case_mat, y, 0.0, 20)
	return from + 0.84


## Coil springs from the frame down to the front control arms, and a leaf spring under the
## axle at the back. Stiffer springs have a color of their own and more leaves.
func _build_springs(rig: Node3D, style: String) -> void:
	if _rear:
		_build_torsion(rig, style)
		return
	if _own != null:
		_own.take(rig, "springs", null if style == "stock" else _mat(_SPRING_COLORS.get(style, _SPRING_COLORS["stock"]), 0.3, 0.45))
		return
	var mat := _mat(_SPRING_COLORS.get(style, _SPRING_COLORS["stock"]), 0.5, 0.45)
	var leaves := int(_SPRING_LEAVES.get(style, 2))
	for side: float in [-1.0, 1.0]:
		_build_coil(rig, Vector3(_front_x, FRAME_Y - 0.04, FRAME_HALF * 0.95 * side), AXLE_Y - 0.06, mat)
		for leaf in leaves:
			var length := 1.2 - 0.3 * float(leaf)
			_box(rig, Vector3(length, 0.022, 0.06), Vector3(_rear_x, AXLE_Y - 0.06 - 0.024 * float(leaf), FRAME_HALF * side), mat)


func _build_coil(rig: Node3D, center: Vector3, bottom_y: float, mat: Material) -> void:
	var points: Array[Vector3] = []
	var steps := _COIL_TURNS * 8
	for i in steps + 1:
		var t := float(i) / float(steps)
		var angle := t * TAU * float(_COIL_TURNS)
		points.append(Vector3(center.x + cos(angle) * _COIL_RADIUS, lerpf(center.y, bottom_y, t), center.z + sin(angle) * _COIL_RADIUS))
	_pipe(rig, points, 0.009, mat)


## A shock at each corner: its body, the chrome rod, and on racing shocks a reservoir.
func _build_shocks(rig: Node3D, style: String) -> void:
	if _rear:
		_build_rear_engine_shocks(rig, style)
		return
	var body := _mat(_SHOCK_COLORS.get(style, _SHOCK_COLORS["stock"]), 0.4, 0.45)
	var rod := _mat(_CHROME, 0.9, 0.2)
	if _own != null:
		_own.take(rig, "shocks", null if style == "stock" else body)
		return
	for side: float in [-1.0, 1.0]:
		for axle_x: float in [_front_x, _rear_x]:
			var top := Vector3(axle_x + 0.16, FRAME_Y + 0.02, _SHOCK_Z * 0.86 * side)
			var bottom := Vector3(axle_x + 0.03, AXLE_Y - 0.05, _SHOCK_Z * side)
			var middle := top.lerp(bottom, 0.45)
			_tube(rig, top, middle, 0.012, rod)
			_tube(rig, middle, bottom, 0.03, body)
			if style == "racing":
				_cylinder_x(rig, 0.024, 0.024, 0.1, middle.x + 0.03, body, middle.y, middle.z + 0.05 * side, 14)


## A Beetle rides on torsion bars: what shows is the plate from the back tube out to each
## axle, a second one on a stiffer set, and the two arms from the front tubes to each wheel.
func _build_torsion(rig: Node3D, style: String) -> void:
	var mat := _mat(_SPRING_COLORS.get(style, _SPRING_COLORS["stock"]), 0.5, 0.45)
	var tube := _on_transaxle(_Transaxle.TUBE)
	var axle := _on_transaxle(_Transaxle.AXLE)
	var plates := 1 if int(_SPRING_LEAVES.get(style, 2)) < 3 else 2
	for side: float in [-1.0, 1.0]:
		for i in plates:
			var z := (_Transaxle.PLATE_Z - _Transaxle.shortened() - 0.011 * float(i)) * side
			_box(rig, Vector3(axle.x - tube.x + 0.03, 0.062 - 0.012 * float(i), 0.008), Vector3((axle.x + tube.x) * 0.5 + 0.015, (axle.y + tube.y) * 0.5, z), mat)
		var in_by := _Transaxle.shortened()
		_cylinder_z(rig, 0.056, 0.03, Vector3(tube.x, tube.y, (0.52 - in_by) * side), mat)
		for y: float in [-0.075, 0.075]:
			var from := Vector3(_front_x - 0.13, AXLE_Y + y, (0.49 - in_by) * side)
			_cylinder_z(rig, 0.036, 0.04, from, mat)
			_tube(rig, from, Vector3(_front_x, AXLE_Y + y * 0.86, (0.53 - in_by) * side), 0.018, mat)


## A Beetle's shock absorbers: up from the lugs under the back axle's bearing housings, and
## in front from the lower arms.
func _build_rear_engine_shocks(rig: Node3D, style: String) -> void:
	var body := _mat(_SHOCK_COLORS.get(style, _SHOCK_COLORS["stock"]), 0.4, 0.45)
	var rod := _mat(_CHROME, 0.9, 0.2)
	for side: float in [-1.0, 1.0]:
		var in_by := _Transaxle.shortened()
		var lug := _on_transaxle(Vector3(_Transaxle.SHOCK_LUG.x, _Transaxle.SHOCK_LUG.y, (_Transaxle.SHOCK_LUG.z - in_by) * side))
		for ends: Array in [
				[lug, lug + Vector3(0.05, 0.36, -0.03 * signf(lug.z))],
				[Vector3(_front_x - 0.03, AXLE_Y - 0.06, (0.56 - in_by) * side), Vector3(_front_x - 0.07, AXLE_Y + 0.28, (0.53 - in_by) * side)]]:
			var bottom: Vector3 = ends[0]
			var top: Vector3 = ends[1]
			var middle := top.lerp(bottom, 0.45)
			_tube(rig, top, middle, 0.012, rod)
			_tube(rig, middle, bottom, 0.027, body)
			if style == "racing":
				_cylinder_x(rig, 0.022, 0.022, 0.1, middle.x + 0.03, body, middle.y, middle.z - 0.045 * side, 14)


## Head pipes from the manifold flanges back to where the muffler bolts on. A single
## exhaust crosses the left pipe over to the right one ahead of its muffler; a dual
## exhaust runs a pipe straight back on each side. An open end shows with no muffler.
func _build_exhaust(rig: Node3D, dual: bool) -> void:
	var pipe := _exhaust_pipe_mat()
	var soot := _mat(_SOOT, 0.0, 1.0)
	if _own != null:
		_build_own_exhaust(rig, dual, pipe, soot)
		return
	var end_x := _muffler_x - MUFFLER_LEN * 0.5 - 0.08
	var ends: Array[float] = [RIGHT]
	if dual:
		ends.append(-RIGHT)
	if _is_six():
		_build_six_exhaust(rig, dual, end_x, pipe, soot)
		return
	var flathead := _is_flathead()
	for side in ends:
		var start := _pipe_start(side)
		var end := Vector3(end_x, PIPE_Y, MUFFLER_Z * side)
		if flathead or _is_sbc():
			# Down from the outlet, then back beside the pan.
			var run: Array[Vector3] = [start, Vector3(start.x + 0.08, PIPE_Y, start.z), end]
			if not flathead and _small_block().family == _EngineAssembly.STUDE_FAMILY:
				# Out past the draft tube first.
				run.insert(2, Vector3(start.x + 0.16, PIPE_Y, (absf(start.z) + 0.045) * side))
			_pipe(rig, run, 0.028, pipe)
		else:
			_tube(rig, start, end, 0.028, pipe)
		_cylinder_x(rig, 0.024, 0.024, 0.002, end_x, soot, PIPE_Y, MUFFLER_Z * side, 16)
	if dual:
		return
	if flathead and _pipe_start(-RIGHT).x < _fh_point(Vector3.ZERO, RIGHT).x:
		# Out of the stock manifolds' front ends. The left pipe drops and crosses under the
		# front of the pan, ahead of the sump, into the right one.
		var from := _pipe_start(-RIGHT)
		var into := _pipe_start(RIGHT)
		var low := PIPE_Y - 0.035
		_pipe(rig, [from, Vector3(from.x + 0.06, low, from.z), Vector3(from.x + 0.1, low, into.z * 0.6), Vector3(into.x + 0.2, PIPE_Y, into.z + (MUFFLER_Z * RIGHT - into.z) * 0.1)], 0.026, pipe)
		return
	# Every run heads back from the flanges, never forward: the left pipe steps back,
	# then crosses under the driveshaft and joins the right one ahead of the muffler.
	var left := _pipe_start(-RIGHT)
	var span := end_x - _pipe_start(RIGHT).x
	var join := Vector3(end_x - span * 0.15, PIPE_Y, MUFFLER_Z * RIGHT)
	var cross: Array[Vector3] = [left, Vector3(left.x + span * 0.12, PIPE_Y, left.z), join]
	if flathead:
		# Beside the bell housing cast on the block until it is past it.
		var past := _fh_point(Vector3(_FH_BELL_BACK + 1.5, 0.0, 0.0), RIGHT).x
		cross = [left, Vector3(left.x + 0.05, PIPE_Y, left.z), Vector3(past, PIPE_Y, left.z), join]
	elif GameState.has_gearbox() and _GearboxModel.has_model(GameState.get_equipped_gearbox()):
		# Beside the gearbox too, until it is past the back of its case.
		var case_end := _engine_rear + _GearboxModel.measure_of(GameState.get_equipped_gearbox()).joint.x - 0.1
		cross = [left, Vector3(left.x + 0.08, PIPE_Y, left.z), Vector3(case_end, PIPE_Y, left.z), join]
	_pipe(rig, cross, 0.026, pipe)


## The six's pipes, all from its left: each drops from its outlet and runs straight back
## beside the flywheel housing and the bellhousing, clear of them. A single exhaust's
## muffler is on the left too, so its pipe runs straight on to it, the split headers' back
## outlet dropping into its run. On a dual exhaust (the split headers only) the front
## outlet's pipe keeps to the outside on to the left muffler and the back one's runs inside
## it and crosses to the right one under the gearbox's case behind the bellhousing, where
## it sits high enough.
func _build_six_exhaust(rig: Node3D, dual: bool, end_x: float, pipe: Material, soot: Material) -> void:
	var left := -RIGHT
	var outlets := _six_outlets()
	# Out past the flywheel housing's flange (7.3 in round the crank) with a pipe's width
	# to spare; the outer pipe outside that again.
	var inside := 0.18 * left
	var outside := 0.25 * left
	var under := _engine_rear + 0.3
	var over := _engine_rear + 0.6
	var right_end := Vector3(end_x, PIPE_Y, MUFFLER_Z * RIGHT)
	var front := outlets[0]
	var back := outlets[outlets.size() - 1]
	var crossing := outlets.size() > 1 and dual
	if not crossing:
		var run := Vector3(_engine_rear + 0.1, PIPE_Y, inside)
		_pipe(rig, [front, Vector3(front.x + 0.06, PIPE_Y, inside), run, Vector3(end_x, PIPE_Y, MUFFLER_Z * left)], 0.028, pipe)
		_cylinder_x(rig, 0.024, 0.024, 0.002, end_x, soot, PIPE_Y, MUFFLER_Z * left, 16)
		if outlets.size() > 1:
			_pipe(rig, [back, Vector3(back.x + 0.05, PIPE_Y, inside)], 0.026, pipe)
		return
	var drop := Vector3(back.x + 0.06, PIPE_Y, inside)
	_pipe(rig, [back, drop, Vector3(under, PIPE_Y, inside), Vector3(over, PIPE_Y, MUFFLER_Z * RIGHT), right_end], 0.028, pipe)
	_cylinder_x(rig, 0.024, 0.024, 0.002, end_x, soot, PIPE_Y, MUFFLER_Z * RIGHT, 16)
	_pipe(rig, [front, Vector3(front.x + 0.06, PIPE_Y, outside), Vector3(end_x, PIPE_Y, MUFFLER_Z * left)], 0.028, pipe)
	_cylinder_x(rig, 0.024, 0.024, 0.002, end_x, soot, PIPE_Y, MUFFLER_Z * left, 16)


## The pipes of a car with its own underside: down from each outlet, then the way its file
## has them run under its frame. A single exhaust's other pipe crosses under the driveshaft
## into the one with the muffler, behind the gearbox.
func _build_own_exhaust(rig: Node3D, dual: bool, pipe: Material, soot: Material) -> void:
	var six := _is_six()
	# A six's are all on its left, and so is its one muffler.
	var main := -RIGHT if six else RIGHT
	var starts := {}
	if six:
		var outlets := _six_outlets()
		starts[main] = outlets[0]
		if outlets.size() > 1:
			starts[-main] = outlets[outlets.size() - 1]
	else:
		for side: float in [-1.0, 1.0]:
			starts[side] = _pipe_start(side)
	for side: float in starts:
		var start: Vector3 = starts[side]
		# Both of a six's start down its left.
		var near := main if six else side
		var run: Array[Vector3] = [start]
		var way := _own.route("pipes", near).filter(func(p: Vector3) -> bool: return p.x > start.x + 0.06)
		# Down and out past whatever hangs beside the engine behind the outlet, or in from one
		# that is out there already.
		var out := absf(way[0].z)
		if out < absf(start.z):
			out = (out + absf(start.z)) * 0.5
		run.append(Vector3(minf(start.x + 0.07, way[0].x - 0.03), maxf(start.y - 0.11, minf(start.y, way[0].y)), out * near))
		run.append_array(way)
		if side == main or dual:
			if near != side:
				run.resize(run.size() - 1)
				run.append(_own.route("pipes", side).back())
			var hung := _own_muffler(side)
			var end := Vector3(_muffler_x - MUFFLER_LEN * 0.5 - 0.08, PIPE_Y, MUFFLER_Z * side)
			run.append(hung * end)
			var cut := Node3D.new()
			cut.transform = hung
			rig.add_child(cut)
			_cylinder_x(cut, 0.024, 0.024, 0.002, end.x, soot, end.y, end.z, 16)
		else:
			var into := _own.route("pipes", main)
			var last := into.size() - 1
			run.resize(run.size() - 1)
			run.append(into[last - 1].lerp(into[last], 0.75))
		_pipe(rig, _rounded(run), 0.027 if side == main or dual else 0.025, pipe)


## Where the muffler on `side` hangs on a car with its own underside, from where it is drawn.
func _own_muffler(side: float) -> Transform3D:
	return _own.muffler_xform(Vector3(_muffler_x, PIPE_Y, MUFFLER_Z * side), side) * Transform3D(Basis().scaled(Vector3(1.0, OWN_MUFFLER_TALL, 1.0)), Vector3(0.0, PIPE_Y * (1.0 - OWN_MUFFLER_TALL), 0.0))


## `points` with each corner rounded off, as a pipe is bent.
func _rounded(points: Array[Vector3]) -> Array[Vector3]:
	const REACH := 0.09
	const STEPS := 5
	var out: Array[Vector3] = [points[0]]
	for i in range(1, points.size() - 1):
		var p := points[i]
		var back := points[i - 1] - p
		var on := points[i + 1] - p
		var from := p + back.normalized() * minf(REACH, back.length() * 0.45)
		var to := p + on.normalized() * minf(REACH, on.length() * 0.45)
		for s in STEPS + 1:
			var t := float(s) / STEPS
			out.append(from.lerp(p, t).lerp(p.lerp(to, t), t))
	out.append(points[points.size() - 1])
	return out


func _exhaust_pipe_mat() -> StandardMaterial3D:
	return _mat(_ALUMINIZED.darkened(0.25), 0.6, 0.55)


## Kicks up over the axle on `side` and out the back.
func _build_tailpipe(rig: Node3D, side: float) -> void:
	var outlet := _muffler_x + MUFFLER_LEN * 0.5
	if _own != null:
		var way: Array[Vector3] = [_own_muffler(side) * Vector3(outlet + 0.08, PIPE_Y, MUFFLER_Z * side)]
		way.append_array(_own.route("tailpipe", side))
		_pipe(rig, _rounded(way), 0.025, _exhaust_pipe_mat())
		return
	var tail: Array[Vector3] = [
		Vector3(outlet + 0.08, PIPE_Y, MUFFLER_Z * side),
		Vector3(_rear_x - 0.2, PIPE_Y, MUFFLER_Z * side),
		Vector3(_rear_x - 0.06, AXLE_Y + 0.22, (MUFFLER_Z + 0.08) * side),
		Vector3(_rear_x + 0.2, AXLE_Y + 0.22, (MUFFLER_Z + 0.08) * side),
		Vector3(_rear_x + 0.4, PIPE_Y + 0.02, (MUFFLER_Z + 0.1) * side),
		Vector3(_rear_x + 1.1, PIPE_Y + 0.02, (MUFFLER_Z + 0.1) * side),
	]
	_pipe(rig, tail, 0.027, _exhaust_pipe_mat())


## Where a head pipe leaves the manifold on `side`: behind the bellhousing, or wherever the
## model of the engine's own manifold or headers ends.
func _pipe_start(side: float) -> Vector3:
	if _is_six():
		# Both pipes start on the six's left: the front outlet feeds the right-hand run.
		var outlets := _six_outlets()
		return outlets[0] if side == RIGHT else outlets[outlets.size() - 1]
	if _is_flathead():
		return _fh_outlet(str(GameState.slot_part(GameState.SLOT_MANIFOLD).get("style", "log")), side)
	if _is_sbc():
		var style := str(GameState.slot_part(GameState.SLOT_MANIFOLD).get("style", "log"))
		return _sb_outlet(style, side)
	return Vector3(_engine_rear + 0.28, PIPE_Y, PIPE_Z * side)


## Static hot spots for each slot, so an empty one can still be clicked.
func _build_zones() -> void:
	for zone in _zones:
		zone.queue_free()
	_zones.clear()
	if _rear:
		_build_rear_zones()
		return
	# The manifold and the pipes are picked by their own shapes, or where they go with none on.
	var pipes_from := _pipe_start(RIGHT).x
	if not _shape_zones(GameState.SLOT_MANIFOLD, false):
		pipes_from = maxf(pipes_from, _build_bare_manifold_zones())
	if not _shape_zones(GameState.SLOT_EXHAUST, true) and _own != null:
		_zone_shape(GameState.SLOT_EXHAUST, _hull(PackedVector3Array(_own.route("pipes", RIGHT) + _own.route("pipes", -RIGHT)), 0.05))
	elif not _rigs.has(GameState.SLOT_EXHAUST):
		var pipes_to := _muffler_x - MUFFLER_LEN * 0.5 - 0.08
		_zone(GameState.SLOT_EXHAUST, Vector3(pipes_to - pipes_from, 0.14, MUFFLER_Z * 2.0 + 0.12), Vector3((pipes_from + pipes_to) * 0.5, PIPE_Y, 0.0))
	if _own != null:
		_build_own_zones()
		return
	_zone(GameState.SLOT_MUFFLER, Vector3(MUFFLER_LEN + 0.16, 0.24, 0.32), Vector3(_muffler_x, PIPE_Y, MUFFLER_Z * RIGHT))
	_zone(GameState.SLOT_MUFFLER_LEFT, Vector3(MUFFLER_LEN + 0.16, 0.24, 0.32), Vector3(_muffler_x, PIPE_Y, -MUFFLER_Z * RIGHT))
	_zone(GameState.SLOT_DIFFERENTIAL, Vector3(0.62, 0.34, 0.4), Vector3(_rear_x - 0.06, AXLE_Y, 0.0))
	for side: float in [-1.0, 1.0]:
		_zone(GameState.SLOT_SPRINGS, Vector3(0.24, 0.3, 0.2), Vector3(_front_x, (FRAME_Y + AXLE_Y) * 0.5 - 0.04, FRAME_HALF * 0.95 * side))
		_zone(GameState.SLOT_SPRINGS, Vector3(1.24, 0.12, 0.1), Vector3(_rear_x, AXLE_Y - 0.08, FRAME_HALF * side))
		for axle_x: float in [_front_x, _rear_x]:
			_zone(GameState.SLOT_SHOCKS, Vector3(0.26, 0.4, 0.12), Vector3(axle_x + 0.1, (FRAME_Y + AXLE_Y) * 0.5, _SHOCK_Z * 0.95 * side))


## The rest of the hot spots of a car with its own underside: round the pieces of its model
## that come off, and where the mufflers hang.
func _build_own_zones() -> void:
	for slot: String in [GameState.SLOT_MUFFLER, GameState.SLOT_MUFFLER_LEFT]:
		var side := _muffler_side(slot)
		var can := AABB(Vector3(_muffler_x - MUFFLER_LEN * 0.5, PIPE_Y - 0.08, MUFFLER_Z * side - 0.13), Vector3(MUFFLER_LEN, 0.18, 0.26))
		var corners := PackedVector3Array()
		for i in 8:
			corners.append(_own_muffler(side) * can.get_endpoint(i))
		_zone_shape(slot, _hull(corners, 0.01))
	for pair: Array in [[GameState.SLOT_DIFFERENTIAL, "rear_end"], [GameState.SLOT_DIFFERENTIAL, "rear_cover"], [GameState.SLOT_SPRINGS, "springs"], [GameState.SLOT_SHOCKS, "shocks"]]:
		for points in _own.shapes(pair[1]):
			_zone_shape(pair[0], _hull(points, PIPE_MARGIN))


## The hot spots of a car with its engine in the back: the muffler across the back, the
## heater boxes either side of the engine and the valve covers outside them, the final
## drive with its axles, and the springs and
## shock absorbers at each wheel.
func _build_rear_zones() -> void:
	_zone(GameState.SLOT_MANIFOLD, Vector3(0.24, 0.18, 0.72), _on_transaxle(Vector3(-0.41, -0.152, 0.0)))
	var axle := _on_transaxle(_Transaxle.AXLE)
	var tube := _on_transaxle(_Transaxle.TUBE)
	_zone(GameState.SLOT_DIFFERENTIAL, Vector3(0.24, 0.24, 0.5), axle)
	for side: float in [-1.0, 1.0]:
		_zone(GameState.SLOT_MANIFOLD, Vector3(0.36, 0.18, 0.1), _on_transaxle(Vector3(-0.17, -0.16, 0.245 * side)))
		if _slots_here().has(GameState.SLOT_COVERS):
			_zone(GameState.SLOT_COVERS, Vector3(0.2, 0.14, 0.09), _engine_xform() * _EngineAssembly.flat_of(GameState.get_equipped_engine()).point(Vector3(21.0 - 19.0 * side, -340.0 * side, -44.0)))
		_zone(GameState.SLOT_DIFFERENTIAL, Vector3(0.1, 0.1, 0.22), Vector3(axle.x, axle.y, 0.36 * side))
		_zone(GameState.SLOT_SPRINGS, Vector3(axle.x - tube.x, 0.11, 0.07), Vector3((axle.x + tube.x) * 0.5 - 0.04, axle.y, 0.5 * side))
		_zone(GameState.SLOT_SPRINGS, Vector3(0.24, 0.26, 0.11), Vector3(_front_x - 0.1, AXLE_Y, 0.48 * side))
		_zone(GameState.SLOT_SHOCKS, Vector3(0.12, 0.36, 0.1), Vector3(axle.x + 0.07, axle.y + 0.06, 0.53 * side))
		_zone(GameState.SLOT_SHOCKS, Vector3(0.12, 0.36, 0.09), Vector3(_front_x - 0.03, AXLE_Y + 0.1, 0.57 * side))


func _zone(slot: String, size: Vector3, pos: Vector3) -> void:
	if slot == GameState.SLOT_MANIFOLD and not GameState.has_engine():
		return
	var box := BoxShape3D.new()
	box.size = size
	_zone_shape(slot, box, pos)


func _zone_shape(slot: String, solid: Shape3D, pos: Vector3 = Vector3.ZERO) -> void:
	var body := StaticBody3D.new()
	body.set_meta(&"under_car_slot", slot)
	var shape := CollisionShape3D.new()
	shape.shape = solid
	body.add_child(shape)
	body.position = pos
	add_child(body)
	_zones.append(body)


## Hot spots where the manifolds bolt on, on a car with none, and how far back they reach.
func _build_bare_manifold_zones() -> float:
	if not GameState.has_engine():
		return -INF
	if _is_six():
		var run := _six_layout().exhaust_run
		var front := _six_point(Vector3(-run.x, run.y, run.z))
		var back := _six_point(run)
		_zone(GameState.SLOT_MANIFOLD, Vector3(back.x - front.x + 0.06, 0.24, 0.16), (front + back) * 0.5)
		return back.x
	var reach := -INF
	for side: float in [-1.0, 1.0]:
		if _is_flathead() or _is_sbc():
			# Along the exhaust face.
			var run := _EngineAssembly.FH_EXHAUST_RUN if _is_flathead() else _small_block().exhaust_run
			var front := _fh_point(Vector3(-run.x, run.y, run.z), side) if _is_flathead() else _sb_point(Vector3(-run.x, run.y, run.z), side)
			var back := _fh_point(run, side) if _is_flathead() else _sb_point(run, side)
			_zone(GameState.SLOT_MANIFOLD, Vector3(back.x - front.x + 0.06, 0.24, 0.16), (front + back) * 0.5)
			reach = maxf(reach, back.x)
		else:
			_zone(GameState.SLOT_MANIFOLD, Vector3(0.82, 0.3, 0.16), Vector3(_engine_rear - 0.18, CRANK_Y - 0.05, 0.3 * side))
			reach = _engine_rear + 0.23
	return reach


## Hot spots that fit the part drawn in `slot`: one round each of its pieces, or one round all
## of it on each side of the car, the gaps between its tubes with it. False with nothing there.
func _shape_zones(slot: String, each: bool) -> bool:
	var rig: Node3D = _rigs.get(slot)
	if rig == null:
		return false
	var found := false
	var sides: Array[PackedVector3Array] = [PackedVector3Array(), PackedVector3Array()]
	for node in rig.find_children("*", "MeshInstance3D", true, false):
		var piece := node as MeshInstance3D
		if piece.mesh == null:
			continue
		var points := (rig.global_transform.affine_inverse() * piece.global_transform) * piece.mesh.get_faces()
		if each:
			_zone_shape(slot, _hull(points, PIPE_MARGIN))
			found = true
			continue
		for i in points.size():
			sides[0 if points[i].z < 0.0 else 1].append(points[i])
	for points in sides:
		if points.size() > 3:
			_zone_shape(slot, _hull(points, MANIFOLD_MARGIN))
			found = true
	return found


## A plain solid round `points`, `margin` out from them.
func _hull(points: PackedVector3Array, margin: float) -> ConvexPolygonShape3D:
	const WAYS := 48
	var stride := maxi(1, points.size() / 4000)
	var corners := PackedVector3Array()
	for w in WAYS:
		# Ways spread evenly over a ball.
		var up := 1.0 - (2.0 * w + 1.0) / WAYS
		var turn := w * PI * (3.0 - sqrt(5.0))
		var way := Vector3(cos(turn) * sqrt(1.0 - up * up), up, sin(turn) * sqrt(1.0 - up * up))
		var best := points[0]
		var reach := -INF
		for i in range(0, points.size(), stride):
			var along := points[i].dot(way)
			if along > reach:
				reach = along
				best = points[i]
		corners.append(best + way * margin)
	var solid := ConvexPolygonShape3D.new()
	solid.points = corners
	return solid


# --- Parts ---------------------------------------------------------------------


## One part on its own, for a photograph. It is not added to this scene.
func build_preview(part: Dictionary) -> Node3D:
	var rig := Node3D.new()
	var style := str(part.get("style", ""))
	var slot := str(part.get("slot", ""))
	match slot:
		GameState.SLOT_MANIFOLD:
			if GameState.engine_family(part) == _EngineAssembly.VW_FAMILY:
				_build_flat_exhaust(rig, part, false)
				return rig
			if _part_six(part) != null:
				_build_six_manifold(rig, part)
				return rig
			var model := _family_model(part)
			for side: float in [-1.0, 1.0]:
				_build_manifold(rig, style, side, model, _part_layout(part))
		GameState.SLOT_EXHAUST:
			_build_exhaust(rig, bool(part.get("dual", false)))
		GameState.SLOT_MUFFLER:
			_build_muffler(rig, style, MUFFLER_Z * RIGHT)
			_build_tailpipe(rig, RIGHT)
		GameState.SLOT_DIFFERENTIAL:
			if _Transaxle.is_transaxle(part):
				# One side of it: the cover and its axle.
				rig.add_child(_Transaxle.build(["axle_", "transaxle_cover"], _right_side_nodes()))
				return rig
			_build_rear_end(rig, style, float(part.get("ratio", 3.08)))
		GameState.SLOT_SPRINGS:
			_preview_springs(rig, style)
		GameState.SLOT_SHOCKS:
			_preview_shock(rig, style)
	return rig


## A coil and a leaf pack, drawn with the same pieces as the car and set side by side.
func _preview_springs(rig: Node3D, style: String) -> void:
	var mat := _mat(_SPRING_COLORS.get(style, _SPRING_COLORS["stock"]), 0.5, 0.45)
	var leaves := int(_SPRING_LEAVES.get(style, 2))
	_build_coil(rig, Vector3(-0.28, 0.32, 0.0), 0.0, mat)
	for leaf: int in leaves:
		var length := 0.72 - 0.12 * float(leaf)
		_box(rig, Vector3(length, 0.022, 0.07), Vector3(0.22, 0.03 + 0.024 * float(leaf), 0.0), mat)


## One shock, standing, drawn with the same pieces as the car.
func _preview_shock(rig: Node3D, style: String) -> void:
	var body := _mat(_SHOCK_COLORS.get(style, _SHOCK_COLORS["stock"]), 0.4, 0.45)
	var rod := _mat(_CHROME, 0.9, 0.2)
	var top := Vector3(0.0, 0.48, 0.0)
	var bottom := Vector3(0.06, 0.0, 0.0)
	var middle := top.lerp(bottom, 0.45)
	_tube(rig, top, middle, 0.012, rod)
	_tube(rig, middle, bottom, 0.03, body)
	if style == "racing":
		_cylinder_x(rig, 0.024, 0.024, 0.1, middle.x + 0.03, body, middle.y, middle.z + 0.05, 14)


## Builds the rig for what is in `slot` now, or nothing for an empty slot.
func _rebuild_rig(slot: String) -> Node3D:
	var part := GameState.slot_part(slot)
	if part.is_empty() or (slot == GameState.SLOT_COVERS and not _slots_here().has(slot)):
		return null
	var rig := Node3D.new()
	rig.name = "Rig_%s" % slot
	add_child(rig)
	_rigs[slot] = rig
	var style := str(part.get("style", ""))
	match slot:
		GameState.SLOT_MANIFOLD:
			if GameState.engine_family(part) == _EngineAssembly.VW_FAMILY:
				_build_flat_exhaust(rig, part, GameState.front_drive)
				return rig
			if _part_six(part) != null:
				_build_six_manifold(rig, part)
				return rig
			var model := _family_model(part)
			for side: float in [-1.0, 1.0]:
				_build_manifold(rig, style, side, model, _part_layout(part))
		GameState.SLOT_EXHAUST:
			_build_exhaust(rig, bool(part.get("dual", false)))
		GameState.SLOT_MUFFLER, GameState.SLOT_MUFFLER_LEFT:
			var side := _muffler_side(slot)
			var hung := rig
			if _own != null:
				hung = Node3D.new()
				hung.transform = _own_muffler(side)
				rig.add_child(hung)
			_build_muffler(hung, style, MUFFLER_Z * side)
			_build_tailpipe(rig, side)
		GameState.SLOT_DIFFERENTIAL:
			if _rear:
				_build_swing_axles(rig, float(part.get("ratio", 3.08)))
			else:
				_build_rear_end(rig, style, float(part.get("ratio", 3.08)))
		GameState.SLOT_SPRINGS:
			_build_springs(rig, style)
		GameState.SLOT_SHOCKS:
			_build_shocks(rig, style)
		GameState.SLOT_COVERS:
			var covers := _flat_nodes(rig, str(part.get("model", _EngineAssembly.VW_MODEL)), ["valve_cover"])
			if covers != null:
				_EngineAssembly.finish_covers(covers, part)
	return rig


func _port(i: int, side: float) -> Vector3:
	return Vector3(_engine_rear - 0.12 - PORT_STEP * float(i), CRANK_Y + 0.08, HEAD_Z * side)


## The model a manifold part is drawn from: its own; or the model of a flathead for a flathead's; on
## the small-block, its cast-iron manifolds' (its own model) or the headers'; or "" for
## the others', which are drawn here.
func _family_model(part: Dictionary) -> String:
	var own := str(part.get("model", ""))
	if not own.is_empty():
		return own
	if GameState.engine_family(part) != _EngineAssembly.FH_FAMILY:
		var sb := _part_layout(part)
		if sb == null:
			return ""
		var headers := str(sb.headers.get(str(part.get("style", "")), ""))
		if not headers.is_empty():
			return headers
		var fitted := _small_block()
		if fitted == sb:
			return str(GameState.get_equipped_engine().get("model", ""))
		for engine: Dictionary in GameState.ENGINES:
			if _EngineAssembly.small_block_of(engine) == sb:
				return str(engine.get("model", ""))
		return ""
	if _is_flathead():
		return str(GameState.get_equipped_engine().get("model", ""))
	for engine: Dictionary in GameState.ENGINES:
		if _is_flathead(engine):
			return str(engine.get("model", ""))
	return ""


## Log manifolds are rusty iron with the outlet at the back; shorty headers are chrome
## tubes into a collector by the bellhousing; long tubes run ceramic-gray clear back. A
## flathead's are its model's cast logs on that side, a small-block's its model's iron or
## the headers' (`model`).
func _build_manifold(rig: Node3D, style: String, side: float, model: String = "", sb: _EngineAssembly.SmallBlock = null) -> void:
	if not model.is_empty():
		_build_model_manifold(rig, side, model, sb)
		return
	var start := _pipe_start(side)
	var flange := _mat(_STEEL.darkened(0.2), 0.7, 0.4)
	_cylinder_x(rig, 0.04, 0.04, 0.012, start.x - 0.012, flange, start.y, start.z, 16)
	# Sooty bore, seen when no exhaust is bolted on.
	_cylinder_x(rig, 0.024, 0.024, 0.002, start.x, _mat(_SOOT, 0.0, 1.0), start.y, start.z, 16)
	match style:
		"shorty", "long-tube":
			var long := style == "long-tube"
			var mat := _mat(_CERAMIC if long else _CHROME, 0.75 if long else 0.95, 0.4 if long else 0.12)
			var collector := Vector3(start.x - (0.06 if long else 0.32), PIPE_Y + (0.0 if long else 0.06), (PIPE_Z - 0.01) * side)
			var drop := 0.17 if long else 0.1
			for i in PORT_COUNT:
				var port := _port(i, side)
				var out := port + Vector3(0.0, -0.03, 0.07 * side)
				var down := Vector3(port.x + 0.06, CRANK_Y - drop, (HEAD_Z + 0.1) * side)
				_pipe(rig, [port, out, down, collector + Vector3(-0.08, 0.02, 0.0)], 0.019, mat)
			_cylinder_x(rig, 0.045, 0.028, 0.1, collector.x - 0.08, mat, collector.y, collector.z, 18)
			_pipe(rig, [collector + Vector3(0.02, 0.0, 0.0), start], 0.027, mat)
		_:
			var iron := _mat(_RUST if style == "log" else _IRON, 0.3, 0.85)
			var log_z := (HEAD_Z + 0.06) * side
			var y := CRANK_Y + 0.05
			var first := _port(PORT_COUNT - 1, side).x - 0.04
			var last := _port(0, side).x + 0.05
			_cylinder_x(rig, 0.038, 0.045, last - first, first, iron, y, log_z, 16)
			for i in PORT_COUNT:
				var port := _port(i, side)
				_box(rig, Vector3(0.06, 0.055, 0.07), Vector3(port.x, port.y - 0.01, (HEAD_Z + 0.025) * side), iron)
			var elbow := Vector3(last - 0.01, y - 0.02, log_z)
			_pipe(rig, [elbow, Vector3(last + 0.04, PIPE_Y + 0.06, (PIPE_Z + 0.02) * side), start], 0.03, iron)


## A model's exhaust on the scene's `side`, placed as the engine is: a flathead's log, or
## the small-block's manifold or headers. A node's bank is the first number in its name.
## The six's manifold or headers from their model (the stock manifold is the engine's),
## all of it on the engine's left.
func _build_six_manifold(rig: Node3D, part: Dictionary) -> void:
	var six := _part_six(part)
	var path := str(part.get("model", ""))
	if path.is_empty():
		path = six.model
	var packed: PackedScene = null
	if not path.is_empty():
		packed = load(path) as PackedScene
	if packed == null:
		push_warning("Engine model missing: %s" % path)
		return
	var model := packed.instantiate() as Node3D
	for node in model.find_children("*", "MeshInstance3D", true, false):
		if not str(node.name).begins_with("exhaust"):
			node.get_parent().remove_child(node)
			node.free()
	model.transform = _engine_xform(false, null, six)
	rig.add_child(model)


## The flat-four's exhaust: the stock one out of its engine's model, with the hoses from its
## heater boxes up to the shroud, or a header and what ends it, from the part's own model,
## with the caps on the shroud's necks. Hoses and caps are there only with the shroud on.
func _build_flat_exhaust(rig: Node3D, part: Dictionary, shroud: bool) -> void:
	var nodes: Array[String] = ["exhaust"]
	if shroud:
		nodes.append("heater_hoses")
	var model := _flat_nodes(rig, str(part.get("model", _EngineAssembly.flat_model(GameState.get_equipped_engine()))), nodes)
	if model == null or shroud:
		return
	for node in model.find_children("exhaust_caps*", "MeshInstance3D", true, false):
		node.get_parent().remove_child(node)
		node.free()


## The nodes of the flat-four's model at `path` whose names begin with any of `prefixes`,
## placed as the engine is.
func _flat_nodes(rig: Node3D, path: String, prefixes: Array[String]) -> Node3D:
	var packed := load(path) as PackedScene
	if packed == null:
		push_warning("Engine model missing: %s" % path)
		return null
	var model := packed.instantiate() as Node3D
	for node in model.find_children("*", "MeshInstance3D", true, false):
		if not prefixes.any(func(prefix: String) -> bool: return str(node.name).begins_with(prefix)):
			node.get_parent().remove_child(node)
			node.free()
	model.transform = _engine_xform()
	rig.add_child(model)
	return model


func _build_model_manifold(rig: Node3D, side: float, path: String, sb: _EngineAssembly.SmallBlock) -> void:
	var packed := load(path) as PackedScene
	if packed == null:
		push_warning("Engine model missing: %s" % path)
		return
	var model := packed.instantiate() as Node3D
	var bank := "%d" % int(-side)
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var node_name := str(node.name)
		var off := not node_name.begins_with("exhaust") or _EngineAssembly.first_number(node_name) != bank
		# The wedge's heat valve hangs on a shaft that is up behind the floor pan here.
		if off or node_name.begins_with("exhaust_manifold_valve"):
			node.get_parent().remove_child(node)
			node.free()
	var flathead := path.get_file().contains("flathead")
	model.transform = _engine_xform(flathead, sb)
	rig.add_child(model)


## One muffler between the head pipe and the tailpipe, hung at `z` across the car.
func _build_muffler(rig: Node3D, style: String, z: float) -> void:
	var inlet := _muffler_x - MUFFLER_LEN * 0.5
	var outlet := _muffler_x + MUFFLER_LEN * 0.5
	var nipple := _mat(_ALUMINIZED.darkened(0.2), 0.6, 0.5)
	match style:
		"glasspack":
			var shell := _mat(_CHROME, 0.95, 0.12)
			var band := _mat(Color(0.55, 0.08, 0.06), 0.3, 0.4)
			_cylinder_x(rig, 0.03, 0.058, 0.08, inlet - 0.08, shell, PIPE_Y, z, 20)
			_cylinder_x(rig, 0.058, 0.058, MUFFLER_LEN, inlet, shell, PIPE_Y, z, 24)
			_cylinder_x(rig, 0.058, 0.03, 0.08, outlet, shell, PIPE_Y, z, 20)
			for at: float in [0.12, MUFFLER_LEN - 0.14]:
				_cylinder_x(rig, 0.061, 0.061, 0.02, inlet + at, band, PIPE_Y, z, 24)
		"turbo":
			var shell := _mat(_ALUMINIZED, 0.7, 0.4)
			var can := _cylinder_x(rig, 0.11, 0.11, MUFFLER_LEN - 0.12, inlet + 0.06, shell, PIPE_Y, z, 28)
			can.scale = Vector3(0.55, 1.0, 1.45)
			_cylinder_x(rig, 0.03, 0.03, 0.14, inlet - 0.08, nipple, PIPE_Y, z, 16)
			_cylinder_x(rig, 0.03, 0.03, 0.14, outlet - 0.06, nipple, PIPE_Y, z, 16)
		_:
			var shell := _mat(Color(0.3, 0.29, 0.27), 0.5, 0.65)
			var can := _cylinder_x(rig, 0.12, 0.12, MUFFLER_LEN - 0.06, inlet + 0.03, shell, PIPE_Y + 0.02, z, 28)
			can.scale = Vector3(0.75, 1.0, 1.15)
			_cylinder_x(rig, 0.03, 0.03, 0.12, inlet - 0.08, nipple, PIPE_Y, z, 16)
			_cylinder_x(rig, 0.03, 0.03, 0.12, outlet - 0.04, nipple, PIPE_Y, z, 16)


## The transaxle's final drive: its covers and the swing axles. The covers are on the gear
## case, so with the gearbox out only the axles are there, hung on the spring plates.
func _build_swing_axles(rig: Node3D, ratio: float) -> void:
	var off: Array[String] = []
	if not GameState.has_gearbox():
		off = _Transaxle.COVERS
	var axles := _Transaxle.build(["axle_", "transaxle_cover"], off)
	rig.add_child(axles)
	axles.transform = _transaxle_xform()
	if GameState.has_gearbox():
		_ratio_tag(rig, ratio, _on_transaxle(Vector3(_Transaxle.AXLE.x + 0.13, -0.19, 0.0)))


static func _right_side_nodes() -> Array[String]:
	var out: Array[String] = []
	for body: String in ["retainer", "retainer_nuts", "nuts", "boot", "clamps", "tube", "housing", "bearing_cap", "shaft"]:
		out.append("axle_%s_right" % body)
	for body: String in ["", "nuts_", "hole_"]:
		out.append("transaxle_cover_%sright" % body)
	return out


## The center section: pinion snout, carrier, and cover, with the ratio on a tag.
func _build_rear_end(rig: Node3D, style: String, ratio: float) -> void:
	var iron := _mat(_IRON, 0.5, 0.6)
	var cover_color := _IRON.lightened(0.08)
	var cover_metal := 0.5
	var cover_rough := 0.55
	match style:
		"chrome":
			cover_color = _CHROME
			cover_metal = 0.95
			cover_rough = 0.12
		"finned":
			cover_color = Color(0.68, 0.68, 0.66)
			cover_metal = 0.75
			cover_rough = 0.35
		"girdle":
			cover_color = Color(0.1, 0.1, 0.11)
			cover_metal = 0.4
			cover_rough = 0.45
	var cover := _mat(cover_color, cover_metal, cover_rough)
	if _own != null:
		_own.take(rig, "rear_end")
		_own.take(rig, "rear_cover", null if style not in ["chrome", "finned", "girdle"] else cover)
		var box := AABB(_own.shapes("rear_cover")[0][0], Vector3.ZERO)
		for p in _own.shapes("rear_cover")[0]:
			box = box.expand(p)
		var back := Vector3(box.end.x, box.get_center().y, box.get_center().z)
		if style == "finned":
			for i in 5:
				_box(rig, Vector3(0.05, 0.008, 0.16), back + Vector3(-0.025, -0.06 + 0.03 * i, 0.0), cover)
		elif style == "girdle":
			for side: float in [-1.0, 1.0]:
				_box(rig, Vector3(0.025, 0.03, 0.2), back + Vector3(0.0, 0.035 * side, 0.0), cover)
		_ratio_tag(rig, ratio, back + Vector3(0.03, -0.1, 0.02))
		return
	var center := Vector3(_rear_x, AXLE_Y, 0.0)
	var carrier := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 0.15
	ball.height = 0.3
	carrier.mesh = ball
	carrier.material_override = iron
	carrier.scale = Vector3(0.85, 0.95, 1.0)
	carrier.position = center
	rig.add_child(carrier)
	_cylinder_x(rig, 0.05, 0.085, 0.2, _rear_x - 0.3, iron, AXLE_Y + 0.02, 0.0, 20)
	_cylinder_x(rig, 0.035, 0.035, 0.04, _rear_x - 0.34, _mat(_STEEL, 0.7, 0.35), AXLE_Y + 0.02, 0.0, 16)
	_cylinder_x(rig, 0.145, 0.15, 0.035, _rear_x + 0.09, cover, AXLE_Y, 0.0, 28)
	_cylinder_x(rig, 0.1, 0.12, 0.035, _rear_x + 0.125, cover, AXLE_Y, 0.0, 28)
	if style == "finned":
		for i in 5:
			var fy := AXLE_Y - 0.1 + 0.05 * float(i)
			_box(rig, Vector3(0.03, 0.012, 0.2), Vector3(_rear_x + 0.17, fy, 0.0), cover)
	elif style == "girdle":
		var bolt := _mat(_STEEL, 0.8, 0.3)
		for side: float in [-1.0, 1.0]:
			_box(rig, Vector3(0.025, 0.04, 0.24), Vector3(_rear_x + 0.17, AXLE_Y + 0.045 * side, 0.0), cover)
		for i in 10:
			var a := TAU * float(i) / 10.0
			_cylinder_x(rig, 0.01, 0.01, 0.02, _rear_x + 0.12, bolt, AXLE_Y + 0.13 * sin(a), 0.13 * cos(a), 6)
	_ratio_tag(rig, ratio, Vector3(_rear_x + 0.19, AXLE_Y - 0.12, 0.09))


func _ratio_tag(rig: Node3D, ratio: float, at: Vector3) -> void:
	var tag := Label3D.new()
	tag.text = "%.2f" % ratio
	tag.font_size = 48
	tag.pixel_size = 0.0015
	tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	tag.modulate = Color(0.95, 0.85, 0.5)
	tag.outline_size = 8
	tag.position = at
	rig.add_child(tag)


# --- Mesh helpers ----------------------------------------------------------------


func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


## A cylinder or cone along +X from `x0`, `r_front` at x0 and `r_back` at the far end.
func _cylinder_x(parent: Node3D, r_front: float, r_back: float, length: float, x0: float, mat: Material, y: float = 0.0, z: float = 0.0, sides: int = 24) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.bottom_radius = r_front
	mesh.top_radius = r_back
	mesh.height = length
	mesh.radial_segments = sides
	mesh.rings = 1
	mi.mesh = mesh
	mi.material_override = mat
	mi.rotation = Vector3(0.0, 0.0, -PI * 0.5)
	mi.position = Vector3(x0 + length * 0.5, y, z)
	parent.add_child(mi)
	return mi


## A disc or drum across the car, centered on `pos`.
func _cylinder_z(parent: Node3D, radius: float, width: float, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = width
	mesh.rings = 1
	mi.mesh = mesh
	mi.material_override = mat
	mi.rotation = Vector3(PI * 0.5, 0.0, 0.0)
	mi.position = pos
	parent.add_child(mi)
	return mi


## A straight tube from `a` to `b`.
func _tube(parent: Node3D, a: Vector3, b: Vector3, radius: float, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	var span := b - a
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = span.length()
	mesh.radial_segments = 14
	mesh.rings = 1
	mi.mesh = mesh
	mi.material_override = mat
	var axis := span.normalized()
	if axis.is_equal_approx(Vector3.DOWN):
		mi.basis = Basis(Vector3.RIGHT, PI)
	elif not axis.is_equal_approx(Vector3.UP):
		mi.basis = Basis(Quaternion(Vector3.UP, axis))
	mi.position = (a + b) * 0.5
	parent.add_child(mi)
	return mi


## A bent pipe through `points`, with a ball at each bend to close the joint.
func _pipe(parent: Node3D, points: Array[Vector3], radius: float, mat: Material) -> void:
	for i in points.size() - 1:
		_tube(parent, points[i], points[i + 1], radius, mat)
		if i > 0:
			var joint := MeshInstance3D.new()
			var ball := SphereMesh.new()
			ball.radius = radius
			ball.height = radius * 2.0
			ball.radial_segments = 14
			ball.rings = 7
			joint.mesh = ball
			joint.material_override = mat
			joint.position = points[i]
			parent.add_child(joint)


func _mat(color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = roughness
	return mat


# --- Sounds --------------------------------------------------------------------


func _build_sounds() -> void:
	_sfx_ratchet = _sfx(_wav(_ratchet_samples(5, 0.3, 2600.0, 0.7)))
	_sfx_snug = _sfx(_wav(_snug_samples()))
	_sfx_clunk = _sfx(_wav(_clunk_samples()))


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


## A heavy part coming off its mounts, or seating on them.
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
