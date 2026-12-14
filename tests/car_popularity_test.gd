extends SceneTree

## Location car weights: California favors hot rods/Corvettes, St. Louis favors the F-100,
## Detroit (future) favors hometown Packards/Cadillacs/Fords.


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	assert(Locations.DETROIT == "detroit")
	assert(Locations.is_known(Locations.DETROIT))
	assert(Locations.display_name(Locations.DETROIT) == "Detroit")
	assert(Locations.other(Locations.CALIFORNIA) == Locations.ST_LOUIS)
	assert(Locations.other(Locations.DETROIT) == "")

	var cal := CarPopularity.pool(Locations.CALIFORNIA)
	var stl := CarPopularity.pool(Locations.ST_LOUIS)
	var det := CarPopularity.pool(Locations.DETROIT)
	assert(cal.size() > 4, "California park pool should be larger than the four stalls")
	assert(stl.size() > 4, "St. Louis park pool should be larger than the four stalls")
	assert(det.size() > 4, "Detroit park pool should be larger than the four stalls")

	assert(CarPopularity.weight(Locations.CALIFORNIA, "ford-coupe-1932")
		> CarPopularity.weight(Locations.CALIFORNIA, "ford-f100-panel-1956"))
	assert(CarPopularity.weight(Locations.CALIFORNIA, "chevy-bel-air-1954")
		> CarPopularity.weight(Locations.CALIFORNIA, "studebaker-champion-1950"))
	assert(CarPopularity.weight(Locations.CALIFORNIA, "sr1-corvette-1956")
		> CarPopularity.weight(Locations.ST_LOUIS, "sr1-corvette-1956"))

	assert(CarPopularity.weight(Locations.ST_LOUIS, "ford-f100-1970")
		> CarPopularity.weight(Locations.ST_LOUIS, "shelby-cobra-1965"))
	assert(CarPopularity.weight(Locations.ST_LOUIS, "ford-f100-1970")
		> CarPopularity.weight(Locations.CALIFORNIA, "ford-f100-panel-1956"))
	assert(CarPopularity.weight(Locations.ST_LOUIS, "chevy-impala-1967")
		> CarPopularity.weight(Locations.ST_LOUIS, "plymouth-superbird-1970"))

	assert(CarPopularity.weight(Locations.DETROIT, "packard-clipper-1955")
		> CarPopularity.weight(Locations.CALIFORNIA, "packard-clipper-1955"))
	assert(CarPopularity.weight(Locations.DETROIT, "cadillac-series-62-1949")
		> CarPopularity.weight(Locations.CALIFORNIA, "cadillac-series-62-1949"))
	assert(CarPopularity.weight(Locations.DETROIT, "ford-f100-1970")
		>= CarPopularity.weight(Locations.DETROIT, "shelby-cobra-1965"))

	for location: String in [Locations.CALIFORNIA, Locations.ST_LOUIS, Locations.DETROIT]:
		for path: String in CarPopularity.pool(location):
			assert(FileAccess.file_exists(path), "Missing car file for %s: %s" % [location, path])

	var rng := RandomNumberGenerator.new()
	rng.seed = 42
	var picked := CarPopularity.pick_unique(Locations.ST_LOUIS, 4, rng)
	assert(picked.size() == 4, "Weighted pick should fill four stalls")
	var seen: Dictionary = {}
	for path: String in picked:
		assert(path.begins_with(CarPopularity.CAR_DIR))
		assert(not seen.has(path), "Stall cars should be unique")
		seen[path] = true
		assert(stl.has(path), "Picked car must be in the St. Louis pool")

	var counts: Dictionary = {}
	var trials := 400
	for _i in trials:
		var one := CarPopularity.pick_one(Locations.ST_LOUIS, rng)
		counts[one] = int(counts.get(one, 0)) + 1
	var f100 := "res://assets/cars/ford-f100-1970.car"
	var cobra := "res://assets/cars/shelby-cobra-1965.car"
	assert(int(counts.get(f100, 0)) > int(counts.get(cobra, 0)),
		"F-100 should appear more often than the Cobra in St. Louis")

	print("car_popularity_test: ALL PASSED")
	quit(0)
