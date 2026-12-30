# Chrysler 426 Hemi (Street Hemi)

| Path | What it is |
| --- | --- |
| `hemi-426.stl` | A rough sculpt of a Street Hemi with its transmission, dual quads and headers, given on 2026-11-26 as the reference for `tools/make_hemi.py`; copied from `~/Downloads`. One shell, 1,000,102 triangles, normalized to 1.0 along its length (no units); head, block and manifolds blend into each other |
| `../mopar-big-block/24470110-B-RB-ENGINE.pdf` | Chrysler Direct Connection Race Bulletin #2 (P4007910, 1980), the B and RB wedge engines' racing manual: the raised block's dimensions, which the Hemi's own block shares, and notes on what Hemi parts interchange with the wedges (water pump, bellhousing, distributor by adapter, main bearings, oil and fuel pumps). Kept with the 383 and 440 wedges' references |
| `Hemi-cross-section.gif` | A cutaway across a race Hemi (cross-ram, headers): the heads' general shape, the plug tubes |
| `BB_Mopar_bell4.jpg` | The B/RB (and Hemi) bellhousing bolt pattern |
| `allpar-hemi-layout-1963.jpg` | Chrysler's original design layout of the Hemi, July 1963 (titled "RB Hemi", allpar.com, courtesy of Willem Weertman): the head in plan, the intake flange and ports |
| `allpar-street-hemi-1966.jpg` | A photo of a 1966 Street Hemi with tandem four-barrels (allpar.com via W. Weertman): the colors, the valve covers, the exhaust manifolds, the front |

No link or license was given for the STL. A CGTrader listing ("vintage-hemi-engine") was also suggested; its page would not load for a script, so nothing was taken from it.

## Scale and frame

