# Chevrolet 454 big-block (Mark IV)

| Path | What it is |
| --- | --- |
| `454.blend` | "Blown 454 cid V8" by Jorma Rysky, the reference for `tools/make_bbc.py`: a race 454 with a 6-71 blower, two Predator carburetors under a scoop, upright headers and a TH400, made by its author for their game "Unnamed and Untamed". 31 objects, 45,798 faces; block, heads, valve covers and pan are one 6,280-triangle mesh (`SM_454_Block`); metric, about 1:1.1 |
| `source/Blown454.fbx` | The model as downloaded |
| `textures/` | Its PBR textures (`Chevy_454_*`, `Belt_*`) |
| `th400.blend` | The model's TH400 transmission on its own |
| `source.md` | The download link |
| `headers/` | Product photos of the two sets of headers the game's are modeled after, with their gaskets |

Source: <https://sketchfab.com/3d-models/blown-454-cid-v8-b7a63eeaa12d4c1d93324a4c09fc79c7>, published 2024-08-11 under CC Attribution (CC BY 4.0). Its description: "Go wild. Originally made this for Unnamed and Untamed. It has some errors and it is not most game friendly topology or polycount. Textures look like crap, I have to redo this engine later. Based of RAT engine, big block. 671 blower, Predator carbs, TH-400 tranny." It is used for shapes only; nothing of its mesh goes into the game.

## Scale and frame

The model's units are meters with +X toward the back, +Y to the right and +Z up; the crank's axis is at (y −0.0075, z 0.7655), the middle of its block about x −0.88. Its section across the bank puts the deck 8.95 in from the crank, so it is scaled by 1.095 to Chevrolet's 9.80 in. In the script's frame (inches, the crank on the X axis), the model's (x, y, z) is ((x + 0.88) / 0.0254 × 1.095, (y + 0.0075) / 0.0254 × 1.095, (z − 0.7655) / 0.0254 × 1.095).

## Numbers from Chevrolet

| Dimension | Value |
| --- | --- |
| Deck height, crank to deck | 9.800 in |
| Bore spacing | 4.84 in |
| Bank angle | 90 degrees, the left bank ahead (cylinder 1 is the left front) |
| 454 | bore 4.25 in, stroke 4.00 in, rod 6.135 in |
| 427 | bore 4.25 in, stroke 3.76 in |
| 396 | bore 4.094 in, stroke 3.76 in |
| Distributor | at the back of the intake, right of the middle |
| Oil filter | at the left rear of the block |
| Starter | on the right |
| Thermostat | on the intake's front |

The 396, 402, 427 and 454 share the 9.80 in deck, so one model serves them all.

## What was taken from the model

| Feature | Value (script frame) |
| --- | --- |
| Heads | the outline across the bank: the deck 9.2 in across, out over the valley to the intake face square to it; the exhaust face leaning in up to the rail's outer edge; the rail falling 2.2 in toward the valley over 6 in |
| Valve covers | about 2.9 in tall over the rail, both sides rounded into a level top; the flange inside the head's outline; four bolts each side, in the same places along the cover (about ±2.6 and ±8.0 in from its middle, 22 in long on the model), each in a small dimple in the body's side |
| Front | the water pump's hub at z 7.0 to 7.4, the alternator high on the right at (9.2, 8.6) |
| Distributor | at x 10.5 behind the intake, y +1.2 |
| Oil pan | the rail at the crank's height, the pan about 4.6 in each side of the middle, 4.9 in deep at the front and 9.2 in deep in the sump at the back, the step down just behind the middle |

Not from the model, which is a blower engine: the cast-iron intake with one square-flange four-barrel, the 14 inch air cleaner, the coil on the intake, the thermostat housing on the intake's front, the cast-iron exhaust manifolds, the fuel pump at the right front and the starter on the right, as Chevrolet laid them out about 1970.

## Headers

`tools/make_bbc.py headers` draws them with `tools/headers.py`, which the small-blocks' and the Ford FE's use too.

| Set | From | Source |
| --- | --- | --- |
| Shorty | `headers/shorty-d306.jpg`, Doug's Headers D306, for the 396 to 502 | https://pertronixbrands.com/products/dougs-headers-d306-1-3-4-4-tube-shorty-header-chevrolet-camaro-big-block-chevrolet-67-81-metallic-ceramic-coating |
| Long tube | `headers/long-tube-d313.jpg`, Doug's Headers D313, for the 396 to 454 | https://pertronixbrands.com/products/dougs-headers-d313-1-3-4-4-tube-full-length-header-chevrolet-camaro-big-block-chevrolet-67-74-metallic-ceramic-coating |

- Taken from the sets: 1 3/4 inch primaries, a 3 inch collector, a 3/8 inch flange, near-square ports, and the gaskets' scalloped outline with a bolt low on one side of each port and high on the other. The two heads are one casting, so the pattern is turned end for end from one side to the other.
- The tubes' routes are fitted to this engine and are not the sets' own bends: about half an inch off the heads, an inch or more from the starter and the oil filter.
- The plugs are above the ports, so the straight boots clear the tubes.
- `review/headers-old-and-new.png` shows the photos, the first models and these.

## Valve gear and covers

`tools/valve_gear.py bbc-454` draws the rocker gear the covers hide and two styles of finned cover for each head; `tools/make_bbc.py` cuts the pocket in the heads that the gear stands in. The reference model has no valve gear, so this is drawn from published figures where there are any and by proportion where there are none.

| Feature | Where it comes from |
| --- | --- |
| Valve order | Front to back, exhaust first on the left bank and intake first on the right, the same head turned round; from a Corvette forum post |
| Valve angles | 26 degrees for the intakes and 17 for the exhausts, each canted 4 degrees along the bank. The factory angles are not checked against a source; aftermarket heads that move the valves 2 degrees list 24 and 15 with the same cant (Dart, BluePrint) |
| Rockers | Stamped, 1.7 to 1, on studs, with a guide plate for each cylinder's two pushrods (Chevrolet Performance). Their length is the small-block's drawn out by eye |
| Springs' height, pocket depth (1.3 in) | By eye, to fit under the stock covers |
| Finned covers | The small-block's, from the dimension sheet in `../chevy-sbc/valve-covers/`, to this engine's rail, with eleven fins and eight bolts; a round flat for the oil filler (left) or the breather (right) |

Every cover clears the gear by at least 0.25 inch, and the finned ones clear the stock manifolds, both headers and the blower.

| Step | State |
| --- | --- |
| Rocker gear, plain finned and Chevrolet script covers in black or polished | In the game, `review/valve-gear-and-covers.png` |
