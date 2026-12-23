extends Node3D

## Under the hood, looking down into the engine bay from in front of the car. The engine
## is built up in layers as in Street Rod 2: the engine on its mounts, the camshaft in the
## block, the cylinder heads over it, the intake on the heads, the carburetors and the distributor in the intake, the air cleaner over the
## carburetors, and the plug wires from the distributor cap to the plugs. Each part is
## held by bolts: click a bolt hole to thread a bolt in, click the bolt again to tighten
## it, and click a tight bolt to back it out. With all of a part's bolts out and nothing
## on top of it, it lifts off into spare parts. Parts puts a spare into an empty spot,
## its bolts in but loose. Wires pulls the plug wires or puts them back, and Belt the belt
## and what it drives off the front of the engine (fan, generator or alternator,
## pulleys). Tune opens the timing light when the engine will run. On a car with its
## engine in the back the bay is the one under the lid there, seen from behind the car.

const _MenuNav := preload("res://scripts/menu_nav.gd")
const _EngineAssembly := preload("res://scripts/engine_assembly.gd")
const _Transaxle := preload("res://scripts/transaxle.gd")

## Crank height in meters off the shop floor.
const CRANK_Y := 0.55
const FOCUS := Vector3(0.0, 0.82, 0.0)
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
## A part lifts this far off, in engine units, before it is put on the shelf.
const LIFT_PART := 4.0
const LIFT_ENGINE := 10.0
## Magnetic tray on the left fender where bolts that are out wait.
const TRAY := Vector3(-0.42, 0.985, 0.66)
const TRAY_STEP := 0.055
## The same on the right-hand ledge beside a rear engine's bay.
const TRAY_REAR := Vector3(-0.375, 0.985, 0.585)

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

## Hood parts from the top down: the order they come off in.
const TOP_DOWN: Array[String] = ["air_cleaner", "carb_3", "carb_2", "carb", "distributor", "intake", "heads", "cam", "engine"]
const PART_NAMES := {
	"engine": "Engine",
	"cam": "Camshaft",
	"heads": "Cylinder heads",
	"intake": "Intake manifold",
	"carb": "Carburetor",
	"carb_2": "Second carburetor",
	"carb_3": "Third carburetor",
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
## Per part key: bolt nodes, their materials, where they go, and whether each is backing out.
var _bolts: Dictionary = {}
var _bolt_mats: Dictionary = {}
var _spots: Dictionary = {}
var _loosening: Dictionary = {}
## Click targets: the holes, and each part's bounds (a list of boxes per part).
var _hole_bodies: Dictionary = {}
var _part_bodies: Dictionary = {}
## The parts' own surfaces, for what hides a bolt from the camera.
var _solid_bodies: Array[Node3D] = []
## What the mouse is over: [key, bolt index], [key, -1] for a part, or [].
var _hover: Array = []
var _busy: bool = false
var _orbiting: bool = false
var _yaw: float = -0.95
var _pitch: float = -0.75
var _distance: float = 1.55
var _nav := _MenuNav.new()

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
	GameState.update_music()
	_build_world()
	if _rear:
		_build_rear_bay()
	else:
		_build_bay()
	_build_reflections()
	_engine = _EngineAssembly.new()
	_engine.name = "Engine"
	_engine.position = Vector3(0.0, CRANK_Y - _EngineAssembly.CRANK_Z * _EngineAssembly.ENGINE_SCALE, 0.0)
	add_child(_engine)
	if _peek:
		_engine.show_spec(_peek_engine, _peek_slots)
	_engine.build()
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


func _process(_delta: float) -> void:
	if _picker != null and not _peek:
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
			get_viewport().set_input_as_handled()
			return
		if mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			var dir := -1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0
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
		_yaw = clampf(_yaw - mm.relative.x * 0.005, CAM_YAW_MIN, CAM_YAW_MAX)
		_pitch = clampf(_pitch - mm.relative.y * 0.005, CAM_PITCH_MIN, CAM_PITCH_MAX)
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
	_camera.global_position = FOCUS + dir * _distance
	_camera.look_at(FOCUS, Vector3.UP)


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


func _tray() -> Vector3:
	return TRAY_REAR if _rear else TRAY


## A bolt lying in the tray, its own place for each bolt of each part.
func _tray_xform(key: String, index: int) -> Transform3D:
	var slot := 0
	for k in TOP_DOWN:
		if k == key:
			break
		# Room for every carburetor's wing nut, so how many are fitted moves no other bolt.
		slot += GameState.CARB_SLOTS.size() if k == GameState.SLOT_AIR_CLEANER else _engine.bolt_spots(k).size()
	slot += index
	var basis := Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5)
	return Transform3D(basis.scaled(Vector3.ONE * _EngineAssembly.ENGINE_SCALE), _tray() + Vector3(TRAY_STEP * float(slot), 0.012, 0.0))


