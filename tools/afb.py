#!/usr/bin/env python3
"""Build a Carter AFB four-barrel in SolidCraft and export it as a game GLB, a part of its own.

    python3 tools/afb.py

It is make_slant6.py's carburetor, the one the wedges and the Ford FE have on their stock intakes,
on its own so that any intake with a pad for it can take one. The model stands on its base's middle
at the origin, +X toward the back of the car, +Z up, in the engine models' units of 0.22 m.
Writes resources/engines/carb-afb.sc and assets/parts/carb-afb.glb.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_flathead import BLACK, CAST_ALUMINUM, crease_normals, read_tris  # noqa: E402
from make_sbc import SBC  # noqa: E402
from make_slant6 import FOUR_BARREL_BORES, four_barrel, four_barrel_throats  # noqa: E402
from make_wheels import SolidCraft, cmd, write_glb  # noqa: E402
import engine_meshes as em  # noqa: E402

HEIGHT = 2.65       # its base to its air horn's top
STUDS = [(x, y) for x, y, r in FOUR_BARREL_BORES if r < 0.4]
BORES = [b for b in FOUR_BARREL_BORES if b[2] > 0.4]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sc", help="design file (default resources/engines/STEM.sc)")
    ap.add_argument("--glb", help="mesh (default assets/parts/STEM.glb)")
    ap.add_argument("--solidcraft", default="solidcraft-cli", help="solidcraft-cli, or the SolidCraft AppImage")
    ap.add_argument("--blender", default="blender", help="Blender, which thins the mesh")
    args = ap.parse_args()
    import make_fe
    stem = "carb-afb"
    sc = os.path.abspath(args.sc or os.path.join(make_fe.ROOT, "resources", "engines", stem + ".sc"))
    glb = os.path.abspath(args.glb or os.path.join(make_fe.ROOT, "assets", "parts", stem + ".glb"))
    tool, blender = (shutil.which(t) or t for t in (args.solidcraft, args.blender))
    d = SBC()
    four_barrel(d, 0.0, 0.0, 0.0)
    throats = {"carb_throat": four_barrel_throats(0.0, 0.0, 0.0)}
    with tempfile.TemporaryDirectory() as tmp:
        obj, script, thin = (os.path.join(tmp, f) for f in ("carb.obj", "carb.json", "thin.obj"))
        d.c.append(cmd("file.export_obj", path=obj))
        with open(script, "w") as f:
            json.dump({"commands": d.c}, f)
        SolidCraft(tool).run(script, "--save", sc)
        em.insert_meshes(SolidCraft(tool).run, sc, throats, tmp)
        make_fe.reduce_obj(obj, thin, blender)
        bodies = {name: crease_normals(p, t) for name, (p, t) in read_tris(thin).items()}
    bodies.update(em.to_mm(throats))
    write_glb(glb, [(name, p * 0.001 / 0.22, n, i, BLACK if name == "carb_throat" else CAST_ALUMINUM) for name, (p, n, i) in bodies.items()])
    print(f"{sc}\n{glb}: {len(bodies)} bodies, {sum(len(i) for *_, i in bodies.values()) // 3} triangles")


if __name__ == "__main__":
    main()
