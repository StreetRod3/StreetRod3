#!/usr/bin/env python3
"""The 1953 Starliner's underside for the screen under the car.

    python3 tools/starliner_under_game.py UNDER.glb [FULL.glb]

The light car (starliner_light.py) has a coarse underside, for a car seen from outside. This is the
same one drawn closer, which the game puts in its `underside`'s place. What can be changed there has
nodes of its own: the back springs and shock absorbers by side, the rear end and its cover, and the
two lengths of the propeller shaft. Everything ahead of the firewall is in starliner_bay_game.py's.
FULL.glb is the same as drawn. Takes about a minute.
"""
import os
import sys

import numpy as np

INCH = 0.0254
ALLOWED = 1.0e-3                # how far a piece may come from the full one, in meters
HOUSING = 6.2                   # inches either side of the middle: where the rear end stops and its tubes start
COVER = -61.25                  # inches along the car: the rear end's bolted cover is behind this
NODES = ('underside_open', 'rear_end', 'rear_cover', 'driveshaft_front', 'driveshaft_rear',
         *(f'{part}_{side}' for part in ('springs_rear', 'shocks_rear') for side in ('left', 'right')))


def main(out, whole=None):
    import starliner_light as light
    import starliner_paint
    import syrena_light
    from starliner_bay_game import bare
    full, car, who = light.drawn()
    pieces = []
    for key, several in car.parts.items():
        mat = key.rpartition(':')[2]
        for i, m in enumerate(several):
            if not light.beneath(key, who.get((key, i))) or light.ahead(m):
                continue
            tris, nrm = bare(m, full)
            home = light.part_of(full, (key, i), tris) or 'underside_open'
            groups = [(home, np.ones(len(tris), bool))]
            if home == 'rear_end':
                mid = tris.mean(1)
                tubes, cover = np.abs(tris[..., 0]).max(1) > HOUSING, mid[:, 2] < COVER
                wide = np.abs(tris[..., 0]).max() > HOUSING
                # The tubes' own middle, inside the housing, goes with it whole.
                groups = [('underside_open', tubes), ('rear_end', ~tubes)] if wide else [('rear_cover', cover), ('rear_end', ~cover)]
            for name, some in groups:
                if some.any():
                    pieces.append((name + ':' + mat, tris[some], nrm[some]))
    car.parts, car.prints, car.pods = {}, [], []
    if whole:
        for key, tris, nrm in pieces:
            car.parts.setdefault(key, []).append((tris, nrm))
        print(whole, full.write(whole, car), 'triangles')
        car.parts = {}
    done = syrena_light.lighten([(tris * INCH, nrm, 1.0) for _, tris, nrm in pieces], ALLOWED, [False] * len(pieces))
    for (key, *_), (tris, nrm) in zip(pieces, done):
        car.parts.setdefault(key, []).append((tris / INCH, nrm))
    print(out, full.write(out, car), 'triangles')
    starliner_paint.main(out, apart=NODES, lamps={})


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main(*sys.argv[1:])