## Makes the bolts for a part as the car has it, in or out of their holes.
func _build_bolts(key: String) -> void:
	for bolt: Node3D in _bolts.get(key, []):
		(bolt as Node3D).queue_free()
	for body: Node3D in _hole_bodies.get(key, []):
		(body as Node3D).queue_free()
	_bolts.erase(key)
	_bolt_mats.erase(key)
	_spots.erase(key)
	_hole_bodies.erase(key)
	if not _part_on(key):
		return
	var spots: Array[Transform3D] = _engine.bolt_spots(key)
	var bolts: Array[Node3D] = []
	var mats: Array[StandardMaterial3D] = []
	var bodies: Array[Node3D] = []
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
	_bolts[key] = bolts
	_bolt_mats[key] = mats
	_loosening[key] = loosening
	_hole_bodies[key] = bodies
	for i in bolts.size():
		var t: int = turns[i] if i < turns.size() else 0
		bolts[i].global_transform = _tray_xform(key, i) if t <= 0 else _bolt_xform(key, i, float(t))


## A bolt in engine units, its axis +Z out of the hole: a hex head on a washer, or a wing
## nut for the air cleaner.
func _make_bolt(key: String, mat: Material) -> Node3D:
	var bolt := Node3D.new()
	bolt.name = "Bolt_%s" % key
	_cyl(bolt, 0.03, 0.3, -0.3, mat, 8)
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
			# A part with no bolts (the camshaft) waits to be clicked.
			var bolts := GameState.hood_bolts(key)
			if bolts.is_empty() or bolts.max() > 0:
				continue
			await _lift_out(key)
			again = true
			break


