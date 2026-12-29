# Chevy small-block V8

| Path | What it is |
| --- | --- |
| `L79 assembly v411.step` | The L79 STEP assembly (406 MB) the game's small block is modeled from (`tools/l79_to_glb.py`, `tools/make_sbc.py`); copied from `~/Downloads` |
| `Smallblockchevy.max` | The 3ds Max small block given as the reference for the new model on 2026-11-09 (`~/Downloads/Max`); its headers, air cleaner, fan and alternator were matched |
| `sbc.3DS` | The small-block model from `~/Code/SR3Archive/vault/sbc.3DS` (`tools/sbc_to_glb.py`; shelved 2026-10-31) |
| `drawings/` | Dimension drawings of the small block, pasted 2026-11-09 while modeling the manifolds (`tools/make_sbc.py`); file names `137970-…` and `138039-…` are as downloaded ("sbc drawings cad files") |
| `valve-covers/` | Dimension sheet for perimeter-mount valve covers, and GM Restoration Parts photos of the Chevrolet script covers |
| `intake-dual-plane/` | Product photo of an aluminum dual-plane four-barrel intake with its gaskets |
| `headers/` | Product photos of the two sets of headers the game's are modeled after, with their gaskets |

No links were given for these but the headers.

## Headers

`tools/make_sbc.py headers` draws them with `tools/headers.py`, which the Ford FE's use too.

| Set | From | Source |
| --- | --- | --- |
| Shorty | `headers/shorty-d304.jpg`, Doug's Headers D304 | https://pertronixbrands.com/products/dougs-headers-d304-1-5-8-4-tube-shorty-header |
| Long tube | `headers/long-tube-d308.jpg`, Doug's Headers D308 | https://pertronixbrands.com/products/dougs-headers-d308-1-5-8-4-tube-full-length-header-chevrolet-67-81-camaro-64-77-chevelle-malibu-64-77-el-camino-70-77-monte-carlo-65-89-passenger-car-wagon-265-400-chevrolet-engine-metallic-ceramic-coating |

- Taken from the sets: 1 5/8 inch primaries, a 3 inch collector, a 3/8 inch flange, oval ports, and the gaskets' outline for the flange with its six bolts.
- The tubes' routes are fitted to this engine, clear of the plugs, the starter and the oil filter, and are not the sets' own bends. The long tubes sweep back where the D308's run out and then turn down.
- `review/headers-old-and-new.png` shows the photos, the first models and these.

## Valve gear and covers

`tools/valve_gear.py sbc` draws the rocker gear the covers hide and two styles of finned cover for each head; `tools/make_sbc.py` cuts the pocket in the heads that the gear stands in.

| Part | From |
| --- | --- |
| Valves, springs, retainers, studs, stamped rockers, pushrods | Measured from the L79 assembly, which has the whole valve train |
| Pocket in the heads | The L79's, but 8.85 inches to each side of the middle instead of 9.42: the heads' bevelled ends take no cut |
| Finned covers | `valve-covers/valve-cover-dimensions.png`, with seven plain fins, or the Chevrolet script between short ones as on the sheet; the flange and bolts sit about 0.1 inch further in, clear of the cast manifolds |

| Step | State |
| --- | --- |
| Rocker gear, plain finned covers in black or polished | In the game, `review/valve-gear-and-covers.png` |
| Chevrolet script covers in black or polished | In the game, `review/script-covers.png` |

SolidCraft 0.49.1 and 0.66.0 both refuse the sweeps of the cast manifolds' arms (a cusp at the inside of the bends), so `make_sbc.py` turns that check off (`--validation off`). A full build takes over 20 minutes, and 0.66.0 meshes those arms so finely that thinning the result in Blender is slow too. So the model in the game is the one from November with the new heads put in; nothing else in it changed. `resources/engines/engine-sbc-350.sc` is a whole new build with the same heads, its parts where the game's are.
