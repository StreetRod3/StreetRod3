extends Node3D

const _MenuNav := preload("res://scripts/menu_nav.gd")
const _ControlsSetup := preload("res://scripts/controls_setup.gd")
const _GraphicsSetup := preload("res://scripts/graphics_setup.gd")
const _EngineSound := preload("res://scripts/engine_sound.gd")
const _ShopSounds := preload("res://scripts/shop_sounds.gd")
const _SpeechBubble := preload("res://scenes/speech_bubble.tscn")
const _Console := preload("res://scripts/console.gd")
const _CarSale := preload("res://scripts/car_sale.gd")
const _SaveSlots := preload("res://scripts/save_slots.gd")
const _LicensePlate := preload("res://scripts/license_plate.gd")
## The shelf list matches the parts window. An open book fills the screen above the status bar.
const _BOOKS_LIST_SIZE := Vector2(580, 520)
const _BOOKS_PAGE_SIZE := Vector2(1200, 680)
const _BOOKS_LIST_SCROLL_H := 380.0
const _BOOKS_PAGE_SCROLL_H := 520.0
## Top-right graphic on an open book that sets cover-graphics.
const _BOOK_COVER_SIZE := Vector2(320, 155)
const _BOOK_COVER_MARGIN := 18.0
## Wide enough for the name on the left and horsepower, top speed, and the paint on the right.
const _CAR_LIST_HALF_W := 350.0
const _CAR_LIST_INNER_W := 640.0

@onready var _car_pivot: Node3D = $CarPivot
@onready var _camera_pivot: Node3D = $CameraPivot
@onready var _camera_pitch: Node3D = $CameraPivot/Pitch
@onready var _camera: Camera3D = $CameraPivot/Pitch/Camera3D
## Stays on the pivot. The camera itself renders into the view above the status bar.
var _camera_mount: Node3D
var _view_holder: SubViewportContainer
var _view_port: SubViewport

@onready var _clock_menu: Control = $GarageUI/ClockMenu
@onready var _clock_main: Control = $GarageUI/ClockMenu/Panel
@onready var _clock_settings: Control = $GarageUI/ClockMenu/SettingsPanel
@onready var _clock_master: HSlider = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/MasterSlider
@onready var _clock_music: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/MusicCheck
@onready var _clock_music_volume: HSlider = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/MusicSlider
@onready var _clock_arcade: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/ArcadeCheck
@onready var _clock_auto_clutch: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/AutoClutchCheck
@onready var _clock_retro: Button = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/RetroSwitch
@onready var _clock_imperial: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/ImperialCheck
@onready var _clock_skip_cruise: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/SkipCruiseCheck
@onready var _clock_nav_draw_route: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/NavDrawRouteCheck if has_node("$GarageUI/ClockMenu/SettingsPanel/Margin/VBox/NavDrawRouteCheck") else null
@onready var _clock_nav_auto_indicators: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/NavAutoIndicatorsCheck if has_node("$GarageUI/ClockMenu/SettingsPanel/Margin/VBox/NavAutoIndicatorsCheck") else null
@onready var _clock_nav_destination_arrow: CheckBox = $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/NavDestinationArrowCheck if has_node("$GarageUI/ClockMenu/SettingsPanel/Margin/VBox/NavDestinationArrowCheck") else null
@onready var _stats_panel: Control = $GarageUI/StatsPanel
@onready var _spray_menu: Control = $GarageUI/ColorPickerMenu
@onready var _spray_color_picker: ColorPicker = $GarageUI/ColorPickerMenu/Panel/Margin/Body/ColorPicker
@onready var _calendar: StaticBody3D = $InteractCalendar
@onready var _radio: StaticBody3D = $InteractDesk/Shelf/Radio
@onready var _calendar_hint: Label = $GarageUI/CalendarHint
@onready var _garage_ui: CanvasLayer = $GarageUI
@onready var _hud_top: Control = $GarageUI/HudTop
@onready var _hud_car_name: Label = %CarNameLabel
@onready var _hud_cash: Label = %CashLabel
@onready var _hud_bottom: Control = $GarageUI/HudBottom
@onready var _lift: StaticBody3D = $InteractLift
@onready var _vodka: StaticBody3D = $InteractDesk/InteractVodka
@onready var _jack: Node3D = $InteractLift/Jack
@onready var _door_left: Node3D = $InteractDoors/DoorLeft
@onready var _door_right: Node3D = $InteractDoors/DoorRight
@onready var _clock_hour: Node3D = $InteractClock/Face/HourHand
@onready var _clock_minute: Node3D = $InteractClock/Face/MinuteHand
@onready var _clock_second: Node3D = $InteractClock/Face/SecondHand

var _orbiting: bool = false
var _yaw: float = -PI * 0.5
var _pitch: float = 0.24
var _cam_distance: float = CAM_DISTANCE_DEFAULT
var _cam_distance_target: float = CAM_DISTANCE_DEFAULT

# Camera zoom limits (mouse wheel + pinch).
const CAM_DISTANCE_DEFAULT := 4.8
## How much bigger than the bumper its click box is, in meters.
const BUMPER_CLICK_MARGIN := 0.06
## How much bigger than the plate itself a click on it may land.
const PLATE_CLICK_MARGIN := 0.03
## How far in from the bumper's outer face its click box reaches: the bar, its ends and
## guards, but not the mounting irons that run back under the body to the frame.
const BUMPER_CLICK_DEPTH := 0.45
## How far down from the top of the roof its click box reaches: the roof, not the
## windows and doors below it.
const ROOF_CLICK_DEPTH := 0.12
## Height above the floor the camera aims at: about the car's beltline, so the whole
## car and the wall behind it, with its shelves and clock, are in the frame.
const CAM_LOOK_HEIGHT := 1.2
## Inside faces of the walls and ceiling, less a margin. The camera stays in the room.
const ROOM_MIN := Vector3(-5.244, 0.3, -4.422)
const ROOM_MAX := Vector3(3.6, 2.848, 4.422)
const CAM_DISTANCE_MIN := 2.5
const CAM_DISTANCE_MAX := 10.0
# Zoom per notch of the wheel. The release used to zoom too, so a notch went 2 x 0.75.
const ZOOM_STEP := 1.5
const PINCH_SENSITIVITY := 1.5
# How quickly we interpolate camera distance (higher = snappier).
const ZOOM_SMOOTH_SPEED := 12.0

var _stats_label: Label
var _parts_board: Control
var _parts_title: Label
var _parts_list: VBoxContainer
var _parts_status: Label
var _parts_close: Button
var _books_board: Control
var _books_panel: PanelContainer
var _books_logo: TextureRect
var _books_title: Label
var _books_status: Label
var _books_scroll: ScrollContainer
var _books_list: VBoxContainer
var _books_back: Button
var _books_close: Button
var _open_book_id: String = ""
var _parts_show_spares: bool = false
var _parts_show_wheels: bool = false
var _parts_show_tires: bool = false
## The wheels the tire machine is working on, or "" before they are picked.
var _tire_target: String = ""
var _spares_actions: HBoxContainer
var _spares_sell: Button
var _spares_forget: Button
var _spares_group: ButtonGroup
## The spare the list is highlighting. A click only changes this; Sell it offers it.
var _spares_selected: int = -1
var _spares_kind: String = ""
var _spares_id: String = ""
## The buyer's offer for a spare, over the parts board, and what it is for.
var _offer_panel: Control
var _offer_label: Label
var _offer_accept: Button
var _offer_reject: Button
var _offer_kind: String = ""
var _offer_id: String = ""
var _offer_amount: int = 0
var _lift_home: Transform3D
var _bay_busy: bool = false
var _departing: bool = false
var _departure_finished: bool = false
var _departure_destination: String = ""
var _swapping_car: bool = false
## Where the car sits in the bay. Kept while it rolls in from outside.
var _bay_home: Vector3 = Vector3.ZERO
var _calendar_home: Transform3D
var _calendar_blend: float = 0.0
var _calendar_inspecting: bool = false
var _calendar_tween: Tween
var _map: StaticBody3D
var _map_hint: Label
var _map_home: Transform3D
var _map_blend: float = 0.0
var _map_inspecting: bool = false
var _map_tween: Tween
var _radio_home: Transform3D
var _radio_blend: float = 0.0
var _radio_inspecting: bool = false
var _radio_tween: Tween
var _radio_tune_tween: Tween
var _radio_hint: Label
var _radio_drag: String = ""
## The radio fills the view in front of the camera. It is a small set on the shelf.
const _RADIO_INSPECT_SCALE := 4.0
const _RADIO_INSPECT_DISTANCE := 1.42
## Hz added for each pixel the tuning knob is dragged to the right.
const _RADIO_DRAG_HZ := 2.2
## Music volume added for each pixel the volume knob is dragged to the right.
const _RADIO_DRAG_VOL := 0.004
## Each place on the sheet: id, marker, label center, and the label's half size.
var _map_spots: Array[Dictionary] = []
## Number keys while the sheet is up, in order, without the highway sign.
var _map_number_ids: Array[String] = []
## The open doors lead out of town, not to a place in this one.
var _travel_out: bool = false
## The price box's up and down, and the most its five digits hold.
const SALE_PRICE_STEP := 50
const SALE_PRICE_MAX := 99999

var _nav := _MenuNav.new()
## The paint menu's Body and Accent choice; Accent paints the cove or the accent parts, on a car with them (car file model.cove or model.accent).
var _spray_zones: HBoxContainer
var _spray_body_btn: Button
var _spray_cove_btn: Button
## The paint's finish, a list on its own line above Apply: the body's (Gloss, Matte,
## Primer, Metallic, Candy, Pearl, CarFile.PAINT_FINISHES), or while Accent is chosen the
## accent's (the body's six and Vinyl, CarFile.ACCENT_FINISHES).
var _spray_finishes: HBoxContainer
## The color the picker goes to when Primer is chosen for the body.
const PRIMER_GREY := Color(0.45, 0.46, 0.45, 1.0)
var _spray_finish_pick: OptionButton
## The paint menu's presets (car file model.accent.presets), on its own line under the
## finish, for a car with any: picking one puts both its colors in the menu, and Apply
## paints them, with whatever the picker changed on either since.
var _spray_presets: HBoxContainer
var _spray_preset_pick: OptionButton
## The picked preset's colors while the menu is up: {body, accent, accent_is_body}; empty
## when none is picked.
var _spray_preset: Dictionary = {}
var _car_list: Control
var _car_list_rows: VBoxContainer
var _car_list_count: Label
var _car_list_status: Label
var _car_list_switch: Button
var _car_list_sell: Button
var _car_list_forget: Button
var _car_list_group: ButtonGroup
## The car the list is highlighting. A click only changes this; Switch it moves it into the bay.
var _car_list_selected: String = ""
var _car_sale: RefCounted = null
var _sale_car_id: String = ""
var _sale_panel: Control
var _sale_name: Label
var _sale_line: Label
var _sale_ask: HBoxContainer
var _sale_entry: LineEdit
var _sale_buttons: HBoxContainer
var _sale_answers: HBoxContainer
var _sale_offer: Button
var _sale_never: Button
var _sale_take: Button
var _sale_refuse: Button
var _say_bubble: Control
var _say_after: Callable = Callable()
## The ~ prompt, while it is up.
var _console: Control
## The map's "you're already here" line is up.
var _map_here: bool = false
## The engine heard rolling out of and into the bay.
var _engine_sound: AudioStreamPlayer
var _hood: StaticBody3D
var _hood_shape: BoxShape3D
var _under_car: StaticBody3D
var _under_car_shape: BoxShape3D
## Click boxes on the car's bumpers, by end, fitted to the bumper meshes (a stripped one's
## too, so it can be put back).
var _bumper_targets: Dictionary[String, StaticBody3D] = {}
## The box that offers to strip a bumper or put it back, as Street Rod 2's did.
var _bumper_panel: Control
var _bumper_label: Label
var _bumper_do: Button
var _bumper_forget: Button
## The end whose bumper the box is about, "roof" when it offers a chop, "hardtop" when it
## offers to take that off or put it on, or "plate" when
## it offers a vanity plate.
var _bumper_end: String = ""
## Where the vanity plate's text is typed, in the same box; shown only for the plate.
var _plate_edit: LineEdit
## The world box round each plate showing on the car, for clicking on them.
var _plate_boxes: Array[AABB] = []
## Click box on the roof of a car whose roof can be chopped (car file model.roof) or comes
## off (car file `hardtop`).
var _roof_target: StaticBody3D
var _creeper: StaticBody3D
var _tire_machine: StaticBody3D
## Players for the jack, wheels, and tire machine, by sound name.
var _shop_players: Dictionary = {}
var _loss_bubble: Control
## Shown when the player tries to leave and the engine will not run.
var _stall_bubble: Control
## Shown when Switch it is used on the car already in the bay.
var _here_bubble: Control
## Shown once, on the garage visit straight after the last car is sold or lost.
var _gone_bubble: Control
## Shown when the vodka bottle on the desk is clicked.
var _vodka_bubble: Control
## St. Louis only. The takeaway list opened from the plate on the desk.
var _food_board: Control
var _food_list: VBoxContainer
var _food_close: Button
var _tooltip: Label

const _TOOLTIPS := {
	&"clock": "Menu (Q)",
	&"chart": "Parts list",
	&"spares": "Spare parts (L)",
	&"bookshelf": "Bookshelf (B)",
	&"newspaper": "Newspaper (N)",
	&"radio": "Radio (R)",
	&"doors": "Free roam (D)",
	&"spray": "Paint job (P)",
	&"fuel": "Gas station",
	&"hood": "Under the hood (H)",
	&"calendar": "Calendar (X)",
	&"map": "City map (M)",
	&"lift": "Wheels (W)",
	&"tire_machine": "Tire machine (T)",
	&"transmission": "Transmission (A)",
	&"creeper": "Under the car (U)",
	&"vodka": "Wanna drink?",
	&"meal": "Food to eat",
	&"bumper_front": "Front bumper",
	&"bumper_rear": "Rear bumper",
	&"roof": "Roof",
	&"plate": "License plates",
}
const _TOOLTIP_CARS := "Cars (C)"
const _TOOLTIP_NO_ENGINE := "Under the hood — no engine"
const _TOOLTIP_DOORS_NO_ENGINE := "Needs an engine to drive out"
const _TOOLTIP_DOORS_NO_RUN := "Won't start: %s"
const _TOOLTIP_DOORS_NO_GEARBOX := "Needs a transmission to drive out"
const _TOOLTIP_DOORS_LOOSE := "Tighten the transmission bolts to drive out"
const _TOOLTIP_DOORS_NO_TIRES := "Needs tires to drive out"
const _TOOLTIP_DOORS_NO_WHEELS := "Needs wheels to drive out"
const _SLOT_NAMES := {
	"manifold": "Exhaust manifolds",
	"exhaust": "Exhaust",
	"muffler": "Muffler",
	"muffler_left": "Left muffler",
	"differential": "Rear end",
	"springs": "Springs",
	"shocks": "Shocks",
	"tires": "Tires",
	"cam": "Camshaft",
	"barrels": "Cylinders",
	"heads": "Cylinder heads",
	"covers": "Valve covers",
	"intake": "Intake manifold",
	"carb": "Carburetor",
	"carb_2": "Second carburetor",
	"carb_3": "Third carburetor",
	"carb_4": "Fourth carburetor",
	"distributor": "Distributor",
	"air_cleaner": "Air cleaner",
}
## Where the creeper lies on the floor, beside the car on the camera's side.
const _CREEPER_SPOT := Vector3(-1.85, 0.0, -2.15)

const _MONTHS := [
	"", "January", "February", "March", "April", "May", "June",
	"July", "August", "September", "October", "November", "December",
]
const _WEEKDAYS := ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
const _DAYS_IN_MONTH := [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
## The sheet on the back wall, and how far in front of the camera it hangs.
const _MAP_SHEET := Vector2(0.94, 1.26)
const _MAP_DRAW := Vector2(0.86, 1.02)
const _MAP_INSPECT_DISTANCE := 1.55
## Clear pixels above the enlarged sheet. The hint along the bottom is measured from its label.
const _MAP_INSPECT_MARGIN_TOP := 20.0
const _MAP_TITLE_SIZE := 60
const _MAP_TITLE_PIXEL := 0.00135
## Distance from the sheet toward the camera. The enlarged view is sized at that depth.
const _MAP_TITLE_Z := 0.02
const _MAP_ARROW_Z := 0.04
const _MAP_POI_COLOR := {
	"garage": Color(0.78, 0.16, 0.13),
	"drive-in": Color(0.9, 0.1, 0.16),
	"gas-station": Color(0.12, 0.38, 0.78),
	"royal-rods": Color(0.82, 0.58, 0.1),
	"house-of-pleasure": Color(0.72, 0.22, 0.28),
}
## The city's landmarks on the sheet, by kind. Water, parks and lots lie under the rest.
const _MAP_LANDMARK_COLOR := {
	"river": Color(0.34, 0.42, 0.5),
	"park": Color(0.36, 0.52, 0.3),
	"lot": Color(0.48, 0.48, 0.47),
	"arch": Color(0.86, 0.87, 0.9),
	"stadium": Color(0.88, 0.86, 0.82),
	"courthouse": Color(0.9, 0.86, 0.76),
	"church": Color(0.48, 0.22, 0.18),
	"smokestack": Color(0.4, 0.2, 0.15),
}
const _MAP_GROUNDS: Array[String] = ["river", "park", "lot"]
## A river shows only this far past the town, in meters.
const _MAP_RIVER_SHOWN := 40.0
const _MAP_LABEL_NUDGE := {
	"garage": Vector2(-0.09, 0.015),
	"drive-in": Vector2(-0.05, 0.042),
	"gas-station": Vector2(0.0, 0.04),
	"royal-rods": Vector2(0.07, -0.028),
	"house-of-pleasure": Vector2(0.0, 0.04),
}
const _WHEEL_NODES: Array[String] = [
	"WheelFrontLeft", "WheelFrontRight", "WheelBackLeft", "WheelBackRight",
]
const _LIFT_HEIGHT := 0.42
## The tire machine stands against the front wall, ahead of the car. With the car up on
## the jack, the wheels roll straight ahead under it along their own tracks and wait in
## front of the machine, the front pair nearer it.
const _TIRE_MACHINE_SPOT := Vector3(1.0, 0.0, 4.122)
const _TIRE_TABLE_Y := 0.66
const _TIRE_WAIT_Z := {
	"WheelFrontLeft": 5.0,
	"WheelFrontRight": 5.0,
	"WheelBackLeft": 4.2,
	"WheelBackRight": 4.2,
}
const _TIRE_ROLL_SPEED := 5.0
## Rolling radius of a wheel with the game's 225/60R15 tires on, and of a bare rim on its
## flange tips (16.62 in across), in meters.
const _TIRE_RADIUS := 0.3255
const _RIM_RADIUS := 0.211
## The new set waits beside the machine, and the old set piles up on the other side.
const _TIRE_STACK_NEW := Vector3(-0.15, 0.0, 4.172)
const _TIRE_STACK_OLD := Vector3(-1.05, 0.0, 4.172)
const _TIRE_THICK := 0.13
## Wheels start this far apart, so that the wrench is heard on each.
const _T_WRENCH_GAP := 0.3
const _T_WRENCH := 0.4
const _T_TIRE_MOVE := 0.55
const _T_JACK := 0.9
## How far the jack's front wheels reach ahead of its origin, and how far short of the car's
## side they stop.
const _JACK_FRONT := 0.33
const _JACK_GAP := 0.1
const _T_LIFT := 1.0
const _T_DROP := 0.4
const _T_RISE := 0.4
const _T_PAUSE := 0.28
const _T_DOOR_OPEN := 1.25
const _DOOR_SWING := 1.92
const _T_EXIT_DRIVE := 2.7
const _EXIT_DISTANCE := 10.4
const _EXIT_WHEEL_R := 0.27
const _T_EXIT_FADE := 0.5
## Engine note while a car rolls out of the bay or back in.
const _ROLL_RPM_IDLE := 700.0
const _ROLL_RPM_PULL := 2600.0
const _ROLL_VOL_NEAR := -4.0
const _ROLL_VOL_FAR := -16.0

func _ready() -> void:
	GameState.current_scene_path = GameState.scene_garage()
	_stats_label = _stats_panel.get_node("Panel/Margin/VBox/StatsText") as Label
	_reset_clock_menu_page()
	var save_btn := $GarageUI/ClockMenu/Panel/Margin/VBox/SaveBtn as Button
	_mark_switch_button(save_btn)
	save_btn.tooltip_text = "Enter"
	_clock_menu.visible = false
	_stats_panel.visible = false
	_spray_menu.visible = false
	_build_spray_zones()
	_build_parts_board()
	_build_books_board()
	$InteractClock.set_meta(&"garage_interact", &"clock")
	$InteractDesk/InteractChart.set_meta(&"garage_interact", &"chart")
	$InteractDesk/ShelfOther/InteractFolder.set_meta(&"garage_interact", &"spares")
	$InteractBookshelf.set_meta(&"garage_interact", &"bookshelf")
	_refresh_bookshelf_meshes()
	$InteractDesk/InteractNewspaper.set_meta(&"garage_interact", &"newspaper")
	_radio.set_meta(&"garage_interact", &"radio")
	_radio_home = _radio.global_transform
	_build_radio_hint()
	$InteractDoors.set_meta(&"garage_interact", &"doors")
	$InteractSprayPistol.set_meta(&"garage_interact", &"spray")
	$InteractFuelCan.set_meta(&"garage_interact", &"fuel")
	_vodka.set_meta(&"garage_interact", &"vodka")
	var meal := get_node_or_null("InteractDesk/InteractMeal") as StaticBody3D
	if meal != null:
		meal.set_meta(&"garage_interact", &"meal")
		_build_food_board()
	_build_engine_sound()
	_build_hood_target()
	_build_under_car_target()
	_build_bumper_targets()
	_build_roof_target()
	_build_bumper_panel()
	_build_creeper()
	_build_tire_machine()
	_lift.set_meta(&"garage_interact", &"lift")
	_lift_home = _lift.global_transform
	_jack.global_position.y = _floor_top()
	GameState.update_music()
	_calendar.set_meta(&"garage_interact", &"calendar")
	_calendar_home = _calendar.global_transform
	_build_calendar_page()
	_calendar_hint.visible = false
	_build_city_map()
	_hud_top.gui_input.connect(_on_hud_car_stripe_input)
	_build_car_list()
	_build_sale_panel()
	_refresh_hud()
	if GameState.has_active_car():
		_car_pivot.visible = true
		if _car_pivot.has_method(&"set_car_body_color"):
			_car_pivot.set_car_body_color(GameState.car_color)
	else:
		_car_pivot.visible = false
	_build_loss_bubble()
	_build_stall_bubble()
	_build_here_bubble()
	_build_say_bubble()
	_build_gone_bubble()
	_build_vodka_bubble()
	_build_tooltip()
	if GameState.cars_just_gone:
		announce_cars_gone()
	elif GameState.is_ruined():
		_loss_bubble.visible = true
	_cam_distance_target = _cam_distance
	_build_view_above_status()
	_update_camera_transform()

	# Defer so the car's mesh scripts have built their meshes first:
	# align wheels to the floor after meshes are ready.
	call_deferred(&"_align_wheels_to_floor")
	call_deferred(&"_place_bay_targets")
	if _wants_drive_in():
		call_deferred(&"_play_drive_in")

	# If the CarBody emits a signal when its STL finishes loading, connect to it
	var car_body := _car_pivot.get_node_or_null("CarBody") as MeshInstance3D
	if car_body != null and car_body.has_signal("stl_loaded"):
		car_body.connect("stl_loaded", Callable(self, "_on_carbody_stl_loaded"))


func _on_carbody_stl_loaded(_mesh: Variant) -> void:
	# When the CarBody's mesh is ready, re-align wheels to the floor.
	_align_wheels_to_floor()
	_place_bay_targets()


## Height of the floor's drawn surface, which sits a little below its collision box.
func _floor_top() -> float:
	var floor_mesh := $Floor/MeshInstance3D as MeshInstance3D
	var box := _transformed_aabb(floor_mesh.global_transform, floor_mesh.mesh.get_aabb())
	return box.end.y


func _align_wheels_to_floor() -> void:
	var floor_mesh_instance := $Floor/MeshInstance3D as MeshInstance3D
	if _car_pivot.has_method(&"align_wheels_to_floor"):
		_car_pivot.align_wheels_to_floor(floor_mesh_instance)


func _build_loss_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	bubble.visible = false
	$GarageUI.add_child(bubble)
	bubble.call("set_line", "You don't have neither car nor money. You lose!", Vector2(320, 56), 26)
	bubble.call("grab_screen")
	bubble.call("follow_node", _camera, _car_pivot, Vector3(0.0, 1.35, 0.0))
	bubble.connect("pressed", _leave_after_loss)
	_loss_bubble = bubble


func _dismiss_loss_bubble() -> void:
	if _loss_bubble != null:
		_loss_bubble.visible = false


func _build_stall_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	bubble.visible = false
	$GarageUI.add_child(bubble)
	bubble.call("set_line", "Your car's not running, speedy!", Vector2(520, 56), 26)
	bubble.call("grab_screen")
	bubble.call("follow_node", _camera, _car_pivot, Vector3(0.0, 1.35, 0.0))
	bubble.connect("pressed", _dismiss_stall_bubble)
	_stall_bubble = bubble


func _show_stall_bubble() -> void:
	if _stall_bubble != null:
		_stall_bubble.visible = true


func _dismiss_stall_bubble() -> void:
	if _stall_bubble != null:
		_stall_bubble.visible = false


func _build_here_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	bubble.visible = false
	$GarageUI.add_child(bubble)
	bubble.call("set_line", "Here it is!", Vector2(260, 56), 26)
	bubble.call("grab_screen")
	bubble.call("follow_node", _camera, _car_pivot, Vector3(0.0, 1.35, 0.0))
	bubble.connect("pressed", _dismiss_here_bubble)
	_here_bubble = bubble


## A bubble over the bay for a line that changes. A click or a key takes it down and runs `after`.
func _build_say_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	bubble.visible = false
	$GarageUI.add_child(bubble)
	bubble.call("grab_screen")
	bubble.call("follow_node", _camera, _car_pivot, Vector3(0.0, 1.35, 0.0))
	bubble.connect("pressed", _dismiss_say_bubble)
	_say_bubble = bubble


func _say(line: String, after: Callable = Callable()) -> void:
	_say_after = after
	_say_bubble.call("set_line", line, Vector2(260, 56), 26)
	_say_bubble.visible = true


func _dismiss_say_bubble() -> void:
	_map_here = false
	_say_bubble.visible = false
	var after := _say_after
	_say_after = Callable()
	if after.is_valid():
		after.call()


func _show_here_bubble() -> void:
	if _here_bubble != null:
		_here_bubble.visible = true


func _dismiss_here_bubble() -> void:
	if _here_bubble != null:
		_here_bubble.visible = false


func _build_gone_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	bubble.visible = false
	$GarageUI.add_child(bubble)
	bubble.call("set_line", "All cars gone!", Vector2(280, 56), 26)
	bubble.call("grab_screen")
	bubble.call("follow_node", _camera, _car_pivot, Vector3(0.0, 1.35, 0.0))
	bubble.connect("pressed", _dismiss_gone_bubble)
	_gone_bubble = bubble


## The last car was just sold or lost, and this is the garage they came back to.
func announce_cars_gone() -> void:
	if not GameState.take_cars_just_gone():
		return
	if _gone_bubble != null:
		_gone_bubble.visible = true


func _dismiss_gone_bubble() -> void:
	if _gone_bubble != null:
		_gone_bubble.visible = false
	if GameState.is_ruined() and _loss_bubble != null:
		_loss_bubble.visible = true


func _build_food_board() -> void:
	_food_board = Control.new()
	_food_board.name = "FoodBoard"
	_food_board.set_anchors_preset(Control.PRESET_FULL_RECT)
	_food_board.visible = false
	_food_board.mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.05, 0.06, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_food_board.add_child(dim)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(460, 360)
	panel.offset_left = -230
	panel.offset_top = -180
	panel.offset_right = 230
	panel.offset_bottom = 180
	_food_board.add_child(panel)
	var margin := MarginContainer.new()
	margin.add_theme_constant_override(&"margin_left", 16)
	margin.add_theme_constant_override(&"margin_right", 16)
	margin.add_theme_constant_override(&"margin_top", 12)
	margin.add_theme_constant_override(&"margin_bottom", 12)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 8)
	margin.add_child(box)
	var title := Label.new()
	title.text = "Food to eat"
	box.add_child(title)
	_food_list = VBoxContainer.new()
	_food_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_food_list.add_theme_constant_override(&"separation", 8)
	box.add_child(_food_list)
	_food_close = Button.new()
	_food_close.text = "Close"
	_food_close.pressed.connect(_hide_food_board)
	box.add_child(_food_close)
	$GarageUI.add_child(_food_board)


