extends Node3D

## Shared car visuals (STL body, wheels, materials) used by garage and race.
## Defaults match `garage.tscn` / `car_vehicle_visual.tscn`.

@export var wheel_scale: float = 1
## When set (e.g. opponent), applied to the car body after the STL mesh loads.
@export var body_paint: StandardMaterial3D

#@export var body_node_path: NodePath = NodePath("body")

const _CarFile := preload("res://scripts/car_file.gd")
## The material a wheel model has where it takes the car's paint, and the car's wheel nodes.
const RIM_PAINT := "body paint"
const WHEEL_NODES: Array[String] = ["WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight"]
const _PaintShader := preload("res://shaders/car_paint_mask.gdshader")
const _LicensePlate := preload("res://scripts/license_plate.gd")
## Plain white under a solid body's dithered paint; made once.
static var _white_texture: ImageTexture
## Wheel parts are the wheel alone; the tires are drawn on them from this model unless the
## tire part names its own `model`.
const _TIRE_MODEL := "res://assets/parts/tire-225-60r15.glb"
## How wide a car with `wheels.narrow` has the wheels and tires that are drawn for the
## others: a 145 mm tire for a 225. A wheel that names its own tire is as wide as it should be.
const _NARROW := 145.0 / 225.0

const TURN_SIGNAL_OFF_COLOR := Color(0.25, 0.15, 0.02, 1.0)
const TURN_SIGNAL_ON_COLOR := Color(1.0, 0.7, 0.05, 1.0)
const TURN_SIGNAL_EMISSION := Color(1.0, 0.65, 0.05, 1.0)

const INDICATOR_NODE_MAP: Dictionary = {
	"FrontLeft": "indicator_front_left",
	"FrontRight": "indicator_front_right",
	"RearLeft": "indicator_rear_left",
	"RearRight": "indicator_rear_right",
}

var _turn_left_active: bool = false
var _turn_right_active: bool = false
var _turn_blink_timer: float = 0.0
var _turn_lights: Dictionary = {}
var _turn_mat_left: StandardMaterial3D
var _turn_mat_right: StandardMaterial3D



var _waiting_for_stl: bool = false
var _previewing: bool = false
var _preview_spec: Dictionary = {}
var _preview_color: Color = Color.WHITE
## The previewed car's cove paint; alpha 0 leaves the cove the body color.
var _preview_cove: Color = Color(0, 0, 0, 0)
## The previewed car's stripped bumpers, by end ("front", "rear").
var _preview_bumpers_off: Array[String] = []
## Whether the previewed car's hardtop is off.
var _preview_hardtop_off: bool = false
## The previewed car's plate number; empty gives it a sequential one from its car file.
var preview_plate: String = ""
## The previewed car's plate style (LicensePlate.STYLE_*); empty uses the current town.
var preview_plate_style: String = ""
var _preview_file: String = ""


## Load a catalog car for a viewport that is not the player's garage car.
## Call before the node enters the tree. Returns false when the file fails to load.
## Head position from the car file, in this node's space.
func driver_seat_position() -> Vector3:
	var driver: Variant = _active_spec().get("driver", {})
	if typeof(driver) != TYPE_DICTIONARY:
		return Vector3(-0.35, 1.05, 0.2)
	var pos: Variant = (driver as Dictionary).get("position", null)
	if pos is Vector3:
		return (pos as Vector3) + Vector3.DOWN * (0.0 if _previewing else GameState.car_seat_drop())
	return Vector3(-0.35, 1.05, 0.2)


## `cove` is the cove's own paint, for a car with one (alpha 0: the cove is the body color).
## `bumpers_off` are the ends whose bumpers are stripped, and `hardtop_off` is whether a
## car with a hardtop has it off.
func prepare_preview(car_file: String, paint: Color, cove := Color(0, 0, 0, 0), bumpers_off: Array[String] = [], hardtop_off: bool = false) -> bool:
	_preview_cove = cove
	_preview_hardtop_off = hardtop_off
	_preview_bumpers_off = bumpers_off.duplicate()
	return _load_preview(car_file, paint)


## Swap the preview to another catalog car after this node is already on screen.
func preview_listing(car_file: String, paint: Color, bumpers_off: Array[String] = [], hardtop_off: bool = false, cove := Color(0, 0, 0, 0)) -> bool:
	_preview_cove = cove
	_preview_hardtop_off = hardtop_off
	_preview_bumpers_off = bumpers_off.duplicate()
	if not _load_preview(car_file, paint):
		return false
	if is_inside_tree():
		_apply_car_file()
		_reload_preview_models()
		set_car_body_color(_preview_color)
	return true


func _load_preview(car_file: String, paint: Color) -> bool:
	var spec := _CarFile.load_path(car_file)
	var errors: Variant = spec.get("errors", [])
	if typeof(errors) == TYPE_ARRAY and not (errors as Array).is_empty():
		return false
	_previewing = true
	_preview_spec = spec
	_preview_file = car_file
	_preview_color = paint
	return true


func reload_player_car() -> void:
	if _previewing:
		return
	_apply_car_file()
	_reload_preview_models()
	apply_equipped_wheels()
	var loaded_body := get_node_or_null("CarBody") as Node
	if loaded_body != null:
		_hide_baked_wheels(loaded_body)
	apply_bumpers()
	apply_hardtop()
	_apply_no_shadow()
	set_car_body_color(_active_paint_color())
	_setup_turn_signals()


func _active_spec() -> Dictionary:
	if _previewing:
		return _preview_spec
	return GameState.car_spec


func _active_paint_color() -> Color:
	if _previewing:
		return _preview_color
	return GameState.car_color


func _active_cove_color() -> Color:
	if _previewing:
		return _preview_cove
	return GameState.car_cove_color


