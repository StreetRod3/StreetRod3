extends Node

## Saves go in numbered slots, one file each. The single save from before slots
## becomes slot 1 the first time the slots are looked at.
const SAVE_DIR := "user://saves"
const SAVE_SLOTS := 8
const LEGACY_SAVE_PATH := "user://savegame.json"
const SETTINGS_PATH := "user://settings.cfg"

const SCENE_MAIN_MENU := "res://scenes/main_menu.tscn"
const SCENE_RACE := "res://scenes/race.tscn"
const SCENE_NEWSPAPER := "res://scenes/newspaper.tscn"
const SCENE_DRIVER_LICENSE := "res://scenes/driver_license.tscn"
const SCENE_SETTINGS := "res://scenes/settings.tscn"
const SCENE_TRANSMISSION := "res://scenes/transmission.tscn"
const SCENE_UNDER_CAR := "res://scenes/under_car.tscn"
const SCENE_HOOD := "res://scenes/hood.tscn"
const SCENE_TUNE := "res://scenes/tune.tscn"
const SCENE_TRACK_MAKER := "res://scenes/track_maker.tscn"

const POI_GARAGE := "garage"
const POI_DRIVE_IN := "drive-in"
const POI_GAS_STATION := "gas-station"
const POI_ROYAL_RODS := "royal-rods"
const POI_HOUSE_OF_PLEASURE := "house-of-pleasure"
const POI_HIGHWAY := "highway"

## St. Louis restaurant menu, lightest plate first. Prices are whole dollars.
const HOUSE_MENU: Array[Dictionary] = [
	{
		"id": "coffee",
		"name": "Coffee",
		"price": 1,
		"here": "You drink the coffee at the counter. It is hot and a little bitter.",
		"go": "Takeaway: the coffee goes in a paper cup with a lid.",
	},
	{
		"id": "pie",
		"name": "Slice of pie",
		"price": 2,
		"here": "You eat a slice of pie in a booth. The crust flakes on the plate.",
		"go": "Takeaway: the pie goes in a paper bag, still warm.",
	},
	{
		"id": "chili-dog",
		"name": "Chili dog",
		"price": 3,
		"here": "You eat a chili dog at the counter. Chili drips onto the paper.",
		"go": "Takeaway: the chili dog is wrapped in foil to go.",
	},
	{
		"id": "burger",
		"name": "Cheeseburger",
		"price": 4,
		"here": "You eat a cheeseburger here. It is heavy and salty, just right.",
		"go": "Takeaway: the cheeseburger is boxed to go.",
	},
	{
		"id": "chicken",
		"name": "Fried chicken dinner",
		"price": 6,
		"here": "You finish the fried chicken dinner. It sits heavy, the biggest plate on the menu.",
		"go": "Takeaway: the fried chicken dinner goes in a bag to go.",
	},
]

## Concentration from a House of Pleasure plate, per dollar of its price.
const CONCENTRATION_PER_DOLLAR := 0.5
## Handling uses concentration as extra tire grip, in this range.
const CONCENTRATION_GRIP_MIN := -3.0
const CONCENTRATION_GRIP_MAX := 3.0
## Meal prices still sitting in the stomach. Past this, the next plate is too much.
const OVEREAT_FULLNESS := 8.0
## How far overeating knocks concentration down.
const OVEREAT_DROP := 6.0
## Play-time decay toward zero, per second.
const CONCENTRATION_DECAY_PER_S := 0.02
const FULLNESS_DECAY_PER_S := 0.04
const HOUSE_OVEREAT_LINE := "You ate too much. Your head swims."


## The place scenes follow `location`. Royal Rods is only in California.
## House of Pleasure is only in St. Louis.
func scene_garage() -> String:
	return Locations.scene(location, "garage")


func scene_gas_station() -> String:
	return Locations.scene(location, "gas_station")


func scene_drive_in() -> String:
	return Locations.scene(location, "drive-in")


func scene_cruise() -> String:
	return Locations.scene(location, "cruise")


func scene_royal_rods() -> String:
	return Locations.scene(Locations.CALIFORNIA, "royal_rods")


func scene_house_of_pleasure() -> String:
	return Locations.scene(Locations.ST_LOUIS, "house_of_pleasure")


func house_menu_item(item_id: String) -> Dictionary:
	for item: Dictionary in HOUSE_MENU:
		if str(item["id"]) == item_id:
			return item
	return {}


## Pays for a plate and returns the flavor line, or a short error.
func buy_house_food(item_id: String, takeaway: bool) -> String:
	var item := house_menu_item(item_id)
	if item.is_empty():
		return "That is not on the menu."
	var price := int(item.get("price", 0))
	if price < 0:
		return "That plate has an invalid price."
	if money < price:
		return "Not enough cash."
	money -= price
	if takeaway:
		equipment.append(item_id)
		return str(item.get("go", "Takeaway."))
	digest_house_food(item_id)
	if house_meal_overate:
		return HOUSE_OVEREAT_LINE
	return str(item.get("here", "You eat."))


## Eats one takeaway plate from equipment. Returns its id, or empty if that entry is gone.
func eat_house_food(index: int) -> String:
	if index < 0 or index >= equipment.size():
		return ""
	var item_id := equipment[index]
	equipment.remove_at(index)
	digest_house_food(item_id)
	return item_id


## A meal raises concentration in proportion to its price. Eating past a full
## stomach drops concentration hard into the negative. Fullness and concentration
## both walk back to zero while the game is running.
func digest_house_food(item_id: String) -> void:
	house_meal_overate = false
	var item := house_menu_item(item_id)
	if item.is_empty():
		return
	var price := maxf(float(item.get("price", 0)), 0.0)
	meal_fullness += price
	if meal_fullness > OVEREAT_FULLNESS:
		house_meal_overate = true
		concentration = minf(concentration - OVEREAT_DROP, -CONCENTRATION_GRIP_MAX)
		return
	concentration += price * CONCENTRATION_PER_DOLLAR


## Walks concentration and fullness toward zero. `delta` is play time in seconds.
func decay_meals(delta: float) -> void:
	if delta <= 0.0:
		return
	concentration = move_toward(concentration, 0.0, CONCENTRATION_DECAY_PER_S * delta)
	meal_fullness = move_toward(meal_fullness, 0.0, FULLNESS_DECAY_PER_S * delta)


## Concentration as a grip rating, clamped to the same span as three steps of tire grip.
func concentration_grip() -> float:
	return clampf(concentration, CONCENTRATION_GRIP_MIN, CONCENTRATION_GRIP_MAX)


## Tire grip plus the driver's concentration, for the player's car on the road.
func drive_grip() -> float:
	return tire_grip() + concentration_grip()


## What the server says when she hands a takeaway plate over.
func house_takeaway_line(item_id: String) -> String:
	var item := house_menu_item(item_id)
	var plate := str(item.get("name", "order"))
	if not plate.is_empty():
		plate = plate.substr(0, 1).to_lower() + plate.substr(1)
	var who := driver_name.strip_edges()
	if who.is_empty():
		return "Here's your %s" % plate
	return "Here's your %s, %s" % [plate, who]


const MUSIC_GARAGE := "res://assets/music/garage.mp3"
const MUSIC_RACE := "res://assets/music/race.mp3"
## Not a file. The player makes this static while the dial sits between stations.
const RADIO_STATIC := "radio-static"
const DEFAULT_CAR_ID := "sr1-corvette-1956"
const MAX_OWNED_CARS := 16
const DEFAULT_TANK_L := 60.0
const FUEL_L_PER_KM := 5.0
const FUEL_PRICE_PER_L := 2
const ENGINE_TUNE_MIN := 0
const ENGINE_TUNE_MAX := 10
const ENGINE_TUNE_DEFAULT := 4
## After a race the timing holds, or walks one step either way.
const ENGINE_TUNE_DRIFT_DOWN := 0.2
const ENGINE_TUNE_DRIFT_UP := 0.2
const PLAYER_CAR_FILE := "res://assets/cars/sr1-corvette-1956.car"
const OPPONENTS_PATH := "res://assets/opponents/opponents.json"
const DEFAULT_OPPONENT_HEAD := "res://assets/opponents/head.glb"
const PARTS_REGISTER := "res://assets/parts/parts.register"
const CARS_REGISTER := "res://assets/cars/cars.register"
const BOOKS_REGISTRY := "res://assets/books/books.registry"
const RADIO_REGISTRY := "res://assets/music/radio.registry"
## On the garage shelf from the start, in this order. Not won from a rival and not given by the console.
const BOOK_CREDITS := "credits"
const BOOK_REMEMBRANCE := "remembrance-book"
const BOOK_SHORTCUTS := "shortcuts"
const SHELF_FIXTURES: Array[String] = [BOOK_CREDITS, BOOK_REMEMBRANCE, BOOK_SHORTCUTS]
const _CarFile := preload("res://scripts/car_file.gd")
const _Controller := preload("res://scripts/controller.gd")
const _Gamepad := preload("res://scripts/gamepad.gd")
const _PartsRegister := preload("res://scripts/parts_register.gd")
const _CarsRegister := preload("res://scripts/cars_register.gd")
const _BooksRegister := preload("res://scripts/books_register.gd")
const _LicensePlate := preload("res://scripts/license_plate.gd")
const _RadioRegister := preload("res://scripts/radio_register.gd")
const _MidiSong := preload("res://scripts/midi_song.gd")
const _RetroMode := preload("res://scripts/retro_mode.gd")

const MILES_PER_KM := 0.621371
const POUNDS_PER_KG := 2.20462
const GALLONS_PER_L := 0.264172
const INCHES_PER_CM := 0.393701
const FEET_PER_M := 3.28084
const RACE_DRAG := "drag"
const RACE_ROAD := "road"
## Street Rod 2's cruise drag race: 180 of its road lines, at about 5 m a line.
const RACE_STREET_DRAG := "street_drag"
const STREET_DRAG_TRACK := "res://assets/tracks/street_drag.trk"
const STREET_DRAG_LENGTH_M := 900.0
## Street Rod 2's other two cruise races, at the same 5 m a line. Mulholland drive is lines 370 to
## 960 of one of ten courses, picked when a game starts. The Aqueduct is lines 8 to 342 of its table.
const RACE_MULHOLLAND := "mulholland"
const MULHOLLAND_TRACK := "res://assets/tracks/mulholland_%d.trk"
const MULHOLLAND_COURSES := 10
const MULHOLLAND_LENGTH_M := 2950.0
const RACE_AQUEDUCT := "aqueduct"
const AQUEDUCT_TRACK := "res://assets/tracks/aqueduct.trk"
const AQUEDUCT_LENGTH_M := 1670.0
## A test course of ramps and crests, for trying out jumps.
const RACE_STUNT := "stunt"
const STUNT_TRACK := "res://assets/tracks/stunt.trk"
const STUNT_LENGTH_M := 1506.0
## A drive on a course from the track maker: no rival, nothing riding on it, and nothing it
## does to the car is kept. See `begin_test_drive()`.
const RACE_TEST := "test_drive"
## Where the track maker writes the course it sends on a test drive.
const TEST_DRIVE_TRACK := "user://track_maker_test.trk"
const QUARTER_MILE_M := 402.336
const ROAD_RACE_LENGTH_M := QUARTER_MILE_M * 6.0
const DRAG_STAKE_LOW := 10
const DRAG_STAKE_HIGH := 50
const ROAD_STAKE_LOW := 25
const ROAD_STAKE_HIGH := 100
## Engine id for a car whose engine was blown and pulled out.
const NO_ENGINE_ID := "none"
## Races the player runs before a rival has a new engine in a car that came with none.
const RIVAL_ENGINE_WAIT_RACES := 3
## What stripping a bumper costs, and what putting it back costs, as in Street Rod 2.
const BUMPER_JOB_PRICE := 15
## The chance a rival's car comes with both bumpers stripped, if it has any. Street Rod 2
## strips the two together too.
const RIVAL_STRIPPED_CHANCE := 1.0 / 6.0
## What taking a hardtop off costs, and what putting it back on costs.
const HARDTOP_JOB_PRICE := 15
## The chance a rival drives with the hardtop off, in a car that has one.
const RIVAL_HARDTOP_OFF_CHANCE := 1.0 / 3.0
## Gearbox id for a car whose transmission was taken out. The gearbox goes to spare parts.
const NO_GEARBOX_ID := "none"
## A car with its wheels off. It stays in the bay until it gets some.
const NO_WHEEL_ID := "none"
## Why a car can't be bought or switched in while the one in the bay has no wheels: it
## can't roll out to make room. Two lines, for the speech bubbles that show it.
const NO_WHEELS_IN_BAY := "Hey dummy! You can't clear out the garage\nuntil this one gets wheels!"
## Bellhousing bolts holding the gearbox to the engine.
const GEARBOX_BOLT_COUNT := 2
## Turns that seat a bellhousing bolt. Zero is out of its hole.
const GEARBOX_BOLT_TIGHT := 3
## A bolt started in its hole runs down this far by hand, a turn short of tight; a tight
## bolt loosens back to one turn. Each way is two clicks (`next_bolt_turns()`).
const BOLT_THREADED := 2
## Parts changed from the creeper. A car has one of each; parts name theirs in `slot`.
const SLOT_MANIFOLD := "manifold"
const SLOT_EXHAUST := "exhaust"
const SLOT_MUFFLER := "muffler"
## The second muffler, on the left pipe of a dual exhaust. It takes the same parts as
## `SLOT_MUFFLER`, which is the one muffler of a single exhaust.
const SLOT_MUFFLER_LEFT := "muffler_left"
const SLOT_DIFFERENTIAL := "differential"
## The tires on the car's wheels. They are changed at the tire machine with the wheels off
## the car. Wheels can be bare, but a car does not leave the garage on bare wheels.
const SLOT_TIRES := "tires"
## What the body rides on. A car always has both, so they swap but never just come off.
const SLOT_SPRINGS := "springs"
const SLOT_SHOCKS := "shocks"
## The pipes and mufflers behind the manifolds. An engine whose exhaust is one piece has none
## (`exhaust_in_one()`).
const EXHAUST_SLOTS: Array[String] = [SLOT_EXHAUST, SLOT_MUFFLER, SLOT_MUFFLER_LEFT]
const UNDER_CAR_SLOTS: Array[String] = [SLOT_MANIFOLD, SLOT_EXHAUST, SLOT_MUFFLER, SLOT_MUFFLER_LEFT, SLOT_DIFFERENTIAL, SLOT_SPRINGS, SLOT_SHOCKS]
## Parts changed under the hood, from the bottom up: the camshaft in the block, the
## cylinder heads over it, the intake on the heads, the carburetors and the distributor in the intake, the air
## cleaner over the carburetors. The heads are one part however many the engine has.
## A few engines have two more (`FAMILY_ONLY_SLOTS`): the cylinders with their pistons,
## where they come off the block, and the valve covers, where what is under them is modeled.
const SLOT_CAM := "cam"
const SLOT_BARRELS := "barrels"
const SLOT_HEADS := "heads"
const SLOT_COVERS := "covers"
const SLOT_INTAKE := "intake"
const SLOT_CARB := "carb"
## The second and third carburetors of a dual-quad or tri-power intake, and the fourth of
## an intake with a two-barrel for each pair of a V8's cylinders. They take the same parts
## as `SLOT_CARB`.
const SLOT_CARB_2 := "carb_2"
const SLOT_CARB_3 := "carb_3"
const SLOT_CARB_4 := "carb_4"
const SLOT_DISTRIBUTOR := "distributor"
const SLOT_AIR_CLEANER := "air_cleaner"
const CARB_SLOTS: Array[String] = [SLOT_CARB, SLOT_CARB_2, SLOT_CARB_3, SLOT_CARB_4]
## Hood parts that are changed from under a car with a flat engine, where they can be
## reached (`slot_from_below()`). They come off under the hood too, on the way to what is
## under them.
const HOOD_SLOTS_FROM_BELOW: Array[String] = [SLOT_COVERS]
const HOOD_SLOTS: Array[String] = [SLOT_CAM, SLOT_BARRELS, SLOT_HEADS, SLOT_COVERS, SLOT_INTAKE, SLOT_CARB, SLOT_CARB_2, SLOT_CARB_3, SLOT_CARB_4, SLOT_DISTRIBUTOR, SLOT_AIR_CLEANER]
## Slots whose parts bolt to the engine and fit only its family (`PartsRegister`).
const FAMILY_SLOTS: Array[String] = [SLOT_CAM, SLOT_BARRELS, SLOT_HEADS, SLOT_COVERS, SLOT_INTAKE, SLOT_DISTRIBUTOR, SLOT_MANIFOLD]
## Slots only the families with parts for them have (`family_has_slot()`).
const FAMILY_ONLY_SLOTS: Array[String] = [SLOT_BARRELS, SLOT_COVERS]
## Slots whose parts fit only the car's make.
const MAKE_SLOTS: Array[String] = [SLOT_DIFFERENTIAL]
const ALL_SLOTS: Array[String] = [
	SLOT_MANIFOLD, SLOT_EXHAUST, SLOT_MUFFLER, SLOT_MUFFLER_LEFT, SLOT_DIFFERENTIAL, SLOT_SPRINGS, SLOT_SHOCKS, SLOT_TIRES,
	SLOT_CAM, SLOT_BARRELS, SLOT_HEADS, SLOT_COVERS, SLOT_INTAKE, SLOT_CARB, SLOT_CARB_2, SLOT_CARB_3, SLOT_CARB_4, SLOT_DISTRIBUTOR, SLOT_AIR_CLEANER,
]
## Slot id for an empty slot. The exhaust, the mufflers, and everything under the hood
## can come off for good.
const NO_PART_ID := "none"
## 3: the VW's cylinders and valve covers are parts of their own. 4: the small-block
## Chevy's valve covers are. 5: the big-block Chevy's are. 6: the small-block Ford's are.
## 7: the Hemi's are. 8: the wedges' are. 9: the slant six's is.
## 10: the Stovebolt's is.
const SAVE_VERSION := 10
## The save version from which each engine family has its `FAMILY_ONLY_SLOTS`. Engines in
## older saves had those parts on them, unlisted.
const FAMILY_ONLY_SINCE := {"vw-flat4": 3, "chevy-sbc": 4, "chevy-bbc": 5, "ford-windsor": 6, "chrysler-hemi": 7, "chrysler-wedge": 8, "chrysler-slant6": 9, "chevy-stovebolt": 10}
## Heads that came with covers of their own before their family had them as a part, and the
## covers an older save gets for them.
const COVERS_FROM_HEADS := {"heads-windsor-finned": "covers-sbf-polished", "heads-hemi-finned": "covers-hemi-polished", "heads-wedge-finned": "covers-wedge-polished", "heads-slant6-finned": "covers-slant6-polished", "heads-stovebolt-finned": "covers-stovebolt-polished"}
const REMOVABLE_SLOTS: Array[String] = [
	SLOT_EXHAUST, SLOT_MUFFLER, SLOT_MUFFLER_LEFT, SLOT_TIRES,
	SLOT_CAM, SLOT_BARRELS, SLOT_HEADS, SLOT_COVERS, SLOT_INTAKE, SLOT_CARB, SLOT_CARB_2, SLOT_CARB_3, SLOT_CARB_4, SLOT_DISTRIBUTOR, SLOT_AIR_CLEANER,
]
## What every car rolls out of the factory with.
const STOCK_SLOT_PARTS := {
	SLOT_MANIFOLD: "manifold-iron",
	SLOT_EXHAUST: "exhaust-single",
	SLOT_MUFFLER: "muffler-stock",
	SLOT_MUFFLER_LEFT: NO_PART_ID,
	SLOT_DIFFERENTIAL: "diff-308",
	SLOT_SPRINGS: "springs-stock",
	SLOT_SHOCKS: "shocks-stock",
	SLOT_TIRES: "tires-bias",
	SLOT_CAM: "cam-stock",
	SLOT_BARRELS: NO_PART_ID,
	SLOT_HEADS: "heads-iron",
	SLOT_COVERS: NO_PART_ID,
	SLOT_INTAKE: "intake-iron4",
	SLOT_CARB: "carb-4bbl-stock",
	SLOT_CARB_2: NO_PART_ID,
	SLOT_CARB_3: NO_PART_ID,
	SLOT_CARB_4: NO_PART_ID,
	SLOT_DISTRIBUTOR: "dist-points",
	SLOT_AIR_CLEANER: "air-cleaner-stock",
}
## Key in `engine_bolts` for the engine's own mounts. The other keys are hood slots.
const HOOD_ENGINE := "engine"
## Bolts holding each part under the hood. They turn like the bellhousing bolts, out
## (0) to `GEARBOX_BOLT_TIGHT`. The heads have `HEAD_BOLTS` each, the air cleaner one per
## carburetor (`hood_bolt_count()`). The camshaft, the cylinders and a flat engine's valve
## covers have none: with nothing in the way they lift off when clicked. Other valve covers
## have `COVER_BOLTS` each.
const HOOD_BOLT_COUNTS := {
	HOOD_ENGINE: 2,
	SLOT_CAM: 0,
	SLOT_BARRELS: 0,
	SLOT_HEADS: 4,
	SLOT_COVERS: 0,
	SLOT_INTAKE: 2,
	SLOT_CARB: 2,
	SLOT_CARB_2: 2,
	SLOT_CARB_3: 2,
	SLOT_CARB_4: 2,
	SLOT_DISTRIBUTOR: 1,
	SLOT_AIR_CLEANER: 1,
}
const HEAD_BOLTS := 2
const COVER_BOLTS := 2
## Condition of a part, 0 to 1. Parts from the paper are 0 to 50 percent worn; parts that
## come with a car start somewhere in the used range; everything on the car wears a little
## each race.
const CONDITION_USED_MIN := 0.5
const CONDITION_USED_MAX := 0.9
const CONDITION_WEAR_MIN := 0.01
const CONDITION_WEAR_MAX := 0.03
## The most of a part's condition crashes can take in one race, just short of a total.
const CRASH_WEAR_MAX := 0.5
## What a part worn right down still does. Tired springs sag, and worn shocks barely damp.
const SPRING_WORN_RATE := 0.75
const SHOCK_WORN_RATE := 0.45
const CONDITION_FLOOR := 0.05
## Tires worn down to this blow out in the next race, somewhere between these shares of
## the way along it.
const TIRE_BLOWOUT_CONDITION := 0.15
const TIRE_BLOWOUT_MIN := 0.2
const TIRE_BLOWOUT_MAX := 0.8
## A buyer offers between these fractions of the paper's price. Condition skews where in
## the range: a new part draws high offers more often, a worn one low.
const SELL_OFFER_MIN := 0.5
const SELL_OFFER_MAX := 0.9
## Spark advance for each tune step: step 0 fires at top dead center.
const TIMING_DEG_PER_STEP := 2
## Airflow an engine wants, in cfm per cubic inch. Carburetors well short of it starve
## the engine; far over it they bog.
const CFM_PER_CID := 1.5
const CARB_STARVED := 0.85
const CARB_BOGGED := 1.8
## How much a kilogram of wheel counts against a kilogram of car. A wheel's mass has to be
## spun up as well as carried along.
const WHEEL_ROTATING_FACTOR := 2.0
## Engine sound boost with the exhaust off and the headers open, in dB.
const OPEN_EXHAUST_DB := 6.0
## Outcomes of `apply_pink_slips`.
const PINK_NONE := 0
const PINK_WON := 1
const PINK_KEPT := 2
const PINK_LOST := 3

## Display name of the player's car.
## Where the slots are kept, and the old single save to bring in. Test scripts point these
## somewhere else so they never touch the player's saves.
var save_dir: String = SAVE_DIR
var legacy_save_path: String = LEGACY_SAVE_PATH
## The slot this game was last saved to or loaded from, or 0 for a new game.
var save_slot: int = 0
## Driving camera mode (`0` far, `1` close, `2` cockpit, `3` bumper). Preserved across drives and saves.
var driving_camera: int = 0
## Minimap size step (`0` normal, `1` x2, `2` x3). Preserved across drives and saves.
var minimap_scale_step: int = 0
var car_name: String = "Corvette 1956"
## Current paint color for the active car.
var car_color: Color = Color(0.78, 0.14, 0.14, 1.0)
## The cove's own paint, on a car with a cove (car file model.cove), or the accent's, on a
## car with an accent (model.accent). Until it is painted on its own it is NO_COVE_PAINT,
## and a cove takes the body color, an accent the car file's accent color.
const NO_COVE_PAINT := Color(0, 0, 0, 0)
var car_cove_color: Color = NO_COVE_PAINT
## The cove's or accent's finish chosen in the garage (CarFile.ACCENT_FINISHES); empty until
## one is chosen, and then the car file's.
var car_accent_finish: String = ""
## The body paint's finish chosen in the garage (CarFile.PAINT_FINISHES): "gloss", the car
## file's own shine, until another is chosen.
var car_paint_finish: String = "gloss"
## Whether the active car's roof is chopped (car file model.roof): only how it looks.
var car_roof_chopped: bool = false
## What the garage charges to chop a roof, as Street Rod 2 did.
const ROOF_CHOP_PRICE := 70
## The active car's stripped bumpers, by end ("front", "rear"; car file `bumpers`).
var bumpers_off: Array[String] = []
## Whether the active car's hardtop is off (car file `hardtop`), and its windows down.
var hardtop_off: bool = false
## The active car's plate number (scripts/license_plate.gd): a sequential one, the same
## for a car each time, until a vanity plate is ordered for it in the garage.
var car_plate: String = ""
## Town where the active car was bought (`Locations`); picks California vs Missouri plates.
var car_bought_at: String = Locations.CALIFORNIA
## What a vanity plate costs in the garage.
const VANITY_PLATE_PRICE := 25
## Fuel in the active car's tank, in liters.
var fuel: float = DEFAULT_TANK_L
## Top speed and horsepower after parts and engine tune.
var vmax_kmh: float = 220.0
var engine_power_hp: float = 280.0
## Ignition timing for the active car. Power and top speed peak at `engine_sweet_tune()`.
var engine_tune: int = ENGINE_TUNE_DEFAULT

## Which town the player is in. Saved. An old save with none of this is California.
var location: String = Locations.CALIFORNIA
## Set for the drive out of town. The cruise plays on `location`, then this becomes the town.
## Not saved.
var travel_to: String = ""
## Last scene to restore (garage, drive-in, race).
var current_scene_path: String = ""
## Index into `opponents` for the next race.
var selected_opponent_id: int = 0
## `RACE_DRAG` (straight quarter mile), `RACE_ROAD` (turning course), or Street Rod 2's three:
## `RACE_STREET_DRAG`, `RACE_MULHOLLAND` and `RACE_AQUEDUCT`; or `RACE_STUNT`, the jumps.
var selected_race_type: String = RACE_DRAG
## The course a test drive runs on, set by `begin_test_drive()`.
var test_track_path: String = ""
## The track maker's work while it is away on a test drive, so it comes back as it was.
var track_maker_session: Dictionary = {}
## The race type to go back to after a test drive.
var _race_type_before_test: String = RACE_DRAG
## Which of Mulholland's courses this game has. Street Rod 2 keeps one for a whole game too.
var mulholland_course: int = 0
## Cash side bet for the next race. Zero is a race for nothing.
var race_stake: int = 0
## Road race where the winner takes the loser's car.
var race_pink_slips: bool = false
## The next garage visit says the roster is empty. Not saved: only the trip straight back.
var cars_just_gone: bool = false
## The next garage visit rolls the car in from outside. Set by the drive-in, the gas
## station, and a car just bought from the paper. Not saved.
var drive_into_garage: bool = false
## Street cruise playing before `cruise_scene`. Not saved.
var cruise_from_poi: String = ""
var cruise_to_poi: String = ""
var cruise_scene: String = ""
## Free drive on the city, starting in front of this place. Not saved.
var roam_from_poi: String = ""
## Motion handover when traveling between cities in free roam. Not saved.
var roam_travel_speed: float = 0.0
var roam_travel_lane_offset: float = 0.0
var roam_travel_rel_yaw: float = 0.0
var roam_travel_gear: int = 0
## A rival's engine on the hood screen. Empty when the bay is the player's car.
## Not saved. Keys: engine_id, hp, parts (hood slot to part id), car_name, color.
var hood_peek: Dictionary = {}
## Rival left waiting at the drive-in while the player looks under the hood. -1 if none.
## Not saved.
var drive_in_rival_index: int = -1
## The player already closed one look under this rival's hood. Not saved.
var drive_in_hood_seen: bool = false
## Caught without the money for the fine. The next scene is the drive-in from a cell. Not saved.
var jailed: bool = false
## The direct-speed driving model from before the tire simulation.
var arcade_drive: bool = true
## The game works the clutch for each shift. Off, a manual gearbox only goes into gear with the
## clutch pedal down, and the car can stall (player_race_car.gd's `_manual_clutch()`).
var auto_clutch: bool = true
## Show speeds, fuel, weights, and distances in US units. They are always kept in metric.
var imperial_units: bool = false
## Go straight to the place picked instead of watching the car drive there through town.
var skip_cruise: bool = false
## Navigation settings for free roam:
## Drawing path/route on the minimap to selected destination.
var nav_draw_route: bool = true
## Automatic turn indicators signaling upcoming turns along destination route.
var nav_auto_indicators: bool = true
## 3D arrow pointing toward destination.
var nav_destination_arrow: bool = true
## On-duty police cars drawn on the free-roam minimap.
var minimap_police: bool = true
## Whether it is night, read when the city loads: night has the starry sky and the street lamps
## lit, day the day sky with them off. Nothing keeps time yet, so it is always day.
var night: bool = false
## What each control on a wheel or shifter is bound to, by action in controller.gd. Persisted in settings.
var controller_bindings: Dictionary = {}
## How much of the steering's lock a turn of a real wheel gives. Most wheels turn far past the
## car's own lock, and a 900 degree wheel reaches full lock a third of the way round at 3.
var steer_sensitivity: float = 3.0
var mouse_steering_enabled: bool = false
var mouse_pedals_enabled: bool = false
var mouse_steering_sensitivity: float = 1.0
var mouse_pedals_sensitivity: float = 1.0
## The driving controls as changed on the controls page, by action. One not here has its default.
var control_keys: Dictionary = {}
var control_pad: Dictionary = {}
## The driving HUD: what it shows, by item in driving_hud.gd, and its size from 0.6 to 1. An item
## not in `hud_items` is shown.
var hud_items: Dictionary = {}
var hud_size: float = 1.0
## When on, the 3D view is drawn in colored characters. Menus and the driving HUD are not.
var retro_mode: bool = false
## Finer characters. Off is the original, larger ones.
var retro_high: bool = true
## How hard a gamepad rumbles, from 0 for off to 1. Persisted in settings.
var rumble_strength: float = 1.0
var _gamepad: _Gamepad

## Whether background music is on. Persisted in settings. The garage radio's switch sets it.
var music_enabled: bool = true
## Music loudness from 0 to 1. The settings slider and the radio's volume knob share it.
var music_volume: float = 1.0
var _music_dimmed: bool = false
var _music_dim_db: float = -16.0
## Where the garage radio is tuned, in Hz. Starts on the first memory station.
var radio_frequency: float = 620.0
## Memory button that matches the dial, 1-5. 0 means the dial is not on a preset.
var radio_preset: int = 1
var RADIO_STATIONS: Array[Dictionary] = []
## Five memory-button frequencies, in button order.
var RADIO_MEMORY: Array[float] = []
## Play time since this broadcast started. It moves only while the game is running.
var _radio_time: float = 0.0
var _radio_seed: int = 0
## Station id to its schedule. The schedule keeps going while you listen to something else.
var _broadcasts: Dictionary = {}
var _song_lengths: Dictionary = {}
var _music_station: String = ""
var _music_entry_start: float = -1.0

## The name signed on the license at the start of a new game. Print it with to_upper()
## for the typed line, because McGee can be made from this and not from MCGEE.
var driver_name: String = ""
## Where Back on the Driver's Name screen returns. Not saved: a new visit sets it.
var driver_license_back: String = SCENE_MAIN_MENU
## What the license says about the driver, as printed on it and clicked through there.
const DRIVER_TRAITS_DEFAULT := {"sex": "M", "hair": "BRN", "eyes": "BRN", "height": "5-08", "weight": "165", "skin": "LGT", "glasses": false}
var driver_traits: Dictionary = DRIVER_TRAITS_DEFAULT.duplicate()
## Cash on hand for classifieds (parts and used cars).
var money: int = 2500
## Plates taken away from House of Pleasure. The St. Louis garage desk lists them.
var equipment: Array[String] = []
## Driver concentration. Zero is the default. Meals raise it; overeating drops it
## below zero. Saved, and kept when the player changes town.
var concentration: float = 0.0
## How much of recent meals is still sitting. Saved with concentration so a reload
## cannot eat past a full stomach for free.
var meal_fullness: float = 0.0
## True when the last plate eaten was too much.
var house_meal_overate: bool = false
## How many uncles have died and left their money to the player, through the garage
## console's `inherit`. Kept in the save.
var uncles_dead: int = 0
## Instance id of the car currently in the garage. Empty when the bay is empty.
var current_car_id: String = DEFAULT_CAR_ID
## Instance ids. The same model can appear more than once.
var owned_car_ids: Array[String] = [DEFAULT_CAR_ID]
var _next_car_serial: int = 1
var owned_part_ids: Array[String] = []
var equipped_part_ids: Array[String] = []
var owned_gearbox_ids: Array[String] = ["gb_auto3"]
var equipped_gearbox_id: String = "gb_auto3"
## Turns on each bellhousing bolt of the active car, 0 (out) to `GEARBOX_BOLT_TIGHT`.
var gearbox_bolts: Array[int] = [GEARBOX_BOLT_TIGHT, GEARBOX_BOLT_TIGHT]
## Manifolds, muffler, and rear end of the active car, by slot. Not in `equipped_part_ids`.
var slot_part_ids: Dictionary = STOCK_SLOT_PARTS.duplicate()
## Turns on each bolt under the hood of the active car, by `HOOD_BOLT_COUNTS` key. A
## fitted part missing here is bolted tight.
var engine_bolts: Dictionary = {}
## The spark plug wires run from the distributor cap to the plugs.
var plug_wires: bool = true
## The belt and what it drives off the front of the engine (fan, generator or alternator,
## pump pulleys): pulled off and put back like the wires, and the engine won't run
## without them. They come and go with the engine.
var front_drive: bool = true
var owned_engine_ids: Array[String] = ["v8-283"]
var equipped_engine_id: String = "v8-283"
var owned_wheel_ids: Array[String] = ["wheel-c1"]
var equipped_wheel_id: String = "wheel-c1"
## Paint, fuel, and mounted parts for each owned car. The fields above mirror the active car.
var car_records: Dictionary = {}
## Conditions of spares that are on no car, by `"kind:id"` (kinds as the garage's parts
## list names them: engine, transmission, wheels, part). Each car record keeps its own
## fitted parts' conditions under "conditions".
var spare_conditions: Dictionary = {}
## Tires stay on their wheels until the tire machine takes them off. For each wheel id, the
## tires on its spare sets as {"id", "c"}, one entry for each set that has any. Those tires
## are owned but are not spare parts.
var spare_wheel_tires: Dictionary = {}
## Heads can come off with their valve covers still on. For each heads id, the covers that
## did as {"id", "bolts"}: they go back on with those heads. They are spare parts until then,
## and can be used or sold as any.
var covers_on_heads: Dictionary = {}
## The last offer made for each spare, so the next one differs.
var _last_offers: Dictionary = {}
## Shop manuals and hot-rodding books stored on the garage bookshelf.
var BOOKS: Array[Dictionary] = []
var owned_book_ids: Array[String] = []
## Parsed `PLAYER_CAR_FILE`. Empty sections mean the file failed to load.
var car_spec: Dictionary = {}
## Paint for each listing during the current newspaper visit.
var newspaper_colors: Dictionary = {}
## The second paint of each car in the paper, by car id, for those that have rolled one.
var newspaper_accents: Dictionary = {}
## The car behind each ad during the current newspaper visit, by car id, as {"record",
## "price", "hot_rod"}: built from the car file's `options`. `record` is the car as it goes
## in the garage, less its paint. The price is worked out once here, as the page is rebuilt
## after every purchase.
var newspaper_builds: Dictionary = {}
## Wear of each copy the paper is selling, by "kind:id". One copy is 0 to 50 percent
## worn. Half the time there are two: the first 0 to 15, the second 15 to 50.
var newspaper_wear: Dictionary = {}
## Chance a part is listed twice when the paper is made up.
const NEWSPAPER_PAIR_CHANCE := 0.5
## How many of `HOT_ROD_AREAS` a hot rod in the paper has had speed parts put on.
const HOT_ROD_AREAS_MIN := 3
const HOT_ROD_AREAS_MAX := 7
## What gets built up on a hot rod: a slot, or a few that go together.
const HOT_ROD_AREAS: Array[String] = [
	SLOT_CAM, SLOT_BARRELS, SLOT_HEADS, SLOT_INTAKE, SLOT_DISTRIBUTOR, SLOT_MANIFOLD, SLOT_EXHAUST,
	SLOT_DIFFERENTIAL, "suspension", SLOT_TIRES, "wheels",
]

