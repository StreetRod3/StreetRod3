# Ford FE big-block (352, 390, 427, 428)

The engine is not in the game yet (`docs/todo.md`, "Ford FE and the 427 Cobra"). What is here is for when it is built.

The links are in `source.md`. Everything here is used for shapes and dimensions only; nothing of it goes into the game.

| What | Reference |
| --- | --- |
| Block | Ford's drawings of the 427 block: `Block Assembly - *.jpg`, `FordBlock-*.jpg`, `picture*frame*.jpg`, `All mixed 007` to `027`, `085` to `087`; the rear face, `rm1458rear427block.jpg` |
| Heads | Ford's drawing of the medium-riser head, C5AE-6049-G: `rm0742` to `rm0767`; the exhaust face, `feexhpattern2a075.jpg` |
| Front and bottom | Ford's drawings of the timing cover (`rm1100` to `rm1110`), water pump, pulleys, damper, thermostat housing, distributor and 428 Cobra Jet oil pan (`rm0886cjoilpanc9ze6675b.jpg`) |
| Stock dress | Ford's photos: `428CJ.jpg`, `1966 390 4V.jpg`, `427Mustang.jpg` |
| Cobra Jet valve cover | Ford's drawing, `rmiller0735cjvalvecoverview.jpg` |
| Single four-barrel intake | Ford's drawing of the medium-riser, C6AE-9425-H (`rm1150` to `rm1163`), for the flanges, bolts and ends all FE intakes share; photos of it, the aluminum Police Interceptor and the iron 428 Cobra Jet in `intakes/` |
| Tri-power, dual-quad, Weber and blower intakes | Photos in `intakes/`. The dual-quad is the 427 low-riser, C3AE-9425-J |
| Exhaust manifolds | Photos of the 390 GT and 428 Cobra Jet castings in `exhaust-manifolds/` |
| Weber carburetors and linkage | `engine-ford-427.snapshot.4.zip`, a CAD model from GrabCAD |

The GrabCAD model is not to be used for the engine itself: its core plugs are 4.34 in apart and its spark plugs 4.13 in, where Ford's drawing has the FE's bores 4.63 in apart, and its valve covers do not reach over the intake as an FE's do.

## The model

`tools/make_fe.py` builds the stock engine, one model for all four sizes, and `tools/valve_gear.py fe` the rocker gear under its covers. The renders beside the photos are in `renders/`: `stock-vs-photos.png`, `stock-four-sides.png` and `stock-parts-off.png`.

| Part | Where its numbers are from |
| --- | --- |
| Block, heads, intake flanges and bolts, valve cover bolts, timing cover, distributor, pan | Ford's drawings |
| Rocker gear | Ford's drawings: the head's for the stands, springs and bolts, `Support - Valve Rocker Arm Shafts C5AE-6531-A.jpg` for the stands and `Arm Assembly - Valve Rocker EDC-6529-C.jpg` for the adjustable rockers. The head's floor between them is by eye from `intakes/medium-riser-4v-on-heads.jpg`. The sheet-metal drip tray under the shafts is left off |
| Intake's runners, plenum and bosses | By eye from `intakes/428-cj-iron-c8oe-9425-c.jpg`, `intakes/police-interceptor-c7ae-9425-f.jpg` and `intakes/medium-riser-4v-on-heads.jpg`. Cylinders 1, 4, 6 and 7 feed from the upper level and 2, 3, 5 and 8 from the lower one |
| Lifter valley | The ridge, tappet bosses and drain slots are from the block drawing's sections and its view from above; the ribs' depth and the fillets are by eye |
| Exhaust manifolds | Traced from `428-cj-left-late-c8oe-9431-b.jpg` and `428-cj-right-late-c9oe-9430-d.jpg`, set to scale by the head's bolt holes. How far they stand out from the head, and where the right one's outlet ends, are estimates: the photos are straight on |
| Stamped valve covers' section, water pump, alternator, fuel pump, oil filter adapter, starter, air cleaner | Judged by eye from Ford's photos |
| Bellhousing flange's outline | The bolts' spacing is from `rm1458rear427block.jpg`; the outline round them is an estimate |

The block has no cross-bolts, which only the 427 has.

## The aluminum intakes

`python3 tools/make_fe.py intake --intake NAME` builds each one, to go on in place of the stock intake. `renders/intakes-vs-photos.png` has them beside the photos.

