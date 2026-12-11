extends Control

var _test_files: Array[String] = []
var _test_items: Dictionary = {} # filename -> { "button": Button, "status": Label }
var _output_box: RichTextLabel
var _summary_label: Label
var _run_all_btn: Button
var _filter_edit: LineEdit
var _is_running := false


func _ready() -> void:
	_scan_tests()
	_build_ui()
	_update_summary()


func _scan_tests() -> void:
	_test_files.clear()
	var dir := DirAccess.open("res://tests")
	if dir == null:
		return
	dir.list_dir_begin()
	var file_name := dir.get_next()
	while not file_name.is_empty():
		if not dir.current_is_dir() and file_name.ends_with("_test.gd"):
			_test_files.append(file_name)
		file_name = dir.get_next()
	dir.list_dir_end()
	_test_files.sort()


func _build_ui() -> void:
	anchor_right = 1.0
	anchor_bottom = 1.0

	var bg := ColorRect.new()
	bg.color = Color(0.08, 0.09, 0.12, 1.0)
	bg.anchor_right = 1.0
	bg.anchor_bottom = 1.0
	add_child(bg)

	var main_vbox := VBoxContainer.new()
	main_vbox.anchor_right = 1.0
	main_vbox.anchor_bottom = 1.0
	main_vbox.offset_left = 16.0
	main_vbox.offset_top = 16.0
	main_vbox.offset_right = -16.0
	main_vbox.offset_bottom = -16.0
	main_vbox.add_theme_constant_override(&"separation", 12)
	add_child(main_vbox)

	# Top Bar
	var top_bar := HBoxContainer.new()
	top_bar.add_theme_constant_override(&"separation", 16)
	main_vbox.add_child(top_bar)

	var title := Label.new()
	title.text = "Street Rod 3 · Test Runner"
	title.add_theme_font_size_override(&"font_size", 18)
	title.add_theme_color_override(&"font_color", Color(1.0, 0.85, 0.4))
	top_bar.add_child(title)

	_run_all_btn = Button.new()
	_run_all_btn.text = "▶ Run All Tests"
	_run_all_btn.custom_minimum_size = Vector2(140.0, 32.0)
	_run_all_btn.pressed.connect(_on_run_all_pressed)
	top_bar.add_child(_run_all_btn)

	_filter_edit = LineEdit.new()
	_filter_edit.placeholder_text = "Filter tests..."
	_filter_edit.custom_minimum_size = Vector2(180.0, 32.0)
	_filter_edit.text_changed.connect(_on_filter_changed)
	top_bar.add_child(_filter_edit)

	_summary_label = Label.new()
	_summary_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_summary_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_summary_label.add_theme_color_override(&"font_color", Color(0.7, 0.75, 0.85))
	top_bar.add_child(_summary_label)

	# Main Body: Split between Test List and Output Log
	var split := HSplitContainer.new()
	split.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.split_offset = 420
	main_vbox.add_child(split)

	# Left: Test list
	var list_panel := PanelContainer.new()
	list_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.add_child(list_panel)

	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	list_panel.add_child(scroll)

	var list_vbox := VBoxContainer.new()
	list_vbox.name = "TestListVBox"
	list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_vbox.add_theme_constant_override(&"separation", 4)
	scroll.add_child(list_vbox)

	for test_name: String in _test_files:
		var row := HBoxContainer.new()
		row.name = "Row_" + test_name
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL

		var run_single_btn := Button.new()
		run_single_btn.text = "▶"
		run_single_btn.tooltip_text = "Run " + test_name
		run_single_btn.custom_minimum_size = Vector2(28.0, 26.0)
		var captured_name := test_name
		run_single_btn.pressed.connect(func() -> void: _run_single_test(captured_name))
		row.add_child(run_single_btn)

		var name_lbl := Label.new()
		name_lbl.text = test_name
		name_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		name_lbl.clip_text = true
		row.add_child(name_lbl)

		var status_lbl := Label.new()
		status_lbl.text = "READY"
		status_lbl.custom_minimum_size = Vector2(70.0, 0.0)
		status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		status_lbl.add_theme_color_override(&"font_color", Color(0.5, 0.5, 0.5))
		row.add_child(status_lbl)

		list_vbox.add_child(row)
		_test_items[test_name] = {
			"row": row,
			"btn": run_single_btn,
			"status": status_lbl,
			"name": name_lbl,
		}

	# Right: Output log box
	var out_panel := PanelContainer.new()
	out_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	out_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.add_child(out_panel)

	_output_box = RichTextLabel.new()
	_output_box.bbcode_enabled = true
	_output_box.scroll_following = true
	_output_box.selection_enabled = true
	_output_box.text = "[color=#888888]Select a test or click 'Run All Tests' to view output...[/color]\n"
	out_panel.add_child(_output_box)


