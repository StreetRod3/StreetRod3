# Torq Thrust wheel (`tools/torq_wheel.py`)

| File | What it is |
| --- | --- |
| `american-racing-street-wheels-ad.jpg` | American Racing Equipment magazine ad, "Racing Quality Street Wheels", $49 each, 1965; pasted 2026-11-07, no link given |
| `f2bc2dba901a043cd5db8557e5f3deccadd3d5d24c205d68b2a679348d1be5c5.png` | A modern all-chrome Torq Thrust with a bolted cap, no link given |
| `photos/` | Shop photos of the D, sources in `photos/photos.md` |
| `review/torq-thrust-spoke-shape.png` | The spokes in plain grey from the photo's own camera, with the measured ends as red dots |
| `review/torq-thrust-in-game.png` | The wheel in the game on the Challenger, Cobra, Impala and 1956 Corvette |
| `review/torq-thrust-new.png` | The new wheel beside the chrome photo and the old wheels' backs |

Chosen: the 1965 shape, chrome all over, a plain round cap with no name on it, 15x7 on all four corners.

## Dimensions

Inches. Radii are from the square-on photo, scaled to a flange tip radius of 8.2. Depths are out from the hub's mounting face, from solving the angled photo's camera with the flanges 7.86 apart; most points land within about 2 pixels of 1000.

| What | Radius | Depth |
| --- | --- | --- |
| Lip, outer edge | 8.2 | 4.1 |
| Lip, inner edge | 7.35 | 3.84 |
| Machined ring | 6.85 to 6.14 | 2.74 at its inner edge |
| Cap's screws | 1.89 | 2.26 |
| Lug pads | out to 3.37 | 1.13 |
| Lug nuts | 2.36 (5 on 4.75 used) | |

| Spoke, at radius | 3.5 | 4.0 | 4.5 | 5.0 | 5.5 | 5.8 |
| --- | --- | --- | --- | --- | --- | --- |
| Half its width | 1.08 | 1.12 | 1.15 | 1.21 | 1.34 | 1.51 |

A spoke is an arch across, not flat: where it ends on the barrel, measured off the 2 and 4 o'clock spokes of the angled photo, both the same within about 0.2:

| Across from the middle | 0.4 | 0.8 | 1.1 | 1.4 | 1.7 | 1.9 |
| --- | --- | --- | --- | --- | --- | --- |
| Height | 2.4 to 2.5 | 2.25 to 2.45 | 2.05 to 2.2 | 1.8 to 1.95 | 1.3 to 1.5 | 0.8 to 1.1 |

That is the outer edge of the fillet; the spoke itself is about 0.3 inside it. Its ridge runs nearly level, about 2.1 out from the mounting face, from the cap to the barrel. Toward the hub the arch narrows to a peak (judged by eye from the square-on photo's shading).

The rim's outside is `tools/make_wheels.py`'s, which the 225/60R15 tire is drawn for. The back is drawn from the photos of the old 15x8.5 wheels: hollow spokes, a flat machined hub face and a flat cast band, without the maker's lettering. The depths there are judged by eye.

The full mesh and the design have the hollow spokes. The game's has flat backs, which are hardly seen and take fewer triangles.

The first version (`tools/make_wheels.py torq`) was a turned disc with five windows cut through it, so its spokes were flat with square edges and its lugs were level with them.
