extends SceneTree

## Every car file's `engine_bay` has what the hood screen looks for in its models.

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
		body.free()
		model.free()
	_check(found > 0, "no car has an engine bay")
	print("engine_bay_test: %s" % ("ok" if _bad == 0 else "%d failed" % _bad))
	quit(1 if _bad > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_bad += 1
		printerr("FAIL ", what)
