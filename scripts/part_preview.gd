extends RefCounted

## A photograph of one catalog part: the same model the garage fits, on its own.

const _EngineAssembly := preload("res://scripts/engine_assembly.gd")
const _UnderCar := preload("res://scripts/under_car.gd")
const _Transmission := preload("res://scripts/transmission.gd")
const _WheelMesh := preload("res://scripts/stl_mesh_instance.gd")

const _ENGINE_MODEL := "res://assets/parts/engine-sbc-350.glb"
const _WEAR_SHADER := preload("res://shaders/part_wear.gdshader")

## The way from a part to the camera that photographs it.
const LOOK_FROM := Vector3(0.85, 0.62, 0.9)
## Between two valve covers, one over the other.
const _STACK_GAP := 0.1

static var _white_tex: Texture2D


## Gives a preview's environment a studio to reflect, which the plain backdrop does not:
## without one, chrome comes out black. The backdrop and the ambient light stay as they are.
static func light_chrome(environment: Environment) -> void:
	var studio := ProceduralSkyMaterial.new()
	studio.sky_top_color = Color(0.95, 0.93, 0.9)
	studio.sky_horizon_color = Color(0.45, 0.42, 0.38)
	studio.ground_horizon_color = Color(0.3, 0.27, 0.23)
	studio.ground_bottom_color = Color(0.1, 0.09, 0.08)
	studio.sun_angle_max = 0.0
	var sky := Sky.new()
	sky.sky_material = studio
	environment.sky = sky
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY


static func build(part: Dictionary, kind: String) -> Node3D:
	match kind:
		"engine":
			return _engine(part)
		"transmission":
			return _gearbox(part)
		"wheels":
			return _wheel(part)
		_:
			return _part(part)


static func _engine(part: Dictionary) -> Node3D:
	var asm := _EngineAssembly.new()
	asm.show_spec(part, {})
	asm.rebuild(GameState.HOOD_ENGINE)
	return asm


## A hood part on its own, on an engine of its family when it has one: the flathead's
## parts are drawn from the flathead's layout.
static func _hood(part: Dictionary) -> Node3D:
	var slot := str(part.get("slot", ""))
	var engine := {"model": _ENGINE_MODEL, "heads": 2, "family": _EngineAssembly.SB_FAMILY}
	# Parts for several families, and the ones for any engine, are shown on the small-block.
	# A part can name the engine whose own it is drawn as (`shown_on`: the one-barrels).
	var family := str(part.get("shown_on", GameState.engine_family(part)))
	if family.is_empty():
		family = _EngineAssembly.SB_FAMILY
	for listed: Dictionary in GameState.ENGINES:
		if not family.is_empty() and GameState.engine_family(listed) == family:
			engine = listed
			break
	var asm := _EngineAssembly.new()
	asm.show_spec(engine, {slot: part})
	asm.all_bolts = true
	asm.rebuild(slot)
	var sb := _EngineAssembly.small_block_of(engine)
	if slot == GameState.SLOT_COVERS and asm.rigs.has(slot) and sb != null:
		_lay_out_covers(asm.rigs[slot] as Node3D, sb)
	elif slot == GameState.SLOT_COVERS and asm.rigs.has(slot):
		# The flat-four's the same way: they face out to the sides already.
		var rig := asm.rigs[slot] as Node3D
		if rig.get_child_count() == 2:
			for i in 2:
				var turn := Basis(Vector3.RIGHT, -0.35) * Basis(Vector3.BACK, PI if i == 0 else 0.0)
				var box := AABB()
				var points := _points(rig.get_child(i) as Node3D, Transform3D(turn, Vector3.ZERO))
				if not points.is_empty():
					box = AABB(points[0], Vector3.ZERO)
				for p in points:
					box = box.expand(p)
				(rig.get_child(i) as Node3D).transform = Transform3D(turn, -box.get_center())
			_stack(rig)
	return asm


## A V8's valve covers one over the other with their faces to the camera and what is on them
## right way up, instead of leaning away from each other an engine's width apart.
static func _lay_out_covers(rig: Node3D, sb: _EngineAssembly.SmallBlock) -> void:
	var lean := Vector2(sb.cover_normal.x, sb.cover_normal.y)
	# From the inner bolts out to the covers' middle.
	var middle := sb.cover_bolt + Vector2(lean.y, -lean.x) * sb.cover_half
	for i in rig.get_child_count():
		var side := 1.0 if i == 0 else -1.0
		var turn := Basis(Vector3.RIGHT, lean.angle() - 0.35) * Basis(Vector3.BACK, PI if side > 0.0 else 0.0)
		var at := _EngineAssembly.fh(Vector3(sb.bank_x(side, 0.0), middle.x * side, middle.y))
		(rig.get_child(i) as Node3D).transform = Transform3D(turn, -(turn * at))
	_stack(rig)


