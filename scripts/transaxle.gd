extends RefCounted

## The Beetle's transaxle: gearbox, final drive and swinging axles in one, bolted to the front
## of the engine behind the back axle. Drawn from its model (`tools/make_vw.py transaxle`) for
## the under-car, transmission and hood screens and the parts' photographs.
##
## What `build()` returns has its origin on the crank line at the engine's flange, in meters:
## +X toward the car's front, +Y up, the car's left at -Z.

const _EngineAssembly := preload("res://scripts/engine_assembly.gd")
const MODEL := "res://assets/parts/vw-transaxle.glb"
## The same with SHORT out of each axle, for a car file with `short_axles`.
const MODEL_SHORT := "res://assets/parts/vw-transaxle-short.glb"
const SHORT := 0.05
const MAKE := "VW"
const ENGINE_SCALE := 0.22
const CRANK_Z := -0.36
## The engine's flange, in the model's millimeters ahead of its origin.
const FACE_MM := 168.0
## The wheels' axis, the torsion bars' tube ahead of it, and the bearing housings' flange the
## spring plates bolt to.
const AXLE := Vector3(0.15, -0.055, 0.0)
const TUBE := Vector3(0.556, -0.06, 0.0)
const PLATE_Z := 0.507
## The frame's horn on the car's right, from over the front of the case back to the end of
## the strap the housing hangs in. It stops there: the engine's front exhaust ports are
## close behind. The plate under its end is what the strap's bolt goes through.
const HORN: Array[Vector3] = [Vector3(0.42, 0.03, 0.2), Vector3(0.24, 0.06, 0.225), Vector3(0.14, 0.048, 0.222), Vector3(0.09, 0.03, 0.212), Vector3(0.044, 0.0245, 0.197)]
const HORN_R := 0.02
const HORN_PLATE := Vector3(0.036, 0.05, 0.007)
const HORN_PLATE_AT := Vector3(0.062, -0.012, 0.1945)
## The shock absorber's lug under a bearing housing, on the car's right.
const SHOCK_LUG := Vector3(0.116, -0.147, 0.537)
## Where the engine's upper and lower left nuts sit on the housing, and under the gear case
## where a jack takes it.
const NUTS: Array[Vector3] = [Vector3(0.019, 0.11, -0.099), Vector3(0.019, -0.116, -0.095)]
const JACK_SEAT := Vector3(0.25, -0.166, 0.0)

## What the model's bodies start with, by what they go with: the final drive's covers and the
## axles are the rear end part's, the strap stays on the frame, and the left nuts are drawn by
## the transmission screen, which turns them.
const COVERS: Array[String] = ["transaxle_cover", "axle_retainer"]
const STRAP: Array[String] = ["transaxle_cradle"]
const LEFT_NUTS: Array[String] = ["transaxle_bell_nuts_left"]


static func is_transaxle(box: Dictionary) -> bool:
	return str(box.get("make", "")) == MAKE


## Whether the active car is laid out round one: its engine in the back, and nothing in it
## that does not go with that.
static func in_car() -> bool:
	if not GameState.car_rear_engine(GameState.current_car_id):
		return false
	if GameState.has_engine() and _EngineAssembly.flat_of(GameState.get_equipped_engine()) == null:
		return false
	return not GameState.has_gearbox() or is_transaxle(GameState.get_equipped_gearbox())


## How much shorter than a Beetle's the active car's axles are, each side.
static func shortened() -> float:
	return SHORT if bool(GameState.car_spec.get("short_axles", false)) else 0.0


## The bodies whose names start with one of `keep` and with none of `drop`. `short` is
## whether the axles are the short ones, the active car's if not said.
static func build(keep: Array[String], drop: Array[String] = [], short: bool = shortened() > 0.0) -> Node3D:
	var root := Node3D.new()
	root.name = "Transaxle"
	var path := MODEL_SHORT if short else MODEL
	var packed := load(path) as PackedScene
	if packed == null:
		push_warning("Transaxle model missing: %s" % path)
		return root
	var model := packed.instantiate() as Node3D
	for node in model.find_children("*", "MeshInstance3D", true, false):
		var node_name := str(node.name)
		if not _starts(node_name, keep) or _starts(node_name, drop):
			node.get_parent().remove_child(node)
			node.free()
	model.transform = Transform3D(
		Basis(Vector3.RIGHT, -PI * 0.5).scaled(Vector3.ONE * ENGINE_SCALE),
		Vector3(-FACE_MM * 0.001, -CRANK_Z * ENGINE_SCALE, 0.0))
	root.add_child(model)
	return root


static func _starts(node_name: String, prefixes: Array[String]) -> bool:
	for prefix in prefixes:
		if node_name.begins_with(prefix):
			return true
	return false