## For a car whose roof can be chopped (car file model.roof), shows the stock roof or the
## chopped one, and under it the vinyl top while the accent's finish is vinyl, else the
## smooth roof. A preview shows the stock roof.
func apply_roof() -> void:
	var body := get_node_or_null("CarBody")
	if body == null or GameState.spec_roof(_active_spec()).is_empty():
		return
	var chopped := not _previewing and GameState.car_roof_chopped
	var vinyl := _active_accent_finish() == "vinyl"
	for state: String in ["stock", "chopped"]:
		var node := body.find_child("roof_" + state, true, false) as Node3D
		if node == null:
			continue
		node.visible = chopped == (state == "chopped")
		for skin: String in ["vinyl", "smooth"]:
			var skin_node := node.find_child("roof_%s_%s" % [state, skin], true, false) as Node3D
			if skin_node != null:
				skin_node.visible = vinyl == (skin == "vinyl")


## Prints the car's plate number on its plates: the player's car its own, a preview the
## one it was given or a sequential one from its car file. The look follows where the car
## was bought (player) or `preview_plate_style` / the current town (previews).
func apply_plates() -> void:
	var body := get_node_or_null("CarBody") as Node3D
	if body == null:
		return
	var plates: Variant = _active_spec().get("plates", {})
	if typeof(plates) == TYPE_DICTIONARY:
		_LicensePlate.place(body, plates as Dictionary, _active_bumpers_off())
	var number := preview_plate
	var style := preview_plate_style
	if not _previewing:
		number = GameState.active_plate()
		style = GameState.active_plate_style()
	elif number.is_empty():
		number = _LicensePlate.serial(_preview_file)
	if style.is_empty():
		style = _LicensePlate.style_for_location(GameState.location)
	_LicensePlate.apply(body, number, true, style)


## The body paint's finish (CarFile.PAINT_FINISHES): a preview, someone else's car, is
## always gloss, the player's car the one chosen in the garage.
func _active_paint_finish() -> String:
	if _previewing:
		return "gloss"
	return GameState.car_paint_finish


## The cove's or accent's finish: a preview shows its car file's, the player's car the
## one chosen in the garage.
func _active_accent_finish() -> String:
	if _previewing:
		return GameState.spec_accent_finish(_active_spec())
	return GameState.car_accent_finish_now()


func _active_bumpers_off() -> Array[String]:
	if _previewing:
		return _preview_bumpers_off
	return GameState.bumpers_off


## Shows each of the car's bumpers unless it is stripped. The garage calls it again after
## a bumper comes off or goes back on; a bumper put back is painted with the rest.
func apply_bumpers() -> void:
	var body := get_node_or_null("CarBody")
	if body == null:
		return
	var off := _active_bumpers_off()
	var bumpers: Dictionary = GameState.spec_bumpers(_active_spec())
	for end: String in bumpers.keys():
		var node := body.find_child(str((bumpers[end] as Dictionary).get("node", "")), true, false) as Node3D
		if node != null:
			node.visible = not off.has(end)


## Shows a car's hardtop (car file `hardtop`) and its door windows, or neither while the
## hardtop is off: the windows are rolled down then.
func apply_hardtop() -> void:
	var body := get_node_or_null("CarBody")
	var top: Dictionary = GameState.spec_hardtop(_active_spec())
	if body == null or top.is_empty():
		return
	var off := _preview_hardtop_off if _previewing else GameState.hardtop_off
	for name: String in [str(top["node"])] + (top["windows"] as Array[String]):
		var node := body.find_child(name, true, false) as Node3D
		if node != null:
			node.visible = not off


## Takes the shadows off the nodes the car file's `model.no_shadow` lists.
func _apply_no_shadow() -> void:
	var body := get_node_or_null("CarBody")
	if body == null:
		return
	for name: String in (_active_spec().get("model", {}) as Dictionary).get("no_shadow", []):
		var node := body.find_child(name, true, false) as GeometryInstance3D
		if node != null:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Opens the lid over a rear engine (car file `engine_lid`) and clears the model out of the
## engine's place, for the hood screen. False when the car has no such lid or its model is
## not loaded yet.
func open_engine_lid() -> bool:
	var body := get_node_or_null("CarBody")
	var lid: Dictionary = _active_spec().get("engine_lid", {})
	if body == null or lid.is_empty():
		return false
	var node := body.find_child(str(lid["node"]), true, false) as Node3D
	if node == null:
		return false
	var hinge: Vector3 = lid["hinge"]
	var turn := Basis(Vector3.RIGHT, deg_to_rad(float(lid["open"])))
	node.transform = Transform3D(turn, hinge - turn * hinge)
	for name: String in lid["hide"]:
		var filler := body.find_child(name, true, false) as Node3D
		if filler != null:
			filler.visible = false
	return true


## Puts the finished engine bay with the hood up (car file `engine_bay`) in place of the
## closed one, for the hood screen. False when the car has none or its model is not loaded yet.
func open_engine_bay() -> bool:
	return _swap_in(_active_spec().get("engine_bay", {}), "EngineBay")


## Puts the finer underside (car file `underside`) in place of the body's, for the screen
## under the car. False when the car has none or its model is not loaded yet.
func open_underside() -> bool:
	return _swap_in(_active_spec().get("underside", {}), "Underside")


## Adds the `model` of a block of the car file's beside the nodes in its `hide`, as `title`,
## and hides those.
func _swap_in(block: Dictionary, title: String) -> bool:
	var body := get_node_or_null("CarBody")
	if body == null or block.is_empty():
		return false
	var home: Node = null
	for name: String in block["hide"]:
		var shut := body.find_child(name, true, false) as Node3D
		if shut == null:
			return false
		shut.visible = false
		home = shut.get_parent()
	if home == null:
		return false
	if home.get_node_or_null(title) == null:
		var packed := load(str(block["model"])) as PackedScene
		if packed == null:
			return false
		var model := packed.instantiate()
		model.name = title
		home.add_child(model)
		set_car_body_color(_active_paint_color())
	return true


func _enter_tree() -> void:
	_apply_car_file()


func _ready() -> void:
	if not _previewing:
		apply_equipped_wheels()
	_apply_wheel_scale()
	var loaded_body := get_node_or_null("CarBody") as Node
	if loaded_body != null:
		_hide_baked_wheels(loaded_body)
		if loaded_body.has_signal(&"stl_loaded"):
			loaded_body.connect(&"stl_loaded", Callable(self, "_on_body_hide_wheels"))
	apply_bumpers()
	apply_hardtop()
	_apply_no_shadow()
	set_car_body_color(_active_paint_color())
	_setup_turn_signals()
	var car_body := get_node_or_null("body") as MeshInstance3D
	if car_body != null and body_paint != null:
		# CarBody `_ready` runs before this node, so the STL may already be loaded.
		if car_body.mesh != null:
			_apply_body_paint(car_body)
		elif car_body.has_signal(&"stl_loaded"):
			_waiting_for_stl = true
			car_body.connect(&"stl_loaded", Callable(self, "_on_car_body_stl_loaded").bind(car_body))