func _show_food_board() -> void:
	if _food_board == null:
		return
	_clock_menu.visible = false
	_spray_menu.visible = false
	_stats_panel.visible = false
	if _parts_board != null:
		_parts_board.visible = false
	if _books_board != null:
		_books_board.visible = false
	if _car_list != null:
		_car_list.visible = false
	_rebuild_food_board()
	_food_board.visible = true
	_sync_menu_nav()


func _hide_food_board() -> void:
	if _food_board == null:
		return
	_food_board.visible = false
	_sync_menu_nav()


func _rebuild_food_board() -> void:
	if _food_list == null:
		return
	for child: Node in _food_list.get_children():
		_food_list.remove_child(child)
		child.free()
	if GameState.equipment.is_empty():
		var empty := Label.new()
		empty.text = "Nothing to eat."
		_food_list.add_child(empty)
		return
	for i: int in GameState.equipment.size():
		var item := GameState.house_menu_item(GameState.equipment[i])
		var row := HBoxContainer.new()
		row.add_theme_constant_override(&"separation", 8)
		_food_list.add_child(row)
		var name_label := Label.new()
		name_label.text = str(item.get("name", GameState.equipment[i]))
		name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(name_label)
		var eat := Button.new()
		eat.text = "Eat now"
		eat.pressed.connect(_eat_food.bind(i))
		row.add_child(eat)


func _eat_food(index: int) -> void:
	GameState.eat_house_food(index)
	_rebuild_food_board()
	_sync_menu_nav()


func _build_vodka_bubble() -> void:
	var bubble := _SpeechBubble.instantiate()
	bubble.visible = false
	$GarageUI.add_child(bubble)
	bubble.call("set_line", "Don't drink and drive, bub!", Vector2(520, 56), 26)
	bubble.call("grab_screen")
	bubble.call("follow_node", _camera, _vodka, Vector3(0.0, 0.46, 0.0))
	bubble.connect("pressed", _dismiss_vodka_bubble)
	_vodka_bubble = bubble


func _show_vodka_bubble() -> void:
	if _vodka_bubble != null:
		_vodka_bubble.visible = true


func _dismiss_vodka_bubble() -> void:
	if _vodka_bubble != null:
		_vodka_bubble.visible = false


func _leave_after_loss() -> void:
	GameState.current_scene_path = GameState.SCENE_MAIN_MENU
	get_tree().change_scene_to_file(GameState.SCENE_MAIN_MENU)


func _process(_delta: float) -> void:
	_update_clock_hands()
	if not _departing and not _swapping_car:
		_camera_pivot.global_position = _car_pivot.global_position

	# Smooth zoom: interpolate distance toward the latest target.
	# (We don't call `_update_camera_transform()` from input handlers so
	# mouse wheel / pinch stays smooth.)
	var delta := _delta
	if absf(_cam_distance - _cam_distance_target) > 0.0001:
		# Exponential smoothing: t = 1 - exp(-k*dt)
		var t := 1.0 - exp(-ZOOM_SMOOTH_SPEED * delta)
		_cam_distance = lerpf(_cam_distance, _cam_distance_target, t)
		_update_camera_transform()
	_update_calendar_transform()
	_update_map_transform()
	_update_radio_transform()
	_update_tooltip()
	if _stats_panel.visible:
		_fill_stats()


func _build_tooltip() -> void:
	_tooltip = Label.new()
	_tooltip.name = "TooltipLabel"
	_tooltip.set_anchors_preset(Control.PRESET_FULL_RECT)
	_tooltip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tooltip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_tooltip.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_tooltip.add_theme_color_override(&"font_color", Color(0.95, 0.9, 0.78, 1))
	_tooltip.add_theme_font_size_override(&"font_size", 22)
	_hud_bottom.add_child(_tooltip)


func _update_tooltip() -> void:
	if _tooltip != null:
		_tooltip.text = _tooltip_text_at_mouse()


func _tooltip_text_at_mouse() -> String:
	if _radio_inspecting:
		return _radio_tooltip()
	if _departing or _bay_busy or _orbiting or _calendar_inspecting or _map_inspecting:
		return ""
	var vp := get_viewport()
	var hovered := vp.gui_get_hovered_control()
	if hovered != null:
		if hovered == _hud_top or _hud_top.is_ancestor_of(hovered):
			return _TOOLTIP_CARS
		return ""
	var kind: Variant = _interact_kind_at(GameState.pointer_position(vp))
	if kind == null:
		return ""
	if _bay_needs_car(kind) and not GameState.has_active_car():
		return ""
	if not GameState.has_engine():
		if kind == &"hood":
			return _TOOLTIP_NO_ENGINE
		if kind == &"doors" or kind == &"fuel":
			return _TOOLTIP_DOORS_NO_ENGINE
	if (kind == &"doors" or kind == &"fuel") and not GameState.engine_runs():
		return _TOOLTIP_DOORS_NO_RUN % GameState.engine_trouble().to_lower().trim_suffix(".")
	if kind == &"doors" and not GameState.has_gearbox():
		return _TOOLTIP_DOORS_NO_GEARBOX
	if kind == &"doors" and not GameState.is_gearbox_bolted():
		return _TOOLTIP_DOORS_LOOSE
	if (kind == &"doors" or kind == &"fuel") and not GameState.has_wheels():
		return _TOOLTIP_DOORS_NO_WHEELS
	if (kind == &"doors" or kind == &"fuel") and not GameState.has_tires():
		return _TOOLTIP_DOORS_NO_TIRES
	return str(_TOOLTIPS.get(kind, ""))


func _interact_kind_at(screen_pos: Vector2) -> Variant:
	var hit := _raycast(screen_pos)
	if _plate_at(screen_pos, hit):
		return &"plate"
	if hit.is_empty():
		return null
	var node := hit.get("collider") as Node
	# The hit can be a child of the tagged body, so walk up to find the meta.
	while node != null:
		if node.has_meta(&"garage_interact"):
			return node.get_meta(&"garage_interact")
		node = node.get_parent()
	return null


## Whether the pointer at `screen_pos` is on one of the car's plates. They sit inside the
## bumpers' click boxes, so a plate wins over its bumper and anything else on the car; it
## loses to whatever stands in front of it.
func _plate_at(screen_pos: Vector2, hit: Dictionary) -> bool:
	if _plate_boxes.is_empty() or not GameState.has_active_car():
		return false
	var from := _camera.project_ray_origin(screen_pos)
	var dir := _camera.project_ray_normal(screen_pos)
	var nearest := INF
	for box in _plate_boxes:
		var at: Variant = box.grow(PLATE_CLICK_MARGIN).intersects_ray(from, dir)
		if at is Vector3:
			nearest = minf(nearest, from.distance_to(at as Vector3))
	if nearest == INF:
		return false
	if hit.is_empty():
		return true
	var node := hit.get("collider") as Node
	while node != null:
		if node.has_meta(&"garage_interact"):
			if _bay_needs_car(node.get_meta(&"garage_interact")):
				return true
			break
		node = node.get_parent()
	return nearest <= from.distance_to(hit.get("position", from) as Vector3)