## Rivals met so far. A car is assigned the first time they are called and kept for the game.
var opponents: Array[Dictionary] = []
## A rival's pronouns by their `gender` in `OPPONENTS_PATH`. Anyone with none listed is
## they/them: a name does not say.
const _PRONOUNS := {
	"man": {"subject": "he", "possessive": "his"},
	"woman": {"subject": "she", "possessive": "her"},
}
const _PRONOUNS_DEFAULT := {"subject": "they", "possessive": "their"}
## What each new rival drives, in the order they are met.
var _rival_ladder: Array[Dictionary] = []
var _opponent_names: Array[String] = []
## Skin and head model from `OPPONENTS_PATH`, keyed by rival name.
var _opponent_skins: Dictionary = {}
var _opponent_heads: Dictionary = {}
var _opponent_genders: Dictionary = {}

const DEFAULT_GEARBOX_ID := "gb_auto3"

## Filled from the registers at startup. The newspaper sells these lists.
var PARTS: Array[Dictionary] = []
var GEARBOXES: Array[Dictionary] = []
var ENGINES: Array[Dictionary] = []
## Engine families by id: {name, make}.
var FAMILIES: Dictionary = {}
## Makes that borrow another's transmissions and rear ends (`driveline_make()`).
var MAKES: Dictionary = {}
var WHEELS: Array[Dictionary] = []
var USED_CARS: Array[Dictionary] = []


var _music_player: AudioStreamPlayer
var _music_track: String = ""
var _static_state: int = 0x6b8b4567
var _static_low: float = 0.0
var _static_n: int = 0


func _ready() -> void:
	if current_scene_path.is_empty():
		current_scene_path = scene_garage()
	_music_player = AudioStreamPlayer.new()
	_music_player.name = "MusicPlayer"
	_music_player.finished.connect(_on_music_finished)
	add_child(_music_player)
	_Controller.free_menu_inputs()
	_gamepad = _Gamepad.new()
	add_child(_gamepad)
	load_settings()
	var retro := _RetroMode.new()
	retro.name = "RetroMode"
	add_child(retro)
	load_parts_register()
	load_cars_register()
	load_books_register()
	load_radio_register()
	_tune_radio_preset(1)
	_prime_start_track()
	load_player_car()
	if not car_records.has(current_car_id):
		set_fuel(_starting_fuel())
		_sync_record_from_active()
	refresh_car_stats()


func load_parts_register() -> void:
	var register: Dictionary = _PartsRegister.load_path(PARTS_REGISTER)
	var errors: Variant = register.get("errors", [])
	if typeof(errors) == TYPE_ARRAY:
		for err: String in errors:
			push_error(str(err))
	PARTS = _dict_list(register.get("parts", []))
	GEARBOXES = _dict_list(register.get("transmissions", []))
	ENGINES = _dict_list(register.get("engines", []))
	WHEELS = _dict_list(register.get("wheels", []))
	var families: Variant = register.get("families", {})
	FAMILIES = families if typeof(families) == TYPE_DICTIONARY else {}
	var makes: Variant = register.get("makes", {})
	MAKES = makes if typeof(makes) == TYPE_DICTIONARY else {}


# Makes and engine families. A car has a make; its engine must be that make unless the
# car has mounts for the engine's family (a bolt-on, `mounts`), and its rear end must be
# that make. The transmission is the engine's make. A make without either of its own borrows
# another's (`driveline_make()`). Heads, intake, camshaft,
# distributor, and exhaust manifolds fit only their engine family. The rules are checked
# when a part goes on, so a car from an older save keeps what it has.

## Who built the car `instance_or_model` ("GM", "Ford", "Chrysler", "Studebaker", "VW"), or "" if it does not say.
func car_make(instance_or_model: String) -> String:
	if instance_or_model == current_car_id and not car_spec.is_empty():
		return str(car_spec.get("make", ""))
	return str(_CarFile.load_path(car_file_path(instance_or_model)).get("make", ""))


## Whether the engine of the car `instance_or_model` is behind its back axle.
func car_rear_engine(instance_or_model: String) -> bool:
	if instance_or_model == current_car_id and not car_spec.is_empty():
		return bool(car_spec.get("rear_engine", false))
	return bool(_CarFile.load_path(car_file_path(instance_or_model)).get("rear_engine", false))


func family_name(family: String) -> String:
	var row: Variant = FAMILIES.get(family, {})
	return str((row as Dictionary).get("name", family)) if typeof(row) == TYPE_DICTIONARY else family


func family_make(family: String) -> String:
	var row: Variant = FAMILIES.get(family, {})
	return str((row as Dictionary).get("make", "")) if typeof(row) == TYPE_DICTIONARY else ""


## The make whose transmissions and rear ends go on a `make` engine or car: its own, or for a
## Studebaker, GM's.
func driveline_make(make: String) -> String:
	return _PartsRegister.driveline_make({"makes": MAKES}, make)


## The makes of transmission that bolt to a `make` engine: a Studebaker takes its own or GM's.
func gearbox_makes(make: String) -> Array[String]:
	return _PartsRegister.gearbox_makes({"makes": MAKES}, make)


static func engine_family(engine: Dictionary) -> String:
	return str(engine.get("family", ""))


## An engine's layout as a tune-up sticker has it: "V8", "SIX", or what its family's row says.
func engine_layout(engine: Dictionary) -> String:
	var row: Variant = FAMILIES.get(engine_family(engine), {})
	var layout := str((row as Dictionary).get("layout", "")) if typeof(row) == TYPE_DICTIONARY else ""
	if not layout.is_empty():
		return layout
	return "SIX" if heads_on(engine) == 1 else "V8"


## Whether `engine`'s fan shroud sits over its cylinders and heads, as on the VW: the front
## drive has to come off before the intake and the heads.
func shroud_over_heads(engine: Dictionary) -> bool:
	return engine_family(engine) == "vw-flat4"


## Whether engines of `family` have hood slot `slot`: all of them have most, and
## `FAMILY_ONLY_SLOTS` are for the families with parts made for them.
func family_has_slot(family: String, slot: String) -> bool:
	if not FAMILY_ONLY_SLOTS.has(slot):
		return true
	return not family.is_empty() and not _stock_part_where(slot, "family", family).is_empty()


## Whether the part at hood slot `slot` on an engine of `family` is changed from under the
## car: a flat engine's valve covers, out at its sides. The others' are on top.
func slot_from_below(slot: String, family: String) -> bool:
	return HOOD_SLOTS_FROM_BELOW.has(slot) and family == "vw-flat4"


## Whether the valve covers of `family` bolt down half on the intake manifold, so they come
## off before it and go back on after it.
func covers_on_intake(family: String) -> bool:
	return family == "ford-fe"


func engine_make(engine: Dictionary) -> String:
	var make := str(engine.get("make", ""))
	return make if not make.is_empty() else family_make(engine_family(engine))


## The engine families the bolt-ons `part_ids` have mounts for.
func mounted_families(part_ids: Array) -> Array[String]:
	var out: Array[String] = []
	for part_id: Variant in part_ids:
		var part := listing_by_id(PARTS, str(part_id))
		if bool(part.get("mounts", false)) and not out.has(engine_family(part)):
			out.append(engine_family(part))
	return out


## The mounts part for an engine family, or "".
func mounts_for(family: String) -> String:
	for part in PARTS:
		if bool(part.get("mounts", false)) and engine_family(part) == family:
			return str(part.get("id", ""))
	return ""


## Whether a car of `make` with mounts for `mounted` takes `engine`.
func engine_fits_car(engine: Dictionary, make: String, mounted: Array[String]) -> bool:
	var engine_mk := engine_make(engine)
	return make.is_empty() or engine_mk.is_empty() or engine_mk == make \
			or mounted.has(engine_family(engine))


## Why `engine` cannot go in the active car, or "".
func engine_fit_trouble(engine: Dictionary) -> String:
	var make := car_make(current_car_id)
	if not engine_fits_car(engine, make, mounted_families(equipped_part_ids)):
		var family := engine_family(engine)
		if car_rear_engine(current_car_id):
			return "A %s won't fit in the back of a %s." % [family_name(family), make]
		if mounts_for(family).is_empty():
			return "A %s only goes in a %s." % [family_name(family), family_make(family)]
		return "A %s won't go in a %s car without engine mounts for it." % [family_name(family), make]
	if bool(engine.get("tall", false)) and bool(car_spec.get("low_lid", false)):
		return "It stands too tall to shut the lid over. This car takes the engine with flat cooling."
	var box_make := str(get_equipped_gearbox().get("make", "")) if has_gearbox() else ""
	var engine_mk := engine_make(engine)
	if not box_make.is_empty() and not engine_mk.is_empty() and not gearbox_makes(engine_mk).has(box_make):
		return "The %s transmission in the car won't bolt to a %s engine." % [box_make, engine_mk]
	return ""


## Why the gearbox `box` cannot go in the active car, or "": it must be the engine's make,
## or with no engine in, a make the car could take an engine of.
func gearbox_fit_trouble(box: Dictionary) -> String:
	var box_make := str(box.get("make", ""))
	if box_make.is_empty():
		return ""
	if has_engine():
		var engine_mk := engine_make(get_equipped_engine())
		if not engine_mk.is_empty() and not gearbox_makes(engine_mk).has(box_make):
			return "You need a %s transmission for that %s engine." % [" or ".join(gearbox_makes(engine_mk)), engine_mk]
		return ""
	var make := car_make(current_car_id)
	if make.is_empty() or gearbox_makes(make).has(box_make):
		return ""
	for family in mounted_families(equipped_part_ids):
		if gearbox_makes(family_make(family)).has(box_make):
			return ""
	return "A %s transmission won't fit this %s car." % [box_make, make]


## Whether a flat-four has the Type 3's flat fan housing on the end of its crank instead of
## the upright one over it (`cooling` "flat" in the parts register).
static func flat_cooled(engine: Dictionary) -> bool:
	return str(engine.get("cooling", "")) == "flat"


## Why there is no room for `part` on `engine` in the car of `spec`, or "": a part with
## `cooling` "upright" runs where the flat fan housing is, one with "flat" is made to go
## round that housing, and one that is `tall` does not go under a `low_lid`.
static func room_trouble(part: Dictionary, engine: Dictionary, spec: Dictionary) -> String:
	var cooling := str(part.get("cooling", ""))
	if cooling == "upright" and flat_cooled(engine):
		return "That only goes on a flat-four with the upright fan housing. This one's is flat, and in the way."
	if cooling == "flat" and not flat_cooled(engine):
		return "That only goes on a flat-four with the flat fan housing. This one's stands upright."
	if bool(part.get("tall", false)) and bool(spec.get("low_lid", false)):
		return "That stands too tall to shut this car's engine lid over."
	return ""


## Why `part` cannot go on the active car for its family or make, or for room, or "".
func part_fit_trouble(part: Dictionary) -> String:
	var kind := str(part.get("slot", ""))
	var family := engine_family(part)
	if EXHAUST_SLOTS.has(kind) and exhaust_in_one():
		return "The exhaust on this car is all one piece, bolted to the engine."
	var six_trouble := _six_exhaust_trouble(part)
	if not six_trouble.is_empty():
		return six_trouble
	if FAMILY_SLOTS.has(kind) and not family.is_empty() and has_engine():
		var fitted := engine_family(get_equipped_engine())
		if not fitted.is_empty() and fitted != family:
			return "That part is for a %s, not the %s in the car." % [family_name(family), family_name(fitted)]
		var room := room_trouble(part, get_equipped_engine(), car_spec)
		if not room.is_empty():
			return room
	var make := str(part.get("make", ""))
	var car_mk := car_make(current_car_id)
	if MAKE_SLOTS.has(kind) and not make.is_empty() and not car_mk.is_empty() and make != driveline_make(car_mk):
		return "That part is for a %s car, not a %s." % [make, car_mk]
	return ""


## The flat-four's exhaust is one part, its muffler bolted up to the heads with the heater
## boxes: there are no pipes or mufflers of their own.
func _family_exhaust_in_one(family: String) -> bool:
	return family == "vw-flat4"


## Whether the active car's exhaust is that one part (the manifold slot's). With no engine
## in, a rear-engine car still has nowhere for pipes.
func exhaust_in_one() -> bool:
	if has_engine():
		return _family_exhaust_in_one(engine_family(get_equipped_engine()))
	return car_rear_engine(current_car_id)


## The sixes' exhaust is all on their left: the stock manifold has the one outlet, so a
## dual exhaust needs the two of headers split front and back.
const _SIX_ONE_OUTLET := {
	"chevy-stovebolt": "The Stovebolt's manifold has one outlet. A dual exhaust needs the split headers.",
	"chrysler-slant6": "The slant six's manifold has one outlet. A dual exhaust needs the headers.",
}


## Why `part` cannot go on a six for its exhaust's outlets, or "".
func _six_exhaust_trouble(part: Dictionary) -> String:
	if not has_engine() or not _SIX_ONE_OUTLET.has(engine_family(get_equipped_engine())):
		return ""
	var kind := str(part.get("slot", ""))
	if kind == SLOT_EXHAUST and bool(part.get("dual", false)) \
			and str(slot_part(SLOT_MANIFOLD).get("style", "")) != "split":
		return str(_SIX_ONE_OUTLET[engine_family(get_equipped_engine())])
	if kind == SLOT_MANIFOLD and str(part.get("style", "")) != "split" \
			and bool(slot_part(SLOT_EXHAUST).get("dual", false)):
		return "That manifold has one outlet. Put a single exhaust on first."
	return ""


## The stock part for slot kind `kind` whose `field` is `value`, or "".
func _stock_part_where(kind: String, field: String, value: String) -> String:
	for part in PARTS:
		if str(part.get("slot", "")) == kind and bool(part.get("stock", false)) \
				and str(part.get(field, "")) == value:
			return str(part.get("id", ""))
	return ""


## What a car of `make` with the engine `engine_id` comes with in every slot: the
## engine family's stock heads, intake, camshaft, distributor and manifolds, the make's
## stock rear end, and whatever the engine names in its `stock` (a two-barrel, say).
func stock_slot_parts(engine_id: String, make: String) -> Dictionary:
	var slots := STOCK_SLOT_PARTS.duplicate()
	var engine := listing_by_id(ENGINES, engine_id)
	var family := engine_family(engine)
	if not family.is_empty():
		for slot in FAMILY_SLOTS:
			var part_id := _stock_part_where(slot, "family", family)
			if not part_id.is_empty():
				slots[slot] = part_id
	if not make.is_empty():
		for slot in MAKE_SLOTS:
			var part_id := _stock_part_where(slot, "make", driveline_make(make))
			if not part_id.is_empty():
				slots[slot] = part_id
	if _family_exhaust_in_one(family):
		for slot in EXHAUST_SLOTS:
			slots[slot] = NO_PART_ID
	var listed: Variant = engine.get("stock", {})
	if typeof(listed) == TYPE_DICTIONARY:
		for slot: String in (listed as Dictionary):
			if slots.has(slot) and not listing_by_id(PARTS, str(listed[slot])).is_empty():
				slots[slot] = str(listed[slot])
	return slots


## Names of the parts on the car `rec`: the engine, the gearbox, whatever is not stock for
## that engine and car, then the rest. Several of one part are one name with the count.
func _record_part_names(rec: Dictionary) -> Array[String]:
	var model_id := str(rec.get("model_id", ""))
	var engine_id := str(rec.get("engine_id", ""))
	var stock := stock_slot_parts(engine_id, car_make(model_id))
	var slots: Dictionary = rec.get("slot_parts", {})
	var special: Array[String] = []
	var plain: Array[String] = []
	_append_part_name(special, "engine", engine_id)
	_append_part_name(special, "transmission", str(rec.get("gearbox_id", "")))
	var wheel_id := str(rec.get("wheel_id", ""))
	_append_part_name(plain if wheel_id == _stock_part_id(model_id, "wheels") else special, "wheels", wheel_id)
	for slot in ALL_SLOTS:
		var part_id := str(slots.get(slot, NO_PART_ID))
		_append_part_name(plain if part_id == str(stock.get(slot, NO_PART_ID)) else special, "part", part_id)
	var names: Array[String] = []
	var all := special + plain
	for name in all:
		var many := all.count(name)
		var line := name if many == 1 else "%s (%d)" % [name, many]
		if not names.has(line):
			names.append(line)
	return names


func _append_part_name(names: Array[String], kind: String, part_id: String) -> void:
	if part_id.is_empty() or part_id == NO_PART_ID:
		return
	var name := str(listing_for(kind, part_id).get("name", ""))
	if not name.is_empty():
		names.append(name)


## The copy of `part_id` made for `family`: itself if it fits, the same entry's copy for
## that family, or "" if there is none.
func part_for_family(part_id: String, family: String) -> String:
	var part := listing_by_id(PARTS, part_id)
	if part.is_empty() or family.is_empty() or engine_family(part).is_empty() or engine_family(part) == family:
		return part_id
	var base := str(part.get("base", part_id))
	for other in PARTS:
		if str(other.get("base", "")) == base and engine_family(other) == family:
			return str(other.get("id", ""))
	return ""


## Puts the parts in `slots` that bolt to the engine onto `engine_id`'s family: each
## becomes its copy for that family, or the family's stock part where there is none.
func _refit_family_parts(slots: Dictionary, engine_id: String) -> void:
	var family := engine_family(listing_by_id(ENGINES, engine_id))
	if family.is_empty():
		return
	var stock := stock_slot_parts(engine_id, "")
	for slot in FAMILY_SLOTS:
		if not slots.has(slot) or str(slots[slot]) == NO_PART_ID:
			continue
		var mapped := part_for_family(str(slots[slot]), family)
		if not mapped.is_empty() and not room_trouble(listing_by_id(PARTS, mapped), listing_by_id(ENGINES, engine_id), {}).is_empty():
			mapped = ""
		slots[slot] = mapped if not mapped.is_empty() else str(stock[slot])
	_fill_family_only(slots, engine_id)


## Stock parts in the `FAMILY_ONLY_SLOTS` of `slots` that `engine_id`'s family has and that
## are empty, as on a car coming from another family's engine or a save from before them.
## Slots that `listed` names are left as they are; there are no covers without heads.
func _fill_family_only(slots: Dictionary, engine_id: String, listed: Dictionary = {}) -> void:
	var stock := stock_slot_parts(engine_id, "")
	for slot in FAMILY_ONLY_SLOTS:
		if listed.has(slot) or str(slots.get(slot, NO_PART_ID)) != NO_PART_ID:
			continue
		if slot == SLOT_COVERS and str(slots.get(SLOT_HEADS, NO_PART_ID)) == NO_PART_ID:
			continue
		slots[slot] = str(stock[slot])


func load_cars_register() -> void:
	var register: Dictionary = _CarsRegister.load_path(CARS_REGISTER)
	var errors: Variant = register.get("errors", [])
	if typeof(errors) == TYPE_ARRAY:
		for err: String in errors:
			push_error(str(err))
	USED_CARS = _dict_list(register.get("cars", []))


func load_books_register() -> void:
	var register: Dictionary = _BooksRegister.load_path(BOOKS_REGISTRY)
	var errors: Variant = register.get("errors", [])
	if typeof(errors) == TYPE_ARRAY:
		for err: String in errors:
			push_error(str(err))
	BOOKS = _dict_list(register.get("books", []))


func load_radio_register() -> void:
	var register: Dictionary = _RadioRegister.load_path(RADIO_REGISTRY)
	var errors: Variant = register.get("errors", [])
	if typeof(errors) == TYPE_ARRAY:
		for err: String in errors:
			push_error(str(err))
	RADIO_STATIONS = _dict_list(register.get("stations", []))
	RADIO_MEMORY = _float_list(register.get("memory", []))


## The station the dial is close enough to hear, or empty between stations.
func radio_station_at(freq: float) -> Dictionary:
	var best: Dictionary = {}
	var best_d := _RadioRegister.TUNE_SLACK + 1.0
	for station: Dictionary in RADIO_STATIONS:
		var d := absf(float(station.get("frequency", 0.0)) - freq)
		if d <= _RadioRegister.TUNE_SLACK and d < best_d:
			best_d = d
			best = station
	return best


## The frequency saved on memory button `button` (1-5), or -1 when that button has none.
func radio_memory_frequency(button: int) -> float:
	var index := button - 1
	if index < 0 or index >= RADIO_MEMORY.size():
		return -1.0
	return RADIO_MEMORY[index]


func set_radio_frequency(freq: float) -> void:
	var next := clampf(freq, _RadioRegister.FREQ_MIN, _RadioRegister.FREQ_MAX)
	if is_equal_approx(next, radio_frequency):
		_sync_radio_preset()
		return
	radio_frequency = next
	_sync_radio_preset()
	update_music()


## Tune to a memory button. The station keeps its place, so a song already playing there continues.
func select_radio_preset(button: int) -> void:
	var freq := radio_memory_frequency(button)
	var same := radio_preset == button and (freq < 0.0 or is_equal_approx(radio_frequency, clampf(freq, _RadioRegister.FREQ_MIN, _RadioRegister.FREQ_MAX)))
	_tune_radio_preset(button)
	if same:
		return
	update_music()


## Light the memory button the dial is sitting on, if any.
func _sync_radio_preset() -> void:
	radio_preset = 0
	for i in RADIO_MEMORY.size():
		if absf(RADIO_MEMORY[i] - radio_frequency) <= _RadioRegister.TUNE_SLACK:
			radio_preset = i + 1
			return


func _tune_radio_preset(button: int) -> void:
	radio_preset = button
	var freq := radio_memory_frequency(button)
	if freq >= 0.0:
		radio_frequency = clampf(freq, _RadioRegister.FREQ_MIN, _RadioRegister.FREQ_MAX)
	_sync_radio_preset()


func _float_list(value: Variant) -> Array[float]:
	var rows: Array[float] = []
	if typeof(value) != TYPE_ARRAY:
		return rows
	for item: Variant in value:
		rows.append(float(item))
	return rows


func _dict_list(value: Variant) -> Array[Dictionary]:
	var rows: Array[Dictionary] = []
	if typeof(value) != TYPE_ARRAY:
		return rows
	for item: Variant in value:
		if typeof(item) == TYPE_DICTIONARY:
			var row: Dictionary = item
			rows.append(row)
	return rows


func has_active_car() -> bool:
	return not current_car_id.is_empty() and owned_car_ids.has(current_car_id)


func has_engine() -> bool:
	return has_active_car() and equipped_engine_id != NO_ENGINE_ID


func has_gearbox() -> bool:
	return has_active_car() and equipped_gearbox_id != NO_GEARBOX_ID


## Both bellhousing bolts are in and tight.
func is_gearbox_bolted() -> bool:
	if not has_gearbox():
		return false
	for turns in gearbox_bolts:
		if turns < GEARBOX_BOLT_TIGHT:
			return false
	return true


## The car can leave the garage under its own power.
func can_drive() -> bool:
	return engine_runs() and is_gearbox_bolted() and has_wheels() and has_tires()


func has_wheels() -> bool:
	return has_active_car() and equipped_wheel_id != NO_WHEEL_ID


func has_tires() -> bool:
	return not slot_part(SLOT_TIRES).is_empty()


## Everything the engine needs is on and bolted down, and the wires are on.
func engine_runs() -> bool:
	return engine_trouble().is_empty()


## Why the engine will not run, or "" when it will.
func engine_trouble() -> String:
	if not has_engine():
		return "There is no engine."
	if not is_hood_part_bolted(HOOD_ENGINE):
		return "The engine mounts are loose."
	if slot_part(SLOT_CAM).is_empty():
		return "There is no camshaft."
	if not is_hood_part_bolted(SLOT_CAM):
		return "The camshaft is loose."
	var family := engine_family(get_equipped_engine())
	if family_has_slot(family, SLOT_BARRELS) and slot_part(SLOT_BARRELS).is_empty():
		return "There are no cylinders."
	if slot_part(SLOT_HEADS).is_empty():
		return "There are no cylinder heads."
	if not is_hood_part_bolted(SLOT_HEADS):
		return "The cylinder heads are loose."
	if family_has_slot(family, SLOT_COVERS) and slot_part(SLOT_COVERS).is_empty():
		return "There are no valve covers." if engine_head_count() > 1 else "There is no valve cover."
	if family_has_slot(family, SLOT_COVERS) and not is_hood_part_bolted(SLOT_COVERS):
		return "The valve covers are loose." if engine_head_count() > 1 else "The valve cover is loose."
	if slot_part(SLOT_INTAKE).is_empty():
		return "There is no intake manifold."
	if not is_hood_part_bolted(SLOT_INTAKE):
		return "The intake manifold is loose."
	for slot in carb_slots():
		if slot_part(slot).is_empty():
			return "A carburetor is missing."
		if not is_hood_part_bolted(slot):
			return "A carburetor is loose."
	if slot_part(SLOT_DISTRIBUTOR).is_empty():
		return "There is no distributor."
	if not is_hood_part_bolted(SLOT_DISTRIBUTOR):
		return "The distributor is loose."
	if not plug_wires:
		return "The plug wires are off."
	if not front_drive:
		return "The %s are off." % front_drive_name()
	if slot_part(SLOT_MANIFOLD).is_empty():
		return "There are no exhaust manifolds."
	return ""


## How many cylinder heads the fitted engine has: two on a V engine, one on an inline.
func engine_head_count(engine: Dictionary = {}) -> int:
	return heads_on(get_equipped_engine() if engine.is_empty() else engine)


## Where to click for under the hood, from the bounds of a car with its nose toward +Z.
## The hood panel only: inset from the fenders, under the hood skin, and short of the
## glass and the nose. A box around the whole front sticks out past the body and catches
## clicks on what sits behind the car when the camera is low. The garage and the drive-in
## both use this.
## `rear` is a car with its engine in the back: the lid under the back window.
static func hood_click_box(car: AABB, rear: bool = false) -> AABB:
	if rear:
		var lid := car.position + Vector3(car.size.x * 0.25, car.size.y * 0.42, car.size.z * 0.04)
		return AABB(lid, Vector3(car.size.x * 0.5, car.size.y * 0.26, car.size.z * 0.12))
	var at := car.position + Vector3(car.size.x * 0.22, car.size.y * 0.48, car.size.z * 0.68)
	return AABB(at, Vector3(car.size.x * 0.56, car.size.y * 0.14, car.size.z * 0.14))


## Heads on this engine and no other: an empty one does not mean the active car's.
static func heads_on(engine: Dictionary) -> int:
	return clampi(int(engine.get("heads", 2)), 1, 2)


## How many bolts hold a part under the hood: `HEAD_BOLTS` on each head, `COVER_BOLTS` on
## each valve cover (a flat engine's are held by a spring wire), a wing nut on each
## carburetor's air cleaner, and `HOOD_BOLT_COUNTS` for the rest.
func hood_bolt_count(key: String) -> int:
	if key == SLOT_HEADS:
		return HEAD_BOLTS * engine_head_count()
	if key == SLOT_COVERS and not slot_from_below(key, engine_family(get_equipped_engine())):
		return COVER_BOLTS * engine_head_count()
	if key == SLOT_AIR_CLEANER:
		return maxi(carb_slots().size(), 1)
	return int(HOOD_BOLT_COUNTS.get(key, 0))


## Turns on each bolt of a part under the hood (`HOOD_BOLT_COUNTS` key).
func hood_bolts(key: String) -> Array[int]:
	var out: Array[int] = []
	var saved: Variant = engine_bolts.get(key, null)
	for i in hood_bolt_count(key):
		var turns := GEARBOX_BOLT_TIGHT
		if typeof(saved) == TYPE_ARRAY and i < (saved as Array).size():
			turns = clampi(int((saved as Array)[i]), 0, GEARBOX_BOLT_TIGHT)
		out.append(turns)
	return out


func set_hood_bolt(key: String, index: int, turns: int) -> void:
	if not is_hood_part_fitted(key):
		return
	var bolts := hood_bolts(key)
	if index < 0 or index >= bolts.size():
		return
	bolts[index] = clampi(turns, 0, GEARBOX_BOLT_TIGHT)
	engine_bolts[key] = bolts
	_sync_record_from_active()


func is_hood_part_fitted(key: String) -> bool:
	if key == HOOD_ENGINE:
		return has_engine()
	return has_engine() and not slot_part(key).is_empty()


func is_hood_part_bolted(key: String) -> bool:
	if not is_hood_part_fitted(key):
		return false
	for turns in hood_bolts(key):
		if turns < GEARBOX_BOLT_TIGHT:
			return false
	return true


## The carburetor slots the intake has: one, two for dual quads, three for a
## tri-power, four for Webers on a V8.
func carb_slots() -> Array[String]:
	var out: Array[String] = []
	var intake := slot_part(SLOT_INTAKE)
	if intake.is_empty():
		return out
	for i in clampi(int(intake.get("carbs", 1)), 1, CARB_SLOTS.size()):
		out.append(CARB_SLOTS[i])
	return out


## Whether an intake's carburetors breathe through velocity stacks of their own, with no
## place for an air cleaner.
static func intake_has_stacks(intake: Dictionary) -> bool:
	return bool(intake.get("stacks", false))


## What has to come off before the part under the hood at `key` can: a slot, "wires",
## "front" (the belt and fan shroud), or "" when nothing is in the way.
func hood_part_blocker(key: String) -> String:
	match key:
		HOOD_ENGINE:
			if not slot_part(SLOT_HEADS).is_empty():
				return SLOT_HEADS
		SLOT_CAM:
			if not slot_part(SLOT_HEADS).is_empty():
				return SLOT_HEADS
			if not slot_part(SLOT_BARRELS).is_empty():
				return SLOT_BARRELS
		SLOT_BARRELS:
			if not slot_part(SLOT_HEADS).is_empty():
				return SLOT_HEADS
		SLOT_HEADS:
			if not slot_part(SLOT_INTAKE).is_empty():
				return SLOT_INTAKE
			# A VW's covers just unclip. Any others can stay on and come off with the heads.
			if not slot_part(SLOT_COVERS).is_empty() and slot_from_below(SLOT_COVERS, engine_family(get_equipped_engine())):
				return SLOT_COVERS
			# The plugs are in the heads.
			if plug_wires:
				return "wires"
			if front_drive and shroud_over_heads(get_equipped_engine()):
				return "front"
		SLOT_COVERS:
			# The air cleaner is not in their way, nor they in its.
			if plug_wires and _wires_over_covers():
				return "wires"
		SLOT_INTAKE:
			for slot in CARB_SLOTS:
				if not slot_part(slot).is_empty():
					return slot
			if not slot_part(SLOT_DISTRIBUTOR).is_empty():
				return SLOT_DISTRIBUTOR
			if covers_on_intake(engine_family(get_equipped_engine())) and not slot_part(SLOT_COVERS).is_empty():
				return SLOT_COVERS
			if front_drive and shroud_over_heads(get_equipped_engine()):
				return "front"
		SLOT_CARB, SLOT_CARB_2, SLOT_CARB_3, SLOT_CARB_4:
			if not slot_part(SLOT_AIR_CLEANER).is_empty():
				return SLOT_AIR_CLEANER
		SLOT_DISTRIBUTOR:
			if plug_wires:
				return "wires"
	return ""


## Whether the engine's plug wires run over its valve covers: a V8's. A flat engine's covers
## are out at its sides, and an inline engine's plugs are down the side of its one head.
func _wires_over_covers() -> bool:
	return engine_head_count() > 1 and not slot_from_below(SLOT_COVERS, engine_family(get_equipped_engine()))


