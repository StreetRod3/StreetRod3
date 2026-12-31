# VW 1600 flat-four: reference notes

## Usage

| Reference | License | Use |
| --- | --- | --- |
| `1600.blend` (VW Beetle Luxus Edition by CloudHubOmniTeam, Sketchfab) | CC BY 4.0 as listed; the material names are SketchUp's, so the original author is unconfirmed | Proportions |
| `complete-package-1.snapshot.5.zip` (GrabCAD) | GrabCAD: private use; commercial use needs the designer's permission | Measurements only; do not commit |
| `beetle-carburetor.zip` (Mark Burhop, GrabCAD, https://grabcad.com/library/beetle-carburetor) | The same | Measurements only; do not commit |
| Product photos | The shop's | Look only |
| Volkswagen Type 3 Parts Book (TheSamba.com's scans, see below) | Volkswagen's; no license given | Look only; do not commit the scans |

## Measured from the CAD model

| | CAD model | Stock 1600 |
| --- | --- | --- |
| Bore | 94 mm pistons (about 1,915 cc) | 85.5 mm |
| Bore spacing | 126.6 mm | 112 mm |
| Stroke | 68-69 mm | 69 mm |
| Rod length | 137 mm | not checked |

Its carburetors are Keihins from a Harley, and it has no exhaust.

## Stock parts

- Intake manifold 113129701K: single port, one flange per head, for the 1965-70 Beetle 1300 to 1600 with the Solex 30 PICT-1. The thin pipe behind it is the exhaust-heated riser. Photo: https://www.autohausaz.com/pn/JP-113129701K, listing: https://www.heritagepartscentre.com/us/113129701k-inlet-manifold-for-single-port-1300-1600cc.html
- The manifold's photo is `intake-manifold-113129701K.png`. The finned aftermarket valve covers are in `empi-valve-covers.png`; both are product photos, for measuring only.
- Muffler and heat exchanger stubs 113251053AK: the four `113251053AK-*.jpg` photos, https://www.jbugs.com/product/113251053AK.html. The heat riser's pipe runs up the side of one end.
- Carburetor: a Solex PICT on the manifold, drawn after `beetle-carburetor.zip`. The game's "One-barrel carburetor" part gets this shape on the VW.
- Air cleaner: a plain round one. The stock oil-bath cleaner is for later.

## The factory parts book

Volkswagen's own Type 3 Parts Book, scanned by TheSamba.com: https://www.thesamba.com/vw/archives/manuals/type3_parts_book. It has exploded drawings and part numbers for the whole car. The Type 3 is not the Beetle, but its swing-axle gearbox is nearly the same, and it lists many parts by the Beetle's own numbers (111 and 113). Each main group is a PDF of its own; the page also has the later supplements and a Karmann Ghia Type 34 parts list.

| Section | Pages | Used for |
| --- | --- | --- |
| [Group 3, Transmission](https://www.thesamba.com/vw/archives/manuals/type3_parts_book/Type_3_Parts_Book_Group_3_Transmission.pdf) | 3-2, illustration 20 | The case and its ribs, the gear carrier, the gearshift housing, the final drive covers, the plugs, the mounts; the counts of nuts and studs |
| [Group 5, Rear axle](https://www.thesamba.com/vw/archives/manuals/type3_parts_book/Type_3_Parts_Book_Group_5_Rear_Axle_Differential.pdf) | 5-2, illustration 25 | The axle tubes, their retainers and boots, the wheel bearings' housings |
| [Group 1, Engine](https://www.thesamba.com/vw/archives/manuals/type3_parts_book/Type_3_Parts_Book_Group_1_Engine.pdf) | 1-31e to 1-36, illustrations 5, A5 and B4 | The flat cooling: the fan and its housing, the generator's saddle and strap, the oil cooler lying down |
| Group 2, Exhaust | Illustration 13 | The flat engine's muffler, its shields and its one tailpipe |

## The flat cooling

`tools/make_vw.py pancake` (`tools/vw_pancake.py`) is the same engine in the Type 3's flat dress, for the Syrena Sport and a Type 3 later (`review/flat-cooling.png`). The Beetle's upright shroud is too tall for the Syrena's trunk lid.

The parts book gives no sizes but the generator strap's, 90 or 105 mm. The arms and the fan's oval give the drawing's angle, and the strap its scale:

| | From the drawing | Built |
| --- | --- | --- |
| Fan | About 255 mm across | 248 mm |
| Housing | About 325 mm across | 312 to 338 mm, opening out toward each arm |
| Arms' ends | 330 to 365 mm from the middle | 340 mm |
| Generator from the crank | 194 mm to the left, 99 mm up | 194 mm, 118 mm |

- The generator and the arms sit a little higher than drawn, to clear the exhaust.
- The belt, coil, filler box and hoses are placed by eye. The coil on the right arm is a guess.
- Left off: the intake housing over the pulley and its bellows, which a Type 3 needs. Without them the pulley and its timing mark can be seen. The studs they bolt to are there.
- It has no intake of its own; the Kadrons fit it.

In the Syrena the crank is 380.5 mm up, over the drawing's back axle. The Kadrons' wing nuts clear the lid by 11 mm and the rest is in that car's notes (`reference/cars/syrena/notes.md`).

## Upgrade

- Dual Kadrons (Brosol / Solex 40-44 EIS, one single barrel over each head): exploded view in `s-l1600.jpg`, https://www.ebay.com/itm/114470504839

## Speed parts

| Part | Reference | Taken from it |
| --- | --- | --- |
| Dual Weber 48 IDAs | [Dimensioned drawing of a throttle body on Weber's IDA flange](https://efihardware.com/download/66/801-045-801-050-801-055-IDA-Throttle-Body-Technical-Drawing), [exploded view](https://appletreeauto.com/files/attachments/36888/48IDA.pdf), [the Beetle kit](https://www.jbugs.com/product/43-7328.html), [its linkage](https://jbugs.com/product/43-5240.html) | Bores 120 mm apart, the studs' pattern; the shapes |
| Finned covers | EMPI's bolt-on covers with black between polished fins; [bolted on through the rocker posts](https://www.appletreeauto.com/VW-CYLINDER-HEADS/VALVE-COVERS-and-ACCESSORIES/valve-covers-aluminum-bolt-on-fits-1500cc-and-up-vw) | The look; no maker's badge |
| Header | [Header alone](https://www.jbugs.com/product/00-3100-0.html), [with mufflers](https://www.appletreeauto.com/premium-exhaust-header-with-dual-quiet-mufflers-for-beetle), [merged with a stinger](https://www.heritagepartscentre.com/us/ac251708-stainless-steel-merged-exhaust-manifold-1-5-8.html) | How the front ports' tubes cross over; 1-3/8 inch tube |
| Header for the flat cooling | [EMPI's for the Type 3](https://www.jbugs.com/product/3661-7.html) | No tube crosses over: each side's stay on their own side and meet in the middle, low behind the fan housing; 1-3/8 inch tube, three-bolt flange. [A-1's Sidewinder](https://vwparts.aircooled.net/A-1-Sidewinder-Racing-Header-VW-Type-3-p/a-1-swtp3112-swtp3134.htm) merges sideways instead |
| 009 distributor | [Bosch 009 style](https://jbugs.com/product/0231178009.html) | No vacuum can, the condenser and its green lead, the red cap |
| Big bore | [Rebuild kits with 88 to 94 mm barrels](https://www.jbugs.com/product/VW1600ENGINEREBUILD.html) | 88 mm (1,679 cc) slips into a stock case and heads; 94 mm (1,915 cc) needs both machined |

## Building it

`tools/make_vw.py` draws the engine from numbers.

| Step | State |
| --- | --- |
| Bare engine: case, cylinders, pistons, heads, rocker gear, covers, pushrod tubes, flywheel | Done, `review/bare-engine.png` |
| Stock dress: tin, shroud, fan, oil cooler, generator, belt, distributor, coil, wires, fuel pump, intake, Solex, air cleaner, muffler, heat exchangers, hoses | Done, `review/stock-engine.png` |
| Dual Kadrons with manifolds, linkage, fuel hoses and air cleaners (`make_vw.py kadrons`) | Done, `review/kadrons.png` |
| Transaxle with its axle tubes, starter and clutch release (`make_vw.py transaxle`; `transaxle-short` has the axles 50 mm shorter a side, for the Syrena Sport; in the game) | Done, `review/transaxle.png` |
| Speed parts: dual Webers, finned covers, header with a stinger or a muffler, 009 distributor, 88 and 94 mm barrels (`make_vw.py idas`, `covers`, `stinger`, `muffler`, `distributor`, `bigbore88`, `bigbore94`) | Done, `review/speed-parts.png`; in the game |
| Header for the flat cooling, with a stinger or a muffler (`make_vw.py flat-stinger`, `flat-muffler`) | Done, `review/flat-headers.png`; in the game, `review/flat-headers-in-game.png` |
| In the game: the parts, the hood and timing screens | Done, `review/hood-screen.png` |
| In the game: the under-car and transmission screens | Done, `review/under-car.png`, `review/transmission-screen.png` |

The SolidCraft designs in `resources/engines/` (`engine-vw-1600.sc`, `vw-transaxle.sc` and a `vw-1600-*.sc` for each speed part) hold the finished meshes as mesh bodies. They have no sketches or features to edit: to change a shape, change the script and run it again.

The game's meshes of the flat-cooled engine and the short transaxle have fewer triangles than their designs (`LIGHT` in `tools/make_vw.py`): each body is simplified by `tools/syrena_light.py` until it would move 0.35 mm, less for small ones, and is left alone where that would change how it catches the light. `--full` writes the mesh with every triangle.

| Choice | Why |
| --- | --- |
| Bores 112 mm apart | Volkswagen's spacing (https://en.wikipedia.org/wiki/Volkswagen_air-cooled_engine) |
| Left bank 37 mm nearer the flywheel | The CAD model's 42 mm, closed up in the same proportion; not checked against a real case |
| Pushrod tubes spaced evenly between the banks | Both heads are the same part, turned round |
| Stamped covers with a wire bail | The CAD model has bolt-on finned aluminum ones |
| Oil cooler standing inside the shroud | The single-port engine's place for it; the cooler in its own housing behind the shroud came later |
| Plain round air cleaner | The oil bath one can come later |
| Muffler sized from the photos | Its inlets are placed to meet this engine's exhaust ports |
| Carburetor shaped after the Solex PICT | The stock one-barrel |
| Kadrons shaped after the parts sheet, sizes estimated | No dimensions were found; the sheet gives the parts and their proportions |
| Kadrons stand outside the shroud, on manifolds leaning out | The shroud is wider than the ports are apart |
| Hex bar across the shroud works both throttles | The linkage sold with the kits |
| Plates over the heat riser's ports | The stock manifold's riser comes off with it |
| Transaxle's axle 150 mm ahead of the engine's face, 55 mm below the crank | Read off the proportions of the parts book's drawing; the FBX car has it at 80 to 96 mm, which leaves no room for the clutch behind the final drive |
| Transaxle's other sizes estimated | The parts book gives shapes, counts and thread sizes, but no dimensions of the castings |
| Square mount strap under the housing | The Type 3's, from the drawing; not checked against a Beetle's |
| Webers' two barrels join at one port | The real manifolds are for dual-port heads; this engine's heads have a single port |
| Weber's sizes above its flange from owners and a photo | The drawing gives the flange, the bores and nothing of the carburetor's own height. It is a part of its own now, `tools/weber.py`, shared with the Ford FE; `reference/parts/ford-fe/notes.md` has where its numbers are from |
| Header's crossing tubes under the crank pulley | Clear of the timing marks and the belt |
| Header's collector and muffler low, behind the engine | The body's apron comes down to about 130 mm below the crank there |
| Caps on the shroud's heater necks with the header | It has no heater boxes for the hoses to go to |
| Right bank's far plug wire 12 mm further out | Clear of the Weber's manifold |

## Fit in the Beetle

The engine's meshes against the body's outer skin, with the engine's flywheel face set at different distances behind the rear axle. The crank is at axle height, 0.33 m, or 4 cm above it.

| Face behind the axle | Crank at 0.33 m | Crank at 0.37 m |
| --- | --- | --- |
| 5 cm | Everything fits | Everything fits |
| 10 cm | Everything fits | Stock air cleaner 6 cm out, Kadron cleaners 3 cm |
| 14 cm | Stock air cleaner 7 cm out, Kadron cleaners 5 cm | Stock air cleaner 9 cm out, Kadron cleaners 11 cm |

Placed by the FBX car below, the engine's face goes about 8 cm behind the axle with the crank about 2.5 cm above it or less. There the stock air cleaner and the Kadrons both clear the body.

## Layout from the FBX car

General idea only, read off the full-size FBX of a whole car; none of its meshes are used.

| | Size or place |
| --- | --- |
| Axle's center to the engine's face | 80 to 96 mm |
| Crank above the axle | About 53 mm |
| Flange to the engine | Round plate, 145 mm radius |
| Case ahead of the flange | About 350 mm long, tapering from 113 mm half-width at the axle to 72 mm at the nose |
| Side plates at the axles | Round, 52 mm radius |
| Axle tubes | 20 mm radius, out to 585 mm from the middle, with a flared boot at each end (36 mm radius at the case, 40 mm at the wheel) |
| Torsion bar tube | 32 mm radius, across the car ahead of the nose |
