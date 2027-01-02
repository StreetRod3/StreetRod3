# Architecture

Street Rod 3 is a single-player Godot 4.6 game. The player builds a car in a garage, buys parts from a newspaper, then races one opponent on a straight drag strip or on a course loaded from a `.trk` file: a street drag or a road course.

There is no server, database, or external API. All state lives in the `GameState` autoload and is written to the local `user://` directory.

## Scene flow

`project.godot` starts at `res://scenes/main_menu.tscn`. Scenes swap with `SceneTree.change_scene_to_file`. `GameState` stores the last gameplay scene so Load can return there.

```mermaid
flowchart TD
  menu[Main menu]
  settings[Settings]
  garage[Garage]
  paper[Newspaper]
  select[Drive-in]
  race[Race]

  menu -->|New game| license[Driver license]
  license -->|Continue| garage
  license -->|Back| menu
  license -->|Back| garage
  menu -->|Settings| settings
  settings -->|Back| menu
  menu -->|Load| garage
  menu -->|Load| select
  menu -->|Load| race
  garage -->|Clock: New game| license
  garage -->|Clock: quit| menu
  garage -->|Newspaper| paper
  paper -->|Back| garage
  garage -->|Doors or fuel| cruise[City cruise]
  cruise -->|Drive-in| select
  cruise -->|Gas station| gas[Gas station]
  gas -->|Back| cruise
  cruise -->|Garage| garage
  garage -->|Under the car| trans[Transmission]
  trans -->|Done| garage
  garage -->|Creeper| under[Under the car]
  under -->|Done| garage
  select -->|Pick rival| race
  select -->|Back| cruise
  race -->|Garage or menu| garage
  race -->|Main menu| menu
```

| Scene | Script | Role |
| --- | --- | --- |
| `scenes/main_menu.tscn` | `scripts/main_menu.gd` | New game, load (from the save slot list), settings, quit |
| `scenes/driver_license.tscn` | `scripts/driver_license.gd` | Driver's Name screen between New Game and the garage: type a name and click through the traits on the license, with a live photo from `scripts/driver_figure.gd`, which sets the baked MakeHuman models in `assets/driver` from the traits, shown through `shaders/faded_photo.gdshader`; clicking the photo steps the skin tone and the lenses box adds glasses; `shaders/aged_paper.gdshader` with the wear map `assets/ui/card_wear.jpg` ages the whole card |
| `scenes/settings.tscn` | `scripts/settings.gd` | Fullscreen, master volume, music toggle, arcade driving, automatic clutch, imperial units. Values stay metric in the code and saves; `GameState.speed_text()` and the helpers beside it do the display. The garage clock menu and the race pause menu have their own copies of these controls, so a new setting goes in all three. |
| `scenes/<town>/garage.tscn` | `scripts/garage.gd` | Orbit camera, clickable props, paint, stats. California and St. Louis each have a copy |
| `scenes/newspaper.tscn` | `scripts/newspaper.gd` | Buy parts, gearboxes, and used cars |
| `scenes/transmission.tscn` | `scripts/transmission.gd` | Under the car: bellhousing bolts, gearbox out and in on a jack |
| `scenes/under_car.tscn` | `scripts/under_car.gd` | On the creeper: exhaust manifolds, muffler, and rear end |
| `scenes/hood.tscn` | `scripts/hood.gd` | Under the hood: engine, intake, carburetors, distributor, air cleaner, plug wires |
| `scenes/tune.tscn` | `scripts/tune.gd` | Timing light on the balancer: advance or retard the distributor |
| `scenes/<town>/drive-in.tscn` | `scripts/drive-in.gd` | Which race, then pick a rival |
| `scenes/<town>/gas_station.tscn` | `scripts/gas_station.gd` | Fill the tank |
| `scenes/<town>/cruise.tscn` | `scripts/cruise.gd` | Short automatic drive between the garage, drive-in, and gas station: follows the route at speeds planned for its corners, riding on the car's own springs and shocks |
| `scenes/california/royal_rods.tscn` | `scripts/royal_rods.gd` | Royal Rods. California only |
| `scenes/st-louis/house_of_pleasure.tscn` | `scripts/house_of_pleasure.gd` | House of Pleasure restaurant. St. Louis only. Click the server, the drive-in waitress figure, to order from five plates, here or takeaway. Left and right inner walls use `wallpaper.png`. `hop-logo.png` is a carpet a little toward the camera, not tiled. Four booths on the left use `table.glb` and four on the right use `table2.glb`. The counter is one row, `counter-corner.glb`, two `counter.glb` modules, and `counter-corner.glb`, pushed back until the corners touch the back wall. The walls are 3 m high, and the counter, booths, server and signs are scaled to that room. The name and the menu have frames in the counter colors. Click the menu to bring it up close, the same way the garage map comes forward. Each plate has Eat here and Takeaway. Eat here takes the price off the bankroll, and a speech bubble about a quarter of the way across and halfway down the screen says the plate was delicious. Takeaway takes the price, the server says "Here's your" and the plate in lowercase, then a comma and the license name when one is set, and the plate is kept in equipment. The St. Louis garage desk has a plate next to the papers and the bottle; clicking it lists that food, and Eat now eats one entry |
| `scenes/race.tscn` | `scripts/race.gd` | Countdown, HUD, finish, results |
| `scenes/car_vehicle_visual.tscn` | `scripts/car_vehicle_visual.gd` | Shared body and wheel visuals, instanced by garage and both race cars |

## Modules

```mermaid
flowchart LR
  subgraph persist [Persistence]
    save["user://saves/slot_N.json"]
    settings["user://settings.cfg"]
  end

  gs[GameState autoload]
  garage[Garage and newspaper]
  race[Race scene]
  player[Player car]
  opp[Opponent car]
  track[RaceTrack]
  loader[TrackFile]

  gs <--> save
  gs <--> settings
  garage --> gs
  race --> gs
  player --> gs
  opp --> gs
  race --> player
  race --> opp
  race --> track
  track --> loader
  player --> track
  opp --> track
```

### Game state

`scripts/game_state.gd` is the only autoload (`GameState`). It owns:

- Economy and garage: cash, owned cars, parts, gearboxes, equipped gearbox and its bolt turns, paint color.
- Driver concentration: zero by default. A House of Pleasure meal raises it in proportion to the plate's price. Eating past a full stomach drops it hard below zero. Concentration and fullness walk back to zero over play time, stay when the player changes town, and are kept in the save. Handling uses concentration as extra tire grip, clamped to −3 through 3 (`drive_grip()`).
- Catalogs: `USED_CARS`, `PARTS`, `GEARBOXES`, `OPPONENTS` (static dictionaries, not resources).
- Race selection: `selected_race_type` (`drag`, `road`, `street_drag`, `mulholland`, or `aqueduct`), `mulholland_course` (which of its ten courses this game has), and `selected_opponent_id`.
- Derived stats: `refresh_car_stats()` rebuilds base vmax and horsepower from the current car plus owned parts. `get_effective_vmax_kmh()` then scales by the equipped gearbox `top_speed`.
- Music: one `AudioStreamPlayer` on the autoload. Race uses `assets/music/race.mp3`; every other scene uses `assets/music/garage.mp3`.
- Part condition and selling, below.
- Save and settings (see [setup.md](setup.md)).

#### Condition and selling

Every engine, gearbox, set of wheels and part has a condition from 0 to 1. A car record keeps the condition of what is fitted to it under `conditions`, by mount (`engine`, `transmission`, `wheels`, `slot:<slot>`, `bolt:<id>`); `spare_conditions` keeps one for each owned copy that is on no car, by `kind:id`. `_settle_conditions()` runs on every `_sync_record_from_active()`: what came off a car goes into the spares pool with its wear, what went on takes the best spare copy's condition, or is new when there is none, and a car with no conditions yet (a new or older-save car) gets used ones between `CONDITION_USED_MIN` and `CONDITION_USED_MAX`. `_trim_spare_conditions()` then keeps the pool to the copies on no car (`free_spare_count()`): new parts from the paper come in at 1, and sold or blown ones drop out. Parts taken off another car to go on this one bring their condition with them (`_release_condition()`). A finished race wears everything on the car by `CONDITION_WEAR_MIN` to `CONDITION_WEAR_MAX` (`wear_parts_after_race()`). Condition only matters for selling for now.

The garage's spare-parts list has a Sell button for copies on no car, stock parts included (`sell_trouble()`). Stock parts, the 283 and the automatic 3-speed have placeholder prices in `parts.register` for now. `sell_offer()` offers between `SELL_OFFER_MIN` and `SELL_OFFER_MAX` of the paper's price for the most worn copy: the fraction is `lerp(min, max, randf() ^ lerp(3, 0.4, condition))`, so a part in good condition draws high offers more often, and an offer is never the same as the last one for that part. Accepting calls `sell_spare()`; rejecting leaves it for another offer.

Scenes talk to each other only through `GameState` and scene changes. Race scripts duck-type neighbors with `has_method` (`is_race_started`, `get_race_track`, `sample_at`, `closest_sample`).

#### Makes and engine families

