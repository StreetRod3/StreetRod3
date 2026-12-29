# Chrysler B and RB big blocks (383 and 440)

References for `tools/make_wedge.py`. The links are in `source.md`; the numbers in brackets below are lines of it.

| File | What it is |
| --- | --- |
| `1760971025323.png` | A dimensioned drawing of the block's front face (1) |
| `24470110-B-RB-ENGINE.pdf` | Chrysler Direct Connection Race Bulletin #2 (P4007910, 1980), the B and RB wedge engines' racing manual. Also used for the 426 Hemi (`../426/notes.md`), whose block shares the raised block's dimensions |
| `mm255-tech-440-000-lead.jpg`, `mm255-tech-440-023.jpg` | A stock-looking 440 HP being rebuilt, from the right front and from the front (Hemmings, 3): the main reference for the stock engine |
| `mm255-tech-440-001.jpg` | The same engine's bare block (3) |
| `calp5160208aa_3.jpg` | The back and side of an aftermarket 10.725 in block (5): the bellhousing face, the core plugs, the lugs |
| `644304200_1762388708447759_3730077753553165957_n.jpg` | A 440 with aluminum heads, finned covers and a single-plane four-barrel intake (4) |
| `headers/` | Product photos of the sets of headers the game's are modeled after, one of them on an engine |
| `images` | A 440 with inline dual quads, finned black covers and headers, from the right front. A JPEG with no extension, so it has its own line in `.gitattributes` |
| `greg-gjerdingen-from-willmar-usa-1280px-64_dodge_440_313civ-8_-7339904392.jpg` | An engine bay with the round black air cleaner, for the colors (the car is a 1964 Dodge 440, which is a model name) |
| `3018744108.jpg` | The 1970-71 B- and E-body high-performance exhaust manifolds for the 383 and 440, both castings from outside (6): 2899879 on top, the right bank's, with the heat valve; 2951865 below, the left bank's |
| `s-l1600-1.png` to `s-l1600-17.png` | Chrysler's cast-iron Six Pack intake for the 440, casting 2946276, from all round (7). 1 and 14 are from above, 2 and 10 the left side, 4 the right, 3 the front end, 5 and 6 (one photo twice) the back, 11, 13 and 15 the underside, 12, 16 and 17 the flange faces |
| `Callies_Mopar-Gen-II-Hemi-Info-Flier_20210217.pdf` | Callies' crankshaft flier for the Hemi; not used |
| `727-904 Dimensions.jpg`, `Mopar Auto Trans.jpg` | TorqueFlite transmission drawings; not used yet |
| `Body&Interior1.pdf` | Body and interior drawings; not used for the engine |
| `valve-covers/direct-connection-chrome.png` | A chrome stamped cover with the Direct Connection emblem pressed in its top, Proform 440-301 (8). Three bolts along the near edge, so the one in the photo is the small-block's |
| `valve-covers/edelbrock-classic-black-1.png`, `-2.png` | Edelbrock's Classic covers in black, 41923 (9): long fins with bright tops, the Edelbrock script in a gap between the middle ones. Four bolts along the near edge and two notches on the far side, the B and RB pattern |

`renders/` holds the review sheets: the stock 440 from four sides, the 383 and the speed parts, the exhaust manifolds beside their photo, the Six Pack intake beside its photos, the valve gear and covers, and the headers beside their photos and the first models.

They are used for shapes and dimensions only; nothing of them goes into the game.

## Numbers from Chrysler

| Dimension | 383 (B) | 440 (RB) |
| --- | --- | --- |
| Deck height, crank to deck | 9.98 in | 10.725 in |
| Bore | 4.25 in | 4.32 in |
| Stroke | 3.38 in | 3.75 in |
| Rod | 6.358 in | 6.768 in |

Both have 4.80 in between bores, the left bank ahead, and the same heads. The intakes differ, as the taller deck spreads the heads apart, so each deck has its own intakes, headers, covers and blower.

## What was read from the pictures

| Feature | Value (script frame: inches, +X back, +Y right, +Z up, the crank on the X axis) |
| --- | --- |
| Block section | the pan rail 3.0 under the crank, the skirt 5.1 out, the outer walls at 45 degrees |
| Distributor | at the right front, leaning 45 degrees to the right |
| Starter | on the left, from the back of the bare block |
| Ports along each bank | exhaust at ±1.2 and ±8.4; intake at ±4.08 and ±5.52, from the Six Pack's flange face at 84.6 pixels to the inch |
| Intake bolts | at ±2.31 and ±7.1, from the same photo |
| Exhaust manifold bolts | at ±2.75, ±6.7 and ±10.0, which fit the left casting's photo at 69 pixels to the inch |
| Right manifold | its outline, traced at 75 pixels to the inch; the outlet 4.65 behind the bank's middle, between the back two ports, pointing down and in under the engine |
| Left manifold | its outline, traced at 69 pixels to the inch; the outlet 10.9 behind the bank's middle, past the last port |

The bolt holes are round in the photo, so it looks straight at the port faces, and the outlines can be used as they are. How deep the castings are and how far they stand out from the heads does not show in it: that is set so they clear the valve covers, the plugs, the block and the starter. The left outlet is a little higher and turned out more than in the photo, to clear the bellhousing flange on the 383.

