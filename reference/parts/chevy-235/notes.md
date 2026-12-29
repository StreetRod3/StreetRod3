# Chevy 235 / 216 inline six

| Path | What it is |
| --- | --- |
| `model/` | The SketchUp model of a 235 the layout was measured from (`tools/make_235.py`): `model.dae` as exported, `model.gltf` (272 MB) and `model.glb` made from it, `textures/` its images; copied from `~/Downloads/Chevrolet235` |
| `renders/` | Renders of that model from every side; `valve-gear-and-covers.png` is our own rocker gear and valve covers |
| `renders-grid/` | Orthographic renders with a grid; `meta.json` gives each view's camera (model units) |
| `manual/` | Scanned pages of the 1960 235-261 engine manual: section 8 (`p8-01`…`p8-31`), page 7-16, Fuel & Exhaust (`fe1`…`fe6`) and Specifications (`spec-16-…`); checked against for the stock valve cover, the combined intake/exhaust manifold and the piston heights |
| `valve-cover-finned/` | Photos of finned aluminum valve covers: `valve-cover-finned.png`, a product photo, and `12bolt-end.png`, `12bolt-corner.png` and `12bolt-side.png`, of 12bolt.com's two-bolt one for the 216, 235 and 261 |
| `intake-2x1/` | Product photo of the two one-barrel intake |
| `headers/` | Product photos of Fenton's split cast-iron headers: `headers-split.png`, and the same pair from above and below, `fenton-above.jpg` and `fenton-below.jpg` |
| `exhaust-manifold/` | Photos of the stock exhaust manifold (firing order 1-5-3-6-2-4 cast in) |

Photos pasted 2026-11-11 and 2026-11-12. The SketchUp model's original source and license: not recorded.

## Rocker gear and valve covers

In the game, the covers a part of their own (`covers-stovebolt-*`). `tools/valve_gear.py chevy-235` draws the gear and the finned cover, and `tools/make_235.py` cuts the pocket they sit over in the head.

- The gear is from the 1960 manual: figure 17 (page 8-11) for where the valves, stands, pushrods and head bolts are from above, figure 1 (8-3) for heights and the valves' lean, figures 15, 16 and 19 (8-10, 8-12) for the parts. Two shafts end to end on six stands, one at each cylinder, with an oil sleeve between them; a rocker each side of every stand.
- The manual's head is about 4 in tall under a 3.75 in cover; our engine's, from the SketchUp model, is 3.1 in under a 4.6 in one. The gear is to the manual's sizes from the head's rail up.
- The finned cover's layout is measured off `valve-cover-finned.png` with a camera fitted to its fins, bosses and foot: eight fins 0.6 in apart on a crowned top, the bolts 0.57 in toward the plugs from the middle, over the second and fifth stands. Its ends, sides and square pads are after the 12bolt.com photos: the outer fins stand straight up on the outside, with a round shoulder at their foot that rolls down flush into the wall, which goes straight down (nothing stands out past the sides but the foot's lip), and the grooves turn down over the ends in one curve to round tips.
- The stock cover is unchanged, and has a chrome version.

## Split headers

`tools/make_235.py headers` draws them after the photos in `headers/`; `renders/headers-split.png` has the two side by side. What differs from the real ones:

- The outlets sit a little farther apart, with their flanges turned further, so the pipes' bolts can be reached past the other half.
- The end ports' flanges are trimmed on the inner side to clear the intake's.
- The maker's name is left off.

## Links

- Fenton's headers for the 216, 235 and 261, the photos from above and below: https://store.fillingstation.com/detail/RW-418/Chevrolet_216_235_261_CID_FENTON_HEADERS.html

- 12bolt.com's finned valve cover: https://www.12bolt.com/store/p163/216_235_261_Chevy_2_bolt_Finned_Valve_Cover.html

- 1960 235-261 Engine Manual (Canadian Military Pattern): https://www.canadianmilitarypattern.com/1960%20235-261%20Engine%20Manual.htm
- Manual page images: `https://www.canadianmilitarypattern.com/Resources/1960%20Engine%20manual%20Page%208-NN.jpg`, `…/Page%207-16.jpg`, `…/Fuel%20&%20Exhaust%20N.jpg`, `…/Specifications%2016-NN.jpg`
- "Chevy 235 CI Engine" by midnight_coffee on Sketchfab (look only: not downloadable, no license given): https://sketchfab.com/3d-models/chevy-235-ci-engine-adc9e560d07347ffb1071002f76c0283
