# Moon disc wheel (`tools/make_wheels.py moon`)

| File | What it is |
| --- | --- |
| `photos/mooneyes-snap-on-15.jpg` | Mooneyes' spun aluminum snap-on disc for a 15 inch wheel (MNMD1153A), face on and lying down. From https://www.ozmotorsport.com/spun-aluminium-moon-disc-suit-15-wheel-snap-on-typ |
| `review/moon-disc.png` | The lighter wheel beside that photo |
| `review/moon-disc-in-game.png` | The wheel in the game: the 1932 Ford in the garage, the 1956 Corvette in daylight |

- The game's 15x7 black steel wheel under a plain brushed aluminum disc, a shallow dome with a rolled bead at its edge.
- It is the snap-on kind, with no screws showing. Those leave the rim's own lip in sight; the disc ends just inside it, 15.4 inches across.
- No maker's figures turned up for the dome. Its height (1.1 inches) and the bead's width (0.35 inch) are scaled off the photo.
- The brush marks are a picture drawn by `brush_marks()`. Real brushed discs also shine in a bow tie, across the marks. A GLB can't ask Godot for that, so `scripts/brushed_import.gd` sets it when Godot imports the wheel, from the tangents the mesh carries along the marks. In Blender it has to be set by hand, as it was for the first review picture.