func _lift_out(key: String) -> void:
	var err := GameState.remove_hood_part(key)
	if not err.is_empty():
		_hint.text = err
		return
	var rig: Node3D = _engine.rigs.get(key, null)
	_engine.rigs.erase(key)
	# A camshaft still in the block comes up with the engine, and so does the belt and
	# what it drives on the front.
	if key == GameState.HOOD_ENGINE and _engine.rigs.has(GameState.SLOT_CAM):
		(_engine.rigs[GameState.SLOT_CAM] as Node3D).reparent(rig, false)
		_engine.rigs.erase(GameState.SLOT_CAM)
		_build_bolts(GameState.SLOT_CAM)
	if key == GameState.HOOD_ENGINE and _engine.rigs.has(_EngineAssembly.FRONT):
		(_engine.rigs[_EngineAssembly.FRONT] as Node3D).reparent(rig, false)
		_engine.rigs.erase(_EngineAssembly.FRONT)
	if key == GameState.SLOT_DISTRIBUTOR:
		_engine.rebuild(_EngineAssembly.WIRES)
	_engine.rebuild_joins(key)
	if key == GameState.SLOT_INTAKE:
		_engine.rebuild(_EngineAssembly.FRONT)
	_hint.text = "Lifting the %s off…" % str(PART_NAMES[key]).to_lower()
	_play(_sfx_clunk)
	if rig != null:
		var tw := create_tween()
		tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		tw.tween_property(rig, "position:z", LIFT_ENGINE if key == GameState.HOOD_ENGINE else LIFT_PART, T_LIFT_ENGINE if key == GameState.HOOD_ENGINE else T_LIFT)
		await tw.finished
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
	var lift := LIFT_ENGINE if key == GameState.HOOD_ENGINE else LIFT_PART
	var rig: Node3D = _engine.rebuild(key)
	if key == GameState.SLOT_INTAKE:
		# A blower takes the fan off the front, and any other intake puts it back.
		_engine.rebuild(_EngineAssembly.FRONT)
	_build_bolts(key)
	var count := (_bolts.get(key, []) as Array).size()
	for i in count:
		(_bolts[key][i] as Node3D).global_transform = _tray_xform(key, i)
	_hint.text = "Lowering the %s in…" % str(PART_NAMES[key]).to_lower()
	if rig != null:
		rig.position.z = lift
		var tw := create_tween()
		tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.tween_property(rig, "position:z", 0.0, T_LIFT_ENGINE if key == GameState.HOOD_ENGINE else T_LIFT)
		await tw.finished
		if not is_instance_valid(self):
			return
	_play(_sfx_clunk)
	await _pause(T_PAUSE)
	for i in count:
		if not is_instance_valid(self):
			return
		await _thread_in(key, i)
	if not is_instance_valid(self):
		return
	_refresh_part_bodies()
	_busy = false
	_hint.text = ""
	_refresh_ui()


func _pause(seconds: float) -> void:
	if not is_instance_valid(self):
		return
	await get_tree().create_timer(seconds).timeout


# --- Clicking --------------------------------------------------------------------------


func _target_at(screen_pos: Vector2) -> Array:
	if _busy:
		return []
	var from := _camera.project_ray_origin(screen_pos)
	var to := from + _camera.project_ray_normal(screen_pos) * 20.0
	var space := get_world_3d().direct_space_state
	var bolt_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_BOLTS))
	var part_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_PARTS))
	if not bolt_hit.is_empty():
		var bolt_near := from.distance_to(bolt_hit["position"])
		var solid_hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, _LAYER_SOLID))
		if solid_hit.is_empty() or bolt_near <= from.distance_to(solid_hit["position"]) + BOLT_PICK_DEPTH:
			var bolt := bolt_hit.get("collider") as Node
			if bolt != null and bolt.has_meta(&"hood_bolt"):
				return bolt.get_meta(&"hood_bolt")
	var node: Node = part_hit.get("collider") as Node if not part_hit.is_empty() else null
	if node != null and node.has_meta(&"hood_part"):
		return [str(node.get_meta(&"hood_part")), -1]
	return []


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
			# A part with no bolts (the camshaft) lifts out itself, which settling leaves to the click.
			await _lift_now(key)
		else:
			await _settle_now()
		return
	_hint.text = _part_hint(key)