## Why a spare part cannot go into the empty spot at `key` under the hood, or "".
func hood_spot_trouble(key: String) -> String:
	if key == HOOD_ENGINE:
		return "Take the old engine out first." if has_engine() else ""
	if not has_engine():
		return "Put an engine in first."
	if not slot_part(key).is_empty():
		return "Take the old one off first."
	if not family_has_slot(engine_family(get_equipped_engine()), key):
		return "This engine has no place for that."
	if (key == SLOT_CAM or key == SLOT_BARRELS) and not slot_part(SLOT_HEADS).is_empty():
		return "Take the cylinder heads off first."
	if key == SLOT_CAM:
		return "Take the cylinders off first." if not slot_part(SLOT_BARRELS).is_empty() else ""
	if key == SLOT_BARRELS:
		return "Put a camshaft in first." if slot_part(SLOT_CAM).is_empty() else ""
	if (key == SLOT_HEADS or key == SLOT_INTAKE) and front_drive and shroud_over_heads(get_equipped_engine()):
		return "Take the %s off first." % front_drive_name()
	if key == SLOT_HEADS:
		if slot_part(SLOT_CAM).is_empty():
			return "Put a camshaft in first."
		if family_has_slot(engine_family(get_equipped_engine()), SLOT_BARRELS) and slot_part(SLOT_BARRELS).is_empty():
			return "Put the cylinders on first."
		return ""
	if slot_part(SLOT_HEADS).is_empty():
		return "Put the cylinder heads on first."
	if key == SLOT_COVERS and plug_wires and _wires_over_covers():
		return "Pull the plug wires off first."
	if key == SLOT_COVERS and covers_on_intake(engine_family(get_equipped_engine())) and slot_part(SLOT_INTAKE).is_empty():
		return "Put an intake manifold on first."
	if key == SLOT_INTAKE or key == SLOT_COVERS:
		return ""
	if slot_part(SLOT_INTAKE).is_empty():
		return "Put an intake manifold on first."
	if CARB_SLOTS.has(key) and not carb_slots().has(key):
		return "This intake has no pad for another carburetor."
	if key == SLOT_AIR_CLEANER:
		if intake_has_stacks(slot_part(SLOT_INTAKE)):
			return "These carburetors breathe through velocity stacks."
		for slot in carb_slots():
			if slot_part(slot).is_empty():
				return "Put the carburetors on first."
	return ""


## Whether a carburetor fits the intake's pads: four-barrels on four-barrel pads.
func carb_fits_intake(carb: Dictionary) -> bool:
	return _carb_matches(carb, slot_part(SLOT_INTAKE))


## Puts a spare part into an empty spot under the hood. Its bolts start in, but loose.
func fit_hood_part(part_id: String, slot: String) -> String:
	if not has_active_car():
		return "There is no car in the garage."
	var part := listing_by_id(PARTS, part_id)
	if part.is_empty() or spot_kind(slot) != str(part.get("slot", "")):
		return "That part does not go there."
	var err := hood_spot_trouble(slot)
	if not err.is_empty():
		return err
	if CARB_SLOTS.has(slot) and not carb_fits_intake(part):
		return "That carburetor does not fit this intake."
	var trouble := part_fit_trouble(part)
	if not trouble.is_empty():
		return trouble
	if not owns_part(part_id):
		return "That part is not in spare parts."
	if spare_count(part_id) <= 0:
		return "That part is on a car, not in spare parts."
	var covers := covers_still_on(part_id) if slot == SLOT_HEADS else {}
	slot_part_ids[slot] = part_id
	engine_bolts[slot] = _loose_bolts(slot)
	if slot == SLOT_HEADS:
		covers_on_heads.erase(part_id)
	if not covers.is_empty():
		slot_part_ids[SLOT_COVERS] = str(covers["id"])
		engine_bolts[SLOT_COVERS] = covers["bolts"]
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Lowers a spare engine into the empty bay. Its mounts start in, but loose.
## The valve covers still on spare heads as {"id", "bolts"}, or empty when they have none:
## they came off alone, or have been used or sold since.
func covers_still_on(heads_id: String) -> Dictionary:
	var covers: Dictionary = covers_on_heads.get(heads_id, {})
	return covers if not covers.is_empty() and spare_count(str(covers["id"])) > 0 else {}


func fit_engine(engine_id: String) -> String:
	if not has_active_car():
		return "There is no car in the garage."
	if has_engine():
		return "Take the old engine out first."
	if free_spare_count("engine", engine_id) <= 0 or listing_by_id(ENGINES, engine_id).is_empty():
		return "That engine is not in spare parts."
	var trouble := engine_fit_trouble(listing_by_id(ENGINES, engine_id))
	if not trouble.is_empty():
		return trouble
	equipped_engine_id = engine_id
	engine_bolts = {HOOD_ENGINE: _loose_bolts(HOOD_ENGINE)}
	plug_wires = false
	# A fan shroud over the heads waits until they are on.
	front_drive = not shroud_over_heads(get_equipped_engine())
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Engine mounts on the active car, for engines of other makes.
func fitted_mounts() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for part_id in equipped_part_ids:
		var part := listing_by_id(PARTS, part_id)
		if bool(part.get("mounts", false)):
			out.append(part)
	return out


## Engine mounts in spare parts.
func spare_mounts() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for part in PARTS:
		if bool(part.get("mounts", false)) and spare_count(str(part.get("id", ""))) > 0:
			out.append(part)
	return out


## Bolts spare engine mounts to the frame of the active car. The engine must be out.
func fit_mounts(part_id: String) -> String:
	if not has_active_car():
		return "There is no car in the garage."
	if has_engine():
		return "Take the engine out first."
	var part := listing_by_id(PARTS, part_id)
	if not bool(part.get("mounts", false)):
		return "Those are not engine mounts."
	var trouble := mounts_fit_trouble(part)
	if not trouble.is_empty():
		return trouble
	return equip_part(part_id)


## Why engine mounts `part` are no use on the active car, or "": its own make's engines
## need none, and one set per family is enough.
func mounts_fit_trouble(part: Dictionary) -> String:
	var family := engine_family(part)
	var make := car_make(current_car_id)
	if car_rear_engine(current_car_id):
		return "There is no room for a %s in the back of a %s." % [family_name(family), make]
	if family_make(family) == make:
		return "A %s car takes a %s without engine mounts." % [make, family_name(family)]
	if mounted_families(equipped_part_ids).has(family):
		return "The car already has mounts for a %s." % family_name(family)
	return ""


## Takes engine mounts off the frame of the active car into spare parts. The engine must
## be out, and a gearbox of another make that they let in must come out first.
func remove_mounts(part_id: String) -> String:
	if has_engine():
		return "Take the engine out first."
	if not equipped_part_ids.has(part_id):
		return "Those mounts are not on the car."
	var rest: Array[String] = equipped_part_ids.duplicate()
	rest.erase(part_id)
	if has_gearbox():
		var box := get_equipped_gearbox()
		var kept := equipped_part_ids
		equipped_part_ids = rest
		var trouble := gearbox_fit_trouble(box)
		equipped_part_ids = kept
		if not trouble.is_empty():
			return "Take out the %s transmission first: it is held by these mounts." % str(box.get("make", ""))
	equipped_part_ids = rest
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Lifts a part out from under the hood into spare parts: an engine, or a hood slot's
## part. Its bolts must be out and nothing may be on top of it. The exhaust manifolds and
## what is still in the block (the camshaft, the cylinders) go to spare parts with the engine.
func remove_hood_part(key: String) -> String:
	if not is_hood_part_fitted(key):
		return "There is nothing there to take off."
	for turns in hood_bolts(key):
		if turns > 0:
			return "Take the bolts out first."
	if not hood_part_blocker(key).is_empty():
		return "Something is on top of it."
	if key == SLOT_HEADS and not slot_part(SLOT_COVERS).is_empty():
		covers_on_heads[str(slot_part_ids[SLOT_HEADS])] = {"id": str(slot_part_ids[SLOT_COVERS]), "bolts": hood_bolts(SLOT_COVERS)}
		slot_part_ids[SLOT_COVERS] = NO_PART_ID
		engine_bolts.erase(SLOT_COVERS)
	engine_bolts.erase(key)
	if key == HOOD_ENGINE:
		equipped_engine_id = NO_ENGINE_ID
		_clear_engine_parts(slot_part_ids)
		engine_bolts.clear()
		plug_wires = false
	else:
		slot_part_ids[key] = NO_PART_ID
		if key == SLOT_DISTRIBUTOR or key == SLOT_HEADS:
			plug_wires = false
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## What the engine's belt drives to charge: "generator" or "alternator".
func charger_name(engine: Dictionary = {}) -> String:
	return str((get_equipped_engine() if engine.is_empty() else engine).get("charger", "alternator"))


## The belt and what comes off the front of the engine with it, as the player reads it.
func front_drive_name() -> String:
	if shroud_over_heads(get_equipped_engine()):
		return "belt, %s and fan shroud" % charger_name()
	return "belt and %s" % charger_name()


## Puts the belt and what it drives back on the front of the engine, or pulls them off.
func set_front_drive(on: bool) -> String:
	if not has_engine():
		return "There is no engine."
	front_drive = on
	_sync_record_from_active()
	return ""


## Hooks the plug wires up to the distributor cap, or pulls them off.
func set_plug_wires(on: bool) -> String:
	if on and slot_part(SLOT_HEADS).is_empty():
		return "There are no heads for the plugs."
	if on and slot_part(SLOT_DISTRIBUTOR).is_empty():
		return "There is no distributor to run them to."
	plug_wires = on
	_sync_record_from_active()
	return ""


## Spare engines: owned and in no car.
func spare_engines() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for engine in ENGINES:
		var engine_id := str(engine.get("id", ""))
		if free_spare_count("engine", engine_id) > 0:
			out.append(engine)
	return out


func _loose_bolts(key: String) -> Array[int]:
	var bolts: Array[int] = []
	for i in hood_bolt_count(key):
		bolts.append(1)
	return bolts


## Spark advance in degrees before top dead center for a tune step.
func timing_degrees(step: int = -1) -> int:
	return (engine_tune if step < 0 else step) * TIMING_DEG_PER_STEP


## Displacement of the engine in the car in cubic inches, with the cylinders it has on.
func engine_cid() -> int:
	return _built_cid(get_equipped_engine(), slot_part_ids)


## Displacement of `engine` with the parts in `slots`: cylinders of another bore change it.
func _built_cid(engine: Dictionary, slots: Dictionary) -> int:
	var bored := int(listing_by_id(PARTS, str(slots.get(SLOT_BARRELS, NO_PART_ID))).get("cid", 0))
	return bored if bored > 0 else cid_of(engine)


## Displacement of this engine and no other: an empty one does not mean the active car's.
static func cid_of(engine: Dictionary) -> int:
	var cid := int(engine.get("cid", 0))
	if cid <= 0:
		cid = str(engine.get("name", "")).to_int()
	return cid if cid > 0 else 283


## Power the carburetors leave the engine: 1 when they flow about what it wants, less
## when they are too small to feed it or so big they bog it.
func carb_flow_factor() -> float:
	return _carb_flow(get_equipped_engine(), slot_part_ids)


func current_car_file_path() -> String:
	return car_file_path(current_car_id)


## Catalog id for an owned instance. A catalog id is returned unchanged.
func car_model_id(instance_id: String) -> String:
	if instance_id.is_empty():
		return ""
	var stored: Variant = car_records.get(instance_id, null)
	if typeof(stored) == TYPE_DICTIONARY:
		var model := str((stored as Dictionary).get("model_id", ""))
		if not model.is_empty():
			return _migrate_car_id(model)
	var migrated := _migrate_car_id(instance_id)
	if not listing_by_id(USED_CARS, migrated).is_empty():
		return migrated
	return ""


func car_display_name(instance_id: String) -> String:
	var car: Dictionary = listing_by_id(USED_CARS, car_model_id(instance_id))
	var label := str(car.get("name", ""))
	if label.is_empty():
		return "Car"
	return label


func car_file_path(instance_or_model: String) -> String:
	var model := car_model_id(instance_or_model)
	if model.is_empty():
		model = instance_or_model
	var car: Dictionary = listing_by_id(USED_CARS, model)
	var path := str(car.get("car_file", ""))
	if path.is_empty() or not FileAccess.file_exists(path):
		return PLAYER_CAR_FILE
	return path


func load_player_car() -> void:
	if not has_active_car():
		car_spec = {}
		return
	car_spec = _CarFile.load_path(current_car_file_path())
	var errors: Variant = car_spec.get("errors", [])
	if typeof(errors) == TYPE_ARRAY:
		for err: String in errors:
			push_error(str(err))
	_ensure_stock_fitment()


func _ensure_stock_fitment() -> void:
	var engine_id := str(get_stock_engine().get("id", equipped_engine_id))
	var wheel_id := equipped_wheel_id
	var wheels: Variant = car_spec.get("wheels", {})
	if typeof(wheels) == TYPE_DICTIONARY:
		wheel_id = str((wheels as Dictionary).get("part", wheel_id))
	# A stock engine or set of wheels that is not on the car is not the player's: it was sold,
	# or the car came with another. Whatever is fitted is owned already (`_own_fitted_parts()`).
	if equipped_engine_id != NO_ENGINE_ID and (equipped_engine_id.is_empty() or listing_by_id(ENGINES, equipped_engine_id).is_empty()):
		equipped_engine_id = engine_id
	if equipped_wheel_id != NO_WHEEL_ID and (equipped_wheel_id.is_empty() or listing_by_id(WHEELS, equipped_wheel_id).is_empty()):
		equipped_wheel_id = wheel_id


func get_stock_engine() -> Dictionary:
	var engine: Variant = car_spec.get("engine", {})
	if typeof(engine) != TYPE_DICTIONARY:
		return {}
	return engine


func get_stock_transmission() -> Dictionary:
	var box: Variant = car_spec.get("transmission", {})
	if typeof(box) != TYPE_DICTIONARY:
		return {}
	return box


func new_game() -> void:
	save_slot = 0
	driving_camera = 0
	minimap_scale_step = 0
	driver_name = ""
	driver_traits = DRIVER_TRAITS_DEFAULT.duplicate()
	equipment.clear()
	concentration = 0.0
	meal_fullness = 0.0
	house_meal_overate = false
	car_name = "Corvette 1956"
	car_color = Color(0.78, 0.14, 0.14, 1.0)
	car_cove_color = NO_COVE_PAINT
	car_accent_finish = ""
	car_paint_finish = "gloss"
	car_roof_chopped = false
	bumpers_off = []
	hardtop_off = false
	car_plate = ""
	car_bought_at = Locations.CALIFORNIA
	fuel = DEFAULT_TANK_L
	vmax_kmh = 220.0
	engine_power_hp = 280.0
	engine_tune = ENGINE_TUNE_DEFAULT
	location = Locations.CALIFORNIA
	travel_to = ""
	current_scene_path = scene_garage()
	selected_opponent_id = 0
	opponents.clear()
	selected_race_type = RACE_DRAG
	mulholland_course = randi() % MULHOLLAND_COURSES
	race_stake = 0
	race_pink_slips = false
	cars_just_gone = false
	drive_into_garage = false
	cruise_from_poi = ""
	cruise_to_poi = ""
	cruise_scene = ""
	roam_from_poi = ""
	roam_travel_speed = 0.0
	roam_travel_lane_offset = 0.0
	roam_travel_rel_yaw = 0.0
	roam_travel_gear = 0
	hood_peek.clear()
	drive_in_rival_index = -1
	drive_in_hood_seen = false
	jailed = false
	money = 2500
	uncles_dead = 0
	_next_car_serial = 1
	owned_car_ids.clear()
	current_car_id = ""
	owned_part_ids.clear()
	equipped_part_ids.clear()
	owned_gearbox_ids.clear()
	owned_engine_ids.clear()
	owned_wheel_ids.clear()
	equipped_gearbox_id = DEFAULT_GEARBOX_ID
	gearbox_bolts = _tight_bolts()
	slot_part_ids = STOCK_SLOT_PARTS.duplicate()
	engine_bolts = {}
	plug_wires = true
	front_drive = true
	equipped_engine_id = ""
	equipped_wheel_id = ""
	car_records.clear()
	spare_conditions.clear()
	spare_wheel_tires.clear()
	covers_on_heads.clear()
	_last_offers.clear()
	owned_book_ids.clear()
	current_car_id = _add_owned_car(DEFAULT_CAR_ID, car_color)
	_install_car(current_car_id)
	set_fuel(_starting_fuel())
	_sync_record_from_active()
	roll_newspaper_wear()
	select_radio_preset(1)


func save_slot_path(slot: int) -> String:
	return "%s/slot_%d.json" % [save_dir, slot]


func has_save_file(slot: int = 0) -> bool:
	_bring_in_legacy_save()
	if slot > 0:
		return FileAccess.file_exists(save_slot_path(slot))
	for i in range(1, SAVE_SLOTS + 1):
		if FileAccess.file_exists(save_slot_path(i)):
			return true
	return false


## What a slot's save list line shows: `location`, `car_name`, `money`, `cars` (how many
## owned) and `saved_at` (a Unix time). Empty when the slot has no save. A save from
## before the towns names no location, and that line shows California.
func save_slot_info(slot: int) -> Dictionary:
	_bring_in_legacy_save()
	var path := save_slot_path(slot)
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		return {"car_name": "Unreadable save", "money": 0, "cars": 0, "saved_at": FileAccess.get_modified_time(path)}
	var d: Dictionary = parsed
	var owned: Variant = d.get("owned_car_ids", [])
	var city := str(d.get("location", Locations.CALIFORNIA))
	if not Locations.is_known(city):
		city = Locations.CALIFORNIA
	return {
		"location": city,
		"car_name": str(d.get("car_name", "")),
		"money": int(d.get("money", 0)),
		"cars": owned.size() if typeof(owned) == TYPE_ARRAY else 0,
		"saved_at": int(d.get("saved_at", FileAccess.get_modified_time(path))),
	}


## Moves the save from before slots into slot 1, if slot 1 is free.
func _bring_in_legacy_save() -> void:
	if legacy_save_path.is_empty() or not FileAccess.file_exists(legacy_save_path):
		return
	DirAccess.make_dir_recursive_absolute(save_dir)
	if FileAccess.file_exists(save_slot_path(1)):
		return
	var err := DirAccess.rename_absolute(legacy_save_path, save_slot_path(1))
	if err != OK:
		push_warning("Could not move the old save into slot 1: %s" % error_string(err))


func save_game(slot: int) -> bool:
	if slot < 1 or slot > SAVE_SLOTS:
		return false
	_bring_in_legacy_save()
	DirAccess.make_dir_recursive_absolute(save_dir)
	var data := {
		"version": SAVE_VERSION,
		"saved_at": int(Time.get_unix_time_from_system()),
		"driving_camera": driving_camera,
		"minimap_scale_step": minimap_scale_step,
		"car_name": car_name,
		"car_color": [car_color.r, car_color.g, car_color.b, car_color.a],
		"fuel": fuel,
		"cars": _cars_for_save(),
		"vmax_kmh": vmax_kmh,
		"engine_power_hp": engine_power_hp,
		"location": location,
		"current_scene_path": current_scene_path,
		"selected_opponent_id": selected_opponent_id,
		"opponents": _opponents_for_save(),
		"selected_race_type": selected_race_type,
		"mulholland_course": mulholland_course,
		"race_stake": race_stake,
		"race_pink_slips": race_pink_slips,
		"driver_name": driver_name,
		"driver_traits": driver_traits,
		"money": money,
		"equipment": equipment,
		"concentration": concentration,
		"meal_fullness": meal_fullness,
		"uncles_dead": uncles_dead,
		"current_car_id": current_car_id,
		"owned_car_ids": owned_car_ids,
		"next_car_serial": _next_car_serial,
		"owned_part_ids": owned_part_ids,
		"equipped_part_ids": equipped_part_ids,
		"owned_gearbox_ids": owned_gearbox_ids,
		"equipped_gearbox_id": equipped_gearbox_id,
		"owned_engine_ids": owned_engine_ids,
		"equipped_engine_id": equipped_engine_id,
		"owned_wheel_ids": owned_wheel_ids,
		"equipped_wheel_id": equipped_wheel_id,
		"spare_conditions": spare_conditions,
		"spare_wheel_tires": spare_wheel_tires,
		"covers_on_heads": covers_on_heads,
		"owned_book_ids": owned_book_ids,
		"radio_preset": radio_preset,
		"radio_frequency": radio_frequency,
	}
	var json := JSON.stringify(data)
	var path := save_slot_path(slot)
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_error("Could not write save: %s" % path)
		return false
	f.store_string(json)
	f.close()
	save_slot = slot
	return true


func load_game(slot: int) -> bool:
	if not has_save_file(slot):
		return false
	var f := FileAccess.open(save_slot_path(slot), FileAccess.READ)
	if f == null:
		return false
	var text := f.get_as_text()
	f.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		return false
	var d: Dictionary = parsed
	driving_camera = posmod(int(d.get("driving_camera", 0)), 4)
	minimap_scale_step = posmod(int(d.get("minimap_scale_step", 0)), 3)
	car_name = str(d.get("car_name", car_name))
	var loaded_color: Variant = d.get("car_color", null)
	if typeof(loaded_color) == TYPE_ARRAY and loaded_color.size() >= 3:
		var r := float(loaded_color[0])
		var g := float(loaded_color[1])
		var b := float(loaded_color[2])
		var a := float(loaded_color[3]) if loaded_color.size() >= 4 else 1.0
		car_color = Color(r, g, b, a)
	fuel = float(d.get("fuel", DEFAULT_TANK_L))
	vmax_kmh = float(d.get("vmax_kmh", vmax_kmh))
	engine_power_hp = float(d.get("engine_power_hp", engine_power_hp))
	location = str(d.get("location", Locations.CALIFORNIA))
	if not Locations.is_known(location):
		location = Locations.CALIFORNIA
	travel_to = ""
	current_scene_path = _migrate_scene_path(str(d.get("current_scene_path", scene_garage())))
	selected_opponent_id = int(d.get("selected_opponent_id", 0))
	_load_saved_opponents(d)
	var race_type := str(d.get("selected_race_type", RACE_DRAG))
	if race_on_track(race_type) and race_type != RACE_TEST:
		selected_race_type = race_type
	else:
		selected_race_type = RACE_DRAG
	mulholland_course = posmod(int(d.get("mulholland_course", randi())), MULHOLLAND_COURSES)
	race_stake = maxi(int(d.get("race_stake", 0)), 0)
	race_pink_slips = bool(d.get("race_pink_slips", false))
	cars_just_gone = false
	drive_into_garage = false
	cruise_from_poi = ""
	cruise_to_poi = ""
	cruise_scene = ""
	roam_from_poi = ""
	roam_travel_speed = 0.0
	roam_travel_lane_offset = 0.0
	roam_travel_rel_yaw = 0.0
	roam_travel_gear = 0
	hood_peek.clear()
	drive_in_rival_index = -1
	drive_in_hood_seen = false
	jailed = false
	driver_name = str(d.get("driver_name", ""))
	driver_traits = DRIVER_TRAITS_DEFAULT.merged(d.get("driver_traits", {}), true)
	money = int(d.get("money", money))
	equipment = _house_equipment(d.get("equipment", []))
	concentration = float(d.get("concentration", 0.0))
	meal_fullness = maxf(float(d.get("meal_fullness", 0.0)), 0.0)
	house_meal_overate = false
	uncles_dead = maxi(int(d.get("uncles_dead", 0)), 0)
	_next_car_serial = maxi(int(d.get("next_car_serial", 1)), 1)
	current_car_id = _migrate_car_id(str(d.get("current_car_id", current_car_id)))
	owned_car_ids = _string_array(d.get("owned_car_ids", owned_car_ids))
	for i in owned_car_ids.size():
		owned_car_ids[i] = _migrate_car_id(owned_car_ids[i])
	owned_part_ids = _string_array(d.get("owned_part_ids", owned_part_ids))
	if d.has("equipped_part_ids"):
		equipped_part_ids = _string_array(d.get("equipped_part_ids", []))
	else:
		equipped_part_ids = owned_part_ids.duplicate()
	owned_gearbox_ids = _string_array(d.get("owned_gearbox_ids", owned_gearbox_ids))
	equipped_gearbox_id = str(d.get("equipped_gearbox_id", equipped_gearbox_id))
	owned_engine_ids = _string_array(d.get("owned_engine_ids", owned_engine_ids))
	equipped_engine_id = str(d.get("equipped_engine_id", equipped_engine_id))
	owned_wheel_ids = _string_array(d.get("owned_wheel_ids", owned_wheel_ids))
	equipped_wheel_id = str(d.get("equipped_wheel_id", equipped_wheel_id))
	spare_conditions = _conditions_pool_from(d.get("spare_conditions", null))
	spare_wheel_tires = _spare_wheel_tires_from(d.get("spare_wheel_tires", null))
	covers_on_heads = _covers_on_heads_from(d.get("covers_on_heads", null))
	if d.has("owned_book_ids"):
		owned_book_ids = _valid_book_ids(_string_array(d.get("owned_book_ids", [])))
	else:
		owned_book_ids.clear()
	_last_offers.clear()
	if owned_gearbox_ids.is_empty():
		owned_gearbox_ids = [DEFAULT_GEARBOX_ID]
	if equipped_gearbox_id != NO_GEARBOX_ID:
		if listing_by_id(GEARBOXES, equipped_gearbox_id).is_empty():
			equipped_gearbox_id = DEFAULT_GEARBOX_ID
		if not owns_gearbox(equipped_gearbox_id):
			owned_gearbox_ids.append(equipped_gearbox_id)
	_load_saved_cars(d)
	_own_fitted_parts()
	_grant_family_only_parts(int(d.get("version", 0)))
	if has_active_car():
		load_player_car()
		_sync_record_from_active()
		refresh_car_stats()
	else:
		current_car_id = ""
		car_spec = {}
		car_name = "No car"
	save_slot = slot
	roll_newspaper_wear()
	radio_preset = clampi(int(d.get("radio_preset", 1)), 0, 5)
	if radio_preset >= 1:
		var remembered := radio_memory_frequency(radio_preset)
		if remembered >= 0.0:
			radio_frequency = remembered
	elif d.has("radio_frequency"):
		radio_frequency = clampf(float(d["radio_frequency"]), _RadioRegister.FREQ_MIN, _RadioRegister.FREQ_MAX)
	update_music()
	return true


func roll_newspaper_colors() -> void:
	newspaper_colors.clear()
	newspaper_accents.clear()
	for car in USED_CARS:
		var car_id := str(car.get("id", ""))
		if car_id.is_empty():
			continue
		var scheme := random_scheme(str(car.get("car_file", "")))
		newspaper_colors[car_id] = scheme["body"]
		newspaper_accents[car_id] = scheme["accent"]


## Builds the car behind each ad, from its file's `options`.
func roll_newspaper_builds() -> void:
	newspaper_builds.clear()
	for car in USED_CARS:
		var car_id := str(car.get("id", ""))
		if car_id.is_empty():
			continue
		var options: Dictionary = _CarFile.load_path(car_file_path(car_id)).get("options", {})
		var rod: Dictionary = options.get("hot_rod", {})
		note_newspaper_build(car_id, _draw_build(car_id, options, randf() < float(rod.get("chance", 0.0))))


## Puts the car `rec` in the ad for `car_id`.
func note_newspaper_build(car_id: String, build: Dictionary) -> void:
	newspaper_builds[car_id] = build
	build["price"] = _record_value(build["record"])


## A car drawn from `options`: with the factory's choices, and with `hot_rod` built up.
func _draw_build(model_id: String, options: Dictionary, hot_rod: bool) -> Dictionary:
	var engines: Array = options.get("engines", [])
	var boxes: Array = options.get("transmissions", [])
	if hot_rod:
		var rod: Dictionary = options["hot_rod"]
		engines = engines if (rod["engines"] as Array).is_empty() else rod["engines"]
		boxes = boxes if (rod["transmissions"] as Array).is_empty() else rod["transmissions"]
	var engine: Dictionary = {} if engines.is_empty() else engines.pick_random()
	var gearbox_id := "" if boxes.is_empty() else str(boxes.pick_random())
	var rec := _make_car_record(model_id, _listed_color(model_id), str(engine.get("id", "")), gearbox_id)
	var by_slot: Dictionary = options.get("parts", {})
	for slot: String in by_slot:
		if not (by_slot[slot] as Array).is_empty():
			_build_on(rec, str((by_slot[slot] as Array).pick_random()))
	# What came with the engine goes on last, so it is not drawn over.
	for part_id: String in engine.get("parts", []):
		_build_on(rec, part_id)
	if hot_rod:
		_build_hot_rod(rec)
	return {"record": rec, "hot_rod": hot_rod}


## Puts a part on a car being built for the paper, with what has to go with it: an
## intake's carburetors, a dual exhaust's second muffler. False if it does not go on.
func _build_on(rec: Dictionary, part_id: String) -> bool:
	var slots: Dictionary = rec["slot_parts"]
	var part := listing_by_id(PARTS, part_id)
	var slot := str(part.get("slot", ""))
	var family := engine_family(listing_by_id(ENGINES, str(rec["engine_id"])))
	if slot.is_empty() or (EXHAUST_SLOTS.has(slot) and _family_exhaust_in_one(family)):
		return false
	if not _room_on(rec, part):
		return false
	match slot:
		SLOT_INTAKE:
			slots[SLOT_INTAKE] = part_id
			var carb_id := str(slots[SLOT_CARB])
			if not _carb_matches(listing_by_id(PARTS, carb_id), part):
				for carb in PARTS:
					if str(carb.get("slot", "")) == SLOT_CARB and _carb_matches(carb, part):
						carb_id = str(carb["id"])
						break
			_put_carbs(slots, carb_id)
			if intake_has_stacks(part):
				slots[SLOT_AIR_CLEANER] = NO_PART_ID
			elif str(slots[SLOT_AIR_CLEANER]) == NO_PART_ID:
				slots[SLOT_AIR_CLEANER] = str(STOCK_SLOT_PARTS[SLOT_AIR_CLEANER])
		SLOT_AIR_CLEANER:
			if intake_has_stacks(listing_by_id(PARTS, str(slots[SLOT_INTAKE]))):
				return false
			slots[SLOT_AIR_CLEANER] = part_id
		SLOT_CARB:
			if not _carb_matches(part, listing_by_id(PARTS, str(slots[SLOT_INTAKE]))):
				return false
			_put_carbs(slots, part_id)
		SLOT_EXHAUST:
			var dual := bool(part.get("dual", false))
			var manifold := listing_by_id(PARTS, str(slots[SLOT_MANIFOLD]))
			if dual and _SIX_ONE_OUTLET.has(family) and str(manifold.get("style", "")) != "split":
				return false
			slots[SLOT_EXHAUST] = part_id
			slots[SLOT_MUFFLER_LEFT] = slots[SLOT_MUFFLER] if dual else NO_PART_ID
		SLOT_MUFFLER:
			slots[SLOT_MUFFLER] = part_id
			if bool(listing_by_id(PARTS, str(slots[SLOT_EXHAUST])).get("dual", false)):
				slots[SLOT_MUFFLER_LEFT] = part_id
		_:
			slots[slot] = part_id
	return true


## Whether there is room for `part` on the car `rec` being built.
func _room_on(rec: Dictionary, part: Dictionary) -> bool:
	return room_trouble(part, listing_by_id(ENGINES, str(rec["engine_id"])), _CarFile.load_path(car_file_path(str(rec["model_id"])))).is_empty()


## As many barrels as the pads take, on the same studs: `pattern` names a base only its own
## intake has.
static func _carb_matches(carb: Dictionary, intake: Dictionary) -> bool:
	return int(carb.get("barrels", 4)) == int(intake.get("barrels", 4)) \
			and str(carb.get("pattern", "")) == str(intake.get("pattern", ""))


## A carburetor on each pad of the intake in `slots`, and none past them.
func _put_carbs(slots: Dictionary, carb_id: String) -> void:
	var pads := int(listing_by_id(PARTS, str(slots[SLOT_INTAKE])).get("carbs", 1))
	for i in CARB_SLOTS.size():
		slots[CARB_SLOTS[i]] = carb_id if i < pads else NO_PART_ID


## Speed parts on a few areas of the car, picked at random.
func _build_hot_rod(rec: Dictionary) -> void:
	var areas := HOT_ROD_AREAS.duplicate()
	areas.shuffle()
	var left := randi_range(HOT_ROD_AREAS_MIN, HOT_ROD_AREAS_MAX)
	for area: String in areas:
		if left <= 0:
			return
		if _build_up(rec, area):
			left -= 1


## Builds up one area of a hot rod. False if there is nothing better made for it.
func _build_up(rec: Dictionary, area: String) -> bool:
	match area:
		"wheels":
			var now := float(listing_by_id(WHEELS, str(rec["wheel_id"])).get("mass", 0.0))
			var lighter := WHEELS.filter(func(wheel: Dictionary) -> bool: return float(wheel.get("mass", 0.0)) < now)
			if lighter.is_empty():
				return false
			rec["wheel_id"] = str(lighter.pick_random()["id"])
			return true
		"suspension":
			var springs := _build_better(rec, SLOT_SPRINGS)
			return _build_better(rec, SLOT_SHOCKS) or springs
		SLOT_INTAKE:
			if not _build_better(rec, SLOT_INTAKE):
				return false
			_build_carbs(rec)
			if randf() < 0.5:
				_build_better(rec, SLOT_AIR_CLEANER)
			return true
		SLOT_HEADS:
			if not _build_better(rec, SLOT_HEADS):
				return false
			if family_has_slot(engine_family(listing_by_id(ENGINES, str(rec["engine_id"]))), SLOT_COVERS) and randf() < 0.5:
				_build_better(rec, SLOT_COVERS)
			return true
		SLOT_EXHAUST:
			# A six needs its headers for a dual exhaust, and does without one if it has none.
			if not _build_on(rec, _dual_exhaust_id()) and _build_better(rec, SLOT_MANIFOLD):
				_build_on(rec, _dual_exhaust_id())
			return _build_better(rec, SLOT_MUFFLER)
	return _build_better(rec, area)


func _dual_exhaust_id() -> String:
	for part in PARTS:
		if str(part.get("slot", "")) == SLOT_EXHAUST and bool(part.get("dual", false)):
			return str(part["id"])
	return ""


## Swaps what is in `slot` for a dearer one that fits, any of them. The nose-up gasser
## springs are left to the player: they are as much a look as a part.
func _build_better(rec: Dictionary, slot: String) -> bool:
	var make := driveline_make(car_make(str(rec["model_id"])))
	var family := engine_family(listing_by_id(ENGINES, str(rec["engine_id"])))
	var now := int(listing_by_id(PARTS, str(rec["slot_parts"][slot])).get("price", 0))
	var better: Array[String] = []
	for part in PARTS:
		if str(part.get("slot", "")) == slot and int(part.get("price", 0)) > now \
				and not part.has("shop") and str(part.get("style", "")) != "gasser" \
				and str(part.get("family", family)) == family and str(part.get("make", make)) == make \
				and _room_on(rec, part):
			better.append(str(part["id"]))
	return not better.is_empty() and _build_on(rec, better.pick_random())


