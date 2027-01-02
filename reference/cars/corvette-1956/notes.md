# 1956 Corvette

The game's model is `assets/cars/sr1-c56.glb`, a lighter version (below) of `full/corvette-1956.glb`, which was converted from Street Rod 1's Corvette. It came out about a third too big; `tools/rescale_car_glb.py` scaled it to the real car (width ×0.801, height ×0.870, length ×0.755, the length set by the wheelbase so the arches stay over the wheels).

## Dimensions

| Measure | Real car | In the game |
| --- | --- | --- |
| Wheelbase | 102 in (2.591 m) | 2.59 m |
| Overall length | 168 in (4.267 m) | 4.20 m |
| Width | 70.5 in (1.791 m) | 1.79 m |
| Height | about 51–52 in, top up or hardtop (1.30–1.32 m) | 1.31 m |
| Track | 56.7–57 in front, 58.8–59 in rear | |

- Corvette Action Center, 1956 specifications: https://corvetteactioncenter.com/specs/c1/1956/56specs.html
- Over-Drive Magazine, 1956 Corvette fact sheet: https://over-drive-magazine.com/2022/09/02/1956-corvette-fact-sheet
- Corvettestory, 1956 specs: https://corvettestory.com/specs/1956-Corvette-specs-options.php

## Lighter version

`tools/c56_light.py` makes the game's model from the full one:

    python3 tools/c56_light.py reference/cars/corvette-1956/full/corvette-1956.glb assets/cars/sr1-c56.glb

It has 47,137 triangles in place of 1,130,810, and 2048 textures in place of a 4096 one: 6.8 MB in place of 60 MB. `review/game-version.png` shows the two side by side.

The full model's turn signals are discs cut out of the front fenders and patches cut out of the back ones. The lighter version closes those holes and puts the signals on the lamps themselves: the orange lens under each headlamp and the red of each tail lamp. They are clear until they flash, so the car file has `"turn_signals": {"lit_only": true}`.