func _part_hint(key: String) -> String:
	var blocker := GameState.hood_part_blocker(key)
	if blocker == "wires":
		return "Pull the plug wires off before the %s can come out." % str(PART_NAMES[key]).to_lower()
	if blocker == "front":
		return "Pull the %s off first." % GameState.front_drive_name()
	if not blocker.is_empty():
		return "Take the %s off first." % str(PART_NAMES[blocker]).to_lower()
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
		return "%s — %s" % [PART_NAMES[key], _part_name(key)]
	var turns: int = GameState.hood_bolts(key)[index]
	var label := _wing_nut_name(index) if key == GameState.SLOT_AIR_CLEANER else str((BOLT_NAMES_FLAT if _engine.is_flat() else BOLT_NAMES)[key][index])
	if key == GameState.SLOT_HEADS and GameState.engine_head_count() == 1:
		label = ["Head, front bolt", "Head, rear bolt"][index % 2]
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
		_solid_bodies.append(_solid_body(rig))
		# The heads are one part but a box each, so the one box does not take in the
		# whole top of the engine between them; the front drive a box for each piece
		# (belt, fan, generator, pulleys), so it does not cover the front of the engine.
		var pieces: Array = rig.get_children() if key == GameState.SLOT_HEADS else [rig]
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
	for key in GameState.HOOD_SLOTS:
		if GameState.is_hood_part_fitted(key):
			continue
		if GameState.CARB_SLOTS.has(key) and not GameState.carb_slots().has(key) and key != GameState.SLOT_CARB:
			continue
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
	for key: String in ["engine", "cam", "heads", "intake", "carb", "carb_2", "carb_3", "distributor", "air_cleaner"]:
		if not GameState.is_hood_part_fitted(key):
			if key == GameState.HOOD_ENGINE or (GameState.has_engine() and (not GameState.CARB_SLOTS.has(key) or GameState.carb_slots().has(key))):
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
	# The camshaft has none.
	if bolts.is_empty():
		return "in place"
	if bolts.min() >= GameState.GEARBOX_BOLT_TIGHT:
		return "tight"
	if bolts.max() == 0:
		return "bolts out"
	return "loose"


func _build_ui() -> void:
	var header := PanelContainer.new()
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
	lamp.position = Vector3(-0.2, 1.75, 0.25)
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
	_reflections.position = Vector3(0.0, 0.98, 0.0)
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
	_box(Vector3(TRAY_STEP * 11.5, 0.012, 0.09), TRAY + Vector3(TRAY_STEP * 5.0, 0.0, 0.0), tray)