## Bigger carburetors on a hot rod's new intake, from those the engine can use.
func _build_carbs(rec: Dictionary) -> void:
	var engine := listing_by_id(ENGINES, str(rec["engine_id"]))
	var intake := listing_by_id(PARTS, str(rec["slot_parts"][SLOT_INTAKE]))
	var good: Array[String] = []
	for carb in PARTS:
		if str(carb.get("slot", "")) != SLOT_CARB or not _carb_matches(carb, intake) \
				or float(carb.get("cfm", 0.0)) <= float(listing_by_id(PARTS, str(rec["slot_parts"][SLOT_CARB])).get("cfm", 0.0)):
			continue
		var slots: Dictionary = (rec["slot_parts"] as Dictionary).duplicate()
		_put_carbs(slots, str(carb["id"]))
		if _carb_flow(engine, slots) >= 1.0:
			good.append(str(carb["id"]))
	if not good.is_empty():
		_build_on(rec, good.pick_random())


## The car `car_id` as the paper is selling it, as a record for the garage.
func newspaper_car_record(car_id: String) -> Dictionary:
	var build: Dictionary = newspaper_builds.get(car_id, {})
	var rec: Dictionary = (build["record"] as Dictionary).duplicate(true) if build.has("record") else _make_car_record(car_id, _listed_color(car_id))
	rec["color"] = newspaper_color(car_id)
	rec["cove_color"] = newspaper_accent(car_id)
	return rec


func newspaper_car_is_hot_rod(car_id: String) -> bool:
	return bool((newspaper_builds.get(car_id, {}) as Dictionary).get("hot_rod", false))


## What the paper asks for the car `car_id`: its price in the cars register is for the
## stock car, and other parts cost what they add to the car's value.
func newspaper_car_price(car_id: String) -> int:
	var build: Dictionary = newspaper_builds.get(car_id, {})
	return int(build["price"]) if build.has("price") else _record_value(newspaper_car_record(car_id))


## Names of the parts on the car `car_id` in the paper, for its ad.
func newspaper_car_part_names(car_id: String) -> Array[String]:
	return _record_part_names(newspaper_car_record(car_id))


func roll_newspaper_wear() -> void:
	newspaper_wear.clear()
	_roll_wear_list("engine", ENGINES)
	_roll_wear_list("transmission", GEARBOXES)
	_roll_wear_list("wheels", WHEELS)
	_roll_wear_list("part", PARTS)


func _roll_wear_list(kind: String, list: Array[Dictionary]) -> void:
	for item: Dictionary in list:
		var id := str(item.get("id", ""))
		if id.is_empty():
			continue
		var copies: Array[int] = []
		if randf() < NEWSPAPER_PAIR_CHANCE:
			copies.append(randi_range(0, 15))
			copies.append(randi_range(15, 50))
		else:
			copies.append(randi_range(0, 50))
		newspaper_wear[_condition_key(kind, id)] = copies


## Wear percents of the copies still for sale, the less worn one first.
func newspaper_copies(kind: String, id: String) -> Array[int]:
	var out: Array[int] = []
	var raw: Variant = newspaper_wear.get(_condition_key(kind, id), [])
	if typeof(raw) != TYPE_ARRAY:
		return out
	for worn: Variant in raw:
		out.append(clampi(int(worn), 0, 50))
	return out


## `23% worn`, for the line under a part's name.
func newspaper_wear_line(kind: String, id: String, index: int) -> String:
	return "%d%% worn" % newspaper_wear_percent(kind, id, index)


func newspaper_wear_percent(kind: String, id: String, index: int) -> int:
	var copies := newspaper_copies(kind, id)
	if index < 0 or index >= copies.size():
		return 0
	return copies[index]


## List price scaled by condition, 1 when new. A free part stays free.
func condition_price(list_price: int, condition: float) -> int:
	if list_price <= 0:
		return 0
	return maxi(roundi(float(list_price) * clampf(condition, 0.0, 1.0)), 1)


## What the paper charges for copy `index`. Each percent worn takes a percent off.
func newspaper_price(kind: String, id: String, index: int) -> int:
	var list_price := int(listing_for(kind, id).get("price", 0))
	var condition := 1.0 - float(newspaper_wear_percent(kind, id, index)) / 100.0
	return condition_price(list_price, condition)


## The wear on copy `index`, kept on the copy just bought. That ad comes off the page.
func claim_newspaper_condition(kind: String, id: String, index: int) -> void:
	var copies := newspaper_copies(kind, id)
	if index < 0 or index >= copies.size():
		return
	var worn := copies[index]
	_push_spare_condition(kind, id, 1.0 - float(worn) / 100.0)
	copies.remove_at(index)
	newspaper_wear[_condition_key(kind, id)] = copies


## Buys one advertised copy into spare parts. A second copy of the same part can be bought too.
func buy_newspaper_copy(kind: String, id: String, index: int) -> String:
	if listing_for(kind, id).is_empty():
		return _paper_missing(kind)
	var copies := newspaper_copies(kind, id)
	if index < 0 or index >= copies.size():
		return "That one is already sold."
	var price := newspaper_price(kind, id, index)
	if money < price:
		return "Not enough cash."
	money -= price
	match kind:
		"engine":
			owned_engine_ids.append(id)
		"transmission":
			owned_gearbox_ids.append(id)
		"wheels":
			owned_wheel_ids.append(id)
		"part":
			owned_part_ids.append(id)
		_:
			money += price
			return _paper_missing(kind)
	claim_newspaper_condition(kind, id, index)
	return ""


## A new copy goes to the same spare inventory as a used newspaper purchase.
func buy_new_part(kind: String, id: String) -> String:
	if kind not in ["engine", "transmission", "wheels", "part"]:
		return "Unknown part category."
	var item := listing_for(kind, id)
	if item.is_empty():
		return "That part is not in the catalog."
	if not item.has("price") or typeof(item["price"]) not in [TYPE_INT, TYPE_FLOAT]:
		return "That part has an invalid price."
	var price := int(item["price"])
	if price < 0:
		return "That part has an invalid price."
	if money < price:
		return "Not enough cash."
	money -= price
	match kind:
		"engine":
			owned_engine_ids.append(id)
		"transmission":
			owned_gearbox_ids.append(id)
		"wheels":
			owned_wheel_ids.append(id)
		"part":
			owned_part_ids.append(id)
	_push_spare_condition(kind, id, 1.0)
	return ""


func _paper_missing(kind: String) -> String:
	match kind:
		"engine":
			return "That engine is not in the paper."
		"transmission":
			return "That gearbox is not in the paper."
		"wheels":
			return "Those wheels are not in the paper."
		_:
			return "That part is not in the paper."


func newspaper_color(car_id: String) -> Color:
	var rolled: Variant = newspaper_colors.get(car_id, null)
	if rolled is Color:
		return rolled
	var car: Dictionary = listing_by_id(USED_CARS, car_id)
	var listed: Variant = car.get("color", null)
	if listed is Color:
		return listed
	return car_color


## The cove's or accent's paint on the car `car_id` in the paper, NO_COVE_PAINT if it has none of
## its own.
func newspaper_accent(car_id: String) -> Color:
	var rolled: Variant = newspaper_accents.get(car_id, null)
	return rolled if rolled is Color else NO_COVE_PAINT


## Paint for somebody's car, its `body` and `accent`: one of its factory schemes if its file
## lists them (`model.accent.factory`), or else any color, with the accent not painted.
func random_scheme(car_file: String, paint: Variant = null) -> Dictionary:
	var model: Dictionary = _CarFile.load_path(car_file).get("model", {}) if not car_file.is_empty() else {}
	var accent: Dictionary = model.get("accent", {})
	var schemes: Array = accent.get("presets", []) if bool(accent.get("factory", false)) else []
	if schemes.is_empty():
		return {"body": paint if paint is Color else _random_paint(), "accent": NO_COVE_PAINT}
	var scheme: Dictionary = schemes.pick_random()
	return {"body": scheme["body"], "accent": scheme["body"] if bool(scheme["accent_is_body"]) else scheme["accent"]}


## Paints a rival's car as somebody would have it.
func _paint_opponent(opp: Dictionary) -> void:
	var scheme := random_scheme(str(opp.get("car_file", "")))
	opp["color"] = scheme["body"]
	opp["accent"] = scheme["accent"]


## The cove's or accent's paint on a rival's car, NO_COVE_PAINT if it has none of its own.
func opponent_accent(opp: Dictionary) -> Color:
	var stored: Variant = opp.get("accent", null)
	return stored if stored is Color else NO_COVE_PAINT


func _random_paint() -> Color:
	return Color.from_hsv(randf(), randf_range(0.55, 0.95), randf_range(0.45, 0.92))


## Who turns up next. Once the newest rival has been beaten, the next call brings someone
## new, the next step up `_rival_ladder`. Until then it is anybody already met.
func call_random_opponent() -> int:
	var names := _opponent_name_pool()
	if names.is_empty():
		return -1
	if opponents.is_empty() or bool(opponents.back().get("beaten", false)):
		var unmet: Array[String] = []
		for opp_name in names:
			if _index_of_opponent(opp_name) < 0:
				unmet.append(opp_name)
		if not unmet.is_empty():
			return _meet_opponent(unmet[randi() % unmet.size()])
	var running: Array[int] = []
	var soonest := -1
	for i in opponents.size():
		if not opponent_needs_engine(opponents[i]):
			running.append(i)
		elif soonest < 0 or int(opponents[i].get("engine_wait", 0)) < int(opponents[soonest].get("engine_wait", 0)):
			soonest = i
	if not running.is_empty():
		return running[randi() % running.size()]
	# With nobody else to race there would be no races to wait for.
	if soonest >= 0:
		_fit_rival_engine(opponents[soonest])
	return soonest


## A rival with no engine in their car can't drive it, so they don't turn up.
func opponent_needs_engine(opp: Dictionary) -> bool:
	return str(opp.get("engine", "")) == NO_ENGINE_ID


## Every race the player runs brings the rivals waiting on an engine closer to having one.
func note_race_started() -> void:
	for opp in opponents:
		if not opponent_needs_engine(opp):
			continue
		opp["engine_wait"] = int(opp.get("engine_wait", 0)) - 1
		if int(opp["engine_wait"]) <= 0:
			_fit_rival_engine(opp)


## Puts the engine the car came with into a rival's car. Everything else on the car stays
## as it is, the parts that were on the blown engine going on this one.
func _fit_rival_engine(opp: Dictionary) -> void:
	var stock := _opponent_stock_build(str(opp.get("car_file", "")))
	var hood := opponent_hood_parts(opp)
	var slots := hood
	var taken: Variant = opp.get("taken_car", null)
	if typeof(taken) == TYPE_DICTIONARY:
		(taken as Dictionary)["engine_id"] = str(stock["engine"])
		slots = (taken as Dictionary)["slot_parts"]
	_refit_family_parts(slots, str(stock["engine"]))
	if typeof(taken) != TYPE_DICTIONARY:
		opp["hood_parts"] = slots
	var build := {"hp": float(stock["hp"]), "vmax": float(stock["vmax"])}
	_add_rival_parts(build, slots)
	var diff := listing_by_id(PARTS, str(slots.get(SLOT_DIFFERENTIAL, NO_PART_ID)))
	opp["engine"] = str(stock["engine"])
	opp["engine_hp"] = build["hp"]
	opp["hp"] = float(build["hp"]) * float(diff.get("accel", 1.0))
	opp["vmax"] = float(build["vmax"]) * float(diff.get("top_speed", 1.0))
	opp.erase("engine_wait")


func selected_opponent() -> Dictionary:
	return opponent_at(selected_opponent_id)


func opponent_at(index: int) -> Dictionary:
	if index < 0 or index >= opponents.size():
		return {}
	return opponents[index]


func _opponent_name_pool() -> Array[String]:
	if not _opponent_names.is_empty():
		return _opponent_names
	_opponent_names = _load_opponent_names()
	return _opponent_names


func opponent_skin(opp_name: String) -> Color:
	_opponent_name_pool()
	var stored: Variant = _opponent_skins.get(opp_name, null)
	if stored is Color:
		return stored
	return Color(0.76, 0.58, 0.44)


func opponent_head(opp_name: String) -> String:
	_opponent_name_pool()
	var path := str(_opponent_heads.get(opp_name, "")).strip_edges()
	if path.is_empty():
		return DEFAULT_OPPONENT_HEAD
	return path


## A rival's pronoun, "subject" or "possessive", in lower case.
func opponent_pronoun(opp: Dictionary, form: String) -> String:
	_opponent_name_pool()
	var gender := str(_opponent_genders.get(str(opp.get("name", "")), ""))
	return str(_PRONOUNS.get(gender, _PRONOUNS_DEFAULT)[form])


func _index_of_opponent(opp_name: String) -> int:
	for i in opponents.size():
		if str(opponents[i].get("name", "")) == opp_name:
			return i
	return -1


func _meet_opponent(opp_name: String) -> int:
	var index := opponents.size()
	opponents.append({"id": index, "name": opp_name, "tier": index, "beaten": false})
	_apply_rival_build(opponents[index], _ladder_row(index))
	_paint_opponent(opponents[index])
	return index


func _ladder_row(tier: int) -> Dictionary:
	_opponent_name_pool()
	if _rival_ladder.is_empty():
		return {}
	return _rival_ladder[clampi(tier, 0, _rival_ladder.size() - 1)]


## The rival's car and everything about how it goes, from a row of the ladder. A rival's
## performance comes from here, never from the player's car.
func _apply_rival_build(opp: Dictionary, row: Dictionary) -> void:
	var car := listing_by_id(USED_CARS, str(row.get("car", "")))
	if car.is_empty() and not USED_CARS.is_empty():
		car = USED_CARS[0]
	opp["car_id"] = str(car.get("id", ""))
	opp["car_name"] = str(car.get("name", "Car"))
	opp["car_file"] = str(car.get("car_file", ""))
	opp["tires"] = str(row.get("tires", STOCK_SLOT_PARTS[SLOT_TIRES]))
	opp["accel_scale"] = float(row.get("accel_scale", 0.3))
	opp["vmax_scale"] = float(row.get("vmax_scale", 0.9))
	opp["shift_time"] = float(row.get("shift_time", 0.35))
	opp["springs"] = str(row.get("springs", STOCK_SLOT_PARTS[SLOT_SPRINGS]))
	opp["shocks"] = str(row.get("shocks", STOCK_SLOT_PARTS[SLOT_SHOCKS]))
	var build := _opponent_stock_build(opp["car_file"])
	var engine := listing_by_id(ENGINES, str(row.get("engine", build["engine"])))
	if not engine.is_empty():
		build["engine"] = str(engine.get("id", ""))
		build["hp"] = float(engine.get("hp", 280.0))
		build["vmax"] = float(engine.get("vmax", 220.0))
	var hood := _rival_hood_parts(row.get("parts", {}), str(build["engine"]))
	_add_rival_parts(build, hood)
	build["engine_hp"] = build["hp"]
	build["hood_parts"] = hood
	opp.erase("taken_car")
	build["gearbox"] = str(row.get("gearbox", build["gearbox"]))
	build["bumpers_off"] = _rival_stripped_bumpers(opp["car_file"])
	build["hardtop_off"] = not spec_hardtop(_CarFile.load_path(opp["car_file"])).is_empty() and randf() < RIVAL_HARDTOP_OFF_CHANCE
	opp.merge(build, true)


## Both of a rival car's bumpers, now and then, or none.
func _rival_stripped_bumpers(car_file: String) -> Array[String]:
	var off: Array[String] = []
	if randf() >= RIVAL_STRIPPED_CHANCE:
		return off
	for end: String in spec_bumpers(_CarFile.load_path(car_file)).keys():
		off.append(end)
	return off


## Adds what the parts in `slots` give to a rival's `build`. Each muffler of a dual exhaust
## does half the work, and each carburetor of a multi-carb intake its share, as on the
## player's car. Tires are counted in the race.
func _add_rival_parts(build: Dictionary, slots: Dictionary) -> void:
	var intake := listing_by_id(PARTS, str(slots.get(SLOT_INTAKE, NO_PART_ID)))
	var carb_share := 1.0 / float(clampi(int(intake.get("carbs", 1)), 1, CARB_SLOTS.size()))
	var muffler_share := 0.5 if str(slots.get(SLOT_MUFFLER_LEFT, NO_PART_ID)) != NO_PART_ID else 1.0
	for slot: String in slots:
		if slot == SLOT_TIRES:
			continue
		var part := listing_by_id(PARTS, str(slots[slot]))
		var share := 1.0
		if spot_kind(slot) == SLOT_CARB:
			share = carb_share
		elif spot_kind(slot) == SLOT_MUFFLER:
			share = muffler_share
		build["hp"] += float(part.get("hp", 0.0)) * share
		build["vmax"] += float(part.get("vmax", 0.0)) * share


## A rival's own hood parts by slot for the engine `engine_id`: its family's stock
## wherever `listed` names nothing, and the family's copy of whatever it names.
func _rival_hood_parts(listed: Variant, engine_id: String = "") -> Dictionary:
	var hood := {}
	var stock := stock_slot_parts(engine_id, "")
	for slot in HOOD_SLOTS:
		hood[slot] = str(stock[slot])
	if typeof(listed) != TYPE_DICTIONARY:
		return hood
	for slot: String in hood.keys():
		var part_id := str((listed as Dictionary).get(slot, hood[slot]))
		if part_id == NO_PART_ID or not listing_by_id(PARTS, part_id).is_empty():
			hood[slot] = part_id
	_refit_family_parts(hood, engine_id)
	return hood


## What is under a rival's hood, slot to part id.
func opponent_hood_parts(opp: Dictionary) -> Dictionary:
	return _rival_hood_parts(opp.get("hood_parts", {}), str(opp.get("engine", "")))


## Marks the selected rival as beaten, which brings the next one along.
func note_race_win() -> void:
	var opp := selected_opponent()
	if not opp.is_empty():
		opp["beaten"] = true


## What a car came with: its power, top speed before gearing and tires, engine, and gearbox.
func _opponent_stock_build(car_file: String) -> Dictionary:
	var spec := _CarFile.load_path(car_file)
	var engine: Dictionary = spec.get("engine", {})
	var gearbox: Dictionary = spec.get("transmission", {})
	return {
		"hp": float(engine.get("hp", 280.0)),
		"vmax": float(engine.get("vmax", 220.0)),
		"engine": str(engine.get("id", "")),
		"gearbox": str(gearbox.get("id", DEFAULT_GEARBOX_ID)),
	}


func _load_opponent_names() -> Array[String]:
	var names: Array[String] = []
	if not FileAccess.file_exists(OPPONENTS_PATH):
		push_error("Opponents file missing: %s" % OPPONENTS_PATH)
		return names
	var file := FileAccess.open(OPPONENTS_PATH, FileAccess.READ)
	if file == null:
		push_error("Could not open opponents file: %s" % OPPONENTS_PATH)
		return names
	var text := file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("Opponents file must be a JSON object: %s" % OPPONENTS_PATH)
		return names
	var root: Dictionary = parsed
	var listed: Variant = root.get("names", [])
	if typeof(listed) != TYPE_ARRAY:
		push_error("Opponents file must contain a names list: %s" % OPPONENTS_PATH)
		return names
	_opponent_skins.clear()
	_opponent_heads.clear()
	_opponent_genders.clear()
	_rival_ladder = _dict_list(root.get("ladder", []))
	for item: Variant in listed:
		var name := ""
		var skin := Color(0.76, 0.58, 0.44)
		var head := DEFAULT_OPPONENT_HEAD
		var gender := ""
		if typeof(item) == TYPE_DICTIONARY:
			var row: Dictionary = item
			name = str(row.get("name", "")).strip_edges()
			gender = str(row.get("gender", ""))
			skin = _color_from_save(row.get("skin", null), skin)
			var listed_head := str(row.get("head", "")).strip_edges()
			if not listed_head.is_empty():
				head = listed_head
		else:
			name = str(item).strip_edges()
		if name.is_empty() or names.has(name):
			continue
		names.append(name)
		_opponent_skins[name] = skin
		_opponent_heads[name] = head
		_opponent_genders[name] = gender
	return names


func _opponents_for_save() -> Array:
	var rows: Array = []
	for opp in opponents:
		var paint := Color(0.8, 0.1, 0.1)
		var stored: Variant = opp.get("color", null)
		if stored is Color:
			paint = stored
		var accent := opponent_accent(opp)
		rows.append({
			"name": str(opp.get("name", "")),
			"car_id": str(opp.get("car_id", "")),
			"car_name": str(opp.get("car_name", "")),
			"car_file": str(opp.get("car_file", "")),
			"color": [paint.r, paint.g, paint.b, paint.a],
			"accent": [accent.r, accent.g, accent.b, accent.a],
			"accel_scale": float(opp.get("accel_scale", 0.3)),
			"vmax_scale": float(opp.get("vmax_scale", 0.9)),
			"shift_time": float(opp.get("shift_time", 0.35)),
			"tires": str(opp.get("tires", "")),
			"springs": str(opp.get("springs", STOCK_SLOT_PARTS[SLOT_SPRINGS])),
			"shocks": str(opp.get("shocks", STOCK_SLOT_PARTS[SLOT_SHOCKS])),
			"hp": float(opp.get("hp", 280.0)),
			"engine_hp": float(opp.get("engine_hp", opp.get("hp", 280.0))),
			"hood_parts": opponent_hood_parts(opp),
			"vmax": float(opp.get("vmax", 220.0)),
			"engine": str(opp.get("engine", "")),
			"gearbox": str(opp.get("gearbox", DEFAULT_GEARBOX_ID)),
			"tier": int(opp.get("tier", 0)),
			"beaten": bool(opp.get("beaten", false)),
			"bumpers_off": bumper_ends(opp.get("bumpers_off", [])),
			"hardtop_off": bool(opp.get("hardtop_off", false)),
		})
		var taken: Variant = opp.get("taken_car", null)
		if typeof(taken) == TYPE_DICTIONARY:
			rows.back()["taken_car"] = _record_to_save(taken, str(opp.get("car_id", "")))
		if opponent_needs_engine(opp):
			rows.back()["engine_wait"] = int(opp.get("engine_wait", RIVAL_ENGINE_WAIT_RACES))
	return rows


func _load_saved_opponents(d: Dictionary) -> void:
	opponents.clear()
	var saved: Variant = d.get("opponents", [])
	if typeof(saved) != TYPE_ARRAY:
		return
	var i := 0
	for item: Variant in saved:
		if typeof(item) != TYPE_DICTIONARY:
			continue
		var row: Dictionary = (item as Dictionary).duplicate()
		var name := str(row.get("name", "")).strip_edges()
		if name.is_empty():
			continue
		# A rival on a car that has since been renamed takes the catalog's new name and file.
		var saved_car_id := str(row.get("car_id", ""))
		row["car_id"] = _migrate_car_id(saved_car_id)
		if row["car_id"] != saved_car_id:
			var listing := listing_by_id(USED_CARS, str(row["car_id"]))
			if not listing.is_empty():
				row["car_name"] = str(listing.get("name", row.get("car_name", "Car")))
				row["car_file"] = str(listing.get("car_file", row.get("car_file", "")))
		opponents.append({
			"id": i,
			"name": name,
			"car_id": str(row.get("car_id", "")),
			"car_name": str(row.get("car_name", "Car")),
			"car_file": str(row.get("car_file", "")),
			"color": _color_from_save(row.get("color", null), Color(0.8, 0.1, 0.1)),
			"accent": _color_from_save(row.get("accent", null), NO_COVE_PAINT),
			"accel_scale": float(row.get("accel_scale", 0.3)),
			"vmax_scale": float(row.get("vmax_scale", 0.9)),
			"shift_time": float(row.get("shift_time", 0.35)),
			"tires": str(row.get("tires", "")),
			"springs": str(row.get("springs", STOCK_SLOT_PARTS[SLOT_SPRINGS])),
			"shocks": str(row.get("shocks", STOCK_SLOT_PARTS[SLOT_SHOCKS])),
			"tier": int(row.get("tier", i)),
			"beaten": bool(row.get("beaten", false)),
			"bumpers_off": bumper_ends(row.get("bumpers_off", [])),
			"hardtop_off": bool(row.get("hardtop_off", false)),
		})
		# Rivals in older saves went by the player's car, so they start on what theirs came with.
		var saved_build := row if row.has("hp") else _opponent_stock_build(str(row.get("car_file", "")))
		opponents[i]["hp"] = float(saved_build.get("hp", 280.0))
		opponents[i]["engine_hp"] = float(saved_build.get("engine_hp", opponents[i]["hp"]))
		opponents[i]["hood_parts"] = _rival_hood_parts(row.get("hood_parts", {}), str(opponents[i].get("engine", "")))
		var taken: Variant = row.get("taken_car", null)
		if typeof(taken) == TYPE_DICTIONARY:
			# A player's car with no engine loads with its parts off. This one waits with them on.
			var taken_row: Dictionary = (taken as Dictionary).duplicate()
			taken_row.erase("engine_id")
			var taken_rec := _record_from_save(taken_row, str(row.get("car_id", "")))
			taken_rec["engine_id"] = str((taken as Dictionary).get("engine_id", NO_ENGINE_ID))
			_fill_family_only(taken_rec["slot_parts"], str(taken_rec["engine_id"]))
			opponents[i]["taken_car"] = taken_rec
		opponents[i]["vmax"] = float(saved_build.get("vmax", 220.0))
		opponents[i]["gearbox"] = str(saved_build.get("gearbox", DEFAULT_GEARBOX_ID))
		opponents[i]["engine"] = str(saved_build.get("engine", ""))
		if opponent_needs_engine(opponents[i]):
			opponents[i]["engine_wait"] = int(row.get("engine_wait", RIVAL_ENGINE_WAIT_RACES))
		i += 1


func listing_by_id(list: Array[Dictionary], item_id: String) -> Dictionary:
	for item in list:
		if str(item.get("id", "")) == item_id:
			return item
	return {}


func owns_part(part_id: String) -> bool:
	return owned_part_ids.has(part_id)


func owns_book(book_id: String) -> bool:
	return owned_book_ids.has(book_id)


func book_count(book_id: String) -> int:
	return owned_book_ids.count(book_id)


func book_by_id(book_id: String) -> Dictionary:
	return listing_by_id(BOOKS, book_id)


func _house_equipment(value: Variant) -> Array[String]:
	var out: Array[String] = []
	for item_id: String in _string_array(value):
		if not house_menu_item(item_id).is_empty():
			out.append(item_id)
	return out


func _valid_book_ids(ids: Array[String]) -> Array[String]:
	var out: Array[String] = []
	for book_id: String in ids:
		if not book_id.is_empty() and not book_by_id(book_id).is_empty():
			out.append(book_id)
	return out


## The fixture books, then the books the player owns. Fixtures stay in their order and are not owned.
func shelf_books() -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	for book_id: String in SHELF_FIXTURES:
		var book := book_by_id(book_id)
		if not book.is_empty():
			list.append(book)
	for book: Dictionary in owned_books():
		if SHELF_FIXTURES.has(str(book.get("id", ""))):
			continue
		list.append(book)
	return list


## Copies on the shelf, counting each fixture once even though it is not owned.
func shelf_book_count() -> int:
	var count := 0
	for book_id: String in owned_book_ids:
		if not SHELF_FIXTURES.has(book_id):
			count += 1
	for book_id: String in SHELF_FIXTURES:
		if not book_by_id(book_id).is_empty():
			count += 1
	return count


## Unique books on the shelf, in catalog order. Duplicate copies do not stack bonuses.
func owned_books() -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	var seen: Dictionary = {}
	for book: Dictionary in BOOKS:
		var book_id := str(book.get("id", ""))
		if not book_id.is_empty() and not seen.has(book_id) and owned_book_ids.has(book_id):
			seen[book_id] = true
			list.append(book)
	return list


func add_book(book_id: String) -> bool:
	if book_id.is_empty() or SHELF_FIXTURES.has(book_id) or book_by_id(book_id).is_empty():
		return false
	owned_book_ids.append(book_id)
	if has_active_car():
		refresh_car_stats()
		_sync_record_from_active()
	return true


## The garage console's `givebook <ID>`: puts a book from `BOOKS` onto the shelf.
func give_book(raw_id: String) -> String:
	var book_id := raw_id.strip_edges().to_lower()
	if book_id.is_empty():
		return "Usage: givebook <ID>"
	var book := book_by_id(book_id)
	if book.is_empty():
		return "Unknown book: %s." % raw_id.strip_edges()
	if SHELF_FIXTURES.has(book_id):
		return "%s is already on the bookshelf." % str(book.get("title", book_id))
	var title := str(book.get("title", book_id))
	add_book(book_id)
	var copies := book_count(book_id)
	if copies > 1:
		return "Added \"%s\" to the bookshelf (%d copies)." % [title, copies]
	return "Added \"%s\" to the bookshelf." % title


static func book_param(book: Dictionary) -> String:
	return str(book.get("parameter-name", book.get("parameter_name", ""))).strip_edges()


## Resource path of the graphic drawn in the top-right of an open book, or "" when the book has none.
static func book_cover_graphics(book: Dictionary) -> String:
	return str(book.get("cover-graphics", "")).strip_edges()


static func book_value(book: Dictionary) -> float:
	if book.has("bonus_value"):
		return float(book.get("bonus_value", 0.0))
	return str(book.get("value", "0")).strip_edges().to_float()


static func _part_matches_book_product(part: Dictionary, product: String) -> bool:
	if part.is_empty() or product.is_empty():
		return false
	if str(part.get("id", "")) == product or str(part.get("base", "")) == product:
		return true
	if product == SLOT_TIRES and str(part.get("slot", "")) == SLOT_TIRES:
		var style := str(part.get("style", ""))
		return style == "slick" or style == "racing" or style == "drag"
	return false


func _active_car_has_book_product(product: String) -> bool:
	if not has_active_car() or product.is_empty():
		return false
	return _build_has_book_product(
		product,
		get_equipped_engine() if has_engine() else {},
		get_equipped_gearbox() if has_gearbox() else {},
		get_equipped_wheel() if has_wheels() else {},
		equipped_part_ids,
		slot_part_ids,
		equipped_engine_id,
	)


## Bonus from owned books for `param` ("hp", "grip", "vmax", ...) on the active owned car.
func book_car_bonus(param: String) -> float:
	if not has_active_car() or param.is_empty():
		return 0.0
	return _book_bonus_for(
		param,
		get_equipped_engine() if has_engine() else {},
		get_equipped_gearbox() if has_gearbox() else {},
		get_equipped_wheel() if has_wheels() else {},
		equipped_part_ids,
		slot_part_ids,
		equipped_engine_id,
	)


## The same bonus for a car that is not the one in the bay. `engine` is empty when that
## car has none, and likewise the gearbox and the wheels.
func _book_bonus_for(param: String, engine: Dictionary, gearbox: Dictionary, wheel: Dictionary, part_ids: Array[String], slots: Dictionary, engine_id: String) -> float:
	if param.is_empty():
		return 0.0
	var total := 0.0
	for book: Dictionary in owned_books():
		if book_param(book) != param:
			continue
		var family := str(book.get("family", "")).strip_edges()
		if not family.is_empty():
			if engine.is_empty() or engine_family(engine) != family:
				continue
		var product := str(book.get("product", "")).strip_edges()
		if not product.is_empty():
			if param == "grip":
				var tires := listing_by_id(PARTS, str(slots.get(SLOT_TIRES, NO_PART_ID)))
				if not _part_matches_book_product(tires, product):
					continue
			elif not _build_has_book_product(product, engine, gearbox, wheel, part_ids, slots, engine_id):
				continue
		total += book_value(book)
	return total


func _build_has_book_product(product: String, engine: Dictionary, gearbox: Dictionary, wheel: Dictionary, part_ids: Array[String], slots: Dictionary, engine_id: String) -> bool:
	if product.is_empty():
		return false
	if not engine.is_empty() and _part_matches_book_product(engine, product):
		return true
	if not gearbox.is_empty() and _part_matches_book_product(gearbox, product):
		return true
	if not wheel.is_empty() and _part_matches_book_product(wheel, product):
		return true
	for part_id: String in part_ids:
		if _part_matches_book_product(listing_by_id(PARTS, part_id), product):
			return true
	for slot: String in _slots_in_use(engine_id, slots):
		if _part_matches_book_product(listing_by_id(PARTS, str(slots.get(slot, NO_PART_ID))), product):
			return true
	return false


## Bonus from owned books for `param` on a specific part entry.
func book_part_bonus(part: Dictionary, param: String) -> float:
	if part.is_empty() or param.is_empty():
		return 0.0
	var total := 0.0
	for book: Dictionary in owned_books():
		if book_param(book) != param:
			continue
		var product := str(book.get("product", "")).strip_edges()
		if product.is_empty() or not _part_matches_book_product(part, product):
			continue
		var family := str(book.get("family", "")).strip_edges()
		if not family.is_empty() and not engine_family(part).is_empty() and engine_family(part) != family:
			continue
		total += book_value(book)
	return total


## Short human-readable line describing a book's stat bonus, for the bookshelf board.
func book_effect_text(book: Dictionary) -> String:
	var param := book_param(book)
	var val := book_value(book)
	if param.is_empty() or is_zero_approx(val):
		return ""
	var stat_text := ""
	if param == "spring_rate":
		stat_text = "+%d%% stiffer" % roundi(val * 100.0)
	elif param == "shock_rate":
		stat_text = "+%d%% more damping" % roundi(val * 100.0)
	else:
		var num := str(roundi(val)) if is_equal_approx(val, roundf(val)) else "%.1f" % val
		var sign_prefix := "+" if val > 0.0 else ""
		stat_text = "%s%s %s" % [sign_prefix, num, param]
	var target := ""
	var family := str(book.get("family", "")).strip_edges()
	var product := str(book.get("product", "")).strip_edges()
	if not family.is_empty():
		target = family_name(family)
	elif product == SLOT_TIRES:
		target = "racing tires"
	elif not product.is_empty():
		var part := listing_by_id(PARTS, product)
		if part.is_empty():
			part = listing_by_id(ENGINES, product)
		if part.is_empty():
			part = listing_by_id(GEARBOXES, product)
		if part.is_empty():
			part = listing_by_id(WHEELS, product)
		target = str(part.get("name", product))
	return "%s · %s" % [stat_text, target] if not target.is_empty() else stat_text