func _on_body_hide_wheels(_mesh: Variant) -> void:
	var loaded_body := get_node_or_null("CarBody") as Node
	if loaded_body != null:
		_hide_baked_wheels(loaded_body)
	apply_bumpers()
	apply_hardtop()
	_apply_no_shadow()
	set_car_body_color(_active_paint_color())
	_setup_turn_signals()


func _hide_baked_wheels(node: Node) -> void:
	for child in node.get_children():
		if child is MeshInstance3D and _is_baked_wheel(child as MeshInstance3D):
			(child as MeshInstance3D).visible = false
		_hide_baked_wheels(child)


func _is_baked_wheel(mesh_instance: MeshInstance3D) -> bool:
	var label := String(mesh_instance.name).to_lower()
	var parent_label := String(mesh_instance.get_parent().name).to_lower() if mesh_instance.get_parent() != null else ""
	if label.contains("driving_wheel") or label.contains("steering") or parent_label.contains("driving_wheel") or parent_label.contains("steering"):
		return false
	if label.contains("wheel") or label.contains("tire"):
		return true
	if mesh_instance.mesh == null:
		return false
	for i in mesh_instance.mesh.get_surface_count():
		var mat := mesh_instance.get_surface_override_material(i)
		if mat == null:
			mat = mesh_instance.mesh.surface_get_material(i)
		if mat == null:
			continue
		var mat_name := String(mat.resource_name).to_lower()
		if mat_name.contains("wheel") or mat_name.contains("tire"):
			return true
	return false


func _on_car_body_stl_loaded(_mesh: Mesh, car_body: MeshInstance3D) -> void:
	_waiting_for_stl = false
	_apply_body_paint(car_body)


func _apply_car_file() -> void:
	var spec: Dictionary = _active_spec()
	if spec.is_empty() or not spec.get("errors", []).is_empty():
		if _previewing:
			return
		spec = _CarFile.load_path(GameState.current_car_file_path())
	var errors: Variant = spec.get("errors", [])
	if typeof(errors) == TYPE_ARRAY and not (errors as Array).is_empty():
		return
	var wheels: Variant = spec.get("wheels", {})
	var overlay := true
	if typeof(wheels) == TYPE_DICTIONARY:
		overlay = bool((wheels as Dictionary).get("overlay", true))
	var model: Variant = spec.get("model", {})
	if typeof(model) == TYPE_DICTIONARY:
		var model_dict: Dictionary = model
		var body := get_node_or_null("CarBody") as Node3D
		_apply_mount(body, str(model_dict.get("path", "")), model_dict, float(model_dict.get("height", 5.0)))
		if body != null:
			body.set("snap_to_ground", not overlay)
	if typeof(wheels) != TYPE_DICTIONARY:
		return
	var wheel_dict: Dictionary = wheels
	_set_overlay_wheels_visible(overlay)
	if not overlay:
		return
	wheel_scale = float(wheel_dict.get("scale", wheel_scale)) * _wheel_size()
	var mounts: Variant = wheel_dict.get("mounts", [])
	if typeof(mounts) != TYPE_ARRAY:
		return
	var wheel_path := str(wheel_dict.get("path", ""))
	var wheel_height := float(wheel_dict.get("height", 0.5))
	var tires := _tire_state(str(wheel_dict.get("part", "")))
	for item: Variant in mounts:
		if typeof(item) != TYPE_DICTIONARY:
			continue
		var mount: Dictionary = item
		var wheel := get_node_or_null(str(mount.get("node", ""))) as Node3D
		_apply_mount(wheel, wheel_path, mount, wheel_height)
		_fit_tire(wheel, tires)


func _set_overlay_wheels_visible(show: bool) -> void:
	for wname: String in ["WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight"]:
		var wheel := get_node_or_null(wname) as Node3D
		if wheel != null:
			wheel.visible = show


func _apply_mount(node: Node3D, model_path: String, mount: Dictionary, height: float) -> void:
	if node == null or node.get("stl_path") == null:
		return
	if not model_path.is_empty():
		node.set("stl_path", model_path)
	var pos: Variant = mount.get("position", null)
	if pos is Vector3:
		node.position = pos
	var rot: Variant = mount.get("rotation", null)
	if rot is Vector3:
		node.set("stl_rotation_degrees", rot)
	node.set("auto_scale_to_height", height)


func _reload_preview_models() -> void:
	_reload_mount(get_node_or_null("CarBody") as Node3D)
	if not _overlay_wheels_enabled():
		_set_overlay_wheels_visible(false)
		return
	for wname: String in ["WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight"]:
		_reload_mount(get_node_or_null(wname) as Node3D)


func _reload_mount(node: Node3D) -> void:
	if node == null or not node.has_method(&"load_model"):
		return
	for child in node.get_children():
		node.remove_child(child)
		child.free()
	if node is MeshInstance3D:
		(node as MeshInstance3D).mesh = null
	node.call(&"load_model")


func apply_equipped_wheels() -> void:
	if not _overlay_wheels_enabled():
		_set_overlay_wheels_visible(false)
		return
	if GameState.equipped_wheel_id == GameState.NO_WHEEL_ID:
		_set_overlay_wheels_visible(false)
		return
	apply_wheel_set(GameState.get_equipped_wheel())


func _overlay_wheels_enabled() -> bool:
	var wheels: Variant = _active_spec().get("wheels", {})
	if typeof(wheels) != TYPE_DICTIONARY:
		return true
	return bool((wheels as Dictionary).get("overlay", true))


func apply_wheel_set(wheel: Dictionary) -> void:
	if wheel.is_empty():
		return
	for wname: String in ["WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight"]:
		apply_wheel_to_mount(get_node_or_null(wname) as Node3D, wheel)


