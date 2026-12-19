# 1950 Chevrolet Styleline Deluxe

The body is the original Street Rod 3 team's low-poly model, `1950chevystyleline.blend`, copyright the Street Rod 3 development team. `tools/styleline_to_glb.py` converts it, and `tools/styleline_dash.py` builds the dash, gauge cluster, steering wheel and column from the photos below.

| File | What it shows | Source |
|---|---|---|
| dash-center.png, dash-interior.png, cluster-in-car.png, cluster-out-of-car.png | Dash, radio, grille, clock and gauge cluster of a restored car | https://www.flickr.com/photos/myoldpostcards/6138594374/in/photostream/ |
| steering-wheel-1.png to steering-wheel-8.png | Steering wheels, hubs, horn rings and the CHEVROLET plate | https://www.ebay.com/itm/256100517958, https://www.ebay.com/itm/267845490841, https://www.ebay.com/itm/178505976064 |
| clock.png | The dash clock out of the car | https://www.ebay.com/itm/375305713042 |

The dash's Chevrolet script is left off: the photos are too coarse to trace it and no font matches it. It can be added from a sharp, straight-on photo of the emblem.

## Decisions

- Two-tone paint, as the factory did it: the body below the belt line is the primary color and the roof the secondary. On the dash the lower part is the primary and the top the secondary; on the steering wheel the rim and hub follow the same split. A factory car was either all one color or a light primary with a dark secondary. In the game the secondary is the car file's accent (`model.accent`), and both can be any color: the factory pairing is not enforced. The paint menu offers presets: the classic seafoam body with the forest green roof, and one color.
- The steering column tilts 36 degrees from vertical, steeper than first drawn at 32, and the wheel was moved to meet the dash rather than the dash extended to meet the column.
- The interior's pink in the model became the photos' grey-blue cloth, dark grey carpet (the transmission hump included) and dark grey kick panels; a light grey headliner covers the roof and the rear pillars inside.
- The body is shaded smooth with a 60-degree limit (picked over 30 and 45 from side-by-side renders); the model itself stays flat shaded.
- The bulge over each rear wheel is the fender skirt, as on the real car: intended, not a modeling fault.

## Dimensions

| Measure | Value |
|---|---|
| Length | 197.5 in (5.02 m); the model is scaled to it |
| Wheelbase | 115 in (2.921 m): front axle 1.82 m forward of the middle, rear 1.101 m behind it |
| Track | 1.44 m front, 1.49 m rear (the earlier model's wheel mounts, kept; not checked against a spec sheet) |