func _unhandled_input(event: InputEvent) -> void:
	if _departing:
		get_viewport().set_input_as_handled()
		return
	if _loss_bubble != null and _loss_bubble.visible and event.is_action_pressed(&"ui_cancel"):
		_dismiss_loss_bubble()
		get_viewport().set_input_as_handled()
		return
	if _gone_bubble != null and _gone_bubble.visible:
		if event.is_action_pressed(&"ui_cancel"):
			_dismiss_gone_bubble()
		get_viewport().set_input_as_handled()
		return
	if _stall_bubble != null and _stall_bubble.visible:
		if event.is_action_pressed(&"ui_cancel"):
			_dismiss_stall_bubble()
		get_viewport().set_input_as_handled()
		return
	if _here_bubble != null and _here_bubble.visible:
		if event.is_action_pressed(&"ui_cancel"):
			_dismiss_here_bubble()
		get_viewport().set_input_as_handled()
		return
	if _vodka_bubble != null and _vodka_bubble.visible:
		if event.is_action_pressed(&"ui_cancel"):
			_dismiss_vodka_bubble()
		get_viewport().set_input_as_handled()
		return
	if _map_inspecting and event.is_action_pressed(&"ui_cancel"):
		_hang_map()
		get_viewport().set_input_as_handled()
		return
	if _map_inspecting and _map_number_key(event):
		get_viewport().set_input_as_handled()
		return
	if _say_bubble != null and _say_bubble.visible:
		get_viewport().set_input_as_handled()
		return
	if _bay_busy:
		_handle_camera_only(event)
		return
	if event is InputEventKey:
		var key := event as InputEventKey
		if _console != null:
			# The garage's own keys wait while the prompt is up.
			get_viewport().set_input_as_handled()
			return
		if key.pressed and not key.echo and _Console.is_toggle_key(key):
			_open_console()
			get_viewport().set_input_as_handled()
			return
	if _car_sale != null:
		_nav.handle_event(self, event)
		get_viewport().set_input_as_handled()
		return
	if _bumper_panel != null and _bumper_panel.visible:
		if event.is_action_pressed(&"ui_cancel"):
			_close_bumper_panel()
		else:
			_nav.handle_event(self, event)
		get_viewport().set_input_as_handled()
		return
	if _clock_menu.visible and event.is_action_pressed(&"ui_cancel"):
		if _clock_settings.visible:
			_close_clock_settings()
		else:
			_clock_menu.visible = false
			_sync_menu_nav()
		get_viewport().set_input_as_handled()
		return
	if _stats_panel.visible and event.is_action_pressed(&"ui_cancel"):
		_stats_panel.visible = false
		_sync_menu_nav()
		get_viewport().set_input_as_handled()
		return
	if _spray_menu.visible and event.is_action_pressed(&"ui_cancel"):
		_spray_menu.visible = false
		_sync_menu_nav()
		get_viewport().set_input_as_handled()
		return
	if _offer_panel != null and _offer_panel.visible and event.is_action_pressed(&"ui_cancel"):
		_on_offer_rejected()
		get_viewport().set_input_as_handled()
		return
	if _parts_board != null and _parts_board.visible and event.is_action_pressed(&"ui_cancel"):
		_hide_parts_board()
		get_viewport().set_input_as_handled()
		return
	if _food_board != null and _food_board.visible and event.is_action_pressed(&"ui_cancel"):
		_hide_food_board()
		get_viewport().set_input_as_handled()
		return
	if _books_board != null and _books_board.visible and event.is_action_pressed(&"ui_cancel"):
		if not _open_book_id.is_empty():
			_show_books_list()
		else:
			_hide_books_board()
		get_viewport().set_input_as_handled()
		return
	if _car_list != null and _car_list.visible and event.is_action_pressed(&"ui_cancel"):
		_on_car_list_forget()
		get_viewport().set_input_as_handled()
		return
	if _calendar_inspecting and event.is_action_pressed(&"ui_cancel"):
		_hang_calendar()
		get_viewport().set_input_as_handled()
		return
	if _radio_inspecting and event.is_action_pressed(&"ui_cancel"):
		_end_radio_drag()
		_hang_radio()
		get_viewport().set_input_as_handled()
		return

	if _car_list != null and _car_list.visible and _try_car_list_shortcut(event):
		var viewport := get_viewport()
		if viewport != null:
			viewport.set_input_as_handled()
		return

	if _spares_list_open() and _try_spares_shortcut(event):
		var viewport := get_viewport()
		if viewport != null:
			viewport.set_input_as_handled()
		return

	if _books_list_open() and _try_books_shortcut(event):
		var viewport := get_viewport()
		if viewport != null:
			viewport.set_input_as_handled()
		return

	if _nav.handle_event(self, event):
		var viewport := get_viewport()
		if viewport != null:
			viewport.set_input_as_handled()
		return

	if _try_garage_shortcut(event):
		var viewport := get_viewport()
		if viewport != null:
			viewport.set_input_as_handled()
		return

	if _is_reset_zoom_shortcut(event):
		_cam_distance_target = CAM_DISTANCE_DEFAULT
		get_viewport().set_input_as_handled()
		return

	# Pinch gesture zoom (touch / trackpad).
	if event is InputEventMagnifyGesture:
		if _clock_menu.visible or _stats_panel.visible or _spray_menu.visible or (_books_board != null and _books_board.visible) or _pointer_over_ui():
			return
		var mg := event as InputEventMagnifyGesture
		# `factor` grows when fingers spread (zoom in).
		var denom := 1.0 + (mg.factor * PINCH_SENSITIVITY)
		if absf(denom) < 0.0001:
			return
		_cam_distance_target = clampf(_cam_distance_target / denom, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
		get_viewport().set_input_as_handled()
		return

	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_orbiting = mb.pressed
			get_viewport().set_input_as_handled()
			return
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_wheel_zoom(mb)
			get_viewport().set_input_as_handled()
			return
		if mb.button_index == MOUSE_BUTTON_LEFT and not mb.pressed:
			if not _radio_drag.is_empty():
				_end_radio_drag()
				get_viewport().set_input_as_handled()
			return
		if mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed:
			if _clock_menu.visible or _stats_panel.visible or _spray_menu.visible:
				return
			if _car_list != null and _car_list.visible:
				_hide_car_list()
				get_viewport().set_input_as_handled()
				return
			if _calendar_inspecting:
				_hang_calendar()
				get_viewport().set_input_as_handled()
				return
			if _map_inspecting:
				var place := _map_poi_at(mb.position)
				if place.is_empty():
					_hang_map()
				else:
					_choose_map_poi(place)
				get_viewport().set_input_as_handled()
				return
			if _radio_inspecting:
				_on_radio_pressed(mb.position)
				get_viewport().set_input_as_handled()
				return
			_try_interact(mb.position)

	if event is InputEventMouseMotion and not _radio_drag.is_empty():
		var drag := event as InputEventMouseMotion
		if _radio_drag == "volume":
			_drag_radio_volume(drag.relative.x)
		else:
			_drag_radio(drag.relative.x)
		get_viewport().set_input_as_handled()
		return

	if event is InputEventMouseMotion and _orbiting:
		var mm := event as InputEventMouseMotion
		_yaw -= mm.relative.x * 0.005
		_pitch = clampf(_pitch - mm.relative.y * 0.005, 0.1, 1.2)
		_update_camera_transform()
		get_viewport().set_input_as_handled()


## True while the pointer is over a window or other control, which the wheel scrolls, not the camera.
func _pointer_over_ui() -> bool:
	var viewport := get_viewport()
	return viewport != null and viewport.gui_get_hovered_control() != null


## Zooms the camera one step for a notch of the mouse wheel.
## A notch comes as a press and then a release, and only the press zooms. Neither zooms over
## an open window: a scroll list that has nothing left to scroll lets the wheel through to the
## garage, which zoomed the garage behind the window (#118).
func _wheel_zoom(mb: InputEventMouseButton) -> void:
	if not mb.pressed or _pointer_over_ui():
		return
	# Use `factor` when available so trackpads behave better.
	var factor_any: Variant = mb.get(&"factor") # May be missing depending on platform/version.
	var raw_factor: float = 1.0
	if typeof(factor_any) == TYPE_FLOAT or typeof(factor_any) == TYPE_INT:
		raw_factor = float(factor_any)
	var factor := absf(raw_factor)
	if factor < 0.0001:
		factor = 1.0
	var dir := -1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0
	# Some platforms encode scroll direction in `factor`; if the sign disagrees,
	# flip the direction so zoom in/out is consistent.
	if raw_factor < 0.0:
		dir *= -1.0
	_cam_distance_target = clampf(
		_cam_distance_target + dir * ZOOM_STEP * factor,
		CAM_DISTANCE_MIN,
		CAM_DISTANCE_MAX
	)


func _handle_camera_only(event: InputEvent) -> void:
	if event is InputEventMagnifyGesture:
		var mg := event as InputEventMagnifyGesture
		var denom := 1.0 + (mg.factor * PINCH_SENSITIVITY)
		if absf(denom) < 0.0001:
			return
		_cam_distance_target = clampf(_cam_distance_target / denom, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
		get_viewport().set_input_as_handled()
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_orbiting = mb.pressed
			get_viewport().set_input_as_handled()
			return
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_wheel_zoom(mb)
			get_viewport().set_input_as_handled()
		return
	if event is InputEventMouseMotion and _orbiting:
		var mm := event as InputEventMouseMotion
		_yaw -= mm.relative.x * 0.005
		_pitch = clampf(_pitch - mm.relative.y * 0.005, 0.1, 1.2)
		_update_camera_transform()
		get_viewport().set_input_as_handled()


func _try_garage_shortcut(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if key.ctrl_pressed or key.meta_pressed or key.alt_pressed:
		return false
	if _gui_has_text_focus():
		return false
	match key.keycode:
		KEY_N:
			_handle_interact(&"newspaper")
		KEY_M:
			if _map_inspecting:
				_hang_map()
			else:
				_bring_map_forward()
		KEY_R:
			if _radio_inspecting:
				_hang_radio()
			else:
				_bring_radio_forward()
		KEY_P:
			if _spray_menu.visible:
				_spray_menu.visible = false
			else:
				_show_spray_picker()
		KEY_D:
			_handle_interact(&"doors")
		KEY_G:
			_handle_interact(&"fuel")
		KEY_X:
			if _calendar_inspecting:
				_hang_calendar()
			else:
				_bring_calendar_forward()
		KEY_Q:
			if _clock_menu.visible:
				if _clock_settings.visible:
					_close_clock_settings()
				else:
					_clock_menu.visible = false
			else:
				_hide_garage_overlays()
				_clock_menu.visible = true
		KEY_I:
			if _stats_panel.visible:
				_stats_panel.visible = false
			else:
				_show_stats()
		KEY_T:
			if _parts_board != null and _parts_board.visible and _parts_show_tires:
				_hide_parts_board()
			else:
				_handle_interact(&"tire_machine")
		KEY_W:
			if _parts_board != null and _parts_board.visible and _parts_show_wheels:
				_hide_parts_board()
			else:
				_show_wheel_board()
		KEY_L:
			if _parts_board != null and _parts_board.visible and _parts_show_spares:
				_hide_parts_board()
			else:
				_show_spares_board()
		KEY_B:
			if _books_board != null and _books_board.visible:
				_hide_books_board()
			else:
				_show_books_board()
		KEY_H:
			_handle_interact(&"hood")
		KEY_A:
			_handle_interact(&"transmission")
		KEY_U:
			_handle_interact(&"creeper")
		KEY_C:
			if not _car_management_available():
				return false
			_toggle_car_list()
		_:
			return false
	_sync_menu_nav()
	return true


## The bay itself, or the car list already open over it. Other panels keep their own keys.
func _car_management_available() -> bool:
	if _clock_menu.visible or _stats_panel.visible or _spray_menu.visible or _calendar_inspecting or _map_inspecting or _radio_inspecting:
		return false
	if _parts_board != null and _parts_board.visible:
		return false
	if _books_board != null and _books_board.visible:
		return false
	if _offer_panel != null and _offer_panel.visible:
		return false
	if _bumper_panel != null and _bumper_panel.visible:
		return false
	return true


func _open_console() -> void:
	_nav.clear()
	var console: Control = _Console.new()
	# Above the bottom bar, so the bankroll stays in view.
	console.call("add_command", "givebook", "put a book on the bookshelf: givebook <id>", _on_givebook)
	console.call("add_command", "showme", "put every part on the car in the bay in 100% condition", _on_showme)
	console.call("add_command", "tiger", "fill the gas tank with premium gas", _on_tiger)
	console.set("bottom_margin", _hud_bottom.size.y if _hud_bottom.visible else 0.0)
	console.call("add_command", "inherit", "an uncle dies and leaves you money", _on_inherit)
	console.closed.connect(_on_console_closed, CONNECT_DEFERRED)
	_console = console
	_garage_ui.add_child(console)


func _on_console_closed() -> void:
	if _console != null:
		_console.queue_free()
		_console = null
	_sync_menu_nav()


## The console's `givebook <ID>`. Puts the book on the shelf and refreshes open views.
func _on_givebook(arg: String) -> String:
	var line := GameState.give_book(arg)
	_refresh_bookshelf_meshes()
	if _books_board != null and _books_board.visible:
		_rebuild_books_board()
	if _parts_board != null and _parts_board.visible:
		_rebuild_parts_board()
	if _stats_panel != null and _stats_panel.visible:
		_show_stats()
	_refresh_hud()
	return line


## The console's `inherit`. The news stays on the prompt.
func _on_inherit() -> String:
	var news := GameState.inherit_from_uncle()
	_refresh_hud()
	return news


## The console's `showme`. The line stays on the prompt; an open parts list shows the
## new conditions.
func _on_showme() -> String:
	var line := GameState.restore_car_parts()
	if _parts_board != null and _parts_board.visible:
		_rebuild_parts_board()
	return line


## The console's `tiger`. The line stays on the prompt.
func _on_tiger() -> String:
	return GameState.fill_tank_free()


func _gui_has_text_focus() -> bool:
	var focus := get_viewport().gui_get_focus_owner()
	return focus is LineEdit or focus is TextEdit


func _hide_garage_overlays() -> void:
	_hang_radio()
	_reset_clock_menu_page()
	_clock_menu.visible = false
	_stats_panel.visible = false
	_spray_menu.visible = false
	if _parts_board != null:
		_parts_board.visible = false
	if _books_board != null:
		_books_board.visible = false
	if _car_list != null:
		_car_list.visible = false
	if _bumper_panel != null:
		_bumper_panel.visible = false
	_dismiss_here_bubble()
	_sync_menu_nav()


func _reset_clock_menu_page() -> void:
	_clock_main.visible = true
	_clock_settings.visible = false


func _sync_menu_nav() -> void:
	if _bumper_panel != null and _bumper_panel.visible:
		_nav.setup([_bumper_do, _bumper_forget] if _bumper_do.visible else [_bumper_forget])
	elif _clock_menu.visible and _clock_settings.visible:
		var clock_nav_items: Array[Control] = [
			$GarageUI/ClockMenu/SettingsPanel/Margin/VBox/GraphicsBtn,
			_clock_retro,
			_clock_master,
			_clock_music,
			_clock_music_volume,
			_clock_arcade,
			_clock_auto_clutch,
			_clock_imperial,
			_clock_skip_cruise,
		]
		var vbox := $GarageUI/ClockMenu/SettingsPanel/Margin/VBox
		if vbox.has_node("NavDrawRouteCheck"):
			clock_nav_items.append(vbox.get_node("NavDrawRouteCheck") as Control)
		if vbox.has_node("NavAutoIndicatorsCheck"):
			clock_nav_items.append(vbox.get_node("NavAutoIndicatorsCheck") as Control)
		if vbox.has_node("NavDestinationArrowCheck"):
			clock_nav_items.append(vbox.get_node("NavDestinationArrowCheck") as Control)
		clock_nav_items.append($GarageUI/ClockMenu/SettingsPanel/Margin/VBox/ControlsBtn)
		clock_nav_items.append($GarageUI/ClockMenu/SettingsPanel/Margin/VBox/BackBtn)
		_nav.setup(clock_nav_items)
	elif _clock_menu.visible:
		_nav.setup([
			$GarageUI/ClockMenu/Panel/Margin/VBox/SaveBtn,
			$GarageUI/ClockMenu/Panel/Margin/VBox/LoadBtn,
			$GarageUI/ClockMenu/Panel/Margin/VBox/NewBtn,
			$GarageUI/ClockMenu/Panel/Margin/VBox/SettingsBtn,
			$GarageUI/ClockMenu/Panel/Margin/VBox/QuitBtn,
			$GarageUI/ClockMenu/Panel/Margin/VBox/CloseBtn,
		])
		_nav.select(0)
	elif _stats_panel.visible:
		_nav.setup([$GarageUI/StatsPanel/Panel/Margin/VBox/StatsClose])
	elif _spray_menu.visible:
		var spray_buttons: Array = []
		if _spray_zones.visible:
			spray_buttons = [_spray_body_btn, _spray_cove_btn]
		if _spray_finishes.visible:
			spray_buttons.append(_spray_finish_pick)
		if _spray_presets.visible:
			spray_buttons.append(_spray_preset_pick)
		spray_buttons.append_array([
			$GarageUI/ColorPickerMenu/Panel/Margin/Body/Side/HBox/ConfirmBtn,
			$GarageUI/ColorPickerMenu/Panel/Margin/Body/Side/HBox/CancelBtn,
		])
		_nav.setup(spray_buttons)
	elif _offer_panel != null and _offer_panel.visible:
		_nav.setup([_offer_accept, _offer_reject])
	elif _sale_panel != null and _sale_panel.visible:
		_nav.setup(_nav.collect_buttons(_sale_panel))
	elif _parts_board != null and _parts_board.visible:
		_nav.setup(_nav.collect_buttons(_parts_board))
	elif _food_board != null and _food_board.visible:
		_nav.setup(_nav.collect_buttons(_food_board))
	elif _books_board != null and _books_board.visible:
		_nav.setup(_nav.collect_buttons(_books_board))
	elif _car_list != null and _car_list.visible:
		_nav.setup(_nav.collect_buttons(_car_list))
	else:
		_nav.clear()


func _is_reset_zoom_shortcut(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if key.keycode != KEY_0 and key.keycode != KEY_KP_0:
		return false
	if OS.get_name() == "macOS":
		return key.meta_pressed and not key.ctrl_pressed
	return key.ctrl_pressed and not key.meta_pressed


## `yaw_delta` positive turns the view the way a leftward drag does. `zoom_delta` positive moves out.
func nudge_view(yaw_delta: float, zoom_delta: float) -> void:
	if _departing:
		return
	_yaw += yaw_delta
	_cam_distance_target = clampf(_cam_distance_target + zoom_delta, CAM_DISTANCE_MIN, CAM_DISTANCE_MAX)
	_update_camera_transform()


## The 3D view fills the window down to the status bar, so that bar is not drawn on top of the map.
func _build_view_above_status() -> void:
	var layer := CanvasLayer.new()
	layer.name = "ViewLayer"
	layer.layer = -1
	add_child(layer)
	_view_holder = SubViewportContainer.new()
	_view_holder.name = "View"
	_view_holder.set_anchors_preset(Control.PRESET_FULL_RECT)
	_view_holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view_holder.stretch = true
	layer.add_child(_view_holder)
	_view_port = SubViewport.new()
	_view_port.name = "ViewPort"
	_view_port.handle_input_locally = false
	_view_port.gui_disable_input = true
	_view_port.physics_object_picking = false
	_view_port.audio_listener_enable_3d = true
	_view_port.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var root := get_viewport()
	_view_port.msaa_3d = root.msaa_3d
	_view_port.screen_space_aa = root.screen_space_aa
	_view_holder.add_child(_view_port)
	_view_port.own_world_3d = false
	_view_port.world_3d = root.world_3d
	_camera_mount = Marker3D.new()
	_camera_mount.name = "CameraMount"
	_camera_pitch.add_child(_camera_mount)
	_camera_mount.position = _camera.position
	_camera.reparent(_view_port)
	_camera.make_current()
	_fit_view_above_status()
	root.size_changed.connect(_fit_view_above_status)
	_view_holder.resized.connect(_fit_view_above_status)
	# This view is a viewport of its own, so retro mode restyles the container itself.
	var retro := GameState.get_node_or_null(^"RetroMode")
	if retro != null and retro.has_method(&"cover_view"):
		retro.call(&"cover_view", _view_holder)


func _fit_view_above_status() -> void:
	if _view_holder == null or _view_port == null or _hud_bottom == null:
		return
	var bar_h := _hud_bottom.size.y
	if bar_h < 1.0:
		bar_h = -_hud_bottom.offset_top
	var vp := get_viewport().get_visible_rect().size
	var width := maxi(int(round(vp.x)), 2)
	var height := maxi(int(round(vp.y - bar_h)), 2)
	if not is_equal_approx(_view_holder.offset_bottom, -bar_h):
		_view_holder.offset_bottom = -bar_h
	var next := Vector2i(width, height)
	if _view_port.size != next:
		_view_port.size = next


func _update_camera_transform() -> void:
	_camera_pivot.rotation = Vector3.ZERO
	_camera_pivot.rotate_y(_yaw)
	_camera_pitch.rotation = Vector3.ZERO
	_camera_pitch.rotate_object_local(Vector3.RIGHT, -_pitch)
	_camera_mount.position = Vector3(0.0, 0.6, _cam_distance)
	var target := _camera_pivot.global_position + Vector3(0.0, CAM_LOOK_HEIGHT, 0.0)
	_camera.global_position = _inside_room(target, _camera_mount.global_position)
	_camera.look_at(target, Vector3.UP)


## `eye`, pulled in toward `target` until it is inside the walls.
func _inside_room(target: Vector3, eye: Vector3) -> Vector3:
	var t := 1.0
	for axis in 3:
		var reach := eye[axis] - target[axis]
		if absf(reach) < 0.0001:
			continue
		var limit := ROOM_MAX[axis] if reach > 0.0 else ROOM_MIN[axis]
		t = minf(t, clampf((limit - target[axis]) / reach, 0.0, 1.0))
	return target.lerp(eye, t)


func _try_interact(screen_pos: Vector2) -> void:
	var kind: Variant = _interact_kind_at(screen_pos)
	if kind != null:
		_handle_interact(kind)


func _raycast(screen_pos: Vector2) -> Dictionary:
	var from := _camera.project_ray_origin(screen_pos)
	var to := from + _camera.project_ray_normal(screen_pos) * 200.0
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.collide_with_areas = true
	query.collide_with_bodies = true
	return get_world_3d().direct_space_state.intersect_ray(query)


func _handle_interact(kind: Variant) -> void:
	if _bay_busy or _departing:
		return
	if _bay_needs_car(kind) and not GameState.has_active_car():
		return
	match kind:
		&"clock":
			_reset_clock_menu_page()
			_clock_menu.visible = true
			_sync_menu_nav()
		&"chart":
			_show_parts_board()
		&"spares":
			_show_spares_board()
		&"bookshelf":
			_show_books_board()
		&"newspaper":
			get_tree().change_scene_to_file(GameState.SCENE_NEWSPAPER)
		&"radio":
			_bring_radio_forward()
		&"doors":
			_start_drive_out("")
		&"spray":
			_show_spray_picker()
		&"fuel":
			_start_drive_out(GameState.scene_gas_station())
		&"hood":
			_open_hood()
		&"calendar":
			_bring_calendar_forward()
		&"map":
			_bring_map_forward()
		&"lift":
			_show_wheel_board()
		&"tire_machine":
			_show_tire_board()
		&"transmission":
			_open_transmission()
		&"creeper":
			_open_under_car()
		&"vodka":
			_show_vodka_bubble()
		&"meal":
			_show_food_board()
		&"bumper_front":
			_offer_bumper_job("front")
		&"bumper_rear":
			_offer_bumper_job("rear")
		&"roof":
			_offer_roof_job()
		&"plate":
			_offer_plate_job()


func _bay_needs_car(kind: Variant) -> bool:
	match kind:
		&"doors", &"chart", &"spares", &"spray", &"fuel", &"hood", &"lift", &"tire_machine", &"transmission", &"creeper", &"bumper_front", &"bumper_rear", &"roof", &"plate":
			return true
	return false


func _open_transmission() -> void:
	if _bay_busy or _departing or not GameState.has_active_car():
		return
	get_tree().change_scene_to_file(GameState.SCENE_TRANSMISSION)


func _open_hood() -> void:
	if _bay_busy or _departing or not GameState.has_active_car():
		return
	GameState.hood_peek.clear()
	get_tree().change_scene_to_file(GameState.SCENE_HOOD)


func _open_under_car() -> void:
	if _bay_busy or _departing or not GameState.has_active_car():
		return
	get_tree().change_scene_to_file(GameState.SCENE_UNDER_CAR)


func _start_travel() -> void:
	_travel_out = true
	_start_drive_out("")


func _start_drive_out(destination: String) -> void:
	if _departing or _bay_busy:
		_travel_out = false
		return
	if not GameState.engine_runs():
		_travel_out = false
		_show_stall_bubble()
		return
	if not GameState.can_drive():
		_travel_out = false
		return
	_dismiss_stall_bubble()
	var poi := _poi_for_scene(destination)
	if _door_left == null or _door_right == null:
		var leaving := _travel_out
		_travel_out = false
		if leaving:
			GameState.begin_travel()
		elif destination.is_empty():
			GameState.begin_roam(GameState.POI_GARAGE)
		else:
			_go_to_drive_destination(destination, poi)
		return
	_departing = true
	_departure_destination = destination
	_orbiting = false
	_snap_calendar_home()
	_snap_map_home()
	_snap_radio_home()
	_hide_garage_overlays()
	$GarageUI.visible = false
	var door_hit := $InteractDoors/CollisionShape3D as CollisionShape3D
	if door_hit != null:
		door_hit.disabled = true
	await _play_drive_out()
	if not is_instance_valid(self):
		return
	_finish_drive_out()


func _finish_drive_out() -> void:
	if _departure_finished:
		return
	_departure_finished = true
	_stop_roll_engine()
	if _travel_out:
		_travel_out = false
		GameState.begin_travel()
		return
	if _departure_destination.is_empty():
		GameState.begin_roam(GameState.POI_GARAGE)
		return
	_go_to_drive_destination(_departure_destination, _poi_for_scene(_departure_destination))


func _poi_for_scene(destination: String) -> String:
	if destination == GameState.scene_drive_in():
		return GameState.POI_DRIVE_IN
	if destination == GameState.scene_gas_station():
		return GameState.POI_GAS_STATION
	if destination == GameState.scene_royal_rods():
		return GameState.POI_ROYAL_RODS
	if destination == GameState.scene_house_of_pleasure():
		return GameState.POI_HOUSE_OF_PLEASURE
	return ""


func _scene_for_poi(poi: String) -> String:
	if poi == GameState.POI_DRIVE_IN:
		return GameState.scene_drive_in()
	if poi == GameState.POI_GAS_STATION:
		return GameState.scene_gas_station()
	if poi == GameState.POI_ROYAL_RODS:
		return GameState.scene_royal_rods()
	if poi == GameState.POI_HOUSE_OF_PLEASURE:
		return GameState.scene_house_of_pleasure()
	return ""


func _go_to_drive_destination(destination: String, poi: String) -> void:
	if poi.is_empty():
		get_tree().change_scene_to_file(destination)
		return
	GameState.begin_cruise(GameState.POI_GARAGE, poi, destination)


func _snap_calendar_home() -> void:
	_calendar_inspecting = false
	_calendar_hint.visible = false
	_calendar_blend = 0.0
	if _calendar_tween != null:
		_calendar_tween.kill()
	_calendar.global_transform = _calendar_home


func _snap_map_home() -> void:
	if _map == null:
		return
	_map_inspecting = false
	_set_map_hint_visible(false)
	_map_blend = 0.0
	if _map_tween != null:
		_map_tween.kill()
	_map.global_transform = _map_home


func _wants_drive_in() -> bool:
	var arriving := GameState.drive_into_garage
	GameState.drive_into_garage = false
	if not arriving or not GameState.has_active_car() or _door_left == null or _door_right == null:
		return false
	_bay_home = _car_pivot.position
	_car_pivot.position = _bay_home + Vector3(0.0, 0.0, -_EXIT_DISTANCE)
	_door_left.rotation.y = _DOOR_SWING
	_door_right.rotation.y = -_DOOR_SWING
	_bay_busy = true
	_swapping_car = true
	_orbiting = false
	return true


## Doors are already open. The car rolls in from outside, then the doors close.
func _play_drive_in() -> void:
	await _pause(0.35)
	if not is_instance_valid(self):
		return
	await _roll_car(_car_pivot.position, _bay_home, Tween.EASE_OUT)
	if not is_instance_valid(self):
		return
	_car_pivot.position = _bay_home
	_place_bay_targets()
	await _swing_doors(0.0)
	if not is_instance_valid(self):
		return
	_swapping_car = false
	_bay_busy = false


func _play_drive_out() -> void:
	await _swing_doors(_DOOR_SWING)
	if not is_instance_valid(self):
		return
	await _pause(0.18)
	if not is_instance_valid(self):
		return
	var shade := _black_fade_rect()
	var fade := create_tween()
	fade.tween_interval(maxf(_T_EXIT_DRIVE - _T_EXIT_FADE, 0.0))
	fade.tween_property(shade, "color:a", 1.0, _T_EXIT_FADE)
	await _roll_car(_car_pivot.position, _car_pivot.position + Vector3(0.0, 0.0, -_EXIT_DISTANCE), Tween.EASE_IN)
	if is_instance_valid(shade):
		shade.color = Color(0.0, 0.0, 0.0, 1.0)


## Opens (`_DOOR_SWING`) or closes (0) both garage doors.
func _swing_doors(angle: float) -> void:
	var doors := create_tween()
	doors.set_parallel(true)
	doors.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	doors.tween_property(_door_left, "rotation:y", angle, _T_DOOR_OPEN)
	doors.tween_property(_door_right, "rotation:y", -angle, _T_DOOR_OPEN)
	await doors.finished


## Rolls the car along Z from `start` to `end`, spinning the wheels to match.
func _roll_car(start: Vector3, end: Vector3, ease_type: Tween.EaseType) -> void:
	var wheels: Array[Node3D] = []
	var bases: Array[Basis] = []
	for wname in _WHEEL_NODES:
		var wheel := _car_pivot.get_node_or_null(wname) as Node3D
		if wheel == null or not wheel.visible:
			continue
		wheels.append(wheel)
		bases.append(wheel.basis)
	var travel := (start.z - end.z)
	var pulling_away := travel > 0.0
	_start_roll_engine()
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_QUAD).set_ease(ease_type)
	tw.tween_method(_apply_drive_out.bind(start, end, wheels, bases, travel, pulling_away), 0.0, 1.0, _T_EXIT_DRIVE)
	await tw.finished
	for i in wheels.size():
		if is_instance_valid(wheels[i]):
			wheels[i].basis = bases[i]
	_stop_roll_engine()


func _swap_car_in_bay(car_id: String) -> void:
	_bay_busy = true
	_swapping_car = true
	_orbiting = false
	_hide_garage_overlays()
	var bay := _car_pivot.position
	var outside := bay + Vector3(0.0, 0.0, -_EXIT_DISTANCE)
	await _swing_doors(_DOOR_SWING)
	if not is_instance_valid(self):
		return
	if GameState.has_active_car() and _car_pivot.visible:
		await _pause(0.18)
		if not is_instance_valid(self):
			return
		await _roll_car(bay, outside, Tween.EASE_IN)
		if not is_instance_valid(self):
			return
	var err := GameState.select_owned_car(car_id)
	_car_pivot.position = outside
	_apply_active_car_visual()
	_refresh_hud()
	if err.is_empty() and GameState.has_active_car():
		await _pause(0.3)
		if not is_instance_valid(self):
			return
		await _roll_car(outside, bay, Tween.EASE_OUT)
		if not is_instance_valid(self):
			return
	_car_pivot.position = bay
	_place_bay_targets()
	await _swing_doors(0.0)
	if not is_instance_valid(self):
		return
	_swapping_car = false
	_bay_busy = false


func _apply_drive_out(t: float, start: Vector3, end: Vector3, wheels: Array[Node3D], bases: Array[Basis], travel: float, pulling_away: bool) -> void:
	_car_pivot.position = start.lerp(end, t)
	# Local +Y is the axle. Positive spin rolls the tire for travel toward -Z.
	var spin := (travel * t) / _EXIT_WHEEL_R
	for i in wheels.size():
		var wheel := wheels[i]
		if not is_instance_valid(wheel):
			continue
		wheel.basis = bases[i] * Basis(Vector3.UP, spin)
	var span := maxf(absf(end.z - start.z), 0.001)
	var away := clampf(absf(_car_pivot.position.z - maxf(start.z, end.z)) / span, 0.0, 1.0)
	_update_roll_engine(t, pulling_away, away)


func _start_roll_engine() -> void:
	if _engine_sound == null or not _engine_sound.has_method(&"set_state") or not GameState.has_engine():
		return
	GameState.set_music_dimmed(true)
	_engine_sound.volume_db = _ROLL_VOL_NEAR
	_engine_sound.call(&"set_state", _ROLL_RPM_IDLE, 0.15, false)


func _update_roll_engine(t: float, pulling_away: bool, away: float) -> void:
	if _engine_sound == null or not _engine_sound.playing:
		return
	var rpm := lerpf(_ROLL_RPM_IDLE, _ROLL_RPM_PULL, t)
	var throttle := lerpf(0.3, 0.9, t)
	if not pulling_away:
		rpm = lerpf(_ROLL_RPM_PULL, _ROLL_RPM_IDLE, t)
		throttle = lerpf(0.55, 0.0, t)
	_engine_sound.volume_db = lerpf(_ROLL_VOL_NEAR, _ROLL_VOL_FAR, away)
	_engine_sound.call(&"set_state", rpm, throttle, false)


func _stop_roll_engine() -> void:
	if _engine_sound != null:
		_engine_sound.volume_db = -6.0
		if _engine_sound.playing:
			_engine_sound.stop()
	GameState.set_music_dimmed(false)


func _black_fade_rect() -> ColorRect:
	var layer := CanvasLayer.new()
	layer.layer = 20
	add_child(layer)
	var shade := ColorRect.new()
	shade.color = Color(0.0, 0.0, 0.0, 0.0)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(shade)
	return shade


func _show_spray_picker() -> void:
	if not GameState.car_body_paintable():
		_say("That paint's baked on.")
		return
	# Hide other garage overlays so clicks go to the picker.
	_clock_menu.visible = false
	_stats_panel.visible = false
	if _parts_board != null:
		_parts_board.visible = false
	if _books_board != null:
		_books_board.visible = false
	if _car_list != null:
		_car_list.visible = false
	_spray_zones.visible = GameState.car_has_cove()
	_spray_body_btn.button_pressed = true
	_spray_color_picker.color = GameState.car_color
	_show_spray_finish()
	_show_spray_presets()
	_spray_menu.visible = true
	_sync_menu_nav()


func _build_spray_zones() -> void:
	# The column right of the color picker: the title, then these two rows, then Apply
	# and Cancel at the foot.
	var vbox := $GarageUI/ColorPickerMenu/Panel/Margin/Body/Side as VBoxContainer
	_spray_zones = HBoxContainer.new()
	_spray_zones.alignment = BoxContainer.ALIGNMENT_CENTER
	var group := ButtonGroup.new()
	_spray_body_btn = Button.new()
	_spray_body_btn.text = "Body"
	_spray_cove_btn = Button.new()
	_spray_cove_btn.text = "Accent"
	for btn: Button in [_spray_body_btn, _spray_cove_btn]:
		btn.toggle_mode = true
		btn.button_group = group
		btn.custom_minimum_size = Vector2(110, 0)
		_spray_zones.add_child(btn)
	_spray_body_btn.button_pressed = true
	_spray_body_btn.pressed.connect(_on_spray_zone_pressed)
	_spray_cove_btn.pressed.connect(_on_spray_zone_pressed)
	vbox.add_child(_spray_zones)
	vbox.move_child(_spray_zones, 1)
	_spray_zones.visible = false
	_spray_finishes = HBoxContainer.new()
	_spray_finishes.alignment = BoxContainer.ALIGNMENT_CENTER
	var label := Label.new()
	label.text = "Finish"
	_spray_finishes.add_child(label)
	_spray_finish_pick = OptionButton.new()
	_spray_finish_pick.item_selected.connect(_on_spray_finish_selected)
	_spray_finish_pick.custom_minimum_size = Vector2(140, 0)
	_spray_finishes.add_child(_spray_finish_pick)
	vbox.add_child(_spray_finishes)
	vbox.move_child(_spray_finishes, _spray_zones.get_index() + 1)
	_spray_finishes.visible = false
	_spray_presets = HBoxContainer.new()
	_spray_presets.alignment = BoxContainer.ALIGNMENT_CENTER
	var preset_label := Label.new()
	preset_label.text = "Preset"
	_spray_presets.add_child(preset_label)
	_spray_preset_pick = OptionButton.new()
	_spray_preset_pick.item_selected.connect(_on_spray_preset_selected)
	_spray_preset_pick.custom_minimum_size = Vector2(140, 0)
	_spray_presets.add_child(_spray_preset_pick)
	vbox.add_child(_spray_presets)
	vbox.move_child(_spray_presets, _spray_finishes.get_index() + 1)
	_spray_presets.visible = false


## The preset list, for a car with presets: "Pick one", then each preset's name.
func _show_spray_presets() -> void:
	_spray_preset = {}
	var presets := GameState.car_paint_presets()
	_spray_presets.visible = _spray_zones.visible and not presets.is_empty()
	_spray_preset_pick.clear()
	_spray_preset_pick.add_item("Pick one")
	for preset: Dictionary in presets:
		_spray_preset_pick.add_item(str(preset["name"]))
	_spray_preset_pick.select(0)


func _on_spray_preset_selected(at: int) -> void:
	var presets := GameState.car_paint_presets()
	if at <= 0 or at > presets.size():
		_spray_preset = {}
		return
	var preset := presets[at - 1]
	var body: Color = preset["body"] if bool(preset["has_body"]) else GameState.car_color
	_spray_preset = {
		"body": body,
		"accent": body if bool(preset["accent_is_body"]) else preset["accent"],
		"accent_is_body": bool(preset["accent_is_body"]),
	}
	_spray_color_picker.color = _spray_preset["accent"] if _spraying_accent() else body


## Keeps what the picker shows as the picked preset's color for that zone; an accent
## that follows the body stops following it once it is changed.
func _keep_spray_preset_zone(accent: bool) -> void:
	var color := _spray_color_picker.color
	if not accent:
		_spray_preset["body"] = color
	elif not (bool(_spray_preset["accent_is_body"]) and color.is_equal_approx(_spray_preset["body"])):
		_spray_preset["accent_is_body"] = false
		_spray_preset["accent"] = color


## Whether the paint menu is on the accent (or cove) rather than the body.
func _spraying_accent() -> bool:
	return _spray_zones.visible and _spray_cove_btn.button_pressed


## The finishes the list offers for the zone being painted.
func _spray_finish_names() -> Array[String]:
	return CarFile.ACCENT_FINISHES if _spraying_accent() else CarFile.PAINT_FINISHES


## The finish list, filled for the zone being painted and set to its present finish.
func _show_spray_finish() -> void:
	var changed := not _spray_finishes.visible
	_spray_finishes.visible = true
	var names := _spray_finish_names()
	_spray_finish_pick.clear()
	for finish: String in names:
		_spray_finish_pick.add_item(finish.capitalize())
	var now := GameState.car_accent_finish_now() if _spraying_accent() else GameState.car_paint_finish
	_spray_finish_pick.select(maxi(0, names.find(now)))
	if changed and _spray_menu.visible:
		_sync_menu_nav()


func _chosen_spray_finish() -> String:
	var names := _spray_finish_names()
	var at := _spray_finish_pick.selected
	if at < 0 or at >= names.size():
		return GameState.car_accent_finish_now() if _spraying_accent() else GameState.car_paint_finish
	return names[at]


## Picking Primer puts the color at primer grey, which can still be changed (to red
## oxide, say).
func _on_spray_finish_selected(_at: int) -> void:
	if _chosen_spray_finish() == "primer":
		_spray_color_picker.color = PRIMER_GREY


## The picker shows the chosen zone's paint; an unpainted cove shows the body's, an
## unpainted accent the car file's accent color.
func _on_spray_zone_pressed() -> void:
	if not _spray_preset.is_empty():
		# The zone just left is the other one.
		_keep_spray_preset_zone(not _spraying_accent())
		var body: Color = _spray_preset["body"]
		var accent: Color = body if bool(_spray_preset["accent_is_body"]) else _spray_preset["accent"]
		_spray_color_picker.color = accent if _spraying_accent() else body
		_show_spray_finish()
		return
	var cove := GameState.car_cove_color
	if not _spray_cove_btn.button_pressed:
		_spray_color_picker.color = GameState.car_color
	elif cove.a > 0.5:
		_spray_color_picker.color = cove
	else:
		_spray_color_picker.color = GameState.car_unpainted_accent()
	_show_spray_finish()


func _on_spray_confirm_pressed() -> void:
	if not _spray_preset.is_empty():
		_keep_spray_preset_zone(_spraying_accent())
		var body: Color = _spray_preset["body"]
		GameState.set_car_color(body)
		GameState.set_car_cove_color(body if bool(_spray_preset["accent_is_body"]) else _spray_preset["accent"])
		if _spraying_accent():
			GameState.set_car_accent_finish(_chosen_spray_finish())
		else:
			GameState.set_car_paint_finish(_chosen_spray_finish())
		_spray_preset = {}
	elif _spray_zones.visible and _spray_cove_btn.button_pressed:
		GameState.set_car_cove_color(_spray_color_picker.color)
		GameState.set_car_accent_finish(_chosen_spray_finish())
	else:
		GameState.set_car_color(_spray_color_picker.color)
		GameState.set_car_paint_finish(_chosen_spray_finish())
	# Update the preview immediately.
	if _car_pivot.has_method(&"set_car_body_color"):
		_car_pivot.set_car_body_color(GameState.car_color)
	_spray_menu.visible = false
	_sync_menu_nav()


func _on_spray_cancel_pressed() -> void:
	_spray_menu.visible = false
	_sync_menu_nav()


func _build_parts_board() -> void:
	var root := Control.new()
	root.name = "PartsBoard"
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.05, 0.06, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.custom_minimum_size = Vector2(580, 520)
	panel.offset_left = -290
	panel.offset_top = -260
	panel.offset_right = 290
	panel.offset_bottom = 260
	root.add_child(panel)
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 16)
	margin.add_theme_constant_override("margin_right", 16)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_bottom", 12)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	margin.add_child(box)
	_parts_title = Label.new()
	_parts_title.text = "On the car"
	box.add_child(_parts_title)
	_parts_status = Label.new()
	_parts_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_parts_status)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.custom_minimum_size = Vector2(0, 380)
	box.add_child(scroll)
	_parts_list = VBoxContainer.new()
	_parts_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_parts_list.add_theme_constant_override("separation", 10)
	scroll.add_child(_parts_list)
	_spares_actions = HBoxContainer.new()
	_spares_actions.add_theme_constant_override(&"separation", 8)
	_spares_actions.visible = false
	_spares_sell = _car_list_action("Sell it", _on_spares_sell)
	_spares_forget = _car_list_action("Forget it", _on_spares_forget)
	_mark_switch_button(_spares_sell)
	_spares_sell.tooltip_text = "S or Enter"
	_spares_forget.tooltip_text = "Esc"
	_spares_actions.add_child(_spares_sell)
	_spares_actions.add_child(_spares_forget)
	box.add_child(_spares_actions)
	_parts_close = Button.new()
	_parts_close.text = "Close"
	_parts_close.pressed.connect(_hide_parts_board)
	box.add_child(_parts_close)
	_build_offer_panel(root)
	$GarageUI.add_child(root)
	_parts_board = root


## A buyer's offer over the parts board: what they would pay, and take it or leave it.
func _build_offer_panel(parent: Control) -> void:
	var shade := ColorRect.new()
	shade.color = Color(0.0, 0.0, 0.0, 0.45)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	shade.visible = false
	parent.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.add_child(center)
	var panel := PanelContainer.new()
	center.add_child(panel)
	var margin := MarginContainer.new()
	for side: String in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
		margin.add_theme_constant_override(side, 18)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	margin.add_child(box)
	_offer_label = Label.new()
	_offer_label.custom_minimum_size = Vector2(380, 0)
	_offer_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_offer_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_offer_label)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	box.add_child(row)
	_offer_accept = Button.new()
	_offer_accept.custom_minimum_size = Vector2(120, 0)
	_offer_accept.pressed.connect(_on_offer_accepted)
	row.add_child(_offer_accept)
	_offer_reject = Button.new()
	_offer_reject.text = "Reject"
	_offer_reject.custom_minimum_size = Vector2(120, 0)
	_offer_reject.pressed.connect(_on_offer_rejected)
	row.add_child(_offer_reject)
	_offer_panel = shade