## The bay under the lid at the back of a rear-engine car, its back end toward the camera
## and its right side on the left: the walls of the bay with a ledge along the top, the
## fenders bulging out beside them, the tin that closes the gaps round the engine, the apron
## under it, the firewall behind the back seat, and the lid propped up.
func _build_rear_bay() -> void:
	var under := _mat(Color(0.08, 0.075, 0.07), 0.2, 0.8)
	var paint := _mat(_body_color(), 0.3, 0.4)
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	var tin := _mat(Color(0.03, 0.03, 0.032), 0.2, 0.4)
	var tray := _mat(Color(0.6, 0.6, 0.62), 0.8, 0.3)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(9.0, 9.0)
	floor.mesh = plane
	floor.material_override = _mat(Color(0.32, 0.31, 0.3), 0.0, 0.9)
	add_child(floor)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(0.84, 0.52, 0.02), Vector3(0.0, 0.7, 0.5 * side), under)
		_box(Vector3(0.84, 0.03, 0.17), Vector3(0.0, 0.96, 0.585 * side), paint)
		_box(Vector3(0.84, 0.5, 0.02), Vector3(0.0, 0.71, 0.66 * side), paint)
		_box(Vector3(0.02, 0.5, 0.17), Vector3(-0.41, 0.71, 0.585 * side), paint)
		_box(Vector3(0.52, 0.006, 0.15), Vector3(-0.06, 0.578, 0.42 * side), tin)
		# The fender: half a ball drawn out long, over the back wheel.
		var fender := MeshInstance3D.new()
		var dome := SphereMesh.new()
		dome.radius = 1.0
		dome.height = 1.0
		dome.is_hemisphere = true
		dome.radial_segments = 48
		dome.rings = 16
		fender.mesh = dome
		fender.material_override = paint
		fender.transform = Transform3D(Basis(Vector3(0.62, 0.0, 0.0), Vector3(0.0, 0.0, 0.27 * side), Vector3(0.0, 0.42, 0.0)), Vector3(0.17, 0.5, 0.66 * side))
		add_child(fender)
	# The apron, bowed out behind the muffler, the tailpipes under it.
	var apron: Array[PackedVector3Array] = []
	for y: float in [0.39, 0.42, 0.47, 0.505, 0.515]:
		var row := PackedVector3Array()
		for i in 25:
			var z := lerpf(-0.67, 0.67, float(i) / 24.0)
			var bow := 0.1 * pow(z / 0.67, 2.0)
			row.append(Vector3(-0.5 + bow + (0.02 if y > 0.51 or y < 0.4 else 0.0), y, z))
		apron.append(row)
	_sheet(apron, paint)
	# The transaxle, and the tin on either side of its housing. A rival's is taken to be in.
	if _peek or (GameState.has_gearbox() and _Transaxle.is_transaxle(GameState.get_equipped_gearbox())):
		var transaxle := _Transaxle.build(["transaxle_", "axle_retainer"])
		add_child(transaxle)
		transaxle.position = Vector3(_Transaxle.FACE_MM * 0.001, CRANK_Y, 0.0)
	for side: float in [-1.0, 1.0]:
		_box(Vector3(0.2, 0.006, 0.31), Vector3(0.31, 0.578, 0.335 * side), tin)
	# The firewall, and the body over it up to the back window.
	_box(Vector3(0.03, 0.7, 1.3), Vector3(0.42, 0.63, 0.0), under)
	_box(Vector3(0.03, 0.07, 0.8), Vector3(0.415, 0.995, 0.0), paint)
	var back: Array[PackedVector3Array] = []
	for step in 9:
		var t := float(step) / 8.0
		var row := PackedVector3Array()
		for i in 25:
			var z := lerpf(-0.67, 0.67, float(i) / 24.0)
			row.append(Vector3(0.4 + 0.42 * t, 0.975 + 0.3 * sin(t * 1.35) - 0.12 * t * pow(z / 0.67, 4.0), z * (1.0 - 0.08 * t)))
		back.append(row)
	_sheet(back, paint)
	# The lid, hinged at its top edge and propped up: bowed both ways, wider at the bottom
	# edge, which is up in the air now.
	var lid: Array[PackedVector3Array] = []
	var lining: Array[PackedVector3Array] = []
	var way := Vector3(-cos(deg_to_rad(72.0)), sin(deg_to_rad(72.0)), 0.0)
	var out := Vector3(way.y, -way.x, 0.0)
	for step in 13:
		var t := float(step) / 12.0
		var half := lerpf(0.36, 0.47, sin(t * PI * 0.5)) * (1.0 - 0.16 * pow(t, 8.0))
		var row := PackedVector3Array()
		var inner := PackedVector3Array()
		for i in 25:
			var u := lerpf(-1.0, 1.0, float(i) / 24.0)
			var bow := 0.11 * sin(t * PI) - 0.05 * u * u
			var at := Vector3(0.4, 1.0, 0.0) + way * (0.72 * t) + out * bow
			row.append(at + Vector3(0.0, 0.0, half * u))
			inner.append(at - out * 0.015 + Vector3(0.0, 0.0, (half - 0.03) * u))
		lid.append(row)
		lining.append(inner)
	_sheet(lid, paint)
	_sheet(lining, under)
	_box(Vector3(TRAY_STEP * 11.5, 0.012, 0.09), TRAY_REAR + Vector3(TRAY_STEP * 5.0, 0.0, 0.0), tray)


## A smooth sheet through a grid of points, seen from both sides.
func _sheet(rows: Array[PackedVector3Array], mat: StandardMaterial3D) -> void:
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_smooth_group(0)
	var across := rows[0].size()
	for row in rows:
		for p in row:
			tool.add_vertex(p)
	for r in rows.size() - 1:
		for i in across - 1:
			var a := r * across + i
			for k: int in [a, a + across, a + 1, a + 1, a + across, a + across + 1]:
				tool.add_index(k)
	tool.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = tool.commit()
	mi.material_override = mat
	add_child(mi)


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
