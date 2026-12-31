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
| `ren.py`, `crop.sh`, `idr.py`, `ov.py` | Blender renders from a photo's camera (`STUDIO=1` for a white room, `POSE=1` for the whole-car cameras in 21, 22 and 34), side by sides, flat color renders to tell a reflection from paint, and outlines laid over a photo. The parking lamp's lens is drawn as real glass, `PLAIN=1` leaves it as the GLB has it |