func is_part_equipped(part_id: String) -> bool:
	return equipped_part_ids.has(part_id) or slot_part_ids.values().has(part_id)


func owns_car(model_id: String) -> bool:
	for instance_id in owned_car_ids:
		if car_model_id(instance_id) == model_id:
			return true
	return false


func owns_gearbox(gearbox_id: String) -> bool:
	return owned_gearbox_ids.has(gearbox_id)


func owns_engine(engine_id: String) -> bool:
	return owned_engine_ids.has(engine_id)


func owns_wheel(wheel_id: String) -> bool:
	return owned_wheel_ids.has(wheel_id)


func get_equipped_engine() -> Dictionary:
	if equipped_engine_id == NO_ENGINE_ID:
		return {}
	var engine: Dictionary = listing_by_id(ENGINES, equipped_engine_id)
	if engine.is_empty():
		return get_stock_engine()
	return engine


## How well the active car's tires hold the road, from 1 up (base 1 to 5, plus book bonuses).
func tire_grip() -> float:
	return _grip_of(slot_part(SLOT_TIRES)) + book_car_bonus("grip") if has_tires() else 1.0


func tires_worn_out() -> bool:
	return has_tires() and mount_condition("slot:" + SLOT_TIRES) <= TIRE_BLOWOUT_CONDITION


## How far from the finish worn-out tires let go in a race of `length_m`, or -1 if the tires
## will last.
func tire_blowout_distance_m(length_m: float) -> float:
	if not tires_worn_out():
		return -1.0
	return length_m * randf_range(TIRE_BLOWOUT_MIN, TIRE_BLOWOUT_MAX)


## A blowout: the tires are gone, not spares, and the wheels stay on the car.
func blow_tires() -> void:
	var tires := _tires_off_active_car()
	if tires.is_empty():
		return
	owned_part_ids.erase(str(tires.get("id", "")))
	_sync_record_from_active()
	refresh_car_stats()


## The tires on a rival's car. A rival from an older save is on the stock set.
func opponent_tires(opp: Dictionary) -> Dictionary:
	var tires := listing_by_id(PARTS, str(opp.get("tires", "")))
	if str(tires.get("slot", "")) != SLOT_TIRES:
		return listing_by_id(PARTS, str(STOCK_SLOT_PARTS[SLOT_TIRES]))
	return tires


func opponent_tire_grip(opp: Dictionary) -> float:
	return _grip_of(opponent_tires(opp))


## A rival's car's top speed through its gearbox and on its tires, before the driver's
## `vmax_scale`.
func opponent_top_kmh(opp: Dictionary) -> float:
	var top := float(opp.get("vmax", 220.0)) + float(opponent_tires(opp).get("vmax", 0.0))
	return top * float(opponent_gearbox(opp).get("top_speed", 1.0))


func opponent_power_hp(opp: Dictionary) -> float:
	return float(opp.get("hp", 280.0))


func opponent_gearbox(opp: Dictionary) -> Dictionary:
	var box := listing_by_id(GEARBOXES, str(opp.get("gearbox", "")))
	return listing_by_id(GEARBOXES, DEFAULT_GEARBOX_ID) if box.is_empty() else box


## The chassis of a rival's car, from its car file, on the rival's own springs and shocks.
func opponent_chassis(opp: Dictionary) -> Dictionary:
	var spec := _CarFile.load_path(str(opp.get("car_file", "")))
	var stored: Variant = spec.get("chassis", {})
	if typeof(stored) != TYPE_DICTIONARY or (stored as Dictionary).is_empty():
		return {}
	var chassis: Dictionary = (stored as Dictionary).duplicate()
	chassis["mass"] = float(chassis.get("mass", 1360.0)) + bumper_mass_delta_kg(spec, bumper_ends(opp.get("bumpers_off", []))) + hardtop_mass_delta_kg(spec, bool(opp.get("hardtop_off", false)))
	_put_on_suspension(chassis, listing_by_id(PARTS, str(opp.get("springs", ""))), listing_by_id(PARTS, str(opp.get("shocks", ""))), 1.0, 1.0)
	chassis["launch_grip"] = launch_grip_of(opponent_tires(opp))
	return chassis


## `weight_accel()` for a rival's car: more than 1 with its bumpers stripped or its hardtop off.
func opponent_weight_accel(opp: Dictionary) -> float:
	var spec := _CarFile.load_path(str(opp.get("car_file", "")))
	var stored: Variant = spec.get("chassis", {})
	if typeof(stored) != TYPE_DICTIONARY or (stored as Dictionary).is_empty():
		return 1.0
	var stock := float((stored as Dictionary).get("mass", 1360.0))
	var mass := stock + bumper_mass_delta_kg(spec, bumper_ends(opp.get("bumpers_off", []))) + hardtop_mass_delta_kg(spec, bool(opp.get("hardtop_off", false)))
	return stock / maxf(mass, 1.0)


## Sets a chassis's spring and shock rates and its ride height from the parts on it and
## what condition they are in. Lowering a car lowers its mass center too.
func _put_on_suspension(chassis: Dictionary, springs: Dictionary, shocks: Dictionary, spring_condition: float, shock_condition: float, books: bool = false) -> void:
	var spring_rate := float(springs.get("spring_rate", 1.0))
	var shock_rate := float(shocks.get("shock_rate", 1.0))
	if books:
		spring_rate += book_part_bonus(springs, "spring_rate")
		shock_rate += book_part_bonus(shocks, "shock_rate")
	chassis["spring_rate"] = spring_rate * lerpf(SPRING_WORN_RATE, 1.0, spring_condition)
	chassis["shock_rate"] = shock_rate * lerpf(SHOCK_WORN_RATE, 1.0, shock_condition)
	var lower := float(springs.get("lower_m", 0.0))
	chassis["ride_lower"] = lower
	chassis["cg_height"] = float(chassis.get("cg_height", 0.48)) - lower
	# A gasser's straight axle stands the nose up and its engine sits further back, which puts
	# more of the weight on the rear tires.
	chassis["front_axle_fraction"] = float(chassis.get("front_axle_fraction", 0.46)) + float(springs.get("weight_back", 0.0))
	# Drag shocks let the nose rise freely: their front ones hardly damp as they extend, and
	# the rear ones let the back squat.
	chassis["front_rebound"] = float(shocks.get("front_rebound", 1.0))
	chassis["rear_bump"] = float(shocks.get("rear_bump", 1.0))


## How many times their grip a set of tires gives the drive, for a launch: drag slicks hook up.
static func launch_grip_of(tires: Dictionary) -> float:
	return maxf(float(tires.get("launch_grip", 1.0)), 0.1)


func _grip_of(tires: Dictionary) -> float:
	return maxf(float(tires.get("grip", 3.0)), 1.0)


## How much heavier the active car's wheels make it than the set it came on, in kg as they
## count on the road. Lighter wheels make this negative.
func wheel_mass_delta_kg() -> float:
	var stock := listing_by_id(WHEELS, _stock_part_id(current_car_id, "wheels"))
	var fitted: Dictionary = listing_by_id(WHEELS, equipped_wheel_id)
	if stock.is_empty() or fitted.is_empty():
		return 0.0
	return (float(fitted.get("mass", 0.0)) - float(stock.get("mass", 0.0))) * WHEEL_ROTATING_FACTOR


## The active car's weight against the car as it came, in kg: its wheels' weight and the
## bumpers and hardtop taken off it.
func mass_delta_kg() -> float:
	return wheel_mass_delta_kg() + bumper_mass_delta_kg(car_spec, bumpers_off) + hardtop_mass_delta_kg(car_spec, hardtop_off)


## The active car's chassis for a race, with its wheels' weight, its stripped bumpers and
## its hardtop counted in.
func race_chassis() -> Dictionary:
	var spec: Variant = car_spec.get("chassis", {})
	if typeof(spec) != TYPE_DICTIONARY or (spec as Dictionary).is_empty():
		return {}
	var chassis: Dictionary = (spec as Dictionary).duplicate()
	chassis["mass"] = float(chassis.get("mass", 1360.0)) + mass_delta_kg()
	_put_on_suspension(chassis, slot_part(SLOT_SPRINGS), slot_part(SLOT_SHOCKS), mount_condition("slot:" + SLOT_SPRINGS), mount_condition("slot:" + SLOT_SHOCKS), true)
	chassis["launch_grip"] = launch_grip_of(slot_part(SLOT_TIRES)) if has_tires() else 1.0
	return chassis


## What the car's weight does to the pull in every gear, for the arcade drive, whose
## acceleration does not come from the mass. 1 on the car as it came: heavier wheels make
## it less, lighter wheels and stripped bumpers more.
func weight_accel() -> float:
	var chassis := race_chassis()
	if chassis.is_empty():
		return 1.0
	var mass := float(chassis["mass"])
	return (mass - mass_delta_kg()) / maxf(mass, 1.0)


func wheel_detail(wheel: Dictionary) -> String:
	return "%s the set" % mass_text(float(wheel.get("mass", 0)))


func get_equipped_wheel() -> Dictionary:
	var wheel: Dictionary = listing_by_id(WHEELS, equipped_wheel_id)
	if wheel.is_empty():
		return {}
	return wheel


func get_equipped_gearbox() -> Dictionary:
	if equipped_gearbox_id == NO_GEARBOX_ID:
		return {}
	var stock := get_stock_transmission()
	if equipped_gearbox_id == str(stock.get("id", "")) and not stock.is_empty():
		return stock
	var box: Dictionary = listing_by_id(GEARBOXES, equipped_gearbox_id)
	if box.is_empty():
		if not stock.is_empty():
			return stock
		box = listing_by_id(GEARBOXES, DEFAULT_GEARBOX_ID)
	return box


func get_effective_vmax_kmh() -> float:
	var top := float(get_equipped_gearbox().get("top_speed", 1.0))
	return vmax_kmh * top * float(slot_part(SLOT_DIFFERENTIAL).get("top_speed", 1.0))


## Pull of the rear end against the stock gears. A shorter rear end pulls harder.
func final_drive_accel() -> float:
	return float(slot_part(SLOT_DIFFERENTIAL).get("accel", 1.0))


## How much louder the exhaust is than stock, in dB. Open headers or an open pipe count
## `OPEN_EXHAUST_DB`; the two sides of a dual exhaust are averaged.
func exhaust_volume_db() -> float:
	if not has_active_car():
		return 0.0
	if exhaust_in_one():
		return float(slot_part(SLOT_MANIFOLD).get("loud_db", 0.0))
	if slot_part(SLOT_EXHAUST).is_empty():
		return OPEN_EXHAUST_DB
	var spots := muffler_slots()
	var total := 0.0
	for spot in spots:
		var muffler := slot_part(spot)
		total += OPEN_EXHAUST_DB if muffler.is_empty() else float(muffler.get("loud_db", 0.0))
	return total / float(spots.size())


func gearbox_ratio_text(box: Dictionary) -> String:
	var ratios: Variant = box.get("ratios", [])
	if typeof(ratios) != TYPE_ARRAY:
		return ""
	var bits: Array[String] = []
	for ratio: Variant in ratios:
		bits.append("%.2f" % float(ratio))
	return " · ".join(bits)


func refresh_car_stats() -> void:
	if not has_active_car():
		car_name = "No car"
		return
	var model := car_model_id(current_car_id)
	var car: Dictionary = listing_by_id(USED_CARS, model)
	if car.is_empty():
		car = listing_by_id(USED_CARS, DEFAULT_CAR_ID)
	car_name = str(car.get("name", car_name))
	if not has_engine():
		vmax_kmh = 0.0
		engine_power_hp = 0.0
		return
	var engine := get_equipped_engine()
	if not engine.is_empty() and model == DEFAULT_CAR_ID:
		car_name = str(car_spec.get("name", car_name))
	var perf := _performance_of(model, equipped_engine_id, engine_tune, equipped_gearbox_id, equipped_wheel_id, equipped_part_ids, slot_part_ids)
	vmax_kmh = float(perf["vmax"])
	engine_power_hp = float(perf["hp"])


## Horsepower in x and top speed in km/h in y, for any owned car. Top speed is after the
## gearbox and the rear end, the same figure the parts board shows.
func owned_car_performance(instance_id: String) -> Vector2:
	if instance_id == current_car_id and has_active_car():
		var live := _performance_of(car_model_id(current_car_id), equipped_engine_id, engine_tune, equipped_gearbox_id, equipped_wheel_id, equipped_part_ids, slot_part_ids)
		return Vector2(float(live["hp"]), float(live["top"]))
	var stored: Variant = car_records.get(instance_id, null)
	if typeof(stored) != TYPE_DICTIONARY:
		return Vector2.ZERO
	var rec: Dictionary = stored
	var perf := _performance_of(
		str(rec.get("model_id", car_model_id(instance_id))),
		str(rec.get("engine_id", NO_ENGINE_ID)),
		clampi(int(rec.get("engine_tune", ENGINE_TUNE_DEFAULT)), ENGINE_TUNE_MIN, ENGINE_TUNE_MAX),
		str(rec.get("gearbox_id", DEFAULT_GEARBOX_ID)),
		str(rec.get("wheel_id", "")),
		_string_array(rec.get("part_ids", [])),
		_slots_from(rec.get("slot_parts", null)),
	)
	return Vector2(float(perf["hp"]), float(perf["top"]))


## Body paint, then the cove or accent paint when that zone is its own color.
func owned_car_paints(instance_id: String) -> Array[Color]:
	var body := _owned_body_color(instance_id)
	var accent := _owned_accent_color(instance_id, body)
	var paints: Array[Color] = [body]
	if accent.a > 0.0 and not accent.is_equal_approx(body):
		paints.append(accent)
	return paints


func _owned_body_color(instance_id: String) -> Color:
	if instance_id == current_car_id and has_active_car():
		return car_color
	var stored: Variant = car_records.get(instance_id, null)
	if typeof(stored) == TYPE_DICTIONARY:
		var paint: Variant = (stored as Dictionary).get("color", null)
		if paint is Color:
			return paint
	return _listed_color(car_model_id(instance_id))


func _owned_cove_color(instance_id: String) -> Color:
	if instance_id == current_car_id and has_active_car():
		return car_cove_color
	var stored: Variant = car_records.get(instance_id, null)
	if typeof(stored) == TYPE_DICTIONARY:
		var paint: Variant = (stored as Dictionary).get("cove_color", null)
		if paint is Color:
			return paint
	return NO_COVE_PAINT


## The cove or accent color, or a transparent color when the car has neither. An unpainted
## cove follows the body, so it does not count as a second color.
func _owned_accent_color(instance_id: String, body: Color) -> Color:
	var spec := _CarFile.load_path(car_file_path(car_model_id(instance_id)))
	var model: Variant = spec.get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return Color(0, 0, 0, 0)
	var block: Dictionary = model
	var painted := _owned_cove_color(instance_id)
	if block.has("accent"):
		var zone: Variant = block.get("accent", {})
		var stock := body
		if typeof(zone) == TYPE_DICTIONARY and (zone as Dictionary).get("color", null) is Color:
			stock = (zone as Dictionary)["color"]
		return painted if painted.a > 0.0 else stock
	if block.has("cove"):
		return painted if painted.a > 0.0 else body
	return Color(0, 0, 0, 0)


## "hp" and "vmax" are the engine figures. "top" is top speed after the gearbox and the rear end.
func _performance_of(model_id: String, engine_id: String, tune: int, gearbox_id: String, wheel_id: String, part_ids: Array[String], slots: Dictionary) -> Dictionary:
	var none := {"hp": 0.0, "vmax": 0.0, "top": 0.0}
	if engine_id == NO_ENGINE_ID:
		return none
	var car: Dictionary = listing_by_id(USED_CARS, model_id)
	if car.is_empty():
		car = listing_by_id(USED_CARS, DEFAULT_CAR_ID)
	var hp := float(car.get("hp", 280.0))
	var vmax := float(car.get("vmax", 220.0))
	var engine := _engine_for(model_id, engine_id)
	if not engine.is_empty():
		hp = float(engine.get("hp", hp))
		vmax = float(engine.get("vmax", vmax))
	var sweet := 6 if engine_id.is_empty() else engine_sweet_tune(engine_id)
	var tune_scale := engine_tune_scale(tune, sweet)
	hp *= tune_scale
	vmax *= tune_scale
	for part_id: String in part_ids:
		var bolt_on := listing_by_id(PARTS, part_id)
		hp += float(bolt_on.get("hp", 0.0))
		vmax += float(bolt_on.get("vmax", 0.0))
	# Each muffler of a dual exhaust does half the work, and each carburetor of a
	# multi-carb intake its share.
	var carbs := _carb_ids(slots)
	var carb_share := 1.0 / float(maxi(carbs.size(), 1))
	var dual := bool(listing_by_id(PARTS, str(slots.get(SLOT_EXHAUST, NO_PART_ID))).get("dual", false))
	var muffler_share := 0.5 if dual else 1.0
	for slot: String in _slots_in_use(engine_id, slots):
		var share := 1.0
		if spot_kind(slot) == SLOT_MUFFLER:
			share = muffler_share
		elif spot_kind(slot) == SLOT_CARB:
			share = carb_share
		var part := listing_by_id(PARTS, str(slots.get(slot, NO_PART_ID)))
		hp += float(part.get("hp", 0.0)) * share
		vmax += float(part.get("vmax", 0.0)) * share
	var flow := _carb_flow(engine, slots)
	hp *= flow
	vmax *= flow
	var gearbox := _gearbox_for(model_id, gearbox_id)
	var wheel := listing_by_id(WHEELS, wheel_id)
	hp += _book_bonus_for("hp", engine, gearbox, wheel, part_ids, slots, engine_id)
	vmax += _book_bonus_for("vmax", engine, gearbox, wheel, part_ids, slots, engine_id)
	var diff := listing_by_id(PARTS, str(slots.get(SLOT_DIFFERENTIAL, NO_PART_ID)))
	var top := vmax * float(gearbox.get("top_speed", 1.0)) * float(diff.get("top_speed", 1.0))
	return {"hp": hp, "vmax": vmax, "top": top}


func _engine_for(model_id: String, engine_id: String) -> Dictionary:
	if engine_id == NO_ENGINE_ID:
		return {}
	var engine: Dictionary = listing_by_id(ENGINES, engine_id)
	if not engine.is_empty():
		return engine
	var stock: Variant = _CarFile.load_path(car_file_path(model_id)).get("engine", {})
	return stock if typeof(stock) == TYPE_DICTIONARY else {}


func _gearbox_for(model_id: String, gearbox_id: String) -> Dictionary:
	if gearbox_id == NO_GEARBOX_ID:
		return {}
	var stock: Variant = _CarFile.load_path(car_file_path(model_id)).get("transmission", {})
	var stock_box: Dictionary = stock if typeof(stock) == TYPE_DICTIONARY else {}
	if gearbox_id == str(stock_box.get("id", "")) and not stock_box.is_empty():
		return stock_box
	var box: Dictionary = listing_by_id(GEARBOXES, gearbox_id)
	if box.is_empty():
		if not stock_box.is_empty():
			return stock_box
		return listing_by_id(GEARBOXES, DEFAULT_GEARBOX_ID)
	return box


