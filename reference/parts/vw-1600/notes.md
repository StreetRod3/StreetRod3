# VW 1600 flat-four: reference notes

## Usage

| Reference | License | Use |
| --- | --- | --- |
| `1600.blend` (VW Beetle Luxus Edition by CloudHubOmniTeam, Sketchfab) | CC BY 4.0 as listed; the material names are SketchUp's, so the original author is unconfirmed | Proportions |
| `complete-package-1.snapshot.5.zip` (GrabCAD) | GrabCAD: private use; commercial use needs the designer's permission | Measurements only; do not commit |
| `beetle-carburetor.zip` (Mark Burhop, GrabCAD, https://grabcad.com/library/beetle-carburetor) | The same | Measurements only; do not commit |
| Product photos | The shop's | Look only |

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
- Muffler and heat exchanger stubs 113251053AK: the four `113251053AK-*.jpg` photos, https://www.jbugs.com/product/113251053AK.html. The heat riser's pipe runs up the side of one end.
- Carburetor: a Solex PICT on the manifold, drawn after `beetle-carburetor.zip`. The game's "One-barrel carburetor" part gets this shape on the VW.
- Air cleaner: a plain round one. The stock oil-bath cleaner is for later.

## Upgrade

- Dual Kadrons (Brosol / Solex 40-44 EIS, one single barrel over each head): exploded view in `s-l1600.jpg`, https://www.ebay.com/itm/114470504839

## Building it

`tools/make_vw.py` draws the engine from numbers.

| Step | State |
| --- | --- |
| Bare engine: case, cylinders, pistons, heads, rocker gear, covers, pushrod tubes, flywheel | Done, `review/bare-engine.png` |
| Stock dress: tin, shroud, fan, oil cooler, generator, belt, distributor, coil, wires, fuel pump, intake, Solex, air cleaner, muffler, heat exchangers, hoses | Done, `review/stock-engine.png` |
| Dual Kadrons with manifolds, linkage, fuel hoses and air cleaners (`make_vw.py kadrons`) | Done, `review/kadrons.png` |
| Transaxle | To do, on the general layout below |
| In the game: the parts, the hood and timing screens | Done, `review/hood-screen.png` |
| In the game: the under-car and transmission screens | To do with the transaxle |

The SolidCraft designs, `engine-vw-1600.sc` and `vw-1600-intake-kadron.sc` in `resources/engines/`, hold the finished meshes as mesh bodies. They have no sketches or features to edit: to change a shape, change the script and run it again.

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
