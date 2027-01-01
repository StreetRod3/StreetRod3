extends SceneTree

## Every node a car file's `model.no_shadow` lists is in its model and casts no shadow, and the
## rest of the car still does.

var _bad: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var found := 0
	for file in DirAccess.get_files_at("res://assets/cars"):
		if not file.ends_with(".car"):
			continue
		var path := "res://assets/cars/" + file
		var names: Array = (CarFile.load_path(path)["model"] as Dictionary).get("no_shadow", [])
		if names.is_empty():
			continue
		found += 1
		var car := (load("res://scenes/car_vehicle_visual.tscn") as PackedScene).instantiate() as Node3D
		_check(bool(car.call(&"prepare_preview", path, Color.RED)), file + " does not load")
		root.add_child(car)
		for i in 5:
			await process_frame
		var body := car.get_node("CarBody")
		for name: String in names:
			_check(body.find_child(name, true, false) is GeometryInstance3D, "%s: no %s in the model" % [file, name])
		for node in body.find_children("*", "GeometryInstance3D", true, false):
			var off := (node as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_check(off == names.has(str(node.name)), "%s: %s %s" % [file, node.name, "casts no shadow" if off else "casts a shadow"])
		car.free()
	_check(found > 0, "no car has parts without a shadow")
	print("car_shadow_test: %s" % ("ok" if _bad == 0 else "%d failed" % _bad))
	quit(1 if _bad > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_bad += 1
		printerr("FAIL ", what)
