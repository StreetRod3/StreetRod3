class_name CarFile
extends RefCounted

## Loader for `.car` vehicle files (JSON). A car file names the body mesh,
## wheel mounts, driver seat, and chassis numbers. Engines, transmissions, and
## wheels are ids into the parts register named by `register`.
##
## `driver.position` is the driver's head in car space, same axes as wheel
## mounts: +X left, +Y up from the road, +Z forward.
##
## `cameras` names optional `far`, `close`, `cockpit`, and `bumper` views in
## the same car space (`position`, plus optional `pitch` and `fov` in degrees).
##
## `model.ground_clearance` is how far the body's lowest point sits above the
## floor when it is snapped there, for bodies without wheels of their own.
##
## `make` is who built the car ("GM", "Ford", "Chrysler", "Studebaker", "VW"): its engine must be that make
## unless the car has mounts for another one, and so must its rear end.
##
## `options` lists what the newspaper may sell the car with. Each ad draws from every list
## in it, all the entries as likely as one another; one listed twice comes up twice as
## often. What has no list is always as in `parts`, the stock car, which is what the price
## in the cars register is for. It may have:
## - `engines`: ids from the parts register, or `{"id", "parts"}` for an engine that came
##   with parts of its own, like a four-barrel intake (its carburetors come with it).
## - `transmissions`: ids.
## - `parts`: lists of ids by slot, for parts that go on whatever the engine
##   (`OPTION_PART_SLOTS`).
## - `hot_rod`: `chance`, 0 to 1, that the car has been built up with speed parts, and
##   `engines` and `transmissions` lists for when it has, if not the same ones.
##
## `rear_engine` is true for a car with its engine behind the back axle, like the Beetle: the
## engine is looked at under the lid at the back, and no other make's engine or mounts fit.
##
## `engine_lid` opens that lid on the car's own model for the hood screen: `node` is the lid,
## `hinge` a point it turns about in the body's space, `open` how far up in degrees, and
## `hide` the nodes that fill the engine's place in the model, not shown with the lid open.
## `tin` is the node of the tin round the engine, which comes out with it, on a model that has
## its own; with one, the model has its own firewall too.
##
## `engine_bay` gives the hood screen the car's own engine bay, for an engine in the front.
## `model` is the finished bay with the hood up, in the body's space, and `hide` the body's
## nodes it takes the place of, `shut` those of them that are the closed hood. `hood` and
## `coil` are nodes of the bay's: the open hood, and
## the coil that is only there with an engine that has its coil on the firewall. `coil_lead`
## is the end of that coil's tower and `coil_out` which way its lead leaves it. `engine` is
## where the engine's middle goes and `lean` how many degrees it leans back. `hood_plane` is
## two points, [height, z], on the line the open hood's underside follows from its back up to
## its front.
##
## `underside` shows the car itself on the screen under the car, for one with its engine in
## the front and an `engine_bay`. `model` is its underside drawn finer, in the body's space,
## and `hide` the body's nodes it takes the place of. `springs`, `shocks`, `rear_end`,
## `rear_cover` and `driveshaft` (its front length) list the nodes, there or in the bay's
## model, that are changed or drawn anew. The rest is where the pieces the game draws go, as
## [x, y, z] with x how far out on either side: `pipes` the way a pipe runs from behind the
## engine to the muffler, `muffler` the muffler's middle and `muffler_climb` how many degrees
## it climbs to the back, `tailpipe` the way out from there, `stands` the tops of the jack
## stands, and `bearing` and `joint` the back and front ends of the driveshaft's front length.
##
## `low_lid` is true when only the flat-cooled flat-four fits under that lid, and nothing
## marked `tall` in the parts register does.
##
## `short_axles` is true for a narrow car whose transaxle has 5 cm out of each axle.
##
## `under_body` is true when the model is finished underneath, floor and frame, and is what
## the under-car screen shows.
##
## `wheels.size` multiplies the size of whatever wheels are fitted, for a car
## whose tires are bigger or smaller than the wheel parts draw them (1 if left out).
## `wheels.narrow` is true for a car with no room for the usual tires: wheels drawn for those
## are made as narrow as its own.
##
## `model.paintable` is false when the body's colors are fixed, as on the police Fairlane.
## Left out, a car can be painted.
##
## `model.paint` sets the paint's finish (car_paint_mask.gdshader): any of `metallic`,
## `roughness`, `clearcoat` and `clearcoat_roughness`, 0 to 1. Left out, the shader's own
## (metallic 0.35, roughness 0.42, no clear coat), or on a dithered body its model's.
##
## `model.cove` is a second paint zone, like the side coves of the 1956-62 Corvettes:
## `outline` is its shape seen from the side, [z, y] points in meters in the body's
## space (the model's CarBody, Y up, +Z forward), and `min_x` how far from the middle
## its faces are. It is the same on both sides.
##
## `model.accent` is a second paint marked in the model's texture, like the 1963 C10's
## grille, bumpers and tailgate lettering, which were painted off-white: of the texels
## that are paint (alpha 1), the accent's have no blue (car_paint_mask.gdshader). `color`
## ([r, g, b], 0 to 1) is its paint until it is painted on its own. A car has a cove or
## an accent, not both; either is painted with the garage paint menu's Accent choice.
##
## A cove or accent can give its `finish` until the player picks one in the garage:
## "gloss" (the default), or another of ACCENT_FINISHES.
##
## An accent can list `presets`, color schemes the garage paint menu offers in one pick,
## like the 1950 Styleline's factory two-tones: each a `name`, the `body` color ([r, g, b];
## left out, the body keeps its paint) and the `accent` color ([r, g, b], or "body" for
## the accent in the body's color, a one-color car). `factory` true makes them all the paint
## the car came in: the cars in the paper, at the drive-in, and the rivals' are each in one
## of them and not in any color at all.
##
## `model.upholstery` is true when the model's texture marks upholstery that came in the
## body's color, leather and carpet, in the texels that are paint with no green.
##
## `model.no_shadow` lists nodes of the model that cast no shadow, for what sits inside the
## body's own: a shadow costs as much to draw as the part does, and more in the sun. They are
## still drawn.
##
## `model.roof` is for a model whose roof the garage can chop: it has nodes `roof_stock`
## and `roof_chopped` (the roof's glass, trim and what hangs inside from it), each with
## `<that>_vinyl` and `<that>_smooth` under it, the vinyl top and a smooth painted roof.
## The game shows the stock or chopped one, and under it the vinyl top while the accent's
## finish is vinyl. `chop_in` is how far down a chop takes the roof, in inches, and
## `seat_drop` how far the chopped roof's seats sit lower, in meters, which the cockpit
## camera and driver come down by too.
##
## `bumpers` names the bumpers that can be stripped, `front` and `rear`: `node` is the
## mesh in the model that is the bumper with its brackets, and `mass` what it weighs in
## kg, which comes off the chassis mass when it is stripped. A car without the block has
## no bumpers to strip.
##
## `hardtop` is a roof that comes off in the garage: `node` is the roof in the model with
## all that goes with it, `mass` what it weighs in kg, and `windows` the nodes of the door
## glass, which is rolled down while the roof is off.
##
## `plates` places license plates on a model that has none of its own (a model's own are
## the faces on its material named `plate`): `front` and `rear`, each a `position`, the
## middle of the plate's face in the body's space as for a cove, the `normal` it faces out
## along (straight ahead or behind if left out), and `bumper` true when it is on the
## bumper and goes with it when that bumper is stripped.
##
## `turn_signals` places the turn signal lamps on a model that has no `indicator_*` meshes
## of its own: `front` and `rear`, each the `position` of the left lamp in the body's space
## as for a plate, and `right` the right lamp's when the model is not centered (the mirror
## of the left across the car's middle if left out). `lit_only` true is for a model whose
## `indicator_*` meshes are lamps it has lenses for: they look as they are in the model but
## when they flash.
##
## `air_cleaners` gives the car a stock air cleaner of its own, for an engine that had another
## in other cars: by the intake's `style` in the parts register, the `model` (nodes named
## `air_cleaner*`, in the engine's own coordinates) and the `nut` on top, [x, y, z] in inches.