## Raises each of the rig's children clear of the one under it as the camera sees them.
static func _stack(rig: Node3D) -> void:
	# Square to the camera's way and to the engine's length: Z is up here, and -Y toward it.
	var across := Vector3(0.0, LOOK_FROM.y, LOOK_FROM.z).normalized()
	var top := 0.0
	for i in rig.get_child_count():
		var child := rig.get_child(i) as Node3D
		var low := INF
		var high := -INF
		for p in _points(child, child.transform):
			var h := p.dot(across)
			low = minf(low, h)
			high = maxf(high, h)
		if low > high:
			continue
		if i > 0:
			var lift := (top + _STACK_GAP - low) / across.z
			child.position.z += lift
			high += lift * across.z
		top = high


## Every point of the meshes in `node`, with `xf` in place of its own transform.
static func _points(node: Node3D, xf: Transform3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	var shown := node as MeshInstance3D
	if shown != null and shown.mesh != null:
		for surface in shown.mesh.get_surface_count():
			var points: PackedVector3Array = shown.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
			out.append_array(xf * points)
	for child in node.get_children():
		if child is Node3D:
			out.append_array(_points(child as Node3D, xf * (child as Node3D).transform))
	return out


static func _gearbox(part: Dictionary) -> Node3D:
	var shop := _Transmission.new()
	var rig := shop.build_preview(part)
	shop.free()
	return rig


static func _under(part: Dictionary) -> Node3D:
	var shop := _UnderCar.new()
	var rig := shop.build_preview(part)
	shop.free()
	return rig


static func _part(part: Dictionary) -> Node3D:
	var slot := str(part.get("slot", ""))
	if slot == GameState.SLOT_TIRES:
		return _tire(part)
	if GameState.is_hood_kind(slot):
		return _hood(part)
	if GameState.UNDER_CAR_SLOTS.has(slot):
		return _under(part)
	if bool(part.get("mounts", false)):
		return mounts()
	return _block()


## A pair of engine mounts, left and right: a bracket that welds to the frame, the rubber on
## its slope, and the plate over it that bolts to the block.
static func mounts() -> Node3D:
	var root := Node3D.new()
	for side: float in [-1.0, 1.0]:
		var mount := Node3D.new()
		mount.position.x = 0.1 * side
		mount.rotation.y = PI * 0.5 * (side - 1.0)
		root.add_child(mount)
		var bracket := _finish(Color(0.09, 0.09, 0.1), 0.4, 0.45)
		var steel := _finish(Color(0.62, 0.62, 0.64), 0.7, 0.35)
		var rubber := _finish(Color(0.05, 0.05, 0.05), 0.0, 0.9)
		# The frame's side: a foot, a back wall, and the sloped seat on two gussets.
		_piece(mount, _box(Vector3(0.13, 0.008, 0.12)), Transform3D(Basis.IDENTITY, Vector3(0.0, 0.004, 0.0)), bracket)
		_piece(mount, _box(Vector3(0.008, 0.085, 0.12)), Transform3D(Basis.IDENTITY, Vector3(0.061, 0.0425, 0.0)), bracket)
		var slope := Transform3D(Basis(Vector3.BACK, deg_to_rad(32.0)), Vector3(0.002, 0.05, 0.0))
		_piece(mount, _box(Vector3(0.14, 0.008, 0.12)), slope, bracket)
		for z: float in [-0.056, 0.056]:
			var gusset := PrismMesh.new()
			gusset.size = Vector3(0.118, 0.074, 0.008)
			gusset.left_to_right = 1.0
			_piece(mount, gusset, Transform3D(Basis.IDENTITY, Vector3(0.002, 0.045, z)), bracket)
		# On the seat: the rubber between its two plates, and the block's plate above.
		_piece(mount, _box(Vector3(0.084, 0.005, 0.084)), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0065, 0.0)), steel)
		_piece(mount, _box(Vector3(0.076, 0.034, 0.076)), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.026, 0.0)), rubber)
		_piece(mount, _box(Vector3(0.084, 0.005, 0.084)), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0455, 0.0)), steel)
		_piece(mount, _box(Vector3(0.1, 0.008, 0.15)), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.052, 0.0)), bracket)
		_piece(mount, _rod(0.0065, 0.03, 16), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.068, 0.0)), steel)
		_piece(mount, _rod(0.0125, 0.011, 6), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.0615, 0.0)), steel)
		for z: float in [-0.06, 0.06]:
			_piece(mount, _rod(0.0095, 0.008, 6), slope * Transform3D(Basis.IDENTITY, Vector3(0.0, 0.06, z)), steel)
	return root


