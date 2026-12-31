extends Node3D

## Restaurant fascia: warm red board, cream type.


func _init() -> void:
	name = "HouseOfPleasureSign"
	var board := MeshInstance3D.new()
	board.name = "Board"
	var mesh := BoxMesh.new()
	# Tall enough for the name and the line under it.
	mesh.size = Vector3(5.2, 1.5, 0.08)
	board.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.62, 0.12, 0.16)
	material.roughness = 0.82
	board.material_override = material
	add_child(board)

	var title := Label3D.new()
	title.name = "Title"
	title.text = "HOUSE OF PLEASURE"
	title.font_size = 42
	title.pixel_size = 0.012
	title.modulate = Color(0.98, 0.9, 0.72)
	title.outline_modulate = Color(0.18, 0.06, 0.06)
	title.outline_size = 8
	title.shaded = false
	title.position = Vector3(0, 0.28, 0.05)
	add_child(title)

	var subtitle := Label3D.new()
	subtitle.name = "Tagline"
	subtitle.text = "RESTAURANT  •  TAKEAWAY"
	subtitle.font_size = 28
	subtitle.pixel_size = 0.009
	subtitle.modulate = Color(0.98, 0.9, 0.72)
	subtitle.outline_modulate = Color(0.18, 0.06, 0.06)
	subtitle.outline_size = 6
	subtitle.shaded = false
	subtitle.position = Vector3(0, -0.32, 0.05)
	add_child(subtitle)
