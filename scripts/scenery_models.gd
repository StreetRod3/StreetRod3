extends RefCounted

## Scenery made from models, on every style of track: Leartes' Stylescape kit's trees, plants,
## rocks, cliffs, fences and the rest, each a scenery kind of its own, listed by set in
## assets/scenery/stylescape/catalog.json (built by tools/stylescape_to_gltf.py). Each stands on
## the ground where it was put, turned by its `rot`, in degrees counterclockwise seen from above.
##
## What a car would really stop against (trunks, rocks, stumps, logs, cliffs, fences, cacti) is
## solid, and rivals steer round whatever of it reaches the road. A tree's trunk snaps when hit
## hard enough, as the drawn trees' do (model_grove.gd). Plants, grass and things lying flat are
## driven through.

const _StreetScenery := preload("res://scripts/street_scenery.gd")
const _ModelGrove := preload("res://scripts/model_grove.gd")
const CATALOG := "res://assets/scenery/stylescape/catalog.json"
## A floating kind whose lowest point is this high over the road is no matter to rivals.
const _OVERHEAD_M := 2.5
## Below this the cut-out materials' outline is cut away.
const _ALPHA_CUT := 0.5
## How far past the road's edge a solid thing still has rivals steer round it, in meters.
const _BLOCK_REACH_M := 1.5
## Most points a solid thing's footprint is tried at along each side, for rivals.
const _BLOCK_SAMPLES := 12

## Kind -> its entry in the catalog: "set", "name", "model" (a res:// path), "solid" ("trunk",
## "hull", "mesh" or ""), "trunk" [radius, height, x, z] for a trunk (x and z its middle), "box"
## [min x, min y, min z, max x, max y, max z], all in meters in the model's own frame (+Y up),
## "snap" [m/s, cost] for a tree (model_grove.gd), "shadows", "floats" for a kind that hangs in the air (lifted by its item's `elevation`), and
## "carries", kinds built with it at the same spot and turn (a balloon's basket).
static var _kinds: Dictionary = {}
## The sets in the track maker's order: [{"id", "name"}].
static var _sets: Array[Dictionary] = []
## The names of the materials cut out by their alpha (leaves, fronds, grass cards).
static var _cutout: Dictionary = {}
## Kind -> its mesh, ready to draw, and kind -> its hit shape, made once each.
static var _meshes: Dictionary = {}
static var _shapes: Dictionary = {}


static func _load() -> void:
	if not _kinds.is_empty():
		return
	var text := FileAccess.get_file_as_string(CATALOG)
	var parsed: Variant = JSON.parse_string(text)
	if not parsed is Dictionary:
		push_error("Could not read %s." % CATALOG)
		return
	var root: Dictionary = parsed
	var kinds: Variant = root.get("kinds", {})
	if kinds is Dictionary:
		_kinds = kinds as Dictionary
	var cutout: Variant = root.get("cutout", [])
	if cutout is Array:
		for name: Variant in cutout as Array:
			_cutout[str(name)] = true
	var sets: Variant = root.get("sets", [])
	if sets is Array:
		for item: Variant in sets as Array:
			if item is Dictionary:
				_sets.append(item as Dictionary)


static func has_kind(kind: String) -> bool:
	_load()
	return _kinds.has(kind)


## Every model kind, in the catalog's order.
static func kinds() -> Array[String]:
	_load()
	var out: Array[String] = []
	for kind: Variant in _kinds:
		out.append(str(kind))
	return out


## The sets in the track maker's order, each {"id", "name"}.
static func sets() -> Array[Dictionary]:
	_load()
	return _sets


## The kinds in set `set_id`, in the catalog's order.
static func kinds_in(set_id: String) -> Array[String]:
	_load()
	var out: Array[String] = []
	for kind: Variant in _kinds:
		if str((_kinds[kind] as Dictionary).get("set", "")) == set_id:
			out.append(str(kind))
	return out


## The set `kind` is in, or "" for a kind that isn't a model.
static func set_of(kind: String) -> String:
	_load()
	if not _kinds.has(kind):
		return ""
	return str((_kinds[kind] as Dictionary).get("set", ""))


## The kind's name in the track maker.
static func label(kind: String) -> String:
	_load()
	if not _kinds.has(kind):
		return kind
	return str((_kinds[kind] as Dictionary).get("name", kind))


static func is_solid(kind: String) -> bool:
	_load()
	return _kinds.has(kind) and str((_kinds[kind] as Dictionary).get("solid", "")) != ""


