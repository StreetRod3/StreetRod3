# 1967 VW Beetle (Matej Ondra's VW Beetle 1969)

## Source

"VW Beetle 1969" by Matej Ondra (mianted), https://sketchfab.com/3d-models/vw-beetle-1969-3d166ec739cb440984cbcd17608675e0 (published 2023-07-16). The description reads "Designed by vw, recreated by me".

License: CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/), as shown on the Sketchfab page; the download has no license file. Commercial use is allowed; the author must be credited wherever the game is shared, with this line:

This work is based on "VW Beetle 1969" (https://sketchfab.com/3d-models/vw-beetle-1969-3d166ec739cb440984cbcd17608675e0) by Matej Ondra (https://sketchfab.com/mianted) licensed under CC-BY-4.0 (http://creativecommons.org/licenses/by/4.0/)

## Provenance check (2026-12-22)

| Check | Finding |
| --- | --- |
| Uploader | Matej Ondra (mianted), five vehicles, uploaded 2022 to 2025 |
| Files | COLLADA from Assimp, four 2048 px Substance Painter texture sets |
| Naming | Materials are `vw_beetle_1969_mo_1001` to `_1004`; "mo" matches the author's initials, and so does the plate, "OM 2004" |
| Other uploads | "vw beetle 1969" by Pofdpoi (2025-05-22) has the same face and vertex counts and came two years later, so it is the copy |

## Model year

The upload says 1969, but the car is a US 1967: upright headlights (new for 1967) with the older bumpers with loop overriders (last used in 1967) and a gas gauge apart from the speedometer (built into it from 1968).

## Converting it

`tools/beetle_to_glb.py` reads `model.zip` and writes the car. What it does:

- **Rust and dirt.** Every part of the texture is filled with its material's clean color and finish instead of being retouched, and the rust pits are taken out of the normal maps.
- **Paint.** The body, the dash and the door tops take the car's paint, as on the real car.
- **Level.** The body sat 0.45 degrees askew over its wheels.
- **Gauges.** A 90 mph speedometer and an upright gas gauge, both working.
- **Lamps.** The fender-top lamps and the upper part of the tail lamps are the turn signals. US cars had all-red tail lamps; the game's turn signal color is amber.
- **Plates.** The Georgia plates are replaced by the game's own.
- **Bumpers.** Both come off with their brackets; the front plate goes with its bumper.
- **Engine lid.** The lid, its lamp, handle and plate are a node of their own (`engine_lid`), for the hood screen to open. What fills the engine's place in the model, a flat pan, a black sheet behind the louvers, a plain bar for the back axle and the ends of the tailpipes, is in another (`underpan`), hidden while the lid is open.
- **Wheel tubs.** The insides of the back fenders' tubs are squeezed 12 cm outward, where the 1600's valve covers and the dual Kadrons sit.

## Decisions (2026-12-22)

- It is named a 1967, by its features.
- The tail lamps stay amber over red.
- The steering wheel (two spokes, black, with the chrome half-moon horn ring) is the pattern sold for 1962-71 Beetles, so it fits a 1967. The horn button is plain black; the real one carries the Wolfsburg crest.
- It runs a Chevy 216 until a 1600 flat-four is built for it.

## Dimensions

| | Real | Used |
| --- | --- | --- |
| Length | 160.6 in (Volkswagen gives 4,070 mm, 160.2 in) | 160.6 in |
| Width | 60.6 in (1,540 mm) | 60.6 in over the fenders |
| Height | 59.1 in (1,500 mm) | 59.1 in on the model's own tires |
| Wheelbase | 94.5 in (2,400 mm) | 93.7 in, the model's |

## Files

| File | What it is |
| --- | --- |
| `model.zip` | The Sketchfab download |
| `source.md` | The Sketchfab link |
| `review/clean-model.png` | Before and after, 2026-12-22 |

## Links

- https://jbugs.com/product/113-WHEEL-BLACK.html (steering wheel, 1962-71)
- https://www.heritagepartscentre.com/us/113415669bbg-horn-press-with-black-gold-wolfsburg-crest.html (horn button, 1960-71)
- https://www.volkswagen-newsroom.com/en/vehicle-data-beetle-kaefer-1500-profile-19600
- https://www.conceptcarz.com/s7052/volkswagen-beetle.aspx
- https://www.hagerty.com/apps/valuationtools/1967-Volkswagen-Beetle
- https://mamotorworks.com/vw/knowledgelibrary/general/classic-vw-beetle-changes-1946-1979