| Intake | After | Carburetors' pads, inches back from the block's middle |
| --- | --- | --- |
| `single` | The 428 Police Interceptor's, C7AE-9425-F | One four-barrel at 0.09 |
| `dualquad` | The 427 low-riser's, C3AE-9425-J | Two four-barrels at -3.75 and 3.85, their pads 7.6 apart so that the carburetors clear each other and the distributor |
| `tripower` | The tri-power in `intakes/tri-power-bare.jpg` | Three two-barrels at -4.05, 1.1 and 6.25 |

The flanges, bolts and pushrod holes are the stock one's, from Ford's drawings; the runners, pads and bosses are by eye from the photos. The low-riser's right side is hidden in its photos, so its runners there follow the left side's. The cast lettering is left off.

## The Webers

The carburetor is a part of its own, `carb-weber-48ida`, for any engine: `python3 tools/weber.py` builds it, with open flared stacks. The rubber rings and mesh screens on the photo's are left off. `python3 tools/make_fe.py intake --intake weber` builds the FE's bare manifold with the linkage and fuel line that go on once the carburetors are fitted; `weber_places()` in that script has where the four stand, the left bank's turned half round. `renders/webers-vs-photo.png` has them together beside the photo and `renders/weber-parts.png` has the parts apart.

| Part | Where its numbers are from |
| --- | --- |
| Carburetor's flange and bores | Weber's: bores 120 mm apart, studs 45 by 64 mm (`reference/parts/vw-1600/notes.md`). The FE's ports are 4.63 in apart, so the bores stand within 0.05 in of them |
| Carburetor's shape | [Weber's exploded view of the 48 IDA](https://appletreeauto.com/files/attachments/36888/48IDA.pdf) and `intakes/weber-on-fe.jpg` |
| Carburetor's height, 4.9 in to the stacks' seats | Weber's drawing leaves it out. [An owner gives 5 in](https://www.speedsterowners.com/topic/fs-weber-48-ida-carbs?nc=1), and a camera fitted to the eight stacks in the photo gives 4.8 in, from 4.7 to 4.95. [Another owner has it about 7 in](https://pantera.infopop.cc/topic/weber-idf-s-and-panteras?page=2&nc=1) to the top of the stacks, against 7.16 in here |
| Stacks, 2.26 in tall and 2¾ in across the bell | [Pegasus's listing](https://www.pegasusautoracing.com/productdetails.asp?RecID=31894), 57.5 by 70 mm. The photo gives the same height; the tube, 2.2 in across, is measured off it |
| Throttle shaft, 8½ in end to end | The owner who gives the 5 in, taken as the shaft's ends |
| Manifold's runners and pads | The photo hides them. Each runs straight out of its port and turns up to a two-stud pad, as on [Speedmaster's individual-runner manifolds](https://www.speedmaster79.com/Ford-FE-390-427-428-Downdraft-EFI-Stack-Intake-Manifold-System-Complete-Black) |
| Manifold's flanges, bolts, pushrod holes, water crossover | The other FE intakes' |
| Fins on the deck, gauge, hoses, the rod across | The photo |
| Fuel line down to the pump, the levers between the carburetors | Made up to fit this engine; the photo does not show them whole |

The Beetle's pair in the game is this same model.

## The blower

`python3 tools/make_blower.py fe` builds it: the 6-71 the other engines have, its case, top and drive unchanged, on a manifold for the FE. `renders/blower-vs-photos.png` has it beside the photos.

| Part | Where its numbers are from |
| --- | --- |
| Case, top plate, snout, pulleys, belt | `reference/parts/supercharger/`, as on the other engines |
| Manifold's flanges, rails, bolts, water crossover, distributor's seat | The other FE intakes' |
| Manifold's box, the runners out of its sides | `intakes/blower-front.jpg`, `blower-back.jpg`, `blower-ports-1.jpg`, `blower-ports-2.jpg` |
| Box's height, 16.2 in over the crank | Taller than the photos' manifold: the snout has to pass half an inch over the distributor's cap |

The box is closed on top, where the case always covers it. The fan and its clutch come off with a blower, since the belt runs through their place.

| Path | What it is |
| --- | --- |
| `valve-covers/power-by-ford-*.png` | Photos of Scott Drake's C6OZ-6A582-C chrome covers, stamped steel for the 390 and 428, from https://www.summitracing.com/part/scott-drake/c6oz-6a582-c/2215788: the pair, one from below, the letters close up, and one from the side |

What the photos show:

- Five bolts a cover: one at each end and one in the middle along one long edge, two along the other. The small-block Ford's covers have six, so these do not fit it.
- "POWER BY Ford", raised in the crown's top, with a raised line under POWER BY that steps up over Ford.
- A twist-in filler hole at one end of the crown, a small bracket on the side under the letters, wire clips round the edge, and a baffle under the filler hole.

| Valve cover styles | State |
| --- | --- |
| Chrome Power by Ford | Modeled, `fe-valve-covers-power` |
| Plain finned Cobra Jet, after https://www.ansenvalvecovers.com/products/ford-428-cobra-jet-valve-covers-polished | Modeled, `fe-valve-covers-finned` |

`python3 tools/valve_gear.py fe --out assets/parts` builds both with the rocker gear. `renders/covers-vs-photos.png` has them beside the photos and `renders/covers-on-engine.png` on the engine.

| Part | Where its numbers are from |
| --- | --- |
| Finned cover's outline, fins, plate pad, filler boss and cut-off corner | Ford's drawing, `rmiller0735cjvalvecoverview.jpg`, set to scale by its five bolts |
| Finned cover's height and section | `valve-covers/cobra-jet-finned-*.jpg`, from the listing above, which gives 4 1/8 in outside and 3 5/16 in inside; Ford's drawing has 3.30 in for reference |
| Chrome cover's plan | `valve-covers/power-by-ford-inside.png`, set to scale by its bolts |
| Chrome cover's height and section | By eye from the other three photos; no dimension for it was found |
| Chrome cover's name | The small-block Ford's Power by Ford lettering, sized to this cover, with the line under it unbroken as it is here |

Both sides' covers are one part turned end for end, so the filler's hole is at the front on the left and at the back on the right. The left one has the oil cap and the right one a breather. The rocker gear clears the outer skin by a third of an inch or more in both.

## The headers

`python3 tools/make_fe.py headers --headers shorty` (or `long`) builds a set for both heads. `renders/headers-vs-photos.png` has them beside the photos.

| Part | Where its numbers are from |
| --- | --- |
| Flange | `headers/shorty-14-bolt-pair.jpg`, set to scale by its port spacing, which is the FE's own; its bolts are the ones over and under each port on the head |
| Shorty primaries and collector | The same photo: 1¾ in tubes, a 3 in outlet, how far down and back the collector sits. The real set follows the head's slant in under the engine; these drop straight down, because the starter here stands out further than there is room for |
| Long-tube primaries and collector | 2 in tubes, a 3½ in collector and a 3/8 in flange, as the listing for `headers/long-tube-d627.jpg` gives. How they run is made up to clear this engine: the photo's set is for one car, and carries two of its tubes across under the engine |

The primaries are drawn as one skin each, from the port's shape at the flange to round, and put into the design as meshes; the flanges and collectors are SolidCraft bodies.

## Triangle budgets

The stock engine and every intake were thinned once they were all modeled: the engine from 178,148 triangles to 107,207, the blower from 36,492 to 16,650, the single four-barrel intake from 37,740 to 18,072, the dual-quad from 39,698 to 18,674, the tri-power from 40,168 to 19,144 and the Webers' manifold from 43,084 to 22,260. The intakes' castings get 12,000 triangles and the blower's 8,000; at 8,000 the smaller bosses of an ordinary intake start to melt into the casting. The upper pulley keeps its full budget because the highlight on its cone turns lumpy below that. Before and after, side by side: `renders/thinned-before-after.png`. The rocker gear went from 66,030 to 44,402, mostly from the head's top under it and the round pieces' sides (`renders/rocker-gear-thinned.png`); its springs keep 13 steps to a turn, since fewer show corners up close.

## In the game

Family `ford-fe` in `assets/parts/parts.register`, laid out by `_fe_layout()` in `scripts/engine_assembly.gd`. The four sizes share the one model.

| Engine | Horsepower | Price |
| --- | --- | --- |
| 352 | 300 | $1,900 |
| 390 | 335 | $2,600 |
| 428 | 400 | $3,600 |
| 427 | 425 | $4,400 |

The hood screen draws the bolts it turns itself, so `head_bolts_turned_*` and `intake_bolts_turned_*` are nodes of their own in the models and are left out there.