const _PartsRegister := preload("res://scripts/parts_register.gd")
## Most points a cove outline may have (car_paint_mask.gdshader's cove_outline).
const COVE_POINTS_MAX := 24

## The slots `options.parts` may list. Everything else bolts to the engine, and goes with
## an entry of `engines`.
const OPTION_PART_SLOTS: Array[String] = ["differential", "exhaust", "muffler", "springs", "shocks", "tires", "air_cleaner"]
## What a car file can say of a car with a plain true.
const FLAGS: Array[String] = ["rear_engine", "low_lid", "short_axles", "under_body"]
## The two ends a bumper can be on.
const BUMPER_ENDS: Array[String] = ["front", "rear"]
const CAMERA_MODES: Array[String] = ["far", "close", "cockpit", "bumper"]
## The paint finish a car file can set in model.paint: shader parameters of the same names.
const PAINT_FINISH_KEYS: Array[String] = ["metallic", "roughness", "clearcoat", "clearcoat_roughness"]
## A cove's or accent's finishes, in the garage paint menu's order; car_paint_mask.gdshader's
## accent_finish is the index: the body's finishes (PAINT_FINISHES, in the same order) and
## vinyl. Older saves have "paint", from when the accent could only follow the body, which
## was always gloss then; it reads as "gloss".
const ACCENT_FINISHES: Array[String] = ["gloss", "matte", "primer", "metallic", "candy", "pearl", "vinyl"]
## The body paint's finishes, in the garage paint menu's order; car_paint_mask.gdshader's
## paint_finish is the index. Gloss is the car file's own model.paint; the rest replace it.
const PAINT_FINISHES: Array[String] = ["gloss", "matte", "primer", "metallic", "candy", "pearl"]
const DEFAULT_CAMERAS: Dictionary = {
	"far": {"position": Vector3(0.0, 2.55, -10.4), "pitch": -14.0, "fov": 68.0},
	"close": {"position": Vector3(0.0, 1.8, -6.1), "pitch": -10.0, "fov": 70.0},
	"cockpit": {"position": Vector3(0.42, 1.23, -0.38), "pitch": -2.0, "fov": 72.0},
	"bumper": {"position": Vector3(0.0, 0.51, 2.95), "pitch": -1.0, "fov": 72.0},
}