A car has a `make` in its `.car` file ("GM", "Ford", "Chrysler", "Studebaker", "VW"). Engines have a `make` and a `family` (a key of `families` in `parts.register`, each with a name and a make: Chevy small-block, Ford flathead, Ford Y-block, Ford small-block, Ford FE big-block, Studebaker V8). The heads, intake, camshaft, distributor, exhaust manifolds, cylinders and valve covers (`FAMILY_SLOTS`) fit only their engine family; the rear end (`MAKE_SLOTS`) and the transmission have a make; carburetors, air cleaners, wheels, tires, exhaust, mufflers, springs and shocks fit anything. An engine must be the car's make unless the car has engine mounts for its family, a bolt-on with `mounts` that only the speed shop sells (`shop`, so the paper leaves it out; at Royal Rods they have a bench of their own, `Stand_mounts`). They go on and come off in the hood screen's picker while the engine is out (`fit_mounts()`, `remove_mounts()`, `mounts_fit_trouble()`): mounts for the car's own make are no use, one set per family is enough, and they stay on while a gearbox of another make that they let in is still in the car. The transmission must be the engine's make. A make with no transmissions or rear ends modeled borrows another's: its row in the register's `makes` names it (`driveline`), and `GameState.driveline_make()` gives the make to look for, GM for a Studebaker. Studebaker has one transmission of its own now, the three-speed, so `gearbox_makes()` lists both makes for its engines; its rear ends are still GM's, and its own transmission goes on no other make's engine. The rules are checked when a part goes on (`engine_fit_trouble()`, `gearbox_fit_trouble()`, `part_fit_trouble()`), and the hood screen's picker leaves out parts for another family, so a car keeps whatever it already has. A car from an older save, or one won off a rival, whose engine is another make's gets the mounts for it (`_grant_swap_mounts()`).

A `.car` file with `rear_engine` true has its engine behind the back axle (`car_rear_engine()`), as the Beetle and the Syrena Sport replica do. No other make's engine or mounts fit it, its hood click box is the lid at the back (`hood_click_box()`), and the hood screen builds the rear bay. No mounts are sold for the VW family, so its engine goes only in a VW. The game's pull grows with horsepower alone, which short-changes a small engine geared low, so the VW final drive's `accel` is 1.6 rather than the 1.34 its ratio gives: a stock Beetle then runs the quarter mile about even with a stock Styleline.

