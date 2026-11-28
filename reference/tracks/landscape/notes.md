"Stylescape - Stylized HD Environment Kit" by Leartes Studios, Leartes Cosmos: https://cosmos.leartesstudios.com/environments/stylescape-stylized-hd-environment-kit (the link is also in `source.md`); license: https://cosmos.leartesstudios.com/legal/digital-asset-licensing-contract

The kit is the Unreal 5.6 project as downloaded: `StylescapeHD_56.uproject`, `Config/` and `Content/`, 6.8 GB. It stays out of Git (`.gitignore`); only this note and `source.md` are committed. To build the game's models again, download it into this folder.

The game's model scenery (`scripts/scenery_models.gd`, the track maker's sets other than Classic) is built from it in three steps:

1. Export its textures as PNGs with the unreal-assets-to-glb fork (https://github.com/Hellmark/unreal-assets-to-glb, branch `5.5`): `~/Code/unreal-assets-to-glb/.venv/bin/python ~/Code/unreal-assets-to-glb/main.py reference/tracks/landscape --export-dir ~/.cache/stylescape/export`. It reads the 5.6 files although it says 5.0 to 5.5. It decodes on one core and takes an hour or so; it skips PNGs that are already there, so a second run on other textures in parallel speeds it up. Only the textures are needed, so it can be stopped once it starts on the meshes.
2. `~/Code/unreal-assets-to-glb/.venv/bin/python tools/stylescape_extract.py reference/tracks/landscape ~/.cache/stylescape/export/Textures ~/.cache/stylescape/work`: the meshes, which material each part uses, and the textures cut to size.
3. `blender -b --factory-startup --python tools/stylescape_to_gltf.py -- ~/.cache/stylescape/work assets/scenery/stylescape`: one `.gltf` per kind, the shared textures and `catalog.json`. Then `godot --headless --import`; a texture new to the folder needs its `.import` set to `compress/mode=2`, `mipmaps/generate=true` and `detect_3d/compress_to=0` (and `compress/normal_map=1` for a `_normal.png`) and another import.

What's in the game and what isn't:

| Part of the kit | In the game |
| --- | --- |
| `Foliage/Grassland`, `Forest`, `Alpine`, `Alpine_Snow`, `Desert`, `Tropical` | Every mesh, one set each |
| `Misc/Paths`, `Misc/StoneFence` | Every mesh, the "Paths and fences" set |
| `Misc/Background`, `Misc/HotAirBalloon` | The islands and the balloons, the "Backdrop" set; `SM_Island_BG_01` is left out, being all under the waterline. A balloon's envelope floats over its root, so a balloon and a basket on one spot make a whole balloon |
| `Landscape/Textures` | Not yet: the ground textures (grass, dried grass, dirt, sand, rocky ground, forest floor, snow) |
| `Misc/Sky` | Not used: the fork can't decode its sky, a float texture |
| The trees' impostors | Not used: the game draws the trees themselves at every distance |
| `Water`, `Misc/JumpPad`, `Misc/Demo`, `Misc/LogoUI`, `Audio`, `Misc/FX` | Not used |

What the conversion changes, and why, is in the two tools' docstrings. In short: the kit's materials are graphs the game doesn't have, so each takes its color, normal and occlusion maps and nothing else; the grass blades' color comes from the ground under them in Unreal, so they take the master material's own grass texture; the leaves' normals are bent round each crown; the snowy branches' all-snow material becomes snow on top and bark beneath.