func _on_sell_part(kind: String, part_id: String) -> void:
	var err := GameState.sell_trouble(kind, part_id)
	if not err.is_empty():
		_parts_status.text = err
		return
	var item := GameState.listing_for(kind, part_id)
	var list := GameState.spare_condition_list(kind, part_id)
	var condition := list[list.size() - 1] if not list.is_empty() else 1.0
	_offer_kind = kind
	_offer_id = part_id
	_offer_amount = GameState.sell_offer(kind, part_id)
	var new_price := int(item.get("price", 0))
	var what := str(item.get("name", "part"))
	if kind == "wheels":
		var tires := GameState.tires_sold_with_wheels(part_id)
		if not tires.is_empty():
			new_price += int(tires.get("price", 0))
			what += ", with %s on them," % str(tires.get("name", "tires"))
	_offer_label.text = "A buyer looks over your %s (%d%%) and offers $%d.\nThe paper sells them new for $%d." % [
		what, roundi(condition * 100.0), _offer_amount, new_price]
	_offer_accept.text = "Accept $%d" % _offer_amount
	_offer_panel.visible = true
	_sync_menu_nav()
	_offer_accept.grab_focus()


func _on_offer_accepted() -> void:
	var name := str(GameState.listing_for(_offer_kind, _offer_id).get("name", "part"))
	var err := GameState.sell_spare(_offer_kind, _offer_id, _offer_amount)
	_offer_panel.visible = false
	_rebuild_parts_board()
	_parts_status.text = err if not err.is_empty() else "Sold the %s for $%d." % [name, _offer_amount]
	_refresh_hud()
	_sync_menu_nav()
	_focus_spares_sell()


func _on_offer_rejected() -> void:
	_offer_panel.visible = false
	_parts_status.text = "You turned down $%d. Sell again for another offer." % _offer_amount
	_sync_menu_nav()
	_focus_spares_sell()


func _show_parts_board() -> void:
	_parts_show_spares = false
	_parts_show_wheels = false
	_parts_show_tires = false
	_clock_menu.visible = false
	_spray_menu.visible = false
	_stats_panel.visible = false
	if _books_board != null:
		_books_board.visible = false
	if _car_list != null:
		_car_list.visible = false
	_rebuild_parts_board()
	_parts_board.visible = true
	_sync_menu_nav()


func _show_spares_board() -> void:
	_parts_show_spares = true
	_parts_show_wheels = false
	_parts_show_tires = false
	_clock_menu.visible = false
	_spray_menu.visible = false
	_stats_panel.visible = false
	if _books_board != null:
		_books_board.visible = false
	if _car_list != null:
		_car_list.visible = false
	_rebuild_parts_board()
	_parts_board.visible = true
	_sync_menu_nav()
	_focus_spares_sell()


## The tire machine's list, on the wheels named or else asking which.
func _show_tire_board(wheel_id: String = "") -> void:
	if _bay_busy:
		return
	_show_wheel_board()
	_parts_show_wheels = false
	_parts_show_tires = true
	_tire_target = wheel_id
	_rebuild_parts_board()
	_sync_menu_nav()


func _show_wheel_board() -> void:
	if _bay_busy:
		return
	_parts_show_spares = false
	_parts_show_tires = false
	_parts_show_wheels = true
	_clock_menu.visible = false
	_spray_menu.visible = false
	_stats_panel.visible = false
	if _books_board != null:
		_books_board.visible = false
	if _car_list != null:
		_car_list.visible = false
	_rebuild_parts_board()
	_parts_board.visible = true
	_sync_menu_nav()


func _hide_parts_board() -> void:
	_offer_panel.visible = false
	_parts_board.visible = false
	_sync_menu_nav()


func _build_books_board() -> void:
	var root := Control.new()
	root.name = "BooksBoard"
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.visible = false
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.05, 0.06, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	root.add_child(panel)
	_books_panel = panel
	_set_books_panel_size(false)
	var logo_host := Control.new()
	logo_host.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo_host.z_index = 1
	panel.add_child(logo_host)
	var logo := TextureRect.new()
	logo.name = "BookCover"
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	logo.offset_left = -_BOOK_COVER_MARGIN - _BOOK_COVER_SIZE.x
	logo.offset_top = _BOOK_COVER_MARGIN
	logo.offset_right = -_BOOK_COVER_MARGIN
	logo.offset_bottom = _BOOK_COVER_MARGIN + _BOOK_COVER_SIZE.y
	logo.visible = false
	logo_host.add_child(logo)
	_books_logo = logo
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 16)
	margin.add_theme_constant_override("margin_right", 16)
	margin.add_theme_constant_override("margin_top", 12)
	margin.add_theme_constant_override("margin_bottom", 12)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	margin.add_child(box)
	_books_title = Label.new()
	_books_title.text = "Bookshelf"
	box.add_child(_books_title)
	_books_status = Label.new()
	_books_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_books_status)
	_books_scroll = ScrollContainer.new()
	_books_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_books_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_books_scroll.custom_minimum_size = Vector2(0, _BOOKS_LIST_SCROLL_H)
	box.add_child(_books_scroll)
	_books_list = VBoxContainer.new()
	_books_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_books_list.add_theme_constant_override("separation", 10)
	_books_scroll.add_child(_books_list)
	var actions := HBoxContainer.new()
	actions.add_theme_constant_override(&"separation", 8)
	_books_back = Button.new()
	_books_back.text = "Back"
	_books_back.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_books_back.visible = false
	_books_back.pressed.connect(_show_books_list)
	actions.add_child(_books_back)
	_books_close = Button.new()
	_books_close.text = "Close"
	_books_close.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_books_close.pressed.connect(_hide_books_board)
	actions.add_child(_books_close)
	box.add_child(actions)
	$GarageUI.add_child(root)
	_books_board = root


func _set_books_panel_size(page: bool) -> void:
	if _books_panel == null:
		return
	var size := _BOOKS_PAGE_SIZE if page else _BOOKS_LIST_SIZE
	_books_panel.custom_minimum_size = size
	_books_panel.offset_left = -size.x * 0.5
	_books_panel.offset_right = size.x * 0.5
	_books_panel.offset_top = -size.y * 0.5
	_books_panel.offset_bottom = size.y * 0.5
	if _books_scroll != null:
		var scroll_h := _BOOKS_PAGE_SCROLL_H if page else _BOOKS_LIST_SCROLL_H
		_books_scroll.custom_minimum_size = Vector2(0, scroll_h)
	if _books_title != null:
		if page:
			_books_title.add_theme_font_size_override("font_size", 26)
		else:
			_books_title.remove_theme_font_size_override("font_size")


func _show_books_board() -> void:
	_hang_calendar()
	_hang_map()
	_hide_garage_overlays()
	_open_book_id = ""
	_rebuild_books_board()
	_books_board.visible = true
	_sync_menu_nav()


func _show_books_list() -> void:
	_open_book_id = ""
	_rebuild_books_board()
	_sync_menu_nav()


func _hide_books_board() -> void:
	_open_book_id = ""
	_books_board.visible = false
	_sync_menu_nav()


func _on_book_read(book_id: String) -> void:
	_open_book_id = book_id
	_rebuild_books_board()
	_sync_menu_nav()


func _refresh_bookshelf_meshes() -> void:
	var shelf := get_node_or_null("InteractBookshelf") as Node3D
	if shelf == null:
		return
	var shown := GameState.shelf_book_count()
	var index := 0
	for child: Node in shelf.get_children():
		if child is MeshInstance3D and child.name.begins_with("Book"):
			(child as MeshInstance3D).visible = index < shown
			index += 1


func _rebuild_books_board() -> void:
	for child: Node in _books_list.get_children():
		_books_list.remove_child(child)
		child.queue_free()
	if not _open_book_id.is_empty():
		var book := GameState.book_by_id(_open_book_id)
		if not book.is_empty():
			_set_books_panel_size(true)
			_rebuild_book_pages(book)
			_books_back.visible = true
			_books_scroll.scroll_vertical = 0
			return
		_open_book_id = ""
	_set_books_panel_size(false)
	_books_title.text = "Bookshelf"
	var books := GameState.shelf_books()
	if GameState.owned_books().is_empty():
		_books_status.text = ""
	else:
		_books_status.text = "Books on the shelf improve every car you own."
	for i: int in books.size():
		var item: Dictionary = books[i]
		var book_id := str(item.get("id", ""))
		var title := str(item.get("title", "Book"))
		var copies := GameState.book_count(book_id)
		var heading := "%d.  %s" % [i + 1, title]
		if copies > 1 and not GameState.SHELF_FIXTURES.has(book_id):
			heading += "  ×%d" % copies
		var effect := GameState.book_effect_text(item)
		var description := str(item.get("description", ""))
		var details: Array[String] = [heading]
		if not effect.is_empty():
			details.append(effect)
		if not description.is_empty():
			details.append(description)
		_books_list.add_child(_action_row("\n".join(details), "Read", _on_book_read.bind(book_id)))
	_books_back.visible = false
	_books_scroll.scroll_vertical = 0
	_set_book_cover("")


func _set_book_cover(path: String) -> void:
	if _books_logo == null:
		return
	var texture := _book_cover_texture(path)
	_books_logo.texture = texture
	_books_logo.visible = texture != null


func _book_cover_texture(path: String) -> Texture2D:
	if path.is_empty():
		return null
	if not ResourceLoader.exists(path):
		push_warning("Book cover graphic not found: %s" % path)
		return null
	var texture := load(path) as Texture2D
	if texture == null:
		push_warning("Book cover graphic is not a texture: %s" % path)
	return texture


func _rebuild_book_pages(book: Dictionary) -> void:
	_set_book_cover(GameState.book_cover_graphics(book))
	_books_title.text = str(book.get("title", "Book"))
	var effect := GameState.book_effect_text(book)
	var description := str(book.get("description", ""))
	if not effect.is_empty() and not description.is_empty():
		_books_status.text = "%s\n%s" % [effect, description]
	elif not effect.is_empty():
		_books_status.text = effect
	else:
		_books_status.text = description
	var content := str(book.get("content", ""))
	if not content.is_empty():
		var body_label := Label.new()
		body_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		body_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		body_label.add_theme_font_size_override("font_size", 22)
		body_label.text = content
		_books_list.add_child(body_label)


func _books_list_open() -> bool:
	return _books_board != null and _books_board.visible and _open_book_id.is_empty()


