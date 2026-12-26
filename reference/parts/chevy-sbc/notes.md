# Chevy small-block V8

| Path | What it is |
| --- | --- |
| `L79 assembly v411.step` | The L79 STEP assembly (406 MB) the game's small block is modeled from (`tools/l79_to_glb.py`, `tools/make_sbc.py`); copied from `~/Downloads` |
| `Smallblockchevy.max` | The 3ds Max small block given as the reference for the new model on 2026-11-09 (`~/Downloads/Max`); its headers, air cleaner, fan and alternator were matched |
| `sbc.3DS` | The small-block model from `~/Code/SR3Archive/vault/sbc.3DS` (`tools/sbc_to_glb.py`; shelved 2026-10-31) |
| `drawings/` | Dimension drawings of the small block, pasted 2026-11-09 while modeling the manifolds (`tools/make_sbc.py`); file names `137970-…` and `138039-…` are as downloaded ("sbc drawings cad files") |
| `valve-covers/` | Dimension sheet for perimeter-mount valve covers, and GM Restoration Parts photos of the Chevrolet script covers |
| `intake-dual-plane/` | Product photo of an aluminum dual-plane four-barrel intake with its gaskets |

No links were given for these.

## Valve gear and covers

`tools/valve_gear.py sbc` draws the rocker gear the covers hide and a finned cover for each head; `tools/make_sbc.py` cuts the pocket in the heads that the gear stands in.

| Part | From |
| --- | --- |
| Valves, springs, retainers, studs, stamped rockers, pushrods | Measured from the L79 assembly, which has the whole valve train |
| Pocket in the heads | The L79's, but 8.85 inches to each side of the middle instead of 9.42: the heads' bevelled ends take no cut |
| Finned covers | `valve-covers/valve-cover-dimensions.png`, with seven plain fins and no script; the flange and bolts sit about 0.1 inch further in, clear of the cast manifolds |

| Step | State |
| --- | --- |
| Rocker gear, finned covers in black or polished | Drawn, `review/valve-gear-and-covers.png`; not in the game yet |

`make_sbc.py` no longer builds the whole engine with the SolidCraft installed on 2026-12-26: it refuses the sweep of `exhaust_manifold_arm_1_0` (a cusp in the path). The heads alone build.
