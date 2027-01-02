# To do

Ideas that are wanted but not built yet. Bugs go in [bugs.md](bugs.md). Remove an entry when it lands, and record it in `changelog.md`.

## Track maker for players

The track maker ([track-maker.md](track-maker.md)) opens from the main menu's Track Maker button (or the ~ prompt) and has a solo test drive. Wanted later: rivals on made tracks (GitHub issue #222; how a rival drives a course it has never seen is the hard part), and once they do, rivals that take banked corners as the player does, faster than flat ones, somewhere for players to race what they make, a 3D preview while editing, and drawing a curve that becomes nodes.

- scenery available on all track types.
- jumps available on all track types.
- painting the ground's surface as well as its height: gravel, dirt, rock, sand, snow, like the gravel at the edge of the mountain roads. Painted ground is grass, and dirt where it is steep, for now.
- barriers to place anywhere, to keep cars out of where they shouldn't go now that they can drive off onto painted ground.
- hills on the road itself: uphill slows a car and downhill speeds it up only off the road on painted ground so far. On the road a climb drives as it always has, so a hill climb up a painted mountain is no slower than the flat.
- loading a course with painted ground takes longer, more the longer its road: about 5 s more for a Mulholland course, so a 20 km hill climb would add about 25 s. Most of it is finding the nearest road for each point of the 4 m grid near the road, point by point in GDScript (`race_track.gd`'s `_build_painted_ground()`).
- on Mulholland and Aqueduct courses with painted ground, past the ends of the course (more than the run-in behind the start, or past the runoff) the unpainted hillsides, drops and sides carry on as a step the drawn ground only roughly follows, so a car driven out there can float or sink up to a few meters.

## Make burnouts do something

Holding gas and brake with the car stopped is mostly for show so far: the rear wheels spin, the engine revs, the tires smoke and mark the road, and the steering swings the back of the car round (`_update_burnout()` in `player_race_car.gd`, `burn()` in `skid_marks.gd`). It gives the launch nothing and costs nothing. Decided on 2026-11-03 to start this way so it would not change the race balance.

- **Warm tires.** A launch bonus in the simulation from a burnout before the green light, fading over the first part of the race, with too long a burnout overheating the tires and costing grip. In the arcade drive it may stay for show, since launches there have no traction limit to improve.
- **Tire wear and fuel.** A burnout should cost rubber and gas. Tires already wear per race (`wear_parts_after_race()`), and they can blow when worn out.
- **Engine.** Holding it at the limit could add to engine wear or overheat a tired motor. For now it holds a steady 5000 rpm, safely under the rev limit, in any gear.
- **Sound.** Tire screech for burnouts, launches, and slides. There is no tire sound in the game yet. The AdLib engine sound takes its rpm from `get_rpm()`, so it already revs.
- **Rivals.** A rival could do a burnout at the line, more of them higher up the ladder, as a show of strength.
- **Reward.** The crowd or the rival could react, or a good burnout could pay a little at the drive-in.
- **A line lock part.** A part to buy that holds only the front brakes, which is what real drag cars use to do this.
- **Look.** The patch of rubber under a stopped tire is a simple dark quad, and it could grow and blend better. Smoke could hang longer in still air and depend on the tires, with more from slicks.

## Removable bumpers on the last two cars

Bumpers can be stripped and put back as in Street Rod 2 on the Studebaker, the 1960 Corvette, the Styleline and the F100. The 1956 Corvette and the Fairlane are left: they are single fused meshes converted from Street Rod 1, so their bumpers have to be cut out of the body, brackets included (they are unbolted from the frame with the bumper, not left hanging), and whatever the bumper hid modeled (`tools/split_bumpers.py` takes a rule per car). The 1932 Ford has none.

## Chopped roofs

Street Rod 2 also chopped roofs for $70. The 1970 Challenger's can be chopped now (3 inches, $70 in the garage, only how it looks); the other cars wait for roofs that can be.

## Time of day

Street Rod 2's three races run at night for now and the other two by day (`_set_night()` in `race.gd`). Time could become a factor in races later.

## Jumps

The stunt track (`assets/tracks/stunt.trk`) is a first test of cars leaving the road. Every stunt has to be one a car can make: nothing that only ends in a crash. Gap jumps are welcome as long as a car can land them, with a landing ramp it reaches at a speed it can get to, and a loop the car can actually drive round would be welcome too. Not built yet:

- **Gap jumps.** The road's height is one value along it, so there are no holes yet. A gap needs the ground in it dropped away below the road, and the takeoff and landing ramps set so the arc from the takeoff clears it.

- **The car in the air.** It keeps its pitch to the way it is flying, with no rotation of its own from the takeoff, no throttle or brake effect, and no suspension stretching out. The wheels keep turning at road speed.
- **Other tracks.** Jumps are off everywhere else. The street drag's rises could throw a fast car if they were on there, which may suit "it can be fun to hit the peaks".
- **Scenery.** The track is bare: no crowd, no signs, nothing beside the road.

## Round the Torq Thrust spokes

The torq wheel's spokes (`tools/make_wheels.py`) have square front edges, where the real wheel's are rounded, which is a big part of its look. Filleting them in SolidCraft 0.30.1 works for one window (78 seconds) but took over half an hour for five and then failed on the second ("the blend is larger than the neighbouring faces"), and patterning one window's fillet round the wheel fails too. A bevel on the exported mesh in Blender, which `tools/sbc_to_glb.py` already drives, could do it instead, or a later SolidCraft.

## Engines for every make and era

Engines come in families now (`families` in `parts.register`), and the Ford flathead and the Chevy Stovebolt (216 and 235, the Styleline's stock engine) are drawn for their era. The flathead's numbers (150 hp, $600) sit well below the Chevy small-blocks on purpose: it lines up against period Chevys like the Stovebolt, not against the 265 and up. Still to come:

- **More period Chevys** to match the flathead, each a family with its own stock heads, intake, camshaft, distributor and manifolds, and speed parts like the flathead's finned heads and three two-barrel intake.
- **Real Ford Y-block.** The 292 is a stand-in drawn with the Chevy model, and its speed parts are Ford copies of the Chevy ones with the same stats and looks. The Ford small-block has its own models now (`tools/make_sbf.py`), but its speed parts other than the headers, the finned valve covers and the aluminum four-barrel intake are still Ford copies of the Chevy ones.
- **Small-block speed parts as models.** The Chevys are drawn from `tools/make_sbc.py`'s model now, with its cast-iron manifolds and headers, but the high-rise, tri-power and dual-quad intakes, the two-barrel carburetor and the chrome air cleaner are still built from primitives in `engine_assembly.gd`. The Y-block stand-in still uses the old `engine-v8-*.glb`.
- **The Chevy small-block's intake as one casting.** Its runners in `tools/make_sbc.py` are square sections swept over the floor on their own, so where one runs above the floor its underside shows, which a cast intake never does. The small-block Ford's (`tools/make_sbf.py`) fills under each runner down to the floor (`web_under()` and `web_plan()`), and the same could be done for the Chevy's runners, water crossover and heat crossover.
- **Chrysler.** The third make of issue #8. The 426 Hemi is in (`tools/make_hemi.py`) as an option on the Superbird and the Challenger, its gearboxes and rear ends Chrysler copies of the others. The slant six (the 170, 198 and 225, `tools/make_slant6.py`) is in with its own speed parts, sold in the newspaper, but no car comes with one yet. The 383 and 440 wedges are in (`tools/make_wedge.py`) with finned covers, single-plane, dual-quad and Six Pack intakes, headers and blowers, and the Challenger comes with the 383, the R/T's standard engine, or the 440 or the Hemi; the Superbird comes with the 440 or the Hemi. The Six Pack's two-barrel carburetors and their small air cleaners are still the plain built ones every two-barrel intake uses, not models of the real Holleys and their one big oval cleaner.
- **The 426 Hemi's other intakes.** The stock dual-quad is modeled after photos of the real one. The aluminum four-barrel and the race cross-ram are still plain shapes and need photos to be redone from. A dual-quad with tall arched runners is already modeled (`tools/make_hemi.py intake --intake arched`, `hemi-426-intake-arched`) but not in the game: it is kept to be sold as a speed part later.
- **Studebaker.** The 1950 Studebaker Champion has the Commander's 232 V8, with a GM gearbox and rear end until there is material to build Studebaker's own. The Champion's own 169.6 ci six is still wanted too. No stand-in parts drawn with other makes' models in the meantime.
- **A choice of four-barrel carburetors.** Carter AFBs and Holleys sold as parts of their own, to go on any intake with a four-barrel pad, whichever engine it is for. The AFB is its own part already (`tools/afb.py`), but it is a boxy one shared with the 383/440 and the Ford FE and wants redrawing from photos first; the Holley has to be modeled.
- **Studebaker V8.** The 232, 289 and R4 are in the game (`tools/make_stude.py`, `tools/stromberg.py`, `tools/valve_gear.py`). Still to do: tube headers, and a model for the coil on the firewall, which is built from plain shapes in every car but the Starliner, whose bay has one.
- **1953 Starliner.** It is in the game, with its own engine bay on the hood screen. Its three-speed gearbox and Automatic Drive are in the game, and the three-speed is in the complete car (`tools/starliner_complete.py`). The exhaust stays generic pipe.
- **VW Beetle.** The 1967 Beetle runs its own 1600 flat-four in the back, with the hood and timing screens drawn for it (the 1967 car came with the 1500, 53 horsepower; the 1600 is a common swap). The transaxle and the screens under the car are done too (`scripts/transaxle.gd`). It has speed parts of its own: dual Kadrons or Webers, a header, ported heads, finned valve covers, a racing cam, the 009 distributor, two big-bore kits and a 4.37 final drive. Later: the oil-bath air cleaner, an engine sound of its own, and the header's tailpipe or stinger on the car seen from outside.
- **Syrena Sport replica.** It is in the game with a VW 1600 with flat cooling. Later: the Type 3's own intake and air cleaner, and a Type 3 to share the engine with.
- **Car textures without mipmaps.** Every car's `.glb.import` but the Syrena's and the Starliner's has `gltf/embedded_image_handling=3`, which gives its pictures no mipmaps, so fine detail can shimmer at a distance. 2 (Basis Universal) gives them, compressed. Check the look of a car before changing its setting: the pixelized ones are meant to be coarse.
- **Valve covers as a part on more engines.** The VW's, the small-block and big-block Chevys', the small-block Ford's, the Ford FE's, the Hemi's, the 383 and 440's, the slant six's and the Stovebolt's covers are a slot of their own (`SLOT_COVERS`), changed only for looks. Another engine gets the slot by having `covers` parts in the register and its nodes in its layout's `nodes_covers`, but first its rockers and springs have to be modeled (`tools/valve_gear.py`), since they show with the covers off, and its family goes in `FAMILY_ONLY_SINCE` with a new `SAVE_VERSION`. The flathead has none, and the Y-block waits for its own model. No heads are to come with covers: when an engine gets the slot, its heads are sold without them and go in `COVERS_FROM_HEADS`. The small-block Chrysler is to have the 383 and 440's Direct Connection covers too once there is one (photo in `reference/parts/mopar-big-block/valve-covers`, letters in `tools/mopar_lettering.py`).
- **The Chevy big-block's own parts.** The 396, 427 and 454 (`tools/make_bbc.py`, one model) are sold in the newspaper, and the 1967 Impala can come with the 396 or the 427. They have no lifters in the valley, and no speed parts of their own: they use copies of the small-blocks' heads, intakes and headers (drawn with the big-block's own header models), and the stock 450 cfm four-barrel, which is small for them (real big-blocks had a 750 or 800 cfm Quadrajet).
- **Blowers for the Y-block and the flathead.** `tools/make_blower.py` builds a 6-71 blower intake for the Chevy small-block, the small-block Ford (302 and 351 decks), the Ford FE, the 426 Hemi and the Chevy big-block. The Y-block gets one once it is built as itself (see "Real Ford Y-block" above), from its own script's flange and bolt numbers. The flathead gets one too, but it needs references first for the 3-71 and 4-71 blowers that were run on flatheads, and for how they were set up, since its generator stands on top at the front where the snout would go.
- **The Ford FE's other parts.** The 352, 390, 427 and 428 are in (`tools/make_fe.py`, one model, drawn as a late-1960s 390 GT or 428 Cobra Jet), with four intakes, a blower, headers and covers of their own. The Cobra can come with the 427 and the 1970 F-100 with the 390 or, built up, the 428. The 427's own low-riser and medium-riser heads and intakes, its cross-bolted block and side oiler are not modeled, and neither is the tunnel port or the 427 Cammer. The 289 and 427 Cobras are still one car with one body.
- **The speed shop**, the only place to buy engine mounts for a swap across makes (`mounts` parts, `"shop": "speed"`).

## Ground depth

The grass and asphalt got stronger normal maps, their occlusion maps and large-scale patches on branch ground-depth (2026-11-17; settings in `scripts/ground_material.gd`, see [ground-textures.md](ground-textures.md)). Left:

- **Mulholland's dirt and gravel.** Wanted. Only the grass part of `shaders/vertex_ground.gdshader` has the new treatment, so the hillsides and the verge are as flat as the grass was. Give the dirt and gravel the same: a normal strength each (the shader sets one `NORMAL_MAP_DEPTH` for the blend, now mixed by the grass share, so weight it by all three), occlusion (the dirt's `AO_2K` is in `reference/tracks/dirt/` and needs copying to `assets/textures/dirt/`; the gravel's is already in the red channel of its ARM map), and large-scale patches from `ground_macro()` in `shaders/ground_common.gdshaderinc`. Do the same for `gravel()`, Mulholland's gravel stretches, which is still a StandardMaterial3D, so it matches the verge, as was done for the grass.
- **Parallax from the height maps.** Real depth when looking along the ground, which is how the road is seen from the car, at some GPU cost. A StandardMaterial3D can't use a height map with triplanar mapping, which every ground material uses, so it goes in the ground shaders: `shaders/ground_surface.gdshaderinc` for the grass and asphalt, and `vertex_ground.gdshader` for Mulholland. The ground is near flat, so offsetting only the top-down sample (the one taken in the world's XZ) is probably enough. Height maps: the asphalt's `DISP_2K` and the grass's `Displacement.tiff` are in `reference/tracks/` and not copied yet; the dirt's `HEIGHT_2K` and the gravel's `disp_2k` are already in `assets/textures/`. Check the cost on the Compatibility renderer, as the web build uses it.

## Gaps in the Aqueduct's dark middle

The dark strip down the middle of the Aqueduct stops for 20 m in every 120 m (16 gaps, -25 m to 1795 m). That is Street Rod 2's: its strip table has bit 1 on four lines in every 24, the original leaves the middle out over those lines (SRDecomp `sr2/src/game/strip.c`, `strip_draw`), and `tools/make_sr2_courses.py` ends a `gutter` item there. On those lines SR2 also skips `strip_lanes`, which elsewhere turns a car whose side crosses the middle and takes a little speed off it, so the gaps look like where it lets a car cross the middle cleanly. SR3 has no such slowdown, so for now the gaps are only seen. Decide later:

- **Keep them** and give the middle SR2's pull and slowdown, so the gaps mean something.
- **Close them**, for a channel whose low-flow trough runs on unbroken, in the converter or `aqueduct.trk`'s `gutter` items.

## Free roam performance

Measured on 2026-11-14 on branch city-performance, free roam from the garage with the Corvette 1960 under xvfb with Vulkan on lavapipe and a fixed random seed, so the counts are good but the frame rate is not. Before: about 8,400 draw calls, 2.2 million triangles, 9,800 MeshInstance3D nodes and 12,900 nodes. After: about 830 draw calls, 1.6 million triangles, 930 MeshInstance3D nodes and 4,200 nodes. Done there: the scenery buildings merged into one mesh per 40 m square with their look on the vertices (`box_batch.gd`), the street lamps drawn as one MultiMesh until one is hit, the bushes split into 40 m squares with one MultiMesh each, materials shared between the places' boxes, traffic not drawn past 150 m, and the sun's shadows capped at 60 m. Left, in order of likely gain:

- **Lighter car models.** Traffic is 24 cars (`_COUNT` in `cruise_traffic.gd`). Two of the SR1 bodies are still about 0.8 million triangles each (the 1932 coupe 819k, the Fairlane 752k), but both cars will get completely new models, so they are not worth lightening. The 1956 Corvette's came down from 1.13 million to 47k with `tools/c56_light.py`. The 1960 Corvette and F100 are 12k to 19k and the Styleline 40k. The wheels and tires were about 450k a car for the four corners and are now about 65k (`tools/wheel_light.py`). That makes little difference to what is drawn: LODs are generated on import and already stood in for the heavy meshes, so on 2027-01-02 free roam from the garage drew 1.75 million triangles before and after the lighter wheels, and the start of a race 404,000 with the full Corvette and wheels and 379,000 with the light ones. With traffic hidden the frame drops from 1.6 to 1.0 million triangles. Fewer triangles in traffic needs LODs that drop sooner, or fewer cars, not lighter models.
- **The places.** The garage, drive-in, gas station, Royal Rods and House of Pleasure are still built of separate boxes, now with shared materials. They are few, and the garage doors move, so they were not merged.