The STL is scaled by 57.6 to inches, which puts its exhaust ports 4.80 in apart (the Hemi's bore spacing). In the script's frame (inches, +X toward the back, +Y right, +Z up, the crank on the X axis), the STL's (x, y, z) is (−(y − 0.1333) × 57.6, x × 57.6, (z + 0.1146) × 57.6): its front is +y, its right +x, its crank at z −0.1146.

## Numbers from Chrysler

The 426 Hemi is not one of the B or RB wedges: its block is its own casting, cross-bolted, with its own head bolt pattern and engine mounting lugs (bulletin p. 4), but it is laid out on the raised-block wedge's dimensions, so the deck height, bore spacing and stroke are the RB's.

| Dimension | Value |
| --- | --- |
| Deck height, crank to deck | 10.725 in (the raised block's, bulletin p. 4) |
| Bore × stroke | 4.25 × 3.75 in |
| Rod | 6.86 in |
| Bore spacing | 4.80 in (bulletin p. 4) |
| Bank angle | 90 degrees |
| Left bank | ahead of the right (cylinder 1 is the left front) |
| Distributor | right front: the bulletin (p. 2) puts all B and RB distributors there, and the Hemi takes an RB distributor (p. 4) |
| Oil filter | low on the left, on the oil pump |
| Water pump | interchangeable with the B and RB wedges' (bulletin p. 3) |

## What was taken from the sculpt

| Feature | Value (script frame) |
| --- | --- |
| Heads | the outline across the bank: exhaust face square to the ground at y ≈ 13.1, the rail from (14.0, 11.8) to (6.7, 16.2), the intake face high over the valley |
| Valve covers | the crown at z ≈ 16.9; their section and outline are from the 1963 layout (below) |
| Intake | one long body along the middle, carb pads near z 21, carburetors about 8 in apart |
| Front | the water pump high (hub at z ≈ 9.2), a big pump pulley, the alternator high on the right at (7.2, 10), the fan at x ≈ −19 |
| Oil pan | rail to about 12.3 in under the crank, deepest at the front |

The sculpt's pan rail sits at the crank's height, but Chrysler's big blocks are deep-skirted, so the script puts the rail 3 in below the crank. The sculpt's distributor stands in the middle of the front; the script follows Chrysler's right-front location.

From the 1966 photo: Hemi Orange paint, crinkle-black valve covers bolted round their flange with a well for each plug's wire on top, black pulleys and fan, cast exhaust manifolds shaped like headers with the outlet at the back.

## Headers

`tools/make_hemi.py headers` draws them with `tools/headers.py`, which the other V8s' use too.

| Set | From | Source |
| --- | --- | --- |
| Long tube | `headers/long-tube-hooker-5210.jpg`, Hooker's 5210 for the 426 in the 1967 to 1971 B and E bodies | https://shdp.ca/collections/performance-parts/products/hooker-5210-1hkr-super-competition-long-tube-headers-ceramic-coated |
| Shorty | `headers/shorty-patriot-h8204-331-392.jpg`, Patriot's H8204 tight-tuck set for the older 331 to 392 Hemis; no shorty for the 426 itself was found | https://pertronixbrands.com/products/patriot-exhaust-h8204-1-2-tight-tuck-header-street-rod-universal-331-392-hemi-me |
| Flange | `headers/gaskets-hg9108.jpg`, Doug's HG9108 square-port gaskets for the 426 | https://pertronixbrands.com/products/dougs-headers-hg9108-chrysler-426-hemi-round-port-header-flange-gaskets |

- The routes are fitted to this engine and are not the sets' own bends. Both banks have the same, mirrored.
- Hooker's set has a tube on each side that crosses over outside the others. Here it would stand about 2 in farther out than any other tube, so it is left out.
- The long tubes are 2 in where Hooker's are 2 1/8; Hedman's 75350 for the 426 is 2 in as well. The shorties are 1 7/8.
- The flange is the gaskets' straight bar, its bolts where this head has its ears, one either side of each port, not in the gaskets' own pattern.

## Street Hemi dual-quad intake

`tools/make_hemi.py` draws the stock intake (casting 2780543) as part of the engine: a distance-field casting (`tools/castings.py`) with a machined plate and bolts drawn in SolidCraft.

| Photo | From |
| --- | --- |
| `intake/street-hemi-top.jpg`, a real one from above | https://ultimatemusclecar.com, its 426 Hemi intake guide |
| `intake/street-hemi-three-quarter.png`, `intake/street-hemi-underside.png`, a reproduction from the original tooling | https://www.manciniracing.com/newstheincas.html |
| `intake/street-hemi-front.jpg`, `intake/street-hemi-rear.jpg`, a real one | https://www.forbbodiesonly.com, thread 150273 |

The camera's place in the top and three-quarter photos was worked out from the bolts, which stand 4.80 in apart by the cylinder. Points seen in both give the heights.

| Feature | Value |
| --- | --- |
| Levels | two: cylinders 1 and 7 (the left bank's ends) and 4 and 6 (the right bank's middle) come off the top one, level with the plate; 3, 5, 2 and 8 come out from under it |
| Low runners | flat tops about 2 in below the plate, a little under the bolts' bosses |
| Plate | about 2 in above the bolts' seats, 13.3 by 5.1 in, ears at the corners with the ends hollowed between |
| Bolts | upright, in tall round bosses at the edge, 1.25 in to either side of each port |
| Left bank | a square two-hole lug at the front, the middle and the rear |

Where it differs from the real one:

- The plate is longer and wider, since this engine's carburetors are bigger and stand 8.2 in apart, not 6.75.
- The front right corner is cut away for the distributor, which stands closer in here.
- The casting numbers and the star are left off.
- The plate sits 3 in lower than the first version's pads did, and the carburetors and air cleaner with it. The aluminum, cross-ram and blower intakes keep their own heights.

`--intake arched` builds an earlier design with tall arched runners. It is not a copy of any real intake and is not in the game; it is kept for later (`docs/todo.md`).

| What | State |
| --- | --- |
| Stock dual-quad | In the game, `review/street-hemi-intake.png` |
| Aluminum four-barrel, race cross-ram | Still the first, plainer versions; to be redone once photos are found |

## Valve gear and covers

`tools/valve_gear.py hemi-426` draws the rocker gear the covers hide and the finned covers; `tools/make_hemi.py` cuts the pocket in the heads that the gear stands in and draws the stock covers. Everything is measured from the head's plan and section in `allpar-hemi-layout-1963.jpg`, scaled by the 4.80 in bore spacing (about 19 pixels to the inch), with the bolts, dents and plug seals checked against `allpar-street-hemi-1966.jpg`.

| Feature | Value (from the cover rail's outer edge: c across toward the valley, u up off the rail) |
| --- | --- |
| Which way round | the plan is the right head from above, front to the left, exhausts at the top: the valves in the section lean 33 and 23 degrees off the bores, near the 426's 35 degree intakes and 23 degree exhausts, and the intakes are on the side the pushrods and the studs from the tappet chest come up |
| Heads | one casting for both sides, turned end for end on the left, so the plugs sit 0.92 in behind the bores on the right and ahead of them on the left |
| Shafts | two, 3.46 in apart, at c 2.7 (exhaust) and 6.15 (intake), five stands on each |
| Rockers | the exhausts' adjusters 1.6 in ahead of their valves along the bank, the intakes' 1.9 in behind (on the right) |
| Cover | short walls, a slope up from each to a flat strip 2.6 in wide over the plugs, the valley side's corners cut off, the front one more than the back; ten bolts |

Two things differ from the drawing. This engine's cover rail, from the sculpt, is about two inches higher off the deck than Chrysler's and falls more steeply toward the valley, so the gear and the covers are fitted to the rail and let down 0.8 in into the head, which keeps the covers as tall as they were. The head is also about an inch shorter at each end than the plan's, so the end stands are narrower and a little nearer the middle.

The finned covers are not copied from a real set: they are the stock covers' shape as a casting, with fins on both slopes and the ends and corners rounded over instead of the pressing's sloped front.

| What | State |
| --- | --- |
| Rocker gear, stock covers after the layout in crinkle black or chrome, finned covers in black or polished | In the game, `review/valve-gear-and-covers.png` |
