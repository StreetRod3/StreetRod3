extends RefCounted

## The scenery list's grass tufts, on every style of track: Leartes' grass clump
## (assets/scenery/grass.glb, built by tools/grass_to_glb.py), standing on the ground where it was
## put and turned by its `rot`, in degrees counterclockwise seen from above. A car drives through
## them, so a rival takes no notice.

const _StreetScenery := preload("res://scripts/street_scenery.gd")
const _MODEL := preload("res://assets/scenery/grass.glb")
const KIND := "grass"
## Below this the blades' outline is cut away.
const _ALPHA_CUT := 0.5


static func build(track: Node3D, items: Array[Dictionary]) -> void:
	var xforms := placements(track, items)
	if xforms.is_empty():
		return
	# A quarter meter high, a tuft's shadow hardly shows, and a field of them would double the
	# triangles the sun's shadow map draws.
	_StreetScenery._add_multimesh(track, "Grass", tuft_mesh(), xforms, false)


## Where each tuft stands and how it is turned.
static func placements(track: Node3D, items: Array[Dictionary]) -> Array[Transform3D]:
	var xforms: Array[Transform3D] = []
	for item: Dictionary in items:
		if str(item["kind"]) != KIND:
			continue
		var ground: Vector3 = _StreetScenery._ground(track, float(item["x"]), float(item["y"]))
		xforms.append(Transform3D(Basis(Vector3.UP, deg_to_rad(float(item.get("rot", 0.0)))), ground))
	return xforms


## The tuft's mesh, with its material cut out by its alpha. Its blades have back faces of their
## own, so it is drawn one-sided: two-sided, Godot would turn the back faces' normals down.
static func tuft_mesh() -> Mesh:
	var scene := _MODEL.instantiate()
	var mesh: Mesh = null
	for child: Node in scene.find_children("*", "MeshInstance3D", true, false):
		mesh = (child as MeshInstance3D).mesh.duplicate() as Mesh
		break
	scene.free()
	for i in mesh.get_surface_count():
		var mat := mesh.surface_get_material(i).duplicate() as BaseMaterial3D
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		mat.alpha_scissor_threshold = _ALPHA_CUT
		mat.cull_mode = BaseMaterial3D.CULL_BACK
		# Its normals all point up, so seen low across the ground the sky's reflection greyed it.
		# The tree leaves have none either.
		mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		mesh.surface_set_material(i, mat)
	return mesh