func _try_books_shortcut(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if key.ctrl_pressed or key.meta_pressed or key.alt_pressed or key.shift_pressed:
		return false
	if _gui_has_text_focus():
		return false
	var index := _car_list_number_index(key.keycode)
	if index < 0:
		return false
	var books := GameState.shelf_books()
	if index >= books.size():
		return false
	_on_book_read(str(books[index].get("id", "")))
	return true


func _rebuild_parts_board() -> void:
	for child in _parts_list.get_children():
		_parts_list.remove_child(child)
		# Not free(): this can be the button whose click is being handled, which still uses
		# itself after its signal, and freeing it now crashes the game.
		child.queue_free()
	var spares := false
	if _parts_show_tires:
		_rebuild_tires_list()
	elif _parts_show_wheels:
		_rebuild_wheels_list()
	elif _parts_show_spares:
		_rebuild_spares_list()
		spares = true
	else:
		_rebuild_fitted_list()
	_parts_close.visible = not spares
	_spares_actions.visible = spares


func _rebuild_fitted_list() -> void:
	_parts_title.text = "On the car"
	var engine := GameState.get_equipped_engine()
	var box: Dictionary = GameState.get_equipped_gearbox()
	var wheel := GameState.get_equipped_wheel()
	_parts_status.text = "%s\n%.0f hp · %s" % [
		GameState.car_name,
		GameState.engine_power_hp,
		GameState.speed_text(GameState.get_effective_vmax_kmh()),
	]
	if not engine.is_empty():
		_parts_list.add_child(_mounted_line("Engine", _parts_row_text(engine, "engine") + _condition_text("engine")))
	if box.is_empty():
		_parts_list.add_child(_mounted_line("Transmission", "none"))
	elif not GameState.is_gearbox_bolted():
		_parts_list.add_child(_mounted_line("Transmission", "%s%s  (bolts loose)" % [_parts_row_text(box, "transmission"), _condition_text("transmission")]))
	else:
		_parts_list.add_child(_mounted_line("Transmission", _parts_row_text(box, "transmission") + _condition_text("transmission")))
	if not wheel.is_empty():
		_parts_list.add_child(_mounted_line("Wheels", _parts_row_text(wheel, "wheels") + _condition_text("wheels")))
	for slot in GameState.active_slots():
		var fitted := GameState.slot_part(slot)
		var detail := "none" if fitted.is_empty() else _parts_row_text(fitted, "part") + _condition_text("slot:" + slot)
		if not fitted.is_empty() and GameState.is_hood_kind(GameState.spot_kind(slot)) and not GameState.is_hood_part_bolted(slot):
			detail += "  (bolts loose)"
		var label := str(_SLOT_NAMES[slot])
		if slot == GameState.SLOT_MUFFLER and GameState.has_dual_exhaust():
			label = "Right muffler"
		_parts_list.add_child(_mounted_line(label, detail))
	for part_id in GameState.equipped_part_ids:
		var part: Dictionary = GameState.listing_by_id(GameState.PARTS, part_id)
		if part.is_empty():
			continue
		_parts_list.add_child(_mounted_line("Bolt-on", _parts_row_text(part, "part") + _condition_text("bolt:" + part_id)))


## The tire machine works on wheels that are off the car: first pick the wheels, then the
## tires. The wheels are spare parts the whole time.
func _rebuild_tires_list() -> void:
	_parts_title.text = "Tire machine"
	var shelved := GameState.shelved_wheels()
	var chosen := false
	for wheel in shelved:
		if str(wheel.get("id", "")) == _tire_target:
			chosen = true
	if chosen:
		_rebuild_tires_for_wheels()
		return
	_tire_target = ""
	for wheel in shelved:
		_parts_list.add_child(_action_row(_parts_row_text(wheel, "wheels"), "Select", _on_tire_wheels_chosen.bind(str(wheel.get("id", "")))))
	if not shelved.is_empty():
		_parts_status.text = "Which wheels?"
	elif GameState.has_wheels():
		_parts_status.text = "The machine needs wheels that are off the car. Take them off first: click the jack or press W."
	else:
		_parts_status.text = "There are no wheels here. Buy a set in the newspaper."
	if GameState.tires_worn_out():
		_parts_status.text = "The tires on the car are worn out and will blow in the next race. " + _parts_status.text


func _rebuild_tires_for_wheels() -> void:
	var fitted_id := GameState.shelved_wheel_tires_id(_tire_target)
	var spares := 0
	for part in GameState.PARTS:
		if str(part.get("slot", "")) != GameState.SLOT_TIRES:
			continue
		var part_id := str(part.get("id", ""))
		if part_id == fitted_id:
			_parts_list.add_child(_fixed_row("On these wheels", part))
		elif GameState.spare_count(part_id) > 0:
			spares += 1
			_parts_list.add_child(_action_row(_parts_row_text(part, "part"), "Fit", _on_tires_fit.bind(part_id)))
	if not fitted_id.is_empty():
		_parts_list.add_child(_action_row("Take the tires off", "Remove", _on_tires_fit.bind("")))
	_parts_list.add_child(_action_row("Pick other wheels", "Back", _on_tire_wheels_chosen.bind("")))
	var wheels_name := str(GameState.listing_by_id(GameState.WHEELS, _tire_target).get("name", "wheels"))
	_parts_status.text = "%s: which tires?" % wheels_name if spares > 0 else "%s. No spare tires here: buy a set in the newspaper." % wheels_name
	if fitted_id.is_empty():
		_parts_status.text = "No tires on these. " + _parts_status.text
	elif GameState.shelved_wheel_tires_worn(_tire_target):
		_parts_status.text = "These tires are worn out and will blow in the next race. " + _parts_status.text


func _on_tire_wheels_chosen(wheel_id: String) -> void:
	_tire_target = wheel_id
	_rebuild_parts_board()
	_sync_menu_nav()


## Fits a spare set of tires to the chosen wheels, or with no id takes off the set on them.
func _on_tires_fit(tire_id: String) -> void:
	_hide_parts_board()
	_start_shelf_tire_change(_tire_target, tire_id)


func _fixed_row(state: String, part: Dictionary) -> HBoxContainer:
	var row := _action_row(_parts_row_text(part, "part"), state, Callable())
	(row.get_child(1) as Button).disabled = true
	return row


func _action_row(text: String, action: String, handler: Callable) -> HBoxContainer:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.text = text
	row.add_child(label)
	var btn := Button.new()
	btn.text = action
	if handler.is_valid():
		btn.pressed.connect(handler)
	row.add_child(btn)
	return row


func _rebuild_wheels_list() -> void:
	_parts_title.text = "Wheels"
	_parts_status.text = "Pick a set. The jack will change them one corner at a time. Each set keeps the tires on it."
	var count := 0
	for wheel in GameState.WHEELS:
		var wheel_id := str(wheel.get("id", ""))
		if wheel_id != GameState.equipped_wheel_id and GameState.free_spare_count("wheels", wheel_id) <= 0:
			continue
		_parts_list.add_child(_parts_row(wheel, "wheels", GameState.equipped_wheel_id))
		count += 1
	if GameState.has_wheels():
		_parts_list.add_child(_action_row("Take the wheels off", "Remove", _on_wheels_off_pressed))
	else:
		_parts_status.text = "This car has no wheels and can't move until it gets some. Pick a set."
	if count == 0:
		_parts_status.text = "No wheels on the shelf. Buy a set in the newspaper."
	elif count == 1 and GameState.has_wheels():
		_parts_status.text = "Only the wheels on the car are here. Buy another set in the newspaper."


func _rebuild_spares_list() -> void:
	_parts_title.text = "Spare parts"
	_parts_status.text = "Bought, not on any car."
	_spares_group = ButtonGroup.new()
	var index := 0
	var catalogs: Array = [
		[GameState.ENGINES, "engine"],
		[GameState.GEARBOXES, "transmission"],
		[GameState.WHEELS, "wheels"],
		[GameState.PARTS, "part"],
	]
	for catalog: Array in catalogs:
		var kind := str(catalog[1])
		for item: Dictionary in catalog[0]:
			var part: Dictionary = item
			if GameState.free_spare_count(kind, str(part.get("id", ""))) <= 0:
				continue
			_parts_list.add_child(_spare_row(part, kind, index))
			index += 1
	if index == 0:
		_parts_status.text = "The folder is empty. Parts you buy land here until you fit them."
		_spares_selected = -1
		_spares_kind = ""
		_spares_id = ""
		_spares_sell.disabled = true
		return
	var pick := 0
	for i in _parts_list.get_child_count():
		var row := _parts_list.get_child(i) as Button
		if row == null:
			continue
		if str(row.get_meta(&"spare_kind")) == _spares_kind and str(row.get_meta(&"spare_id")) == _spares_id:
			pick = i
			break
	var chosen := _parts_list.get_child(pick) as Button
	if chosen != null:
		chosen.set_pressed_no_signal(true)
	_remember_spare(pick)
	_spares_sell.disabled = false


func _spare_row(item: Dictionary, kind: String, index: int) -> Button:
	var part_id := str(item.get("id", ""))
	var btn := Button.new()
	btn.toggle_mode = true
	btn.button_group = _spares_group
	btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.custom_minimum_size = Vector2(0, 36)
	var label := _parts_row_text(item, kind)
	var conditions: Array[String] = []
	for c in GameState.spare_condition_list(kind, part_id):
		conditions.append("%d%%" % roundi(c * 100.0))
	if not conditions.is_empty():
		label += "  · " + ", ".join(conditions)
	btn.text = "%d.  %s" % [index + 1, label]
	btn.set_meta(&"spare_kind", kind)
	btn.set_meta(&"spare_id", part_id)
	btn.toggled.connect(_on_spare_row_toggled.bind(index))
	return btn


func _on_spare_row_toggled(on: bool, index: int) -> void:
	if not on:
		return
	_remember_spare(index)
	_parts_status.text = "Bought, not on any car."


func _remember_spare(index: int) -> void:
	_spares_selected = index
	var btn := _parts_list.get_child(index) as Button
	if btn == null:
		_spares_kind = ""
		_spares_id = ""
		return
	_spares_kind = str(btn.get_meta(&"spare_kind"))
	_spares_id = str(btn.get_meta(&"spare_id"))


func _on_spares_sell() -> void:
	if _spares_selected < 0 or _spares_selected >= _parts_list.get_child_count():
		_parts_status.text = "Pick a part first."
		return
	var btn := _parts_list.get_child(_spares_selected) as Button
	if btn == null:
		return
	_on_sell_part(str(btn.get_meta(&"spare_kind")), str(btn.get_meta(&"spare_id")))


func _on_spares_forget() -> void:
	_hide_parts_board()


func _spares_list_open() -> bool:
	if _parts_board == null or not _parts_board.visible or not _parts_show_spares:
		return false
	if _offer_panel != null and _offer_panel.visible:
		return false
	return true


func _focus_spares_sell() -> void:
	if not _spares_list_open():
		return
	if _spares_sell != null and not _spares_sell.disabled:
		_spares_sell.grab_focus()
	elif _spares_forget != null:
		_spares_forget.grab_focus()


## S sells. 1–9 pick those parts, and 0 picks the 10th.
func _try_spares_shortcut(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if key.ctrl_pressed or key.meta_pressed or key.alt_pressed or key.shift_pressed:
		return false
	if _gui_has_text_focus():
		return false
	var index := _car_list_number_index(key.keycode)
	if index >= 0:
		_select_spare_index(index)
		return true
	if key.keycode != KEY_S:
		return false
	_on_spares_sell()
	return true


func _select_spare_index(index: int) -> void:
	if index < 0 or index >= _parts_list.get_child_count():
		return
	var btn := _parts_list.get_child(index) as Button
	if btn == null:
		return
	btn.button_pressed = true
	btn.grab_focus()


## A fitted part's condition, as it reads after its name.
func _condition_text(mount: String) -> String:
	return "  · %d%%" % roundi(GameState.mount_condition(mount) * 100.0)


func _mounted_line(slot: String, detail: String) -> Label:
	var label := Label.new()
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.text = "%s — %s" % [slot, detail]
	return label


func _parts_heading(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


func _parts_row(item: Dictionary, kind: String, equipped_id: String) -> HBoxContainer:
	var part_id := str(item.get("id", ""))
	var row := HBoxContainer.new()
	var label := Label.new()
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.text = _parts_row_text(item, kind)
	row.add_child(label)
	var btn := Button.new()
	var owned := _parts_owned(kind, part_id)
	var fitted := part_id == equipped_id or (kind == "part" and GameState.is_part_equipped(part_id))
	if fitted:
		btn.text = "On the car"
		btn.disabled = true
	elif owned:
		btn.text = "Fit"
		btn.pressed.connect(_on_fit_part.bind(kind, part_id))
	else:
		var copies := GameState.newspaper_copies(kind, part_id)
		if copies.is_empty():
			btn.text = "Sold"
			btn.disabled = true
		else:
			var price := GameState.newspaper_price(kind, part_id, 0)
			btn.text = "Buy $%d" % price
			btn.disabled = GameState.money < price
			btn.pressed.connect(_on_fit_part.bind(kind, part_id))
	row.add_child(btn)
	return row


func _parts_row_text(item: Dictionary, kind: String) -> String:
	var name := str(item.get("name", "Part"))
	var fits := GameState.fits_text(item)
	if kind == "engine":
		var hp_text := "%s  %.0f hp" % [name, float(item.get("hp", 0.0))]
		return hp_text if fits.is_empty() else "%s   %s" % [hp_text, fits]
	if kind == "transmission":
		var kind_name := "auto" if bool(item.get("automatic", false)) else "manual"
		return "%s  %s" % [name, kind_name] if fits.is_empty() else "%s  %s   for %s" % [name, kind_name, fits]
	if kind == "part" and item.has("slot"):
		return "%s  %s" % [name, GameState.part_detail(item)]
	if kind == "part":
		return "%s  +%d hp" % [name, int(item.get("hp", 0))]
	if kind == "wheels":
		return "%s  %s, %s" % [name, GameState.wheel_detail(item), GameState.wheel_tires_text(str(item.get("id", "")))]
	return name


func _parts_owned(kind: String, part_id: String) -> bool:
	match kind:
		"engine":
			return GameState.owns_engine(part_id)
		"transmission":
			return GameState.owns_gearbox(part_id)
		"wheels":
			return GameState.owns_wheel(part_id)
		"part":
			return GameState.owns_part(part_id)
	return false


func _on_fit_part(kind: String, part_id: String) -> void:
	var err := ""
	match kind:
		"engine":
			if GameState.free_spare_count("engine", part_id) > 0:
				# Engines go in from under the hood, mounts and all.
				_hide_parts_board()
				_open_hood()
				return
			err = GameState.buy_or_equip_engine(part_id)
		"transmission":
			# Gearboxes go in from under the car, bolts and all.
			_hide_parts_board()
			_open_transmission()
			return
		"wheels":
			if GameState.free_spare_count("wheels", part_id) > 0 and part_id != GameState.equipped_wheel_id:
				_hide_parts_board()
				_start_wheel_change(part_id)
				return
			err = GameState.buy_or_equip_wheel(part_id)
		"part":
			if GameState.part_slot(part_id) == GameState.SLOT_TIRES:
				# Tires go on wheels at the machine, not on the car.
				_show_tire_board()
				return
			elif GameState.is_hood_kind(GameState.part_slot(part_id)) and not GameState.slot_from_below(GameState.part_slot(part_id), GameState.engine_family(GameState.listing_by_id(GameState.PARTS, part_id))):
				# Intakes, carburetors, distributors, and air cleaners go on under the hood.
				_hide_parts_board()
				_open_hood()
				return
			elif not GameState.part_slot(part_id).is_empty():
				# Manifolds, mufflers, rear ends, and a VW's valve covers go on from the creeper.
				_hide_parts_board()
				_open_under_car()
				return
			else:
				err = GameState.equip_part(part_id)
	if not err.is_empty():
		_parts_status.text = err
	_rebuild_parts_board()
	_refresh_hud()
	if _parts_board.visible:
		_sync_menu_nav()


func _refresh_hud() -> void:
	_hud_car_name.text = GameState.car_name
	_hud_cash.text = "Bankroll: $%d" % GameState.money


func _on_hud_car_stripe_input(event: InputEvent) -> void:
	if _bay_busy or not event is InputEventMouseButton:
		return
	var mb := event as InputEventMouseButton
	if not mb.pressed or mb.button_index != MOUSE_BUTTON_LEFT:
		return
	_toggle_car_list()
	get_viewport().set_input_as_handled()


func _build_car_list() -> void:
	var root := PanelContainer.new()
	root.name = "CarList"
	root.visible = false
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	root.set_anchors_preset(Control.PRESET_CENTER_TOP)
	root.offset_left = -_CAR_LIST_HALF_W
	root.offset_top = 48.0
	root.offset_right = _CAR_LIST_HALF_W
	root.offset_bottom = 48.0
	root.add_theme_stylebox_override(&"panel", _car_list_style())
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 8)
	root.add_child(box)
	var title := _car_list_label("Cars in the garage")
	title.custom_minimum_size = Vector2(_CAR_LIST_INNER_W, 24)
	box.add_child(title)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size = Vector2(_CAR_LIST_INNER_W, 36)
	box.add_child(scroll)
	_car_list_rows = VBoxContainer.new()
	_car_list_rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_car_list_rows.add_theme_constant_override(&"separation", 6)
	scroll.add_child(_car_list_rows)
	_car_list_count = _car_list_label("")
	_car_list_count.custom_minimum_size = Vector2(_CAR_LIST_INNER_W, 22)
	box.add_child(_car_list_count)
	_car_list_status = _car_list_label("")
	_car_list_status.custom_minimum_size = Vector2(_CAR_LIST_INNER_W, 22)
	box.add_child(_car_list_status)
	_car_list_group = ButtonGroup.new()
	var actions := HBoxContainer.new()
	actions.add_theme_constant_override(&"separation", 8)
	_car_list_switch = _car_list_action("Switch it", _on_car_list_switch)
	_car_list_sell = _car_list_action("Sell it", _on_car_list_sell)
	_car_list_forget = _car_list_action("Forget it", _on_car_list_forget)
	_mark_switch_button(_car_list_switch)
	_car_list_switch.tooltip_text = "S or Enter"
	_car_list_sell.tooltip_text = "L"
	_car_list_forget.tooltip_text = "F or Esc"
	actions.add_child(_car_list_switch)
	actions.add_child(_car_list_sell)
	actions.add_child(_car_list_forget)
	box.add_child(actions)
	$GarageUI.add_child(root)
	_car_list = root


func _car_list_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.12, 0.09, 0.07, 0.96)
	style.border_color = Color(0.55, 0.12, 0.1, 1.0)
	style.set_border_width_all(2)
	style.content_margin_left = 12.0
	style.content_margin_right = 12.0
	style.content_margin_top = 10.0
	style.content_margin_bottom = 10.0
	return style


func _car_list_label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_color_override(&"font_color", Color(0.95, 0.9, 0.78, 1))
	return label


func _car_list_action(text: String, callback: Callable) -> Button:
	var btn := Button.new()
	btn.text = text
	btn.custom_minimum_size = Vector2(0, 36)
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.pressed.connect(callback)
	return btn


## The red one: Enter runs it, and it stays marked when focus is on a car.
func _mark_switch_button(btn: Button) -> void:
	var ink := Color(0.98, 0.96, 0.9, 1)
	btn.add_theme_stylebox_override(&"normal", _switch_button_style(Color(0.55, 0.12, 0.1, 1)))
	btn.add_theme_stylebox_override(&"hover", _switch_button_style(Color(0.68, 0.18, 0.14, 1)))
	btn.add_theme_stylebox_override(&"pressed", _switch_button_style(Color(0.4, 0.08, 0.07, 1)))
	btn.add_theme_stylebox_override(&"focus", _switch_button_style(Color(0.68, 0.18, 0.14, 1)))
	btn.add_theme_color_override(&"font_color", ink)
	btn.add_theme_color_override(&"font_hover_color", ink)
	btn.add_theme_color_override(&"font_pressed_color", ink)
	btn.add_theme_color_override(&"font_focus_color", ink)
	btn.add_theme_color_override(&"font_disabled_color", Color(0.98, 0.96, 0.9, 0.45))


func _switch_button_style(bg: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = bg
	style.border_color = Color(0.95, 0.9, 0.78, 1)
	style.set_border_width_all(2)
	style.set_corner_radius_all(3)
	style.content_margin_left = 6.0
	style.content_margin_right = 6.0
	style.content_margin_top = 4.0
	style.content_margin_bottom = 4.0
	return style


func _toggle_car_list() -> void:
	if _bay_busy or _car_list == null:
		return
	if _car_list.visible:
		_hide_car_list()
		return
	if GameState.owned_car_ids.is_empty():
		_say("You've got no car, dummy!")
		return
	_hide_garage_overlays()
	_rebuild_car_list()
	_car_list.visible = true
	_sync_menu_nav()
	if not _car_list_switch.disabled:
		_car_list_switch.grab_focus()


func _hide_car_list() -> void:
	if _car_list == null or not _car_list.visible:
		return
	_car_list.visible = false
	_dismiss_here_bubble()
	_sync_menu_nav()


func _rebuild_car_list() -> void:
	for child in _car_list_rows.get_children():
		_car_list_rows.remove_child(child)
		child.free()
	_ensure_car_list_selection()
	for i in GameState.owned_car_ids.size():
		_car_list_rows.add_child(_car_list_row(GameState.owned_car_ids[i], i))
	_car_list_count.text = "%d of %d" % [GameState.owned_car_ids.size(), GameState.MAX_OWNED_CARS]
	_car_list_status.text = ""
	_refresh_car_list_actions()
	var rows := mini(maxi(GameState.owned_car_ids.size(), 1), 8)
	var rows_height := float(rows * 36 + (rows - 1) * 6)
	var scroll := _car_list_rows.get_parent() as Control
	if scroll != null:
		scroll.custom_minimum_size = Vector2(_CAR_LIST_INNER_W, rows_height)
	# Margins, title, count, status line, one row of action buttons, and the gaps between them.
	var chrome := 20.0 + 24.0 + 22.0 + 22.0 + 36.0 + 4.0 * 8.0
	_car_list.offset_left = -_CAR_LIST_HALF_W
	_car_list.offset_right = _CAR_LIST_HALF_W
	_car_list.offset_top = 48.0
	_car_list.offset_bottom = 48.0 + chrome + rows_height


func _ensure_car_list_selection() -> void:
	if GameState.owned_car_ids.has(_car_list_selected):
		return
	if GameState.owned_car_ids.has(GameState.current_car_id):
		_car_list_selected = GameState.current_car_id
		return
	_car_list_selected = GameState.owned_car_ids[0] if not GameState.owned_car_ids.is_empty() else ""


func _car_list_row(car_id: String, index: int) -> Button:
	var btn := Button.new()
	btn.toggle_mode = true
	btn.button_group = _car_list_group
	btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
	btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	btn.custom_minimum_size = Vector2(0, 36)
	btn.clip_contents = true
	var label := GameState.car_display_name(car_id)
	if car_id == GameState.current_car_id:
		label = "%s    ·    in the bay" % label
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 8.0
	row.offset_right = -8.0
	row.add_theme_constant_override(&"separation", 10)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	btn.add_child(row)
	var ink := btn.get_theme_color(&"font_color", &"Button")
	var name_clip := Control.new()
	name_clip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_clip.clip_contents = true
	name_clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(name_clip)
	var name := Label.new()
	name.set_anchors_preset(Control.PRESET_FULL_RECT)
	name.text = "%d.  %s" % [index + 1, label]
	name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	name.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	name.focus_mode = Control.FOCUS_NONE
	name.add_theme_color_override(&"font_color", ink)
	name_clip.add_child(name)
	var perf := GameState.owned_car_performance(car_id)
	var stats := Label.new()
	stats.custom_minimum_size = Vector2(176, 0)
	stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	stats.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stats.focus_mode = Control.FOCUS_NONE
	stats.add_theme_color_override(&"font_color", ink)
	stats.text = "%.0f hp · %s" % [perf.x, GameState.speed_text(perf.y)]
	row.add_child(stats)
	var paints := GameState.owned_car_paints(car_id)
	var swatch := _PaintSwatch.new()
	swatch.body = paints[0]
	if paints.size() > 1:
		swatch.accent = paints[1]
	row.add_child(swatch)
	btn.toggled.connect(_on_car_list_row_toggled.bind(car_id))
	btn.set_pressed_no_signal(car_id == _car_list_selected)
	return btn


## One paint fills the box. A cove or accent of its own color takes the other triangle.
class _PaintSwatch extends Control:
	var body: Color = Color.WHITE
	var accent: Color = Color(0, 0, 0, 0)

	func _init() -> void:
		custom_minimum_size = Vector2(22, 22)
		mouse_filter = MOUSE_FILTER_IGNORE
		focus_mode = FOCUS_NONE

	func _draw() -> void:
		var box := Rect2(Vector2.ZERO, size)
		var split := accent.a > 0.0 and not accent.is_equal_approx(body)
		if split:
			draw_colored_polygon(PackedVector2Array([
				Vector2.ZERO, Vector2(size.x, size.y), Vector2(0, size.y),
			]), body)
			draw_colored_polygon(PackedVector2Array([
				Vector2.ZERO, Vector2(size.x, 0), Vector2(size.x, size.y),
			]), accent)
		else:
			draw_rect(box, body)
		draw_rect(box, Color(0.12, 0.09, 0.07, 1), false, 1.0)


## S switches, L sells, F closes. 1–9 pick those cars, and 0 picks the 10th.
func _try_car_list_shortcut(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if key.ctrl_pressed or key.meta_pressed or key.alt_pressed or key.shift_pressed:
		return false
	if _gui_has_text_focus():
		return false
	var index := _car_list_number_index(key.keycode)
	if index >= 0:
		_select_car_list_index(index)
		return true
	match key.keycode:
		KEY_S:
			_on_car_list_switch()
		KEY_L:
			_on_car_list_sell()
		KEY_F:
			_on_car_list_forget()
		_:
			return false
	return true


func _car_list_number_index(code: Key) -> int:
	match code:
		KEY_1, KEY_KP_1:
			return 0
		KEY_2, KEY_KP_2:
			return 1
		KEY_3, KEY_KP_3:
			return 2
		KEY_4, KEY_KP_4:
			return 3
		KEY_5, KEY_KP_5:
			return 4
		KEY_6, KEY_KP_6:
			return 5
		KEY_7, KEY_KP_7:
			return 6
		KEY_8, KEY_KP_8:
			return 7
		KEY_9, KEY_KP_9:
			return 8
		KEY_0, KEY_KP_0:
			return 9
		_:
			return -1


func _select_car_list_index(index: int) -> void:
	if index < 0 or index >= _car_list_rows.get_child_count():
		return
	var btn := _car_list_rows.get_child(index) as Button
	if btn == null:
		return
	btn.button_pressed = true
	btn.grab_focus()


func _on_car_list_row_toggled(on: bool, car_id: String) -> void:
	if not on:
		return
	_car_list_selected = car_id
	_car_list_status.text = ""
	_refresh_car_list_actions()


func _refresh_car_list_actions() -> void:
	var picked := GameState.owned_car_ids.has(_car_list_selected)
	_car_list_switch.disabled = not picked
	_car_list_sell.disabled = not picked


func _on_car_list_switch() -> void:
	var car_id := _car_list_selected
	if _bay_busy or _departing or not GameState.owned_car_ids.has(car_id):
		return
	if car_id == GameState.current_car_id:
		_hide_car_list()
		_show_here_bubble()
		return
	if GameState.has_active_car() and not GameState.has_wheels():
		_hide_car_list()
		_say(GameState.NO_WHEELS_IN_BAY)
		return
	_dismiss_here_bubble()
	_hide_car_list()
	_swap_car_in_bay(car_id)


func _input(event: InputEvent) -> void:
	if _departing and event is InputEventKey:
		var key := event as InputEventKey
		if key.pressed and not key.echo and key.keycode == KEY_SPACE:
			get_viewport().set_input_as_handled()
			_finish_drive_out()
			return
	if _try_say_bubble_key(event) or (_car_sale != null and _try_sale_key(event)):
		get_viewport().set_input_as_handled()
		return
	if _say_bubble != null and _say_bubble.visible or _car_sale != null:
		return
	if not _is_enter_key(event):
		return
	if _car_list != null and _car_list.visible:
		if _here_bubble != null and _here_bubble.visible:
			get_viewport().set_input_as_handled()
			return
		if _bay_busy or _departing:
			return
		_on_car_list_switch()
		get_viewport().set_input_as_handled()
		return
	if _spares_list_open():
		_on_spares_sell()
		get_viewport().set_input_as_handled()
		return
	if _clock_menu.visible and _clock_main.visible:
		_on_clock_save_pressed()
		get_viewport().set_input_as_handled()


func _is_enter_key(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if key.ctrl_pressed or key.meta_pressed or key.alt_pressed or key.shift_pressed:
		return false
	return key.keycode == KEY_ENTER or key.keycode == KEY_KP_ENTER


## Selling the selected car is not wired yet.
func _on_car_list_sell() -> void:
	if _bay_busy or _departing:
		return
	if not GameState.owned_car_ids.has(_car_list_selected):
		_car_list_status.text = "Pick a car first."
		return
	_sale_car_id = _car_list_selected
	_car_sale = _CarSale.new(GameState.car_value(_sale_car_id))
	_sale_name.text = GameState.car_display_name(_sale_car_id)
	_sale_entry.text = ""
	_car_list_status.text = ""
	_show_sale_ask()


func _on_car_list_forget() -> void:
	_hide_car_list()


func _build_sale_panel() -> void:
	var shade := ColorRect.new()
	shade.color = Color(0.0, 0.0, 0.0, 0.45)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	shade.visible = false
	$GarageUI.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.add_child(center)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override(&"panel", _car_list_style())
	center.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 10)
	panel.add_child(box)
	_sale_name = _car_list_label("")
	_sale_name.custom_minimum_size = Vector2(400, 24)
	box.add_child(_sale_name)
	_sale_line = _car_list_label("")
	box.add_child(_sale_line)
	_sale_ask = HBoxContainer.new()
	_sale_ask.alignment = BoxContainer.ALIGNMENT_CENTER
	_sale_ask.add_theme_constant_override(&"separation", 4)
	_sale_ask.add_child(_car_list_label("I'll take $"))
	_sale_entry = LineEdit.new()
	_sale_entry.max_length = 5
	_sale_entry.custom_minimum_size = Vector2(90, 0)
	_sale_entry.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER
	_sale_entry.text_changed.connect(_on_sale_entry_changed)
	_sale_ask.add_child(_sale_entry)
	box.add_child(_sale_ask)
	_sale_buttons = HBoxContainer.new()
	_sale_buttons.add_theme_constant_override(&"separation", 8)
	_sale_offer = _car_list_action("Offer", _on_sale_offer)
	_sale_never = _car_list_action("Never mind", _close_car_sale)
	_mark_switch_button(_sale_offer)
	_sale_offer.tooltip_text = "O or Enter"
	_sale_never.tooltip_text = "N or Esc"
	_sale_buttons.add_child(_sale_offer)
	_sale_buttons.add_child(_sale_never)
	box.add_child(_sale_buttons)
	_sale_answers = HBoxContainer.new()
	_sale_answers.add_theme_constant_override(&"separation", 8)
	_sale_take = _car_list_action("OK", _on_sale_answer.bind(true))
	_sale_refuse = _car_list_action("No", _on_sale_answer.bind(false))
	_mark_switch_button(_sale_take)
	_sale_take.tooltip_text = "O or Enter"
	_sale_refuse.tooltip_text = "N or Esc"
	_sale_answers.add_child(_sale_take)
	_sale_answers.add_child(_sale_refuse)
	box.add_child(_sale_answers)
	_sale_panel = shade


## Digits only, as the price is read.
func _on_sale_entry_changed(text: String) -> void:
	var digits := ""
	for ch in text:
		if ch >= "0" and ch <= "9":
			digits += ch
	if digits != text:
		_sale_entry.text = digits
		_sale_entry.caret_column = digits.length()


func _show_sale_ask() -> void:
	_sale_line.visible = false
	_sale_ask.visible = true
	_sale_buttons.visible = true
	_sale_answers.visible = false
	_sale_panel.visible = true
	_sync_menu_nav()
	_sale_entry.grab_focus()
	_sale_entry.edit()
	_sale_entry.select_all()


func _show_sale_counter(offer: int) -> void:
	_sale_line.text = "How about $%d ?" % offer
	_sale_line.visible = true
	_sale_ask.visible = false
	_sale_buttons.visible = false
	_sale_answers.visible = true
	_sale_panel.visible = true
	_sync_menu_nav()
	_sale_take.grab_focus()


func _on_sale_offer() -> void:
	var asked := _sale_entry.text.to_int()
	if asked <= 0:
		_sale_entry.grab_focus()
		_sale_entry.edit()
		return
	_car_sale.give_price(asked)
	_follow_sale()


func _on_sale_answer(taken: bool) -> void:
	_car_sale.answer_offer(taken)
	_follow_sale()


## On to whatever the buyer's last word calls for.
func _follow_sale() -> void:
	var after := _show_sale_ask
	match _car_sale.step:
		_CarSale.Step.OFFER:
			_show_sale_counter(_car_sale.offer)
			return
		_CarSale.Step.SOLD:
			after = _finish_car_sale
		_CarSale.Step.NO_SALE:
			after = _close_car_sale
	if _car_sale.say.is_empty():
		after.call()
		return
	_sale_panel.visible = false
	_say(_car_sale.say, after)


## Back to the car list, with or without a sale.
func _close_car_sale() -> void:
	_car_sale = null
	_sale_panel.visible = false
	_sync_menu_nav()
	if _car_list.visible and not _car_list_switch.disabled:
		_car_list_switch.grab_focus()


func _finish_car_sale() -> void:
	var car_id := _sale_car_id
	var price: int = _car_sale.price
	var sold := "Sold the %s for $%d." % [GameState.car_display_name(car_id), price]
	_close_car_sale()
	if car_id == GameState.current_car_id:
		await _drive_sold_car_away(car_id, price)
		if not is_instance_valid(self):
			return
	else:
		GameState.sell_car(car_id, price)
		_refresh_hud()
	if GameState.owned_car_ids.is_empty():
		_hide_car_list()
		return
	_rebuild_car_list()
	_car_list_status.text = sold
	_car_list.visible = true
	_sync_menu_nav()
	_car_list_switch.grab_focus()


## The buyer drives the car off and the bay stays empty.
func _drive_sold_car_away(car_id: String, price: int) -> void:
	_bay_busy = true
	_swapping_car = true
	_orbiting = false
	_hide_garage_overlays()
	var bay := _car_pivot.position
	await _swing_doors(_DOOR_SWING)
	if not is_instance_valid(self):
		return
	await _pause(0.18)
	if not is_instance_valid(self):
		return
	await _roll_car(bay, bay + Vector3(0.0, 0.0, -_EXIT_DISTANCE), Tween.EASE_IN)
	if not is_instance_valid(self):
		return
	GameState.sell_car(car_id, price)
	_car_pivot.position = bay
	_apply_active_car_visual()
	_refresh_hud()
	_place_bay_targets()
	await _swing_doors(0.0)
	if not is_instance_valid(self):
		return
	_swapping_car = false
	_bay_busy = false


## A click's worth of keys for the bubble: Enter, Space, or Esc.
func _try_say_bubble_key(event: InputEvent) -> bool:
	if _say_bubble == null or not _say_bubble.visible or not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	if _is_enter_key(event) or key.keycode == KEY_SPACE or event.is_action_pressed(&"ui_cancel"):
		_dismiss_say_bubble()
		return true
	return false


## Enter or O for the red button, Esc or N for the other. Digits go on to the price, and up
## and down move it, which is the only way to name a price on a gamepad.
func _try_sale_key(event: InputEvent) -> bool:
	if not _sale_panel.visible or not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	var countering := _sale_answers.visible
	if not countering and (key.keycode == KEY_UP or key.keycode == KEY_DOWN):
		_nudge_sale_price(SALE_PRICE_STEP if key.keycode == KEY_UP else -SALE_PRICE_STEP)
		return true
	if _is_enter_key(event) or key.keycode == KEY_O:
		if countering:
			_on_sale_answer(true)
		else:
			_on_sale_offer()
		return true
	if event.is_action_pressed(&"ui_cancel") or key.keycode == KEY_N:
		if countering:
			_on_sale_answer(false)
		else:
			_close_car_sale()
		return true
	return false


## From what is typed, or from what the car is worth with nothing typed yet.
func _nudge_sale_price(by: int) -> void:
	var asked := _sale_entry.text.to_int() if not _sale_entry.text.is_empty() else GameState.car_value(_sale_car_id)
	_sale_entry.text = str(clampi(asked + by, 0, SALE_PRICE_MAX))
	_sale_entry.caret_column = _sale_entry.text.length()


func _apply_active_car_visual() -> void:
	_car_pivot.visible = GameState.has_active_car()
	if _car_pivot.has_method(&"reload_player_car"):
		_car_pivot.call(&"reload_player_car")
	_align_wheels_to_floor()
	call_deferred(&"_place_bay_targets")


func _build_hood_target() -> void:
	_hood = StaticBody3D.new()
	_hood.name = "InteractHood"
	var col := CollisionShape3D.new()
	_hood_shape = BoxShape3D.new()
	_hood_shape.size = Vector3(1.3, 0.28, 1.0)
	col.shape = _hood_shape
	_hood.add_child(col)
	_hood.position = Vector3(0.0, 0.9, 0.85)
	_car_pivot.add_child(_hood)
	_hood.set_meta(&"garage_interact", &"hood")


func _place_bay_targets() -> void:
	if _hood == null or _hood_shape == null:
		return
	var body := _car_pivot.get_node_or_null("CarBody") as Node3D
	if body == null:
		return
	# The body without its bumpers, so the hood's box does not reach out over the front one.
	var bumper_nodes: Array[String] = []
	for bumper: Variant in GameState.spec_bumpers(GameState.car_spec).values():
		bumper_nodes.append(str((bumper as Dictionary).get("node", "")))
	var box := _world_mesh_aabb(body, bumper_nodes)
	if box.size.y < 0.2 or box.size.z < 0.4:
		return
	var origin := box.position
	var size := box.size
	var hood := GameState.hood_click_box(box, GameState.car_rear_engine(GameState.current_car_id))
	_hood.global_position = hood.get_center()
	_hood_shape.size = hood.size
	_place_bumper_targets(body)
	_place_roof_target(body)
	_plate_boxes = _LicensePlate.plate_boxes(body)
	if _under_car == null or _under_car_shape == null:
		return
	# Low band between the axles, just behind the engine: where the gearbox sits.
	var under_min := origin + Vector3(size.x * -0.02, 0.0, size.z * 0.38)
	var under_size := Vector3(size.x * 1.04, size.y * 0.3, size.z * 0.28)
	_under_car.global_position = under_min + under_size * 0.5
	_under_car_shape.size = under_size


func _build_under_car_target() -> void:
	_under_car = StaticBody3D.new()
	_under_car.name = "InteractTransmission"
	var col := CollisionShape3D.new()
	_under_car_shape = BoxShape3D.new()
	_under_car_shape.size = Vector3(1.8, 0.4, 1.2)
	col.shape = _under_car_shape
	_under_car.add_child(col)
	_under_car.position = Vector3(0.0, 0.2, 0.3)
	_car_pivot.add_child(_under_car)
	_under_car.set_meta(&"garage_interact", &"transmission")


func _build_bumper_targets() -> void:
	for end: String in ["front", "rear"]:
		var target := StaticBody3D.new()
		target.name = "InteractBumper" + end.capitalize()
		var col := CollisionShape3D.new()
		col.shape = BoxShape3D.new()
		col.disabled = true
		target.add_child(col)
		_car_pivot.add_child(target)
		target.set_meta(&"garage_interact", StringName("bumper_" + end))
		_bumper_targets[end] = target


## Fits each bumper's click box round the outer part of its mesh, a little bigger. The
## car's nose is +Z, as the hood's box has it. A car with no bumper at an end has no box
## there.
func _place_bumper_targets(body: Node3D) -> void:
	var bumpers: Dictionary = GameState.spec_bumpers(GameState.car_spec) if GameState.has_active_car() else {}
	for end: String in _bumper_targets.keys():
		var target := _bumper_targets[end]
		var col := target.get_child(0) as CollisionShape3D
		var mesh: Node = null
		if bumpers.has(end):
			mesh = body.find_child(str((bumpers[end] as Dictionary).get("node", "")), true, false)
		var box: AABB = _world_mesh_aabb(mesh) if mesh != null else AABB()
		col.disabled = box.size == Vector3.ZERO
		if col.disabled:
			continue
		var depth := minf(box.size.z, BUMPER_CLICK_DEPTH)
		if end == "front":
			box.position.z = box.end.z - depth
		box.size.z = depth
		target.global_position = box.get_center()
		(col.shape as BoxShape3D).size = box.size + Vector3.ONE * BUMPER_CLICK_MARGIN


func _build_roof_target() -> void:
	_roof_target = StaticBody3D.new()
	_roof_target.name = "InteractRoof"
	var col := CollisionShape3D.new()
	col.shape = BoxShape3D.new()
	col.disabled = true
	_roof_target.add_child(col)
	_car_pivot.add_child(_roof_target)
	_roof_target.set_meta(&"garage_interact", &"roof")


## Fits the roof's click box over the top of the roof showing now (ROOF_CLICK_DEPTH deep),
## on a car whose roof can be chopped or comes off; other cars have none. While a hardtop is
## off, its box is all the room it takes up, so the open cabin puts it back.
func _place_roof_target(body: Node3D) -> void:
	var col := _roof_target.get_child(0) as CollisionShape3D
	var skin: Node3D = null
	if GameState.car_roof_choppable():
		for node: Node in body.find_children("roof_*", "Node3D", true, false):
			var shown := node as Node3D
			if shown.is_visible_in_tree() and (shown.name.ends_with("_vinyl") or shown.name.ends_with("_smooth")):
				skin = shown
	elif GameState.car_has_hardtop():
		skin = body.find_child(str(GameState.spec_hardtop(GameState.car_spec)["node"]), true, false) as Node3D
	var box: AABB = _world_mesh_aabb(skin) if skin != null else AABB()
	col.disabled = box.size == Vector3.ZERO
	if col.disabled:
		return
	if not (GameState.car_has_hardtop() and GameState.hardtop_off):
		box.position.y = box.end.y - ROOF_CLICK_DEPTH
		box.size.y = ROOF_CLICK_DEPTH
	_roof_target.global_position = box.get_center()
	(col.shape as BoxShape3D).size = box.size + Vector3.ONE * BUMPER_CLICK_MARGIN


func _build_bumper_panel() -> void:
	var shade := ColorRect.new()
	shade.name = "BumperPanel"
	shade.color = Color(0.0, 0.0, 0.0, 0.45)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	shade.visible = false
	$GarageUI.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.add_child(center)
	var panel := PanelContainer.new()
	center.add_child(panel)
	var margin := MarginContainer.new()
	for side: String in ["margin_left", "margin_right", "margin_top", "margin_bottom"]:
		margin.add_theme_constant_override(side, 18)
	panel.add_child(margin)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	margin.add_child(box)
	_bumper_label = Label.new()
	_bumper_label.custom_minimum_size = Vector2(320, 0)
	_bumper_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_bumper_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_bumper_label)
	_plate_edit = LineEdit.new()
	_plate_edit.max_length = _LicensePlate.VANITY_PLACES
	_plate_edit.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_plate_edit.custom_minimum_size = Vector2(200, 40)
	_plate_edit.add_theme_font_size_override(&"font_size", 26)
	_plate_edit.placeholder_text = "VANITY"
	_plate_edit.visible = false
	_plate_edit.text_changed.connect(_on_plate_typed)
	_plate_edit.text_submitted.connect(func(_text: String) -> void: _on_bumper_do())
	box.add_child(_plate_edit)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	box.add_child(row)
	_bumper_do = Button.new()
	_bumper_do.custom_minimum_size = Vector2(200, 36)
	_mark_switch_button(_bumper_do)
	_bumper_do.pressed.connect(_on_bumper_do)
	row.add_child(_bumper_do)
	_bumper_forget = Button.new()
	_bumper_forget.text = "Forget it"
	_bumper_forget.custom_minimum_size = Vector2(120, 36)
	_bumper_forget.pressed.connect(_close_bumper_panel)
	row.add_child(_bumper_forget)
	_bumper_panel = shade


## Offers to strip the bumper at `end`, or to put it back if it is stripped.
func _offer_bumper_job(end: String) -> void:
	if not GameState.car_has_bumper(end):
		return
	_bumper_end = end
	_plate_edit.visible = false
	_bumper_label.text = "%s bumper" % end.capitalize()
	var job := "Restore bumper - $%d" if GameState.bumper_stripped(end) else "Strip bumper - $%d"
	_bumper_do.text = job % GameState.BUMPER_JOB_PRICE
	_bumper_do.visible = true
	_bumper_panel.visible = true
	_sync_menu_nav()
	_bumper_do.grab_focus()


## Offers to take the hardtop off, or to put it back on if it is off.
func _offer_hardtop_job() -> void:
	_bumper_end = "hardtop"
	_plate_edit.visible = false
	_bumper_label.text = "Hardtop"
	var job := "Put hardtop on - $%d" if GameState.hardtop_off else "Take hardtop off - $%d"
	_bumper_do.text = job % GameState.HARDTOP_JOB_PRICE
	_bumper_do.visible = true
	_bumper_panel.visible = true
	_sync_menu_nav()
	_bumper_do.grab_focus()


## Offers to chop the roof, or says it is chopped: a chop is for good. On a car with a
## hardtop it is that job instead.
func _offer_roof_job() -> void:
	if GameState.car_has_hardtop():
		_offer_hardtop_job()
		return
	if not GameState.car_roof_choppable():
		return
	_bumper_end = "roof"
	_plate_edit.visible = false
	var inches := roundi(float(GameState.spec_roof(GameState.car_spec).get("chop_in", 3.0)))
	_bumper_do.visible = not GameState.car_roof_chopped
	if GameState.car_roof_chopped:
		_bumper_label.text = "The roof is chopped %d inches." % inches
	else:
		_bumper_label.text = "Roof"
		_bumper_do.text = "Chop roof %d in - $%d" % [inches, GameState.ROOF_CHOP_PRICE]
	_bumper_panel.visible = true
	_sync_menu_nav()
	if _bumper_do.visible:
		_bumper_do.grab_focus()
	else:
		_bumper_forget.grab_focus()


## Offers a vanity plate, the car showing what is typed as it is typed.
func _offer_plate_job() -> void:
	if not GameState.has_active_car():
		return
	_bumper_end = "plate"
	_bumper_label.text = "The car wears %s. A vanity plate takes %d to %d letters and numbers, with spaces if you like:" % [
		GameState.active_plate(), _LicensePlate.VANITY_MIN, _LicensePlate.VANITY_MAX]
	_plate_edit.text = ""
	_plate_edit.visible = true
	_bumper_do.text = "Order plates - $%d" % GameState.VANITY_PLATE_PRICE
	_bumper_do.visible = true
	_bumper_panel.visible = true
	_sync_menu_nav()
	_plate_edit.grab_focus()


## Keeps what is typed to what a plate can carry, in capitals, and shows it on the car.
func _on_plate_typed(text: String) -> void:
	var caret := _plate_edit.caret_column
	var kept := ""
	for ch in text.to_upper():
		if ch == " " or _LicensePlate.GLYPHS.contains(ch):
			kept += ch
	if kept != text:
		_plate_edit.text = kept
		_plate_edit.caret_column = mini(caret, kept.length())
	var plate := _LicensePlate.normalize(kept)
	_show_plate_on_car(plate if not plate.is_empty() else GameState.active_plate())


func _show_plate_on_car(plate: String) -> void:
	var body := _car_pivot.get_node_or_null("CarBody")
	if body != null:
		_LicensePlate.apply(body, plate, false, GameState.active_plate_style())


## Pays for the job; without the money the box says so and only Forget it is left.
func _on_bumper_do() -> void:
	if _bumper_end == "plate":
		_order_plate()
		return
	var err := ""
	match _bumper_end:
		"roof":
			err = GameState.chop_roof()
		"hardtop":
			err = GameState.toggle_hardtop()
		_:
			err = GameState.toggle_bumper(_bumper_end)
	if not err.is_empty():
		_bumper_label.text = err
		_bumper_do.visible = false
		_sync_menu_nav()
		_bumper_forget.grab_focus()
		return
	_close_bumper_panel()
	_refresh_hud()
	_apply_active_car_visual()


## Orders the plate typed. A plate that can't be had says why and the box stays open to
## type another; without the money only Forget it is left.
func _order_plate() -> void:
	var err := GameState.order_vanity_plate(_plate_edit.text)
	if err.is_empty():
		_close_bumper_panel()
		_refresh_hud()
		return
	_bumper_label.text = err
	if GameState.money < GameState.VANITY_PLATE_PRICE:
		_plate_edit.visible = false
		_bumper_do.visible = false
		_sync_menu_nav()
		_bumper_forget.grab_focus()
	else:
		_plate_edit.grab_focus()


func _close_bumper_panel() -> void:
	_bumper_panel.visible = false
	if _bumper_end == "plate":
		# Back to what the car wears, ordered or not.
		_show_plate_on_car(GameState.active_plate())
	_plate_edit.visible = false
	_sync_menu_nav()


## A mechanic's creeper on the floor beside the car: padded deck on six casters.
func _build_creeper() -> void:
	_creeper = StaticBody3D.new()
	_creeper.name = "InteractCreeper"
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.05, 0.16, 0.48)
	col.shape = shape
	col.position = Vector3(0.0, 0.08, 0.0)
	_creeper.add_child(col)
	var frame := _prop_mat(Color(0.55, 0.12, 0.08), 0.4, 0.45)
	var pad := _prop_mat(Color(0.08, 0.075, 0.07), 0.0, 0.65)
	var steel := _prop_mat(Color(0.6, 0.6, 0.62), 0.8, 0.3)
	var rubber := _prop_mat(Color(0.04, 0.04, 0.04), 0.0, 0.9)
	_prop_box(_creeper, Vector3(1.0, 0.025, 0.42), Vector3(0.0, 0.1, 0.0), frame)
	_prop_box(_creeper, Vector3(0.78, 0.03, 0.36), Vector3(-0.08, 0.127, 0.0), pad)
	# Headrest at the head end, toward the front of the car.
	_prop_box(_creeper, Vector3(0.16, 0.05, 0.3), Vector3(0.4, 0.137, 0.0), pad)
	for cx: float in [-0.42, 0.0, 0.42]:
		for cz: float in [-0.17, 0.17]:
			_prop_box(_creeper, Vector3(0.04, 0.03, 0.04), Vector3(cx, 0.075, cz), steel)
			var wheel := MeshInstance3D.new()
			var mesh := CylinderMesh.new()
			mesh.top_radius = 0.03
			mesh.bottom_radius = 0.03
			mesh.height = 0.022
			wheel.mesh = mesh
			wheel.material_override = rubber
			wheel.rotation = Vector3(PI * 0.5, 0.0, 0.0)
			wheel.position = Vector3(cx, 0.03, cz)
			_creeper.add_child(wheel)
	_creeper.position = _CREEPER_SPOT
	_creeper.rotation.y = 0.12 - PI * 0.5
	add_child(_creeper)
	_creeper.set_meta(&"garage_interact", &"creeper")


## A tire machine against the front wall: a cabinet with a turntable on top, the column and its
## swing arm over the table, and the pedals at its foot.
func _build_tire_machine() -> void:
	_tire_machine = StaticBody3D.new()
	_tire_machine.name = "InteractTireMachine"
	var col := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(0.8, 1.5, 0.75)
	col.shape = shape
	col.position = Vector3(0.0, 0.75, 0.0)
	_tire_machine.add_child(col)
	var cabinet := _prop_mat(Color(0.12, 0.26, 0.42), 0.3, 0.5)
	var steel := _prop_mat(Color(0.6, 0.6, 0.62), 0.8, 0.3)
	var dark := _prop_mat(Color(0.08, 0.08, 0.08), 0.4, 0.6)
	_prop_box(_tire_machine, Vector3(0.72, 0.56, 0.62), Vector3(0.0, 0.28, 0.0), cabinet)
	_prop_box(_tire_machine, Vector3(0.76, 0.03, 0.66), Vector3(0.0, 0.575, 0.0), dark)
	_prop_cyl(_tire_machine, 0.26, 0.05, Vector3(0.0, 0.615, 0.0), steel)
	_prop_cyl(_tire_machine, 0.03, 0.14, Vector3(0.0, 0.66, 0.0), steel)
	_prop_box(_tire_machine, Vector3(0.1, 0.88, 0.12), Vector3(0.33, 1.02, 0.0), cabinet)
	_prop_box(_tire_machine, Vector3(0.42, 0.07, 0.07), Vector3(0.15, 1.3, 0.0), dark)
	_prop_box(_tire_machine, Vector3(0.05, 0.3, 0.05), Vector3(-0.03, 1.15, 0.0), steel)
	_prop_box(_tire_machine, Vector3(0.09, 0.04, 0.09), Vector3(-0.03, 0.99, 0.0), dark)
	for cz: float in [-0.14, 0.0, 0.14]:
		_prop_box(_tire_machine, Vector3(0.16, 0.025, 0.08), Vector3(-0.42, 0.04, cz), steel)
	_tire_machine.position = _TIRE_MACHINE_SPOT
	# The column to the wall, the pedals to the room.
	_tire_machine.rotation.y = -PI * 0.5
	add_child(_tire_machine)
	_tire_machine.set_meta(&"garage_interact", &"tire_machine")


func _prop_cyl(parent: Node3D, radius: float, height: float, pos: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = height
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)


func _prop_box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material) -> void:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)


