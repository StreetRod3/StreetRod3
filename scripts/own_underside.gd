extends Node3D

## The underside of a car whose file has an `underside`, for the screen under the car: the
## car's own model on its wheels, with the finer underside in place of the plain one, and its
## bay, hood down, round the engine. What can be changed there is taken out of the model and
## handed out piece by piece (`take()`). Stands as that screen has a car: the nose to -X and
## the driver's side to +Z.

const _CarScene := preload("res://scenes/car_vehicle_visual.tscn")
const _FrontBay := preload("res://scripts/front_bay.gd")

var car: Node3D
var _under: Dictionary = {}
var _bay: Dictionary = {}
## The pieces that come off, by node name: their mesh.
var _pieces := {}


## Builds the car with its back axle at `axle`. False when a model of its is missing.
func build(axle: Vector3) -> bool:
	_under = GameState.car_spec.get("underside", {})
	_bay = GameState.car_spec.get("engine_bay", {})
	if _under.is_empty() or _bay.is_empty():
		return false
	for path: String in [_under["model"], _bay["model"]]:
		var packed := load(path) as PackedScene
		if packed == null:
			push_warning("Underside model missing: %s" % path)
			return false
		var model := packed.instantiate()
		for name in _names():
			var node := model.find_child(name, true, false) as MeshInstance3D
			if node != null:
				_pieces[name] = node.mesh
		model.free()
	var at := Vector3.ZERO
	for mount: Dictionary in (GameState.car_spec.get("wheels", {}) as Dictionary).get("mounts", []):
		if str(mount.get("node", "")).begins_with("WheelBack"):
			at = Vector3(0.0, (mount["position"] as Vector3).y, (mount["position"] as Vector3).z)
	rotation.y = -PI * 0.5
	position = axle - basis * at
	car = _CarScene.instantiate() as Node3D
	add_child(car)
	if not _open():
		var body := car.get_node_or_null("CarBody")
		if body != null and body.has_signal(&"stl_loaded"):
			body.connect(&"stl_loaded", func(_loaded: Variant) -> void: _open())
	return true


func _names() -> Array[String]:
	var out: Array[String] = []
	for slot: String in ["springs", "shocks", "rear_end", "rear_cover", "driveshaft"]:
		out.append_array(_under[slot])
	return out


func _open() -> bool:
	if not bool(car.call(&"open_engine_bay")) or not bool(car.call(&"open_underside")):
		return false
	var off := _names()
	off.append_array([str(_bay["hood"]), str(_bay["coil"])])
	for name in off:
		var node := car.find_child(name, true, false) as Node3D if not name.is_empty() else null
		if node != null:
			node.visible = false
	# The hood is down.
	for name: String in _bay["shut"]:
		(car.find_child(name, true, false) as Node3D).visible = true
	return true


## A point of the car file's, in the scene. With `side`, its x is how far out it is on the
## scene's -Z or +Z side.
func point(p: Vector3, side: float = 1.0) -> Vector3:
	return transform * Vector3(p.x * side, p.y, p.z)


## Where the front length of the driveshaft ends at the back, in the body's space.
func bearing() -> Vector3:
	return _under["bearing"]


## The points of `key`, the way a pipe runs, on `side`.
func route(key: String, side: float) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for p: Vector3 in _under[key]:
		out.append(point(p, side))
	return out


## Where the engine's own space is, stood up at `scale` and leaning as it does in the bay.
func engine_xform(scale: float) -> Transform3D:
	var up := Basis(Vector3.RIGHT, -PI * 0.5).scaled(Vector3.ONE * scale)
	return Transform3D(_FrontBay.engine_basis(_bay) * up, point(_bay["engine"]))


## How a muffler drawn level round `drawn` hangs on `side`: climbing to the back.
func muffler_xform(drawn: Vector3, side: float) -> Transform3D:
	var climb := Basis(Vector3.BACK, deg_to_rad(float(_under["muffler_climb"])))
	return Transform3D(climb, point(_under["muffler"], side)) * Transform3D(Basis(), -drawn)


## The pieces of `slot` as new nodes under `rig`, in `mat` when there is one.
func take(rig: Node3D, slot: String, mat: Material = null) -> void:
	for name: String in _under[slot]:
		if not _pieces.has(name):
			push_warning("No %s in the underside" % name)
			continue
		var node := MeshInstance3D.new()
		node.mesh = _pieces[name]
		node.material_override = mat
		node.transform = transform
		rig.add_child(node)


## The front length of the driveshaft, drawn from the three-speed back to its bearing, as long
## as it is from `joint` in the scene.
func take_driveshaft(rig: Node3D, joint: Vector3) -> void:
	var first := rig.get_child_count()
	take(rig, "driveshaft")
	var drawn := (_under["joint"] as Vector3) - bearing()
	var off := transform.affine_inverse() * joint - (_under["joint"] as Vector3)
	# Every point goes along with the joint by as much of the way as it is up the shaft.
	var share := drawn / drawn.length_squared()
	var reach := Basis(Vector3.RIGHT + off * share.x, Vector3.UP + off * share.y, Vector3.BACK + off * share.z)
	for i in range(first, rig.get_child_count()):
		(rig.get_child(i) as Node3D).transform = transform * Transform3D(reach, -off * share.dot(bearing()))


## The corners of every triangle of each piece of `slot`, in the scene.
func shapes(slot: String) -> Array[PackedVector3Array]:
	var out: Array[PackedVector3Array] = []
	for name: String in _under[slot]:
		if _pieces.has(name):
			out.append(transform * (_pieces[name] as Mesh).get_faces())
	return out
