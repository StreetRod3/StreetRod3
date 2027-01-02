extends Node3D

## The engine bay of a car whose file has an `engine_bay`, for the hood screen: the car's own
## model, its hood up, with the finished bay in place of the plain one it has with the hood
## shut. Built to stand round an engine as the hood screen has it: the nose to -X and the
## driver's side to +Z.

const _CarScene := preload("res://scenes/car_vehicle_visual.tscn")
## How far round the engine the bay hides bolts and stops clicks, in meters.
const SOLID_REACH := 1.1

var car: Node3D
## The open hood and, when an engine brings none of its own, the coil on the cowl.
var hood: Node3D
var coil: Node3D
var _bay: Dictionary = {}
var _wants_coil: bool = false
var _hood_up: bool = true


## Whether the player's car, or the rival's in `peek` (GameState.hood_peek), has a bay of its
## own, and if so which.
static func bay_of(peek: Dictionary) -> Dictionary:
	var spec: Dictionary = GameState.car_spec
	if not peek.is_empty():
		var path := str(peek.get("car_file", ""))
		spec = CarFile.load_path(path) if not path.is_empty() else {}
	return spec.get("engine_bay", {})


## How an engine stands in the bay: leaning back, turned about `at`.
static func engine_basis(bay: Dictionary) -> Basis:
	return Basis(Vector3.BACK, -deg_to_rad(float(bay.get("lean", 0.0))))


## Builds the car round an engine whose middle is at `at`. False when its model is missing.
func build(at: Vector3, peek: Dictionary) -> bool:
	_bay = bay_of(peek)
	car = _CarScene.instantiate() as Node3D
	if not peek.is_empty():
		var path := str(peek.get("car_file", ""))
		car.set(&"preview_plate", str(peek.get("plate", "")))
		var paint: Color = peek.get("color", Color.WHITE)
		if not bool(car.call(&"prepare_preview", path, paint, peek.get("accent", GameState.NO_COVE_PAINT), GameState.bumper_ends(peek.get("bumpers_off", [])), bool(peek.get("hardtop_off", false)))):
			push_warning("Rival car failed to load: %s" % path)
			car.free()
			car = null
			return false
	add_child(car)
	rotation.y = -PI * 0.5
	position = at - basis * (_bay["engine"] as Vector3)
	if not _open():
		var body := car.get_node_or_null("CarBody")
		if body != null and body.has_signal(&"stl_loaded"):
			body.connect(&"stl_loaded", func(_loaded: Variant) -> void: _open())
	return true


func _open() -> bool:
	if not bool(car.call(&"open_engine_bay")):
		return false
	hood = car.find_child(str(_bay["hood"]), true, false) as Node3D
	coil = car.find_child(str(_bay["coil"]), true, false) as Node3D
	show_coil(_wants_coil)
	show_hood(_hood_up)
	return true


func show_coil(on: bool) -> void:
	_wants_coil = on
	if coil != null:
		coil.visible = on


func show_hood(on: bool) -> void:
	_hood_up = on
	if hood != null:
		hood.visible = on


## Whether `point` is under the open hood, or beside or ahead of it and lower than it.
func under_hood(point: Vector3) -> bool:
	var plane: Plane = _bay["hood_plane"]
	return plane.is_point_over(to_local(point))


## The bay's triangles near the engine in world space, for what it hides. The hood is not
## among them, as it is never in the way.
func solid_faces(middle: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	if car == null:
		return out
	var near := AABB(middle - Vector3.ONE * SOLID_REACH, Vector3.ONE * SOLID_REACH * 2.0)
	for node in find_children("*", "MeshInstance3D", true, false):
		var m := node as MeshInstance3D
		if m.mesh == null or not m.is_visible_in_tree() or hood != null and (m == hood or hood.is_ancestor_of(m)):
			continue
		if not near.intersects(m.global_transform * m.get_aabb()):
			continue
		var faces := m.global_transform * m.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			if near.has_point(faces[i]) or near.has_point(faces[i + 1]) or near.has_point(faces[i + 2]):
				out.append(faces[i])
				out.append(faces[i + 1])
				out.append(faces[i + 2])
	return out