func _prop_mat(color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.metallic = metallic
	mat.roughness = roughness
	return mat


## The world box round every mesh under `node`, leaving out nodes named in `skip`.
func _world_mesh_aabb(node: Node, skip: Array[String] = []) -> AABB:
	var box := AABB()
	if skip.has(String(node.name)):
		return box
	var started := false
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		var mi := node as MeshInstance3D
		box = _transformed_aabb(mi.global_transform, mi.mesh.get_aabb())
		started = true
	for child in node.get_children():
		var child_box := _world_mesh_aabb(child, skip)
		if child_box.size == Vector3.ZERO:
			continue
		if not started:
			box = child_box
			started = true
		else:
			box = box.merge(child_box)
	return box


func _transformed_aabb(xf: Transform3D, local: AABB) -> AABB:
	var out := AABB(xf * local.get_endpoint(0), Vector3.ZERO)
	for i in range(1, 8):
		out = out.expand(xf * local.get_endpoint(i))
	return out


func _build_engine_sound() -> void:
	_engine_sound = AudioStreamPlayer.new()
	_engine_sound.name = "EngineSound"
	_engine_sound.set_script(_EngineSound)
	_engine_sound.set(&"play_on_ready", false)
	add_child(_engine_sound)


func _show_stats() -> void:
	if not GameState.has_active_car():
		return
	_hide_garage_overlays()
	_fill_stats()
	_stats_panel.visible = true
	_sync_menu_nav()


func _fill_stats() -> void:
	if not GameState.has_active_car():
		return
	var box: Dictionary = GameState.get_equipped_gearbox()
	var gears: Variant = box.get("ratios", [])
	var gear_count := 0
	if typeof(gears) == TYPE_ARRAY:
		gear_count = gears.size()
	var kind := "automatic" if bool(box.get("automatic", false)) else "manual"
	if box.is_empty():
		kind = "not fitted"
	var rear_end := GameState.slot_part(GameState.SLOT_DIFFERENTIAL)
	var grip_text := "%.0f" % GameState.tire_grip() if GameState.has_tires() else "—"
	var t := "Car: %s\n\nTop speed: %s\nEngine power: %.0f hp\nTire grip: %s\nConcentration: %.1f\nGearbox: %s\n%s, %d gears\nRear end: %s\nFuel: %s" % [
		GameState.car_name,
		GameState.speed_text(GameState.get_effective_vmax_kmh()),
		GameState.engine_power_hp,
		grip_text,
		GameState.concentration,
		str(box.get("name", "—")),
		kind,
		gear_count,
		str(rear_end.get("name", "—")),
		GameState.fuel_text(GameState.fuel),
	]
	_stats_label.text = t


## Clockwise on the dial is negative rotation about the face's Z axis.
func _update_clock_hands() -> void:
	var now := Time.get_time_dict_from_system()
	var second := fposmod(Time.get_unix_time_from_system(), 60.0)
	var minute := float(now.get("minute", 0)) + second / 60.0
	var hour := fposmod(float(now.get("hour", 0)), 12.0) + minute / 60.0
	_clock_hour.rotation.z = -hour * TAU / 12.0
	_clock_minute.rotation.z = -minute * TAU / 60.0
	_clock_second.rotation.z = -second * TAU / 60.0


func _on_clock_save_pressed() -> void:
	_open_save_slots(true)


func _on_clock_load_pressed() -> void:
	_open_save_slots(false)


func _on_clock_new_pressed() -> void:
	GameState.driver_license_back = GameState.scene_garage()
	GameState.select_radio_preset(1)
	get_tree().change_scene_to_file(GameState.SCENE_DRIVER_LICENSE)


## Puts the clock away and brings up the slot list for saving or loading.
func _open_save_slots(saving: bool) -> void:
	_clock_menu.visible = false
	_nav.clear()
	var slots: Control = _SaveSlots.new()
	slots.saving = saving
	slots.chosen.connect(_on_save_slot_chosen.bind(slots, saving))
	slots.closed.connect(_on_save_slots_closed.bind(slots))
	$GarageUI.add_child(slots)


func _on_save_slot_chosen(slot: int, slots: Control, saving: bool) -> void:
	slots.queue_free()
	if saving:
		GameState.current_scene_path = GameState.scene_garage()
		GameState.save_game(slot)
		_sync_menu_nav()
		return
	if GameState.load_game(slot):
		GameState.go_to_saved_scene(get_tree())
	else:
		_sync_menu_nav()


func _on_save_slots_closed(slots: Control) -> void:
	slots.queue_free()
	_clock_menu.visible = true
	_sync_menu_nav()


func _on_clock_quit_menu_pressed() -> void:
	get_tree().change_scene_to_file(GameState.SCENE_MAIN_MENU)
	_clock_menu.visible = false
	_sync_menu_nav()


func _on_clock_close_pressed() -> void:
	_reset_clock_menu_page()
	_clock_menu.visible = false
	_sync_menu_nav()


func _on_clock_settings_pressed() -> void:
	_clock_main.visible = false
	_clock_settings.visible = true
	_refresh_clock_settings()
	_sync_menu_nav()


func _on_clock_settings_back_pressed() -> void:
	_close_clock_settings()


func _on_clock_controls_pressed() -> void:
	_ControlsSetup.new().open(self, _clock_settings, $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/ControlsBtn)




func _close_clock_settings() -> void:
	GameState.save_settings()
	_clock_settings.visible = false
	_clock_main.visible = true
	_sync_menu_nav()


func _refresh_clock_settings() -> void:
	_clock_master.set_value_no_signal(db_to_linear(AudioServer.get_bus_volume_db(0)))
	_clock_music.set_pressed_no_signal(GameState.music_enabled)
	_clock_music_volume.set_value_no_signal(GameState.music_volume)
	_clock_arcade.set_pressed_no_signal(GameState.arcade_drive)
	_clock_auto_clutch.set_pressed_no_signal(GameState.auto_clutch)
	_show_retro_switch()
	_clock_imperial.set_pressed_no_signal(GameState.imperial_units)
	_clock_skip_cruise.set_pressed_no_signal(GameState.skip_cruise)
	var vbox := $GarageUI/ClockMenu/SettingsPanel/Margin/VBox
	if vbox.has_node("NavDrawRouteCheck"):
		(vbox.get_node("NavDrawRouteCheck") as CheckBox).set_pressed_no_signal(GameState.nav_draw_route)
	if vbox.has_node("NavAutoIndicatorsCheck"):
		(vbox.get_node("NavAutoIndicatorsCheck") as CheckBox).set_pressed_no_signal(GameState.nav_auto_indicators)
	if vbox.has_node("NavDestinationArrowCheck"):
		(vbox.get_node("NavDestinationArrowCheck") as CheckBox).set_pressed_no_signal(GameState.nav_destination_arrow)


func _on_clock_graphics_pressed() -> void:
	var page := _GraphicsSetup.new()
	page.tree_exited.connect(_show_retro_switch)
	page.open(self, _clock_settings, $GarageUI/ClockMenu/SettingsPanel/Margin/VBox/GraphicsBtn)


func _on_clock_retro_switch_pressed() -> void:
	GameState.cycle_retro()
	_show_retro_switch()


func _show_retro_switch() -> void:
	_clock_retro.text = GameState.retro_switch_text()


func _on_clock_master_volume_changed(value: float) -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(value))


