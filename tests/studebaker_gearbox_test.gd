extends SceneTree

## Studebakers come with their own three-speed or Automatic Drive, which bolt to nothing but a
## Studebaker engine. Those take GM's gearboxes too. Their models have all the screens look for.

const BOX := "gb_stude3"
const AUTO := "gb_stude_auto"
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
		for id: String in [BOX, AUTO, "gb_man3", "gb_man4", "gb_auto3"]:
			assert(_trouble(state, id).is_empty(), "%s goes on a Studebaker engine" % id)
		var offered: Array = ((state.get("car_spec") as Dictionary)["options"] as Dictionary)["transmissions"]
		assert(offered == [BOX, AUTO], "%s was sold with either" % car)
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

	for id: String in [BOX, AUTO]:
		_check_model(state.call("listing_for", "transmission", id))
	print("studebaker_gearbox_test passed")
	quit()


## The points the screens use are on the model of `box`.
func _check_model(box: Dictionary) -> void:
	var whole := _GearboxModel.build(box)
	assert(whole.get_child_count() > 30)
	var names := whole.get_children().map(func(node: Node) -> String: return str(node.name))
	assert(names.any(func(name: String) -> bool: return name.begins_with(_GearboxModel.MOUNT[0])))
	assert(names.filter(func(name: String) -> bool: return _GearboxModel.TURNED_BOLTS.has(name)).size() == 1)
	var bare := _GearboxModel.build(box, _GearboxModel.MOUNT + _GearboxModel.TURNED_BOLTS)
	assert(bare.get_child_count() == whole.get_child_count() - names.filter(func(name: String) -> bool: return name.begins_with("mount") or name.contains("_turned_")).size())
	var measure := _GearboxModel.measure_of(box)
	var mounts := 0
	# The points the screens use are on the model.
	for node: MeshInstance3D in whole.get_children():
		# By its points: the mount is turned, and its box turned with it is bigger than it is.
		var points: PackedVector3Array = node.transform * node.mesh.get_faces()
		var size := AABB(points[0], Vector3.ZERO)
		for p in points:
			size = size.expand(p)
		if _GearboxModel.TURNED_BOLTS.has(str(node.name)):
			for at in _GearboxModel.BOLTS:
				assert(size.grow(0.004).has_point(at), "The turned bolts are at %s" % at)
		elif str(node.name).begins_with("mount_cage"):
			# Its lowest foot is where it starts out on the member, which may be up an end of it.
			var up := 0.0
			var inner := minf(absf(size.position.z), absf(size.end.z))
			for i in range(1, measure.member_ends.size()):
				var from := measure.member_ends[i - 1]
				var to := measure.member_ends[i]
				if inner >= from.x and inner < to.x:
					up = remap(inner, from.x, to.x, from.y, to.y)
			assert(absf(_GearboxModel.PAD.y - _GearboxModel.MOUNT_TALL + up - size.position.y) < 0.004, "The mount stands on the crossmember")
			mounts += 1
		elif str(node.name) in ["gearbox_case", "auto_pan"]:
			assert(absf(size.position.y - measure.jack_seat.y) < 0.01, "The jack is right under the case")
		elif str(node.name) == "output_yoke":
			assert(absf(size.end.x - measure.joint.x) < 0.02, "The driveshaft's joint is at the yoke")
	assert(mounts == (1 if measure.member_ends.is_empty() else 2))
	whole.free()
	bare.free()


func _trouble(state: Node, id: String) -> String:
	var box: Dictionary = state.call("listing_for", "transmission", id)
	assert(not box.is_empty(), id)
	return str(state.call("gearbox_fit_trouble", box))