A register entry with `families` or `makes` as a list stands for one copy per family or make. The first copy keeps the entry's id, so old saves still find it; the rest are `<id>-<family>` or `<id>-<make>`, and each keeps the entry's id as `base`. The Ford Y-block is a stand-in drawn with the Chevy model, with Ford copies of the Chevy speed parts, until a Ford one is modeled; the Ford small-block has its own models and some speed parts of its own, and Ford copies of the rest. `stock_slot_parts()` gives what a car comes with: the engine family's stock parts, the make's stock rear end, and anything the engine names under `stock` (the flathead's two-barrel). Rivals keep their swapped engines without mounts, and their hood parts become their engine family's copies (`_refit_family_parts()`).

#### What a car in the newspaper can come with

The newspaper builds the car behind each ad from what its `.car` file allows, in an `options` block next to `parts`:

```json
"options": {
  "engines": [
    "chrysler-383",
    "chrysler-440",
    {"id": "chrysler-440", "parts": ["intake-wedge-sixpack"]},
    "chrysler-426-hemi"
  ],
  "transmissions": ["gb_man4-chrysler", "gb_auto3-chrysler"],
  "parts": {
    "differential": ["diff-308-chrysler", "diff-355-chrysler", "diff-411-chrysler"],
    "exhaust": ["exhaust-single", "exhaust-dual"]
  },
  "hot_rod": {
    "chance": 0.15
  }
}
```

| Key | What it lists |
| --- | --- |
| `engines` | Engine ids, or `{"id", "parts"}` for an engine that came with parts of its own, like the 440 Six Pack. Use this for anything that bolts to the engine. |
| `transmissions` | Transmission ids. |
| `parts` | Lists by slot for what goes on whatever the engine: `differential`, `exhaust`, `muffler`, `springs`, `shocks`, `tires`, `air_cleaner`. |
| `hot_rod` | `chance`, 0 to 1, that the car has been built up, and `engines` and `transmissions` lists of its own for when it has. Without those it uses the factory ones. |

- **Ids** are the ones in `assets/parts/parts.register`. An entry there with `makes` or `families` has one id for each: `gb_man4` is the GM one, and the others are `gb_man4-ford` and `gb_man4-chrysler`.
- **Every option must fit the car**: its make, and for an engine's parts, that engine's family. A wrong or unknown id is an error when the file loads.
- **Odds** are the same for every entry in a list. List one twice to make it come up twice as often.
- **A list left out** means the car always has what is in `parts` (the block of that name outside `options`).
- **That block is the stock car**: what the `price` in `cars.register` is for, and what a rival has when the ladder names nothing else. Keep it among the options.
- **What goes with a part comes with it** (`_build_on()`): an intake brings a carburetor for each pad, and a dual exhaust its second muffler. A six with one manifold outlet does not get a dual exhaust.
- **The asking price** is the listed price plus what the car's parts cost over the stock ones, or less if they are cheaper (`newspaper_car_price()`). It is the same sum as `car_value()`, so a car is worth what was paid for it.

A hot rod (`_build_hot_rod()`) has 3 to 7 of these built up, picked at random: camshaft, heads, intake and carburetors, ignition, headers, exhaust, rear end, suspension, tires, and wheels. Each gets any part that fits and costs more than the one it has, so new speed parts in the register turn up on their own. Carburetors too big for the engine are passed over, and gasser springs are left out. An area with no speed parts for that engine is skipped and another takes its place.

The cars are built each time the paper is opened (`roll_newspaper_builds()`), along with the paint. `tests/newspaper_builds_test.gd` checks every car's options, builds and buys from a stack of papers, and prints the range of prices for each car.

### Garage

`garage.gd` raycasts from the orbit camera. Colliders carry a `garage_interact` meta tag:

| Tag | Result |
| --- | --- |
| `clock` | Save or load through the save slot list (`save_slots.gd`), or return to the main menu |
| `chart` | Stats overlay, including concentration |
| `bookshelf` | Bookshelf overlay (`books_register.gd`, `assets/books/books.registry`), listing owned mechanics books that boost owned cars' parameters |
| `newspaper` | Open the classifieds |
| `meal` | St. Louis only. The plate on the desk is in `scenes/st-louis/garage.tscn`, the same way as the bottle. Lists takeaway food from House of Pleasure, with Eat now on each entry. Eating a plate changes concentration |
| `radio` | Toggle music |
| `doors` | Open the drive-in |
| `spray` | Color picker and finish; writes `GameState.car_color` and `GameState.car_paint_finish` (or the accent's color and finish). On a car whose file lists accent `presets`, a Preset list puts a scheme's body and accent colors in the menu at once (`GameState.car_paint_presets()`) |
| `calendar` | Pulls the wall calendar toward the camera |
| `transmission` | Opens the transmission scene (low band between the wheels, or T) |
| `creeper` | Opens the under-car scene (the creeper on the floor, or U) |
| `bumper_front`, `bumper_rear` | Offers to strip that bumper or put it back for `BUMPER_JOB_PRICE` (a box round the bumper's outer part, only on a car whose file has it) |
| `roof` | Offers to chop the roof (car file `model.roof`), or to take a hardtop off or put it back on for `HARDTOP_JOB_PRICE` (car file `hardtop`); only on a car with one or the other |

### Bumpers

A car file's `bumpers` block names the bumpers that can be stripped, as in Street Rod 2: for `front` and `rear`, the `node` in the model that is the bumper with its brackets, and its `mass` in kg. The active car's stripped ends are `GameState.bumpers_off`, saved per car as `bumpers_off`; `toggle_bumper()` strips one or puts it back for `BUMPER_JOB_PRICE` ($15). `car_vehicle_visual.gd` hides the stripped ones whenever the body loads (`apply_bumpers()`), from `GameState` for the player's car and from `prepare_preview()`'s or `preview_listing()`'s `bumpers_off` for anyone else's. The under-car scene leaves out its drawn bumper at a stripped end. The weight comes off the chassis (`bumper_mass_delta_kg()`). A rival's car comes with both bumpers stripped one time in six (`RIVAL_STRIPPED_CHANCE`, `_rival_stripped_bumpers()`), saved as the rival's `bumpers_off`, which comes off their chassis (`opponent_chassis()`) and adds to their arcade pull (`opponent_weight_accel()`). A car changing hands on pink slips keeps its bumpers as they were. The Studebaker, the 1960 Corvette, the Styleline and the F100 have `bumpers` blocks. `tools/studebaker_to_glb.py` and `tools/styleline_to_glb.py` make the Studebaker's and the Styleline's `bumper_front` and `bumper_rear` nodes from the source models' bumper objects; the other two had parts added after their converters ran, so `tools/split_bumpers.py` splits their finished GLBs, each car by its own rule (the Corvette's chrome pieces, the F100's low chrome at each end), and gives the F100 the frame ends its bumpers hid.

### Factory paint

A `.car` file with an `engine_bay` shows the car itself on the hood screen and not the plain bay `hood.gd` builds. `scripts/front_bay.gd` puts the car's model round the engine and `open_engine_bay()` in `car_vehicle_visual.gd` swaps the nodes in `hide` for the bay's own model, whose hood is up. What changes with it:

- The engine leans back by the car's `lean`. Bolts and parts follow, since everything is placed from the engine's own transform.
- The open hood is drawn only while the camera is under it (`hood_plane`), and is off the car while the engine is out. Parts come off forward, out from under it.
- An engine that has its coil on the firewall (`has_wall_coil()`) uses the car's coil, and its lead runs there.
- The car's sheet metal stops clicks on parts behind it, but not on bolts, which show through it when lit.
- A rival's car shows its own bay, from its own car file, in its own paint.

Only the Starliner has one so far. `tools/starliner_bay_game.py` makes its model.

An accent (`model.accent`) with `factory` true makes its `presets` the paint the car came in. `GameState.random_scheme()` picks one of them, body and accent together, for the car in the paper, a rival's, and one parked at the drive-in; a car without the key gets any color and an unpainted accent, as before. The accent goes with the car through the ad (`newspaper_accent()`), the sale, a rival's save (`accent`), and a pink slip either way.

- **Upholstery.** `model.upholstery` true is for a texture that marks leather and carpet in the body's color: of the paint's texels, the ones with no green. They take the color with the texture's own shine, whatever finish the paint has.
- **Rims.** A wheel model's faces whose material is named `body paint` take the color of the car it is on.
- The Starliner has all three. `tools/starliner_paint.py` makes its palette.

### Parts without a shadow

A car file's `model.no_shadow` lists nodes of its model that are drawn but cast no shadow. The sun draws everything that casts one again, up to several times over, so it is worth it for anything inside the body's own shadow. `car_vehicle_visual.gd` applies it to every car shown from its file, the rival's and traffic included. The Starliner lists its underside and engine bay: 66,000 fewer triangles a frame in a race against another one, and 50,000 in the city, out of 773,000 and 1,576,000, with no change to see. Most other cars are one mesh and need their undersides split off first. `tests/car_shadow_test.gd` checks the names. The gearbox is not in the driving car at all, only on the screens that work on it. If one is ever put in, it goes on this list.

### Hardtop

A car file's `hardtop` block is for a roof that comes off: `node` is the roof in the model with all that goes with it (the Syrena's headliner, chrome, and rear window), `mass` its weight in kg, and `windows` the nodes of the door glass. The active car's is `GameState.hardtop_off`, saved per car; `toggle_hardtop()` takes it off or puts it back on for `HARDTOP_JOB_PRICE` ($15). `car_vehicle_visual.gd`'s `apply_hardtop()` hides the roof and the door glass, which is rolled down, while it is off. The garage's click box is the top of the roof while it is on, and all the room it takes up while it is off, so a click on the open cabin puts it back. The weight comes off the chassis (`hardtop_mass_delta_kg()`). A rival drives with it off one time in three (`RIVAL_HARDTOP_OFF_CHANCE`), and a car changing hands on pink slips keeps its roof as it was. The newspaper and traffic show it on. Only the Syrena has one; `tests/hardtop_test.gd` covers it.

### License plates

Every car wears the 1972 California plate: blue, yellow raised characters, CALIFORNIA across the top, and the red 1973 year sticker on the rear plate only (the front's sticker wells stay empty, as on the real plates). `license_plate.gd` presses the car's number into the plate images that `tools/make_plates_1972.py` draws (`assets/cars/plates/`) and lays the result over the car's plate faces with `shaders/license_plate.gdshader`. The player's car shows `GameState.car_plate`, a vanity plate bought in the garage for `VANITY_PLATE_PRICE` ($25, 2 to 6 letters and numbers, spaces allowed up to 7 places), saved per car as `plate`, or else a sequential "123 ABC" number fixed by the car (`LicensePlate.serial()`). Rivals get one fixed by their name (`opponent_plate()`), and traffic one of its own.

A car gets its plates in one of two ways. Use one or the other: a car with both shows both.

- **In the model.** Faces whose material is named `plate` (any case) are plates. The car's paint skips them, and the game replaces whatever texture they carry. Each plate is a 12 x 6 inch quad facing out, with its UVs over the whole plate image, upright and long side across (U across, V down). The front and the rear can share one material and even one mesh: the shader tells them apart by which side of the car's middle they are on (+Z is the nose). `tools/make_blank_plate.py` writes the blank plate the converters put on that material, so a new converter can do the same.
- **In the car file.** For a model with no plate of its own, the car file's `plates` block places one at each end it names. The game builds the quad itself and puts it under the model's `CarBody`.

```json
"plates": {
  "front": {"position": [0, 0.18, 2.493], "bumper": true},
  "rear": {"position": [0, 0.32, -2.356], "normal": [0, 0.3, -1]}
}
```

| Key | Meaning |
| --- | --- |
| `position` | Required. The middle of the plate's face, in meters, in the body's space as for a cove: +X the car's left (the driver's side), +Y up, +Z toward the nose. A larger front `z` moves the front plate forward; a smaller rear `z` moves the rear plate back. Leave it a few millimeters proud of the panel behind it, or the two flicker. |
| `normal` | Optional. The way the plate faces out, any length. Straight ahead (`[0, 0, 1]`) for the front and straight behind (`[0, 0, -1]`) for the rear if left out. Tip it up or down to lie on a sloped panel, as `[0, 0.3, -1]` does. The plate stays level side to side. |
| `bumper` | Optional, false if left out. True when the plate is on the bumper, so it goes with that bumper when it is stripped (see Bumpers). |

An end left out has no plate. A change shows the next time the car loads; nothing needs importing. The car file's plate does not move a model's own plate. The police Fairlane has none.

### Turn signals

A car's turn signals blink with `set_turn_indicators()` on `car_vehicle_visual.gd`. They come from one of two places.

- **In the model.** Meshes named `indicator_front_left`, `indicator_front_right`, `indicator_rear_left` and `indicator_rear_right` are the lamps, and the game gives them the turn signal material. `tools/turn-indicator-tool/mark_turn_indicators.py` finds and marks them, but check its result: on a model with a turned root node it put the lamps outside that turn, and it can pick glass or panel faces that are no lamp.
- **Stand-in lamps.** A model with none of those meshes gets four small boxes under its `CarBody`, in the body's space. The car file's `turn_signals` block places them; without it they are guessed from the plates and wheels.

```json
"turn_signals": {
  "front": {"position": [0.489, 0.238, 2.368], "right": [-0.544, 0.238, 2.367]},
  "rear": {"position": [0.6, 0.39, -2.802]}
}
```

| Key | Meaning |
| --- | --- |
| `position` | Required. The middle of the left lamp (+X, the driver's side), in meters, in the body's space as for a plate. Put it on the panel's face: the box is 3 cm deep and sits half in. |
| `right` | Optional. The right lamp, for a model that is not centered on X. The mirror of `position` across the car's middle if left out. |

| `lit_only` | Optional, beside `front` and `rear`. True for a model whose `indicator_*` meshes are lamps with lenses of their own, like the Starliner's: they look as the model has them and take the turn signal material only while they flash. |

The 1954 Bel Air, 1960 Corvette, 1963 C10, 1965 Cobra, 1967 Impala and 1970 Superbird use the block, their models' marked lamps having been taken out.

### Transmission

`transmission.gd` shows the underside of the car on a lift: the equipped engine model at real scale, a gearbox built from primitives (iron with a pan for automatics, aluminum with a rib per gear for manuals, black and red for racing boxes; a VW's is its transaxle's model, and one with a `model` in the register is drawn from that), two bellhousing bolts, and a transmission jack. Bolt state lives on `GameState.gearbox_bolts` (0 out to `GEARBOX_BOLT_TIGHT`) and is saved per car.

- Clicks follow `GameState.next_bolt_turns()`: clicking a bolt hole threads the bolt in and runs it down by hand (`BOLT_THREADED`), and the next click tightens it. Clicking a tight bolt loosens it back to a turn, and the next click backs it out into the tray on a stand under the engine (`_bolt_tray()`). A click on a bolt there threads it back in, as one on its hole does. Each way is two clicks, and a bolt left loose by fitting tightens in two.
- With both bolts out, `GameState.remove_gearbox()` sets the gearbox to `NO_GEARBOX_ID` and it goes to spare parts. The jack takes it down after the crossmember is pulled.
- Select lists spare gearboxes. It refuses while a gearbox is still in. `fit_gearbox()` raises the chosen one in with both bolts at one turn.
- `GameState.can_drive()` needs an engine that runs (`engine_runs()`, see Under the hood) and both bolts tight. The garage doors use it.

`gearbox_model.gd` loads a gearbox that has a `model`, in line behind the engine's flange, for this screen, the one under the car and the catalog's pictures. So far those are the Studebaker three-speed (`gb_stude3`, from `tools/make_stude_trans.py`) and its Automatic Drive (`gb_stude_auto`, from `tools/make_stude_auto.py`). It holds the points the screens need: the two bolts and the pad over the crossmember, which the two share, and in `measure_of()` each one's driveshaft joint and jack's seat. Their mounts are under the clutch or converter housing, so `_make_room_for()` moves the bolts and the crossmember to where the gearbox going in has them. The automatic has a mount each side, and the crossmember's ends are raised under them (`member_ends`).

Bought gearboxes go to spare parts (`buy_gearbox`). The spare-parts Fit button for a gearbox opens this scene instead of swapping it instantly.

### Under the hood

`hood.gd` looks down into the engine bay from in front of the car; the wheel zooms and right-drag orbits. The engine is built by `engine_assembly.gd` in layers, as in Street Rod 2, each a rig of its own: the engine on two mounts, the cylinder heads on the engine, the intake on the heads, one to four carburetors and the distributor in the intake, the air cleaner over the carburetors, and the plug wires from the cap to the plugs. The other engines (the Ford Y-block stand-in) use their own `assets/parts/engine-v8-*.glb`, split by node name: the long block is the model less its heads (with their valve covers), intake, carburetor, distributor, and front drive, and the cast-iron intake, the stock four-barrel carburetor, and the distributor are those nodes of the same model in rigs of their own. The front drive (balancer, timing tab, pulleys, belt, alternator), the other intakes, the two-barrel carburetor, the air cleaners, the cap's plug towers, and the wires are built from primitives in the models' frame: +X toward the back of the car with the block from -1.5 to 1.5, +Z up, the crank at Z -0.36. The small-blocks (`is_sbc()`) are drawn from their own models and laid out from their measurements, a `SmallBlock` each (`small_block_of()`, in inches, through `fh()` and its `bank_x()` for the banks' offset): the Chevy's (family `chevy-sbc`) from `tools/make_sbc.py`'s `engine-sbc-350.glb` and its `SB_` constants, the Ford's (family `ford-windsor`) from `tools/make_sbf.py`'s `engine-sbf-302.glb` (the 260, 289 and 302) and `engine-sbf-351.glb` and its `SBF_` constants, the 351's lifted with its taller deck. The 426 Hemi (family `chrysler-hemi`) is laid out the same way though it is a big block, from `tools/make_hemi.py`'s `engine-hemi-426.glb` and its `HEMI_` constants: its plug wires come down into the seals on the valve covers' tops (`plugs_on_covers`: a little higher on the finned ones), its stock intake (`stock_intake`) carries two four-barrels, set from the one in its model on each of its pads (`style_pads`), its two turned bolts are upright ones of its own (`style_bolts`), left out of the drawing, and its oval cleaner covers both (`cleaner_carbs`); its headers, aluminum four-barrel intake and cross-ram are models of their own (`headers`, `intakes`), the intakes' pads in `style_pads`, and its thermostat stays on the block with the water pump whichever intake is on. The Chevy big-block (family `chevy-bbc`: the 396, 427 and 454) is laid out the same way from `tools/make_bbc.py`'s `engine-bbc-454.glb` and its `BBC_` constants, with its own headers; the head bolts it takes out with the heads are on the heads' outer ledges, square to the deck (`head_normal`). The 383 and 440 wedges (family `chrysler-wedge`) have a model each from `tools/make_wedge.py`, `engine-wedge-383.glb` and `engine-wedge-440.glb`; `_wedge_layout()` sets both out from one set of `WEDGE_` constants measured on the 440, `WEDGE_LIFT` moving what is on the banks down and in for the 383's lower deck, and their speed parts are models of their own for each deck. Their distributor leans toward the right bank (`dist_axis`, `dist_basis()`), the left bank's wires cross ahead of the coil first (`wire_cross`) and both banks' come up to the plugs from under the manifolds (`wire_under`), the mount bolts are offset with the banks (`mount_banked`), and the carburetors' nuts are on their own pads' studs (`four_nut`, `two_nut`). The Studebaker V8s (family `studebaker-v8`: the 232, 289 and R4) have a model each from `tools/make_stude.py`, and `_studebaker_layout()` sets all three out from one set of `STUDE_` constants, since they share the block and heads and so take each other's intakes, carburetors, air cleaners, valve covers and exhaust manifolds. Each stock intake brings its own cleaner (`cleaners`), the 232's Stromberg two-barrel is a part of its own (pattern `ww`), what runs to a stock carburetor is drawn with it (`nodes_stock_linkage`), the plug wires go round the back of the valve covers (`wire_back`) and the coil is on the firewall (`wall_coil`). The blower intake (style `blower`, `BLOWER`) is one model per small-block and for the big-block (`intakes`, from `tools/make_blower.py`): manifold, blower, water outlet and its belt drive down to a pulley ahead of the game's crank pulley, all in the intake's rig, with its two pads in `style_pads`; while it is on (`has_blower()`) the front drive leaves out the fan, and `hood.gd` rebuilds the front drive whenever the intake goes on or comes off; its two hold-down bolts are on its case's studs (`blower_bolts`), the flange bolts being under it. The camshaft has no bolts (`HOOD_BOLT_COUNTS`): with the heads off it lifts out when clicked, and `_settle()` leaves parts with no bolts for the player to click. The Chevy small-block's valve covers are a part (`nodes_covers`, `_build_sb_covers()`): the stamped ones are the engine model's nodes, the finned ones and those with the script models of their own from `tools/valve_gear.py` (which writes a SolidCraft design of each to `resources/engines/` too), and the two bolts of each that the screen turns are left out of the drawing. The long block is the model less its heads (with covers, bolts and plugs; the Ford's filler and breather with their covers), intake (with thermostat housing, and the Chevy's coil and oil filler), carburetor, distributor, air cleaner, front drive (belt, alternator, pump pulley, fan) and its own balancer and crank pulley (the Ford's balancer stands off its timing cover on the crank's snout); each bank's exhaust goes on with its head, the model's cast-iron manifold or the header part's model for that engine (`headers`), by the car's manifold part; the Ford's finned valve covers (`covers`, by the heads part's `finish`) and aluminum four-barrel intake (`intakes`, by style) are models of their own for each deck; the stock four-barrel (in any finish) and the stock 14 inch cleaner on one four-barrel are the model's, and the other intakes, the two-barrel and the other cleaners are built to the small-block's ports, valley and pads; the wires leave the cap sideways past the cleaner (behind it on the Chevy, ahead of it on the Ford, whose distributor is at the front), run along the valve covers, and drop outside the exhaust to the plugs. A Ford flathead (`is_flathead()`, the engine's family) is laid out from `tools/make_flathead.py`'s measurements instead (the `FH_` constants, in inches, through `fh()` and `fh_head()`): its model carries the whole engine with its own timing cover, water pumps, generator, fan and belt, so the long block is the model less the heads', intake's, carburetor's and distributor's nodes and its crank pulley; each bank's head nodes end in the bank's side; the finned heads and the three two-barrel intake are GLBs of their own (the part's `model`); and its carburetor pads, camshaft, plugs, wires (forward out of the distributor cap's face and back along the heads' inner edges) and bolt spots are its own. The balancer and timing tab go on its crank ahead of the belt: `balancer_x()` and `belt_x()` say where, for the timing light too. The inline sixes (`is_six()`, the engine's family) are laid out by a `SixLayout` each (`six_of()`, in inches from the crank, through its `point()`): the Stovebolt (`chevy-stovebolt`) from `tools/make_235.py`'s `engine-chevy-235.glb`, and the slant six (`chrysler-slant6`) from `tools/make_slant6.py`'s `engine-slant6.glb`, whose camshaft, head bolts, intake bolts and distributor are square to its deck leaned 30 degrees (`cam_up`, `head_bolt_dir`, `intake_bolt_dir`, `dist_axis`). Each model carries the whole engine dressed stock and is split by node name (the layout's `nodes_` lists) into the long block and the rigs; each intake style's carburetor pads are in `style_pads`, and a four-barrel on the slant six is the long-ram's (`four_model`), its open cleaner standing in for the stock one. `under_car.gd` takes the exhaust outlets and the pipes' run from the layout (`outlets`, `exhaust_run`), and `transmission.gd` the back of the block (`block_back`).

The VW flat-four is laid out by `FlatLayout` in `engine_assembly.gd`, in millimeters with the crank on the axis, as `tools/make_vw.py` has them. Its model's -X end is the pulley, which is the back of the car in a Beetle, so on the hood screen it sits as the other engines do and only the bay differs (`rear_bay.gd`); its +Y side, `Head_1`, is the car's left. The front drive takes the generator, fan, shroud, heater hoses and coil with it, and has to be off before the intake and the heads (`shroud_over_heads()`, the `front` answer of `hood_part_blocker()`). The heads carry the cooling tin. A pair of Kadrons comes from the intake's model, a carburetor and cleaner for each slot, and the linkage and fuel hoses between them are drawn with the second carburetor once both are on; the coil's lead is drawn with the wires while the shroud is on (`rebuild_joins()`). The crank pulley is the balancer, with the timing marks at its top (`mark_turn()`). The cylinders with their pistons and the valve covers are rigs of their own (`nodes_barrels`, `nodes_pistons`, `nodes_covers`). A pair of carburetors has a `FlatTwin` by intake style with its pads and nuts, and a speed part with a `model` of its own (a header, the 009, a big-bore kit, the finned covers) is drawn from that in place of the engine's nodes. The Weber is a model of one carburetor for any engine, `carb-weber-48ida.glb` from `tools/weber.py`, with its origin under the middle of its base: `_build_flat_carb()` stands one on each pad, `seat` over it for the gasket and turned half round on the right. Its intake's model has only the manifolds, the linkage and the fuel hoses. The two base screws the hood screen turns are nodes of their own (`carburetor_screw*`) and are drawn only in the catalog pictures. With a header the shroud's heater hoses give way to the caps in the header's model.

The same engine comes with the Type 3's flat cooling (`cooling` "flat" in the register, `GameState.flat_cooled()`), a second `FlatLayout` over `engine-vw-1600-pancake.glb`: the fan is on the end of the crank, so the belt is farther out and the shroud, generator and exhaust are its own. What there is room for is `GameState.room_trouble()`: a part with `cooling` "upright" (the single-port intake and two of the headers) runs where the flat fan housing is, one with "flat" (the other two headers) is made to go round that housing, and a part or engine that is `tall` (the Webers, the engine with the upright shroud) does not go under the lid of a car whose file has `low_lid`. The newspaper's builds and the rivals' parts keep to it too.

A rear engine's bay is the car's own model. `rear_bay.gd` puts a `car_vehicle_visual.tscn` (the player's car, or the rival's from `GameState.hood_peek`) where its back axle meets the transaxle's, and calls `open_engine_lid()`, which follows the car file's `engine_lid` block: the lid's node, its hinge, how far it opens, and the nodes to hide because they fill the engine's place. The hinge is in the car file and not the model because `stl_mesh_instance.gd` sizes a car from its meshes' own bounds and ignores where their nodes are. The firewall and the tin beside the engine (none behind it, where it would hide the crankcase and muffler) are outlines in the body model's space, for the Beetle; a model with its own firewall and tin names the tin's node in `engine_lid`'s `tin`, as the Syrena does, and nothing is built. The tin leaves with the engine. The back of the body is a collision surface, so it hides bolts and stops clicks as the engine's parts do.

`hood.gd` helps find bolts. The part under the pointer, or the one last clicked, has its bolts drawn through everything else (`_ghost`, a pass without depth test). A click on a part goes to `_show_bolts()`, which tries a grid of camera angles and turns to the nearest one from which the most of the bolts still in can be clicked; `_show_bolts_left()` does the same after a bolt comes out when none of the others can be reached from there.

The hood slots are `GameState.HOOD_SLOTS`: `cam`, `barrels`, `heads`, `covers`, `intake`, `carb`, `carb_2`, `carb_3`, `carb_4`, `distributor`, and `air_cleaner`, kept in `slot_part_ids` with the under-car slots and saved the same way. An intake's `carbs` and `barrels` say how many carburetors it takes and of what kind (`carb_slots()`, `carb_fits_intake()`), and a `pattern` on both means a base only that intake has, as the Weber IDA's. An intake with `stacks` has no air cleaner slot: its carburetors breathe through velocity stacks. A carburetor has `cfm`, a distributor its cap color and `drift`. Every part is held by the bolts in `HOOD_BOLT_COUNTS`, turned like the bellhousing bolts and saved per car as `engine_bolts`; a part with no entry is tight, so older saves load bolted down. `plug_wires` is saved per car too.

- Bolt holes have click spheres on a physics layer of their own, and each part has a click box from its meshes' bounds. A bolt under the pointer wins over a part box unless the box's face is more than 10 cm in front of it, since a part's box takes in its own bolts. Bolts click as the bellhousing bolts do (`next_bolt_turns()`), two clicks in and two out; one backed out goes into the first free place in the tray on the fender (`_tray_places`), a stand beside a rear-engine car, and keeps it until it goes back in. There it has a click shape of its own on `_LAYER_TRAY`, and a click on it does what one on its hole does. Each carburetor is held by two nuts on opposite corners of its base, and the air cleaner by one wing nut per carburetor, since each carburetor has its own cleaner (`hood_bolt_count()`). When all of a part's bolts are out and nothing is on top of it (`hood_part_blocker()`), it lifts off into spare parts (`remove_hood_part()`), and the parts under it follow if their bolts are out too. The air cleaner is on top of the carburetors, the carburetors and the distributor on the intake, the intake on the heads, and the heads on the engine; the plug wires have to come off before the distributor and the heads. The heads are one part however many the engine has (`engine_head_count()`, an engine's `heads`, 2 when not given), held by `HEAD_BOLTS` bolts on each (`hood_bolt_count()`), so a V8's heads have four. `engine_assembly.gd` builds each head in a node of its own and the hood screen gives each its own click box.
- `barrels` (cylinders and pistons) and `covers` (valve covers) are `FAMILY_ONLY_SLOTS`: only engine families with a stock part for them have them (`family_has_slot()`): the VW has both, the small-block and big-block Chevys, the small-block Ford, the Ford FE, the Hemi, the wedges, the slant six, the Stovebolt and the Studebaker V8 covers. The Ford FE's covers sit half on its intake, so there they come off before the intake and go on after it (`covers_on_intake()`). On the others the slot stays `none` and out of `active_slots()`. The covers can come off before the heads or with them, the heads come off before the cylinders and the cylinders before the camshaft. The VW's have no bolts to turn: they lift off when clicked, and clicking the heads takes the covers off first (`hood_part_blocker()`). Any others that are on when the heads come off go with them: both turn into spares, and `covers_on_heads` keeps which covers and how tight, saved with the game, so `fit_hood_part()` puts them back with the same heads if they are still spare (`covers_still_on()`). The small-block's covers have two bolts each (`COVER_BOLTS`), and the plug wires, which run over them, come off before them, but the air cleaner can stay on, and comes off with the covers on or off; what is under them (`SmallBlock.valve_gear`) is a model of its own, drawn with the heads. The slant six's and the Stovebolt's one cover works the same way from its `SixLayout`, but its wires don't run over it, so they can stay on (`_wires_over_covers()`). The Stovebolt's finned cover has its nuts elsewhere than the stock one (`cover_bolts_finned`, `cover_bolt_seats()`). Covers name their `model`, or, where an engine's decks need one each as the small-block Ford's and the wedges' do, a `style` that the engine's layout has the model for (`SmallBlock.cover_model()`); how high each sits on the head is `cover_seat_of()`. Ones with neither are the stock covers in the engine's model, plated when their `finish` is `chrome` (`finish_covers()`), cap and breather too, though the small-block Ford's Power by Ford ones (`style` `power`) keep those black; finned ones are black between the fins as modeled, bright all over when `polished`, and dull cast metal there when `satin`. The covers' models are drawn without the bolts the hood screen turns, except in the catalog pictures (`all_bolts`), where `part_preview.gd` stacks a pair by its measured size so neither hides the other. A kit's `cid` replaces the engine's (`engine_cid()`). Saves have `SAVE_VERSION`; loading one from before a family had these slots (`FAMILY_ONLY_SINCE`: 3 for the VW, 4 for the small-block Chevy, 5 for the big-block, 6 for the small-block Ford, 7 for the Hemi, 8 for the wedges, 9 for the slant six, 10 for the Stovebolt) puts the stock parts on a car with such an engine and gives them to a spare one, and covers to a car whose heads are off (`_fill_family_only()`, `_grant_family_only_parts()`). Heads that used to come with finned covers bring those instead (`COVERS_FROM_HEADS`).
- Parts lists the spares for every empty spot (`hood_spot_trouble()` says why a spot cannot take one yet). `fit_engine()` and `fit_hood_part()` lower the part in with its bolts at one turn.
- The camshaft lies in the valley under the heads, held by two retainer bolts. It cannot come out with the heads on, and the heads cannot go on without it (`hood_part_blocker()`, `hood_spot_trouble()`). Saves that had the racing cam as a bolt-on get it moved into the slot.
- The front drive (`GameState.front_drive`, the assembly's `FRONT` rig) is the belt and what it drives: on a flathead its model's belt, generator, fan and pulleys, on the others the water pump pulley, the alternator on its bracket, and the belt. The pump housings and the crank pulley on the balancer stay. Belt (B) or a click on any of it pulls it off or puts it back like the plug wires; each piece has its own click box. It comes out with the engine, a fitted engine comes with it on, and the car record keeps it (`front_drive`). The engine's `charger` names the generator or alternator in the messages.
- A car file's `air_cleaners` gives the car its own stock air cleaner, by the intake's `style`: the `model` and the `nut` on it. The Starliner's hood is too low for the 232's tall one.
- `engine_runs()` needs the engine, camshaft, heads, intake, every carburetor the intake takes, and the distributor in and tight, the plug wires on, and the front drive on. `engine_trouble()` says what is wrong, for the hint and the garage doors' tooltip. The air cleaner is optional.
- Hood parts add `hp` and `vmax` like the under-car parts; each carburetor of a multi-carb intake adds its share. `carb_flow_factor()` takes power off when the carburetors' total `cfm` is well under what the engine's `cid` wants or far over it. An intake with a barrel for each cylinder sets `cfm_used`, the share of that flow the engine can draw: a quarter for the VW's Webers, since each cylinder draws through its own barrel a quarter of the time, and 0.4 for the four on a Ford FE.
- An engine lifted out takes the exhaust manifolds, the camshaft and its cylinders with it into spare parts, and so does a blown engine (`remove_engine()`), which also leaves what was bolted on top of it in spare parts. A new engine goes in with neither, and `engine_trouble()` will not let it run until a camshaft is in and a set of manifolds is fitted from the creeper. Spare engines and hood parts open this scene from the spare-parts Fit button. The old performance carburetor and intake bolt-ons are now hood parts, and saves that had them fitted get them moved into their slots.

### Timing

`tune.gd` is Street Rod 2's tune screen: the engine idles, a timing light flashes once every two crank turns, and each flash stops the balancer with its mark at the timing against the tab (`engine_assembly.gd`'s `mark_angle()`, the tab drawn wider than real so it can be read). `engine_tune` is the timing in steps of `TIMING_DEG_PER_STEP` degrees before top dead center (`timing_degrees()`); Advance and Retard step it. The tune-up sticker shows the engine's sweet spot, and as in Street Rod 2 there is a pointer to set the mark against: a lit red pointer on the tab at the sweet spot. The camera leans out to the tab's side as far as each engine's crank pulley asks for (`mark_sight_slope()`), since on most engines the pulley stands ahead of the balancer and would hide the mark, and the mark's line reaches out over the ticks to the pointer; the timing can be set by eye with the sound off. The mark stays where the last flash caught it and glows for a moment after each flash. Away from the sweet spot the mark wanders from flash to flash, and the idle drops, while `engine_sound.gd`'s `set_tune()` plays Street Rod 2's second motor voice against the first, the two bent apart by each step off the sweet spot so they beat, and in unison only in tune. Off the sweet spot it also sets the volume a firing at a time: it lopes in and out, faster the further off, and a firing now and then misses and drops the volume until the next, more often the further off. The idle plays louder there and the music is all but muted. The distributor's `drift` scales how likely the timing is to move after a race. Tune is open only when the engine runs, and Done goes back under the hood.

### Under the car

`under_car.gd` looks up at the whole underside of the car on jack stands, front to the right of the screen and tilted a little across the car. It shows the equipped engine model and a driveline, exhaust, and axle built from primitives. The wheel zooms and right-drag tilts the view. The floor is open round the engine, up to `BAY_Y`, so the manifolds show, and a car with a straight six starts tilted the other way (`TILT_SIDE_SIX`), because its exhaust is on the left. `_build_zones()` makes the click areas: the manifolds and pipes are picked by the shapes drawn (`_shape_zones()`), so a new model needs no click box of its own, and boxes stand in where nothing is fitted. They are made again after every swap.

A car with its engine in the back is laid out differently on both screens, when `transaxle.gd`'s `in_car()` says so (`_rear`): the car file has `rear_engine`, and nothing is in it that does not go with a transaxle. A Beetle from an older save, with a Chevy six, still gets the front-engine layout. `transaxle.gd` loads `assets/parts/vw-transaxle.glb` and returns the bodies asked for by name, with the engine's flange as origin and +X to the car's front, and holds the points the screens need (the axle, the torsion bars' tube, the two nuts, the jack's seat). `under_car.gd` turns it end for end (`_transaxle_xform()`) and builds its own chassis, springs, shocks and hot spots; the final drive part is the covers and axles (`COVERS`), the rest is the gearbox. `transmission.gd` keeps its frame and looks from the car's left instead (`_side`). `hood.gd` puts it in the back bay. A car file with `short_axles` gets `vw-transaxle-short.glb`, 5 cm shorter a side, and what is drawn round the axles moves in with it (`shortened()`). One with `under_body` has a model finished underneath, so `under_car.gd` shows the car itself on its wheels (`_build_own_chassis()`) and draws only the front axle, the brakes and the stands.

A car with its engine in the front shows itself there when its file has an `underside` (the keys are in `car_file.gd`), and an `engine_bay` to go round the engine. `scripts/own_underside.gd` puts the car on its wheels, swaps in the finer underside with `open_underside()`, and closes the hood. What changes with it:

- The springs, shock absorbers, and rear end are the car's own, taken out of its model (`take()`). The stock ones look as the model has them; any other kind has its color, and the rear ends their covers.
- The engine sits and leans as it does on the hood screen. The Studebaker three-speed or Automatic Drive goes on behind it on the frame's own member, with the car's own driveshaft (`driveshaft`), whose front length `take_driveshaft()` draws shorter for the automatic: `joint` is where it was drawn to, at the three-speed's yoke. Any other gearbox is drawn from plain shapes in line with the engine, and a plain driveshaft runs from its end to the car's own bearing (`bearing`).
- The pipes start at the engine's own outlets and follow the `pipes` and `tailpipe` points under the frame, and the mufflers hang at `muffler`. They were measured against the car and nine engines (the 232, R4, 454, 235, 225, 440, 426 Hemi, 427, and 239), for anything they pass through.

Only the Starliner has one. `tools/starliner_under_game.py` makes its model; the front springs and shock absorbers are in its bay's.

An engine whose exhaust is one piece (`GameState.exhaust_in_one()`, the flat-four) has only the manifold slot: the `EXHAUST_SLOTS` are empty and out of use. Its header parts end in a muffler or a stinger, and how loud they are is the part's `loud_db`.

The slots are the exhaust manifolds, the exhaust, the muffler, a left muffler, and the rear end (`GameState.UNDER_CAR_SLOTS`). The left muffler is used only behind a dual exhaust (`active_slots()`, `muffler_slots()`); a single exhaust's one muffler is `SLOT_MUFFLER`, on the car's right. Bolt-on parts in the register (grouped by kind in the file, `PartsRegister.PART_GROUPS`, and loaded into one `parts` list) name the kind of slot they fit in `slot` (both muffler slots take `muffler` parts, `spot_kind()`), their look in `style`, and a dual exhaust has `dual`. The parts are drawn per style: log manifolds, shorty or long-tube headers, single or dual head pipes, oval, turbo, or glasspack mufflers each with its tailpipe, and iron, chrome, finned, or girdled rear-end covers with the ratio on a tag. Each car starts with the `stock` parts in `STOCK_SLOT_PARTS`. The active car's slots live on `GameState.slot_part_ids`, apart from the bolt-ons in `equipped_part_ids`, and are saved per car as `slot_parts`.

- A VW's valve covers are changed here too (`HOOD_SLOTS_FROM_BELOW`, `slot_from_below()`): they are behind its fenders from anywhere else. They stay a hood slot, and come off under the hood on the way to the heads. A front engine's covers are changed under the hood, and are only drawn here.
- Clicking a part, or pressing its number, lists the spares for that slot. `fit_slot_part(part_id, slot)` swaps one in, and the old part goes to spare parts. A muffler needs an exhaust to hang on.
- The manifold slot is in use only with an engine in (`active_slots()`) and is empty after an engine change. Manifolds can be swapped from the creeper but do not come off on their own.
- A Ford flathead is placed by the back of the bell housing cast on its block (`_engine_xform()`), and its manifolds are models: its engine model's own cast logs (`exhaust_*` nodes, taken off the engine and drawn by the manifold slot) or the fitted part's `model`. The hood screen bolts the same nodes to the block, not to the heads, which are only lids. Its head pipes start at the fitted style's outlets (`FH_OUTLETS` in `engine_assembly.gd`, `_fh_outlet()`). The stock logs' are under their front ends, so their pipes drop and run back beside the pan, and a single exhaust's left pipe crosses under the front of the pan, ahead of the sump; the headers end behind the block's middle, and the left pipe crosses behind the engine as on the other V8s.
- The exhaust and the mufflers can come off (`remove_slot_part()`, `REMOVABLE_SLOTS`); the slot then holds `NO_PART_ID`. With the exhaust off the headers are open, and the mufflers come off with it. With a muffler off its pipe ends where the muffler bolts on, with no tailpipe. Going from a dual to a single exhaust takes the left muffler off.
- An open header or open pipe is `OPEN_EXHAUST_DB` louder than stock, and a muffler's `loud_db` sets how much louder it is; the two sides of a dual exhaust are averaged (`exhaust_volume_db()`).
- Manifolds, the exhaust, and mufflers add `hp` and `vmax` like bolt-ons. Each muffler on a dual exhaust adds half. A rear end's `accel` scales the drive force in every gear (`final_drive_accel()`), and its `top_speed` scales `get_effective_vmax_kmh()`.
- Any number of copies of a part from the parts list can be bought, bolt-ons included, one for each car or each side of a dual exhaust (`part_count()`, `spare_count()`). Stock parts are copies like the rest: every part fitted to a car is an owned copy (`_own_fitted_parts()`, which also gives older saves, from when stock parts never ran out, a copy of each fitted one), a stock part off the car is a spare, and one sold has to be bought back from the newspaper. Nothing comes off a car that is not in the bay: only spares can be fitted, and the paper sells another copy of whatever is on another car.
- Bought slot parts go to spare parts. Their spare-parts Fit button opens this scene. Older saves that kept the headers as a bolt-on get them moved into the manifold slot, and saves from before the exhaust slot get a stock single exhaust.

The calendar page is built at runtime from the system date (`Label3D` grid).

### Tires

Tires are parts in the slot `GameState.SLOT_TIRES` (`slot_parts`, saved per car), not listed in `UNDER_CAR_SLOTS`. A part's `grip`, from 1 to 5, is what the race cars use (`tire_grip()`). The player's drive adds concentration on top of that (`drive_grip()`), in the range −3 to 3. Wheels have no grip. They change the look, and a set's `mass` in kg counts against the car, doubled because it has to be spun up as well (`wheel_mass_delta_kg()`, measured from the set the car came on). The dynamics drive gets it in the chassis mass (`race_chassis()`), and the arcade drive, whose acceleration does not come from the mass, as a scale on its pull (`weight_accel()`). Stripped bumpers count the same way (`mass_delta_kg()`), without the doubling. A rival's performance has nothing to do with the player's car. The `ladder` in `assets/opponents/opponents.json` says what each new rival drives, in the order they are met: car, and optionally engine, gearbox, and `parts` (hood slot to part id, stock where a slot is not named), plus tires and the driver's `accel_scale`, `vmax_scale`, and `shift_time` (`_apply_rival_build()`). The rival's power and top speed are the engine plus those parts, and the parts stay with the rival in `hood_parts`, saved. The drive-in's look under the hood reads `engine`, `engine_hp`, and `hood_parts`, so it shows what the rival races. A rival who takes the player's car on pink slips keeps its whole record in `taken_car`, saved, and its hood parts in `hood_parts` (`_lose_raced_car()`). A player who wins a rival's car gets it as they had it (`_take_opponent_car()`): that record if there is one, otherwise the rung's engine, gearbox, tires, and hood parts. The player no longer owns what was on a car they lost (`_drop_copies_beyond()`, as for a car they sold). A car lost with its engine blown goes with no engine and everything else still on it, what was bolted to that engine included (`remove_engine()` leaves those parts on when `race_pink_slips` is set), and the rival cannot drive it: `opponent_needs_engine()` keeps them out of `call_random_opponent()` and the drive-in list until `RIVAL_ENGINE_WAIT_RACES` of the player's races have started (`note_race_started()`), or sooner if nobody else is left to call, and then `_fit_rival_engine()` fits the car's stock engine, with those parts on it. `call_random_opponent()` brings the next rival once the newest has been beaten (`beaten`, set by `note_race_win()`), and until then anybody already met; past the last rung it is rematches. The `names` list can give a rival a `gender` of `man` or `woman` for their pronouns in the game's text (`opponent_pronoun()`); anyone without one is they/them. Each rival saves `tier`, `beaten`, `tires`, `hp`, `vmax`, `engine`, and `gearbox`, and their chassis comes from their car file (`opponent_chassis()`). Tires set a rival's grip, the pull that grip gives in the arcade drive, and their part of the top speed. A car won from a rival comes with its engine, gearbox, and tires; `bonus_hp` is not parts the player gets. A rival who wins the player's car keeps its numbers as they were that day (`_lose_raced_car()`). In the arcade drive a rival rides rails, so it cannot slide or leave the road, but its speed comes from the same physics as the player's: `dry_grip_accel()`, `corner_power()`, `gear_acceleration()`, and `BRAKING` in `arcade_drive.gd`, fed with the rival's own tires, ride, and power. `ARCADE_DRIVER_PULL` and `ARCADE_CORNER_GRIP_USE` in `opponent_race_car.gd` are the driver's share of that. Wheels can be bare: the slot can hold `NO_PART_ID`, and `can_drive()` keeps a car on bare wheels in the garage. A save that names no tires at all gets the stock `tires-bias`. The old slicks bolt-on is the `tires` part now, and `_settle_slot_parts()` and `_move_record_bolt_ons_to_slots()` move it into the slot on older saves, with its condition.

The tire machine is a prop in `garage.gd` (`_build_tire_machine()`), against the front wall ahead of the car, and it works only on wheels that are off the car. Tires are bought in the newspaper like other parts. The wheel list takes the wheels off the car into spare parts with their tires on (`remove_wheels()`, `_run_wheels_off()`) and puts a set back on. Clicking the machine or pressing T lists the sets in spare parts (`_rebuild_tires_list()`); picking one lists the spare tires for it, and picking those runs `_run_shelf_tire_change()`, which takes off what is on the wheels into spare parts and puts the new tires on (`fit_tires_on_shelved_wheels()`). The list can also take the tires off, leaving wheels and tires as two spare items (`remove_tires_from_shelved_wheels()`). `fit_slot_part()` and `remove_slot_part()` refuse tires.

Tires stay on their wheels otherwise. Changing the wheels on a car puts the old set in spare parts with its tires and brings whatever is on the new set (`spare_wheel_tires`, saved, with each set's condition; `_buy_or_equip()`). Tires on a set in spare parts are owned but are not spare parts themselves (`free_spare_count()`), and selling that set sells them with it, a bare set going first (`tires_sold_with_wheels()`). Wheels bought from the paper come bare. A car with its wheels off has none (`NO_WHEEL_ID`): `can_drive()`, `select_owned_car()`, and `buy_or_select_car()` keep it in the bay until it gets some. Wheel models carry their own tire, so a car's tires do not look different yet and bare wheels look the same; a car file can still say `overlay: false` for a model with wheels in its body, which then shows loose copies rolling off while the body's own stay drawn, but no car uses that now. Tires worn to `TIRE_BLOWOUT_CONDITION` blow out at a random point in the next race (`tire_blowout_distance_m()`, `_blow_tire()` in `race.gd`), on a random corner. As in Street Rod 2 the car then pulls hard towards that side (`blow_tire()` and `_flat_pull()` in `player_race_car.gd`, steering input added to the driver's that grows past full lock), slows, and sits down on that corner. Crossing the line no longer counts. A crash ends the race as a crash; otherwise it ends as a blowout once the car stops or `FLAT_TIRE_RACE_END_S` have passed (`_show_tire_blowout()`). The race and any bet are lost as with a blown engine, the set is gone, not a spare (`blow_tires()`, run from `_end_race_ui()` so every ending spends it), and the wheels stay on. The tire machine and the drive-in warn first. The jack, wheel, tire machine, and blowout sounds are built in code in `shop_sounds.gd`.

### Race

`race.gd` runs a three-phase start light (red, red+orange, green). Cars stay stopped until green. The HUD shows speed, gear, distance, time, and opponent name. `rpm_meter.gd` draws the tachometer. `race_touch_controls.gd` shows a wheel, pedals, and shift paddles on mobile, web-mobile, or viewports 900 px wide or narrower.

Five layouts share `scenes/race.tscn`:

- **Drag** (`GameState.RACE_DRAG`): a straight quarter mile (402.336 m) along `+Z`. `track_visuals.gd` builds the grass `Terrain` around the strip, the curbs, and a checkered gantry. The pavement plane stays active. Finish is an `Area3D`.
- **Street drag** (`GameState.RACE_STREET_DRAG`): Street Rod 2's cruise drag race, 900 m along `+Z` on `res://assets/tracks/street_drag.trk`, run by the same code as the road course. There are no start lights, as in Street Rod 2: "Get ready!" and then "Go!" a random 1.5 to 2.9 s later. The cars start in lanes either side of the middle. `race_track.gd` adds a gravel shoulder down each side, and `street_scenery.gd` builds the trees, poles, road marks, overhead sign, and yellow finish line from the file's `scenery` list. Street Rod 2 never tests a car against any of it in this race, but here the trees have solid trunks that snap in a hard enough hit (`tree_grove.gd`, as in the city and on every track with trees); the rest has no collision.
- **Mulholland drive** (`GameState.RACE_MULHOLLAND`): Street Rod 2's mountain race, 2950 m on one of ten `.trk` courses. `track_sides.gd` builds its hillsides, drops, guard rail, and truss bridge, `course_scenery.gd` its signs, rocks, and road work, and `sawhorse.gd` the sawhorses a car can smash through. `mulholland_traffic.gd` manages dynamic civilian traffic (oncoming and slower same-direction cars) spawned ahead of the race pack, with headlights, 3D spline elevation and pitch alignment, obstacle dodging, and car bumps. Walls and rocks stop a car, and going off an edge with no rail totals it. It has no start lights.
- **Aqueduct race** (`GameState.RACE_AQUEDUCT`): Street Rod 2's race down a concrete channel, 1670 m along `+Z` on `res://assets/tracks/aqueduct.trk`. Cars lean on the banks and are pushed back toward the floor. It has no start lights.
- **Road** (`GameState.RACE_ROAD`): `race_track.gd` hides the strip, loads `res://assets/tracks/track1.trk`, and builds the road mesh. The finish area is moved to the path end. Progress also ends the race when remaining distance is about 1 m, because the opponent is placed on the path rather than driven into the trigger.

Street Rod 2's three races run at night, set by `_set_night()` in `race.gd`. The quarter mile and the road course run by day.

A win is crossing the finish before the opponent. Holding a manual gearbox past critical RPM for 0.55 s blows the engine and ends the race. A race lost to a wreck, a blown engine or a blowout ends with `_halt_cars()`: the player's car `halt()`s, taking the controls away and sliding to a stop at `HALT_DECEL` where it is, and the rival parks. A finished or abandoned race parks both cars at the roadside instead (`_park_cars()`, `race_park.gd`). After winning a money bet on Road Race (`RACE_ROAD`), Aqueduct (`RACE_AQUEDUCT`), or Mulholland Drive (`RACE_MULHOLLAND`), the rival may propose giving a randomly chosen book from `BOOKS` instead of paying the stake (`book_offer_chance()`: `10% * bet_amount / 100`); duplicate copies on the bookshelf do not multiply stat bonuses (`owned_books()`).

### Cars

Both cars are `CharacterBody3D` nodes with `MOTION_MODE_FLOATING` and a child instance of `car_vehicle_visual.tscn`.

`player_race_car.gd` is an arcade model, not a wheel collider:

- Throttle, brake, and coast change `forward_speed`.
- Gear ratios from the equipped gearbox set each gear’s top speed and acceleration. Horsepower scales acceleration against a 280 hp reference.
- Steering uses a bicycle model (`tan(steer) / wheelbase`). Lock tightens with speed.
- The nose can only turn a little faster than the tires can hold the path to (`YAW_GRIP_MARGIN`), so a car over its grip runs wide and the steering can still catch it. Tire grip, ride grip, and what braking or power takes all set that limit.
- Turning past what the wheel asks for bleeds away (`YAW_SETTLE_RATE`) rather than being cut off, so the car carries its rotation as the wheel comes back.
- Cornering takes power away (`_corner_power()`): past half the sideways grip in use, the pull fades, down to a fifth at the limit. On a straight the pull is untouched.
- Heading 0 points along world `+Z`.
- Leaving the pavement cuts acceleration and slows the car to a capped speed.
- The hand brake locks the rear wheels: they keep a quarter of their grip (`HANDBRAKE_REAR_GRIP`), the car slows at `HANDBRAKE_DECEL`, the engine does not drive, and the nose may turn and slide past its usual limits, which ease back after release. In the simulation it is a rear brake, `handbrake_input` on `vehicle_dynamics.gd`, and the tire model does the rest. There, a driver steering against a slide gets opposite lock past the rack limit (`_catch_lock()`).
- `skid_marks.gd` draws marks and tire smoke at the same moments. The simulation gives it each wheel's slip. The arcade drive has no wheels, so it works out what each axle is doing (`front_grip_use` and the rest on `arcade_drive.gd`) and hands that to `record_axles()`, as a rival on rails does from its pull and braking.
- Gas and brake together with the car all but stopped and in gear is a burnout. It does nothing for the launch or the tires so far (see [todo.md](todo.md)), but the back of the car swings round the front axle with the steering and wanders a little on its own (`_swing_burnout()` in `player_race_car.gd`), in both drives, by turning the body and moving it through `move_and_slide()`.
- With `GameState.auto_clutch` off, a manual gearbox has a clutch pedal (`_manual_clutch()` in `player_race_car.gd`; touch controls keep the automatic one). `_read_clutch_pedal()` takes the pedal from `controller.gd`'s `clutch_pedal()` (a wheel pedal, trigger, or stick) and `clutch_held()` (keys and buttons, let up over `CLUTCH_BUTTON_RELEASE_S`), and `_clutch_engagement()` turns it into the share of pull carried, 0 past `CLUTCH_PEDAL_FREE` to 1 under `CLUTCH_PEDAL_ENGAGED`. Both drives multiply the drive by it. While it slips, `_slip_clutch()` sets the engine's own revs between the free revs and the road's, and `get_rpm()` reads those instead of the road's. `_gear_goes_in()` refuses any gear but neutral with the clutch carrying more than `CLUTCH_SHIFT_ENGAGED`, playing the generated "grind" from `shop_sounds.gd`. `_update_stall()` stalls the engine in gear with the clutch all the way out when the road would turn it under `STALL_RPM` for `STALL_HOLD_S` with less than `STALL_GAS`, and starts it after `RESTART_S` with the clutch down or in neutral. A car working its clutch starts in neutral, picked on its first step, after the touch controls decide whether they show.
- With the automatic clutch, in both drives the hand brake works with the clutch in (`_update_clutch()` in `player_race_car.gd`): on the gas the engine holds its revs, or climbs to `CLUTCH_FREE_RPM`, rather than following the road speed down. Once it comes off, the revs fall to the road's at `CLUTCH_CATCH_RATE`, and above `CLUTCH_KICK_SPEED` the gap adds to the pull (`_clutch_kick()`).
- Touching a barrier goes through `wall_scrape.gd`: only the speed going into it is lost, plus some scraping, and the car is turned back along the road.
- `car_body_motion.gd` shows the springs and shocks. Both drives run the same four-corner suspension in `vehicle_dynamics.gd`: the simulation's tires do it as they go, and the arcade drive and a parking car call `ride()` with the acceleration measured from the car's velocity. Only the visuals move: `CarBody` leans, dives, and bounces over the wheels, and the wheels roll, steer, and ride over bumps. The collision box and the car's place on the road do not move.
- Springs and shocks are slots (`SLOT_SPRINGS`, `SLOT_SHOCKS`), changed on the under-car screen. `GameState.race_chassis()` and `opponent_chassis()` turn the parts into `spring_rate`, `shock_rate`, and `ride_lower`, and a worn part does less. `VehicleDynamics.ride_grip()` is the share of grip the suspension leaves, lowered by lean and by how fast the body is moving at its corners. Both drives multiply their tire grip and their steering limit by it, so a stiffer, better damped car corners harder.
- `car_damage.gd` adds up hits on each car from nothing to totaled, by how suddenly the speed changed. Contact between the cars is all in `car_bump.gd`, which shares a hit by weight and turns a car hit off-center. The bodies do not collide with each other: on a slope they would touch before `car_bump.gd` saw a hit. Damage cuts power, a totaled player's car is lost, a totaled rival loses the race, and crash damage wears the parts on the car (`GameState.wear_parts_from_crashes`).
- Manual boxes shift with their shift controls (or touch paddles). Automatic boxes shift themselves. Over-rev is manual only.
- Shift steps run reverse, neutral, first (or drive on an automatic): a step down from first or drive is neutral, and from neutral is reverse once the car is below `REVERSE_ENGAGE_SPEED`. A step up from reverse is neutral. Going into neutral sets no shift time, so a double tap goes straight through it.
- In neutral the engine is free of the road (`_rev_in_neutral()` in `player_race_car.gd`): the revs follow the gas pedal up to `CLUTCH_FREE_RPM` and fall back to idle, through the same `_clutch_rpm` the hand brake uses, so going into gear brings them down to the road's with the same kick. There is no burnout in neutral. On the start line the engine sound gets the gas while the engine revs free.
- Controls in each of the three settings menus opens `controls_setup.gd` (keyboard and gamepad), `controller_setup.gd` (wheel and shifter), and `mouse_setup.gd` as tabs. `controls_tabs.gd` swaps the pages in place over the same menu. A wheel, pedals, and shifter are bound in `controller_setup.gd`, and saved in `GameState.controller_bindings` with the settings. `controller.gd` reads them. Binding keeps the device's GUID. Godot's default joypad events are taken off the menu actions at startup, since they would move the menu focus on any device whenever a wheel turned or a pedal moved. An H-pattern (`_poll_shifter()` in `player_race_car.gd`) sets the gear from whichever button is held, with none held in neutral; any forward position is drive on an automatic, and positions past a car's top gear are its top gear. Up and down buttons work like comma and period. Q and E turn the head about 80°, and Z and C about 165° (`head_look.gd`). The car only changes gear when the lever moves, so the keys still work with a shifter in place.

- Mouse driving is opt-in per axis and saved with independent sensitivities in settings. `mouse_drive.gd` accumulates relative motion, while `player_race_car.gd` combines it with existing steering and pedal inputs in races and free roam. Left-click resets steering and right-click resets acceleration/braking. The car captures the pointer only while driving and resets the axes on pause, focus loss, and resume.
- Pedals are calibrated when bound, since where they rest and how far they go differ between makes. A pedal reads 0 until it first moves, because Godot reports an untouched axis as 0 and one resting at the end of its travel would otherwise read half pressed. The throttle and brake are 0 to 1 in both driving models, and keys and touch are always 1. A bound wheel sets `direct_steer` on both models, which skips the easing and shaping that make a key tap a small turn, and `GameState.steer_sensitivity` scales it, since most wheels turn far past the car's own lock. Nothing here sends force feedback. A wheel SDL takes for a gamepad only delivers the standard gamepad buttons, so its others cannot be bound.
- The driving controls live in `controller.gd`: `amount()` and `action_down()` give how hard each job is being asked for, from any key or gamepad slot, and the car reads those rather than any key. Each job has two keyboard and two gamepad slots, with defaults in `default_keys()` and `default_pad()`, and only changes are kept, in `GameState.control_keys` and `control_pad`. They change on `controls_setup.gd`, opened from all three settings menus. A control does one job, so using it again moves it. Only driving controls change: menu buttons are fixed so nobody can lock themselves out, and Esc always pauses. An answer stays quiet until it comes up again, or binding Pause would count as pressing it.
- A gamepad of a known make (`Input.is_joy_known()`) works with no setup. On the road the car reads it through `controller.gd`, with a stick eased the same as the keys since a stick is not a wheel. Off the road `gamepad.gd`, a child of `GameState`, turns its buttons into what the game already answers to, so no screen needs gamepad code: the D-pad is the arrow keys, A is Enter, and B and Start are Escape. The left stick moves a pointer of its own, drawn as a ring, with A as the left button, X as the right, and the right stick as the wheel. It sends mouse events, and code that asks where the mouse is should call `GameState.pointer_position()`, since the system's pointer does not move. A pad button bound in the wheel setup stops doing its default.
- Graphics in the settings (`graphics_setup.gd`, opened from all three settings menus) holds Fullscreen and the driving HUD's settings, `GameState.hud_items` (what shows, by item) and `hud_size`, with a half-size preview of the race screen built from the same settings. `driving_hud.gd` applies them to the race and the cruise: it shows or hides each line by name, hides the panel when no line is left, and scales the panel about its top right corner and the rev counter about its bottom middle. The touch controls still hide the hint whenever they are up.
- `rumble.gd` turns what the car is doing into gamepad rumble, from `_update_rumble()` in `player_race_car.gd`, scaled by `GameState.rumble_strength`. Each request only lasts a moment and gets renewed, so it dies away by itself in a pause or when the car is gone. `Controller.button_name()` gives a pad's own names by `pad_maker()`, which go by where a button sits, so Godot's X is Square on a PlayStation pad and Y on a Nintendo one. Driving defaults stay in the same places on every pad. Menus ask `confirm_button()` and `back_button()`, per pad, since a Switch pad's A is on the right. ZL and ZR on a Switch pad are plain buttons that Godot reports as full triggers, so the right stick is also gas and brake by default, in the second slot, for a gas pedal it can ease onto.
- `engine_sound.gd` is Street Rod 2's AdLib engine: `sr2_adlib.gd` (a port of its AdLib driver) plays the "motor" timbre from MSR.SND on `opl2.gd` (a YM3812 ported from ymfm, BSD 3-Clause), which fills an `AudioStreamGenerator` at the chip's 49,716 Hz. The RPM, laid onto SR2's 1500–5700 rev counter, sets the bend (`3 rpm - 4500`, the top of the bend at the redline) and the volume (`(rpm - 1500) / 128 + 0x50`), and a one-pole high-pass stands in for the card's output capacitor.
- F1 to F4 pick the four cameras: far, close, cockpit, bumper. A gamepad's camera button, or a button bound for it on a wheel, still steps to the next one. The camera is `top_level` and placed each step: the two chase cameras lag behind the heading and drift with acceleration (`chase_camera.gd`, also used by the cruise), and the other two ride the body's lean. Holding look left or look right (`head_look.gd`, Q and E, or the right stick sideways) yaws that view about 80°, and Z and C, or the right stick click with the stick sideways, yaw it about 165°. It eases back when let go, in every race and on the city cruise, including the automatic drive between places.

`opponent_race_car.gd` uses the same gear idea with a fixed 3-speed ratio set. Stats are the player’s effective vmax and 24 m/s² launch, scaled by the chosen `OPPONENTS` entry. On a road course it advances a path distance and is placed with `sample_at`. On the drag strip it drives straight on `+Z`.

### Track pipeline

`.trk` files are plain JSON, not Godot imports. Format details are in [track-format.md](track-format.md).

```mermaid
flowchart LR
  trk["assets/tracks/*.trk"]
  tf[TrackFile.parse]
  path[Directed start to finish path]
  bake[race_track samples every 2 m]
  mesh[Road, curbs, signs, barriers]
  query["sample_at / closest_sample"]

  trk --> tf --> path --> bake --> mesh
  bake --> query
  query --> player[Player lateral and obstacles]
  query --> ai[Opponent placement]
```

`TrackFile` (`class_name`, `RefCounted`) validates the graph and walks directed roads from the start node to the first finish node. Optional `pois` are separate places, each attached to a street node with `at`. `assets/maps/california.trk` and `assets/maps/st-louis.trk` each place a garage, a drive-in, and a gas station. California also has Royal Rods. St. Louis also has House of Pleasure. Leaving any of those for one of the others plays that town's `cruise.tscn`, a few seconds of automatic driving along that route, then opens the destination. The garage map is signed with the town's name, and a wide arrow at the far side of the sheet drives out that side of town to its highway, then in along the other town's highway to that town's garage, two cruises one after the other. California leaves to the east and St. Louis to the west. `Locations` (`scripts/locations.gd`) is the only place that builds those scene, map, and asset paths. The radio and the dumpster stay in `assets/locations/common`. `race_track.gd` fillets corners, bakes samples (position, yaw, width, surface, road type), and builds meshes plus narrow-road signs from `assets/signs/`. Surfaces (`wet`, `icy`, and so on) are stored on samples and do not change grip yet. In the city, `cruise.gd` merges the scenery buildings with `box_batch.gd` into one mesh per 40 m square, each box's color, roughness, metal and glow on its vertices for `shaders/scenery_box.gdshader`, with the hip and gable roofs of St. Louis's houses as `add_roof()` pieces in the same meshes, and draws the street lamps as one MultiMesh until a lamp is hit and takes its own mesh.

## File structure

```
Street Rod 3/
  project.godot          # name, main scene, autoload, 1280×720
  export_presets.cfg     # Web preset; includes *.trk and *.obj
  scenes/                # one .tscn per screen, plus shared car visual
  scripts/               # one script per scene or subsystem
  assets/
    cars/                # body GLBs
    parts/               # wheel GLB
    music/               # garage.mp3, race.mp3
    signs/               # narrow-road mesh and textures
    tracks/              # track1.trk
    maps/                # california.trk, st-louis.trk
  docs/                  # this documentation and track-format.md
  .github/workflows/     # headless Web export and GitHub Pages deploy
```

Despite its name, `stl_mesh_instance.gd` loads GLB models from `assets/cars/` and `assets/parts/`; there are no STL files in the tree.
