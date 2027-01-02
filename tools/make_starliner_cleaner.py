#!/usr/bin/env python3
"""The 1953 Commander's low oil bath air cleaner, for the 232 in the Starliner:

    python3 tools/make_starliner_cleaner.py

Writes resources/engines/air-cleaner-starliner.sc and assets/parts/air-cleaner-starliner.glb. The
232's own (tools/make_stude.py) is the tall one of 1951, which stands out through this car's hood.

Measured off three engine bay photos whose cameras are solved (reference/cars/53-Studebaker/notes.md):
a round drum beside the right valve cover, level with the carburetor, and a flat duct to the
carburetor. The photographed carburetor has its air horn turned to the firewall; the game's
Stromberg has it upright, so here the duct ends in a round hat over the horn.

Inches from the crank at the block's middle, as in make_stude.py: x back, y to the right, z up.
"""
import json
import math
import os
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_meshes  # noqa: E402
from make_wheels import ROOT, SolidCraft, cmd, write_glb  # noqa: E402
from starliner_wheel_light import join, turned  # noqa: E402

UNIT = 4.5 / 0.5193             # inches to one of the game's engine units
MIDDLE, UP = np.array([2.74, 15.21, 16.40]), np.array([-0.125, 0.072, 0.989])      # the lid's
HORN = np.array([-0.40, 0.0, 16.09])        # the top of the carburetor's
# Radius, and height from the lid's shoulder: lid, side, rolled lip, and the oil cup below.
DRUM = [(0.0, 0.18), (2.0, 0.165), (4.0, 0.125), (5.0, 0.09), (5.38, 0.07), (5.50, 0.045), (5.60, -0.01), (5.67, -0.09), (5.71, -0.20), (5.72, -0.34), (5.78, -3.20),
        (5.80, -3.24), (5.90, -3.26), (5.95, -3.32), (5.95, -3.42), (5.90, -3.48), (5.75, -3.50), (4.80, -3.50), (4.74, -5.50), (4.60, -5.95), (4.25, -6.30), (3.70, -6.45), (0.0, -6.45)]
WIDE, TALL, TALL_IN = 1.76, 2.70, 2.25      # the duct across, and high at the drum and at the hat
AT_DRUM, AT_HAT = -1.25, 1.22               # its middle from the lid's shoulder, and over the horn's top
HAT = [(0.0, 2.52), (1.0, 2.50), (1.45, 2.44), (1.72, 2.30), (1.88, 2.08), (1.93, 1.80), (1.93, 0.18), (1.86, 0.06), (1.86, -0.32), (1.62, -0.32), (1.62, 0.05)]
BAND = [(1.86, 0.0), (1.94, 0.0), (1.94, -0.26), (1.86, -0.26)]
GLOSS_BLACK = {"name": "gloss_black", "pbrMetallicRoughness": {"baseColorFactor": [0.012, 0.012, 0.013, 1], "metallicFactor": 0.0, "roughnessFactor": 0.12}}
ZINC = {"name": "zinc", "pbrMetallicRoughness": {"baseColorFactor": [0.62, 0.62, 0.6, 1], "metallicFactor": 1.0, "roughnessFactor": 0.4}}


def unit(v):
    return v / np.linalg.norm(v)


def stood(outline, foot, up, n=128):
    """The outline turned about the line up from foot."""
    t, m = turned(outline, n)
    x = unit(np.cross([0, 1, 0], up))
    f = np.stack([x, np.cross(up, x), up])
    return join((t @ f + foot, m @ f))


def duct():
    """A flat tube with rounded corners from inside the drum to inside the hat."""
    up = unit(UP)
    start = MIDDLE + up * AT_DRUM
    end = HORN + [0, 0, AT_HAT]
    way = unit((end - start) * [1, 1, 0])
    start = start + way * 5.2
    end = end - way * 1.0
    a = np.linspace(0, 2 * math.pi, 65)[:-1]
    shape = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.45, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.45], 1)
    side = unit(np.cross(way, [0, 0, 1]))
    rings = []
    for s in np.linspace(0, 1, 25):
        # Level off the drum, and level again into the hat.
        c = start + (end - start) * [s, s, s * s * (3 - 2 * s)]
        high = TALL + (TALL_IN - TALL) * s
        rings.append(c + shape[:, :1] * WIDE / 2 * side + shape[:, 1:] * high / 2 * np.array([0, 0, 1.0]))
    g = np.array(rings)
    round_ = np.roll(g, -1, 1) - np.roll(g, 1, 1)
    along = np.gradient(g, axis=0)
    m = np.cross(along, round_)
    m /= np.linalg.norm(m, axis=2, keepdims=True)
    mid = g.mean(1, keepdims=True)
    if ((g - mid) * m).sum() < 0:
        m = -m

    def quads(v):
        p, q, r, s = v[:-1], np.roll(v, -1, 1)[:-1], np.roll(v, -1, 1)[1:], v[1:]
        return np.concatenate([np.stack([p, q, r], 2).reshape(-1, 3, 3), np.stack([p, r, s], 2).reshape(-1, 3, 3)])
    return join((quads(g), quads(m)))


def build():
    return {"air_cleaner_can": stood(DRUM, MIDDLE, unit(UP)), "air_cleaner_duct": duct(),
            "air_cleaner_hat": stood(HAT, HORN, np.array([0, 0, 1.0]), 96), "air_cleaner_band": stood(BAND, HORN, np.array([0, 0, 1.0]), 96)}


def main():
    meshes = build()
    sc = os.path.join(ROOT, "resources", "engines", "air-cleaner-starliner.sc")
    glb = os.path.join(ROOT, "assets", "parts", "air-cleaner-starliner.glb")
    tool = shutil.which("solidcraft-cli") or sys.exit("no solidcraft-cli")
    scraft = SolidCraft(tool)
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "cleaner.json")
        json.dump({"commands": [cmd("document.units", units="in")]}, open(script, "w"))
        scraft.run(script, "--save", sc)
        engine_meshes.insert_meshes(scraft.run, sc, meshes, tmp)
    write_glb(glb, [(n, p / UNIT, m, i, ZINC if n.endswith("band") else GLOSS_BLACK) for n, (p, m, i) in meshes.items()])
    print(os.path.relpath(sc, ROOT), os.path.relpath(glb, ROOT), {n: len(i) // 3 for n, (_, _, i) in meshes.items()})


if __name__ == "__main__":
    main()