func apply_wheel_to_mount(mount: Node3D, wheel: Dictionary) -> void:
	if mount == null or wheel.is_empty():
		return
	var path := str(wheel.get("path", ""))
	if path.is_empty() or mount.get("stl_path") == null:
		return
	wheel_scale = float(wheel.get("scale", wheel_scale)) * _wheel_size()
	var height := float(wheel.get("height", 0.5))
	var changed := str(mount.get("stl_path")) != path
	mount.visible = true
	mount.set("stl_path", path)
	mount.set("auto_scale_to_height", height)
	if changed and mount.has_method(&"load_model"):
		for child in mount.get_children():
			mount.remove_child(child)
			child.free()
		if mount is MeshInstance3D:
			(mount as MeshInstance3D).mesh = null
		mount.call(&"load_model")
	if mount is MeshInstance3D:
		(mount as MeshInstance3D).scale = Vector3.ONE * wheel_scale
	var tires := _tire_state(str(wheel.get("id", "")))
	_fit_tire(mount, tires)


## The tire model for a set of wheels and whether it has tires on: a catalog car always
## does; the player's fitted set when the tire slot is filled; a set off the car when tires
## are shelved with it.
func _tire_state(wheel_id: String) -> Dictionary:
	var own := str(GameState.listing_by_id(GameState.WHEELS, wheel_id).get("tire_model", ""))
	var width := _NARROW if own.is_empty() and _narrow_wheels() else 1.0
	if _previewing:
		return {"model": own if not own.is_empty() else _TIRE_MODEL, "shown": true, "width": width}
	var tires: Dictionary
	if wheel_id == GameState.equipped_wheel_id:
		tires = GameState.slot_part(GameState.SLOT_TIRES)
	else:
		tires = GameState.listing_by_id(GameState.PARTS, GameState.shelved_wheel_tires_id(wheel_id))
	return {"model": own if not own.is_empty() else str(tires.get("model", _TIRE_MODEL)), "shown": not tires.is_empty(), "width": width}


## Puts a tire on a wheel node's model, shown or hidden. A hidden tire stays on, so the car
## sits at the same height and its wheels turn about the same axle with tires or without.
## A wheel model loaded later gets the tire when it arrives. `tires` is from `_tire_state()`,
## and its `width` goes on wheel and tire alike.
func _fit_tire(mount: Node3D, tires: Dictionary) -> void:
	if mount == null:
		return
	mount.set_meta(&"tires", tires)
	if not mount.has_meta(&"tire_watch") and mount.has_signal(&"stl_loaded"):
		mount.set_meta(&"tire_watch", true)
		mount.connect(&"stl_loaded", _on_wheel_model_loaded.bind(mount))
	var model := _wheel_model(mount)
	if model != null:
		_place_tire(model, tires)


func _on_wheel_model_loaded(model: Object, mount: Node3D) -> void:
	if model is Node3D and mount.has_meta(&"tires"):
		_place_tire(model as Node3D, mount.get_meta(&"tires"))


## The wheel model a wheel node loaded, or null before it has.
func _wheel_model(mount: Node3D) -> Node3D:
	for child in mount.get_children():
		if child is Node3D:
			return child as Node3D
	return null


## The tire goes under the wheel model, so it takes the model's turn onto the axle; both
## are real size and centered on the rim.
func _place_tire(model: Node3D, tires: Dictionary) -> void:
	var model_path := str(tires["model"])
	if not model.has_meta(&"full_width"):
		model.set_meta(&"full_width", model.basis)
	# The axle is the model's X.
	model.basis = (model.get_meta(&"full_width") as Basis) * Basis.from_scale(Vector3(float(tires["width"]), 1.0, 1.0))
	var tire := model.get_node_or_null(^"Tire") as Node3D
	if tire != null and str(tire.get_meta(&"model", "")) != model_path:
		model.remove_child(tire)
		tire.free()
		tire = null
	if tire == null:
		var scene := load(model_path) as PackedScene
		if scene == null:
			push_warning("[Tire] Failed to load: " + model_path)
			return
		tire = scene.instantiate() as Node3D
		tire.name = "Tire"
		tire.set_meta(&"model", model_path)
		model.add_child(tire)
	tire.visible = bool(tires["shown"])
	_paint_rim(model)


## Steel wheels came in the car's paint: the faces of a wheel model whose material is named
## RIM_PAINT take it.
func _paint_rim(model: Node3D) -> void:
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		if mesh_instance.mesh == null:
			continue
		for i in mesh_instance.mesh.get_surface_count():
			var mat := mesh_instance.mesh.surface_get_material(i) as StandardMaterial3D
			if mat == null or mat.resource_name != RIM_PAINT:
				continue
			var painted := mat.duplicate() as StandardMaterial3D
			var color := _active_paint_color()
			color.a = 1.0
			painted.albedo_color = color
			mesh_instance.set_surface_override_material(i, painted)


func _paint_rims() -> void:
	for wheel_name: String in WHEEL_NODES:
		var mount := get_node_or_null(wheel_name) as Node3D
		var model := _wheel_model(mount) if mount != null else null
		if model != null:
			_paint_rim(model)


## The car file's `wheels.size`: how much bigger than the part this car's wheels are drawn.
func _wheel_size() -> float:
	var wheels: Variant = _active_spec().get("wheels", {})
	if typeof(wheels) != TYPE_DICTIONARY:
		return 1.0
	return float((wheels as Dictionary).get("size", 1.0))


## Whether the car has no room for tires as wide as the others' (car file `wheels.narrow`).
func _narrow_wheels() -> bool:
	var wheels: Variant = _active_spec().get("wheels", {})
	return typeof(wheels) == TYPE_DICTIONARY and bool((wheels as Dictionary).get("narrow", false))


func _apply_wheel_scale() -> void:
	var wheel_names := ["WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight"]
	for wname: String in wheel_names:
		var wheel := get_node_or_null(wname) as MeshInstance3D
		if wheel != null:
			wheel.scale = Vector3.ONE * wheel_scale