## The Six Pack intake

| Feature | Value |
| --- | --- |
| Carburetor pads | their middles at -5.88, -0.3 and 4.62 along the engine; their bolts 5.16 by 3.62 in apart |
| Arms | the high ones to cylinders 2, 3, 5 and 8, the low ones to 1, 4, 6 and 7 |
| Flanges | one long flange a side, ±8.92 at its tips |
| Height of the pads | 3.95 in over the ports |

The pads' places and height come from solving photos 1, 2, 4 and 5 together for where each was taken from, on the pads' twelve bolt holes and the flanges' bolt holes. Leaving any one photo out moves the height by no more than 0.2 in, and the flanges' distance from the middle and the offset between the banks come out within 0.2 in of the engine's own numbers. The outlines are from photo 1 at 79.5 pixels to the inch; the shapes of the arms, the end walls and the choke well are by eye.

The photos are of the 440's intake. The 383's is the same casting drawn on the lower deck's narrower valley.

## Headers

`tools/make_wedge.py headers` draws them for each deck with `tools/headers.py`, which the other V8s' use too.

| Set | From | Source |
| --- | --- | --- |
| Shorty | `headers/shorty-tti.jpg` and `headers/shorty-tti-on-engine.jpg`, TTi's 1 3/4 inch shorties for the 383, 400 and 440 | https://www.manciniracing.com/13shherawbmi.html |
| Long tube | `headers/long-tube-d452.jpg`, Doug's Headers D452 for the 440 | https://pertronixbrands.com/products/dougs-headers-d452-2-4-tube-full-length-header-mopar-b-body-big-block-mopar-62-72-metallic-ceramic-coating |
| Long tube | `headers/long-tube-d451.jpg`, Doug's Headers D451 for the 383, to compare | https://pertronixbrands.com |

- The front tube climbs over the middle pair before it drops, on both long tubes and on the left shorty. On the right shorty it runs back under them and the rear tube loops forward to the collector, as TTi's do.
- The routes are fitted to this engine and are not the sets' own bends. They clear every valve cover, and leave room for the plugs' boots, which come out under the ports between the tubes.
- The long tubes are 1 3/4 inch where Doug's D452 are 2: there is only room for that over the head bolts under the ports.
- The flange has the gaskets' outline but is no taller than fits between those bolts and the head's lip.
- The third plug on a bank has a tube in front of it with both long tubes and the left shorty, so its wire goes round behind the tube (`WEDGE_WIRE_AROUND` in `scripts/engine_assembly.gd`).

## Valve gear and covers

`tools/valve_gear.py wedge-440` and `wedge-383` draw the rocker gear the covers hide and the finned, thick-finned and Direct Connection covers; `tools/make_wedge.py` cuts the pocket in the heads that the gear stands in and draws the stock covers. The heads and covers are the same on both decks.

| Feature | Value (from the cover rail's outer edge: c across toward the valley, u up off the rail) | From |
| --- | --- | --- |
| Rockers | stamped shells over the shaft, 1.67 in wide, 0.89 in from the shaft to the pushrod and 1.33 to the valve | figure 4A of the racing manual, scaled to 300 of its pixels to the inch so a pair fits between the stands |
| Shaft | one a head, 0.872 in, at c 4.21, on five stands cast in the head | the manual says the stands have been cast in since 1963; the diameter is from parts listings |
| Valves | in one row, 0.97 in either side of each bore, exhaust, intake, intake, exhaust, leaning 15 degrees off the bores toward the valley | the order from the ports; the lean and the places by proportion |
| Head bolts inside the cover | five, beside the stands | the holes already in the deck |
| Stock cover | the outline this engine already had, its six bolts now separate | the Hemmings photos |
| Cover bolts | four along the outer side at ±4.4 and ±9.7, two along the valley at ±4.8 | the front-on photo of the Edelbrock covers |
| Finned covers | a flat top with nine fins the length of it, on the stock cover's bolts | `644304200_...n.jpg` |

| Thick-finned covers, after the Edelbrock ones without their name | five fins 0.6 in apart along the top, a little thicker than the real ones, standing out past the ends and turned down over them, a lip like another fin along the top of each side, a pocket over each bolt; the fins run straight through but for the filler | the two photos: the front-on one at 51 pixels to the inch, looking down 22 degrees off square from the ellipse of the filler's ring |
| Direct Connection covers | the stock shape in chrome with a wider flat top, two ribs along it and the name between them, 13.7 in long: larger than on the real ones, in its own proportions | the photo, with the letters measured off the cover of the racing manual, where the name is printed large |

`tools/mopar_lettering.py` has the Direct Connection name. It reads from beside the car, so the pair of either kind for an engine are the same cover turned round, with the filler at the back on one side and the front on the other.

The height of the shaft, the depth of the pocket, the springs and the way the oil drains back are by proportion: none of the pictures here show a wedge with its covers off.

| What | State |
| --- | --- |
| Rocker gear, stock covers in orange or chrome, finned covers in black or polished | In the game, a part of their own (`covers-wedge-*`). `renders/valve-gear-and-covers.png` |
| Thick-finned covers in black, Direct Connection covers in chrome | In the game with the others, on the same sheet |
| Direct Connection covers for the small block | Wanted, waiting for the engine. The one in the photo has the small block's bolts |