## The paint finish keys a car file gave, as floats clamped to 0-1; the rest left out.
static func _paint_finish(value: Variant) -> Dictionary:
	var finish := {}
	if typeof(value) != TYPE_DICTIONARY:
		return finish
	for key: String in PAINT_FINISH_KEYS:
		if (value as Dictionary).has(key):
			finish[key] = clampf(float((value as Dictionary)[key]), 0.0, 1.0)
	return finish


static func load_path(path: String) -> Dictionary:
	var empty := _empty_result()
	if path.is_empty():
		empty.errors.append("Car path is empty.")
		return empty
	if not FileAccess.file_exists(path):
		empty.errors.append("Car file not found: %s" % path)
		return empty
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		empty.errors.append("Could not open car file: %s" % path)
		return empty
	var text := file.get_as_text()
	file.close()
	return parse_text(text, path)


static func parse_text(text: String, source: String = "") -> Dictionary:
	var result := _empty_result()
	result.source = source
	var json := JSON.new()
	var err := json.parse(text)
	if err != OK:
		result.errors.append("Invalid JSON in %s (line %d): %s" % [
			source if not source.is_empty() else "<memory>",
			json.get_error_line(),
			json.get_error_message(),
		])
		return result
	if typeof(json.data) != TYPE_DICTIONARY:
		result.errors.append("Car root must be a JSON object.")
		return result
	var root: Dictionary = json.data
	result.id = str(root.get("id", ""))
	result.name = str(root.get("name", ""))
	result.make = str(root.get("make", ""))
	for flag: String in FLAGS:
		result[flag] = bool(root.get(flag, false))
	if result.id.is_empty():
		result.errors.append("Car is missing an id.")
	_parse_model(root, result)
	_parse_wheels(root, result)
	_parse_parts(root, result)
	_parse_chassis(root, result)
	_parse_bumpers(root, result)
	_parse_hardtop(root, result)
	_parse_engine_lid(root, result)
	_parse_engine_bay(root, result)
	_parse_underside(root, result)
	_parse_plates(root, result)
	_parse_turn_signals(root, result)
	_parse_air_cleaners(root, result)
	_parse_driver(root, result)
	_parse_cameras(root, result)
	return result


static func _parse_model(root: Dictionary, result: Dictionary) -> void:
	var model: Variant = root.get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		result.errors.append("Car model must be an object.")
		return
	var body: Dictionary = model
	var path := str(body.get("path", ""))
	if path.is_empty():
		result.errors.append("Car model is missing a path.")
	result.model = {
		"path": path,
		"position": _vec3(body.get("position", [0.0, 0.55, 0.0])),
		"rotation": _vec3(body.get("rotation", [0.0, 0.0, 0.0])),
		"height": float(body.get("height", 5.0)),
		"ground_clearance": float(body.get("ground_clearance", 0.0)),
		# Size of the paint's EGA-style dither squares in meters (car_paint_mask.gdshader); 0 is none.
		"dither_cell": float(body.get("dither_cell", 0.0)),
		"paintable": bool(body.get("paintable", true)),
		"paint": _paint_finish(body.get("paint", {})),
		"upholstery": bool(body.get("upholstery", false)),
		"no_shadow": _strings(body.get("no_shadow", [])),
	}
	# A second paint zone (the Corvettes' side coves): a side-view outline of [z, y] points
	# in meters, in the car's space, and how far out from the middle its faces lie.
	var cove: Variant = body.get("cove", null)
	if typeof(cove) == TYPE_DICTIONARY:
		var outline := PackedVector2Array()
		var points: Variant = (cove as Dictionary).get("outline", [])
		if typeof(points) == TYPE_ARRAY:
			for point: Variant in points:
				if typeof(point) == TYPE_ARRAY and (point as Array).size() >= 2:
					outline.append(Vector2(float(point[0]), float(point[1])))
		if outline.size() < 3 or outline.size() > COVE_POINTS_MAX:
			result.errors.append("Car model cove needs 3 to %d outline points." % COVE_POINTS_MAX)
		else:
			result.model["cove"] = {
				"outline": outline,
				"min_x": float((cove as Dictionary).get("min_x", 0.0)),
				"finish": _accent_finish(cove as Dictionary, result),
			}
	var roof: Variant = body.get("roof", null)
	if typeof(roof) == TYPE_DICTIONARY:
		result.model["roof"] = {
			"chop_in": float((roof as Dictionary).get("chop_in", 3.0)),
			"seat_drop": float((roof as Dictionary).get("seat_drop", 0.0)),
		}
	# A second paint marked in the texture (the C10's grille, bumpers and lettering), and
	# its paint until the accent is painted.
	var accent: Variant = body.get("accent", null)
	if typeof(accent) == TYPE_DICTIONARY:
		var rgb: Variant = (accent as Dictionary).get("color", [1.0, 1.0, 1.0])
		if typeof(rgb) != TYPE_ARRAY or (rgb as Array).size() < 3:
			result.errors.append("Car model accent color must be [r, g, b].")
		else:
			result.model["accent"] = {
				"color": Color(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0),
				"finish": _accent_finish(accent as Dictionary, result),
				"presets": _accent_presets(accent as Dictionary, result),
				"factory": bool((accent as Dictionary).get("factory", false)),
			}


