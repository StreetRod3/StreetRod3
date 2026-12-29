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

`tools/make_fe.py` builds the stock engine, one model for all four sizes. The renders beside the photos are in `renders/`: `stock-vs-photos.png`, `stock-four-sides.png` and `stock-parts-off.png`.

| Part | Where its numbers are from |
| --- | --- |
| Block, heads, intake flanges and bolts, valve cover bolts, timing cover, distributor, pan | Ford's drawings |
| Exhaust manifolds | Traced from `428-cj-left-late-c8oe-9431-b.jpg` and `428-cj-right-late-c9oe-9430-d.jpg`, set to scale by the head's bolt holes. How far they stand out from the head, and where the right one's outlet ends, are estimates: the photos are straight on |
| Stamped valve covers' section, water pump, alternator, fuel pump, oil filter adapter, starter, air cleaner | Judged by eye from Ford's photos |
| Bellhousing flange's outline | The bolts' spacing is from `rm1458rear427block.jpg`; the outline round them is an estimate |

The block has no cross-bolts, which only the 427 has.

| Path | What it is |
| --- | --- |
| `valve-covers/power-by-ford-*.png` | Photos of Scott Drake's C6OZ-6A582-C chrome covers, stamped steel for the 390 and 428, from https://www.summitracing.com/part/scott-drake/c6oz-6a582-c/2215788: the pair, one from below, the letters close up, and one from the side |

What the photos show:

- Five bolts a cover: one at each end and one in the middle along one long edge, two along the other. The small-block Ford's covers have six, so these do not fit it.
- "POWER BY Ford", raised in the crown's top, with a raised line under POWER BY that steps up over Ford.
- A twist-in filler hole at one end of the crown, a small bracket on the side under the letters, wire clips round the edge, and a baffle under the filler hole.

| Valve cover styles | State |
| --- | --- |
| Chrome Power by Ford | Photos here; waits for the engine |
| Plain finned Cobra Jet, after https://www.ansenvalvecovers.com/products/ford-428-cobra-jet-valve-covers-polished | Waits for the engine |