func _apply_body_paint(car_body: MeshInstance3D) -> void:
	if body_paint == null:
		return
	var m := body_paint.duplicate()
	if m is StandardMaterial3D:
		(m as StandardMaterial3D).albedo_color.a = 1.0
		(m as StandardMaterial3D).transmission = 0.0
	car_body.material_override = m


## Runtime paint updates (e.g. from the garage spray pistol).
#func set_car_body_color(color: Color) -> void:
	#var car_body := get_node_or_null("CarBody") as MeshInstance3D
	#if car_body == null:
		#return
#
	## Build a material based on whatever is currently on the body.
	#var base := car_body.material_override
	#var mat: StandardMaterial3D
	#if base is StandardMaterial3D:
		#mat = (base as StandardMaterial3D).duplicate()
	#elif body_paint != null and body_paint is StandardMaterial3D:
		#mat = (body_paint as StandardMaterial3D).duplicate()
	#else:
		#mat = StandardMaterial3D.new()
		#mat.metallic = 0.4
		#mat.roughness = 0.35
#
	#var c := color
	#c.a = 1.0
	#mat.albedo_color = c
	#mat.transmission = 0.0
#
	#body_paint = mat
#
	## If the STL is already loaded, apply immediately; otherwise wait for it.
	#if car_body.mesh != null:
		#_apply_body_paint(car_body)
	#elif car_body.has_signal(&"stl_loaded") and not _waiting_for_stl:
		#_waiting_for_stl = true
		#car_body.connect(&"stl_loaded", Callable(self, "_on_car_body_stl_loaded").bind(car_body))

func set_car_body_color(new_color: Color) -> void:
	apply_roof()
	apply_plates()
	_paint_rims()
	if not _body_paintable():
		return
	var color := new_color
	color.a = 1.0
	var named_body := find_child("body", true, false)
	if named_body is MeshInstance3D and (named_body as MeshInstance3D).mesh != null:
		_paint_solid_mesh(named_body as MeshInstance3D, color)
		return
	var car_body := get_node_or_null("CarBody")
	if car_body != null:
		_paint_masked_meshes(car_body, color)


func _paint_solid_mesh(mesh_instance: MeshInstance3D, color: Color) -> void:
	var surface_count := mesh_instance.mesh.get_surface_count()
	for i in range(surface_count):
		var mat: Material = mesh_instance.get_surface_override_material(i)
		if mat == null:
			mat = mesh_instance.mesh.surface_get_material(i)
		if mat == null:
			mat = StandardMaterial3D.new()
		if mat is StandardMaterial3D and (_dither_cell() > 0.0 or _has_cove() or _active_paint_finish() != "gloss"):
			mesh_instance.set_surface_override_material(i, _shaded_solid_paint(mat as StandardMaterial3D, color, mesh_instance))
			continue
		var mat_copy := mat.duplicate()
		mesh_instance.set_surface_override_material(i, mat_copy)
		if mat_copy is StandardMaterial3D:
			(mat_copy as StandardMaterial3D).albedo_texture = null
			(mat_copy as StandardMaterial3D).albedo_color = color
		elif mat_copy is ShaderMaterial:
			if (mat_copy as ShaderMaterial).shader == _PaintShader:
				_set_paint_params(mat_copy as ShaderMaterial, color, mesh_instance)
			elif (mat_copy as ShaderMaterial).shader != null:
				(mat_copy as ShaderMaterial).set_shader_parameter("paint_color", color)
				(mat_copy as ShaderMaterial).set_shader_parameter("albedo_color", color)


## A solid-painted body (a mesh named "body") in a car whose file sets dither_cell or a
## cove: the paint shader over plain white instead of the model's texture, keeping its
## shine and normal map. Painting it again only changes the colors, in the ShaderMaterial
## branch.
func _shaded_solid_paint(std: StandardMaterial3D, color: Color, mesh_instance: MeshInstance3D) -> ShaderMaterial:
	if _white_texture == null:
		var img := Image.create(1, 1, false, Image.FORMAT_RGBA8)
		img.fill(Color.WHITE)
		_white_texture = ImageTexture.create_from_image(img)
	var shader_mat := ShaderMaterial.new()
	shader_mat.shader = _PaintShader
	shader_mat.set_shader_parameter("albedo_tex", _white_texture)
	shader_mat.set_shader_parameter("metallic", std.metallic)
	shader_mat.set_shader_parameter("roughness", std.roughness)
	if std.clearcoat_enabled:
		shader_mat.set_shader_parameter("clearcoat", std.clearcoat)
		shader_mat.set_shader_parameter("clearcoat_roughness", std.clearcoat_roughness)
	_set_paint_params(shader_mat, color, mesh_instance)
	if std.normal_enabled and std.normal_texture != null:
		shader_mat.set_shader_parameter("normal_tex", std.normal_texture)
		shader_mat.set_shader_parameter("use_normal", 1.0)
		shader_mat.set_shader_parameter("normal_scale", std.normal_scale)
	return shader_mat


## Everything car_paint_mask.gdshader takes from the car rather than the material: the
## body, cove and accent colors, the paint's finish, the dither, the cove's outline, and where the
## mesh sits in the car.
func _set_paint_params(shader_mat: ShaderMaterial, color: Color, mesh_instance: MeshInstance3D) -> void:
	shader_mat.set_shader_parameter("paint_color", color)
	var model: Variant = _active_spec().get("model", {})
	var finish: Variant = (model as Dictionary).get("paint", {}) if typeof(model) == TYPE_DICTIONARY else {}
	if typeof(finish) == TYPE_DICTIONARY:
		for key: Variant in (finish as Dictionary):
			shader_mat.set_shader_parameter(StringName(str(key)), float((finish as Dictionary)[key]))
	shader_mat.set_shader_parameter("dither_cell", _dither_cell())
	shader_mat.set_shader_parameter("car_from_mesh", Projection(_car_from_mesh(mesh_instance)))
	var cove := _cove()
	var outline: PackedVector2Array = cove.get("outline", PackedVector2Array())
	var cove_color := _active_cove_color()
	cove_color.a = 1.0 if cove_color.a > 0.5 else 0.0
	shader_mat.set_shader_parameter("cove_color", cove_color)
	shader_mat.set_shader_parameter("cove_count", outline.size())
	shader_mat.set_shader_parameter("cove_outline", outline)
	shader_mat.set_shader_parameter("cove_min_x", float(cove.get("min_x", 0.0)))
	shader_mat.set_shader_parameter("use_upholstery", 1.0 if typeof(model) == TYPE_DICTIONARY and bool((model as Dictionary).get("upholstery", false)) else 0.0)
	shader_mat.set_shader_parameter("use_accent", 0.0 if _accent().is_empty() else 1.0)
	shader_mat.set_shader_parameter("accent_color", _accent_color())
	shader_mat.set_shader_parameter("accent_finish", maxi(0, _CarFile.ACCENT_FINISHES.find(_active_accent_finish())))
	shader_mat.set_shader_parameter("paint_finish", maxi(0, _CarFile.PAINT_FINISHES.find(_active_paint_finish())))