func _on_clock_music_toggled(pressed: bool) -> void:
	GameState.set_music_enabled(pressed)


func _on_clock_music_volume_changed(value: float) -> void:
	GameState.set_music_volume(value)


func _on_clock_arcade_toggled(pressed: bool) -> void:
	GameState.set_arcade_drive(pressed)


func _on_clock_auto_clutch_toggled(pressed: bool) -> void:
	GameState.set_auto_clutch(pressed)


func _on_clock_imperial_toggled(pressed: bool) -> void:
	GameState.set_imperial_units(pressed)


func _on_clock_skip_cruise_toggled(pressed: bool) -> void:
	GameState.set_skip_cruise(pressed)


func _on_clock_nav_draw_route_toggled(pressed: bool) -> void:
	GameState.set_nav_draw_route(pressed)


func _on_clock_nav_auto_indicators_toggled(pressed: bool) -> void:
	GameState.set_nav_auto_indicators(pressed)


func _on_clock_nav_destination_arrow_toggled(pressed: bool) -> void:
	GameState.set_nav_destination_arrow(pressed)


func _start_wheel_change(wheel_id: String) -> void:
	if _bay_busy:
		return
	if GameState.free_spare_count("wheels", wheel_id) <= 0 or wheel_id == GameState.equipped_wheel_id:
		return
	var wheel: Dictionary = GameState.listing_by_id(GameState.WHEELS, wheel_id)
	if wheel.is_empty():
		return
	_bay_busy = true
	_hide_garage_overlays()
	await _run_wheel_change(wheel)
	if not is_instance_valid(self):
		return
	_bay_busy = false


func _shop_sound(sound_name: String) -> void:
	if not _shop_players.has(sound_name):
		var player := AudioStreamPlayer.new()
		player.stream = _ShopSounds.stream(sound_name)
		player.volume_db = -6.0
		player.max_polyphony = 4
		add_child(player)
		_shop_players[sound_name] = player
	(_shop_players[sound_name] as AudioStreamPlayer).play()


func _shop_sound_stop(sound_name: String) -> void:
	if _shop_players.has(sound_name):
		(_shop_players[sound_name] as AudioStreamPlayer).stop()


## The jack rolls in and raises the car.
func _jack_up(car_start: Vector3) -> void:
	await _tween_global_pos(_lift, _jack_work_spot(), _T_JACK)
	if not is_instance_valid(self):
		return
	_shop_sound("jack_pump")
	var lift_to := car_start + Vector3(0.0, _LIFT_HEIGHT, 0.0)
	await _tween_car_and_jack(lift_to, 1.0, _T_LIFT)
	if not is_instance_valid(self):
		return
	await _pause(_T_PAUSE)


## Where the jack stops: rolled straight ahead, saddle first, from its corner until its
## front wheels are _JACK_GAP short of the car's side.
func _jack_work_spot() -> Vector3:
	var home := _lift_home.origin
	var body := _car_pivot.get_node_or_null("CarBody") as Node3D
	if body == null:
		return home
	var box := _world_mesh_aabb(body)
	var ahead := _lift_home.basis.x
	ahead.y = 0.0
	ahead = ahead.normalized()
	if box.size == Vector3.ZERO or ahead.x <= 0.01:
		return home
	var front := home + ahead * _JACK_FRONT
	var travel := (box.position.x - _JACK_GAP - front.x) / ahead.x
	return home + ahead * maxf(travel, 0.0)


## The jack lets the car down and rolls home.
func _jack_down(car_start: Vector3) -> void:
	_shop_sound("jack_release")
	await _tween_car_and_jack(car_start, 0.0, _T_LIFT)
	if not is_instance_valid(self):
		return
	await _tween_global_xform(_lift, _lift_home, _T_JACK)


## The car goes up, the wheels on it roll away together, the new set rolls in together and
## goes on, and the car comes down.
func _run_wheel_change(wheel: Dictionary) -> void:
	var car_start := _car_pivot.position
	var had_wheels := GameState.has_wheels()
	await _jack_up(car_start)
	if not is_instance_valid(self):
		return
	var old_radius := _roll_radius(GameState.get_equipped_wheel(), GameState.has_tires())
	var radius := _roll_radius(wheel, not GameState.shelved_wheel_tires_id(str(wheel.get("id", ""))).is_empty())
	var wheels := _take_wheels_off(had_wheels)
	if had_wheels:
		var off: Array[Callable] = []
		for each in wheels:
			off.append(_roll_wheel_away.bind(each, old_radius))
		await _await_all(off)
		if not is_instance_valid(self):
			return
	var on: Array[Callable] = []
	for each in wheels:
		on.append(_roll_wheel_on.bind(each, wheel, radius))
	await _await_all(on)
	if not is_instance_valid(self):
		return
	await _jack_down(car_start)
	if not is_instance_valid(self):
		return
	var err := GameState.buy_or_equip_wheel(str(wheel.get("id", "")))
	if err.is_empty() and _car_pivot.has_method(&"apply_equipped_wheels"):
		_car_pivot.call(&"apply_equipped_wheels")
	_align_wheels_to_floor()
	_refresh_hud()


## Takes each wheel off its hub into the garage, drawn with the set on the car if `shown`.
func _take_wheels_off(shown: bool) -> Array[Dictionary]:
	var wheels: Array[Dictionary] = []
	for wname in _WHEEL_NODES:
		var mount := _car_pivot.get_node_or_null(wname) as Node3D
		if mount == null:
			continue
		if shown and _car_pivot.has_method(&"apply_wheel_to_mount"):
			_car_pivot.call(&"apply_wheel_to_mount", mount, GameState.get_equipped_wheel())
		wheels.append(_take_wheel_off(mount, str(wname)))
	return wheels


## A set rolls in from where the old one went, rises onto the hub, and is bolted up.
func _roll_wheel_on(wheel: Dictionary, part: Dictionary, radius: float) -> void:
	var mount: Node3D = wheel["mount"]
	var kept_scale: Vector3 = wheel["scale"]
	if _car_pivot.has_method(&"apply_wheel_to_mount"):
		_car_pivot.call(&"apply_wheel_to_mount", mount, part)
	var upright: Basis = (wheel["mounted"] as Basis).orthonormalized()
	mount.global_transform = Transform3D(upright.scaled(kept_scale), wheel["spot"])
	wheel["facing"] = upright
	await _roll_wheel(wheel, wheel["floor"], radius)
	if not is_instance_valid(mount):
		return
	await _lift_to_axle(mount, wheel["axle"], wheel["mounted"], _T_RISE)
	if not is_instance_valid(mount):
		return
	await _pause(float(wheel["turn"]) * _T_WRENCH_GAP)
	if not is_instance_valid(mount):
		return
	_shop_sound("wrench")
	remove_child(mount)
	(wheel["parent"] as Node).add_child(mount)
	mount.transform = wheel["home_local"]


func _on_wheels_off_pressed() -> void:
	_hide_parts_board()
	if _bay_busy or not GameState.has_wheels():
		return
	_bay_busy = true
	_hide_garage_overlays()
	await _run_wheels_off()
	if not is_instance_valid(self):
		return
	_bay_busy = false


## The car goes up and the wheels, tires and all, roll away to spare parts, and the car comes
## down with none.
func _run_wheels_off() -> void:
	var car_start := _car_pivot.position
	await _jack_up(car_start)
	if not is_instance_valid(self):
		return
	var radius := _roll_radius(GameState.get_equipped_wheel(), GameState.has_tires())
	var wheels := _take_wheels_off(true)
	var off: Array[Callable] = []
	for wheel in wheels:
		off.append(_roll_wheel_away.bind(wheel, radius))
	await _await_all(off)
	if not is_instance_valid(self):
		return
	GameState.remove_wheels()
	for wheel in wheels:
		var mount: Node3D = wheel["mount"]
		remove_child(mount)
		(wheel["parent"] as Node).add_child(mount)
		mount.transform = wheel["home_local"]
		mount.visible = false
	await _jack_down(car_start)
	if not is_instance_valid(self):
		return
	if _car_pivot.has_method(&"apply_equipped_wheels"):
		_car_pivot.call(&"apply_equipped_wheels")
	_refresh_hud()


## The tire machine on the chosen wheels: one wheel on the table stands for the set, its old
## tire coming off and the new one going on. It stays open on those wheels until the player
## leaves.
func _start_shelf_tire_change(wheel_id: String, tire_id: String) -> void:
	if _bay_busy:
		return
	var has_old := not GameState.shelved_wheel_tires_id(wheel_id).is_empty()
	if tire_id.is_empty() and not has_old:
		return
	if not tire_id.is_empty() and GameState.spare_count(tire_id) <= 0:
		return
	_bay_busy = true
	_hide_garage_overlays()
	await _run_shelf_tire_change(wheel_id, has_old, not tire_id.is_empty())
	if not is_instance_valid(self):
		return
	if tire_id.is_empty():
		GameState.remove_tires_from_shelved_wheels(wheel_id)
	else:
		GameState.fit_tires_on_shelved_wheels(wheel_id, tire_id)
	_refresh_hud()
	_bay_busy = false
	_show_tire_board(wheel_id)


func _run_shelf_tire_change(wheel_id: String, has_old: bool, has_new: bool) -> void:
	var radius := _roll_radius(GameState.listing_by_id(GameState.WHEELS, wheel_id), true)
	var on_table := _TIRE_MACHINE_SPOT + Vector3(0.0, _TIRE_TABLE_Y + _TIRE_THICK * 0.5, 0.0)
	var rim := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius * 0.62
	mesh.bottom_radius = radius * 0.62
	mesh.height = _TIRE_THICK * 1.2
	rim.mesh = mesh
	rim.material_override = _prop_mat(Color(0.6, 0.6, 0.62), 0.8, 0.3)
	add_child(rim)
	rim.global_position = on_table
	var rings: Array[MeshInstance3D] = []
	_shop_sound("motor")
	if has_old:
		var old := _tire_ring(radius, on_table)
		rings.append(old)
		_shop_sound("bead_pop")
		await _move_tire(old, on_table + Vector3(0.0, 0.3, 0.0), _TIRE_STACK_OLD + Vector3(0.0, _TIRE_THICK * 0.5, 0.0))
		if not is_instance_valid(self):
			return
	if has_new:
		var fresh := _tire_ring(radius, _TIRE_STACK_NEW + Vector3(0.0, _TIRE_THICK * 0.5, 0.0))
		rings.append(fresh)
		await _move_tire(fresh, on_table + Vector3(0.0, 0.3, 0.0), on_table)
		if not is_instance_valid(self):
			return
		fresh.visible = false
		_shop_sound("air")
	_shop_sound_stop("motor")
	for ring in rings:
		ring.queue_free()
	rim.queue_free()


## How far a set's axles sit off the floor as it rolls: on its tires, or on bare rims.
func _roll_radius(wheel: Dictionary, with_tires: bool) -> float:
	return (_TIRE_RADIUS if with_tires else _RIM_RADIUS) * float(wheel.get("scale", 1.0))


## Runs the coroutines side by side and waits for them all.
func _await_all(jobs: Array[Callable]) -> void:
	var left := [jobs.size()]
	for job in jobs:
		_finish_job(job, left)
	while left[0] > 0 and is_instance_valid(self):
		await get_tree().process_frame


func _finish_job(job: Callable, left: Array) -> void:
	await job.call()
	left[0] -= 1


## Takes a wheel off its hub into the garage and says where it came from and is going.
func _take_wheel_off(mount: Node3D, wname: String) -> Dictionary:
	var world_xf := mount.global_transform
	var axle := world_xf.origin
	var floor_pos := Vector3(axle.x, axle.y - _LIFT_HEIGHT, axle.z)
	var parent := mount.get_parent()
	var home_local := mount.transform
	parent.remove_child(mount)
	add_child(mount)
	mount.global_transform = world_xf
	return {
		"mount": mount,
		"parent": parent,
		"home_local": home_local,
		"mounted": world_xf.basis,
		"axle": axle,
		"floor": floor_pos,
		"spot": Vector3(axle.x, floor_pos.y, float(_TIRE_WAIT_Z[wname])),
		"scale": mount.scale,
		"facing": world_xf.basis.orthonormalized(),
		"turn": _WHEEL_NODES.find(wname),
	}


func _roll_wheel_away(wheel: Dictionary, radius: float) -> void:
	var mount: Node3D = wheel["mount"]
	await _pause(float(wheel["turn"]) * _T_WRENCH_GAP)
	if not is_instance_valid(mount):
		return
	_shop_sound("wrench")
	await _pause(_T_WRENCH)
	if not is_instance_valid(mount):
		return
	await _tween_global_pos(mount, wheel["floor"], _T_DROP)
	if not is_instance_valid(mount):
		return
	_shop_sound("thud")
	await _roll_wheel(wheel, wheel["spot"], radius)


func _roll_wheel(wheel: Dictionary, to: Vector3, radius: float) -> void:
	var mount: Node3D = wheel["mount"]
	var duration := mount.global_position.distance_to(to) / _TIRE_ROLL_SPEED
	wheel["facing"] = await _roll_node(mount, to, radius, duration, wheel["mounted"], wheel["facing"])


## A tire swings up to `over`, then across and down to `to`.
func _move_tire(tire: Node3D, over: Vector3, to: Vector3) -> void:
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(tire, "global_position", over, _T_TIRE_MOVE)
	tw.tween_property(tire, "global_position", to, _T_TIRE_MOVE)
	await tw.finished


## A tire on its own, lying flat, drawn around a wheel of this radius.
func _tire_ring(radius: float, at: Vector3) -> MeshInstance3D:
	var ring := MeshInstance3D.new()
	var mesh := TorusMesh.new()
	mesh.inner_radius = radius * 0.62
	mesh.outer_radius = radius * 1.08
	ring.mesh = mesh
	ring.material_override = _prop_mat(Color(0.04, 0.04, 0.04), 0.0, 0.9)
	add_child(ring)
	ring.global_position = at
	return ring


func _tween_global_pos(node: Node3D, to: Vector3, duration: float) -> void:
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(node, "global_position", to, duration)
	await tw.finished


## Moves the car to `car_to` while the jack's arm goes to `raise_to` (0 down, 1 up).
func _tween_car_and_jack(car_to: Vector3, raise_to: float, duration: float) -> void:
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.set_parallel(true)
	tw.tween_property(_car_pivot, "position", car_to, duration)
	tw.tween_property(_jack, "raise", raise_to, duration)
	await tw.finished


func _tween_global_xform(node: Node3D, to: Transform3D, duration: float) -> void:
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(node, "global_transform", to, duration)
	await tw.finished


## Roll `node` along the ground from its current spot to `to`. Local +Y is the axle,
## same as the drive-out spin. Returns the upright facing at the end of the roll.
func _roll_node(node: Node3D, to: Vector3, radius: float, duration: float, mounted: Basis, from_facing: Basis) -> Basis:
	var start_pos := node.global_position
	var travel := Vector3(to.x - start_pos.x, 0.0, to.z - start_pos.z)
	var dist := travel.length()
	var facing := _facing_for_travel(mounted, travel)
	if dist <= 0.001 or not is_instance_valid(node):
		if is_instance_valid(node):
			node.global_position = to
		return facing
	var wheel_scale := node.scale
	var safe_r := maxf(radius, 0.08)
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_LINEAR)
	tw.tween_method(
		_apply_roll.bind(node, start_pos, to, from_facing, facing, dist, safe_r, wheel_scale),
		0.0,
		1.0,
		duration
	)
	await tw.finished
	return facing


## Upright wheel whose axle (local +Y) is perpendicular to `travel`.
func _facing_for_travel(mounted: Basis, travel: Vector3) -> Basis:
	var upright := mounted.orthonormalized()
	var flat := Vector3(travel.x, 0.0, travel.z)
	if flat.length() < 0.001:
		return upright
	var dir := flat.normalized()
	var current := upright.y
	current.y = 0.0
	if current.length() < 0.001:
		current = Vector3.RIGHT
	else:
		current = current.normalized()
	var axle := Vector3.UP.cross(dir)
	if axle.length() < 0.001:
		return upright
	axle = axle.normalized()
	if current.dot(axle) < 0.0:
		axle = -axle
	var yaw := current.signed_angle_to(axle, Vector3.UP)
	return Basis(Vector3.UP, yaw) * upright


func _lift_to_axle(node: Node3D, axle: Vector3, mounted: Basis, duration: float) -> void:
	var start_pos := node.global_position
	var start_basis := node.global_basis.orthonormalized()
	var goal := mounted.orthonormalized()
	var wheel_scale := node.scale
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_method(
		_apply_lift.bind(node, start_pos, axle, start_basis, goal, wheel_scale),
		0.0,
		1.0,
		duration
	)
	await tw.finished