## Whether the kind hangs in the air, lifted by its `elevation`: the hot air balloons.
static func floats(kind: String) -> bool:
	_load()
	return _kinds.has(kind) and bool((_kinds[kind] as Dictionary).get("floats", false))


## Whether the kind is a tree, solid only at its trunk.
static func is_tree(kind: String) -> bool:
	_load()
	return _kinds.has(kind) and str((_kinds[kind] as Dictionary).get("solid", "")) == "trunk"


static func build(track: Node3D, items: Array[Dictionary]) -> void:
	_load()
	var by_kind: Dictionary = {}
	for item: Dictionary in items:
		var kind := str(item["kind"])
		if not _kinds.has(kind):
			continue
		var at := placement(track, item)
		var carried: Array = (_kinds[kind] as Dictionary).get("carries", [])
		for each: Variant in [kind] + carried:
			var name := str(each)
			if not _kinds.has(name):
				continue
			var list: Array[Transform3D] = []
			list.assign(by_kind.get(name, list))
			list.append(at)
			by_kind[name] = list
	if by_kind.is_empty():
		return
	var root := Node3D.new()
	root.name = "ModelScenery"
	track.add_child(root)
	var body: StaticBody3D = null
	for kind: Variant in by_kind:
		var name := str(kind)
		var entry: Dictionary = _kinds[name]
		var xforms: Array[Transform3D] = []
		xforms.assign(by_kind[name])
		var mesh := model_mesh(name)
		if mesh == null:
			continue
		if str(entry.get("solid", "")) == "trunk":
			var grove := _ModelGrove.new()
			grove.name = name
			grove.track = track
			root.add_child(grove)
			grove.setup_model(name, mesh, xforms, entry.get("trunk", [0.3, 3.0, 0.0, 0.0]), entry.get("snap", [9.0, 5.5]), entry.get("box", [0, 0, 0, 0, 0, 0]), _bark(mesh), bool(entry.get("shadows", true)))
			for xform: Transform3D in xforms:
				_block_rivals(track, entry, xform)
			continue
		_StreetScenery._add_multimesh(root, name, mesh, xforms, bool(entry.get("shadows", true)))
		if str(entry.get("solid", "")) == "":
			continue
		if body == null:
			body = StaticBody3D.new()
			body.name = "ModelSceneryBody"
			body.collision_layer = 1
			body.collision_mask = 0
			body.set_meta(&"track_obstacle", true)
			root.add_child(body)
		var shape := hit_shape(name)
		for xform: Transform3D in xforms:
			var hit := CollisionShape3D.new()
			hit.shape = shape
			hit.transform = xform
			body.add_child(hit)
			_block_rivals(track, entry, xform)


## Where the piece of scenery stands and how it is turned: on the ground, or a floating kind its
## `elevation` over it.
static func placement(track: Node3D, item: Dictionary) -> Transform3D:
	var ground: Vector3 = _StreetScenery._ground(track, float(item["x"]), float(item["y"]))
	if floats(str(item["kind"])):
		ground.y += maxf(float(item.get("elevation", 0.0)), 0.0)
	return Transform3D(Basis(Vector3.UP, deg_to_rad(float(item.get("rot", 0.0)))), ground)


## The kind's mesh with its materials made ready: cut-out materials cut by their alpha. Their
## faces have back faces of their own (tools/stylescape_to_gltf.py), so everything is drawn
## one-sided: two-sided, Godot would turn the back faces' normals away and darken them. Which
## materials are cut out comes from the catalog, by name: the models' own alpha modes can't be
## trusted.
static func model_mesh(kind: String) -> Mesh:
	_load()
	if _meshes.has(kind):
		return _meshes[kind] as Mesh
	var entry: Dictionary = _kinds[kind]
	var scene_res := load(str(entry["model"])) as PackedScene
	if scene_res == null:
		push_error("Could not load the model for scenery `%s`." % kind)
		return null
	var scene := scene_res.instantiate()
	var mesh: Mesh = null
	for child: Node in scene.find_children("*", "MeshInstance3D", true, false):
		mesh = (child as MeshInstance3D).mesh.duplicate() as Mesh
		break
	scene.free()
	if mesh == null:
		return null
	for i in mesh.get_surface_count():
		var source := mesh.surface_get_material(i) as BaseMaterial3D
		if source == null:
			continue
		var mat := source.duplicate() as BaseMaterial3D
		if _cutout.has(source.resource_name):
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			mat.alpha_scissor_threshold = _ALPHA_CUT
			# Leaves and blades seen low across the ground took on the sky's grey.
			mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		else:
			mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
		mat.cull_mode = BaseMaterial3D.CULL_BACK
		mesh.surface_set_material(i, mat)
	_meshes[kind] = mesh
	return mesh