func _cove() -> Dictionary:
	var model: Variant = _active_spec().get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return {}
	var cove: Variant = (model as Dictionary).get("cove", {})
	return cove if typeof(cove) == TYPE_DICTIONARY else {}


func _has_cove() -> bool:
	return not _cove().is_empty()


## The car file's model.accent (the C10's grille, bumpers and lettering): its paint
## until it is painted on its own.
func _accent() -> Dictionary:
	var model: Variant = _active_spec().get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return {}
	var accent: Variant = (model as Dictionary).get("accent", {})
	return accent if typeof(accent) == TYPE_DICTIONARY else {}


## The accent's paint: its own once it has been painted (the cove paint), else the car
## file's accent color.
func _accent_color() -> Color:
	var own := _active_cove_color()
	if own.a > 0.5:
		return Color(own.r, own.g, own.b, 1.0)
	var color: Variant = _accent().get("color", Color.WHITE)
	return color if color is Color else Color.WHITE


## A car file can set model.paintable to false, and then its own colors stay.
func _body_paintable() -> bool:
	var model: Variant = _active_spec().get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return true
	return bool((model as Dictionary).get("paintable", true))


func _is_dash_gauge(node: Node) -> bool:
	var n := String(node.name).to_lower()
	return n.begins_with("dash_") or n == "speedo_needle" or n == "tach_needle"


func _paint_masked_meshes(node: Node, color: Color) -> void:
	if _is_dash_gauge(node):
		return
	if node is MeshInstance3D:
		var mesh_instance := node as MeshInstance3D
		if mesh_instance.mesh != null and mesh_instance.visible and not _is_baked_wheel(mesh_instance):
			_paint_masked_mesh(mesh_instance, color)
	for child in node.get_children():
		_paint_masked_meshes(child, color)


