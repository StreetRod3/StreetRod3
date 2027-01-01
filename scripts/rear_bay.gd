extends Node3D

## The back of a rear-engine car on the hood screen: the car's own model with the lid over
## the engine open, and what that model does not have round the engine, the firewall behind
## the back seat and the tin between the cylinders and the wheel tubs (a model whose car file
## names its `tin` has both). Built to
## stand round an engine as the hood screen has it: the crank `crank_y` up, the flywheel's
## flange at `_Transaxle.FACE_MM`, the car's nose to +X and its left to -Z.

const _CarScene := preload("res://scenes/car_vehicle_visual.tscn")
const _Transaxle := preload("res://scripts/transaxle.gd")

## The bay's own sheet metal is in the body model's space (`tools/beetle_to_glb.py`): +X the
## car's left, +Z its nose. Each outline is the left half, mirrored for the right.
const FIREWALL_Z := -1.2
## Up the wheel tub, out along its top and in under the shelf behind the back seat, and at
## the bottom round the transaxle's bell.
const FIREWALL: Array[Vector2] = [
	Vector2(0.0, 0.328), Vector2(0.063, 0.315), Vector2(0.117, 0.28), Vector2(0.152, 0.226), Vector2(0.165, 0.185),
	Vector2(0.437, 0.185), Vector2(0.441, 0.39), Vector2(0.447, 0.48), Vector2(0.47, 0.532), Vector2(0.52, 0.545),
	Vector2(0.575, 0.56), Vector2(0.572, 0.63), Vector2(0.562, 0.685), Vector2(0.543, 0.75), Vector2(0.543, 0.775), Vector2(0.0, 0.775)]
const TIN_Y := 0.185
## The floor of a car with an underside of its own, where a stand goes.
const UNDER_FLOOR := 0.13
## The tin beside the cylinders, back to front: Z, and its inner and outer edges, the inner
## one along the engine's own tin and the outer one along the wheel tub. The real car's goes
## on round behind the engine; that is left out, as it hides the crankcase, the bottom of the
## crank pulley and the muffler.
const SIDE_TIN: Array[Vector3] = [
	Vector3(-1.519, 0.328, 0.421), Vector3(-1.45, 0.328, 0.421), Vector3(-1.35, 0.328, 0.426), Vector3(-1.247, 0.328, 0.433),
	Vector3(-1.246, 0.17, 0.433), Vector3(-1.2, 0.17, 0.437)]

var car: Node3D
## The tin comes off the car with the engine.
var tin: Node3D
var _tin_rest := Transform3D.IDENTITY
## The back axle in the car's space.
var _axle := Vector3.ZERO
var _under_body: bool = false


## Builds the player's car, or the rival's in `peek` (GameState.hood_peek), and moves this
## node to where the engine is in its place.
func build(crank_y: float, peek: Dictionary) -> void:
	car = _CarScene.instantiate() as Node3D
	var spec := GameState.car_spec
	if not peek.is_empty():
		var path := str(peek.get("car_file", ""))
		car.set(&"preview_plate", str(peek.get("plate", "")))
		var paint: Color = peek.get("color", Color.WHITE)
		if not bool(car.call(&"prepare_preview", path, paint, peek.get("accent", GameState.NO_COVE_PAINT), GameState.bumper_ends(peek.get("bumpers_off", [])), bool(peek.get("hardtop_off", false)))):
			push_warning("Rival car failed to load: %s" % path)
			car.free()
			car = null
			return
		spec = CarFile.load_path(path)
	add_child(car)
	# The nose is +Z in the car's space.
	rotation.y = PI * 0.5
	_axle = _back_axle(spec)
	_under_body = bool(spec.get("under_body", false))
	position = Vector3(_Transaxle.FACE_MM * 0.001, crank_y, 0.0) + _Transaxle.AXLE - basis * _axle
	if not bool(car.call(&"open_engine_lid")):
		var body := car.get_node_or_null("CarBody")
		if body != null and body.has_signal(&"stl_loaded"):
			body.connect(&"stl_loaded", func(_loaded: Variant) -> void: car.call(&"open_engine_lid"))
	var own := str((spec.get("engine_lid", {}) as Dictionary).get("tin", ""))
	if own.is_empty():
		_build_metal()
	else:
		tin = car.find_child(own, true, false) as Node3D
	if tin != null:
		_tin_rest = tin.transform