## An accent's `presets`: each {name, has_body, body, accent_is_body, accent}, the colors
## opaque (an unused one transparent black).
static func _accent_presets(block: Dictionary, result: Dictionary) -> Array[Dictionary]:
	var presets: Array[Dictionary] = []
	var list: Variant = block.get("presets", [])
	if typeof(list) != TYPE_ARRAY:
		result.errors.append("Car model accent presets must be a list.")
		return presets
	for entry: Variant in list:
		if typeof(entry) != TYPE_DICTIONARY or str((entry as Dictionary).get("name", "")).is_empty():
			result.errors.append("Each car model accent preset needs a name.")
			continue
		var preset := entry as Dictionary
		var body: Variant = preset.get("body", null)
		var accent: Variant = preset.get("accent", "body")
		var accent_is_body := typeof(accent) == TYPE_STRING and str(accent) == "body"
		if (body != null and not _is_rgb(body)) or (not accent_is_body and not _is_rgb(accent)):
			result.errors.append("Car model accent preset %s: colors must be [r, g, b] (accent may be \"body\")." % preset["name"])
			continue
		presets.append({
			"name": str(preset["name"]),
			"has_body": body != null,
			"body": _rgb(body) if body != null else Color(0, 0, 0, 0),
			"accent_is_body": accent_is_body,
			"accent": Color(0, 0, 0, 0) if accent_is_body else _rgb(accent),
		})
	return presets


static func _is_rgb(value: Variant) -> bool:
	return typeof(value) == TYPE_ARRAY and (value as Array).size() >= 3


static func _rgb(value: Variant) -> Color:
	var rgb := value as Array
	return Color(float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0)


## A cove's or accent's `finish` until one is chosen in the garage: "gloss" (the default),
## or any other of ACCENT_FINISHES.
static func _accent_finish(block: Dictionary, result: Dictionary) -> String:
	var finish := str(block.get("finish", ACCENT_FINISHES[0]))
	if finish == "paint":
		finish = "gloss"
	if not ACCENT_FINISHES.has(finish):
		result.errors.append("Car model accent finish must be one of %s." % ", ".join(ACCENT_FINISHES))
		return ACCENT_FINISHES[0]
	return finish


static func _parse_wheels(root: Dictionary, result: Dictionary) -> void:
	var wheels: Variant = root.get("wheels", {})
	if typeof(wheels) != TYPE_DICTIONARY:
		result.errors.append("Car wheels must be an object.")
		return
	var block: Dictionary = wheels
	var mounts: Variant = block.get("mounts", [])
	if typeof(mounts) != TYPE_ARRAY or (mounts as Array).is_empty():
		result.errors.append("Car wheels need at least one mount.")
		mounts = []
	var parsed: Array[Dictionary] = []
	for item: Variant in mounts:
		if typeof(item) != TYPE_DICTIONARY:
			result.errors.append("A wheel mount must be an object.")
			continue
		var mount: Dictionary = item
		var node := str(mount.get("node", ""))
		if node.is_empty():
			result.errors.append("A wheel mount is missing a node name.")
			continue
		parsed.append({
			"node": node,
			"position": _vec3(mount.get("position", [0.0, 0.0, 0.0])),
			"rotation": _vec3(mount.get("rotation", [0.0, 0.0, 0.0])),
		})
	result.wheels = {
		"path": "",
		"scale": 1.0,
		"height": 0.5,
		"overlay": bool(block.get("overlay", true)),
		"size": float(block.get("size", 1.0)),
		"narrow": bool(block.get("narrow", false)),
		"mounts": parsed,
	}