func _paint_masked_mesh(mesh_instance: MeshInstance3D, color: Color) -> void:
	for i in range(mesh_instance.mesh.get_surface_count()):
		if _LicensePlate.is_plate_surface(mesh_instance, i):
			continue
		var mat: Material = mesh_instance.get_surface_override_material(i)
		if mat == null:
			mat = mesh_instance.mesh.surface_get_material(i)
		var tex: Texture2D = null
		if mat is ShaderMaterial:
			var existing := mat as ShaderMaterial
			var tagged: Variant = existing.get_shader_parameter("albedo_tex")
			if tagged is Texture2D:
				tex = tagged
			_set_paint_params(existing, color, mesh_instance)
			if tex != null:
				continue
		var orm: Texture2D = null
		var normal: Texture2D = null
		var normal_scale := 1.0
		if mat is StandardMaterial3D:
			var std := mat as StandardMaterial3D
			if std.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				continue
			tex = std.albedo_texture
			orm = std.metallic_texture
			if orm == null:
				orm = std.roughness_texture
			normal = std.normal_texture
			normal_scale = std.normal_scale
		if tex == null:
			if mat is StandardMaterial3D and _active_paint_finish() != "gloss":
				# A finish needs the paint shader, over plain white as on a solid body.
				mesh_instance.set_surface_override_material(i, _shaded_solid_paint(mat as StandardMaterial3D, color, mesh_instance))
			elif mat is StandardMaterial3D:
				var solid := (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
				solid.albedo_color = color
				mesh_instance.set_surface_override_material(i, solid)
			continue
		var shader_mat := ShaderMaterial.new()
		shader_mat.shader = _PaintShader
		shader_mat.set_shader_parameter("albedo_tex", tex)
		_set_paint_params(shader_mat, color, mesh_instance)
		if orm != null:
			shader_mat.set_shader_parameter("orm_tex", orm)
			shader_mat.set_shader_parameter("use_orm", 1.0)
		if normal != null:
			shader_mat.set_shader_parameter("normal_tex", normal)
			shader_mat.set_shader_parameter("use_normal", 1.0)
			shader_mat.set_shader_parameter("normal_scale", normal_scale)
		mesh_instance.set_surface_override_material(i, shader_mat)

## Sit wheel bottoms and the car body on the top of a horizontal floor mesh.
func align_wheels_to_floor(floor_mesh_instance: MeshInstance3D) -> void:
	if floor_mesh_instance == null or floor_mesh_instance.mesh == null:
		fit_parent_collision()
		_update_turn_signal_positions()
		return

	var faabb := floor_mesh_instance.get_aabb()
	var minp := faabb.position
	var maxp := faabb.position + faabb.size
	var floor_top_y := -INF
	for x: float in [minp.x, maxp.x]:
		for y: float in [minp.y, maxp.y]:
			for z: float in [minp.z, maxp.z]:
				var corner := Vector3(x, y, z)
				var world := floor_mesh_instance.global_transform * corner
				floor_top_y = maxf(floor_top_y, world.y)

	var wheel_names := ["WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight"]
	for wname: String in wheel_names:
		_snap_node_bottom_to_y(get_node_or_null(wname) as Node3D, floor_top_y)
	_snap_node_bottom_to_y(get_node_or_null("CarBody") as Node3D, floor_top_y + _ground_clearance())
	fit_parent_collision()
	_update_turn_signal_positions()


func set_turn_indicators(left_on: bool, right_on: bool) -> void:
	_turn_left_active = left_on
	_turn_right_active = right_on
	if not left_on and not right_on:
		_turn_blink_timer = 0.0
	_update_turn_signal_materials()


func _process(delta: float) -> void:
	if _turn_left_active or _turn_right_active:
		_turn_blink_timer += delta
		_update_turn_signal_materials()
	elif _turn_blink_timer != 0.0:
		_turn_blink_timer = 0.0
		_update_turn_signal_materials()


func _setup_turn_signals() -> void:
	if _turn_mat_left == null:
		_turn_mat_left = StandardMaterial3D.new()
		_turn_mat_left.albedo_color = TURN_SIGNAL_OFF_COLOR
		_turn_mat_left.emission_enabled = false
		_turn_mat_left.emission = TURN_SIGNAL_EMISSION
		_turn_mat_left.roughness = 0.2
	if _turn_mat_right == null:
		_turn_mat_right = StandardMaterial3D.new()
		_turn_mat_right.albedo_color = TURN_SIGNAL_OFF_COLOR
		_turn_mat_right.emission_enabled = false
		_turn_mat_right.emission = TURN_SIGNAL_EMISSION
		_turn_mat_right.roughness = 0.2

	_turn_lights.clear()
	var body: Node = get_node_or_null("CarBody")
	# Remove any old unused indicators that are not part of the model
	var old_signals: Node = body.get_node_or_null("TurnSignals") if body != null else null
	if old_signals != null:
		old_signals.free()
	var markers_used: int = 0

	# Bind to modeled indicator meshes:
	# "indicator_front_left", "indicator_front_right", "indicator_rear_left", "indicator_rear_right"
	if body != null:
		for sname: String in INDICATOR_NODE_MAP.keys():
			var marker_name: String = str(INDICATOR_NODE_MAP[sname])
			var marker_node: Node = body.find_child(marker_name, true, false)
			if marker_node != null:
				var is_left: bool = sname.ends_with("Left")
				var target_mat: StandardMaterial3D = _turn_mat_left if is_left else _turn_mat_right
				_apply_indicator_material(marker_node, target_mat)
				_turn_lights[sname] = marker_node
				markers_used += 1

	# Fallback: only if the model has no modeled indicator nodes at all
	if markers_used == 0 and body != null:
		_setup_fallback_turn_signals(body as Node3D)

	_update_turn_signal_materials()


func _apply_indicator_material(node: Node, mat: StandardMaterial3D) -> void:
	if node is MeshInstance3D and (node as MeshInstance3D).material_override != mat:
		(node as MeshInstance3D).material_override = mat
	for child: Node in node.get_children():
		if child is MeshInstance3D and (child as MeshInstance3D).material_override != mat:
			(child as MeshInstance3D).material_override = mat


## The boxes go under `CarBody`, in the body's space like the car file's plates, so the
## car file's `turn_signals` and `plates` positions mean the same there.
func _setup_fallback_turn_signals(body: Node3D) -> void:
	var root_signals := Node3D.new()
	root_signals.name = "TurnSignals"
	body.add_child(root_signals)

	var signal_names := ["FrontLeft", "FrontRight", "RearLeft", "RearRight"]
	var box := BoxMesh.new()
	box.size = Vector3(0.09, 0.05, 0.03)

	for sname: String in signal_names:
		var mi := MeshInstance3D.new()
		mi.name = sname
		mi.mesh = box
		var is_left: bool = sname.ends_with("Left")
		mi.material_override = _turn_mat_left if is_left else _turn_mat_right
		root_signals.add_child(mi)
		_turn_lights[sname] = mi

	_update_turn_signal_positions()


func _update_turn_signal_positions() -> void:
	var body := get_node_or_null("CarBody") as Node3D
	if body == null:
		return
	var root_signals := body.get_node_or_null("TurnSignals") as Node3D
	if root_signals == null:
		return
	var spec: Dictionary = _active_spec()
	var lamps: Dictionary = _fallback_lamp_positions(body, spec)
	for sname: String in lamps.keys():
		var mi := root_signals.get_node_or_null(sname) as MeshInstance3D
		if mi != null:
			mi.position = lamps[sname]


## Each lamp's place in the body's space, +X being the car's left: the car file's
## `turn_signals` where it gives one, otherwise a guess from the plates and wheels.
func _fallback_lamp_positions(body: Node3D, spec: Dictionary) -> Dictionary:
	var to_body: Transform3D = body.transform.affine_inverse()
	var fl := get_node_or_null("WheelFrontLeft") as Node3D
	var fr := get_node_or_null("WheelFrontRight") as Node3D
	var rl := get_node_or_null("WheelBackLeft") as Node3D

	var front := Vector3(0.78, 0.52, 2.45)
	var rear := Vector3(0.78, 0.56, -2.35)
	var front_plate: Variant = _spec_end_position(spec, "plates", "front")
	var rear_plate: Variant = _spec_end_position(spec, "plates", "rear")
	if front_plate is Vector3:
		front.y = (front_plate as Vector3).y + 0.05
		front.z = (front_plate as Vector3).z + 0.05
	if rear_plate is Vector3:
		rear.y = (rear_plate as Vector3).y + 0.05
		rear.z = (rear_plate as Vector3).z - 0.05
	if fl != null and fr != null:
		var fl_body: Vector3 = to_body * fl.position
		var fr_body: Vector3 = to_body * fr.position
		var half_track: float = absf(fl_body.x - fr_body.x) * 0.5 + 0.06
		front.x = half_track
		rear.x = half_track
		if not front_plate is Vector3:
			front.z = fl_body.z + 0.75
			front.y = fl_body.y + 0.15
	if rl != null and not rear_plate is Vector3:
		var rl_body: Vector3 = to_body * rl.position
		rear.z = rl_body.z - 0.85
		rear.y = rl_body.y + 0.2

	var mirror := Vector3(-1.0, 1.0, 1.0)
	var lamps: Dictionary = {
		"FrontLeft": front,
		"FrontRight": front * mirror,
		"RearLeft": rear,
		"RearRight": rear * mirror,
	}
	var signals: Variant = spec.get("turn_signals", {})
	if typeof(signals) == TYPE_DICTIONARY:
		for end: String in ["front", "rear"]:
			var given: Variant = (signals as Dictionary).get(end, null)
			if typeof(given) != TYPE_DICTIONARY:
				continue
			var prefix := "Front" if end == "front" else "Rear"
			lamps[prefix + "Left"] = (given as Dictionary).get("position", lamps[prefix + "Left"])
			lamps[prefix + "Right"] = (given as Dictionary).get("right", lamps[prefix + "Right"])
	return lamps


## The `position` the spec's `block` gives for `end` (front or rear), or null.
func _spec_end_position(spec: Dictionary, block: String, end: String) -> Variant:
	var ends: Variant = spec.get(block, {})
	if typeof(ends) != TYPE_DICTIONARY:
		return null
	var item: Variant = (ends as Dictionary).get(end, null)
	if typeof(item) != TYPE_DICTIONARY:
		return null
	return (item as Dictionary).get("position", null)


func _update_turn_signal_materials() -> void:
	if _turn_mat_left == null or _turn_mat_right == null:
		return
	var blink_phase: bool = fmod(_turn_blink_timer, 0.5) < 0.28
	var left_lit: bool = _turn_left_active and blink_phase
	var right_lit: bool = _turn_right_active and blink_phase

	_turn_mat_left.albedo_color = TURN_SIGNAL_ON_COLOR if left_lit else TURN_SIGNAL_OFF_COLOR
	_turn_mat_left.emission_enabled = left_lit
	_turn_mat_left.emission_energy_multiplier = 3.5 if left_lit else 0.0

	_turn_mat_right.albedo_color = TURN_SIGNAL_ON_COLOR if right_lit else TURN_SIGNAL_OFF_COLOR
	_turn_mat_right.emission_enabled = right_lit
	_turn_mat_right.emission_energy_multiplier = 3.5 if right_lit else 0.0
	# Lamps with lenses in the model show them until they flash.
	if bool((_active_spec().get("turn_signals", {}) as Dictionary).get("lit_only", false)):
		for sname: String in _turn_lights:
			var is_left := sname.ends_with("Left")
			var lit := left_lit if is_left else right_lit
			var mat := _turn_mat_left if is_left else _turn_mat_right
			_apply_indicator_material(_turn_lights[sname] as Node, mat if lit else null)



func _ground_clearance() -> float:
	var model: Variant = _active_spec().get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return 0.0
	return float((model as Dictionary).get("ground_clearance", 0.0))


## Takes a body mesh's own coordinates to the car's: meters, Y up, as CarBody holds the model.
## The paint's dither squares and shades are laid out in these, so a model's units and
## up axis (Z in Sketchfab exports) don't change them.
func _car_from_mesh(mesh_instance: MeshInstance3D) -> Transform3D:
	var body := get_node_or_null("CarBody")
	var xf := Transform3D.IDENTITY
	var node: Node = mesh_instance
	while node != null and node != body and node != self:
		if node is Node3D:
			xf = (node as Node3D).transform * xf
		node = node.get_parent()
	return xf


## The size of the paint's dither squares in meters (car_paint_mask.gdshader), 0 for none.
func _dither_cell() -> float:
	var model: Variant = _active_spec().get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return 0.0
	return float((model as Dictionary).get("dither_cell", 0.0))


func _snap_node_bottom_to_y(node: Node3D, floor_top_y: float) -> void:
	if node == null:
		return
	var bottom_y := _mesh_bottom_y(node)
	if bottom_y == INF:
		return
	var delta := floor_top_y - bottom_y
	if absf(delta) > 0.0001:
		var gp := node.global_position
		gp.y += delta
		node.global_position = gp


## Size the parent car's box to the visible body. The bottom stays clear of the road.
func fit_parent_collision() -> void:
	var body := get_parent() as Node3D
	if body == null or not is_inside_tree():
		return
	var shape_node := body.get_node_or_null("CollisionShape3D") as CollisionShape3D
	if shape_node == null:
		return
	force_update_transform()
	var bounds := _collect_mesh_bounds(self, body.global_transform.affine_inverse())
	if bounds.size.length_squared() < 0.01:
		return
	const BOTTOM_LIFT_M := 0.08
	if bounds.size.y > BOTTOM_LIFT_M + 0.4:
		bounds.position.y += BOTTOM_LIFT_M
		bounds.size.y -= BOTTOM_LIFT_M
	var box := BoxShape3D.new()
	box.size = bounds.size
	shape_node.shape = box
	shape_node.position = bounds.get_center()
	shape_node.rotation = Vector3.ZERO


func _collect_mesh_bounds(node: Node, to_space: Transform3D) -> AABB:
	if node is Node3D and not (node as Node3D).is_visible_in_tree():
		return AABB()
	var merged := AABB()
	var started := false
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			merged = _aabb_in_space(to_space * mi.global_transform, mi.mesh.get_aabb())
			started = true
	for child in node.get_children():
		var child_bounds := _collect_mesh_bounds(child, to_space)
		if child_bounds.size == Vector3.ZERO:
			continue
		if not started:
			merged = child_bounds
			started = true
		else:
			merged = merged.merge(child_bounds)
	return merged


func _aabb_in_space(xf: Transform3D, local: AABB) -> AABB:
	var mins := Vector3(INF, INF, INF)
	var maxs := Vector3(-INF, -INF, -INF)
	var origin := local.position
	var extent := local.size
	for i in 8:
		var corner := origin
		if (i & 1) != 0:
			corner.x += extent.x
		if (i & 2) != 0:
			corner.y += extent.y
		if (i & 4) != 0:
			corner.z += extent.z
		var point := xf * corner
		mins = mins.min(point)
		maxs = maxs.max(point)
	return AABB(mins, maxs - mins)


func _mesh_bottom_y(node: Node3D) -> float:
	var bottom_y := INF
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		var aabb := (node as MeshInstance3D).get_aabb()
		var wmin := aabb.position
		var wmax := wmin + aabb.size
		for wx: float in [wmin.x, wmax.x]:
			for wy: float in [wmin.y, wmax.y]:
				for wz: float in [wmin.z, wmax.z]:
					var world := node.global_transform * Vector3(wx, wy, wz)
					bottom_y = minf(bottom_y, world.y)
	for child in node.get_children():
		if child is Node3D:
			bottom_y = minf(bottom_y, _mesh_bottom_y(child as Node3D))
	return bottom_y