func _pause(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout


func _apply_roll(t: float, node: Node3D, start_pos: Vector3, to: Vector3, from_facing: Basis, facing: Basis, dist: float, safe_r: float, wheel_scale: Vector3) -> void:
	if not is_instance_valid(node):
		return
	var turn := clampf(t / 0.22, 0.0, 1.0)
	var turned := from_facing.slerp(facing, turn)
	var forward := -turned.x
	forward.y = 0.0
	var spin := 0.0
	var travel := Vector3(to.x - start_pos.x, 0.0, to.z - start_pos.z)
	if forward.length() > 0.001 and travel.length() > 0.001:
		spin = signf(travel.normalized().dot(forward.normalized())) * (dist * t) / safe_r
	var basis := (turned * Basis(Vector3.UP, spin)).scaled(wheel_scale)
	node.global_transform = Transform3D(basis, start_pos.lerp(to, t))


func _apply_lift(t: float, node: Node3D, start_pos: Vector3, to: Vector3, start_basis: Basis, goal: Basis, wheel_scale: Vector3) -> void:
	if not is_instance_valid(node):
		return
	var basis := start_basis.slerp(goal, t).scaled(wheel_scale)
	node.global_transform = Transform3D(basis, start_pos.lerp(to, t))


func _on_stats_close_pressed() -> void:
	_stats_panel.visible = false
	_sync_menu_nav()


func _build_radio_hint() -> void:
	_radio_hint = Label.new()
	_radio_hint.name = "RadioHint"
	_radio_hint.visible = false
	_radio_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_radio_hint.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_radio_hint.offset_left = -560.0
	_radio_hint.offset_top = -92.0
	_radio_hint.offset_right = 560.0
	_radio_hint.offset_bottom = -52.0
	_radio_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_radio_hint.text = "Power, volume, presets, and tuning. R or Esc puts the radio back"
	_radio_hint.add_theme_font_size_override(&"font_size", 22)
	_radio_hint.add_theme_color_override(&"font_color", Color(0.96, 0.93, 0.86))
	_garage_ui.add_child(_radio_hint)


func _bring_radio_forward() -> void:
	if _radio == null or _radio_inspecting or _bay_busy or _departing:
		return
	_hang_calendar()
	_hang_map()
	_hide_garage_overlays()
	if _radio_blend <= 0.001:
		_radio_home = _radio.global_transform
	_radio_inspecting = true
	if _radio_hint != null:
		_radio_hint.visible = true
	if _radio_tween != null:
		_radio_tween.kill()
	_radio_tween = create_tween()
	_radio_tween.tween_property(self, "_radio_blend", 1.0, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _hang_radio() -> void:
	if not _radio_inspecting:
		return
	_radio_inspecting = false
	_end_radio_drag()
	if _radio_hint != null:
		_radio_hint.visible = false
	if _radio_tween != null:
		_radio_tween.kill()
	_radio_tween = create_tween()
	_radio_tween.tween_property(self, "_radio_blend", 0.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func _snap_radio_home() -> void:
	if _radio == null:
		return
	_radio_inspecting = false
	_end_radio_drag()
	if _radio_hint != null:
		_radio_hint.visible = false
	_radio_blend = 0.0
	if _radio_tween != null:
		_radio_tween.kill()
	if _radio_tune_tween != null:
		_radio_tune_tween.kill()
	_radio.global_transform = _radio_home


func _update_radio_transform() -> void:
	if _radio == null:
		return
	if _radio_blend <= 0.0001:
		if not _radio_inspecting:
			_radio.global_transform = _radio_home
		return
	var face := _radio_home.interpolate_with(_radio_face_transform(), _radio_blend)
	var grown := lerpf(1.0, _RADIO_INSPECT_SCALE, _radio_blend)
	face.basis = face.basis.orthonormalized().scaled(Vector3(grown, grown, grown))
	_radio.global_transform = face


func _radio_face_transform() -> Transform3D:
	var cam_xf := _camera.global_transform
	var pos := cam_xf.origin - cam_xf.basis.z * _RADIO_INSPECT_DISTANCE
	return Transform3D.IDENTITY.translated(pos).looking_at(cam_xf.origin, Vector3.UP)


## "power", "tune", "volume", "1"-"5", "body" when the set itself is hit, or "" when the click misses.
func _radio_hit(screen_pos: Vector2) -> String:
	var hit := _raycast(screen_pos)
	if hit.is_empty():
		return ""
	var node := hit.get("collider") as Node
	while node != null and node != self:
		if node.has_meta(&"radio_control"):
			return str(node.get_meta(&"radio_control"))
		if node == _radio:
			return "body"
		node = node.get_parent()
	return ""


func _radio_tooltip() -> String:
	var part := _radio_hit(GameState.pointer_position(get_viewport()))
	match part:
		"power":
			return "Switch off" if GameState.music_enabled else "Switch on"
		"tune":
			return "Tune"
		"volume":
			return "Volume"
		"1", "2", "3", "4", "5":
			var saved := GameState.radio_memory_frequency(int(part))
			if saved < 0.0:
				return "Memory %s" % part
			var station: Dictionary = GameState.radio_station_at(saved)
			if station.is_empty():
				return "Memory %s, %d" % [part, int(round(saved))]
			return "Memory %s, %s" % [part, str(station.get("id", ""))]
		_:
			return ""


func _on_radio_pressed(screen_pos: Vector2) -> void:
	var part := _radio_hit(screen_pos)
	if part.is_empty():
		_hang_radio()
		return
	if part == "body":
		return
	if part == "power":
		_toggle_radio_power()
		return
	if part == "tune" or part == "volume":
		if _radio_tune_tween != null:
			_radio_tune_tween.kill()
		_radio_drag = part
		return
	if part.is_valid_int():
		_press_radio_memory(int(part))


func _toggle_radio_power() -> void:
	GameState.toggle_music()
	if _clock_settings.visible:
		_clock_music.set_pressed_no_signal(GameState.music_enabled)


func _end_radio_drag() -> void:
	if _radio_drag == "volume":
		GameState.save_settings()
	_radio_drag = ""


func _drag_radio(dx: float) -> void:
	if _radio_tune_tween != null:
		_radio_tune_tween.kill()
	GameState.set_radio_frequency(GameState.radio_frequency + dx * _RADIO_DRAG_HZ)


func _drag_radio_volume(dx: float) -> void:
	GameState.set_music_volume(GameState.music_volume + dx * _RADIO_DRAG_VOL)


func _press_radio_memory(button: int) -> void:
	var saved := GameState.radio_memory_frequency(button)
	if saved < 0.0:
		return
	_slide_radio_to(saved)


func _slide_radio_to(freq: float) -> void:
	if _radio_tune_tween != null:
		_radio_tune_tween.kill()
	_radio_tune_tween = create_tween()
	_radio_tune_tween.tween_method(Callable(GameState, "set_radio_frequency"), GameState.radio_frequency, freq, 0.55).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func _bring_calendar_forward() -> void:
	if _calendar_inspecting:
		return
	_hang_map()
	_hide_garage_overlays()
	_calendar_home = _calendar.global_transform
	_calendar_inspecting = true
	_calendar_hint.visible = true
	if _calendar_tween != null:
		_calendar_tween.kill()
	_calendar_tween = create_tween()
	_calendar_tween.tween_property(self, "_calendar_blend", 1.0, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _hang_calendar() -> void:
	if not _calendar_inspecting:
		return
	_calendar_inspecting = false
	_calendar_hint.visible = false
	if _calendar_tween != null:
		_calendar_tween.kill()
	_calendar_tween = create_tween()
	_calendar_tween.tween_property(self, "_calendar_blend", 0.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func _update_calendar_transform() -> void:
	if _calendar_blend <= 0.0001:
		if not _calendar_inspecting:
			_calendar.global_transform = _calendar_home
		return
	_calendar.global_transform = _calendar_home.interpolate_with(_calendar_inspect_transform(), _calendar_blend)


func _calendar_inspect_transform() -> Transform3D:
	var cam_xf := _camera.global_transform
	var pos := cam_xf.origin - cam_xf.basis.z * 1.2
	return Transform3D.IDENTITY.translated(pos).looking_at(cam_xf.origin, Vector3.UP)


## A framed plan of the city, on the back wall. Clicking it brings the same sheet forward.
func _build_city_map() -> void:
	var track := TrackFile.load_path(Locations.map_path(GameState.location))
	var errors: Array = track.get("errors", [])
	if not errors.is_empty():
		push_error("City map: %s" % str(errors[0]))
		return
	_map = StaticBody3D.new()
	_map.name = "InteractMap"
	# The wall the garage opens facing. Local -Z points into the room.
	_map.basis = Basis(Vector3(0.0, 0.0, -1.0), Vector3(0.0, 1.0, 0.0), Vector3(1.0, 0.0, 0.0))
	_map.position = Vector3(3.7, 1.65, -2.505)
	add_child(_map)
	_map.set_meta(&"garage_interact", &"map")
	_map_board(_map, Vector3(_MAP_SHEET.x + 0.1, _MAP_SHEET.y + 0.1, 0.03), Vector3(0.0, 0.0, 0.006), Color(0.32, 0.2, 0.11), 0.62)
	_map_board(_map, Vector3(_MAP_SHEET.x, _MAP_SHEET.y, 0.008), Vector3(0.0, 0.0, -0.012), Color(0.9, 0.86, 0.76), 0.9)
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(_MAP_SHEET.x + 0.12, _MAP_SHEET.y + 0.12, 0.08)
	shape.shape = box
	_map.add_child(shape)
	_draw_city_map(_map, track)
	_map_home = _map.global_transform
	_map_hint = Label.new()
	_map_hint.name = "MapHint"
	_map_hint.visible = false
	_map_hint.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_map_hint.offset_left = -460.0
	_map_hint.offset_top = -92.0
	_map_hint.offset_right = 460.0
	_map_hint.offset_bottom = -52.0
	_map_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_map_hint.text = "Click a place or press its number to drive there. M or Esc puts the map back"
	_map_hint.add_theme_font_size_override(&"font_size", 22)
	_map_hint.add_theme_color_override(&"font_color", Color(0.96, 0.93, 0.86))
	_garage_ui.add_child(_map_hint)


func _draw_city_map(host: Node3D, track: Dictionary) -> void:
	var min_x := INF
	var max_x := -INF
	var min_y := INF
	var max_y := -INF
	var nodes: Dictionary = track["nodes"]
	for id: int in nodes:
		var node: Dictionary = nodes[id]
		min_x = minf(min_x, float(node["x"]))
		max_x = maxf(max_x, float(node["x"]))
		min_y = minf(min_y, float(node["y"]))
		max_y = maxf(max_y, float(node["y"]))
	for pid: String in track["poi_order"]:
		var poi: Dictionary = track["pois"][pid]
		min_x = minf(min_x, float(poi["x"]))
		max_x = maxf(max_x, float(poi["x"]))
		min_y = minf(min_y, float(poi["y"]))
		max_y = maxf(max_y, float(poi["y"]))
	var town := Rect2(min_x, min_y, max_x - min_x, max_y - min_y).grow(_MAP_RIVER_SHOWN)
	for landmark: Dictionary in track.get("landmarks", []):
		var area := TrackFile.landmark_footprint(landmark)
		if str(landmark["kind"]) == "river":
			area = area.intersection(town)
			if not area.has_area():
				continue
		min_x = minf(min_x, area.position.x)
		max_x = maxf(max_x, area.end.x)
		min_y = minf(min_y, area.position.y)
		max_y = maxf(max_y, area.end.y)
	min_x -= 24.0
	max_x += 24.0
	min_y -= 24.0
	max_y += 24.0
	var span_x := maxf(max_x - min_x, 1.0)
	var span_y := maxf(max_y - min_y, 1.0)
	var scale := minf(_MAP_DRAW.x / span_x, _MAP_DRAW.y / span_y)
	var layout := {
		"cx": (min_x + max_x) * 0.5,
		"cy": (min_y + max_y) * 0.5,
		"scale": scale,
		"shift_y": 0.0,
	}
	var paper := SurfaceTool.new()
	paper.begin(Mesh.PRIMITIVE_TRIANGLES)
	_map_quad(paper, Vector2(0.0, 0.0), Vector2(_MAP_DRAW.x * 0.5, 0.0), Vector2(0.0, _MAP_DRAW.y * 0.5), Color(0.55, 0.62, 0.46))
	_add_map_mesh(host, "Paper", paper, -0.022)
	_draw_map_landmarks(host, track, layout)
	var blocks := SurfaceTool.new()
	blocks.begin(Mesh.PRIMITIVE_TRIANGLES)
	for raw: Dictionary in track.get("buildings", []):
		var color := Color(0.45, 0.42, 0.38)
		if raw.has("color"):
			color = raw["color"]
		var center := _map_point(layout, float(raw["x"]), float(raw["y"]))
		var half := Vector2(float(raw["w"]), float(raw["d"])) * scale * 0.5
		_map_quad(blocks, center, Vector2(half.x, 0.0), Vector2(0.0, half.y), color.darkened(0.15))
	_add_map_mesh(host, "Blocks", blocks, -0.026)
	var streets := SurfaceTool.new()
	streets.begin(Mesh.PRIMITIVE_TRIANGLES)
	var seen := {}
	for road: Dictionary in track["roads"]:
		var a_id := int(road["from"])
		var b_id := int(road["to"])
		var key := "%d-%d" % [mini(a_id, b_id), maxi(a_id, b_id)]
		if seen.has(key) or not nodes.has(a_id) or not nodes.has(b_id):
			continue
		seen[key] = true
		var a: Dictionary = nodes[a_id]
		var b: Dictionary = nodes[b_id]
		var from_pt := _map_point(layout, float(a["x"]), float(a["y"]))
		var to_pt := _map_point(layout, float(b["x"]), float(b["y"]))
		var span := to_pt - from_pt
		var length := span.length()
		if length < 0.0008:
			continue
		var dir := span / length
		var half_w := maxf(float(road.get("width", 16.0)) * scale * 0.5, 0.0045)
		_map_quad(streets, (from_pt + to_pt) * 0.5, dir * length * 0.5, Vector2(-dir.y, dir.x) * half_w, Color(0.32, 0.32, 0.34))
	_add_map_mesh(host, "Streets", streets, -0.03)
	_map_spots = []
	_map_number_ids = []
	var marks := SurfaceTool.new()
	marks.begin(Mesh.PRIMITIVE_TRIANGLES)
	var names := Node3D.new()
	names.name = "Names"
	names.position = Vector3(0.0, 0.0, -0.042)
	host.add_child(names)
	for pid: String in track["poi_order"]:
		if pid == GameState.POI_HIGHWAY:
			continue
		_map_number_ids.append(pid)
		var poi: Dictionary = track["pois"][pid]
		var at := _map_point(layout, float(poi["x"]), float(poi["y"]))
		var color: Color = _MAP_POI_COLOR.get(pid, Color(0.9, 0.82, 0.3))
		_map_quad(marks, at, Vector2(0.016, 0.0), Vector2(0.0, 0.016), color)
		var shortcut := _map_number_ids.size()
		_add_map_marker_number(names, at, shortcut)
		var lab := Label3D.new()
		var place_name := str(poi["name"])
		lab.text = place_name
		var em := 40.0 * 0.00105
		var half_w := maxf(place_name.length() * em * 0.34, 0.03)
		var label_at: Vector2
		if GameState.location == Locations.ST_LOUIS:
			# St Louis places captions on the right side of the markers.
			label_at = at + Vector2(0.024 + half_w, 0.0)
		else:
			var nudge: Vector2 = _MAP_LABEL_NUDGE.get(pid, Vector2(0.0, 0.04))
			label_at = at + nudge
		_map_spots.append({
			"id": pid,
			"at": at,
			"label": label_at,
			"half": Vector2(half_w, em * 0.9),
		})
		lab.position = Vector3(label_at.x, label_at.y, 0.0)
		lab.font_size = 40
		lab.pixel_size = 0.00105
		lab.modulate = Color(0.98, 0.95, 0.88)
		lab.outline_modulate = Color(0.1, 0.07, 0.05)
		lab.outline_size = 6
		lab.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		lab.shaded = false
		lab.double_sided = false
		lab.rotation.y = PI
		names.add_child(lab)
	_add_map_mesh(host, "Places", marks, -0.034)
	var highway: Dictionary = track["pois"].get(GameState.POI_HIGHWAY, {})
	if not highway.is_empty():
		var exit_at := _map_point(layout, float(highway["x"]), float(highway["y"]))
		_draw_travel_sign(host, exit_at, float(highway["x"]) >= float(layout["cx"]))
	var title := Label3D.new()
	title.text = Locations.display_name(GameState.location)
	title.position = Vector3(0.0, _MAP_SHEET.y * 0.5 - 0.07, -_MAP_TITLE_Z)
	title.font_size = _MAP_TITLE_SIZE
	title.pixel_size = _MAP_TITLE_PIXEL
	title.modulate = Color(0.22, 0.14, 0.08)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.shaded = false
	title.rotation.y = PI
	host.add_child(title)


## The river, parks and lots on the paper, and the other landmarks' footprints over them, all
## cut off at the paper's edge.
func _draw_map_landmarks(host: Node3D, track: Dictionary, layout: Dictionary) -> void:
	var grounds := SurfaceTool.new()
	grounds.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pieces := SurfaceTool.new()
	pieces.begin(Mesh.PRIMITIVE_TRIANGLES)
	var paper := Rect2(-_MAP_DRAW * 0.5, _MAP_DRAW)
	var scale := float(layout["scale"])
	var ground_count := 0
	var piece_count := 0
	for landmark: Dictionary in track.get("landmarks", []):
		var kind := str(landmark["kind"])
		var color: Color = _MAP_LANDMARK_COLOR.get(kind, Color(0.7, 0.68, 0.62))
		if kind == "stadium" or kind == "smokestack":
			var middle := _map_point(layout, float(landmark["x"]), float(landmark["y"]))
			_map_disc(pieces, middle, float(landmark["r"]) * scale, color)
			piece_count += 1
			continue
		var area := TrackFile.landmark_footprint(landmark)
		var corner := _map_point(layout, area.position.x, area.position.y)
		var drawn := Rect2(corner, area.size * scale).intersection(paper)
		if not drawn.has_area():
			continue
		var ground := _MAP_GROUNDS.has(kind)
		_map_quad(grounds if ground else pieces, drawn.get_center(), Vector2(drawn.size.x * 0.5, 0.0), Vector2(0.0, drawn.size.y * 0.5), color)
		if ground:
			ground_count += 1
		else:
			piece_count += 1
	if ground_count > 0:
		_add_map_mesh(host, "Grounds", grounds, -0.024)
	if piece_count > 0:
		_add_map_mesh(host, "Landmarks", pieces, -0.025)


func _map_disc(st: SurfaceTool, center: Vector2, radius: float, color: Color) -> void:
	var sides := 20
	st.set_color(color)
	st.set_normal(Vector3(0.0, 0.0, -1.0))
	for i in sides:
		var a0 := TAU * float(i) / float(sides)
		var a1 := TAU * float(i + 1) / float(sides)
		st.add_vertex(Vector3(center.x, center.y, 0.0))
		st.add_vertex(Vector3(center.x + cos(a0) * radius, center.y + sin(a0) * radius, 0.0))
		st.add_vertex(Vector3(center.x + cos(a1) * radius, center.y + sin(a1) * radius, 0.0))


## A wide arrow at the highway's place on the sheet, pointing off that side, named for the other town.
func _draw_travel_sign(host: Node3D, at: Vector2, point_right: bool) -> void:
	var caption := Locations.display_name(Locations.other(GameState.location))
	var dir := 1.0 if point_right else -1.0
	var edge := _MAP_SHEET.x * 0.5 - 0.045
	var y := clampf(at.y, -_MAP_SHEET.y * 0.5 + 0.18, _MAP_SHEET.y * 0.5 - 0.18)
	var tip_x := clampf(at.x + dir * 0.05, -edge, edge)
	var base_x := tip_x - dir * 0.07
	var tail_x := clampf(tip_x - dir * 0.30, -edge, edge)
	var sign := SurfaceTool.new()
	sign.begin(Mesh.PRIMITIVE_TRIANGLES)
	var green := Color(0.10, 0.36, 0.24)
	var head := Color(0.16, 0.48, 0.30)
	var bar_cx := (tail_x + base_x) * 0.5
	_map_quad(sign, Vector2(bar_cx, y), Vector2((base_x - tail_x) * 0.5, 0.0), Vector2(0.0, 0.028), green)
	sign.set_color(head)
	sign.set_normal(Vector3(0.0, 0.0, -1.0))
	sign.add_vertex(Vector3(tip_x, y, 0.0))
	sign.add_vertex(Vector3(base_x, y - 0.048, 0.0))
	sign.add_vertex(Vector3(base_x, y + 0.048, 0.0))
	_add_map_mesh(host, "TravelSign", sign, -_MAP_ARROW_Z)
	var lab := Label3D.new()
	lab.text = caption
	lab.position = Vector3(bar_cx, y, -0.046)
	lab.font_size = 36
	lab.pixel_size = 0.00105
	lab.modulate = Color(0.96, 0.94, 0.86)
	lab.outline_modulate = Color(0.05, 0.12, 0.08)
	lab.outline_size = 6
	lab.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lab.shaded = false
	lab.rotation.y = PI
	host.add_child(lab)
	var mid_x := (tail_x + tip_x) * 0.5
	_map_spots.append({
		"id": GameState.POI_HIGHWAY,
		"at": Vector2(tip_x, y),
		"label": Vector2(mid_x, y),
		"half": Vector2(absf(tip_x - tail_x) * 0.5 + 0.02, 0.06),
	})


## The place under the pointer while the sheet is held up. Empty when the click misses every name and marker.
func _map_poi_at(screen_pos: Vector2) -> String:
	if _map == null or _map_blend < 0.9:
		return ""
	var hit := _raycast(screen_pos)
	if hit.is_empty():
		return ""
	var body := hit.get("collider") as Node
	if body != _map:
		return ""
	var local := _map.to_local(hit["position"])
	var at := Vector2(local.x, local.y)
	var best := ""
	var best_d := 1000.0
	for spot: Dictionary in _map_spots:
		var marker: Vector2 = spot["at"]
		var label: Vector2 = spot["label"]
		var half: Vector2 = spot["half"]
		var outside := Vector2(maxf(absf(at.x - label.x) - half.x, 0.0), maxf(absf(at.y - label.y) - half.y, 0.0))
		var on_label := outside.length() <= 0.008
		var marker_d := at.distance_to(marker)
		var on_marker := marker_d <= 0.022
		if not on_label and not on_marker:
			continue
		var dist := marker_d if on_marker and not on_label else outside.length()
		if dist < best_d:
			best_d = dist
			best = str(spot["id"])
	return best


func _map_number_key(event: InputEvent) -> bool:
	if not event is InputEventKey:
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo or key.ctrl_pressed or key.meta_pressed or key.alt_pressed:
		return false
	var index := _car_list_number_index(key.keycode)
	if index < 0 or index >= _map_number_ids.size():
		return false
	_choose_map_poi(_map_number_ids[index])
	return true


## Digit on a place's colored square: the number key that drives there.
func _add_map_marker_number(host: Node3D, at: Vector2, shortcut: int) -> void:
	var digit := Label3D.new()
	digit.name = "Marker%d" % shortcut
	digit.text = str(shortcut)
	digit.position = Vector3(at.x, at.y, 0.002)
	digit.font_size = 52
	digit.pixel_size = 0.00055
	digit.modulate = Color(0.98, 0.96, 0.9)
	digit.outline_modulate = Color(0.06, 0.04, 0.03)
	digit.outline_size = 10
	digit.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	digit.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	digit.shaded = false
	digit.double_sided = false
	digit.rotation.y = PI
	host.add_child(digit)


func _choose_map_poi(poi: String) -> void:
	if not _map_inspecting:
		return
	if poi == GameState.POI_GARAGE:
		_show_map_here()
		return
	if poi == GameState.POI_HIGHWAY:
		_hang_map()
		_start_travel()
		return
	var scene := _scene_for_poi(poi)
	if scene.is_empty():
		return
	_hang_map()
	_start_drive_out(scene)


func _show_map_here() -> void:
	if _say_bubble == null:
		return
	_map_here = true
	_say_after = Callable()
	_say_bubble.call(&"set_line", "You're here bud!", Vector2(380, 56), 26)
	_say_bubble.visible = true


func _set_map_hint_visible(show: bool) -> void:
	if _map_hint != null:
		_map_hint.visible = show
	if not show and _map_here:
		_map_here = false
		if _say_bubble != null:
			_say_bubble.visible = false
		_say_after = Callable()


func _map_point(layout: Dictionary, x: float, y: float) -> Vector2:
	var drawn := float(layout["scale"])
	return Vector2((x - float(layout["cx"])) * drawn, (y - float(layout["cy"])) * drawn + float(layout["shift_y"]))


func _map_quad(st: SurfaceTool, center: Vector2, along: Vector2, across: Vector2, color: Color) -> void:
	var bl := Vector3(center.x - along.x - across.x, center.y - along.y - across.y, 0.0)
	var br := Vector3(center.x + along.x - across.x, center.y + along.y - across.y, 0.0)
	var tr := Vector3(center.x + along.x + across.x, center.y + along.y + across.y, 0.0)
	var tl := Vector3(center.x - along.x + across.x, center.y - along.y + across.y, 0.0)
	st.set_color(color)
	st.set_normal(Vector3(0.0, 0.0, -1.0))
	st.add_vertex(bl)
	st.add_vertex(br)
	st.add_vertex(tr)
	st.add_vertex(bl)
	st.add_vertex(tr)
	st.add_vertex(tl)


func _add_map_mesh(host: Node3D, node_name: String, st: SurfaceTool, z: float) -> void:
	st.generate_normals()
	var mesh := st.commit()
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.92
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.surface_set_material(0, mat)
	var mi := MeshInstance3D.new()
	mi.name = node_name
	mi.mesh = mesh
	mi.position = Vector3(0.0, 0.0, z)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	host.add_child(mi)


func _map_board(host: Node3D, size: Vector3, pos: Vector3, color: Color, rough: float) -> void:
	var mi := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = rough
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	host.add_child(mi)


func _bring_map_forward() -> void:
	if _map == null or _map_inspecting:
		return
	_hang_calendar()
	_hide_garage_overlays()
	_map_inspecting = true
	_set_map_hint_visible(true)
	if _map_tween != null:
		_map_tween.kill()
	_map_tween = create_tween()
	_map_tween.tween_property(self, "_map_blend", 1.0, 0.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _hang_map() -> void:
	if not _map_inspecting:
		return
	_map_inspecting = false
	_set_map_hint_visible(false)
	if _map_tween != null:
		_map_tween.kill()
	_map_tween = create_tween()
	_map_tween.tween_property(self, "_map_blend", 0.0, 0.35).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func _update_map_transform() -> void:
	if _map == null:
		return
	if _map_blend <= 0.0001:
		if not _map_inspecting:
			_map.global_transform = _map_home
		return
	var fit := _map_inspect_fit()
	var face := _map_home.interpolate_with(_map_face_transform(), _map_blend)
	var grown := lerpf(1.0, fit.x, _map_blend)
	face.basis = face.basis.orthonormalized().scaled(Vector3(grown, grown, grown))
	face.origin += _camera.global_transform.basis.y * lerpf(0.0, fit.y, _map_blend)
	_map.global_transform = face


func _map_face_transform() -> Transform3D:
	var cam_xf := _camera.global_transform
	var pos := cam_xf.origin - cam_xf.basis.z * _MAP_INSPECT_DISTANCE
	return Transform3D.IDENTITY.translated(pos).looking_at(cam_xf.origin, Vector3.UP)


## Local Y of the sheet's bottom and the title's top. Both have to stay on screen.
func _map_legend_limits() -> Vector2:
	var title_center := _MAP_SHEET.y * 0.5 - 0.07
	var title_half := float(_MAP_TITLE_SIZE) * _MAP_TITLE_PIXEL * 0.5
	return Vector2(-_MAP_SHEET.y * 0.5, title_center + title_half)


## Pixels of the 3D view covered by the map hint. The view already stops at the status bar.
func _map_hint_clearance() -> float:
	var hint_band := 92.0
	if _map_hint != null:
		hint_band = -_map_hint.offset_top
	var bar_h := 44.0
	if _hud_bottom != null:
		bar_h = _hud_bottom.size.y
		if bar_h < 1.0:
			bar_h = -_hud_bottom.offset_top
	return maxf(hint_band - bar_h, 0.0) + 12.0


## Scale and upward shift that put the town name and the travel arrow on screen, above the hint.
func _map_inspect_fit() -> Vector2:
	var vp := _camera.get_viewport().get_visible_rect().size
	var half_px := maxf(vp.y * 0.5, 1.0)
	var half_h := _MAP_INSPECT_DISTANCE * tan(deg_to_rad(_camera.fov) * 0.5)
	var top_px := _MAP_INSPECT_MARGIN_TOP
	var bottom_px := _map_hint_clearance()
	if top_px + bottom_px > half_px * 0.85:
		var share := half_px * 0.85 / (top_px + bottom_px)
		top_px *= share
		bottom_px *= share
	var top_limit := half_h * (1.0 - top_px / half_px)
	var bottom_limit := half_h * (1.0 - bottom_px / half_px)
	var limits := _map_legend_limits()
	# The title sits closer than the sheet, so the same local offset lands further out on screen.
	var depth_term := _MAP_TITLE_Z * (top_limit + bottom_limit) / _MAP_INSPECT_DISTANCE
	var scale := (top_limit + bottom_limit) / (limits.y - limits.x + depth_term)
	var half_w := half_h * vp.x / maxf(vp.y, 1.0)
	scale = minf(scale, (half_w * 2.0 - 0.08) / _MAP_SHEET.x)
	var shift := -bottom_limit * (1.0 - _MAP_TITLE_Z * scale / _MAP_INSPECT_DISTANCE) - limits.x * scale
	return Vector2(scale, shift)


func _build_calendar_page() -> void:
	var host := _calendar.get_node("Labels") as Node3D
	for child in host.get_children():
		child.queue_free()
	var now := Time.get_datetime_dict_from_system()
	var year := int(now.get("year", 2026))
	var month := int(now.get("month", 1))
	var today := int(now.get("day", 1))
	var month_name: String = "Month"
	if month >= 1 and month < _MONTHS.size():
		month_name = _MONTHS[month]
	host.add_child(_cal_label("%s  %d" % [month_name, year], Vector3(0.0, 0.35, 0.0), 48, Color(0.98, 0.95, 0.9), 0.0032))
	var cell_w := 0.082
	var cell_h := 0.078
	var origin_x := -3.0 * cell_w
	var week_y := 0.22
	for i in 7:
		host.add_child(_cal_label(_WEEKDAYS[i], Vector3(origin_x + i * cell_w, week_y, 0.0), 22, Color(0.35, 0.18, 0.14), 0.0024))
	var first_wd := _weekday_sunday0(year, month, 1)
	var dim := _days_in_month(year, month)
	var col := first_wd
	var row := 0
	for day in range(1, dim + 1):
		var pos := Vector3(origin_x + col * cell_w, 0.12 - row * cell_h, 0.0)
		var is_today := day == today
		if is_today:
			var mark := MeshInstance3D.new()
			var quad := BoxMesh.new()
			quad.size = Vector3(0.07, 0.07, 0.002)
			var mat := StandardMaterial3D.new()
			mat.albedo_color = Color(0.75, 0.12, 0.12, 1)
			quad.material = mat
			mark.mesh = quad
			mark.position = pos + Vector3(0.0, 0.0, 0.002)
			host.add_child(mark)
		var color := Color(0.98, 0.94, 0.9) if is_today else Color(0.12, 0.1, 0.08)
		host.add_child(_cal_label(str(day), pos, 28, color, 0.0026))
		col += 1
		if col >= 7:
			col = 0
			row += 1


func _cal_label(text: String, pos: Vector3, font_size: int, color: Color, pixel_size: float) -> Label3D:
	var lab := Label3D.new()
	lab.text = text
	lab.position = pos
	lab.font_size = font_size
	lab.pixel_size = pixel_size
	lab.modulate = color
	lab.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lab.billboard = BaseMaterial3D.BILLBOARD_DISABLED
	lab.shaded = false
	lab.double_sided = false
	return lab


func _days_in_month(year: int, month: int) -> int:
	if month == 2 and _is_leap_year(year):
		return 29
	if month < 1 or month >= _DAYS_IN_MONTH.size():
		return 31
	return _DAYS_IN_MONTH[month]


func _is_leap_year(year: int) -> bool:
	return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


func _weekday_sunday0(year: int, month: int, day: int) -> int:
	# Sakamoto: 0 = Sunday.
	var t := [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]
	var y := year
	if month < 3:
		y -= 1
	return (y + int(y / 4) - int(y / 100) + int(y / 400) + int(t[month - 1]) + day) % 7
