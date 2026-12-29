# Ford small-block V8 (Windsor: 260, 289, 302, 351 W)

| Path | What it is |
| --- | --- |
| `351W-Assembly.STEP` | A SolidWorks 2018 model of a 351 W (exported 2022-03-03), given on 2026-11-24 as the reference for `tools/make_sbf.py`; copied from `~/Downloads`. Two solids: the block with the pan, timing cover and balancer, and the heads, valve covers and intake fused together. No part names, no internals. Its intake is a modern fuel-injected one, its valve covers finned aluminum, its front a serpentine drive |
| `renders/` | Orthographic renders of the STEP from the front, both sides and the top, with a one-inch grid in the script's design frame (inches from the crank, +X toward the back, +Y right, +Z up, the block's middle at X 0) |

No link or license was given for the STEP.

## What was taken from it

The STEP is in inches (millimeters once FreeCAD reads it). Measured in the script's frame:

| Dimension | Value |
| --- | --- |
| Crank axis | the balancer's and the rear main flange's axis |
| Cam bore | 4.93 in above the crank |
| Deck, crank to deck | 9.635 in on the STEP; the script uses Ford's 8.206 in (260, 289, 302) and 9.480 in (351 W) instead |
| Bank angle | 90 degrees |
| Deck width | 2.75 in out and 4.55 in in from the bank's axis |
| Bore spacing | 4.38 in (111.2 mm) |
| Bank offset | the right bank 0.84 in ahead of the left |
| Block faces | back (bellhousing) at X 9.91, front at -9.91; the timing cover's seal face -11.97, its pump face -12.95 |
| Heads | 19.75 in long, centered on their bores; the outline across them in each deck's frame is in `HEAD` |
| Exhaust ports | 0.99 in behind each right bank bore (ahead on the left), high on the exhaust face; two bolts 2.58 in apart |
| Plugs | axis (-0.293, 0.93, 0.221) on the right bank, out, forward and a little up; 0.21 in ahead of each bore |
| Lower head bolts | five a side, 4.38 in apart, on the ledge under the exhaust face |
| Intake ports | at the bores; six bolts a side, 0.715, 4.375 and 9.445 in each way from the bank's middle |
| Distributor | at X -9.34, Y -0.89 |
| Thermostat | at X -10.29, Y 2.58 |
| Oil pan | rail 2.62 in below the crank; the bottom 6.55 in below the crank at the front, 5.57 through the middle, the rear sump 7.93 |
| Balancer | 6.4 in across, X -13.45 to -14.75 |

Not in the STEP, so drawn from Ford's layout of the sixties: the stock cast-iron four-barrel intake, the carburetor and air cleaner (`make_sbc.py`'s), the distributor and coil, the water pump, the V-belt pulleys and fan, the alternator on the right, the fuel pump on the timing cover's left, the oil filter low at the front on the left, the starter on the right and the stamped valve covers. The headers have their own section below. The cast-iron exhaust manifolds are shaped from product photos of stock 260/289/302 manifolds the user sent on 2026-11-25 (not kept here): a flange on each port, a runner curving down from each into a body well under the ports, the plugs in the openings between the runners, the outlet turned down at one end. Sizes were scaled from the 4.38 in port spacing.

## Headers

`tools/make_sbf.py` draws them for each deck with `tools/headers.py`, which the small-block Chevy's and the Ford FE's use too.

| Set | From | Source |
| --- | --- | --- |
| Shorty | A 3D model of Scott Drake's EXHD76 shorty headers for the 260, 289 and 302, measured and not kept here | https://www.scottdrake.com |
| Long tube | `headers/long-tube-d668.jpg`, Doug's Headers D668 | https://pertronixbrands.com/products/dougs-headers-d668-1-5-8-4-tube-full-length-header-ford-mustang-small-block-ford-64-73-metallic-ceramic-coating |

- The shorties follow the EXHD76's tubes bend for bend, each bank its own way, with small shifts where two tubes came too close. They end high beside the bell housing, the left one further back and closer in than the right.
- The long tubes' look is the D668's, but their routes are fitted to this engine, clear of the plugs, the starter and the oil filter.
- The 351 Windsor has the same sets, moved up and out with its taller deck.
- The plugs have right-angle boots with either set on. The tightest is 0.06 inch from a tube, on the right bank's shorty.
- `review/headers-old-and-new.png` shows the references, the first models and these.

## Valve gear and covers

`tools/valve_gear.py sbf-302` and `sbf-351` draw the rocker gear the covers hide and three styles of cover for each head; `tools/make_sbf.py` cuts the pocket in the heads that the gear stands in. The STEP has nothing under its covers, so the gear is drawn from published figures where there are any and by proportion where there are none.

| Feature | Where it comes from |
| --- | --- |
| Valve order | Front to back, intake first on the right bank and exhaust first on the left, as the STEP's exhaust ports lie behind the right bank's bores and ahead of the left's |
| Valve angle | 20 degrees off the bores, as aftermarket heads for the 289 and 302 list it (Edelbrock, AFR) |
| Springs, studs, rockers, pushrods | The small-block Chevy's, which are about the same size; the real rockers are 1.6 to 1 on 3/8 inch studs |
| Pocket in the heads | By eye, inside the covers' outline, 0.86 inch deep |
| Plain finned covers | The Windsor's outline, with fins the whole length |
| Cobra covers | `valve-covers/cobra-powered-by-ford.png`, a photo of a black set for the 260, 289, 302 and 351 W from https://www.kentuckymustang.com/valve-covers-cobra-289-powered-by-ford-black-1964-1-2-1973.html: the crowned face from the spacing of its ten fins, taken as half an inch along the curve, the scale from the outer bolts 13.14 inches apart, and the letters, panel, plate and breather hole traced from the photo flattened out |
| Power by Ford covers | `valve-covers/power-by-ford-*.png`, photos of Scott Drake's VC49 pair for the 289, 302 and 351 W from https://www.scottdrake.com/scott-drake-valve-cover-with-powered-by-ford-logo-chrome-pair-289-302-351w/p/VC49/, with a 3D model of the same pair measured to check the sections: stamped steel, a flat top falling 17 degrees toward the valley, the letters, line, wire bracket and the places of the filler and breather traced from the photos flattened out |

Every cover clears the gear by at least 0.24 inch, and the finned, Cobra and Power by Ford ones clear the stock engine, both headers, the blower and the aluminum intake on both decks.

| Step | State |
| --- | --- |
| Rocker gear, plain finned covers in black or polished, black Cobra covers | In the game, `review/valve-gear-and-covers.png` |
| Plain finned Cobra Jet covers, after https://www.ansenvalvecovers.com/products/ford-428-cobra-jet-valve-covers-polished | Waits for the 428, a Ford FE |
| Chrome Power by Ford covers | In the game, `review/power-by-ford-covers.png`. The 390 and 428 have their own with five bolts, in `reference/parts/ford-fe` |

## The models and SolidCraft 0.74

SolidCraft 0.74 refused two things in the designs saved by the version before it, both changed in `tools/make_sbf.py`: the bores' cut starts 0.05 inch above the deck instead of right on it, and on the 302 the intake runners have 0.06 inch of straight between their two bends. The saved designs of both decks are built with those changes and the rocker pockets. It also meshes a whole engine at about 360,000 triangles against 110,000 before, even after thinning, so the engines' game models are the earlier ones with only the heads replaced.
