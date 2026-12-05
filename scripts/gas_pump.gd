extends RefCounted

## The gas pump model (each town's gas-station/pump.glb, built by tools/gas_pump_to_glb.py),
## ready to stand: the gas station scene's two pumps and the city's both use it. Its front, the
## dial and the GASOLINE plate, faces +Z, and it stands on Y = 0.

static var _glass_mat: BaseMaterial3D = null
static var _super_mat: BaseMaterial3D = null
static var _super_location: String = ""


static func _model_path() -> String:
	return Locations.asset(GameState.location, "gas-station", "pump.glb")


## A pump, its plate reading SUPER when `id` is "super" and REGULAR otherwise. Null if the
## model fails to load.
static func make(id: String) -> Node3D:
	var path := _model_path()
	var packed := load(path) as PackedScene
	if packed == null:
		push_error("Pump model failed to load: %s" % path)
		return null
	var model := packed.instantiate() as Node3D
	model.name = "Model"
	if id == "super":
		_paint_super_plate(model.get_node_or_null("pump") as MeshInstance3D)
	_clear_glass(model.get_node_or_null("pump_glass") as MeshInstance3D)
	return model


## The glTF import gives the dial glass a depth pre-pass, which hides the dial behind
## it; a plain alpha blend shows the dial through the grimy glass.
static func _clear_glass(glass: MeshInstance3D) -> void:
	if glass == null:
		return
	if _glass_mat == null:
		var base := glass.get_active_material(0) as BaseMaterial3D
		if base == null:
			return
		_glass_mat = base.duplicate() as BaseMaterial3D
		_glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.set_surface_override_material(0, _glass_mat)


## The super pump wears the same atlas with its side plate repainted to read SUPER.
static func _paint_super_plate(body: MeshInstance3D) -> void:
	if body == null:
		return
	if _super_mat != null and _super_location != GameState.location:
		_super_mat = null
	if _super_mat == null:
		var base := body.get_active_material(0) as BaseMaterial3D
		var color := load(Locations.asset(GameState.location, "gas-station", "pump-super-color.png")) as Texture2D
		var normal := load(Locations.asset(GameState.location, "gas-station", "pump-super-normal.png")) as Texture2D
		if base == null or color == null or normal == null:
			push_error("Super pump maps failed to load")
			return
		_super_mat = base.duplicate() as BaseMaterial3D
		_super_mat.albedo_texture = color
		_super_mat.normal_texture = normal
		_super_location = GameState.location
	body.set_surface_override_material(0, _super_mat)
