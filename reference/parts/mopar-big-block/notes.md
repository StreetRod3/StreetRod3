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
| `images` | A 440 with inline dual quads, finned black covers and headers, from the right front. A JPEG with no extension, so it has its own line in `.gitattributes` |
| `greg-gjerdingen-from-willmar-usa-1280px-64_dodge_440_313civ-8_-7339904392.jpg` | An engine bay with the round black air cleaner, for the colors (the car is a 1964 Dodge 440, which is a model name) |
| `3018744108.jpg` | The 1970-71 B- and E-body high-performance exhaust manifolds for the 383 and 440, both castings from outside (6): 2899879 on top, the right bank's, with the heat valve; 2951865 below, the left bank's |
| `s-l1600-1.png` to `s-l1600-17.png` | Chrysler's cast-iron Six Pack intake for the 440, casting 2946276, from all round (7). 1 and 14 are from above, 2 and 10 the left side, 4 the right, 3 the front end, 5 and 6 (one photo twice) the back, 11, 13 and 15 the underside, 12, 16 and 17 the flange faces |
| `Callies_Mopar-Gen-II-Hemi-Info-Flier_20210217.pdf` | Callies' crankshaft flier for the Hemi; not used |
| `727-904 Dimensions.jpg`, `Mopar Auto Trans.jpg` | TorqueFlite transmission drawings; not used yet |
| `Body&Interior1.pdf` | Body and interior drawings; not used for the engine |

`renders/` holds the review sheets: the stock 440 from four sides, the 383 and the speed parts, the exhaust manifolds beside their photo, and the Six Pack intake beside its photos.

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