static func _parse_parts(root: Dictionary, result: Dictionary) -> void:
	var parts: Variant = root.get("parts", {})
	if typeof(parts) != TYPE_DICTIONARY:
		result.errors.append("Car parts must be an object.")
		return
	var block: Dictionary = parts
	var register_path := str(root.get("register", ""))
	result.register = register_path
	if register_path.is_empty():
		result.errors.append("Car is missing a parts register path.")
		return
	var register: Dictionary = _PartsRegister.load_path(register_path)
	var register_errors: Variant = register.get("errors", [])
	if typeof(register_errors) == TYPE_ARRAY:
		for err: String in register_errors:
			result.errors.append(str(err))
	if typeof(register_errors) == TYPE_ARRAY and not (register_errors as Array).is_empty():
		return
	result.engine = _resolve(register, _PartsRegister.ENGINES, block.get("engine", ""), "engine")
	result.transmission = _resolve(register, _PartsRegister.TRANSMISSIONS, block.get("transmission", ""), "transmission")
	_parse_options(root, register, result)
	var wheel_part := _resolve(register, _PartsRegister.WHEELS, block.get("wheels", ""), "wheels")
	if str(result.engine.get("id", "")).is_empty():
		result.errors.append("Car engine was not found in the parts register.")
	if str(result.transmission.get("id", "")).is_empty():
		result.errors.append("Car transmission was not found in the parts register.")
	if str(wheel_part.get("id", "")).is_empty():
		result.errors.append("Car wheels were not found in the parts register.")
		return
	var wheels: Dictionary = result.wheels
	wheels["path"] = str(wheel_part.get("path", ""))
	wheels["scale"] = float(wheel_part.get("scale", 1.0))
	wheels["height"] = float(wheel_part.get("height", 0.5))
	wheels["part"] = str(wheel_part.get("id", ""))
	if str(wheels.get("path", "")).is_empty():
		result.errors.append("Wheel part '%s' is missing a path." % str(wheel_part.get("id", "")))


## Reads `options` once the register is known to be good. Every option has to be one the
## car takes without engine mounts, so it must be the car's make. The engines come out as
## `{"id", "parts"}` each, and a list that was left out as an empty one.
static func _parse_options(root: Dictionary, register: Dictionary, result: Dictionary) -> void:
	var block := _option_block(root.get("options", {}), ["engines", "transmissions", "parts", "hot_rod"], "options", result)
	var make := str(root.get("make", ""))
	result.options["engines"] = _option_engines(block, register, make, result)
	result.options["transmissions"] = _option_transmissions(block, register, make, result)
	var by_slot := {}
	var listed := _option_block(block.get("parts", {}), OPTION_PART_SLOTS, "options parts", result)
	for slot: String in listed.keys():
		if not OPTION_PART_SLOTS.has(slot):
			continue
		var ids: Array[String] = []
		for item: Variant in _option_list(listed, slot, result):
			var part := _option_part(register, _PartsRegister.PARTS, str(item), make, result)
			if part.is_empty():
				continue
			if str(part.get("slot", "")) != slot:
				result.errors.append("Car option '%s' does not go in the %s slot." % [str(item), slot])
				continue
			ids.append(str(item))
		by_slot[slot] = ids
	result.options["parts"] = by_slot
	var rod := _option_block(block.get("hot_rod", {}), ["chance", "engines", "transmissions"], "options hot_rod", result)
	result.options["hot_rod"] = {
		"chance": clampf(float(rod.get("chance", 0.0)), 0.0, 1.0),
		"engines": _option_engines(rod, register, make, result),
		"transmissions": _option_transmissions(rod, register, make, result),
	}


static func _option_block(value: Variant, keys: Array[String], label: String, result: Dictionary) -> Dictionary:
	if typeof(value) != TYPE_DICTIONARY:
		result.errors.append("Car %s must be an object." % label)
		return {}
	for key: String in (value as Dictionary).keys():
		if not keys.has(key):
			result.errors.append("Car %s has no '%s', only %s." % [label, key, ", ".join(keys)])
	return value


static func _option_list(block: Dictionary, key: String, result: Dictionary) -> Array:
	var listed: Variant = block.get(key, [])
	if typeof(listed) != TYPE_ARRAY:
		result.errors.append("Car options '%s' must be a list." % key)
		return []
	return listed


## The register's entry for an option, or {} with the error noted if it is not one for a
## car of `make`.
static func _option_part(register: Dictionary, category: String, id: String, make: String, result: Dictionary) -> Dictionary:
	var part: Dictionary = _PartsRegister.find(register, category, id)
	if part.is_empty():
		result.errors.append("Car option '%s' was not found in the parts register's %s." % [id, category])
		return {}
	var part_make := str(part.get("make", ""))
	var wanted: Array[String] = [make]
	if category == _PartsRegister.TRANSMISSIONS:
		wanted = _PartsRegister.gearbox_makes(register, make)
	elif category != _PartsRegister.ENGINES:
		wanted = [_PartsRegister.driveline_make(register, make)]
	if not make.is_empty() and not part_make.is_empty() and not wanted.has(part_make):
		result.errors.append("Car option '%s' is for a %s, not a %s." % [id, part_make, make])
		return {}
	return part


