class_name CarPopularity
extends RefCounted

## How often each car shows up on a town's drive-in lot.
## Weights are relative integers for cars that belong in that town's pool.
## California: SoCal hot-rod / kustom scene — Deuce coupe, Bel Air, Nomad, Corvettes.
## St. Louis: 1972 Midwest — F-100 and C10 trucks, Impalas, Challengers; Superbird/Cobra rare.
## Detroit (future): Motor City hometown — Packards, Cadillacs, Buicks, Dearborn Fords, Woodward muscle.

const CAR_DIR := "res://assets/cars/"

const WEIGHTS := {
	Locations.CALIFORNIA: {
		"ford-coupe-1932": 10,
		"chevy-bel-air-1954": 9,
		"chevy-nomad-1956": 8,
		"sr1-corvette-1956": 8,
		"corvette-1960": 7,
		"vw-beetle-1967": 6,
		"fairlane-1957": 5,
		"ford-custom-1950": 5,
		"cadillac-series-62-1949": 4,
		"buick-super-convertible-1952": 4,
		"chevy-styleline-1950": 4,
		"packard-caribbean-1955": 3,
		"packard-clipper-1955": 3,
		"buick-special-1952": 3,
		"hudson-hornet-1951": 2,
		"studebaker-starliner-1953": 3,
		"studebaker-champion-1950": 2,
		"ford-f100-panel-1956": 2,
		"syrena-sport-1960": 2,
	},
	Locations.ST_LOUIS: {
		"ford-f100-1970": 10,
		"chevy-impala-1967": 9,
		"chevy-c10-1963": 8,
		"dodge-challenger-1970": 7,
		"fairlane-1957": 5,
		"chevy-bel-air-1954": 4,
		"jeep-dispatcher-1965": 4,
		"vw-beetle-1967": 4,
		"corvette-1960": 4,
		"ford-coupe-1932": 2,
		"studebaker-starliner-1953": 2,
		"sr1-corvette-1956": 2,
		"plymouth-superbird-1970": 2,
		"shelby-cobra-1965": 1,
		"syrena-sport-1960": 1,
	},
	Locations.DETROIT: {
		"ford-f100-1970": 9,
		"packard-clipper-1955": 8,
		"cadillac-series-62-1949": 8,
		"dodge-challenger-1970": 8,
		"chevy-impala-1967": 7,
		"corvette-1960": 7,
		"packard-caribbean-1955": 7,
		"packard-patrician-1955": 6,
		"fairlane-1957": 6,
		"buick-special-1952": 6,
		"buick-super-convertible-1952": 6,
		"plymouth-superbird-1970": 6,
		"chevy-bel-air-1954": 5,
		"chevy-c10-1963": 5,
		"sr1-corvette-1956": 5,
		"hudson-hornet-1951": 5,
		"ford-coupe-1932": 4,
		"ford-custom-1950": 4,
		"ford-f100-panel-1956": 4,
		"studebaker-starliner-1953": 4,
		"studebaker-champion-1950": 3,
		"jeep-dispatcher-1965": 3,
		"shelby-cobra-1965": 3,
		"chevy-nomad-1956": 3,
		"chevy-styleline-1950": 3,
		"vw-beetle-1967": 2,
		"syrena-sport-1960": 1,
	},
}


static func pool(location: String) -> Array[String]:
	var rows: Dictionary = WEIGHTS.get(location, {})
	var out: Array[String] = []
	for car_id: String in rows.keys():
		out.append(_path(car_id))
	return out


static func weight(location: String, car_id: String) -> int:
	var rows: Dictionary = WEIGHTS.get(location, {})
	return int(rows.get(car_id, 0))


static func pick_unique(location: String, count: int, rng: RandomNumberGenerator = null) -> Array[String]:
	var remaining := _weight_map(location)
	var out: Array[String] = []
	var n := mini(count, remaining.size())
	for _i in n:
		var car_id := _draw(remaining, rng)
		if car_id.is_empty():
			break
		out.append(_path(car_id))
		remaining.erase(car_id)
	return out


static func pick_one(location: String, rng: RandomNumberGenerator = null) -> String:
	var remaining := _weight_map(location)
	var car_id := _draw(remaining, rng)
	if car_id.is_empty():
		return ""
	return _path(car_id)


static func _path(car_id: String) -> String:
	return CAR_DIR + car_id + ".car"


static func _weight_map(location: String) -> Dictionary:
	var rows: Dictionary = WEIGHTS.get(location, {})
	return rows.duplicate()


static func _draw(remaining: Dictionary, rng: RandomNumberGenerator) -> String:
	var total := 0
	for car_id: String in remaining.keys():
		total += maxi(int(remaining[car_id]), 0)
	if total <= 0:
		return ""
	var roll := rng.randi_range(1, total) if rng != null else (randi() % total) + 1
	var seen := 0
	for car_id: String in remaining.keys():
		seen += maxi(int(remaining[car_id]), 0)
		if roll <= seen:
			return car_id
	return ""
