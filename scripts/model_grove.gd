extends "res://scripts/tree_grove.gd"

## Every model tree of one kind in a scene (scenery_models.gd), snapped like the drawn trees
## (tree_grove.gd, whose falling, landing and log it shares): a car that hits a trunk slower than
## its snap speed is stopped by it, and at that speed or more the trunk breaks, a stump stays and
## the tree falls the way the car was going and lies as a log. How fast a trunk snaps goes by how
## thick it is, between the drawn bare tree's and big tree's.

## Trunk radius, in meters, at which a tree snaps like the drawn bare tree, and like the drawn big
## tree. Between them the speed and cost go in a straight line.
const _THIN_M := 0.1
const _THICK_M := 0.4

var _model: Mesh
var _stump_mesh: CylinderMesh
var _snap_mps := 9.0
var _cost_mps := 5.5
## The trunk's middle in the model's own frame, at the ground.
var _trunk_at := Vector3.ZERO
## How high the trunk's hit cylinder reaches.
var _trunk_h := 3.0
## How far out the crown reaches round the trunk, and how high its middle is.
var _crown_r := 2.0
var _crown_y := 4.0


## `trunk` is the catalog's [radius, height, x, z], `box` its bounds, `bark` the material the
## stump takes.
func setup_model(
	tree_kind: String,
	model: Mesh,
	plants: Array[Transform3D],
	trunk: Array,
	box: Array,
	bark: Material,
	shadows: bool
) -> void:
	kind = tree_kind
	_model = model
	_plants = plants
	_trunk_radius = float(trunk[0])
	_trunk_at = Vector3(float(trunk[2]), 0.0, float(trunk[3]))
	_trunk_h = float(trunk[1])
	_height = float(box[4])
	_crown_r = maxf(float(box[3]) - float(box[0]), float(box[5]) - float(box[2])) * 0.5
	_crown_y = maxf(_height - _crown_r, _height * 0.5)
	var t := clampf((_trunk_radius - _THIN_M) / (_THICK_M - _THIN_M), 0.0, 1.0)
	_snap_mps = lerpf(float(SNAP_MPS["bare_tree"]), float(SNAP_MPS["big_tree"]), t)
	_cost_mps = lerpf(float(SNAP_COST_MPS["bare_tree"]), float(SNAP_COST_MPS["big_tree"]), t)
	_stump_mesh = CylinderMesh.new()
	_stump_mesh.top_radius = _trunk_radius * 0.9
	_stump_mesh.bottom_radius = _trunk_radius
	_stump_mesh.height = STUMP_M
	_stump_mesh.radial_segments = 8
	_stump_mesh.rings = 1
	_stump_mesh.material = bark
	_broken.resize(plants.size())
	_broken.fill(0)
	_trunks = _multimesh(kind, model, GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, false)
	_trunks.instance_count = plants.size()
	for i in plants.size():
		_trunks.set_instance_transform(i, plants[i])
		_bodies.append(_model_trunk_body(i))
	set_physics_process(false)


func try_break(index: int, into: float, travel: Vector3, car: PhysicsBody3D) -> float:
	if index < 0 or index >= _plants.size() or _broken[index] == 1:
		return -1.0
	if into < _snap_mps:
		return -1.0
	_break(index, into, travel, car)
	return _cost_mps


func _break(index: int, into: float, travel: Vector3, car: PhysicsBody3D) -> void:
	_broken[index] = 1
	var body := _bodies[index]
	body.collision_layer = 0
	body.queue_free()
	var plant := _plants[index]
	_trunks.set_instance_transform(index, Transform3D(Basis.from_scale(Vector3.ZERO), plant.origin))
	var foot := plant * _trunk_at
	var stump := MeshInstance3D.new()
	stump.name = "Stump%d" % index
	stump.mesh = _stump_mesh
	stump.position = foot + Vector3.UP * STUMP_M * 0.5
	add_child(stump)
	# The tree tips about the top of the stump; what of it is below that swings out behind.
	var pivot := foot + Vector3.UP * STUMP_M
	var fall := Node3D.new()
	fall.name = "Falling%d" % index
	fall.position = pivot
	add_child(fall)
	var tree := MeshInstance3D.new()
	tree.mesh = _model
	tree.transform = Transform3D(plant.basis, plant.origin - pivot)
	fall.add_child(tree)
	var flat := Vector3(travel.x, 0.0, travel.z)
	if flat.length_squared() < 0.0001:
		flat = Vector3.FORWARD
	flat = flat.normalized()
	_falls.append({
		"node": fall,
		"axis": Vector3.UP.cross(flat).normalized(),
		"angle": 0.0,
		"rate": clampf(into * _TIP_PER_MPS, _TIP_MIN, _TIP_MAX),
		"end": _rest_angle(1.0, STUMP_M),
		"length": _height - STUMP_M,
		"radius": _trunk_radius * 0.85,
		"bounced": false,
		"car": weakref(car) if car != null else null,
	})
	_play(fall, 1.0)
	set_physics_process(true)


## How far the tree tips before its crown, taken as round, touches the ground.
func _rest_angle(_size: float, stump_h: float) -> float:
	var reach := _crown_y - stump_h
	if reach <= 0.0:
		return PI * 0.5
	var c := clampf((_crown_r * 0.85 - STUMP_M) / reach, 0.0, 1.0)
	return clampf(acos(c), 0.6, PI * 0.5)


func _model_trunk_body(index: int) -> StaticBody3D:
	var plant := _plants[index]
	var body := StaticBody3D.new()
	body.name = "Trunk%d" % index
	body.collision_layer = 1
	body.collision_mask = 0
	body.set_meta(&"track_obstacle", true)
	body.set_meta(&"tree_index", index)
	body.position = plant * _trunk_at + Vector3.UP * _trunk_h * 0.5
	var shape := CollisionShape3D.new()
	var cylinder := CylinderShape3D.new()
	cylinder.radius = _trunk_radius
	cylinder.height = _trunk_h
	shape.shape = cylinder
	body.add_child(shape)
	add_child(body)
	return body
