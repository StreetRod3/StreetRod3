extends SceneTree

## Studebakers come with their own three-speed, which bolts to nothing but a Studebaker
## engine. Those take GM's gearboxes too. Its model has all the screens look for in it.

const BOX := "gb_stude3"
const CARS: Array[String] = ["studebaker-starliner-1953", "studebaker-champion-1950"]
const _GearboxModel := preload("res://scripts/gearbox_model.gd")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var state: Node = get_root().get_node("GameState")
	state.call("new_game")
	var box: Dictionary = state.call("listing_for", "transmission", BOX)
	assert(_GearboxModel.has_model(box) and not _GearboxModel.has_model({}))
	var chevy: Dictionary = {}
	for engine: Dictionary in state.get("ENGINES"):
		if str(engine.get("family", "")) == "chevy-sbc":
			chevy = engine
	assert(not chevy.is_empty())
	for car in CARS:
		state.set("money", 50000)
		assert(str(state.call("buy_or_select_car", car)).is_empty())
		assert(((state.get("car_spec") as Dictionary)["errors"] as Array).is_empty())
		assert(str(state.get("equipped_gearbox_id")) == BOX, "%s comes with its own gearbox" % car)
		for id: String in [BOX, "gb_man3", "gb_man4", "gb_auto3"]:
			assert(_trouble(state, id).is_empty(), "%s goes on a Studebaker engine" % id)
		for id: String in ["gb_man3-ford", "gb_man4-chrysler"]:
			assert(not _trouble(state, id).is_empty(), "%s does not" % id)
		assert(str(state.call("engine_fit_trouble", state.call("listing_for", "engine", "stude-289"))).is_empty())
		assert(not str(state.call("engine_fit_trouble", chevy)).is_empty())
	# A GM car's engine has no use for it, and a car of its own make with no engine in does.
	state.set("equipped_engine_id", "none")
	assert(_trouble(state, BOX).is_empty() and _trouble(state, "gb_auto3").is_empty())
	assert(str(state.call("buy_or_select_car", "chevy-styleline-1950")).is_empty())
	assert(not _trouble(state, BOX).is_empty() and _trouble(state, "gb_man3").is_empty())
	assert(state.call("gearbox_makes", "GM") == ["GM"] and state.call("gearbox_makes", "Studebaker") == ["Studebaker", "GM"])

	var whole := _GearboxModel.build(box)
	assert(whole.get_child_count() > 30)
	var names := whole.get_children().map(func(node: Node) -> String: return str(node.name))
	for prefix: String in _GearboxModel.MOUNT + _GearboxModel.TURNED_BOLTS:
		assert(names.any(func(name: String) -> bool: return name.begins_with(prefix)), prefix)
	var bare := _GearboxModel.build(box, _GearboxModel.MOUNT + _GearboxModel.TURNED_BOLTS)
	assert(bare.get_child_count() == whole.get_child_count() - names.filter(func(name: String) -> bool: return name.begins_with("mount") or name.begins_with("clutch_housing_turned")).size())
	# The points the screens use are on the model.
	for node: MeshInstance3D in whole.get_children():
		# By its points: the mount is turned, and its box turned with it is bigger than it is.
		var points: PackedVector3Array = node.transform * node.mesh.get_faces()
		var size := AABB(points[0], Vector3.ZERO)
		for p in points:
			size = size.expand(p)
		if str(node.name) == _GearboxModel.TURNED_BOLTS[0]:
			for at in _GearboxModel.BOLTS:
				assert(size.grow(0.004).has_point(at), "The turned bolts are at %s" % at)
		elif str(node.name) == "mount_cage":
			assert(absf(_GearboxModel.PAD.y - _GearboxModel.MOUNT_TALL - size.position.y) < 0.004, "The mount stands on the crossmember")
		elif str(node.name) == "gearbox_case":
			assert(absf(size.position.y - _GearboxModel.JACK_SEAT.y) < 0.004, "The jack is right under the case")
		elif str(node.name) == "output_yoke":
			assert(absf(size.end.x - _GearboxModel.JOINT.x) < 0.02, "The driveshaft's joint is at the yoke")
	whole.free()
	bare.free()
	print("studebaker_gearbox_test passed")
	quit()


func _trouble(state: Node, id: String) -> String:
	var box: Dictionary = state.call("listing_for", "transmission", id)
	assert(not box.is_empty(), id)
	return str(state.call("gearbox_fit_trouble", box))