static func _finish(color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = roughness
	return mat


static func _box(size: Vector3) -> BoxMesh:
	var mesh := BoxMesh.new()
	mesh.size = size
	return mesh


static func _rod(radius: float, height: float, sides: int) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = sides
	mesh.rings = 1
	return mesh


static func _piece(parent: Node3D, mesh: Mesh, at: Transform3D, mat: Material) -> void:
	var piece := MeshInstance3D.new()
	piece.mesh = mesh
	piece.transform = at
	piece.material_override = mat
	parent.add_child(piece)


static func _wheel(part: Dictionary) -> Node3D:
	var path := str(part.get("path", ""))
	if path.is_empty() or not FileAccess.file_exists(path):
		return null
	var root := Node3D.new()
	var mesh := MeshInstance3D.new()
	mesh.set_script(_WheelMesh)
	mesh.set("print_debug", false)
	mesh.set("center_model", true)
	mesh.set("apply_rotation", true)
	mesh.set("stl_path", path)
	mesh.set("auto_scale_to_height", float(part.get("height", 0.5)))
	mesh.set("stl_rotation_degrees", Vector3(0.0, 180.0, 90.0))
	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color(0.62, 0.62, 0.66)
	steel.metallic = 0.72
	steel.roughness = 0.32
	mesh.set("car_material", steel)
	root.add_child(mesh)
	mesh.scale = Vector3.ONE * float(part.get("scale", 1.0))
	root.set_meta(&"wear_round_uv", true)
	return root


static func _tire(part: Dictionary) -> Node3D:
	var root := Node3D.new()
	var style := str(part.get("style", "bias"))
	var slick := style == "slick" or style == "drag"
	var ring := _torus(0.16 if slick else 0.2, 0.36 if slick else 0.33, Color(0.07, 0.07, 0.07), 0.55 if slick else 0.92)
	root.add_child(ring)
	if style == "radial":
		root.add_child(_torus(0.3, 0.335, Color(0.9, 0.9, 0.86), 0.6))
	return root


static func _torus(inner: float, outer: float, color: Color, roughness: float) -> MeshInstance3D:
	var ring := MeshInstance3D.new()
	var mesh := TorusMesh.new()
	mesh.inner_radius = inner
	mesh.outer_radius = outer
	ring.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	ring.material_override = mat
	ring.rotation.x = PI * 0.5
	return ring


## Mixes matte dirt and rust into the part's own surface. `worn` is 0 to 50 percent.
static func apply_wear(root: Node3D, worn: int) -> void:
	var amount := clampf(float(worn) / 50.0, 0.0, 1.0)
	if root == null or amount <= 0.001:
		return
	var cache: Dictionary = {}
	_weather(root, amount, cache)


static func _weather(node: Node, amount: float, cache: Dictionary) -> void:
	if node is MeshInstance3D:
		var mesh := node as MeshInstance3D
		mesh.material_overlay = null
		if mesh.mesh != null:
			_replace_materials(mesh, amount, cache)
	for child: Node in node.get_children():
		_weather(child, amount, cache)


static func _replace_materials(mesh: MeshInstance3D, amount: float, cache: Dictionary) -> void:
	var unwrap := 0.0 if _wants_round_uv(mesh) else 1.0
	if mesh.material_override is BaseMaterial3D:
		mesh.material_override = _worn_material(mesh.material_override as BaseMaterial3D, amount, unwrap, cache)
		return
	for surface: int in mesh.mesh.get_surface_count():
		var mat := mesh.get_active_material(surface)
		if mat is BaseMaterial3D:
			mesh.set_surface_override_material(surface, _worn_material(mat as BaseMaterial3D, amount, unwrap, cache))


static func _worn_material(src: BaseMaterial3D, amount: float, unwrap: float, cache: Dictionary) -> Material:
	var key := "%d:%s" % [src.get_instance_id(), unwrap]
	if cache.has(key):
		return cache[key] as Material
	var mat := ShaderMaterial.new()
	mat.shader = _WEAR_SHADER
	mat.set_shader_parameter(&"albedo_color", src.albedo_color)
	var albedo := src.albedo_texture
	mat.set_shader_parameter(&"albedo_texture", albedo if albedo != null else _white_texture())
	mat.set_shader_parameter(&"metallic", src.metallic)
	mat.set_shader_parameter(&"roughness", src.roughness)
	var metal_tex := src.metallic_texture
	mat.set_shader_parameter(&"use_metallic_tex", metal_tex != null)
	mat.set_shader_parameter(&"metallic_texture", metal_tex if metal_tex != null else _white_texture())
	mat.set_shader_parameter(&"metal_channel", int(src.metallic_texture_channel))
	var rough_tex := src.roughness_texture
	mat.set_shader_parameter(&"use_roughness_tex", rough_tex != null)
	mat.set_shader_parameter(&"roughness_texture", rough_tex if rough_tex != null else _white_texture())
	mat.set_shader_parameter(&"rough_channel", int(src.roughness_texture_channel))
	mat.set_shader_parameter(&"wear", amount)
	mat.set_shader_parameter(&"use_unwrap", unwrap)
	cache[key] = mat
	return mat


static func _wants_round_uv(node: Node) -> bool:
	var here: Node = node
	while here != null:
		if here.has_meta(&"wear_round_uv"):
			return true
		here = here.get_parent()
	return false


static func _white_texture() -> Texture2D:
	if _white_tex != null:
		return _white_tex
	var image := Image.create(1, 1, false, Image.FORMAT_RGB8)
	image.fill(Color.WHITE)
	_white_tex = ImageTexture.create_from_image(image)
	return _white_tex


static func _block() -> Node3D:
	var block := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.42, 0.26, 0.22)
	block.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.45, 0.46, 0.48)
	mat.metallic = 0.6
	mat.roughness = 0.4
	block.material_override = mat
	block.position.y = mesh.size.y * 0.5
	return block