func _carb_ids(slots: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var intake := listing_by_id(PARTS, str(slots.get(SLOT_INTAKE, NO_PART_ID)))
	if intake.is_empty():
		return out
	for i in clampi(int(intake.get("carbs", 1)), 1, CARB_SLOTS.size()):
		out.append(CARB_SLOTS[i])
	return out


## Power the carburetors in `slots` leave `engine`: 1 when they flow about what it wants,
## less when they are too small to feed it or so big they bog it. An intake with a barrel to
## each cylinder gives the engine only the share `cfm_used` of what they flow: a cylinder
## draws through its own barrel a quarter of the time.
func _carb_flow(engine: Dictionary, slots: Dictionary) -> float:
	var cfm := 0.0
	for slot: String in _carb_ids(slots):
		cfm += float(listing_by_id(PARTS, str(slots.get(slot, NO_PART_ID))).get("cfm", 0.0))
	cfm *= float(listing_by_id(PARTS, str(slots.get(SLOT_INTAKE, NO_PART_ID))).get("cfm_used", 1.0))
	if cfm <= 0.0:
		return 1.0
	var ratio := cfm / (float(_built_cid(engine, slots)) * CFM_PER_CID)
	if ratio < CARB_STARVED:
		return maxf(1.0 - 0.8 * (CARB_STARVED - ratio), 0.5)
	if ratio > CARB_BOGGED:
		return maxf(1.0 - 0.08 * (ratio - CARB_BOGGED), 0.9)
	return 1.0


## Slots in use on a car with `engine_id` and `slots`, matching `active_slots()` for the
## car in the bay.
func _slots_in_use(engine_id: String, slots: Dictionary) -> Array[String]:
	var has_eng := engine_id != NO_ENGINE_ID
	var dual := bool(listing_by_id(PARTS, str(slots.get(SLOT_EXHAUST, NO_PART_ID))).get("dual", false))
	var family := engine_family(listing_by_id(ENGINES, engine_id))
	var in_one := _family_exhaust_in_one(family)
	var out: Array[String] = []
	for slot: String in UNDER_CAR_SLOTS:
		if slot == SLOT_MUFFLER_LEFT and not dual:
			continue
		if in_one and EXHAUST_SLOTS.has(slot):
			continue
		if slot == SLOT_MANIFOLD and not has_eng:
			continue
		out.append(slot)
	out.append(SLOT_TIRES)
	if not has_eng:
		return out
	var carbs := _carb_ids(slots)
	var stacks := intake_has_stacks(listing_by_id(PARTS, str(slots.get(SLOT_INTAKE, NO_PART_ID))))
	for slot: String in HOOD_SLOTS:
		if not family_has_slot(family, slot) or (stacks and slot == SLOT_AIR_CLEANER):
			continue
		if not CARB_SLOTS.has(slot) or carbs.has(slot) or (slot == SLOT_CARB and carbs.is_empty()):
			out.append(slot)
	return out


func set_engine_tune(step: int) -> void:
	engine_tune = clampi(step, ENGINE_TUNE_MIN, ENGINE_TUNE_MAX)
	_sync_record_from_active()
	refresh_car_stats()


## Heat from a finished race. Returns how many steps the timing actually moved.
func drift_engine_tune_after_race() -> int:
	var before := engine_tune
	var roll := randf()
	var delta := 0
	# Better ignition holds its timing better.
	var steady := float(slot_part(SLOT_DISTRIBUTOR).get("drift", 1.0))
	if roll < ENGINE_TUNE_DRIFT_DOWN * steady:
		delta = -1
	elif roll < (ENGINE_TUNE_DRIFT_DOWN + ENGINE_TUNE_DRIFT_UP) * steady:
		delta = 1
	set_engine_tune(before + delta)
	return engine_tune - before


## Timing step where this engine makes its rated power. Stable for a given engine id.
func engine_sweet_tune(engine_id: String = "") -> int:
	var id := equipped_engine_id if engine_id.is_empty() else engine_id
	if id.is_empty():
		return 6
	return 2 + absi(id.hash()) % 7


## 1 at the sweet spot, down to 0.68 several steps away.
func engine_tune_scale(tune: int, sweet: int) -> float:
	var t := clampf(float(absi(tune - sweet)) / 5.0, 0.0, 1.0)
	return lerpf(1.0, 0.68, t * t)


func buy_part(part_id: String, index: int = 0) -> String:
	return buy_newspaper_copy("part", part_id, index)


## Copies of a part that are owned, on a car or not.
func part_count(part_id: String) -> int:
	return owned_part_ids.count(part_id)


## Copies of a part that are owned and on no car.
func spare_count(part_id: String) -> int:
	return free_spare_count("part", part_id)


# --- Condition and selling --------------------------------------------------------


## What is fitted to the active car, by mount: "engine", "transmission", "wheels",
## "slot:<slot>" and "bolt:<part id>", each as [kind, id].
func _active_mounts() -> Dictionary:
	var out := {}
	if has_engine():
		out["engine"] = ["engine", equipped_engine_id]
	if not equipped_gearbox_id.is_empty() and equipped_gearbox_id != NO_GEARBOX_ID:
		out["transmission"] = ["transmission", equipped_gearbox_id]
	if not equipped_wheel_id.is_empty() and equipped_wheel_id != NO_WHEEL_ID:
		out["wheels"] = ["wheels", equipped_wheel_id]
	for slot in ALL_SLOTS:
		var part_id := str(slot_part_ids.get(slot, NO_PART_ID))
		if part_id != NO_PART_ID and not part_id.is_empty():
			out["slot:" + slot] = ["part", part_id]
	for part_id in equipped_part_ids:
		out["bolt:" + part_id] = ["part", part_id]
	return out


## Brings a car record's conditions up to what is fitted now. What came off goes to the
## spares pool with its wear; what went on comes out of the pool (its best copy), or is
## new. A car with no conditions yet came used, so all it has is used.
func _settle_conditions(rec: Dictionary) -> void:
	var used := not rec.has("conditions")
	var old: Dictionary = rec.get("conditions", {})
	var mounts := _active_mounts()
	var now := {}
	for mount: String in old.keys():
		var entry: Dictionary = old[mount]
		var fitted: Variant = mounts.get(mount, null)
		if fitted == null or str(fitted[1]) != str(entry.get("id", "")):
			_push_spare_condition(str(entry.get("kind", "")), str(entry.get("id", "")), float(entry.get("c", 1.0)))
	for mount: String in mounts.keys():
		var kind := str(mounts[mount][0])
		var id := str(mounts[mount][1])
		var entry: Variant = old.get(mount, null)
		if entry is Dictionary and str((entry as Dictionary).get("id", "")) == id:
			now[mount] = entry
			continue
		var c := randf_range(CONDITION_USED_MIN, CONDITION_USED_MAX) if used else _pop_spare_condition(kind, id)
		now[mount] = {"kind": kind, "id": id, "c": c}
	rec["conditions"] = now


func _condition_key(kind: String, id: String) -> String:
	return "%s:%s" % [kind, id]


func _push_spare_condition(kind: String, id: String, c: float) -> void:
	if kind.is_empty() or id.is_empty():
		return
	var key := _condition_key(kind, id)
	var pool: Array = spare_conditions.get(key, [])
	pool.append(clampf(c, CONDITION_FLOOR, 1.0))
	spare_conditions[key] = pool


## The best spare copy's condition, taken out of the pool; new when there is none.
func _pop_spare_condition(kind: String, id: String) -> float:
	var key := _condition_key(kind, id)
	var pool: Array = spare_conditions.get(key, [])
	if pool.is_empty():
		return 1.0
	pool.sort()
	var c := float(pool.pop_back())
	spare_conditions[key] = pool
	return c


## Everything fitted to a car is an owned copy: what a car comes with, and what saves
## from when stock parts did not run out, or two cars shared one engine, are missing.
func _own_fitted_parts() -> void:
	var fitted := {}
	for stored: Variant in car_records.values():
		if typeof(stored) != TYPE_DICTIONARY:
			continue
		for mount: Array in _record_mounts(stored):
			fitted[mount] = int(fitted.get(mount, 0)) + 1
	for mount: Array in fitted.keys():
		var owned := _owned_list(mount[0])
		while owned.count(mount[1]) < int(fitted[mount]):
			owned.append(mount[1])


## Owned copies that are on no car.
func free_spare_count(kind: String, id: String) -> int:
	var owned := 0
	var key := ""
	match kind:
		"part":
			owned = owned_part_ids.count(id)
		"engine":
			owned = owned_engine_ids.count(id)
			key = "engine_id"
		"transmission":
			owned = owned_gearbox_ids.count(id)
			key = "gearbox_id"
		"wheels":
			owned = owned_wheel_ids.count(id)
			key = "wheel_id"
	var mounted := 0
	for raw_id: String in car_records.keys():
		var stored: Variant = car_records[raw_id]
		if typeof(stored) != TYPE_DICTIONARY:
			continue
		var rec: Dictionary = stored
		if kind == "part":
			var slots: Variant = rec.get("slot_parts", {})
			if typeof(slots) == TYPE_DICTIONARY:
				mounted += (slots as Dictionary).values().count(id)
			mounted += _string_array(rec.get("part_ids", [])).count(id)
		elif str(rec.get(key, "")) == id:
			mounted += 1
	if kind == "part":
		for sets: Array in spare_wheel_tires.values():
			for tires: Dictionary in sets:
				if str(tires.get("id", "")) == id:
					mounted += 1
	return maxi(owned - mounted, 0)


## Keeps one condition in the pool for each spare that is on no car: dropping the most
## worn when there are too many (sold, blown), adding new ones for parts just bought.
func _trim_spare_conditions() -> void:
	var lists := {"part": PARTS, "engine": ENGINES, "transmission": GEARBOXES, "wheels": WHEELS}
	var kept := {}
	for kind: String in lists.keys():
		for item: Dictionary in lists[kind]:
			var id := str(item.get("id", ""))
			var key := _condition_key(kind, id)
			var pool: Array = spare_conditions.get(key, [])
			var target := free_spare_count(kind, id)
			pool.sort()
			while pool.size() > target:
				pool.pop_front()
			while pool.size() < target:
				pool.append(1.0)
			if not pool.is_empty():
				kept[key] = pool
	spare_conditions = kept


## Conditions of the spare copies on no car, best first.
func spare_condition_list(kind: String, id: String) -> Array[float]:
	var out: Array[float] = []
	for c: float in spare_conditions.get(_condition_key(kind, id), []):
		out.append(float(c))
	out.sort()
	out.reverse()
	return out


## Condition of what is fitted at `mount` on the active car (see `_active_mounts()`).
func mount_condition(mount: String) -> float:
	var rec: Variant = car_records.get(current_car_id, null)
	if typeof(rec) != TYPE_DICTIONARY:
		return 1.0
	var conditions: Variant = (rec as Dictionary).get("conditions", {})
	if typeof(conditions) != TYPE_DICTIONARY:
		return 1.0
	var entry: Variant = (conditions as Dictionary).get(mount, null)
	return float((entry as Dictionary).get("c", 1.0)) if entry is Dictionary else 1.0


## Everything on the active car wears a little in a race.
func wear_parts_after_race() -> void:
	_sync_record_from_active()
	var rec: Dictionary = car_records.get(current_car_id, {})
	var conditions: Dictionary = rec.get("conditions", {})
	for mount: String in conditions.keys():
		var entry: Dictionary = conditions[mount]
		entry["c"] = maxf(float(entry.get("c", 1.0)) - randf_range(CONDITION_WEAR_MIN, CONDITION_WEAR_MAX), CONDITION_FLOOR)


## A race's crashes wear everything on the active car, by how close they came to totaling
## it (0 to 1). Each part takes between half and all of the most it can lose.
func wear_parts_from_crashes(damage: float) -> void:
	if damage <= 0.0:
		return
	_sync_record_from_active()
	var rec: Dictionary = car_records.get(current_car_id, {})
	var conditions: Dictionary = rec.get("conditions", {})
	for mount: String in conditions.keys():
		var entry: Dictionary = conditions[mount]
		var wear := damage * CRASH_WEAR_MAX * randf_range(0.5, 1.0)
		entry["c"] = maxf(float(entry.get("c", 1.0)) - wear, CONDITION_FLOOR)


## The register entry for an id of a garage parts-list kind.
func listing_for(kind: String, id: String) -> Dictionary:
	match kind:
		"engine":
			return listing_by_id(ENGINES, id)
		"transmission":
			return listing_by_id(GEARBOXES, id)
		"wheels":
			return listing_by_id(WHEELS, id)
	return listing_by_id(PARTS, id)


## Why a spare cannot be sold, or "" when it can. Only copies on no car sell.
func sell_trouble(kind: String, id: String) -> String:
	var item := listing_for(kind, id)
	if item.is_empty():
		return "Nobody knows what that is."
	if int(item.get("price", 0)) <= 0:
		return "Nobody would pay for that."
	if free_spare_count(kind, id) <= 0:
		return "It is on one of your cars."
	return ""


## A buyer's offer for the most worn spare copy, in dollars: between `SELL_OFFER_MIN`
## and `SELL_OFFER_MAX` of what that copy is worth in its condition, likelier high the
## better its condition, and never the same as the last offer for it.
func sell_offer(kind: String, id: String) -> int:
	var price := int(listing_for(kind, id).get("price", 0))
	if kind == "wheels":
		price += int(tires_sold_with_wheels(id).get("price", 0))
	var list := spare_condition_list(kind, id)
	var c := list[list.size() - 1] if not list.is_empty() else 1.0
	price = condition_price(price, c)
	var key := _condition_key(kind, id)
	var last := int(_last_offers.get(key, -1))
	var offer := last
	for _try in 20:
		var x := pow(randf(), lerpf(3.0, 0.4, c))
		offer = roundi(float(price) * lerpf(SELL_OFFER_MIN, SELL_OFFER_MAX, x))
		if offer != last:
			break
	_last_offers[key] = offer
	return offer


## Sells the most worn spare copy for `offer`.
func sell_spare(kind: String, id: String, offer: int) -> String:
	var err := sell_trouble(kind, id)
	if not err.is_empty():
		return err
	if kind == "wheels" and not tires_sold_with_wheels(id).is_empty():
		owned_part_ids.erase(str(_pop_spare_wheel_tires(id).get("id", "")))
	_owned_list(kind).erase(id)
	var key := _condition_key(kind, id)
	var pool: Array = spare_conditions.get(key, [])
	if not pool.is_empty():
		pool.sort()
		pool.pop_front()
		spare_conditions[key] = pool
	_last_offers.erase(key)
	money += maxi(offer, 0)
	_sync_record_from_active()
	return ""


## The list holding the owned copies of a kind, one entry for each copy.
func _owned_list(kind: String) -> Array[String]:
	match kind:
		"engine":
			return owned_engine_ids
		"transmission":
			return owned_gearbox_ids
		"wheels":
			return owned_wheel_ids
	return owned_part_ids


## Takes the condition of what another car had at `mount` into the spares pool, when a
## part comes off that car to go on the active one.
func _release_condition(rec: Dictionary, mount: String) -> void:
	var conditions: Variant = rec.get("conditions", null)
	if typeof(conditions) != TYPE_DICTIONARY or not (conditions as Dictionary).has(mount):
		return
	var entry: Dictionary = conditions[mount]
	_push_spare_condition(str(entry.get("kind", "")), str(entry.get("id", "")), float(entry.get("c", 1.0)))
	(conditions as Dictionary).erase(mount)


func _mount_conditions_from(value: Variant) -> Dictionary:
	var out := {}
	if typeof(value) != TYPE_DICTIONARY:
		return out
	for mount: String in (value as Dictionary).keys():
		var entry: Variant = value[mount]
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		out[str(mount)] = {
			"kind": str(entry.get("kind", "")),
			"id": str(entry.get("id", "")),
			"c": clampf(float(entry.get("c", 1.0)), CONDITION_FLOOR, 1.0),
		}
	return out


func _conditions_pool_from(value: Variant) -> Dictionary:
	var out := {}
	if typeof(value) != TYPE_DICTIONARY:
		return out
	for key: String in (value as Dictionary).keys():
		var pool: Array = []
		if typeof(value[key]) == TYPE_ARRAY:
			for c: Variant in value[key]:
				pool.append(clampf(float(c), CONDITION_FLOOR, 1.0))
		out[str(key)] = pool
	return out


func equip_part(part_id: String) -> String:
	if not part_slot(part_id).is_empty():
		return fit_slot_part(part_id)
	if is_part_equipped(part_id):
		return "Already on the car."
	if spare_count(part_id) <= 0:
		return "That part is not in spare parts."
	equipped_part_ids.append(part_id)
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## A bought gearbox goes to spare parts. It is fitted under the car (`fit_gearbox`).
func buy_gearbox(gearbox_id: String, index: int = 0) -> String:
	return buy_newspaper_copy("transmission", gearbox_id, index)


## Owned gearboxes that are in no car, in register order.
func spare_gearboxes() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for box in GEARBOXES:
		var box_id := str(box.get("id", ""))
		if free_spare_count("transmission", box_id) > 0:
			out.append(box)
	return out


## Where a click takes a bolt at `turns`: one out of its hole threads in and runs down to
## `BOLT_THREADED`, a loose one tightens a turn, a tight one loosens back to a turn, and
## one that was being loosened comes out. `loosening` is whether the last click on it
## loosened it.
static func next_bolt_turns(turns: int, loosening: bool) -> int:
	if turns <= 0:
		return BOLT_THREADED
	if loosening or turns >= GEARBOX_BOLT_TIGHT:
		return 1 if turns > 1 else 0
	return turns + 1


## Turns one bellhousing bolt to `turns` (0 takes it out, `GEARBOX_BOLT_TIGHT` seats it).
func set_gearbox_bolt(index: int, turns: int) -> void:
	if index < 0 or index >= gearbox_bolts.size() or not has_gearbox():
		return
	gearbox_bolts[index] = clampi(turns, 0, GEARBOX_BOLT_TIGHT)
	_sync_record_from_active()


## Drops the gearbox out of the active car into spare parts. Both bolts must be out.
func remove_gearbox() -> String:
	if not has_gearbox():
		return "There is no transmission in the car."
	for turns in gearbox_bolts:
		if turns > 0:
			return "Take both bolts out first."
	equipped_gearbox_id = NO_GEARBOX_ID
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Raises a spare gearbox into the empty bellhousing. Its bolts start in, but loose.
func fit_gearbox(gearbox_id: String) -> String:
	if not has_active_car():
		return "There is no car in the garage."
	if has_gearbox():
		return "Take the old transmission out first."
	if free_spare_count("transmission", gearbox_id) <= 0 or listing_by_id(GEARBOXES, gearbox_id).is_empty():
		return "That gearbox is not in spare parts."
	var trouble := gearbox_fit_trouble(listing_by_id(GEARBOXES, gearbox_id))
	if not trouble.is_empty():
		return trouble
	equipped_gearbox_id = gearbox_id
	gearbox_bolts.clear()
	for i in GEARBOX_BOLT_COUNT:
		gearbox_bolts.append(1)
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Under-car slot a part fits, or "" for a plain bolt-on.
func part_slot(part_id: String) -> String:
	return str(listing_by_id(PARTS, part_id).get("slot", ""))


## The kind of part `slot` takes: the left muffler slot takes mufflers, and all the
## carburetor slots take carburetors.
func spot_kind(slot: String) -> String:
	if slot == SLOT_MUFFLER_LEFT:
		return SLOT_MUFFLER
	if CARB_SLOTS.has(slot):
		return SLOT_CARB
	return slot


## Whether a part kind goes on under the hood rather than under the car.
func is_hood_kind(kind: String) -> bool:
	return HOOD_SLOTS.has(kind)


func has_dual_exhaust() -> bool:
	return bool(slot_part(SLOT_EXHAUST).get("dual", false))


## The muffler slots the exhaust has: one, or two for a dual exhaust.
func muffler_slots() -> Array[String]:
	if has_dual_exhaust():
		return [SLOT_MUFFLER, SLOT_MUFFLER_LEFT]
	return [SLOT_MUFFLER]


## Slots in use on the active car. The left muffler is there only behind a dual exhaust,
## the manifolds and hood slots only with an engine in, and only as many carburetors as
## the intake takes.
func active_slots() -> Array[String]:
	var in_one := exhaust_in_one()
	var out: Array[String] = []
	for slot in UNDER_CAR_SLOTS:
		if slot == SLOT_MUFFLER_LEFT and not has_dual_exhaust():
			continue
		if in_one and EXHAUST_SLOTS.has(slot):
			continue
		if slot == SLOT_MANIFOLD and not has_engine():
			continue
		out.append(slot)
	out.append(SLOT_TIRES)
	if not has_engine():
		return out
	var carbs := carb_slots()
	var family := engine_family(get_equipped_engine())
	var stacks := intake_has_stacks(slot_part(SLOT_INTAKE))
	for slot in HOOD_SLOTS:
		if not family_has_slot(family, slot) or (stacks and slot == SLOT_AIR_CLEANER):
			continue
		if not CARB_SLOTS.has(slot) or carbs.has(slot) or (slot == SLOT_CARB and carbs.is_empty()):
			out.append(slot)
	return out


## The part in `slot` on the active car, or {} when the slot is empty.
func slot_part(slot: String) -> Dictionary:
	return listing_by_id(PARTS, str(slot_part_ids.get(slot, NO_PART_ID)))


## Owned parts that could go in `slot` now, in register order. Stock parts never run out.
func spare_slot_parts(slot: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var kind := spot_kind(slot)
	var fitted := str(slot_part_ids.get(slot, NO_PART_ID))
	for part in PARTS:
		var part_id := str(part.get("id", ""))
		if str(part.get("slot", "")) != kind or part_id == fitted or not owns_part(part_id):
			continue
		if spare_count(part_id) > 0:
			out.append(part)
	return out


## Whom a part, engine or gearbox fits, for ads and lists: its engine family or make,
## or "" for one that fits anything.
func fits_text(item: Dictionary) -> String:
	var family := engine_family(item)
	if not family.is_empty():
		return family_name(family)
	return str(item.get("make", ""))


## The description under a name in the newspaper and at Royal Rods, without wear.
## A transmission adds its ratios on a second line.
func listing_detail(kind: String, item: Dictionary) -> String:
	match kind:
		"engine":
			return "%s · %.0f hp" % [fits_text(item), float(item.get("hp", 0.0))]
		"transmission":
			var ratios: Variant = item.get("ratios", [])
			var gear_count := 0
			if typeof(ratios) == TYPE_ARRAY:
				gear_count = (ratios as Array).size()
			var shift := "automatic" if bool(item.get("automatic", false)) else "manual"
			var top_pct := int(round(float(item.get("top_speed", 1.0)) * 100.0))
			return "%s · %d gears · %s · top speed %d%%\nRatios  %s" % [fits_text(item), gear_count, shift, top_pct, gearbox_ratio_text(item)]
		"wheels":
			return wheel_detail(item) + ", no tires"
		_:
			return part_detail(item)


## One line on what a part does, for ads and lists, ending with whom it fits.
func part_detail(part: Dictionary) -> String:
	var fits := fits_text(part)
	if bool(part.get("mounts", false)):
		return "puts a %s in any front-engine car" % fits
	var detail := _part_stats_text(part)
	if part.has("cooling") and not bool(part.get("stock", false)):
		fits += " with the %s fan housing" % str(part["cooling"])
	return detail if fits.is_empty() else "%s   for %s" % [detail, fits]


func _part_stats_text(part: Dictionary) -> String:
	if part.has("spring_rate"):
		var spring_rate := float(part["spring_rate"]) + book_part_bonus(part, "spring_rate")
		var lower_cm := roundi(float(part.get("lower_m", 0.0)) * 100.0)
		var stiffer := "stock rate" if is_equal_approx(spring_rate, 1.0) else "%d%% stiffer" % roundi((spring_rate - 1.0) * 100.0)
		if lower_cm < 0:
			return "%s   raises %s" % [stiffer, short_length_text(-lower_cm)]
		return "%s   lowers %s" % [stiffer, short_length_text(lower_cm)] if lower_cm > 0 else stiffer
	if part.has("shock_rate"):
		var shock_rate := float(part["shock_rate"]) + book_part_bonus(part, "shock_rate")
		var damping := "stock damping" if is_equal_approx(shock_rate, 1.0) else "%d%% more damping" % roundi((shock_rate - 1.0) * 100.0)
		return "%s   nose rises freely" % damping if float(part.get("front_rebound", 1.0)) < 1.0 else damping
	if part.has("accel"):
		return "%d%% more pull · %d%% top speed" % [
			roundi((float(part.get("accel", 1.0)) - 1.0) * 100.0),
			roundi(float(part.get("top_speed", 1.0)) * 100.0),
		]
	var bits: Array[String] = [
		"Grip %d" % roundi(float(part.get("grip", 0)) + book_part_bonus(part, "grip"))
		if part.has("grip")
		else "+%d hp" % roundi(float(part.get("hp", 0)) + book_part_bonus(part, "hp"))
	]
	if str(part.get("slot", "")) == SLOT_COVERS:
		return "looks only"
	if part.has("cid"):
		bits.append("%d cu. in." % int(part["cid"]))
	if float(part.get("launch_grip", 1.0)) > 1.0:
		bits.append("hooks up off the line")
	var vmax := int(part.get("vmax", 0))
	if vmax != 0:
		bits.append(speed_change_text(vmax))
	if part.has("cfm"):
		bits.append("%d cfm" % int(part.get("cfm", 0)))
	var carbs := int(part.get("carbs", 0))
	if carbs > 1:
		bits.append("%d %s" % [carbs, {4: "four-barrels", 2: "two-barrels", 1: "one-barrels"}.get(int(part.get("barrels", 4)), "carburetors")])
	if float(part.get("drift", 1.0)) < 1.0:
		bits.append("holds its timing")
	var loud := float(part.get("loud_db", 0.0))
	if loud >= 3.0:
		bits.append("loud")
	elif loud > 0.0:
		bits.append("a little louder")
	return "   ".join(bits)


## Swaps a spare part into a slot under the active car (its own slot unless `slot` is
## given). What was there goes to spare parts. A single exhaust has no left muffler, so
## fitting one sends that muffler to spare parts too.
func fit_slot_part(part_id: String, slot: String = "") -> String:
	if not has_active_car():
		return "There is no car in the garage."
	var kind := part_slot(part_id)
	if kind.is_empty():
		return "That part does not go under the car."
	if is_hood_kind(kind) and not slot_from_below(kind, engine_family(listing_by_id(PARTS, part_id))):
		return "That part goes on under the hood."
	if slot.is_empty():
		slot = kind
	if spot_kind(slot) != kind:
		return "That part does not go there."
	if not owns_part(part_id):
		return "That part is not in spare parts."
	if str(slot_part_ids.get(slot, NO_PART_ID)) == part_id:
		return "Already on the car."
	if kind == SLOT_MANIFOLD and not has_engine():
		return "Put an engine in first."
	if kind == SLOT_TIRES:
		return "Tires go on wheels at the tire machine."
	if kind == SLOT_MUFFLER and slot_part(SLOT_EXHAUST).is_empty() and not exhaust_in_one():
		return "Put an exhaust on first."
	if slot == SLOT_MUFFLER_LEFT and not has_dual_exhaust():
		return "Only a dual exhaust has a second muffler."
	var part := listing_by_id(PARTS, part_id)
	if spare_count(part_id) <= 0:
		return "That part is on a car, not in spare parts."
	var trouble := part_fit_trouble(part)
	if trouble.is_empty() and HOOD_SLOTS_FROM_BELOW.has(slot) and slot_part(slot).is_empty():
		trouble = hood_spot_trouble(slot)
	if not trouble.is_empty():
		return trouble
	slot_part_ids[slot] = part_id
	if slot == SLOT_EXHAUST and not bool(part.get("dual", false)):
		slot_part_ids[SLOT_MUFFLER_LEFT] = NO_PART_ID
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Takes the exhaust or a muffler off into spare parts. With the exhaust off the headers
## are open, and the mufflers come off with it; with a muffler off its pipe ends open.
func remove_slot_part(slot: String) -> String:
	if not has_active_car():
		return "There is no car in the garage."
	if slot == SLOT_TIRES:
		return "Tires come off wheels at the tire machine."
	if not REMOVABLE_SLOTS.has(slot) or HOOD_SLOTS.has(slot):
		return "That has to stay on the car."
	if slot_part(slot).is_empty():
		return "There is nothing there to take off."
	slot_part_ids[slot] = NO_PART_ID
	if slot == SLOT_EXHAUST:
		slot_part_ids[SLOT_MUFFLER] = NO_PART_ID
		slot_part_ids[SLOT_MUFFLER_LEFT] = NO_PART_ID
	_sync_record_from_active()
	refresh_car_stats()
	return ""


func buy_or_equip_engine(engine_id: String) -> String:
	return _buy_or_equip(ENGINES, owned_engine_ids, engine_id, "engine")


func buy_or_equip_wheel(wheel_id: String) -> String:
	return _buy_or_equip(WHEELS, owned_wheel_ids, wheel_id, "wheel")


## What the tires on a set of wheels are called, for the lists: the set on the car, or else
## the next spare set of them to come off the shelf.
func wheel_tires_text(wheel_id: String) -> String:
	var tires := slot_part(SLOT_TIRES) if wheel_id == equipped_wheel_id else listing_by_id(PARTS, _next_spare_wheel_tires(wheel_id))
	return "no tires" if tires.is_empty() else "on %s" % str(tires.get("name", "tires"))


## The tires that go too when a spare set of these wheels is sold, or {}. A bare set goes
## first if there is one.
func tires_sold_with_wheels(wheel_id: String) -> Dictionary:
	var sets: Array = spare_wheel_tires.get(wheel_id, [])
	if sets.is_empty() or free_spare_count("wheels", wheel_id) > sets.size():
		return {}
	return listing_by_id(PARTS, _next_spare_wheel_tires(wheel_id))


func _next_spare_wheel_tires(wheel_id: String) -> String:
	var sets: Array = spare_wheel_tires.get(wheel_id, [])
	return "" if sets.is_empty() else str(sets[sets.size() - 1].get("id", ""))


func _pop_spare_wheel_tires(wheel_id: String) -> Dictionary:
	var sets: Array = spare_wheel_tires.get(wheel_id, [])
	if sets.is_empty():
		return {}
	var tires: Dictionary = sets.pop_back()
	if sets.is_empty():
		spare_wheel_tires.erase(wheel_id)
	return tires


## Takes the tires off the active car with their condition: {"id", "c"}, or {} when the
## wheels are bare.
func _tires_off_active_car() -> Dictionary:
	if not has_tires():
		return {}
	var tires := {"id": str(slot_part_ids[SLOT_TIRES]), "c": mount_condition("slot:" + SLOT_TIRES)}
	slot_part_ids[SLOT_TIRES] = NO_PART_ID
	var rec: Variant = car_records.get(current_car_id, null)
	if typeof(rec) == TYPE_DICTIONARY and (rec as Dictionary).has("conditions"):
		(rec["conditions"] as Dictionary).erase("slot:" + SLOT_TIRES)
	return tires


## Puts tires that came on a set of wheels on the active car, keeping their condition.
func _tires_onto_active_car(tires: Dictionary) -> void:
	if tires.is_empty():
		return
	var id := str(tires.get("id", ""))
	slot_part_ids[SLOT_TIRES] = id
	var rec: Variant = car_records.get(current_car_id, null)
	if typeof(rec) == TYPE_DICTIONARY:
		var conditions: Dictionary = (rec as Dictionary).get("conditions", {})
		conditions["slot:" + SLOT_TIRES] = {"kind": "part", "id": id, "c": float(tires.get("c", 1.0))}
		rec["conditions"] = conditions


func _shelve_active_tires() -> void:
	var tires := _tires_off_active_car()
	if tires.is_empty():
		return
	var sets: Array = spare_wheel_tires.get(equipped_wheel_id, [])
	sets.append(tires)
	spare_wheel_tires[equipped_wheel_id] = sets


## Takes the wheels off the active car onto the shelf, with their tires still on them.
func remove_wheels() -> String:
	if not has_wheels():
		return "There are no wheels on the car."
	_shelve_active_tires()
	equipped_wheel_id = NO_WHEEL_ID
	_sync_record_from_active()
	refresh_car_stats()
	return ""


## Wheel sets on the shelf, in register order.
func shelved_wheels() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for wheel in WHEELS:
		if free_spare_count("wheels", str(wheel.get("id", ""))) > 0:
			out.append(wheel)
	return out


## The id of the tires on a shelved set of wheels, or "" when it is bare: the next set of
## them to come off the shelf.
func shelved_wheel_tires_id(wheel_id: String) -> String:
	return _next_spare_wheel_tires(wheel_id)


## Whether the tires on a shelved set of wheels are worn enough to blow.
func shelved_wheel_tires_worn(wheel_id: String) -> bool:
	var sets: Array = spare_wheel_tires.get(wheel_id, [])
	return not sets.is_empty() and float(sets[sets.size() - 1].get("c", 1.0)) <= TIRE_BLOWOUT_CONDITION


## The tire machine on a shelved set of wheels: spare tires go on it, and any tires that
## were on it go to spare parts.
func fit_tires_on_shelved_wheels(wheel_id: String, tire_id: String) -> String:
	if free_spare_count("wheels", wheel_id) <= 0:
		return "Those wheels are not on the shelf."
	if part_slot(tire_id) != SLOT_TIRES or spare_count(tire_id) <= 0:
		return "Those tires are not in spare parts."
	var sets: Array = spare_wheel_tires.get(wheel_id, [])
	var bare_set := free_spare_count("wheels", wheel_id) > sets.size()
	if not bare_set and shelved_wheel_tires_id(wheel_id) == tire_id:
		return "Those tires are already on them."
	if not bare_set:
		remove_tires_from_shelved_wheels(wheel_id)
	sets = spare_wheel_tires.get(wheel_id, [])
	sets.append({"id": tire_id, "c": _pop_spare_condition("part", tire_id)})
	spare_wheel_tires[wheel_id] = sets
	_trim_spare_conditions()
	return ""


## The tire machine takes the tires off a shelved set of wheels into spare parts.
func remove_tires_from_shelved_wheels(wheel_id: String) -> String:
	var tires := _pop_spare_wheel_tires(wheel_id)
	if tires.is_empty():
		return "Those wheels have no tires on them."
	_push_spare_condition("part", str(tires.get("id", "")), float(tires.get("c", 1.0)))
	_trim_spare_conditions()
	return ""


func _spare_wheel_tires_from(value: Variant) -> Dictionary:
	var out := {}
	if typeof(value) != TYPE_DICTIONARY:
		return out
	for wheel_id: String in (value as Dictionary).keys():
		if typeof(value[wheel_id]) != TYPE_ARRAY:
			continue
		var sets: Array = []
		for tires: Variant in value[wheel_id]:
			if typeof(tires) == TYPE_DICTIONARY and part_slot(str(tires.get("id", ""))) == SLOT_TIRES:
				sets.append({"id": str(tires["id"]), "c": clampf(float(tires.get("c", 1.0)), CONDITION_FLOOR, 1.0)})
		if not sets.is_empty():
			out[str(wheel_id)] = sets
	return out


func _buy_or_equip(list: Array[Dictionary], owned: Array[String], part_id: String, label: String) -> String:
	var part: Dictionary = listing_by_id(list, part_id)
	if part.is_empty():
		return "That %s is not in the register." % label
	var equipped := equipped_engine_id if label == "engine" else equipped_wheel_id
	if equipped == part_id:
		return "Already on the car."
	# What is on another car stays there, so a copy here has to be a spare.
	if free_spare_count("engine" if label == "engine" else "wheels", part_id) <= 0:
		return buy_newspaper_copy("engine" if label == "engine" else "wheels", part_id, 0)
	if label == "engine":
		equipped_engine_id = part_id
	else:
		# Tires stay on their wheels: the old tires go to the shelf on the old set, and the
		# new set comes off the shelf with whatever is on it.
		_shelve_active_tires()
		equipped_wheel_id = part_id
		_tires_onto_active_car(_pop_spare_wheel_tires(part_id))
	_sync_record_from_active()
	refresh_car_stats()
	return ""


func set_car_color(next: Color) -> void:
	car_color = next
	_sync_record_from_active()


func set_car_cove_color(next: Color) -> void:
	car_cove_color = next
	_sync_record_from_active()


func set_car_accent_finish(next: String) -> void:
	car_accent_finish = accent_finish_from(next)
	_sync_record_from_active()


func set_car_paint_finish(next: String) -> void:
	car_paint_finish = paint_finish_from(next)
	_sync_record_from_active()


## A saved or chosen accent finish: one of CarFile.ACCENT_FINISHES, or empty (the car
## file's) for anything else. An older save's "paint" is "gloss".
static func accent_finish_from(value: Variant) -> String:
	var finish := str(value)
	if finish == "paint":
		return "gloss"
	return finish if _CarFile.ACCENT_FINISHES.has(finish) else ""


## A saved or chosen body finish, "gloss" for anything not in CarFile.PAINT_FINISHES.
static func paint_finish_from(value: Variant) -> String:
	var finish := str(value)
	return finish if _CarFile.PAINT_FINISHES.has(finish) else "gloss"


## The active car's cove or accent finish: the one chosen in the garage, else its car file's.
func car_accent_finish_now() -> String:
	return car_accent_finish if not car_accent_finish.is_empty() else spec_accent_finish(car_spec)


## A car file's cove or accent finish ("gloss" when it gives none, or has no cove or accent).
static func spec_accent_finish(spec: Dictionary) -> String:
	var model: Variant = spec.get("model", {})
	if typeof(model) == TYPE_DICTIONARY:
		for key: String in ["accent", "cove"]:
			var zone: Variant = (model as Dictionary).get(key, null)
			if typeof(zone) == TYPE_DICTIONARY:
				var finish := accent_finish_from((zone as Dictionary).get("finish", "gloss"))
				return finish if not finish.is_empty() else "gloss"
	return "gloss"


## Whether the active car has a cove or an accent to paint on its own.
func car_has_cove() -> bool:
	var model: Variant = car_spec.get("model", {})
	return typeof(model) == TYPE_DICTIONARY and ((model as Dictionary).has("cove") or (model as Dictionary).has("accent"))


## The active car's paint presets (car file model.accent.presets, CarFile._accent_presets):
## empty for a car without any.
func car_paint_presets() -> Array[Dictionary]:
	var presets: Array[Dictionary] = []
	var model: Variant = car_spec.get("model", {})
	if typeof(model) == TYPE_DICTIONARY:
		var accent: Variant = (model as Dictionary).get("accent", {})
		if typeof(accent) == TYPE_DICTIONARY:
			for preset: Variant in (accent as Dictionary).get("presets", []):
				presets.append(preset as Dictionary)
	return presets


## The paint the active car's cove or accent shows until it is painted on its own: the
## body color for a cove, the car file's accent color for an accent.
func car_unpainted_accent() -> Color:
	var model: Variant = car_spec.get("model", {})
	if typeof(model) == TYPE_DICTIONARY:
		var accent: Variant = (model as Dictionary).get("accent", {})
		if typeof(accent) == TYPE_DICTIONARY and (accent as Dictionary).get("color", null) is Color:
			return (accent as Dictionary)["color"]
	return car_color


## False when the active car's colors are fixed in the model, as on the police Fairlane.
func car_body_paintable() -> bool:
	var model: Variant = car_spec.get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return true
	return bool((model as Dictionary).get("paintable", true))


## A car file's `spec` roof block (model.roof: "chop_in", "seat_drop"), or {} when its
## roof can't be chopped.
static func spec_roof(spec: Dictionary) -> Dictionary:
	var model: Variant = spec.get("model", {})
	if typeof(model) != TYPE_DICTIONARY:
		return {}
	var roof: Variant = (model as Dictionary).get("roof", {})
	return roof if typeof(roof) == TYPE_DICTIONARY else {}


## Whether the garage can chop the active car's roof.
func car_roof_choppable() -> bool:
	return has_active_car() and not spec_roof(car_spec).is_empty()


## Chops the active car's roof for ROOF_CHOP_PRICE. A chop is for good. Returns what went
## wrong, or "".
## A car's plate number: its own from its record, else the sequential one for
## `instance_id` (a car from a save from before plates has none stored).
static func _plate_of(rec: Dictionary, instance_id: String) -> String:
	var plate := str(rec.get("plate", ""))
	return plate if not plate.is_empty() else _LicensePlate.serial(instance_id)


## Town a car was bought in: its record's `bought_at`, else California (saves from before
## towns or before plates remembered where).
static func _bought_at_of(rec: Dictionary) -> String:
	var city := str(rec.get("bought_at", Locations.CALIFORNIA))
	return city if Locations.is_known(city) else Locations.CALIFORNIA


## The plate number the active car wears.
func active_plate() -> String:
	return car_plate if not car_plate.is_empty() else _LicensePlate.serial(current_car_id)


## The plate style the active car wears (California or Missouri), from where it was bought.
func active_plate_style() -> String:
	return _LicensePlate.style_for_location(car_bought_at)


## A rival's plate number, the same for them each time.
static func opponent_plate(opp: Dictionary) -> String:
	return _LicensePlate.serial("rival:%s" % str(opp.get("name", opp.get("id", ""))))


## Orders a vanity plate reading `text` for the active car. Returns why it can't be had,
## or "" once it is on.
func order_vanity_plate(text: String) -> String:
	if not has_active_car():
		return "There's no car in the garage."
	var plate := _LicensePlate.normalize(text)
	var problem := _LicensePlate.vanity_problem(plate)
	if not problem.is_empty():
		return problem
	if plate == active_plate():
		return "The car already wears %s." % plate
	if money < VANITY_PLATE_PRICE:
		return "Customization ain't free!"
	money -= VANITY_PLATE_PRICE
	car_plate = plate
	_sync_record_from_active()
	return ""


func chop_roof() -> String:
	if not car_roof_choppable():
		return "This roof can't be chopped."
	if car_roof_chopped:
		return "The roof is already chopped."
	if money < ROOF_CHOP_PRICE:
		return "Customization ain't free!"
	money -= ROOF_CHOP_PRICE
	car_roof_chopped = true
	_sync_record_from_active()
	return ""


## How much lower the active car's seats sit, with the cockpit camera and the driver: its
## car file's seat_drop when the roof is chopped, else 0.
func car_seat_drop() -> float:
	if not car_roof_chopped:
		return 0.0
	return float(spec_roof(car_spec).get("seat_drop", 0.0))


## The bumpers a car file's `spec` has, by end: {"node", "mass"}.
static func spec_bumpers(spec: Dictionary) -> Dictionary:
	var bumpers: Variant = spec.get("bumpers", {})
	return bumpers if typeof(bumpers) == TYPE_DICTIONARY else {}


## Whether the active car has a bumper at `end` ("front" or "rear") to strip or put back.
func car_has_bumper(end: String) -> bool:
	return spec_bumpers(car_spec).has(end)


func bumper_stripped(end: String) -> bool:
	return bumpers_off.has(end)


## Strips the active car's bumper at `end`, or puts it back if it is stripped, for
## `BUMPER_JOB_PRICE`. Returns what went wrong, or "".
func toggle_bumper(end: String) -> String:
	if not has_active_car() or not car_has_bumper(end):
		return "This car has no bumper there."
	if money < BUMPER_JOB_PRICE:
		return "Customization ain't free!"
	money -= BUMPER_JOB_PRICE
	if bumpers_off.has(end):
		bumpers_off.erase(end)
	else:
		bumpers_off.append(end)
	_sync_record_from_active()
	return ""


## Only the ends a bumper can be on, once each, from a saved or stored list.
static func bumper_ends(value: Variant) -> Array[String]:
	var ends: Array[String] = []
	if typeof(value) != TYPE_ARRAY:
		return ends
	for item: Variant in value:
		var end := str(item)
		if end in _CarFile.BUMPER_ENDS and not ends.has(end):
			ends.append(end)
	return ends


## What the stripped bumpers in `off` take off the weight of a car with `spec`, in kg:
## zero or less.
static func bumper_mass_delta_kg(spec: Dictionary, off: Array[String]) -> float:
	var bumpers := spec_bumpers(spec)
	var delta := 0.0
	for end in off:
		var bumper: Variant = bumpers.get(end, {})
		if typeof(bumper) == TYPE_DICTIONARY:
			delta -= float((bumper as Dictionary).get("mass", 0.0))
	return delta


## A car file's `spec` hardtop ({"node", "mass", "windows"}), or {} for a car whose roof
## does not come off.
static func spec_hardtop(spec: Dictionary) -> Dictionary:
	var top: Variant = spec.get("hardtop", {})
	return top if typeof(top) == TYPE_DICTIONARY else {}


## Whether the active car has a hardtop to take off or put back on.
func car_has_hardtop() -> bool:
	return has_active_car() and not spec_hardtop(car_spec).is_empty()


## Takes the active car's hardtop off, or puts it back on if it is off, for
## `HARDTOP_JOB_PRICE`. Returns what went wrong, or "".
func toggle_hardtop() -> String:
	if not car_has_hardtop():
		return "This car's roof does not come off."
	if money < HARDTOP_JOB_PRICE:
		return "Customization ain't free!"
	money -= HARDTOP_JOB_PRICE
	hardtop_off = not hardtop_off
	_sync_record_from_active()
	return ""


## What the hardtop takes off the weight of a car with `spec` while it is `off`, in kg:
## zero or less.
static func hardtop_mass_delta_kg(spec: Dictionary, off: bool) -> float:
	return -float(spec_hardtop(spec).get("mass", 0.0)) if off else 0.0


func set_fuel(amount: float) -> void:
	fuel = clampf(amount, 0.0, DEFAULT_TANK_L)


func commit_fuel() -> void:
	_sync_record_from_active()


## A new car begins between 15 and 30 liters, not on a full tank.
func _starting_fuel() -> float:
	return randf_range(15.0, 30.0)


func race_length_m(race_type: String = "") -> float:
	var kind := selected_race_type if race_type.is_empty() else race_type
	if kind == RACE_ROAD:
		return ROAD_RACE_LENGTH_M
	if kind == RACE_STREET_DRAG:
		return STREET_DRAG_LENGTH_M
	if kind == RACE_MULHOLLAND:
		return MULHOLLAND_LENGTH_M
	if kind == RACE_AQUEDUCT:
		return AQUEDUCT_LENGTH_M
	if kind == RACE_STUNT:
		return STUNT_LENGTH_M
	return QUARTER_MILE_M


## True for a race on a `.trk` course, false for the hardcoded quarter mile.
func race_on_track(race_type: String = "") -> bool:
	var kind := selected_race_type if race_type.is_empty() else race_type
	return kind == RACE_ROAD or kind == RACE_STUNT or kind == RACE_TEST or race_from_sr2(kind)


func is_test_drive(race_type: String = "") -> bool:
	var kind := selected_race_type if race_type.is_empty() else race_type
	return kind == RACE_TEST


## Sets up a test drive on the course at `path`. The race scene runs it with no rival, burns no
## fuel, wears nothing, and sends the player back to the track maker.
func begin_test_drive(path: String) -> void:
	if not is_test_drive():
		_race_type_before_test = selected_race_type
	test_track_path = path
	selected_race_type = RACE_TEST


func end_test_drive() -> void:
	if not is_test_drive():
		return
	selected_race_type = _race_type_before_test
	test_track_path = ""


## True for Street Rod 2's cruise races, which start with no lights.
func race_from_sr2(race_type: String = "") -> bool:
	var kind := selected_race_type if race_type.is_empty() else race_type
	return kind == RACE_STREET_DRAG or kind == RACE_MULHOLLAND or kind == RACE_AQUEDUCT


## The course file for a race, or "" for the road course's default and the quarter mile.
func race_track_path(race_type: String = "") -> String:
	var kind := selected_race_type if race_type.is_empty() else race_type
	if kind == RACE_STREET_DRAG:
		return STREET_DRAG_TRACK
	if kind == RACE_MULHOLLAND:
		return MULHOLLAND_TRACK % mulholland_course
	if kind == RACE_AQUEDUCT:
		return AQUEDUCT_TRACK
	if kind == RACE_STUNT:
		return STUNT_TRACK
	if kind == RACE_TEST:
		return test_track_path
	return ""


func race_fuel_liters(race_type: String = "") -> float:
	var liters := race_length_m(race_type) / 1000.0 * FUEL_L_PER_KM
	return maxf(round(liters), 1.0)


func has_fuel_for_race(race_type: String = "") -> bool:
	return fuel + 0.05 >= race_fuel_liters(race_type)


## Pays or collects `race_stake`, then clears it. Positive means the player won the bet.
func apply_race_stake(player_won: bool) -> int:
	var stake := maxi(race_stake, 0)
	race_stake = 0
	if stake == 0:
		return 0
	if player_won:
		money += stake
		return stake
	var paid := mini(stake, money)
	money -= paid
	return -paid


## True for Road Race, Aqueduct, and Mulholland Drive, where a beaten rival may offer a book instead of cash.
func race_can_offer_book(race_type: String = "") -> bool:
	var kind := selected_race_type if race_type.is_empty() else race_type
	return kind == RACE_ROAD or kind == RACE_AQUEDUCT or kind == RACE_MULHOLLAND


## Odds of a book offer after winning a money bet: 10% * bet_amount / 100.
static func book_offer_chance(bet_amount: int) -> float:
	if bet_amount <= 0:
		return 0.0
	return clampf(0.10 * float(bet_amount) / 100.0, 0.0, 1.0)


## Rolls whether the rival proposes a random book instead of paying `bet_amount`.
func roll_race_book_offer(bet_amount: int, race_type: String = "", roll: float = -1.0, pick_index: int = -1) -> Dictionary:
	var prizes := _prize_books()
	if bet_amount <= 0 or prizes.is_empty() or not race_can_offer_book(race_type):
		return {}
	var chance := book_offer_chance(bet_amount)
	var sampled := randf() if roll < 0.0 else roll
	if sampled >= chance:
		return {}
	var index := (randi() % prizes.size()) if pick_index < 0 else posmod(pick_index, prizes.size())
	return prizes[index]


## Books a rival may offer. The fixture books stay on the shelf and are not among them.
func _prize_books() -> Array[Dictionary]:
	var list: Array[Dictionary] = []
	for book: Dictionary in BOOKS:
		if SHELF_FIXTURES.has(str(book.get("id", ""))):
			continue
		list.append(book)
	return list


func cheapest_car_price() -> int:
	var cheapest := -1
	for car in USED_CARS:
		var price := int(car.get("price", 0))
		if price <= 0:
			continue
		if cheapest < 0 or price < cheapest:
			cheapest = price
	return cheapest


func can_buy_a_car() -> bool:
	if owned_car_ids.size() >= MAX_OWNED_CARS:
		return false
	var cheapest := cheapest_car_price()
	return cheapest >= 0 and money >= cheapest


func is_ruined() -> bool:
	return owned_car_ids.is_empty() and not can_buy_a_car()


func finish_run() -> void:
	current_scene_path = scene_garage()
	var tree := get_tree()
	if tree != null:
		tree.change_scene_to_file(scene_garage())


## Moves the raced car when `race_pink_slips` is set, then clears the flag.
## Returns one of the `PINK_*` outcomes. A won car goes straight into the bay.
func apply_pink_slips(player_won: bool) -> int:
	if not race_pink_slips:
		return PINK_NONE
	race_pink_slips = false
	if player_won:
		return PINK_WON if _take_opponent_car() else PINK_KEPT
	_lose_raced_car()
	return PINK_LOST


func _opponent_car_record(opp: Dictionary) -> Dictionary:
	var model_id := str(opp.get("car_id", ""))
	if listing_by_id(USED_CARS, model_id).is_empty():
		return {}
	var taken: Variant = opp.get("taken_car", null)
	if typeof(taken) == TYPE_DICTIONARY:
		return (taken as Dictionary).duplicate(true)
	var paint := Color(0.8, 0.1, 0.1)
	var stored: Variant = opp.get("color", null)
	if stored is Color:
		paint = stored
	# A car they took from the player comes back as it left, and any other as they built it.
	var parts := opponent_hood_parts(opp)
	parts[SLOT_SPRINGS] = str(opp.get("springs", STOCK_SLOT_PARTS[SLOT_SPRINGS]))
	parts[SLOT_SHOCKS] = str(opp.get("shocks", STOCK_SLOT_PARTS[SLOT_SHOCKS]))
	var rec := _build_car_record(model_id, paint, str(opponent_tires(opp).get("id", "")), str(opp.get("engine", "")), str(opp.get("gearbox", "")), parts)
	rec["bumpers_off"] = bumper_ends(opp.get("bumpers_off", []))
	rec["hardtop_off"] = bool(opp.get("hardtop_off", false))
	rec["cove_color"] = opponent_accent(opp)
	return rec


func _take_opponent_car() -> bool:
	if owned_car_ids.size() >= MAX_OWNED_CARS:
		return false
	var rec := _opponent_car_record(selected_opponent())
	if rec.is_empty():
		return false
	if has_active_car():
		_sync_record_from_active()
	var won_id := _add_owned_record(rec)
	_replace_opponent_car(selected_opponent_id)
	_install_car(won_id)
	return true


## In a pink slips race where the rival totaled their car, the player keeps whatever
## parts were on it as spares and the rival gets a fresh car.
func salvage_wrecked_opponent_car() -> bool:
	if not race_pink_slips:
		return false
	race_pink_slips = false
	var rec := _opponent_car_record(selected_opponent())
	if rec.is_empty():
		return false
	_own_fitted_parts()
	for mount: Array in _record_mounts(rec):
		_owned_list(mount[0]).append(mount[1])
	_trim_spare_conditions()
	_replace_opponent_car(selected_opponent_id)
	return true


func _lose_raced_car() -> void:
	if not has_active_car():
		return
	_sync_record_from_active()
	var lost_id := current_car_id
	var model_id := car_model_id(lost_id)
	# The rival keeps the car as it stands now, its rear end built into the numbers.
	var tires := slot_part(SLOT_TIRES)
	var hood := {}
	for slot in HOOD_SLOTS:
		hood[slot] = str(slot_part_ids.get(slot, NO_PART_ID))
	var taken: Dictionary = (car_records[lost_id] as Dictionary).duplicate(true)
	taken["fuel"] = DEFAULT_TANK_L
	# Tires that blew in this race are replaced, the same as `opponent_tires()` reads them.
	if str(taken["slot_parts"][SLOT_TIRES]) == NO_PART_ID:
		taken["slot_parts"][SLOT_TIRES] = str(STOCK_SLOT_PARTS[SLOT_TIRES])
	var build := {
		"accent": car_cove_color,
		"hp": engine_power_hp * final_drive_accel(),
		"engine_hp": engine_power_hp,
		"hood_parts": hood,
		"taken_car": taken,
		"springs": str(slot_part_ids.get(SLOT_SPRINGS, STOCK_SLOT_PARTS[SLOT_SPRINGS])),
		"shocks": str(slot_part_ids.get(SLOT_SHOCKS, STOCK_SLOT_PARTS[SLOT_SHOCKS])),
		"vmax": (vmax_kmh - float(tires.get("vmax", 0.0))) * float(slot_part(SLOT_DIFFERENTIAL).get("top_speed", 1.0)),
		"engine": equipped_engine_id,
		"engine_wait": RIVAL_ENGINE_WAIT_RACES,
		"gearbox": equipped_gearbox_id,
		"bumpers_off": bumpers_off.duplicate(),
		"hardtop_off": hardtop_off,
	}
	_set_opponent_car(selected_opponent_id, model_id, car_color, str(tires.get("id", "")), build)
	# What is on the car goes with it. Spares of the same parts stay the player's.
	var spares := _spares_beside(lost_id)
	_drop_active_car()
	_drop_copies_beyond(spares)
	if not owned_car_ids.is_empty():
		_install_car(owned_car_ids[0])


## The active car is destroyed. The bay stays empty even if other cars are owned.
func wreck_active_car() -> void:
	if not has_active_car():
		return
	_drop_active_car()


func _drop_active_car() -> void:
	var before := owned_car_ids.size()
	owned_car_ids.erase(current_car_id)
	car_records.erase(current_car_id)
	current_car_id = ""
	car_spec = {}
	car_name = "No car"
	if before > 0 and owned_car_ids.is_empty():
		_note_cars_gone()


func _note_cars_gone() -> void:
	cars_just_gone = true
	var tree := get_tree()
	var scene := tree.current_scene if tree != null else null
	if scene != null and scene.has_method(&"announce_cars_gone"):
		scene.call(&"announce_cars_gone")


## The garage reads this once, on the visit straight after the last car left.
func take_cars_just_gone() -> bool:
	var show := cars_just_gone
	cars_just_gone = false
	return show


## Pulls the blown engine out of the active car. It is gone, not a spare; what was
## bolted to it or inside it goes to spare parts. On pink slips the car is about to be
## lost, and those parts stay on it and go along.
func remove_engine() -> void:
	if not has_engine():
		return
	var blown := equipped_engine_id
	equipped_engine_id = NO_ENGINE_ID
	if not race_pink_slips:
		_clear_engine_parts(slot_part_ids)
		engine_bolts.clear()
		plug_wires = false
	_sync_record_from_active()
	owned_engine_ids.erase(blown)
	refresh_car_stats()


## Takes off everything that needs an engine. Owned copies off a car are spare parts.
func _clear_engine_parts(slots: Dictionary) -> void:
	slots[SLOT_MANIFOLD] = NO_PART_ID
	for slot in HOOD_SLOTS:
		slots[slot] = NO_PART_ID


## `_clear_engine_parts()` for a car that is not in the bay, with the conditions of what
## came off passed on to the spares.
func _clear_record_engine_parts(rec: Dictionary) -> void:
	var slots := _slots_from(rec.get("slot_parts", null))
	_clear_engine_parts(slots)
	rec["slot_parts"] = slots
	rec["engine_bolts"] = {}
	rec["plug_wires"] = false
	for slot in ALL_SLOTS:
		if str(slots[slot]) == NO_PART_ID:
			_release_condition(rec, "slot:" + slot)


## Gives a rival the player's car, with its numbers in `build`.
func _set_opponent_car(index: int, model_id: String, paint: Color, tires: String, build: Dictionary) -> void:
	if index < 0 or index >= opponents.size():
		return
	var car := listing_by_id(USED_CARS, model_id)
	var opp: Dictionary = opponents[index]
	opp["car_id"] = model_id
	opp["car_name"] = str(car.get("name", "Car"))
	opp["car_file"] = str(car.get("car_file", ""))
	opp["color"] = paint
	opp["tires"] = tires
	opp.merge(build, true)


func _replace_opponent_car(index: int) -> void:
	var opp := opponent_at(index)
	if opp.is_empty():
		return
	_apply_rival_build(opp, _ladder_row(int(opp.get("tier", index))))
	_paint_opponent(opp)


func consume_race_fuel(race_type: String = "") -> void:
	set_fuel(fuel - race_fuel_liters(race_type))


func refuel_price() -> int:
	var missing := DEFAULT_TANK_L - fuel
	if missing <= 0.05:
		return 0
	return maxi(int(ceil(missing * float(FUEL_PRICE_PER_L))), 1)


func refuel_tank() -> String:
	var price := refuel_price()
	if price <= 0:
		return "The tank is already full."
	if money < price:
		return "Not enough cash."
	money -= price
	set_fuel(DEFAULT_TANK_L)
	return ""


func select_owned_car(instance_id: String) -> String:
	if not owned_car_ids.has(instance_id):
		return "That car isn't in the garage."
	if current_car_id == instance_id:
		return "Already in the garage."
	if has_active_car() and not has_wheels():
		return NO_WHEELS_IN_BAY
	if has_active_car():
		_sync_record_from_active()
	current_car_id = instance_id
	_install_car(instance_id)
	return ""


func buy_or_select_car(model_id: String) -> String:
	var car: Dictionary = listing_by_id(USED_CARS, model_id)
	if car.is_empty():
		return "That car is not listed."
	if owned_car_ids.size() >= MAX_OWNED_CARS:
		return "The garage holds %d cars." % MAX_OWNED_CARS
	var price := newspaper_car_price(model_id)
	if money < price:
		return "Not enough cash."
	if has_active_car() and not has_wheels():
		return NO_WHEELS_IN_BAY
	if has_active_car():
		_sync_record_from_active()
	money -= price
	current_car_id = _add_owned_record(newspaper_car_record(model_id))
	_install_car(current_car_id)
	return ""


const INHERITANCE := 10000
const _UNCLES: Array[String] = [
	"Earl", "Floyd", "Vern", "Leroy", "Clem", "Homer",
	"Buford", "Delbert", "Otis", "Wendell", "Rufus", "Merle",
	"Junior", "Philip", "Jay", "Bobby", "Jerry", "Jimmy", "Jack",
	"Charles", "Ricky", "Karl", 
]


## The garage console's `inherit`: another uncle dies and leaves the player
## INHERITANCE dollars. Returns the news.
func inherit_from_uncle() -> String:
	uncles_dead += 1
	money += INHERITANCE
	var uncle := _UNCLES[(uncles_dead - 1) % _UNCLES.size()]
	var who := "Uncle %s" % uncle
	if uncles_dead > _UNCLES.size():
		who = "great-uncle %s" % uncle
	var line := "Sad news: your %s has passed away and left you $%s." % [who, _thousands(INHERITANCE)]
	if uncles_dead == 1:
		return line
	return "%s That's %d uncles gone now." % [line, uncles_dead]


## The garage console's `tiger`: fills the tank of the car in the bay, free. Returns
## the line to show.
func fill_tank_free() -> String:
	if not has_active_car():
		return "There is no car in the bay to fill up."
	if fuel >= DEFAULT_TANK_L:
		return "The tank is already full of premium gas."
	set_fuel(DEFAULT_TANK_L)
	commit_fuel()
	return "Your gas tank is filled up with premium gas."


## The garage console's `showme`: every part on the car in the bay goes to 100%
## condition. Spare parts are left as they are. Returns the line to show.
func restore_car_parts() -> String:
	if not has_active_car():
		return "There is no car in the bay."
	_sync_record_from_active()
	var rec: Dictionary = car_records.get(current_car_id, {})
	var conditions: Dictionary = rec.get("conditions", {})
	if conditions.is_empty():
		return "There are no parts on the car in the bay."
	for mount: String in conditions.keys():
		var entry: Dictionary = conditions[mount]
		entry["c"] = 1.0
	refresh_car_stats()
	return "Every part on the car in the bay is now in 100% condition."


## `n` with commas between the thousands, "10,000".
static func _thousands(n: int) -> String:
	var digits := str(absi(n))
	var out := ""
	while digits.length() > 3:
		out = "," + digits.right(3) + out
		digits = digits.left(digits.length() - 3)
	return ("-" if n < 0 else "") + digits + out


## The save editor's "add a car": a stock copy of `model_id` in its listed paint, free.
## The car in the bay stays there; with no car in the bay, the new one goes in.
func editor_add_car(model_id: String) -> String:
	if listing_by_id(USED_CARS, model_id).is_empty():
		return "That car is not listed."
	if owned_car_ids.size() >= MAX_OWNED_CARS:
		return "The garage holds %d cars." % MAX_OWNED_CARS
	if has_active_car():
		_sync_record_from_active()
	var instance_id := _add_owned_car(model_id, _listed_color(model_id))
	if not has_active_car():
		_install_car(instance_id)
	return ""


## The save editor's "add a spare part": a new copy of `id` into spare parts, free.
## `kind` is "engine", "transmission", "wheels" or "part", as in the newspaper.
func editor_add_spare(kind: String, id: String) -> String:
	if listing_for(kind, id).is_empty():
		return "That part is not listed."
	_owned_list(kind).append(id)
	_push_spare_condition(kind, id, 1.0)
	return ""


## What a car is worth, as in Street Rod 2: what the paper asks for it, plus the price of
## each part put on it, less the price of each stock part no longer on it. Wear does not
## come into it. A stripped car still has its body, so it never falls below a tenth of
## the paper's price and there is always a price it sells at.
func car_value(instance_id: String) -> int:
	if instance_id == current_car_id:
		_sync_record_from_active()
	var stored: Variant = car_records.get(instance_id, null)
	if typeof(stored) != TYPE_DICTIONARY:
		return 0
	return _record_value(stored)


func _record_value(rec: Dictionary) -> int:
	var model_id := str(rec.get("model_id", ""))
	var listed := int(listing_by_id(USED_CARS, model_id).get("price", 0))
	var value := listed + _mounts_price(_record_mounts(rec)) - _mounts_price(_stock_mounts(model_id))
	return maxi(value, roundi(listed * 0.1))


## Sells a car for `price`. What is on it goes with it. The bay stays empty if it was the
## car in the bay, even if other cars are owned.
func sell_car(instance_id: String, price: int) -> String:
	if not owned_car_ids.has(instance_id):
		return "That car isn't in the garage."
	var active := instance_id == current_car_id
	if active:
		_sync_record_from_active()
	var spares := _spares_beside(instance_id)
	money += maxi(price, 0)
	if active:
		_drop_active_car()
	else:
		owned_car_ids.erase(instance_id)
		car_records.erase(instance_id)
		if owned_car_ids.is_empty():
			_note_cars_gone()
	_drop_copies_beyond(spares)
	return ""


## How many spares there are now of each thing on a car about to go.
func _spares_beside(instance_id: String) -> Dictionary:
	var spares := {}
	for mount: Array in _record_mounts(car_records.get(instance_id, {})):
		spares[mount] = free_spare_count(mount[0], mount[1])
	return spares


## With the car gone, what was on it no longer counts as owned.
func _drop_copies_beyond(spares: Dictionary) -> void:
	for mount: Array in spares.keys():
		while free_spare_count(mount[0], mount[1]) > int(spares[mount]):
			_owned_list(mount[0]).erase(mount[1])
	_trim_spare_conditions()


## What is on a car record, as [kind, id] pairs, one for each copy.
func _record_mounts(rec: Dictionary) -> Array:
	var out: Array = []
	var engine_id := str(rec.get("engine_id", NO_ENGINE_ID))
	if not engine_id.is_empty() and engine_id != NO_ENGINE_ID:
		out.append(["engine", engine_id])
	var gearbox_id := str(rec.get("gearbox_id", NO_GEARBOX_ID))
	if not gearbox_id.is_empty() and gearbox_id != NO_GEARBOX_ID:
		out.append(["transmission", gearbox_id])
	var wheel_id := str(rec.get("wheel_id", ""))
	if not wheel_id.is_empty() and wheel_id != NO_WHEEL_ID:
		out.append(["wheels", wheel_id])
	var slots: Variant = rec.get("slot_parts", {})
	if typeof(slots) == TYPE_DICTIONARY:
		for part_id: Variant in (slots as Dictionary).values():
			if str(part_id) != NO_PART_ID and not str(part_id).is_empty():
				out.append(["part", str(part_id)])
	for part_id in _string_array(rec.get("part_ids", [])):
		out.append(["part", part_id])
	return out


## What a model comes with, as [kind, id] pairs.
func _stock_mounts(model_id: String) -> Array:
	var gearbox_id := _stock_part_id(model_id, "transmission")
	var engine_id := _stock_part_id(model_id, "engine")
	return _record_mounts({
		"engine_id": engine_id,
		"gearbox_id": gearbox_id if not gearbox_id.is_empty() else DEFAULT_GEARBOX_ID,
		"wheel_id": _stock_part_id(model_id, "wheels"),
		"slot_parts": stock_slot_parts(engine_id, car_make(model_id)),
	})


func _mounts_price(mounts: Array) -> int:
	var total := 0
	for mount: Array in mounts:
		total += int(listing_for(mount[0], mount[1]).get("price", 0))
	return total


## A new car brings its own copy of everything on it, so spares stay spares.
## A new car in the garage, as it came unless a tire set, engine, or gearbox is named.
## Bought in the current town unless `bought_at` is already set (a pink-slip car that
## kept where it was bought).
func _build_car_record(model_id: String, paint: Color, tires: String = "", engine: String = "", gearbox: String = "", hood: Dictionary = {}) -> Dictionary:
	var rec := _make_car_record(model_id, paint)
	if not tires.is_empty():
		rec["slot_parts"][SLOT_TIRES] = tires
	rec["slot_parts"].merge(hood, true)
	if not listing_by_id(ENGINES, engine).is_empty():
		rec["engine_id"] = engine
		_refit_family_parts(rec["slot_parts"], engine)
		_grant_swap_mounts(rec, false)
	if not listing_by_id(GEARBOXES, gearbox).is_empty():
		rec["gearbox_id"] = gearbox
	if str(rec.get("bought_at", "")).is_empty():
		rec["bought_at"] = location if Locations.is_known(location) else Locations.CALIFORNIA
	return rec


func _add_owned_car(model_id: String, paint: Color, tires: String = "", engine: String = "", gearbox: String = "", hood: Dictionary = {}) -> String:
	return _add_owned_record(_build_car_record(model_id, paint, tires, engine, gearbox, hood))


## Adds a car as `rec` has it. Everything on it is owned from now on.
func _add_owned_record(rec: Dictionary) -> String:
	_own_fitted_parts()
	if str(rec.get("bought_at", "")).is_empty():
		rec["bought_at"] = location if Locations.is_known(location) else Locations.CALIFORNIA
	var instance_id := "car-%d" % _next_car_serial
	_next_car_serial += 1
	owned_car_ids.append(instance_id)
	car_records[instance_id] = rec
	for mount: Array in _record_mounts(rec):
		_owned_list(mount[0]).append(mount[1])
	return instance_id


func _install_car(instance_id: String) -> void:
	if instance_id.is_empty() or not car_records.has(instance_id):
		return
	current_car_id = instance_id
	_apply_fields_from_record(instance_id)
	load_player_car()
	_sync_record_from_active()
	refresh_car_stats()


## A car as it comes from the factory, with the stock engine and gearbox unless others are
## named. The engine brings its own stock parts.
func _make_car_record(model_id: String, paint: Color, engine_id: String = "", gearbox_id: String = "") -> Dictionary:
	if engine_id.is_empty():
		engine_id = _stock_part_id(model_id, "engine")
	if gearbox_id.is_empty():
		gearbox_id = _stock_part_id(model_id, "transmission")
	var wheel_id := _stock_part_id(model_id, "wheels")
	if gearbox_id.is_empty():
		gearbox_id = DEFAULT_GEARBOX_ID
	var parts: Array[String] = []
	var stripped: Array[String] = []
	return {
		"model_id": model_id,
		"color": paint,
		"bumpers_off": stripped,
		"hardtop_off": false,
		"bought_at": location if Locations.is_known(location) else Locations.CALIFORNIA,
		"fuel": DEFAULT_TANK_L,
		"engine_id": engine_id,
		"gearbox_id": gearbox_id,
		"gearbox_bolts": _tight_bolts(),
		"wheel_id": wheel_id,
		"part_ids": parts,
		"slot_parts": stock_slot_parts(engine_id, car_make(model_id)),
		"engine_bolts": {},
		"plug_wires": true,
		"front_drive": true,
		"engine_tune": ENGINE_TUNE_DEFAULT,
	}


func _tight_bolts() -> Array[int]:
	var bolts: Array[int] = []
	for i in GEARBOX_BOLT_COUNT:
		bolts.append(GEARBOX_BOLT_TIGHT)
	return bolts


## Saved bolt turns, or tight bolts for records from before the transmission screen.
func _bolts_from(value: Variant) -> Array[int]:
	var bolts := _tight_bolts()
	if typeof(value) != TYPE_ARRAY:
		return bolts
	var saved: Array = value
	for i in mini(saved.size(), bolts.size()):
		bolts[i] = clampi(int(saved[i]), 0, GEARBOX_BOLT_TIGHT)
	return bolts


## Saved slot parts, with stock parts in any slot the save does not name. Mufflers come
## off with the exhaust, and the left one goes without a dual exhaust.
func _slots_from(value: Variant) -> Dictionary:
	var slots := STOCK_SLOT_PARTS.duplicate()
	if typeof(value) == TYPE_DICTIONARY:
		var saved: Dictionary = value
		for slot in ALL_SLOTS:
			var part_id := str(saved.get(slot, ""))
			# The manifolds are off a car with no engine, or one just put in.
			if part_id == NO_PART_ID and (REMOVABLE_SLOTS.has(slot) or slot == SLOT_MANIFOLD):
				slots[slot] = part_id
			elif str(listing_by_id(PARTS, part_id).get("slot", "")) == spot_kind(slot):
				slots[slot] = part_id
	var exhaust := listing_by_id(PARTS, str(slots[SLOT_EXHAUST]))
	if exhaust.is_empty():
		slots[SLOT_MUFFLER] = NO_PART_ID
	if not bool(exhaust.get("dual", false)):
		slots[SLOT_MUFFLER_LEFT] = NO_PART_ID
	# The intake sits on the heads; carburetors, distributor, and air cleaner sit in the
	# intake, and only as many carburetors as it has pads.
	if str(slots[SLOT_HEADS]) == NO_PART_ID:
		slots[SLOT_INTAKE] = NO_PART_ID
		slots[SLOT_COVERS] = NO_PART_ID
	var intake := listing_by_id(PARTS, str(slots[SLOT_INTAKE]))
	var pads := 0 if intake.is_empty() else clampi(int(intake.get("carbs", 1)), 1, CARB_SLOTS.size())
	for i in CARB_SLOTS.size():
		if i >= pads:
			slots[CARB_SLOTS[i]] = NO_PART_ID
	if intake.is_empty():
		slots[SLOT_DISTRIBUTOR] = NO_PART_ID
		slots[SLOT_AIR_CLEANER] = NO_PART_ID
	if intake_has_stacks(intake):
		slots[SLOT_AIR_CLEANER] = NO_PART_ID
	# The air cleaner sits on the carburetors, so it needs all of them.
	for i in pads:
		if str(slots[CARB_SLOTS[i]]) == NO_PART_ID:
			slots[SLOT_AIR_CLEANER] = NO_PART_ID
	return slots


## Saved bolt turns under the hood, keyed as `HOOD_BOLT_COUNTS`.
func _hood_bolts_from(value: Variant) -> Dictionary:
	var out := {}
	if typeof(value) != TYPE_DICTIONARY:
		return out
	var saved: Dictionary = value
	for key: String in HOOD_BOLT_COUNTS.keys():
		if typeof(saved.get(key, null)) != TYPE_ARRAY:
			continue
		var bolts: Array[int] = []
		for turns: Variant in saved[key]:
			bolts.append(clampi(int(turns), 0, GEARBOX_BOLT_TIGHT))
		out[key] = bolts
	return out


func _covers_on_heads_from(value: Variant) -> Dictionary:
	var out := {}
	if typeof(value) != TYPE_DICTIONARY:
		return out
	var saved: Dictionary = value
	for heads_id: String in saved.keys():
		if typeof(saved[heads_id]) != TYPE_DICTIONARY:
			continue
		var row: Dictionary = saved[heads_id]
		var id := str(row.get("id", ""))
		if part_slot(heads_id) == SLOT_HEADS and part_slot(id) == SLOT_COVERS:
			out[heads_id] = {"id": id, "bolts": _hood_bolts_from({SLOT_COVERS: row.get("bolts", null)}).get(SLOT_COVERS, [])}
	return out


## Moves slot parts that older saves kept with the bolt-ons into their slots, and
## makes sure whatever is in a slot is owned.
func _settle_slot_parts() -> void:
	var bolt_ons: Array[String] = []
	for part_id in equipped_part_ids:
		var slot := part_slot(part_id)
		if slot.is_empty():
			bolt_ons.append(part_id)
		else:
			slot_part_ids[slot] = part_id
	equipped_part_ids = bolt_ons
	for slot in ALL_SLOTS:
		var part_id := str(slot_part_ids.get(slot, NO_PART_ID))
		if part_id != NO_PART_ID and not owned_part_ids.has(part_id):
			owned_part_ids.append(part_id)


func _stock_part_id(car_id: String, slot: String) -> String:
	var spec := _CarFile.load_path(car_file_path(car_id))
	var errors: Variant = spec.get("errors", [])
	if typeof(errors) == TYPE_ARRAY and not (errors as Array).is_empty():
		return ""
	if slot == "engine":
		var engine: Variant = spec.get("engine", {})
		if typeof(engine) == TYPE_DICTIONARY:
			return str((engine as Dictionary).get("id", ""))
		return ""
	if slot == "transmission":
		var box: Variant = spec.get("transmission", {})
		if typeof(box) == TYPE_DICTIONARY:
			return str((box as Dictionary).get("id", ""))
		return ""
	if slot == "wheels":
		var wheels: Variant = spec.get("wheels", {})
		if typeof(wheels) == TYPE_DICTIONARY:
			return str((wheels as Dictionary).get("part", ""))
	return ""


func _listed_color(car_id: String) -> Color:
	var car: Dictionary = listing_by_id(USED_CARS, car_id)
	var listed: Variant = car.get("color", null)
	if listed is Color:
		return listed
	return Color(0.78, 0.14, 0.14, 1.0)


func _sync_record_from_active() -> void:
	if not has_active_car():
		return
	var rec: Dictionary = {}
	var existing: Variant = car_records.get(current_car_id, null)
	if typeof(existing) == TYPE_DICTIONARY:
		rec = existing
	else:
		var model := car_model_id(current_car_id)
		if model.is_empty():
			model = current_car_id
		rec = _make_car_record(model, car_color)
	var model_id := str(rec.get("model_id", ""))
	if model_id.is_empty():
		model_id = car_model_id(current_car_id)
	if model_id.is_empty():
		model_id = current_car_id
	rec["model_id"] = model_id
	rec["color"] = car_color
	rec["cove_color"] = car_cove_color
	rec["accent_finish"] = car_accent_finish
	rec["paint_finish"] = car_paint_finish
	rec["roof_chopped"] = car_roof_chopped
	rec["bumpers_off"] = bumpers_off.duplicate()
	rec["hardtop_off"] = hardtop_off
	rec["plate"] = car_plate
	rec["bought_at"] = car_bought_at if Locations.is_known(car_bought_at) else Locations.CALIFORNIA
	rec["fuel"] = fuel
	rec["engine_id"] = equipped_engine_id
	rec["gearbox_id"] = equipped_gearbox_id
	rec["gearbox_bolts"] = gearbox_bolts.duplicate()
	rec["wheel_id"] = equipped_wheel_id
	rec["part_ids"] = equipped_part_ids.duplicate()
	rec["slot_parts"] = slot_part_ids.duplicate()
	rec["engine_bolts"] = engine_bolts.duplicate(true)
	rec["plug_wires"] = plug_wires
	rec["front_drive"] = front_drive
	rec["engine_tune"] = engine_tune
	_settle_conditions(rec)
	car_records[current_car_id] = rec
	_own_fitted_parts()
	_trim_spare_conditions()


func _apply_fields_from_record(instance_id: String) -> void:
	var existing: Variant = car_records.get(instance_id, null)
	if typeof(existing) != TYPE_DICTIONARY:
		var model := car_model_id(instance_id)
		if model.is_empty():
			model = instance_id
		car_records[instance_id] = _make_car_record(model, _listed_color(model))
	var rec: Dictionary = car_records[instance_id]
	var paint: Variant = rec.get("color", car_color)
	if paint is Color:
		car_color = paint
	var cove_paint: Variant = rec.get("cove_color", NO_COVE_PAINT)
	car_cove_color = cove_paint if cove_paint is Color else NO_COVE_PAINT
	car_accent_finish = accent_finish_from(rec.get("accent_finish", ""))
	car_paint_finish = paint_finish_from(rec.get("paint_finish", "gloss"))
	car_roof_chopped = bool(rec.get("roof_chopped", false))
	bumpers_off = bumper_ends(rec.get("bumpers_off", []))
	hardtop_off = bool(rec.get("hardtop_off", false))
	car_plate = _plate_of(rec, instance_id)
	car_bought_at = _bought_at_of(rec)
	fuel = float(rec.get("fuel", DEFAULT_TANK_L))
	equipped_engine_id = str(rec.get("engine_id", equipped_engine_id))
	equipped_gearbox_id = str(rec.get("gearbox_id", equipped_gearbox_id))
	gearbox_bolts = _bolts_from(rec.get("gearbox_bolts", null))
	equipped_wheel_id = str(rec.get("wheel_id", equipped_wheel_id))
	equipped_part_ids = _string_array(rec.get("part_ids", []))
	slot_part_ids = _slots_from(rec.get("slot_parts", null))
	_settle_slot_parts()
	slot_part_ids = _slots_from(slot_part_ids)
	if equipped_engine_id == NO_ENGINE_ID:
		_clear_engine_parts(slot_part_ids)
	if exhaust_in_one():
		for slot in EXHAUST_SLOTS:
			slot_part_ids[slot] = NO_PART_ID
	engine_bolts = _hood_bolts_from(rec.get("engine_bolts", null))
	plug_wires = bool(rec.get("plug_wires", true))
	front_drive = bool(rec.get("front_drive", true))
	engine_tune = clampi(int(rec.get("engine_tune", ENGINE_TUNE_DEFAULT)), ENGINE_TUNE_MIN, ENGINE_TUNE_MAX)


func _cars_for_save() -> Dictionary:
	_sync_record_from_active()
	var out := {}
	for raw_id: String in car_records.keys():
		var stored: Variant = car_records[raw_id]
		if typeof(stored) != TYPE_DICTIONARY:
			continue
		out[str(raw_id)] = _record_to_save(stored, car_model_id(str(raw_id)))
	return out


func _record_to_save(rec: Dictionary, model_id: String) -> Dictionary:
	var paint: Color = car_color
	var stored_paint: Variant = rec.get("color", null)
	if stored_paint is Color:
		paint = stored_paint
	var cove_paint: Color = NO_COVE_PAINT
	var stored_cove: Variant = rec.get("cove_color", null)
	if stored_cove is Color:
		cove_paint = stored_cove
	var row := {
		"model_id": str(rec.get("model_id", model_id)),
		"color": [paint.r, paint.g, paint.b, paint.a],
		"cove_color": [cove_paint.r, cove_paint.g, cove_paint.b, cove_paint.a],
		"accent_finish": accent_finish_from(rec.get("accent_finish", "")),
		"paint_finish": paint_finish_from(rec.get("paint_finish", "gloss")),
		"roof_chopped": bool(rec.get("roof_chopped", false)),
		"bumpers_off": bumper_ends(rec.get("bumpers_off", [])),
		"hardtop_off": bool(rec.get("hardtop_off", false)),
		"plate": str(rec.get("plate", "")),
		"bought_at": _bought_at_of(rec),
		"fuel": float(rec.get("fuel", fuel)),
		"engine_id": str(rec.get("engine_id", "")),
		"gearbox_id": str(rec.get("gearbox_id", "")),
		"gearbox_bolts": _bolts_from(rec.get("gearbox_bolts", null)),
		"wheel_id": str(rec.get("wheel_id", "")),
		"part_ids": _string_array(rec.get("part_ids", [])),
		"slot_parts": _slots_from(rec.get("slot_parts", null)),
		"engine_bolts": _hood_bolts_from(rec.get("engine_bolts", null)),
		"plug_wires": bool(rec.get("plug_wires", true)),
		"front_drive": bool(rec.get("front_drive", true)),
		"engine_tune": int(rec.get("engine_tune", ENGINE_TUNE_DEFAULT)),
	}
	if rec.has("conditions"):
		row["conditions"] = _mount_conditions_from(rec["conditions"])
	return row


func _load_saved_cars(d: Dictionary) -> void:
	car_records.clear()
	var saved: Variant = d.get("cars", null)
	if typeof(saved) == TYPE_DICTIONARY:
		var rows: Dictionary = saved
		for key: String in rows.keys():
			var row: Variant = rows[key]
			if typeof(row) != TYPE_DICTIONARY:
				continue
			var instance_id := _migrate_car_id(str(key))
			var row_d: Dictionary = row
			var model := str(row_d.get("model_id", ""))
			if model.is_empty():
				model = instance_id
			else:
				model = _migrate_car_id(model)
			car_records[instance_id] = _record_from_save(row_d, model, int(d.get("version", 0)))
			_grant_swap_mounts(car_records[instance_id])
			_note_instance_serial(instance_id)
	var kept: Array[String] = []
	for car_id in owned_car_ids:
		if not car_records.has(car_id):
			var model := car_model_id(car_id)
			if model.is_empty():
				model = car_id
			if listing_by_id(USED_CARS, model).is_empty():
				continue
			car_records[car_id] = _make_car_record(model, _listed_color(model))
		kept.append(car_id)
		_note_instance_serial(car_id)
	owned_car_ids = kept
	if owned_car_ids.is_empty():
		current_car_id = ""
		return
	if not owned_car_ids.has(current_car_id):
		current_car_id = owned_car_ids[0]
	_apply_fields_from_record(current_car_id)


## A car whose engine is another make's (from a save from before makes, or won off a
## rival) gets the mounts for it, as if whoever swapped it in had fitted them. With `own`
## the mounts are counted as owned here; a car still being added owns them with the rest.
func _grant_swap_mounts(rec: Dictionary, own: bool = true) -> void:
	var engine := listing_by_id(ENGINES, str(rec.get("engine_id", "")))
	var bolt_ons := _string_array(rec.get("part_ids", []))
	if engine.is_empty() or engine_fits_car(engine, car_make(str(rec.get("model_id", ""))), mounted_families(bolt_ons)):
		return
	var mounts := mounts_for(engine_family(engine))
	if mounts.is_empty():
		return
	bolt_ons.append(mounts)
	rec["part_ids"] = bolt_ons
	if own:
		owned_part_ids.append(mounts)


## Whether an engine of `family` in a save of `version` is from before the family had its
## `FAMILY_ONLY_SLOTS`.
func _before_family_only(family: String, version: int) -> bool:
	return version < int(FAMILY_ONLY_SINCE.get(family, 0))


## A spare engine from a save before its family had `FAMILY_ONLY_SLOTS` had those parts on
## it.
func _grant_family_only_parts(version: int) -> void:
	for engine in spare_engines():
		if not _before_family_only(engine_family(engine), version):
			continue
		var engine_id := str(engine.get("id", ""))
		var stock := stock_slot_parts(engine_id, "")
		for slot in FAMILY_ONLY_SLOTS:
			if str(stock[slot]) != NO_PART_ID:
				for i in free_spare_count("engine", engine_id):
					owned_part_ids.append(str(stock[slot]))
	for heads_id: String in COVERS_FROM_HEADS:
		if _before_family_only(engine_family(listing_by_id(PARTS, heads_id)), version):
			for i in spare_count(heads_id):
				owned_part_ids.append(str(COVERS_FROM_HEADS[heads_id]))
	# A car with its heads off had its valve covers on them, in spare parts.
	for rec: Dictionary in car_records.values():
		var engine_id := str(rec["engine_id"])
		var covers := str(stock_slot_parts(engine_id, "")[SLOT_COVERS])
		if covers != NO_PART_ID and str(rec["slot_parts"][SLOT_HEADS]) == NO_PART_ID \
				and _before_family_only(engine_family(listing_by_id(ENGINES, engine_id)), version):
			owned_part_ids.append(covers)


## A car from a save of `version`.
func _record_from_save(row: Dictionary, model_id: String, version: int = SAVE_VERSION) -> Dictionary:
	var rec := {
		"model_id": model_id,
		"color": _color_from_save(row.get("color", null), car_color),
		"cove_color": _color_from_save(row.get("cove_color", null), NO_COVE_PAINT),
		"accent_finish": accent_finish_from(row.get("accent_finish", "")),
		"paint_finish": paint_finish_from(row.get("paint_finish", "gloss")),
		"roof_chopped": bool(row.get("roof_chopped", false)),
		"bumpers_off": bumper_ends(row.get("bumpers_off", [])),
		"hardtop_off": bool(row.get("hardtop_off", false)),
		"plate": _LicensePlate.normalize(str(row.get("plate", ""))),
		"bought_at": _bought_at_of(row),
		"fuel": float(row.get("fuel", DEFAULT_TANK_L)),
		"engine_id": str(row.get("engine_id", "")),
		"gearbox_id": str(row.get("gearbox_id", "")),
		"gearbox_bolts": _bolts_from(row.get("gearbox_bolts", null)),
		"wheel_id": str(row.get("wheel_id", "")),
		"part_ids": _string_array(row.get("part_ids", [])),
		"slot_parts": _slots_from(row.get("slot_parts", null)),
		"engine_bolts": _hood_bolts_from(row.get("engine_bolts", null)),
		"plug_wires": bool(row.get("plug_wires", true)),
		"front_drive": bool(row.get("front_drive", true)),
		"engine_tune": clampi(int(row.get("engine_tune", ENGINE_TUNE_DEFAULT)), ENGINE_TUNE_MIN, ENGINE_TUNE_MAX),
	}
	if row.has("conditions"):
		rec["conditions"] = _mount_conditions_from(row["conditions"])
	_move_record_bolt_ons_to_slots(rec)
	var listed: Variant = row.get("slot_parts", {})
	if typeof(listed) == TYPE_DICTIONARY:
		# An empty slot in a save from before the family had it is not a part taken off.
		if _before_family_only(engine_family(listing_by_id(ENGINES, str(rec["engine_id"]))), version):
			listed = {}
			var slots: Dictionary = rec["slot_parts"]
			if COVERS_FROM_HEADS.has(slots[SLOT_HEADS]):
				slots[SLOT_COVERS] = str(COVERS_FROM_HEADS[slots[SLOT_HEADS]])
		_fill_family_only(rec["slot_parts"], str(rec["engine_id"]), listed)
	if rec["engine_id"] == NO_ENGINE_ID:
		_clear_record_engine_parts(rec)
	return rec


## Older saves keep some parts that now have a slot with the bolt-ons (see
## `_settle_slot_parts()`, the same for the car in the bay). The stock part in that slot
## is only a stand-in and is not owned yet.
func _move_record_bolt_ons_to_slots(rec: Dictionary) -> void:
	var slots: Dictionary = rec["slot_parts"]
	var conditions: Dictionary = rec.get("conditions", {})
	var kept: Array[String] = []
	for part_id in _string_array(rec.get("part_ids", [])):
		var slot := part_slot(part_id)
		if slot.is_empty():
			kept.append(part_id)
			continue
		slots[slot] = part_id
		if conditions.has("bolt:" + part_id):
			conditions["slot:" + slot] = conditions["bolt:" + part_id]
			conditions.erase("bolt:" + part_id)
	rec["part_ids"] = kept


func _note_instance_serial(instance_id: String) -> void:
	if not instance_id.begins_with("car-"):
		return
	var serial := instance_id.substr(4).to_int()
	if serial >= _next_car_serial:
		_next_car_serial = serial + 1


func _color_from_save(value: Variant, fallback: Color) -> Color:
	if typeof(value) != TYPE_ARRAY or (value as Array).size() < 3:
		return fallback
	var nums: Array = value
	var a := 1.0
	if nums.size() >= 4:
		a = float(nums[3])
	return Color(float(nums[0]), float(nums[1]), float(nums[2]), a)


func _migrate_car_id(car_id: String) -> String:
	if car_id == "basic":
		return "corvette-1960"
	# Listed as a 1962 (and named a 1961) at first; it is a 1960.
	if car_id == "corvette-1962":
		return "corvette-1960"
	if car_id == "vette-1956":
		return DEFAULT_CAR_ID
	# Listed as a 1951 at first; it is a 1950.
	if car_id == "studebaker-champion-1951":
		return "studebaker-champion-1950"
	return car_id


func _string_array(value: Variant) -> Array[String]:
	var out: Array[String] = []
	if typeof(value) != TYPE_ARRAY:
		return out
	for item: Variant in value:
		out.append(str(item))
	return out


## A town scene opens in the saved town. Old paths from before the towns had their own
## folders, and a path that names the other town, both follow `location`.
func _migrate_scene_path(path: String) -> String:
	var scene_name := path.get_file().get_basename()
	if scene_name == "opponent_select":
		scene_name = "drive-in"
	match scene_name:
		"garage", "gas_station", "drive-in", "cruise":
			return Locations.scene(location, scene_name)
		"royal_rods":
			return Locations.scene(Locations.CALIFORNIA, "royal_rods")
		"house_of_pleasure":
			return Locations.scene(Locations.ST_LOUIS, "house_of_pleasure")
		_:
			return path


## Play the short city drive from one place to another, then open `destination_scene`.
## With skip_cruise set it opens `destination_scene` at once, as Space does during the drive.
func begin_cruise(from_poi: String, to_poi: String, destination_scene: String) -> void:
	travel_to = ""
	roam_from_poi = ""
	roam_travel_speed = 0.0
	roam_travel_lane_offset = 0.0
	roam_travel_rel_yaw = 0.0
	roam_travel_gear = 0
	current_scene_path = destination_scene
	var tree := get_tree()
	if skip_cruise:
		cruise_from_poi = ""
		cruise_to_poi = ""
		cruise_scene = ""
		if tree != null:
			tree.change_scene_to_file(destination_scene)
		return
	cruise_from_poi = from_poi
	cruise_to_poi = to_poi
	cruise_scene = destination_scene
	if tree != null:
		tree.change_scene_to_file(scene_cruise())


## Drive out to the highway at the edge of town, then in from the other town's highway to its garage.
## With skip_cruise set it opens that garage at once.
func begin_travel() -> void:
	var dest := Locations.other(location)
	if dest.is_empty():
		return
	travel_to = dest
	roam_from_poi = ""
	roam_travel_speed = 0.0
	roam_travel_lane_offset = 0.0
	roam_travel_rel_yaw = 0.0
	roam_travel_gear = 0
	var tree := get_tree()
	if skip_cruise:
		arrive_travel()
		return
	cruise_from_poi = POI_GARAGE
	cruise_to_poi = POI_HIGHWAY
	cruise_scene = ""
	if tree != null:
		tree.change_scene_to_file(scene_cruise())


## The out-of-town drive is over. `travel_to` becomes the current town, the car drives in from its
## highway, and rolls into its garage.
func arrive_travel() -> void:
	var dest := travel_to
	travel_to = ""
	cruise_from_poi = ""
	cruise_to_poi = ""
	cruise_scene = ""
	if not Locations.is_known(dest):
		return
	location = dest
	drive_into_garage = true
	begin_cruise(POI_HIGHWAY, POI_GARAGE, scene_garage())


## Drive the city yourself, starting in front of `from_poi`. A place opens when the car pulls up to it.
func begin_roam(from_poi: String) -> void:
	travel_to = ""
	cruise_from_poi = ""
	cruise_to_poi = ""
	cruise_scene = ""
	roam_from_poi = from_poi
	var tree := get_tree()
	if tree != null:
		tree.change_scene_to_file(scene_cruise())


func go_to_saved_scene(tree: SceneTree) -> void:
	if is_ruined():
		finish_run()
		return
	var path := current_scene_path
	if path.is_empty() or not ResourceLoader.exists(path):
		path = scene_garage()
	tree.change_scene_to_file(path)


func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("display", "fullscreen", _get_fullscreen())
	cfg.set_value("audio", "master_db", AudioServer.get_bus_volume_db(0))
	cfg.set_value("audio", "music_volume", music_volume)
	cfg.set_value("audio", "music_enabled", music_enabled)
	cfg.set_value("game", "arcade_drive", arcade_drive)
	cfg.set_value("game", "auto_clutch", auto_clutch)
	cfg.set_value("game", "imperial_units", imperial_units)
	cfg.set_value("game", "skip_cruise", skip_cruise)
	cfg.set_value("navigation", "draw_route", nav_draw_route)
	cfg.set_value("navigation", "auto_indicators", nav_auto_indicators)
	cfg.set_value("navigation", "destination_arrow", nav_destination_arrow)
	cfg.set_value("navigation", "minimap_police", minimap_police)
	cfg.set_value("input", "controller", controller_bindings)
	cfg.set_value("input", "steer_sensitivity", steer_sensitivity)
	cfg.set_value("input", "mouse_steering_enabled", mouse_steering_enabled)
	cfg.set_value("input", "mouse_pedals_enabled", mouse_pedals_enabled)
	cfg.set_value("input", "mouse_steering_sensitivity", mouse_steering_sensitivity)
	cfg.set_value("input", "mouse_pedals_sensitivity", mouse_pedals_sensitivity)
	cfg.set_value("input", "rumble_strength", rumble_strength)
	cfg.set_value("display", "hud_items", hud_items)
	cfg.set_value("display", "hud_size", hud_size)
	cfg.set_value("display", "retro_mode", retro_mode)
	cfg.set_value("display", "retro_high", retro_high)
	if cfg.has_section_key("display", "matrix_mode"):
		cfg.erase_section_key("display", "matrix_mode")
	cfg.set_value("input", "keys", control_keys)
	cfg.set_value("input", "pad", control_pad)
	cfg.save(SETTINGS_PATH)


func load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	if cfg.has_section_key("display", "fullscreen"):
		var fs: bool = cfg.get_value("display", "fullscreen")
		DisplayServer.window_set_mode(
			DisplayServer.WINDOW_MODE_FULLSCREEN if fs else DisplayServer.WINDOW_MODE_WINDOWED
		)
	if cfg.has_section_key("audio", "master_db"):
		AudioServer.set_bus_volume_db(0, float(cfg.get_value("audio", "master_db")))
	if cfg.has_section_key("audio", "music_volume"):
		music_volume = clampf(float(cfg.get_value("audio", "music_volume")), 0.0, 1.0)
	if cfg.has_section_key("audio", "music_enabled"):
		music_enabled = bool(cfg.get_value("audio", "music_enabled"))
	_apply_music_volume()
	if cfg.has_section_key("game", "arcade_drive"):
		arcade_drive = bool(cfg.get_value("game", "arcade_drive"))
	auto_clutch = bool(cfg.get_value("game", "auto_clutch", true))
	if cfg.has_section_key("game", "imperial_units"):
		imperial_units = bool(cfg.get_value("game", "imperial_units"))
	skip_cruise = bool(cfg.get_value("game", "skip_cruise", false))
	nav_draw_route = bool(cfg.get_value("navigation", "draw_route", true))
	nav_auto_indicators = bool(cfg.get_value("navigation", "auto_indicators", true))
	nav_destination_arrow = bool(cfg.get_value("navigation", "destination_arrow", true))
	minimap_police = bool(cfg.get_value("navigation", "minimap_police", true))
	if cfg.get_value("input", "controller", {}) is Dictionary:
		controller_bindings = cfg.get_value("input", "controller", {})
	steer_sensitivity = float(cfg.get_value("input", "steer_sensitivity", steer_sensitivity))
	mouse_steering_enabled = bool(cfg.get_value("input", "mouse_steering_enabled", false))
	mouse_pedals_enabled = bool(cfg.get_value("input", "mouse_pedals_enabled", false))
	mouse_steering_sensitivity = clampf(float(cfg.get_value("input", "mouse_steering_sensitivity", 1.0)), 0.25, 3.0)
	mouse_pedals_sensitivity = clampf(float(cfg.get_value("input", "mouse_pedals_sensitivity", 1.0)), 0.25, 3.0)
	if cfg.get_value("input", "keys", {}) is Dictionary:
		control_keys = cfg.get_value("input", "keys", {})
	if cfg.get_value("input", "pad", {}) is Dictionary:
		control_pad = cfg.get_value("input", "pad", {})
	rumble_strength = clampf(float(cfg.get_value("input", "rumble_strength", rumble_strength)), 0.0, 1.0)
	if cfg.get_value("display", "hud_items", {}) is Dictionary:
		hud_items = cfg.get_value("display", "hud_items", {})
	hud_size = clampf(float(cfg.get_value("display", "hud_size", hud_size)), 0.6, 1.0)
	if cfg.has_section_key("display", "retro_mode"):
		retro_mode = bool(cfg.get_value("display", "retro_mode"))
	else:
		retro_mode = bool(cfg.get_value("display", "matrix_mode", false))
	retro_high = bool(cfg.get_value("display", "retro_high", true))


func hud_shows(item: String) -> bool:
	return bool(hud_items.get(item, true))


## Where the mouse is, or a gamepad's pointer when that is in use.
func pointer_position(viewport: Viewport) -> Vector2:
	return _gamepad.pointer_position(viewport)


func toggle_music() -> void:
	set_music_enabled(not music_enabled)


func set_music_enabled(enabled: bool) -> void:
	music_enabled = enabled
	save_settings()
	update_music()


func set_arcade_drive(enabled: bool) -> void:
	arcade_drive = enabled
	save_settings()


func set_auto_clutch(enabled: bool) -> void:
	auto_clutch = enabled
	save_settings()


func set_imperial_units(enabled: bool) -> void:
	imperial_units = enabled
	save_settings()


func set_skip_cruise(enabled: bool) -> void:
	skip_cruise = enabled
	save_settings()


func set_nav_draw_route(enabled: bool) -> void:
	nav_draw_route = enabled
	save_settings()


func set_nav_auto_indicators(enabled: bool) -> void:
	nav_auto_indicators = enabled
	save_settings()


func set_nav_destination_arrow(enabled: bool) -> void:
	nav_destination_arrow = enabled
	save_settings()


func set_minimap_police(enabled: bool) -> void:
	minimap_police = enabled
	save_settings()


func set_retro_mode(enabled: bool) -> void:
	retro_mode = enabled
	var layer := get_node_or_null(^"RetroMode")
	if layer != null:
		layer.call(&"set_enabled", enabled)


func set_retro_high(high: bool) -> void:
	retro_high = high
	var layer := get_node_or_null(^"RetroMode")
	if layer != null:
		layer.call(&"apply_resolution")


## 0 is off, 1 is high, 2 is low.
func retro_position() -> int:
	if not retro_mode:
		return 0
	return 1 if retro_high else 2


func retro_switch_text() -> String:
	match retro_position():
		1:
			return "Retro: high"
		2:
			return "Retro: low"
		_:
			return "Retro: off"


## One step around off, high, low.
func cycle_retro() -> void:
	set_retro_position((retro_position() + 1) % 3)


func set_retro_position(position: int) -> void:
	if position == 1:
		set_retro_high(true)
		set_retro_mode(true)
	elif position == 2:
		set_retro_high(false)
		set_retro_mode(true)
	else:
		set_retro_mode(false)


func speed_text(kmh: float) -> String:
	return "%.0f mph" % (kmh * MILES_PER_KM) if imperial_units else "%.0f km/h" % kmh


## A part's change to top speed. At least 1 either way, so a small gain does not read as none.
func speed_change_text(kmh: int) -> String:
	if not imperial_units:
		return "%+d km/h" % kmh
	var mph := roundi(kmh * MILES_PER_KM)
	if mph == 0 and kmh != 0:
		mph = signi(kmh)
	return "%+d mph" % mph


func mass_text(kg: float) -> String:
	return "%d lb" % roundi(kg * POUNDS_PER_KG) if imperial_units else "%d kg" % int(kg)


func short_length_text(cm: int) -> String:
	return "%.1f in" % (cm * INCHES_PER_CM) if imperial_units else "%d cm" % cm


## Whole liters, or gallons to a tenth, since a race can take less than one.
func fuel_text(liters: float) -> String:
	return "%.1f gal" % (liters * GALLONS_PER_L) if imperial_units else "%.0f L" % liters


## For fuel while it is being pumped, to a tenth in either unit.
func fuel_fine_text(liters: float) -> String:
	return "%.1f gal" % (liters * GALLONS_PER_L) if imperial_units else "%.1f L" % liters


## What is in the tank out of what it holds.
func tank_text(fine: bool = false) -> String:
	if imperial_units:
		return "%.1f / %.1f gal" % [fuel * GALLONS_PER_L, DEFAULT_TANK_L * GALLONS_PER_L]
	return ("%.1f / %.0f L" if fine else "%.0f / %.0f L") % [fuel, DEFAULT_TANK_L]


func race_distance_text(meters: float) -> String:
	return "%.0f ft" % (meters * FEET_PER_M) if imperial_units else "%.1f m" % meters


func long_distance_text(km: float) -> String:
	return "%.1f mi" % (km * MILES_PER_KM) if imperial_units else "%.1f km" % km


func set_music_volume(value: float) -> void:
	music_volume = clampf(value, 0.0, 1.0)
	_apply_music_volume()


## Dim rides on top of the music volume. Full volume still lands on `dimmed_db`.
func set_music_dimmed(dimmed: bool, dimmed_db: float = -16.0) -> void:
	_music_dimmed = dimmed
	if dimmed:
		_music_dim_db = dimmed_db
	_apply_music_volume()


func _apply_music_volume() -> void:
	if _music_player == null:
		return
	var db := linear_to_db(clampf(music_volume, 0.0001, 1.0))
	if _music_dimmed:
		db += _music_dim_db
	_music_player.volume_db = db


## This node pauses with the game, so the broadcasts pause with it too.
func _process(delta: float) -> void:
	_radio_time += delta
	decay_meals(delta)
	if _music_track != RADIO_STATIC:
		return
	_fill_static()


func update_music() -> void:
	var scene_path := _music_scene_path()
	if scene_path == SCENE_RACE:
		_play_track(MUSIC_RACE, 0.0, "", -1.0, true)
		return
	if not music_enabled:
		_stop_music()
		return
	var station := radio_station_at(radio_frequency)
	if station.is_empty():
		if RADIO_STATIONS.is_empty():
			_play_track(MUSIC_GARAGE, 0.0, "", -1.0, true)
		else:
			_play_static()
		return
	var air := _broadcast_at(str(station.get("id", "")))
	if air.is_empty():
		_play_static()
		return
	_play_track(str(air["path"]), float(air["offset"]), str(station.get("id", "")), float(air["start"]), false)


func _stop_music() -> void:
	if _music_player != null:
		_music_player.stop()
	_music_track = ""
	_music_station = ""
	_music_entry_start = -1.0


func _play_track(path: String, offset: float, station_id: String, entry_start: float, loop: bool) -> void:
	if _music_player == null:
		return
	if _music_track == path and _music_station == station_id and _music_player.playing:
		return
	var stream := _open_music(path)
	if stream == null:
		push_warning("Music track missing: " + path)
		return
	_arm_music_loop(stream, loop)
	_music_player.stream = stream
	var length := stream.get_length()
	var from := offset
	if length > 0.05:
		from = clampf(offset, 0.0, length - 0.05)
	_music_player.play(maxf(from, 0.0))
	_music_track = path
	_music_station = station_id
	_music_entry_start = entry_start


func _open_music(track: String) -> AudioStream:
	var lower := track.to_lower()
	if lower.ends_with(".mid") or lower.ends_with(".midi"):
		return _MidiSong.stream(track)
	var loaded: Variant = load(track)
	return loaded as AudioStream


func _arm_music_loop(stream: AudioStream, loop: bool) -> void:
	if stream is AudioStreamMP3:
		(stream as AudioStreamMP3).loop = loop
		return
	if stream is AudioStreamWAV:
		var wav := stream as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD if loop else AudioStreamWAV.LOOP_DISABLED
		wav.loop_begin = 0
		var frames := wav.data.size() / 2
		if wav.stereo:
			frames /= 2
		wav.loop_end = maxi(frames, 1)


func _music_scene_path() -> String:
	var scene_path := current_scene_path
	var tree := get_tree()
	if tree != null and tree.current_scene != null:
		var loaded := tree.current_scene.scene_file_path
		if not loaded.is_empty():
			scene_path = loaded
	return scene_path


func _on_music_finished() -> void:
	if not music_enabled or _music_station.is_empty() or _music_track == MUSIC_RACE or _music_track == RADIO_STATIC or _music_track.is_empty():
		return
	var air := _broadcast_at(_music_station)
	if air.is_empty():
		_music_track = ""
		update_music()
		return
	if str(air["path"]) == _music_track and is_equal_approx(float(air["start"]), _music_entry_start):
		air = _broadcast_after(_music_station, _music_entry_start)
	_music_track = ""
	if air.is_empty():
		update_music()
		return
	_play_track(str(air["path"]), float(air["offset"]), _music_station, float(air["start"]), false)


## A new game restarts the broadcasts. The game opens on preset 1, playing garage.mp3 from the top.
func _reset_radio_broadcast(seed_value: int = -1) -> void:
	_broadcasts.clear()
	_radio_time = 0.0
	_music_entry_start = -1.0
	_music_track = ""
	_music_station = ""
	if seed_value > 0:
		_radio_seed = seed_value
	else:
		_radio_seed = randi()
		if _radio_seed == 0:
			_radio_seed = 1


## The opening station begins with garage.mp3 at the start of the song.
func _prime_start_track() -> void:
	var station := radio_station_at(radio_frequency)
	if station.is_empty():
		return
	var station_id := str(station.get("id", ""))
	if _station_first_news(station_id) <= 0.0 and not _station_news(station_id).is_empty():
		return
	var chosen := MUSIC_GARAGE
	for song: String in _station_songs(station_id):
		if song.ends_with("garage.mp3"):
			chosen = song
			break
	var cast := _broadcast_for(station_id)
	var duration := _song_length(chosen)
	cast["skew"] = 0.0
	cast["entries"] = [{"path": chosen, "start": 0.0, "duration": duration}]
	cast["filled"] = duration
	cast["last"] = chosen
	cast["primed"] = true


## What `station_id` is broadcasting at the radio clock: path, offset, duration, start.
func _broadcast_at(station_id: String) -> Dictionary:
	var songs := _station_songs(station_id)
	if songs.is_empty():
		return {}
	var cast := _broadcast_for(station_id)
	_fill_schedule(cast, songs, _station_news(station_id), _radio_time + float(cast["skew"]))
	var at := _radio_time + float(cast["skew"])
	var entries: Array = cast["entries"]
	for entry: Variant in entries:
		var row: Dictionary = entry
		var start := float(row["start"])
		var duration := float(row["duration"])
		if at >= start and at < start + duration:
			return {"path": str(row["path"]), "offset": at - start, "duration": duration, "start": start}
	if entries.is_empty():
		return {}
	var last: Dictionary = entries.back()
	return {
		"path": str(last["path"]),
		"offset": maxf(float(last["duration"]) - 0.05, 0.0),
		"duration": float(last["duration"]),
		"start": float(last["start"]),
	}


## The song that follows the slot which starts at `entry_start`.
func _broadcast_after(station_id: String, entry_start: float) -> Dictionary:
	var songs := _station_songs(station_id)
	if songs.is_empty():
		return {}
	var cast := _broadcast_for(station_id)
	var news := _station_news(station_id)
	_fill_schedule(cast, songs, news, entry_start + float(cast["skew"]) + 1.0)
	var entries: Array = cast["entries"]
	for i in entries.size():
		var row: Dictionary = entries[i]
		if not is_equal_approx(float(row["start"]), entry_start):
			continue
		if i + 1 >= entries.size():
			_fill_schedule(cast, songs, news, float(cast["filled"]) + 1.0)
			entries = cast["entries"]
		if i + 1 >= entries.size():
			return {}
		var nxt: Dictionary = entries[i + 1]
		return {"path": str(nxt["path"]), "offset": 0.0, "duration": float(nxt["duration"]), "start": float(nxt["start"])}
	return _broadcast_at(station_id)


func _broadcast_for(station_id: String) -> Dictionary:
	if _radio_seed == 0:
		_radio_seed = 1
	if _broadcasts.has(station_id):
		var found: Variant = _broadcasts[station_id]
		if typeof(found) == TYPE_DICTIONARY:
			return found
	var rng := RandomNumberGenerator.new()
	rng.seed = _radio_seed ^ hash(station_id)
	var every := _station_news_every(station_id)
	var first := _station_first_news(station_id)
	var cast := {
		"rng": rng,
		"entries": [],
		"filled": 0.0,
		"last": "",
		"skew": 0.0,
		"primed": false,
		"news_due": first,
		"news_every": every,
		"news_first": first,
		"last_news": "",
	}
	_broadcasts[station_id] = cast
	return cast


func _fill_schedule(cast: Dictionary, songs: Array[String], news: Array[String], until: float) -> void:
	if songs.is_empty():
		return
	if not bool(cast["primed"]):
		if not news.is_empty() and float(cast["news_due"]) <= 0.0:
			var opening := _pick_news(cast, news)
			var opening_duration := _song_length(opening)
			cast["skew"] = 0.0
			cast["entries"] = [{"path": opening, "start": 0.0, "duration": opening_duration, "news": true}]
			cast["filled"] = opening_duration
			cast["news_due"] = opening_duration + float(cast["news_every"])
		else:
			var first := _pick_song(cast, songs)
			var first_duration := _song_length(first)
			var rng: RandomNumberGenerator = cast["rng"]
			cast["skew"] = rng.randf() * first_duration
			cast["entries"] = [{"path": first, "start": 0.0, "duration": first_duration}]
			cast["filled"] = first_duration
		cast["primed"] = true
	var guard := 0
	while float(cast["filled"]) < until + 0.5 and guard < 10000:
		var bulletin := not news.is_empty() and float(cast["filled"]) >= float(cast["news_due"])
		var path := _pick_news(cast, news) if bulletin else _pick_song(cast, songs)
		var duration := _song_length(path)
		var entries: Array = cast["entries"]
		var start := float(cast["filled"])
		entries.append({"path": path, "start": start, "duration": duration, "news": bulletin})
		cast["filled"] = start + duration
		if bulletin:
			cast["news_due"] = float(cast["filled"]) + float(cast["news_every"])
		guard += 1


func _pick_news(cast: Dictionary, news: Array[String]) -> String:
	var rng: RandomNumberGenerator = cast["rng"]
	var last := str(cast["last_news"])
	var choices: Array[String] = []
	for item: String in news:
		if item != last:
			choices.append(item)
	if choices.is_empty():
		choices = news
	var pick := choices[rng.randi_range(0, choices.size() - 1)]
	cast["last_news"] = pick
	return pick


func _pick_song(cast: Dictionary, songs: Array[String]) -> String:
	var rng: RandomNumberGenerator = cast["rng"]
	if songs.size() == 1:
		cast["last"] = songs[0]
		return songs[0]
	var pick := songs[rng.randi_range(0, songs.size() - 1)]
	var spins := 0
	while pick == str(cast["last"]) and spins < 6:
		pick = songs[rng.randi_range(0, songs.size() - 1)]
		spins += 1
	cast["last"] = pick
	return pick


func _song_length(path: String) -> float:
	if _song_lengths.has(path):
		return float(_song_lengths[path])
	var stream := _open_music(path)
	var length := 0.0
	if stream != null:
		length = stream.get_length()
	if length < 0.5:
		length = 30.0
	_song_lengths[path] = length
	return length


func _station_first_news(station_id: String) -> float:
	for station: Dictionary in RADIO_STATIONS:
		if str(station.get("id", "")) != station_id:
			continue
		return float(station.get("first_news", _station_news_every(station_id)))
	return _station_news_every(station_id)


func _station_news_every(station_id: String) -> float:
	for station: Dictionary in RADIO_STATIONS:
		if str(station.get("id", "")) != station_id:
			continue
		return float(station.get("news_interval", _RadioRegister.NEWS_EVERY))
	return _RadioRegister.NEWS_EVERY


func _station_news(station_id: String) -> Array[String]:
	var bulletins: Array[String] = []
	for station: Dictionary in RADIO_STATIONS:
		if str(station.get("id", "")) != station_id:
			continue
		var raw: Variant = station.get("news", [])
		if typeof(raw) != TYPE_ARRAY:
			return bulletins
		for item: Variant in raw:
			var path := str(item)
			if not path.is_empty():
				bulletins.append(path)
		return bulletins
	return bulletins


func _station_songs(station_id: String) -> Array[String]:
	var songs: Array[String] = []
	for station: Dictionary in RADIO_STATIONS:
		if str(station.get("id", "")) != station_id:
			continue
		var raw: Variant = station.get("songs", [])
		if typeof(raw) != TYPE_ARRAY:
			return songs
		for item: Variant in raw:
			var path := str(item)
			if not path.is_empty():
				songs.append(path)
		return songs
	return songs


## Between stations the dial keeps playing, as static. Lower frequencies rumble and pop;
## higher ones open into hiss. The bit mix shifts with the frequency, so two spots are not one loop.
func _play_static() -> void:
	if _music_player == null:
		return
	if _music_track == RADIO_STATIC and _music_player.playing and _music_player.stream is AudioStreamGenerator:
		return
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = 22050
	gen.buffer_length = 0.2
	_music_player.stream = gen
	_music_player.play()
	_music_track = RADIO_STATIC
	_music_station = ""
	_music_entry_start = -1.0
	_fill_static()


func _fill_static() -> void:
	if _music_player == null or not _music_player.playing:
		return
	var playback := _music_player.get_stream_playback() as AudioStreamGeneratorPlayback
	if playback == null:
		return
	var freq := radio_frequency
	var frames := playback.get_frames_available()
	for _i in frames:
		var sample := _static_sample(freq)
		playback.push_frame(Vector2(sample, sample))


func _static_sample(freq: float) -> float:
	var span := maxf(_RadioRegister.FREQ_MAX - _RadioRegister.FREQ_MIN, 1.0)
	var place := clampf((freq - _RadioRegister.FREQ_MIN) / span, 0.0, 1.0)
	_static_state ^= (_static_state << 13) ^ int(freq)
	_static_state ^= _static_state >> 17
	_static_state ^= _static_state << 5
	if _static_state == 0:
		_static_state = 1
	var white := float(_static_state & 65535) / 32768.0 - 1.0
	var openness := lerpf(0.08, 0.82, place)
	_static_low = lerpf(_static_low, white, openness)
	_static_n += 1
	var pop := 0.0
	var gap := 40 + int((1.0 - place) * 180.0)
	if _static_n % gap == 0:
		pop = white * lerpf(0.85, 0.2, place)
	var hiss := white * lerpf(0.2, 0.9, place)
	var body := _static_low * lerpf(0.95, 0.25, place)
	return clampf((body + hiss + pop) * 0.22, -1.0, 1.0)


## A short run from a fixed start, so two dial positions can be compared.
func _static_preview(freq: float) -> PackedFloat32Array:
	var saved_state := _static_state
	var saved_low := _static_low
	var saved_n := _static_n
	_static_state = 0x6b8b4567
	_static_low = 0.0
	_static_n = 0
	var out := PackedFloat32Array()
	out.resize(32)
	for i in out.size():
		out[i] = _static_sample(freq)
	_static_state = saved_state
	_static_low = saved_low
	_static_n = saved_n
	return out


func _get_fullscreen() -> bool:
	return DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