## The middle of the back axle in the car's space.
static func _back_axle(spec: Dictionary) -> Vector3:
	var at := Vector3.ZERO
	var count := 0
	for mount: Dictionary in (spec.get("wheels", {}) as Dictionary).get("mounts", []):
		if str(mount.get("node", "")).begins_with("WheelBack"):
			at += mount["position"]
			count += 1
	return at / float(maxi(count, 1))


## The tops of the stands the car is up on: the ends of the torsion bars' tube at the back,
## and the front axle's.
func stand_points() -> Array[Vector3]:
	var out: Array[Vector3] = []
	if car == null:
		return out
	for side: float in [-1.0, 1.0]:
		if _under_body:
			out.append(global_transform * Vector3(0.36 * side, _axle.y - 0.04, _axle.z + 0.406))
			out.append(global_transform * Vector3(0.5 * side, UNDER_FLOOR, _axle.z + 1.7))
			continue
		out.append(global_transform * Vector3(0.43 * side, 0.3, -0.85))
		out.append(global_transform * Vector3(0.3 * side, 0.22, 1.28))
	return out


## Puts the tin `offset` meters from its place on the car, in world space.
func place_tin(offset: Vector3) -> void:
	tin.position = _tin_rest.origin + global_transform.basis.inverse() * offset


func _body_origin() -> Vector3:
	return (car.get_node("CarBody") as Node3D).position


func _build_metal() -> void:
	var board := StandardMaterial3D.new()
	board.albedo_color = Color(0.055, 0.05, 0.045)
	board.roughness = 0.95
	board.cull_mode = BaseMaterial3D.CULL_DISABLED
	var black := StandardMaterial3D.new()
	black.albedo_color = Color(0.03, 0.03, 0.032)
	black.metallic = 0.2
	black.roughness = 0.6
	black.cull_mode = BaseMaterial3D.CULL_DISABLED
	var metal := Node3D.new()
	metal.position = _body_origin()
	add_child(metal)
	var outline := PackedVector2Array(FIREWALL)
	for i in range(FIREWALL.size() - 2, 0, -1):
		outline.append(Vector2(-FIREWALL[i].x, FIREWALL[i].y))
	var wall: Array[Vector3] = []
	for i in Geometry2D.triangulate_polygon(outline):
		wall.append(Vector3(outline[i].x, outline[i].y, FIREWALL_Z))
	_sheet(metal, wall, board, Vector3.FORWARD)
	tin = Node3D.new()
	tin.position = metal.position
	add_child(tin)
	var sheet: Array[Vector3] = []
	for side: float in [-1.0, 1.0]:
		for i in SIDE_TIN.size() - 1:
			var a := SIDE_TIN[i]
			var b := SIDE_TIN[i + 1]
			_quad(sheet, Vector3(a.y * side, TIN_Y, a.x), Vector3(a.z * side, TIN_Y, a.x), Vector3(b.y * side, TIN_Y, b.x), Vector3(b.z * side, TIN_Y, b.x))
	_sheet(tin, sheet, black, Vector3.UP)


static func _quad(out: Array[Vector3], a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	out.append_array([a, b, c, c, b, d])


## A sheet of triangles, lit as if it all faced `normal`.
static func _sheet(parent: Node3D, corners: Array[Vector3], mat: Material, normal: Vector3) -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(0, corners.size(), 3):
		var face := (corners[i + 1] - corners[i]).cross(corners[i + 2] - corners[i])
		if face.length_squared() < 1e-12:
			continue
		var order: Array[int] = [i, i + 1, i + 2]
		# Godot's front faces wind clockwise.
		if face.dot(normal) > 0.0:
			order = [i, i + 2, i + 1]
		for k in order:
			tool.set_normal(normal)
			tool.add_vertex(corners[k])
	var mi := MeshInstance3D.new()
	mi.mesh = tool.commit()
	mi.material_override = mat
	parent.add_child(mi)


## The triangles of the back of the car in world space, for what the body hides.
func solid_faces() -> PackedVector3Array:
	var out := PackedVector3Array()
	if car == null:
		return out
	var limit := global_transform.origin.x + _axle.z + 0.2
	for node in find_children("*", "MeshInstance3D", true, false):
		var m := node as MeshInstance3D
		if m.mesh == null or not m.is_visible_in_tree():
			continue
		var faces := m.global_transform * m.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			if minf(faces[i].x, minf(faces[i + 1].x, faces[i + 2].x)) < limit:
				out.append(faces[i])
				out.append(faces[i + 1])
				out.append(faces[i + 2])
	return out
