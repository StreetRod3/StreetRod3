extends SceneTree

## Every car file's `engine_bay` and `underside` have what the hood screen and the screen under
## the car look for in their models.

var _bad: int = 0


func _initialize() -> void:
	var found := 0
	for file in DirAccess.get_files_at("res://assets/cars"):
		if not file.ends_with(".car"):
			continue
		var spec := CarFile.load_path("res://assets/cars/" + file)
		var bay: Dictionary = spec.get("engine_bay", {})
		if bay.is_empty():
			continue
		found += 1
		_check((spec["errors"] as Array).is_empty(), file + " has errors: %s" % [spec["errors"]])
		var body := (load(str((spec["model"] as Dictionary)["path"])) as PackedScene).instantiate()
		for name: String in bay["hide"]:
			_check(body.find_child(name, true, false) is Node3D, "%s: no %s in the body" % [file, name])
		var model := (load(str(bay["model"])) as PackedScene).instantiate()
		for key: String in ["hood", "coil"]:
			_check(str(bay[key]).is_empty() or model.find_child(str(bay[key]), true, false) is MeshInstance3D, "%s: no %s in the bay" % [file, bay[key]])
		var plane: Plane = bay["hood_plane"]
		var engine: Vector3 = bay["engine"]
		_check(plane.is_point_over(engine), file + ": the engine is not under the hood")
		_check(not plane.is_point_over(engine + Vector3.UP * 3.0), file + ": the hood is not over the engine")
		for name: String in bay["shut"]:
			_check((bay["hide"] as Array).has(name), "%s: %s is shut but not hidden" % [file, name])
		var under: Dictionary = spec.get("underside", {})
		if not under.is_empty():
			_check_underside(file, under, body, model)
		body.free()
		model.free()
	_check(found > 0, "no car has an engine bay")
	print("engine_bay_test: %s" % ("ok" if _bad == 0 else "%d failed" % _bad))
	quit(1 if _bad > 0 else 0)


func _check_underside(file: String, under: Dictionary, body: Node, bay: Node) -> void:
	var model := (load(str(under["model"])) as PackedScene).instantiate()
	for name: String in under["hide"]:
		_check(body.find_child(name, true, false) is Node3D, "%s: no %s in the body" % [file, name])
	for slot: String in ["springs", "shocks", "rear_end", "rear_cover", "driveshaft"]:
		_check(not (under[slot] as Array).is_empty(), "%s: no %s under it" % [file, slot])
		for name: String in under[slot]:
			_check(model.find_child(name, true, false) is MeshInstance3D or bay.find_child(name, true, false) is MeshInstance3D, "%s: no %s in the underside" % [file, name])
	# The pipes run to the back, clear of the ground, and the tailpipe starts behind the muffler.
	for key: String in ["pipes", "tailpipe"]:
		var way: Array = under[key]
		for i in way.size():
			_check((way[i] as Vector3).y > 0.1, "%s: its %s drag" % [file, key])
			_check(i == 0 or (way[i] as Vector3).z < (way[i - 1] as Vector3).z, "%s: its %s turn back" % [file, key])
	var muffler: Vector3 = under["muffler"]
	_check((under["pipes"] as Array).back().z > muffler.z and (under["tailpipe"] as Array)[0].z < muffler.z, file + ": its muffler is not between its pipes")
	model.free()


func _check(ok: bool, what: String) -> void:
	if not ok:
		_bad += 1
		printerr("FAIL ", what)
