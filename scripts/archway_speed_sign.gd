extends Node3D

## St. Louis parts-shop fascia: royal blue board, white type, red stripe.


func _init() -> void:
	name = "ArchwaySpeedSign"
	var board := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(4.5, 0.85, 0.08)
	board.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.12, 0.28, 0.62)
	material.roughness = 0.82
	board.material_override = material
	add_child(board)

	var stripe := MeshInstance3D.new()
	var stripe_mesh := BoxMesh.new()
	stripe_mesh.size = Vector3(4.5, 0.07, 0.09)
	stripe.mesh = stripe_mesh
	var stripe_mat := StandardMaterial3D.new()
	stripe_mat.albedo_color = Color(0.78, 0.12, 0.14)
	stripe_mat.roughness = 0.6
	stripe.material_override = stripe_mat
	stripe.position = Vector3(0.0, 0.39, 0.0)
	add_child(stripe)

	var title := Label3D.new()
	title.name = "Title"
	title.text = "ARCHWAY SPEED"
	title.font_size = 48
	title.pixel_size = 0.012
	title.modulate = Color(0.96, 0.97, 0.98)
	title.outline_modulate = Color(0.05, 0.1, 0.22)
	title.outline_size = 8
	title.shaded = false
	title.position = Vector3(0, 0.06, 0.05)
	add_child(title)

	var subtitle := Label3D.new()
	subtitle.name = "Tagline"
	subtitle.text = "AUTO PARTS  •  ST. LOUIS"
	subtitle.font_size = 30
	subtitle.pixel_size = 0.009
	subtitle.modulate = Color(0.92, 0.94, 0.98)
	subtitle.outline_size = 0
	subtitle.shaded = false
	subtitle.position = Vector3(0, -0.52, 0.05)
	add_child(subtitle)