## What a car hits, but a tree (model_grove.gd): the convex hull of the model's solid parts, or
## for a cliff, an arch or an island, their own triangles.
static func hit_shape(kind: String) -> Shape3D:
	_load()
	if _shapes.has(kind):
		return _shapes[kind] as Shape3D
	var entry: Dictionary = _kinds[kind]
	var shape: Shape3D = null
	match str(entry.get("solid", "")):
		"hull":
			shape = _solid_part(kind).create_convex_shape(true, true)
		"mesh":
			shape = _solid_part(kind).create_trimesh_shape()
	_shapes[kind] = shape
	return shape


## The material a snapped tree's stump takes: its bark, the solid surface with the most triangles.
static func _bark(mesh: Mesh) -> Material:
	var best: Material = null
	var most := -1
	for i in mesh.get_surface_count():
		var mat := mesh.surface_get_material(i) as BaseMaterial3D
		if mat == null or mat.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
			continue
		var count: int = mesh.surface_get_array_index_len(i)
		if count > most:
			most = count
			best = mat
	return best


## The model's surfaces that aren't cut out: a fallen pine's trunk without its needles.
static func _solid_part(kind: String) -> Mesh:
	var mesh := model_mesh(kind)
	var out := ArrayMesh.new()
	for i in mesh.get_surface_count():
		var mat := mesh.surface_get_material(i) as BaseMaterial3D
		if mat != null and mat.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
			continue
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, mesh.surface_get_arrays(i))
	return out if out.get_surface_count() > 0 else mesh


## Tells rivals to steer round the part of a solid thing's footprint that reaches the road, as
## course_scenery.gd's blocks.
static func _block_rivals(track: Node3D, entry: Dictionary, xform: Transform3D) -> void:
	if not track.has_method(&"add_block") or not track.has_method(&"closest_sample"):
		return
	# Something hanging over the road, as a balloon's basket high up, is driven under.
	var bottom := xform.origin.y + float((entry.get("box", [0, 0, 0, 0, 0, 0]) as Array)[1])
	var below := float(track.call(&"surface_height", xform.origin))
	if bottom - below > _OVERHEAD_M:
		return
	var lo := Vector2.ZERO
	var hi := Vector2.ZERO
	if str(entry.get("solid", "")) == "trunk":
		var trunk: Array = entry.get("trunk", [0.3, 3.0, 0.0, 0.0])
		var r := float(trunk[0])
		var middle := Vector2(float(trunk[2]), float(trunk[3]))
		lo = middle - Vector2(r, r)
		hi = middle + Vector2(r, r)
	else:
		var box: Array = entry.get("box", [0, 0, 0, 0, 0, 0])
		lo = Vector2(float(box[0]), float(box[2]))
		hi = Vector2(float(box[3]), float(box[5]))
	var steps := Vector2i(
		clampi(ceili(hi.x - lo.x), 1, _BLOCK_SAMPLES),
		clampi(ceili(hi.y - lo.y), 1, _BLOCK_SAMPLES))
	var min_s := INF
	var max_s := -INF
	var low := INF
	var high := -INF
	for i in steps.x + 1:
		for j in steps.y + 1:
			var local := Vector3(lerpf(lo.x, hi.x, float(i) / steps.x), 0.0, lerpf(lo.y, hi.y, float(j) / steps.y))
			var point := xform * local
			var here: Dictionary = track.call(&"closest_sample", point)
			var lateral := float(here["lateral"])
			if absf(lateral) > float(here.get("half_width", 6.0)) + _BLOCK_REACH_M:
				continue
			var yaw := float(here["yaw"])
			var off: Vector3 = point - (here["position"] as Vector3)
			var s := float(here["s"]) + off.x * sin(yaw) + off.z * cos(yaw)
			min_s = minf(min_s, s)
			max_s = maxf(max_s, s)
			low = minf(low, lateral)
			high = maxf(high, lateral)
	if is_inf(min_s):
		return
	track.call(&"add_block", {"s": min_s, "to": max_s, "low": low, "high": high})
