"PAD SV Grass Set" (Grass01b) by Leartes Studios, Leartes Cosmos: https://cosmos.leartesstudios.com/assets/pad-sv-grass-set-grass01b; license: https://cosmos.leartesstudios.com/legal/digital-asset-licensing-contract

`tools/grass_to_glb.py` builds `assets/scenery/grass.glb`, the track maker's `grass` scenery, from these files.

| File | What it is |
| --- | --- |
| `Meshes/SM_PAD_SV_Grass01b_c0_LOD2.fbx` | The tuft: 488 triangles, 0.94 by 1.04 m across and 0.25 m tall, in centimeters, turned for Unreal's Z up. Its vertex colors (black roots, white tips) are for the pack's wind and are left out |
| `Textures/T_PAD_GrassSet_1024_B.png` | Color, with the blades' outline in alpha; the top half only (the tuft's UVs run from 0.60 to 0.99), with the blades' color spread over the clear pixels round them |
| `Textures/T_PAD_GrassSet_1024_AO.png` | Ambient occlusion, top half, at 512 by 256 |
| `Textures/T_PAD_GrassSet_1024_OpenGL_N.png`, `_N.png` | Normal maps, OpenGL and DirectX; not used, since the tuft's normals all point up |
| `Textures/T_PAD_GrassSet_1024_R.png`, `_G.png` | Roughness (averaging 0.70 over the blades) and its inverse; not used, the tuft is fully rough |
| `Textures/T_PAD_GrassSet_1024_ORM.png` | Not used: its blue (metal) channel is white |
| `Textures/T_PAD_GrassSet_1024_M.png`, `_MM.png`, `_MS.png`, `_SS.png` | Mask and subsurface maps; not used |

The atlas's bottom half is ferns, which this tuft doesn't use.
