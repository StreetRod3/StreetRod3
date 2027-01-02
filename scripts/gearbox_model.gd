extends RefCounted

## A gearbox with a model of its own (`model` in the parts register), for the under-car and
## transmission screens and the parts' photographs. The rest are built from primitives there.
## So far they are the Studebaker three-speed, from `tools/make_stude_trans.py`, and its
## Automatic Drive, from `tools/make_stude_auto.py`. `measure_of()` has the points on each.
##
## What `build()` returns has its origin on the crank line at the engine's flange, in meters,
## as a transaxle's has: +X toward the car's back, +Y up, the car's left at +Z.

const ENGINE_SCALE := 0.22
const CRANK_Z := -0.36
## The housing's front face, in the model's inches behind the block's middle.
const FACE_IN := 10.72
## The two bolts on the housing's left that the transmission screen turns, at their heads' seats.
const BOLTS: Array[Vector3] = [Vector3(0.0127, 0.1524, 0.1168), Vector3(0.0127, 0.0813, 0.1664)]
const BOLT_HOLE_R := 0.0065
## The pad under the back of the housing, how far below it the top of the frame's member is that
## the mount stands on, and how far back the engine leans in the car the mount is square to.
const PAD := Vector3(0.1354, -0.1003, 0.0)
const MOUNT_TALL := 0.092
const MOUNT_LEAN := 8.846

## What the model's bodies start with, for leaving some out.
const MOUNT: Array[String] = ["mount"]
const TURNED_BOLTS: Array[String] = ["clutch_housing_turned_bolts", "converter_housing_turned_bolts"]


## Where things are on one of the models.
class Measure:
	## The middle of the driveshaft's joint in the output yoke.
	var joint: Vector3
	## Under the case where a jack takes it: back far enough for the cradle to come up behind
	## the frame's crossmember.
	var jack_seat: Vector3
	## The member's raised ends that a mount at each side stands on: points from its level middle
	## outward, each how far out and how far up. Empty for a mount in the middle.
	var member_ends: Array[Vector2] = []


static func measure_of(box: Dictionary) -> Measure:
	var out := Measure.new()
	if bool(box.get("automatic", false)):
		out.joint = Vector3(0.5801, 0.0, 0.0)
		out.jack_seat = Vector3(0.325, -0.184, 0.0)
		out.member_ends = [Vector2(0.1346, 0.0), Vector2(0.1829, 0.0229), Vector2(0.2388, 0.0406), Vector2(0.2896, 0.066), Vector2(0.43, 0.066)]
	else:
		out.joint = Vector3(0.4877, 0.0, 0.0)
		out.jack_seat = Vector3(0.365, -0.1285, 0.0)
	return out


static func has_model(box: Dictionary) -> bool:
	return not str(box.get("make", "")).is_empty() and not str(box.get("model", "")).is_empty()


## The gearbox less the bodies whose names start with one of `drop`. The engine stands level on
## a screen with no car of its own, and `level` turns the mount square to the housing for it.
static func build(box: Dictionary, drop: Array[String] = [], level: bool = true) -> Node3D:
	var root := Node3D.new()
	root.name = "Gearbox"
	var path := str(box.get("model", ""))
	var packed := load(path) as PackedScene
	if packed == null:
		push_warning("Gearbox model missing: %s" % path)
		return root
	var stood := Transform3D(
		Basis(Vector3.RIGHT, -PI * 0.5).scaled(Vector3.ONE * ENGINE_SCALE),
		Vector3(-FACE_IN * 0.0254, -CRANK_Z * ENGINE_SCALE, 0.0))
	var turned := Transform3D(Basis(Vector3.BACK, deg_to_rad(-MOUNT_LEAN)), PAD) * Transform3D(Basis(), -PAD)
	var model := packed.instantiate() as Node3D
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var node_name := str(node.name)
		if drop.any(func(prefix: String) -> bool: return node_name.begins_with(prefix)):
			continue
		var body := MeshInstance3D.new()
		body.name = node_name
		body.mesh = node.mesh
		body.transform = turned * stood if level and node_name.begins_with(MOUNT[0]) else stood
		root.add_child(body)
	model.free()
	return root
