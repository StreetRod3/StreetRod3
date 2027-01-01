# Measuring the car from the photos

The scripts that worked out where each photo was taken from, and checked the model against them. They are kept as they were used, not tidied. Run them from this folder, `link_photos.py` first; the photos go by number in them.

| File | What it is |
| --- | --- |
| `pose.json` | Camera positions from the whole car (photos 6 to 9, 23, 34, 35 are the good ones; 21 and 22 are poor) |
| `frcam.json` | Camera positions from the grille, bumper bolts and bar (6, 7, 21, 22, 23, 34); use these for the nose. They are not good for the roof |
| `fr.py`, `fr2.py`, `frv.py`, `tri.py`, `ms.py` | Trace the grille frame's edges, solve its outline and the cameras together, draw the result over the photos, and measure the bar and lamp |
| `gb2.py` | The front bumper, guards and apron |
| `lampfit.py`, `let.py` | Where the headlights and each letter on the bar stand |
| `side.py`, `side2.py` | The roof's sides and pillars, from their edges in photos 34 and 35; `go` writes them into `tools/starliner_shape.py` |
| `nose11.py` | Fits the nose panel to the grille frame, the apron and the bumper's back; `go` writes it into `tools/starliner_shape.py` |
| `nose12.py` | The same fit with the hood's seam added, so the skin has the right depth beside the headlight |
| `seam.py`, `lamp.py` | Where the hood's seam and the parking lamp's ribs and window fall on the model, from their pixels in the photos |
| `lampend.py` | The profile of the lens's inner end, one oval fitted to four photos |
| `cabin5.py`, `cabin6.py` | Solve the cameras of the two interior photos (`hyman-front-seat-dash.png` and `hyman-front-seat.png`) together with the dash, door controls and steering wheel, from the windshield, the vent posts and the door's edges; `cabin5.py N 6` starts from one of six guesses and `cabin6.py N 6` polishes it. `cabin6_5.npy` is the result, `cabcam.json` the same cameras for `ren.py` |
| `cabin.py`, `cabin2.py`, `wheelfit.py`, `cabin.npy` | The first, poorer solve, kept because the others take the photo's points from it |
| `seatback.py`, `seatseam.py` | The shape of the driver's seat back, solved from its pleats, arch and outline in `hyman-front-seat.png`, and the stitched seams of both backs. They need `tools/starliner_interior.py` as it was at f0e3a2b or a14e89d; `seatshape.py` has taken over from them |
| `seatshape.py` | Both front seat backs' edge, stitching and groove as the module builds them, in pixels off the Hyman photo. Look at the seat from behind and in front as well: the photo alone can be matched by a back that is the wrong width or has a wave in it |
| `seatfit.py` | Solves the two backs as one construction against those traces, in about 20 seconds, and prints the numbers for the module |
| `blackcam.py`, `blackcam.json`, `black.sh` | Cameras for the photos of the black and the white car, solved from the model's own dash, doors and cover plate, and a side by side with a render from one (`black.sh NAME CROP RES OUT`, `-` for no crop). Good to about half an inch; not to be trusted for how far the seats lean. The two back seat photos do not solve |
| `dials.py`, `glyphs.py` | Straighten the gauge and radio photos and trace every figure on them into `tools/starliner_dials.json` |
| `lowdash.py` | The slope of the lower dash and where the speaker, ashtray and glove box sit on it |
| `cabmeas.py`, `meas.py`, `seats.py`, `who.py` | Turn pixels in those two photos into inches on the dash and seats, and name the parts of a built `car.glb` under a pixel |
| `frame15.py`, `frame_nodes.py` | The frame, solved from both rails as traced on plate 15-2 |
| `frameover.py` | The modeled frame's edges drawn over that plate, as `frameover.png` |
| `underview.py` | Renders from below: `blender -b --factory-startup -P underview.py -- car.glb u below bq rear front`. `WHEELS=1` puts the wheels on, `COLOR=1` tells the parts apart, `HIDE=undercoat,bumper` leaves some out |
| `clearance.py` | What is in the way of the tires in `car.glb`, straight, steered and 2 in up, and whether anything from below comes through the carpet |
| `wv.py` | The wheel and tire by themselves under a plain outdoor sky, for `review/wheel.png`: `blender -b --factory-startup -P wv.py -- OUT front angle steep shoulder hub back` |
| `ren.py`, `crop.sh`, `idr.py`, `ov.py` | Blender renders from a photo's camera (`STUDIO=1` for a white room, `CLAY=1` for plain grey leather, `POSE=1` for the whole-car cameras in 21, 22 and 34), side by sides, flat color renders to tell a reflection from paint, and outlines laid over a photo. The parking lamp's lens is drawn as real glass, `PLAIN=1` leaves it as the GLB has it. `pA` and `pB` with `CABIN=1` are the interior photos; `CUT=-99,24.6` takes the driver's door out of the way of `pB`, and `INT=40` with it keeps the sill plate |
| `bay/cams.py`, `ba.py`, `ba2.py`, `ba3.py`, `camdump.py` | The cameras of the three engine bay photos, solved in steps: by themselves, with the fender folds, then placed on the body. `cams.json` is the result, in body inches, with the engine's place. Run these from `bay/`; `body.py` must first write `body.npz` from a `car.glb` one folder up |
| `bay/tri3.py`, `fold.py`, `st.py` | The points picked in those photos, the fender folds traced in them, and a helper that turns pixels in two or three of them into inches |
| `bay/bayonly.py`, `bv.py`, `pairv.py` | Build the bay by itself in a few seconds and name anything that comes through the body, render a car from the photos' cameras with the game's 232 in it, and put the renders beside the photos |
| `bay/eng.py`, `fan.py`, `tall.py` | The 232 in inches, how far it stays from the shroud, and what of it stands above the closed hood |
| `bay/arch.py`, `poke.py` | What shows when looking up into a front wheel arch, and any cabin or door trim that comes through the body's skin |
| `trunk/cam.py`, `rings.py`, `split.py`, `solve4.py`, `s6.py` | The camera of the two trunk photos: the lid opening's edge, the spare's rings traced, and the solves in the order they were made. `s6.py` is the last, and its third answer is `cam.json`. Run these from `trunk/` |
| `trunk/ray.py`, `read3.py` | Points on that photo read in inches where they meet a known plane |
| `trunk/only.py`, `tv.py`, `clash.py` | Build the trunk by itself in a few seconds, render it from the photo's camera or with the lid up, and find where the spare, frame, tank and lid meet the floor or each other |
