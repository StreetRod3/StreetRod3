#!/usr/bin/env python3
"""The 1953 Starliner's engine bay for the hood screen, with the hood up.

    python3 tools/starliner_bay_game.py BAY.glb [FULL.glb]

The light car (starliner_light.py) leaves out whatever nobody sees with the hood shut. This is the
rest of it: all that starliner_bay.py draws, the hood opened on its hinges, and the running gear that
shows round the engine. The game puts it in the car's own model in place of the `hood` and
`engine_bay` there. The hood, with the ironwork that comes off with it, is a node of its own, and so
are the coil, for the engines that have none of their own, and the front springs and shock absorbers,
which are changed on the screen under the car (starliner_under_game.py).
LEFT_OUT is not in it: nobody works on those on the hood screen.
FULL.glb is the same as drawn, with them. Needs Blender and takes about a minute and a half.
"""
import os
import sys

import numpy as np

INCH = 0.0254
# How far a piece may come from the full one, in meters.
ALLOWED = {'hood': 0.5e-3, 'bay': 1e-3, 'hinges': 2e-3, 'under': 3e-3}
# What starliner_bay.py draws that the game does without.
LEFT_OUT = ('battery', 'past_battery', 'starter_switch', 'switch_wire', 'wiper')
NODES = ('hood_open', 'engine_bay_open', 'coil', *(f'{part}_{side}' for part in ('springs_front', 'shocks_front') for side in ('left', 'right')))


def bare(m, full):
    tris, nrm = m if isinstance(m, tuple) else (np.asarray(m, float), None)
    area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) > 1e-7
    tris = np.asarray(tris, float)[area]
    return tris, full.corner_normals(tris) if nrm is None else np.asarray(nrm, float)[area]


def noted(module, names, where):
    """Has the module's functions put down in `where` which pieces they draw."""
    def noting(draw):
        def run(car, *args, **more):
            before = {k: len(v) for k, v in car.parts.items()}
            draw(car, *args, **more)
            where.update((k, i) for k, v in car.parts.items() for i in range(before.get(k, 0), len(v)))
        return run
    for name in names:
        setattr(module, name, noting(getattr(module, name)))


def main(out, whole=None):
    import starliner_bay as bay
    import starliner_light as light
    import starliner_paint
    import syrena_light
    shut = bay.hinges, bay.cowl_sheet           # opened() draws these its own way
    bay.hinges = bay.cowl_sheet = lambda car: None
    spare, hung = set(), set()
    noted(bay, LEFT_OUT, spare)
    noted(bay, ('links', 'tie'), hung)
    full, car, who = light.drawn()
    bay.hinges, bay.cowl_sheet = shut
    pieces = []
    for key, several in car.parts.items():
        node, _, mat = key.rpartition(':')
        for i, m in enumerate(several):
            kind = 'hood' if node == 'hood' else who.get((key, i))
            if kind not in ALLOWED or kind == 'under' and not light.ahead(m):
                continue
            tris, nrm = bare(m, full)
            if kind == 'hood':
                tris, nrm = bay.up(tris), bay.swung(nrm)
            home = 'hood_open' if kind == 'hood' else light.part_of(full, (key, i), tris) or 'engine_bay_open'
            pieces.append((home + ':' + mat, kind, tris, nrm, (key, i) in spare))
    spare.clear()
    car.parts, car.prints, car.pods = {}, [], []
    bay.opened(car)
    bay.coil(car)
    for key, several in car.parts.items():
        for i, m in enumerate(several):
            pieces.append((key if key.startswith(('coil:', 'hood_open:')) else 'engine_bay_open:' + key, 'hinges' if (key, i) in hung else 'bay', *bare(m, full), (key, i) in spare))
    if whole:
        car.parts = {}
        for key, _, tris, nrm, _ in pieces:
            car.parts.setdefault(key, []).append((tris, nrm))
        print(whole, full.write(whole, car), 'triangles')
    pieces = [p[:4] for p in pieces if not p[4]]
    car.parts = {}
    bay.along_apron(car)
    pieces += [('engine_bay_open:' + key, 'bay', *bare(m, full)) for key, several in car.parts.items() for m in several]
    done = syrena_light.lighten([(tris * INCH, nrm, ALLOWED[kind] / 1e-3) for _, kind, tris, nrm in pieces], 1e-3, [key == 'hood_open:paint' and len(tris) > 300 for key, _, tris, _ in pieces])
    car.parts = {}
    for (key, *_), (tris, nrm) in zip(pieces, done):
        car.parts.setdefault(key, []).append((tris / INCH, nrm))
    print(out, full.write(out, car), 'triangles')
    starliner_paint.main(out, apart=NODES, lamps={})


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main(*sys.argv[1:])
