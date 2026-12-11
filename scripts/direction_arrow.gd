class_name DirectionArrow
extends SubViewportContainer

## Displays a 3D direction arrow at the top of the viewport pointing to the currently
## set destination in free roam mode.

const _ARROW_SCENE := preload("res://assets/locations/common/direction_arrow.glb")
const _ROTATION_SPEED: float = 14.0

var _destination_poi: String = ""
var _viewport: SubViewport
var _arrow_pivot: Node3D
var _current_angle: float = 0.0
var _target_angle: float = 0.0
var _has_target: bool = false


func _init() -> void:
	name = "DirectionArrow"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	stretch = true
	custom_minimum_size = Vector2(300.0, 300.0)
	size = Vector2(300.0, 300.0)
	anchor_left = 0.5
	anchor_right = 0.5
	anchor_top = 0.0
	anchor_bottom = 0.0
	offset_left = -150.0
	offset_right = 150.0
	offset_top = 190.0
	offset_bottom = 490.0
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	grow_vertical = Control.GROW_DIRECTION_END
	z_index = 2
	visible = false

	_build_viewport()


func _build_viewport() -> void:
	var vp := SubViewport.new()
	vp.name = "Viewport"
	vp.handle_input_locally = false
	vp.audio_listener_enable_3d = false
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.size = Vector2i(300, 300)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	_viewport = vp

	var world := Node3D.new()
	world.name = "ArrowWorld"
	vp.add_child(world)

	var env_node := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.0, 0.0, 0.0, 0.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.92, 0.92, 0.92, 1.0)
	env.ambient_light_energy = 0.75
	env_node.environment = env
	world.add_child(env_node)

	var key_light := DirectionalLight3D.new()
	key_light.name = "KeyLight"
	key_light.rotation_degrees = Vector3(-45.0, 30.0, 0.0)
	key_light.light_energy = 1.2
	world.add_child(key_light)

	var fill_light := DirectionalLight3D.new()
	fill_light.name = "FillLight"
	fill_light.rotation_degrees = Vector3(-30.0, -45.0, 0.0)
	fill_light.light_energy = 0.6
	world.add_child(fill_light)

	var cam := Camera3D.new()
	cam.name = "ArrowCamera"
	cam.position = Vector3(0.0, -2.6, 3.4)
	cam.rotation_degrees = Vector3(37.4, 0.0, 0.0)
	cam.fov = 38.0
	cam.current = true
	world.add_child(cam)

	var pivot := Node3D.new()
	pivot.name = "ArrowPivot"
	world.add_child(pivot)
	_arrow_pivot = pivot

	var arrow_inst := _ARROW_SCENE.instantiate() as Node3D
	pivot.add_child(arrow_inst)
	_fit_model(arrow_inst)


func _is_arrow_enabled() -> bool:
	var loop: MainLoop = Engine.get_main_loop()
	if loop is SceneTree:
		var gs: Node = (loop as SceneTree).root.get_node_or_null("GameState")
		if gs != null:
			return bool(gs.get("nav_destination_arrow"))
	return true


## Sets the destination POI ID. If empty or disabled in settings, the arrow is hidden; otherwise, made visible.
func set_destination(poi_id: String) -> void:
	_destination_poi = poi_id
	if poi_id.is_empty() or not _is_arrow_enabled():
		visible = false
		_has_target = false
	else:
		visible = true


func refresh_visibility() -> void:
	if _destination_poi.is_empty() or not _is_arrow_enabled():
		visible = false
		_has_target = false
	else:
		visible = true


func get_destination() -> String:
	return _destination_poi


func is_pointing() -> bool:
	return visible and not _destination_poi.is_empty() and _has_target


func get_current_angle() -> float:
	return _current_angle


func get_target_angle() -> float:
	return _target_angle