static func _option_transmissions(block: Dictionary, register: Dictionary, make: String, result: Dictionary) -> Array[String]:
	var ids: Array[String] = []
	for item: Variant in _option_list(block, "transmissions", result):
		if not _option_part(register, _PartsRegister.TRANSMISSIONS, str(item), make, result).is_empty():
			ids.append(str(item))
	return ids


static func _option_engines(block: Dictionary, register: Dictionary, make: String, result: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for item: Variant in _option_list(block, "engines", result):
		var entry: Dictionary = item if typeof(item) == TYPE_DICTIONARY else {"id": str(item)}
		var id := str(entry.get("id", ""))
		var engine := _option_part(register, _PartsRegister.ENGINES, id, make, result)
		if engine.is_empty():
			continue
		var parts: Array[String] = []
		for part_id: Variant in _option_list(entry, "parts", result):
			var part := _option_part(register, _PartsRegister.PARTS, str(part_id), make, result)
			if part.is_empty():
				continue
			var family := str(part.get("family", ""))
			if not family.is_empty() and family != str(engine.get("family", "")):
				result.errors.append("Car option '%s' does not fit the engine '%s'." % [str(part_id), id])
				continue
			parts.append(str(part_id))
		out.append({"id": id, "parts": parts})
	return out


static func _resolve(register: Dictionary, category: String, part_id: Variant, label: String) -> Dictionary:
	var id := str(part_id)
	if id.is_empty():
		return {}
	var found: Dictionary = _PartsRegister.find(register, category, id)
	if found.is_empty():
		return {}
	found["id"] = id
	found["slot"] = label
	return found


static func _parse_chassis(root: Dictionary, result: Dictionary) -> void:
	var chassis: Variant = root.get("chassis", {})
	if typeof(chassis) != TYPE_DICTIONARY:
		result.errors.append("Car chassis must be an object.")
		return
	var block: Dictionary = chassis
	result.chassis = {
		"mass": float(block.get("mass", 1360.0)),
		"wheelbase": float(block.get("wheelbase", 2.59)),
		"cg_height": float(block.get("cg_height", 0.48)),
		"front_axle_fraction": float(block.get("front_axle_fraction", 0.46)),
		"max_steer_deg": float(block.get("max_steer_deg", 30.0)),
	}


static func _parse_bumpers(root: Dictionary, result: Dictionary) -> void:
	var bumpers: Variant = root.get("bumpers", {})
	if typeof(bumpers) != TYPE_DICTIONARY:
		result.errors.append("Car bumpers must be an object.")
		return
	for end: String in (bumpers as Dictionary).keys():
		var item: Variant = (bumpers as Dictionary)[end]
		if end not in BUMPER_ENDS:
			result.errors.append("Car bumper end must be front or rear, not %s." % end)
			continue
		if typeof(item) != TYPE_DICTIONARY or str((item as Dictionary).get("node", "")).is_empty():
			result.errors.append("Car %s bumper needs a node." % end)
			continue
		result.bumpers[end] = {
			"node": str((item as Dictionary)["node"]),
			"mass": float((item as Dictionary).get("mass", 0.0)),
		}


static func _parse_hardtop(root: Dictionary, result: Dictionary) -> void:
	var block: Variant = root.get("hardtop", {})
	if typeof(block) != TYPE_DICTIONARY:
		result.errors.append("Car hardtop must be an object.")
		return
	var top: Dictionary = block
	if top.is_empty():
		return
	if str(top.get("node", "")).is_empty():
		result.errors.append("Car hardtop needs a node.")
		return
	var windows: Array[String] = []
	var names: Variant = top.get("windows", [])
	if names is Array:
		for name: Variant in names as Array:
			windows.append(str(name))
	result.hardtop = {"node": str(top["node"]), "mass": float(top.get("mass", 0.0)), "windows": windows}


static func _parse_engine_lid(root: Dictionary, result: Dictionary) -> void:
	var block: Variant = root.get("engine_lid", {})
	if typeof(block) != TYPE_DICTIONARY:
		result.errors.append("Car engine_lid must be an object.")
		return
	var lid: Dictionary = block
	if lid.is_empty():
		return
	if str(lid.get("node", "")).is_empty():
		result.errors.append("Car engine_lid needs a node.")
		return
	var hide: Array[String] = []
	var names: Variant = lid.get("hide", [])
	if names is Array:
		for name: Variant in names as Array:
			hide.append(str(name))
	result.engine_lid = {"node": str(lid["node"]), "hinge": _vec3(lid.get("hinge", [0.0, 0.0, 0.0])), "open": float(lid.get("open", 90.0)), "hide": hide, "tin": str(lid.get("tin", ""))}


static func _parse_engine_bay(root: Dictionary, result: Dictionary) -> void:
	var block: Variant = root.get("engine_bay", {})
	if typeof(block) != TYPE_DICTIONARY:
		result.errors.append("Car engine_bay must be an object.")
		return
	var bay: Dictionary = block
	if bay.is_empty():
		return
	for key: String in ["model", "engine", "hood_plane"]:
		if not bay.has(key):
			result.errors.append("Car engine_bay needs its %s." % key)
			return
	var line: Variant = bay["hood_plane"]
	if not line is Array or (line as Array).size() != 2:
		result.errors.append("Car engine_bay hood_plane must be two points.")
		return
	var ends: Array[Vector3] = []
	for point: Variant in line as Array:
		if not point is Array or (point as Array).size() != 2:
			result.errors.append("Car engine_bay hood_plane must be two points.")
			return
		ends.append(Vector3(0.0, float((point as Array)[0]), float((point as Array)[1])))
	var hide := _strings(bay.get("hide", []))
	# Its over side is the engine's.
	var down := Vector3.RIGHT.cross(ends[1] - ends[0]).normalized()
	if down.y > 0.0:
		down = -down
	result.engine_bay = {
		"model": str(bay["model"]),
		"hide": hide,
		"hood": str(bay.get("hood", "")),
		"shut": _strings(bay.get("shut", [])),
		"coil": str(bay.get("coil", "")),
		"coil_lead": _vec3(bay.get("coil_lead", [0.0, 0.0, 0.0])),
		"coil_out": _vec3(bay.get("coil_out", [0.0, 1.0, 0.0])),
		"engine": _vec3(bay["engine"]),
		"lean": float(bay.get("lean", 0.0)),
		"hood_plane": Plane(down, ends[0]),
	}


static func _parse_underside(root: Dictionary, result: Dictionary) -> void:
	var block: Variant = root.get("underside", {})
	if typeof(block) != TYPE_DICTIONARY:
		result.errors.append("Car underside must be an object.")
		return
	var under: Dictionary = block
	if under.is_empty():
		return
	for key: String in ["model", "muffler", "bearing", "joint"]:
		if not under.has(key):
			result.errors.append("Car underside needs its %s." % key)
			return
	var out := {
		"model": str(under["model"]),
		"muffler": _vec3(under["muffler"]),
		"muffler_climb": float(under.get("muffler_climb", 0.0)),
		"bearing": _vec3(under["bearing"]),
		"joint": _vec3(under["joint"]),
	}
	for key: String in ["hide", "springs", "shocks", "rear_end", "rear_cover", "driveshaft"]:
		out[key] = _strings(under.get(key, []))
	for key: String in ["pipes", "tailpipe", "stands"]:
		var points: Array[Vector3] = []
		var given: Variant = under.get(key, [])
		if given is Array:
			for p: Variant in given as Array:
				points.append(_vec3(p))
		if points.is_empty():
			result.errors.append("Car underside needs its %s." % key)
			return
		out[key] = points
	result.underside = out


static func _strings(given: Variant) -> Array[String]:
	var out: Array[String] = []
	if given is Array:
		for name: Variant in given as Array:
			out.append(str(name))
	return out


static func _parse_plates(root: Dictionary, result: Dictionary) -> void:
	var plates: Variant = root.get("plates", {})
	if typeof(plates) != TYPE_DICTIONARY:
		result.errors.append("Car plates must be an object.")
		return
	for end: String in (plates as Dictionary).keys():
		var item: Variant = (plates as Dictionary)[end]
		if end not in BUMPER_ENDS:
			result.errors.append("Car plate end must be front or rear, not %s." % end)
			continue
		if typeof(item) != TYPE_DICTIONARY or not (item as Dictionary).has("position"):
			result.errors.append("Car %s plate needs a position." % end)
			continue
		var block: Dictionary = item
		var ahead := Vector3(0.0, 0.0, 1.0 if end == "front" else -1.0)
		var normal := _vec3(block.get("normal", null))
		result.plates[end] = {
			"position": _vec3(block["position"]),
			"normal": normal.normalized() if normal.length() > 0.001 else ahead,
			"bumper": bool(block.get("bumper", false)),
		}


static func _parse_turn_signals(root: Dictionary, result: Dictionary) -> void:
	var signals: Variant = root.get("turn_signals", {})
	if typeof(signals) != TYPE_DICTIONARY:
		result.errors.append("Car turn_signals must be an object.")
		return
	result.turn_signals["lit_only"] = bool((signals as Dictionary).get("lit_only", false))
	for end: String in (signals as Dictionary).keys():
		if end == "lit_only":
			continue
		var item: Variant = (signals as Dictionary)[end]
		if end not in BUMPER_ENDS:
			result.errors.append("Car turn signal end must be front or rear, not %s." % end)
			continue
		if typeof(item) != TYPE_DICTIONARY or not (item as Dictionary).has("position"):
			result.errors.append("Car %s turn signal needs a position." % end)
			continue
		var block: Dictionary = item
		var left := _vec3(block["position"])
		var right := left * Vector3(-1.0, 1.0, 1.0)
		if block.has("right"):
			right = _vec3(block["right"])
		result.turn_signals[end] = {"position": left, "right": right}


static func _parse_air_cleaners(root: Dictionary, result: Dictionary) -> void:
	var block: Variant = root.get("air_cleaners", {})
	if typeof(block) != TYPE_DICTIONARY:
		result.errors.append("Car air_cleaners must be an object.")
		return
	for style: String in (block as Dictionary).keys():
		var item: Variant = (block as Dictionary)[style]
		if typeof(item) != TYPE_DICTIONARY or str((item as Dictionary).get("model", "")).is_empty() or not (item as Dictionary).has("nut"):
			result.errors.append("Car air cleaner for %s needs a model and a nut." % style)
			continue
		result.air_cleaners[style] = {"model": str((item as Dictionary)["model"]), "nut": _vec3((item as Dictionary)["nut"])}


static func _parse_driver(root: Dictionary, result: Dictionary) -> void:
	var fallback := Vector3(-0.35, 1.05, 0.2)
	var driver: Variant = root.get("driver", null)
	if driver == null:
		result.driver = {"position": fallback}
		return
	if typeof(driver) != TYPE_DICTIONARY:
		result.errors.append("Car driver must be an object.")
		result.driver = {"position": fallback}
		return
	var block: Dictionary = driver
	var pos := fallback
	var raw: Variant = block.get("position", null)
	if raw == null:
		result.errors.append("Car driver is missing a position.")
	elif typeof(raw) != TYPE_ARRAY or (raw as Array).size() < 3:
		result.errors.append("Car driver position must be [x, y, z].")
	else:
		pos = _vec3(raw)
	result.driver = {"position": pos}


static func _default_cameras_copy() -> Dictionary:
	var out: Dictionary = {}
	for mode: String in CAMERA_MODES:
		var def_cam: Dictionary = DEFAULT_CAMERAS[mode]
		out[mode] = {
			"position": def_cam["position"],
			"pitch": float(def_cam["pitch"]),
			"fov": float(def_cam["fov"]),
		}
	return out


static func _parse_cameras(root: Dictionary, result: Dictionary) -> void:
	var parsed := _default_cameras_copy()
	var raw_cameras: Variant = root.get("cameras", null)
	if raw_cameras == null:
		result.cameras = parsed
		return
	if typeof(raw_cameras) != TYPE_DICTIONARY:
		result.errors.append("Car cameras must be an object.")
		result.cameras = parsed
		return
	var block: Dictionary = raw_cameras
	for mode: String in CAMERA_MODES:
		if not block.has(mode):
			continue
		var entry: Variant = block[mode]
		var cam_out: Dictionary = parsed[mode]
		if typeof(entry) == TYPE_ARRAY:
			if (entry as Array).size() < 3:
				result.errors.append("Car camera '%s' position must be [x, y, z]." % mode)
			else:
				cam_out["position"] = _vec3(entry)
		elif typeof(entry) == TYPE_DICTIONARY:
			var cam_dict: Dictionary = entry
			if cam_dict.has("position"):
				var raw_pos: Variant = cam_dict["position"]
				if typeof(raw_pos) != TYPE_ARRAY or (raw_pos as Array).size() < 3:
					result.errors.append("Car camera '%s' position must be [x, y, z]." % mode)
				else:
					cam_out["position"] = _vec3(raw_pos)
			if cam_dict.has("pitch"):
				cam_out["pitch"] = float(cam_dict["pitch"])
			if cam_dict.has("fov"):
				cam_out["fov"] = float(cam_dict["fov"])
		else:
			result.errors.append("Car camera '%s' must be an object or [x, y, z]." % mode)
	result.cameras = parsed


static func _vec3(value: Variant) -> Vector3:
	if typeof(value) != TYPE_ARRAY or (value as Array).size() < 3:
		return Vector3.ZERO
	var nums: Array = value
	return Vector3(float(nums[0]), float(nums[1]), float(nums[2]))


static func _empty_result() -> Dictionary:
	return {
		"source": "",
		"id": "",
		"name": "",
		"make": "",
		"rear_engine": false,
		"low_lid": false,
		"short_axles": false,
		"under_body": false,
		"register": "",
		"model": {},
		"wheels": {},
		"engine": {},
		"transmission": {},
		"options": {},
		"chassis": {},
		"bumpers": {},
		"hardtop": {},
		"engine_lid": {},
		"engine_bay": {},
		"underside": {},
		"plates": {},
		"turn_signals": {},
		"air_cleaners": {},
		"driver": {},
		"cameras": _default_cameras_copy(),
		"errors": [],
	}