func _update_summary() -> void:
	var total := _test_files.size()
	var passed := 0
	var failed := 0
	for item_dict: Dictionary in _test_items.values():
		var status_lbl := item_dict.get("status") as Label
		if status_lbl != null:
			if status_lbl.text == "PASS":
				passed += 1
			elif status_lbl.text == "FAIL":
				failed += 1
	if passed == 0 and failed == 0:
		_summary_label.text = "%d tests available" % total
	else:
		_summary_label.text = "Passed: %d / %d  |  Failed: %d" % [passed, total, failed]


func _on_filter_changed(filter_text: String) -> void:
	var needle := filter_text.strip_edges().to_lower()
	for test_name: String in _test_items:
		var item_dict := _test_items[test_name] as Dictionary
		var row := item_dict.get("row") as Control
		if row != null:
			row.visible = needle.is_empty() or test_name.to_lower().contains(needle)


func _on_run_all_pressed() -> void:
	if _is_running:
		return
	_is_running = true
	_run_all_btn.disabled = true
	_output_box.clear()
	_output_box.append_text("[b][color=#ffff88]=== Running All %d Tests ===[/color][/b]\n\n" % _test_files.size())

	for test_name: String in _test_files:
		var item_dict := _test_items.get(test_name) as Dictionary
		if item_dict != null:
			var row := item_dict.get("row") as Control
			if row != null and not row.visible:
				continue # Skip filtered out tests
		await _execute_test(test_name)

	_output_box.append_text("\n[b][color=#ffff88]=== Completed Test Run ===[/color][/b]\n")
	_run_all_btn.disabled = false
	_is_running = false
	_update_summary()


func _run_single_test(test_name: String) -> void:
	if _is_running:
		return
	_is_running = true
	_run_all_btn.disabled = true
	_output_box.clear()
	await _execute_test(test_name)
	_run_all_btn.disabled = false
	_is_running = false
	_update_summary()


func _execute_test(test_name: String) -> void:
	var item_dict := _test_items.get(test_name) as Dictionary
	var status_lbl: Label = item_dict.get("status") if item_dict != null else null
	if status_lbl != null:
		status_lbl.text = "RUNNING..."
		status_lbl.add_theme_color_override(&"font_color", Color(1.0, 0.8, 0.2))

	_output_box.append_text("[color=#66bbff]▶ Running %s ...[/color]\n" % test_name)
	await get_tree().process_frame

	var godot_bin := OS.get_executable_path()
	var test_path := "tests/" + test_name
	var output: Array = []
	var args: PackedStringArray = PackedStringArray([
		"--headless",
		"--log-file", "/tmp/godot_test.log",
		"--script", test_path
	])

	var exit_code := OS.execute(godot_bin, args, output, true)
	var output_text: String = str(output[0]) if not output.is_empty() else ""

	if exit_code == 0:
		if status_lbl != null:
			status_lbl.text = "PASS"
			status_lbl.add_theme_color_override(&"font_color", Color(0.3, 0.9, 0.4))
		_output_box.append_text("[color=#44dd66]✔ %s PASSED[/color]\n" % test_name)
	else:
		if status_lbl != null:
			status_lbl.text = "FAIL"
			status_lbl.add_theme_color_override(&"font_color", Color(1.0, 0.3, 0.3))
		_output_box.append_text("[color=#ff4444]✘ %s FAILED (exit code %d)[/color]\n" % [test_name, exit_code])

	if not output_text.strip_edges().is_empty():
		_output_box.append_text("[color=#cccccc]%s[/color]\n" % output_text)
	_output_box.append_text("[color=#444444]--------------------------------------------------[/color]\n")
	_update_summary()
	await get_tree().process_frame


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey:
		var key := event as InputEventKey
		if key.pressed and not key.echo and key.keycode == KEY_ESCAPE:
			get_tree().quit(0)