## Updates the arrow direction towards target_pos relative to car_pos and camera orientation.
func update_target(car_pos: Vector3, target_pos: Vector3, cam: Camera3D, delta: float) -> void:
	if cam == null or not is_instance_valid(cam):
		update_with_vectors(car_pos, target_pos, Vector3.FORWARD, Vector3.RIGHT, delta)
		return
	var cam_fwd := -cam.global_transform.basis.z
	cam_fwd.y = 0.0
	if cam_fwd.length_squared() > 0.0001:
		cam_fwd = cam_fwd.normalized()
	else:
		cam_fwd = Vector3.FORWARD
	var cam_rgt := cam.global_transform.basis.x
	cam_rgt.y = 0.0
	if cam_rgt.length_squared() > 0.0001:
		cam_rgt = cam_rgt.normalized()
	else:
		cam_rgt = cam_fwd.cross(Vector3.UP).normalized()
	update_with_vectors(car_pos, target_pos, cam_fwd, cam_rgt, delta)


## Updates the arrow direction using explicit forward and right reference vectors.
func update_with_vectors(car_pos: Vector3, target_pos: Vector3, fwd: Vector3, rgt: Vector3, delta: float) -> void:
	var to_target := target_pos - car_pos
	to_target.y = 0.0
	if to_target.length_squared() < 0.25:
		# Very close to destination; hold previous heading
		return

	var fwd_dir := Vector3(fwd.x, 0.0, fwd.z).normalized()
	var rgt_dir := Vector3(rgt.x, 0.0, rgt.z).normalized()
	var fwd_dot := to_target.dot(fwd_dir)
	var rgt_dot := to_target.dot(rgt_dir)
	_target_angle = -atan2(rgt_dot, fwd_dot)
	_has_target = true

	if delta <= 0.0:
		_current_angle = _target_angle
	else:
		_current_angle = lerp_angle(_current_angle, _target_angle, minf(delta * _ROTATION_SPEED, 1.0))

	if _arrow_pivot != null:
		_arrow_pivot.rotation.y = _current_angle


## Fits, centers, and aligns the instantiated model so that it is framed properly
## in the viewport, parallel to the ground (XZ plane), and pointing ahead along +Z.
static func _fit_model(inst: Node3D) -> void:
	var aabb := _compute_local_aabb(inst, Transform3D.IDENTITY)
	if aabb.size.length_squared() < 0.000001:
		return

	# Align primary long axis with +Z and flatten onto XZ plane.
	# If length along Y > length along Z (like the legacy arrow asset):
	# Pitch 90 degrees around X to lay flat along Z.
	# If length along Z is dominant (like the wrench asset):
	# The open-end head is at +Z and ring head at -Z, lying on XZ plane.
	if aabb.size.y > aabb.size.z and aabb.size.y > aabb.size.x:
		inst.rotation_degrees = Vector3(90.0, 180.0, 0.0)
	else:
		inst.rotation_degrees = Vector3(0.0, 180.0, 0.0)

	# Scale model to target length (~2.0 units) to fit the viewport frame
	var max_dim := maxf(aabb.size.x, maxf(aabb.size.y, aabb.size.z))
	if max_dim > 0.0001:
		var target_extent: float = 2.0
		var s := target_extent / max_dim
		inst.scale = Vector3(s, s, s)
		var center := (aabb.position + aabb.size * 0.5) * s
		inst.position = -center


static func _compute_local_aabb(node: Node, parent_transform: Transform3D) -> AABB:
	var total_aabb := AABB()
	var has_first := false
	var local_transform := parent_transform
	if node is Node3D:
		local_transform = parent_transform * (node as Node3D).transform
		if node is VisualInstance3D:
			var visual := node as VisualInstance3D
			var aabb := visual.get_aabb()
			if aabb.size.length_squared() > 0.0:
				var transformed_aabb := local_transform * aabb
				if not has_first:
					total_aabb = transformed_aabb
					has_first = true
				else:
					total_aabb = total_aabb.merge(transformed_aabb)
	for c in node.get_children():
		var child_aabb := _compute_local_aabb(c, local_transform)
		if child_aabb.size.length_squared() > 0.0:
			if not has_first:
				total_aabb = child_aabb
				has_first = true
			else:
				total_aabb = total_aabb.merge(child_aabb)
	return total_aabb
