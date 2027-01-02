@tool
extends EditorScenePostImport
## Import script for models with a "brushed aluminum" material (tools/make_wheels.py). A GLB has
## no way to ask Godot for these:
## - The shine stretches across the brush marks. The mesh's tangents run along the marks, so the
##   amount is negative.
## - The marks fade out with distance instead of shimmering. Pictures embedded in a GLB come in
##   without mipmaps.

const ACROSS := -0.8


func _post_import(scene: Node) -> Object:
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := (node as MeshInstance3D).mesh
		for i: int in mesh.get_surface_count():
			var material := mesh.surface_get_material(i) as StandardMaterial3D
			if material == null or material.resource_name != "brushed aluminum":
				continue
			material.anisotropy_enabled = true
			material.anisotropy = ACROSS
			material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			material.albedo_texture = _with_mipmaps(material.albedo_texture)
			var marks := _with_mipmaps(material.roughness_texture)
			material.roughness_texture = marks
			material.metallic_texture = marks
	return scene


func _with_mipmaps(texture: Texture2D) -> ImageTexture:
	var image := texture.get_image()
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
