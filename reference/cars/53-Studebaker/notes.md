# 1953 Studebaker Commander Starliner

The hardtop coupe, Studebaker's body symbol K, as a Commander (model 4H) with the 232 V8. There is no downloaded model behind this one: `tools/starliner_shape.py` holds the shape of the outside and `tools/starliner_to_glb.py` cuts the openings and adds the trim. The grille is drawn in SolidCraft by `tools/make_starliner_grille.py`, into `resources/cars/starliner-grille.sc`, and the car takes it from there. `review/` has renders, and `measuring/` the scripts and camera positions behind the numbers here.

## Dimensions

From the back page of the 1953 brochure, for the coupes:

| | Real | Model |
| --- | --- | --- |
| Length | 201 15/16 in | 202.1 in, over the bumper guards |
| Width | 71 in | 72.5 in over everything |
| Height | 56 1/4 in loaded | 57.4 in, standing empty as in the photos |
| Wheelbase | 120 1/2 in | 120 1/2 in |
| Tires | 7.10 x 15 | 7.10 x 15, 28.2 in tall |

The brochure also gives the engine 120 hp at 4,000 rpm and 7.0 to 1 compression, and rear axles of 4.09 (standard), 4.55 (overdrive), and 3.54 (Automatic Drive).

## Which drawing for what

- The Starliner side and front drawing (the Nevis stamp and the-blueprints.com have the same one) gives the roof, windows and side lines. Scaled by its wheelbase it is 8 inches short, because it flattens the V of the nose and bumpers.
- The Commander Starlight coupe drawing has the four views and comes out at the brochure's length, so the plan shape, the overhangs and the trunk are from it. Below the belt it is the same body.
- The "shop manual" is the 1953 chassis parts catalog. Plate 14-1 has the wheels and both hubcaps, 15-2 the frame, 16-4 the hood, fenders and grille, 17-5 the Commander's gauges, 18-4 the bumpers and 18-6 the accessory guards.
- The brochure has the interior, the steering wheel and dash, the pedals and the chassis.

## What the photos settle

- The panel under the line along the door is pressed in, deepest at the line, and comes out level again toward the wheel arch and the sill.
- The fuel door is on the driver's side only; the vent door ahead of each front door is on both.
- The roof doesn't break at the rear window: one curve runs down through the glass to the trunk. The side drawing has it 2 to 3 inches too low halfway down. The curve is traced from a level side photo with the camera's position worked out from the wheels and door gaps.
- The hood is a broad dome over a hollow on either side, with a faint crease along the middle, rounding over into a steep face. The crest at the nose is a narrow round crown, not a fold: the bright line along it in the photos is a reflection to one side of the middle. The trunk is the other way round: low and nearly flat across, with full sides.
- The belt line falls about 2 inches from the windshield to the rear pillar.
- The rear fender's top ends 31 inches up, at the end of its bright blade. The fender runs back to an upright lens with a round top, in three panes. A chrome cap covers its end: deep over the outer side and the top, deepest at its foot, and only a narrow edge on the inner side.
- The rear bumper's guards are the two ends of one bar that runs over the plate. The front ones are broad blades standing along the car, about 2 in thick, 5.5 in deep and 7 in tall, with a flat top that slopes and a back edge against the bumper.
- The front bumper has a flat upper face leaning back from a soft crease, and a lower face turning under. The bolts sit on the crease, 27.5 in out and round the corner. Its ends are cut on a slant, the bottom further forward than the top.
- Behind the front bumper the fenders draw in, and the apron under it is set back between a lower lip and the bumper. A short seam runs from the grille frame's outer lower corner down behind the bumper.
- The V on the hood (`photos/hood-emblem-hyman.png`) is one casting with a ridge along each arm and the foot. The 8 above it is 2.1 in tall and lies back along the hood, its walls reaching the skin all the way round. The gold in the V's crotch is the 8's reflection; it is missing in the side views.
- The trunk lid has a V with a foot, a gold 8 above it, and a "Commander" script on the right, whose long C runs on as an underline with two barbs. The hood has a larger V of the same shape. The V-8 behind the door is all chrome, with flat faces and no foot.
- "Studebaker" is on a ribbed gold plate at the foot of the rear pillar, and along the top of the right grille's bar; "Commander" is on the left one.
- The windshield pillars are thick and painted the roof's color, which stops at the belt. They and the roof's sides lean in about a quarter inch an inch in one straight line up to the gutter: 29.1 in out from the middle at the belt, 26.7 at 49 in up and 25.4 under the gutter. The chrome along the windshield's foot runs on round the pillar into the belt molding, broken only by the door's gap. A rain gutter runs over the windshield and the side windows.
- The headlight rims are deep all the way round and lean forward at the top. Their middles are 30.6 in out and 29.7 in up. The grille frames' lower edges are nearly level. The frames are flat chrome bands about 0.85 in wide, not half-round, with a satin grey shelf running back inside them, deepest at the inner end.
- Each grille frame is four slightly bowed runs with a rounded corner between each pair. Its chrome peaks at the same fraction of the way across the band all the way round, and a dark gap shows between it and the hood along the top and the inner end. The gap stops at the hood's seam; the fender sits tight against the frame. The seam is about a quarter inch wide and runs nearly straight, seen from above, from the cowl to the frame, passing just inside the headlight.
- The bar across each grille is a rounded square in section, about 1.1 in tall, with a round inner end. Near the outer end its top steps up into a short neck, and the parking lamp's lens is taller again than the neck. The lens is clear only over the front; behind it is a reflector, which shows through the smooth upper part. From the end the front is a long quarter oval, furthest forward low down and running back nearly two inches to its top, and cut off flat at the foot. The bar takes the same shape where they meet and sits flush with it, and only the lens's top back corner stands above the bar. The glass itself is molded: a band of fine upright ribs across the front, broken in the middle by a raised square pad with sloped sides, and curved steps from the pad over the top. It is one piece in the model as well, so it needs a material that bends light to show its shape; the review renders use one, and the GLB's plain see-through material shows it only faintly. A screw near each lower end holds the lens on, and another goes through the shelf below it.
- The names stand on top of the bar and lean back about 45 degrees. The foot of the first letter runs on as a strip under the others, broken where the legs of an m, n, k or r come down to the bar. The strokes are beveled, and the closed letters have black wells (`photos/trim-parts.png` has both castings flat on).
- The rain gutter is one lip, over the windshield and round a tight corner on to the side windows, with a dark channel under it. The roof is highest on the centerline.
- Each wiper's arm runs in from a post near the end of the cowl and holds its blade by the middle, low on the glass.
- The red and white Commander photographed by Charles from Port Chester is titled 1953 but has the 1954 grille, with upright dividers. It is good for the body, ornament and V-8 emblem, not the grille.

## What the interior photos settle

The interior is in `tools/starliner_interior.py`. Its measurements come from two photos of the Hyman car solved as cameras together with the body, good to about a quarter inch over most of the dash, wheel and door controls, with up to an inch in doubt along the line of sight across the seats. Photos of two more cars, a black one and a white one, came later; their cameras are rougher (half an inch or so) but they look from other sides, and they settled what the Hyman car hides. Where the cars disagree the model follows the Hyman car.

- The dash bows forward a little in the middle, about an inch over its width. Its bright strip runs from 37.5 to 39.4 in up and leans back, in lengths: the switches and script, the lock, the radio, a plain one, and the glove box. The painted top bulges out over it.
- Four gauges in deep hoods stand on a flat silver panel crossed by thin black lines in threes, 0.14 in from one three to the next, centered on the steering column at 11.5 in from the middle: ammeter and gasoline, speedometer (0 to 110), clock, oil pressure and temperature. Each hood's upper half stands ahead of the rest, stepping down level with the dial's center, and is lined in gold right across.
- The dials are blue-black with cream figures, traced from square-on photos into `tools/starliner_dials.json`. The speedometer sweeps 320 degrees, and its 0 to 20 and 90 to 110 have their tops toward the middle. The ammeter and oil needles hang from the top of the dial; the gasoline and temperature needles stand up from its foot.
- Below the bright strip the dash slopes back toward the firewall, 0.85 in for each inch down, to a foot at 33 in up. The speaker, the ashtray and the glove box's seams are plain and square on that slope.
- The wheel is about 17 in across, leans 19 degrees, and is dished so that the hub sits an inch ahead of the rim. It has three spokes and a half horn ring. The Hyman car is an automatic; the model has the manual's lever on the same column, without the P N D L R window.
- The seats' pleats are nearly flat, 2.05 in apart, with narrow seams. The front seat has two backs, about 6 in thick at the door with a stitched seam round the face and a dark groove behind it, where the padded front meets the shell. They are built alike, with level tops and big round shoulders, but not equally wide: about 20.5 in for the driver's and 27.4 in for the passenger's, with 1.6 in between, so the gap is 3.5 in to the driver's side of the middle. A cloth seat photographed straight on (`photos/fabric-front-seat-straight.png`) measures 44 to 56, and the Hyman photo gives the same when both backs are solved as one construction. An even split can be made to fit that photo too, but only with a driver's back that is twisted and lower at its inner end.
- The passenger's back is pleated right over the top. The driver's has a pleated panel 11 in wide under an arch, in the middle of the back, and the panel lies nearly flat down in a hollow, one to two inches below the plain leather round it. That shows in the Hyman car, where evenly spaced seams all land on one flat surface, and plainly in `photos/black-driver-seat-back.png`. `review/front-seat.png` has the seat by itself.
- The backs are plump. Face and back meet in one round over the top with no flat between, the upper corners at the doors are a round of about 3 in, and the sides puff out as far as the groove, with a plain band behind it. The faces roll into the sides with no edge; the stitching sits part way round the curve and turns back over the shoulder to the groove.
- In the photo the passenger's back leans about an inch further back than the driver's. The model has it so.
- The driver's pleats are 2.0 in apart, solved separately from the cushion's 2.05, and the panel and the leather round it both puff up from the seam between them. The arch sits about 2 in toward the door from the middle of the back; the black car's photos, from another side, have it in the same place. That car's driver's back is tipped further back than its passenger's, which the Hyman car's is not.
- The cushion's front corners are round seen from above, about 4 in, and the last pleat's seam is 2.6 in from the end, with plain leather from there on. Its welt runs along the front and dips down round the ends. The cushion stops about 2 in above the floor, on tracks. The front skirt's lower edge is cut up about 2.5 in over the floor's hump and hangs lower at the ends, going by the cloth seat; no photo of a Starliner shows that edge. The seat's frame is a painted plate that runs under the cushion, clear of its side, and comes up flat against the side of the back.
- The sill plates are punched with staggered dots and STUDEBAKER in spaced letters, which reads from outside on both sides. Each kick panel has a creased flap with a black knob over its vent.
- The back seat's armrest is a flat pad overhanging a curved pedestal, with a chrome ashtray in the step at its foot.
- The door panels are pleated on a slant, with a light panel let in at the upper rear, edged in chrome.

## Underneath

The frame, floor pan, wheel housings, fuel tank, axles, springs and steering are in `tools/starliner_under.py`, and `review/underbody.png` has them beside the sources.

- The frame is the one on plate 15-2 (`photos/plate-15-2-frame.png`). The plate is a parallel projection, so the two rails were traced and solved as mirror images, with the wheelbase between the front spring seats and the middle of the rear springs for scale. Drawn back over the plate, the model's rails lie on it nearly end to end; the front cross member and its spring towers are the loosest part. The member behind the tank is drawn about an inch above the plate's, to match the Hyman car from behind. The one behind the engine is 9 in ahead of the plate's, where the gearbox's mount is (`reference/parts/studebaker-transmission/notes.md`); `review/underbody.png` was made before it moved.
- The plate says nothing about height. In the Hyman photos no rail shows below the sills from either side, which puts the rails' undersides at about 8 to 9 in, and the member behind the tank ends just below the bumper. The frame is hung to fit both.
- At that height the tops of the rails come about 2 in above the cabin's floor as it was measured, though no photo shows a hump in the carpet. The model lets the rails into the floor pan between the toe board and the back seat, so they look shallower from below than the 4 1/2 in the plate gives them. Either the floor or the frame is an inch or so out; a photo from underneath would tell.
- The fuel tank, its filler on the driver's side and the line along the rail are from plate 03-2, the coil springs, arms and kingpins from 12-2, the bell crank and tie rods from 12-3, the leaf springs from 15-3, and how it all goes together from the brochure's chassis (`photos/brochure-chassis.png`). Those show shapes and not sizes, so the sizes are fitted to the frame and the wheels.
- The pan's pressed beads, the inside of the wheel housings and the rear axle's casting are not in any source, and are ordinary for the time.
- The exhaust, the engine and the transmission are left out. The game sells exhausts in pieces and puts in whichever engine the car has.
- The bumpers' arms are part of the bumpers, so that they come off with them. The axles, springs, shaft and steering are a node of their own, `running_gear`, and the frame and tank are `chassis`.

## Under the hood

The engine bay is in `tools/starliner_bay.py`, and `review/engine-bay.png` has it beside the three Hyman photos it is measured from (`photos/hyman-engine-front.png`, `-left.png` and `-right.png`), with the game's 232 standing in it.

- The three cameras were solved together from points they share, tied to the body by the folds along the tops of the fenders and by the engine's front mounts. The folds fit to about 2 pixels, and the shroud's outline comes out the same from all three photos to about 0.3 in.
- The radiator end is the furthest from the points that tie the photos to the body. It came out 1.5 to 2 in too far forward and too high to fit under the closed hood, so the radiator and shroud are set about 1.3 in further back and lower than measured.
- Everything in the bay clears the closed hood and the nose, and the 232's fan clears the shroud by 1 in.
- The photos make the engine about 5% larger than the game's 232. The engine keeps the game's size in the review sheet, so it looks a little small there.
- The game's 232 has the tall oil bath air cleaner of the 1951 cars, whose lid stands 1.2 in above this car's closed hood. The Hyman car has a low one.
- Nobody photographed the underside of the hood, so it is plain, which is also how parts catalog plate 16-4 lists it: one stamped top with no inner panel. In the closed car the hinge arms are folded back under it.
- `tools/starliner_bay_game.py` makes the bay for the hood screen (`assets/cars/studebaker-starliner-1953-bay.glb`), with the hood up. Plate 16-4 shows two links on each hinge, a tie rod across under the back of the hood, the springs' wires, and the prop.
- How far the hood opens, 45.5 degrees, is worked out and not measured. The lower ends and slopes of the links are from the Hyman photos, which cut off their tops, and the rest is the linkage that fits those and lays the hood shut. The prop agrees: scaled against the grille panel beside it in the plate it is about 36 in long, and at that angle a 36 in prop reaches. Which side the prop hinges on is a reading of the plate.
- `review/hood-screen.png` has it in the game: four views with the 232 in, the bay with the engine out and the hood off, and a rival's car. `full/studebaker-starliner-1953-bay.glb` is the bay as drawn, 325,000 triangles to the game's 35,000. The game's leaves out the battery, the starter's switch and its wire, and the wiper motor, and runs the harness along the apron where the battery stood; that stretch of it is not from a photo. The hinges, their springs and the tie rod are in the hood's node, so they are gone whenever the game hides the hood.
- The coil on the cowl is triangulated from the three photos: 9.5 in to the driver's side, tower down, at 45 degrees.
- The flange from the cowl up to the fenders, and the cowl's part back under the windshield panel, are not in any photo. They close what would be a view into the cabin. With the hood up the cowl and both flanges are one sheet (`cowl_open()`), which clears the cabin's toe board and side panels, ends half an inch under the fenders' skin and runs into the aprons at the front. The closed car keeps a plain cowl, as none of that shows.
- The pressings in the firewall and the bulges in the passenger's apron are simplified.
- The engine, coil, hoses and battery cables are left out, because they come with whichever engine the car has, and so are the battery's brand name and the Hyman car's later alternator.
- The radiator with its shroud and the battery are nodes of their own.

## The trunk

The trunk is in `tools/starliner_trunk.py`, and `review/trunk.png` has it beside its sources: two Hyman photos taken from one spot (`photos/hyman-trunk.png`, `-spare.png`) and the brochure's open trunk (`photos/brochure-trunk.png`).

- The camera was solved from the edge of the lid's opening and the two rings of the spare, whose 15 in rim gives the scale. The rings fit to about half a pixel, and the opening to about 0.2 in.
- The floor is a basin: flat over the fuel tank, and climbing over the frame rails at the sides and the cross member ahead. It used to be drawn raised all the way across, so the floor pan seen from below changed with it.
- The seal sits about 2 in above the lid's lower edge, on a riser inside the lid.
- The spare is the plain steel wheel without its disc, with three slots, four gaps at the rim and a cup and bolt to hold it down. The jack on the passenger's side is clamped with a wing nut, as the parts catalog lists it (group 1812), with its base by the lock.
- The photo has the middle of the spare at 10.45 in to the passenger's side, 24.33 up and 85.5 behind, lying nearly level. There it ran half an inch into the sill, and about 3 in into the wheel housing and 4 in into the floor where that climbs over the passenger's rail. It now stands 0.75 in further forward and 1 in nearer the middle, leaning about 14 degrees up the floor's side. There it is 0.3 in from the sill and 0.6 in under the closed lid, and just touches the housing.
- The spare is the right size: the 28.2 in tire's outline, laid over the photo at the solved position, follows the photo's tire, and 4 percent more or less does not.
- The likeliest cause of that clash is that the frame hangs about 2 in too high, which is also what the cabin floor says (see "Underneath").
- The inside of the lid follows the brochure, which shows a sedan. What its hinge arms look like under the deck, and where the springs hook on, is not in any photo.
- The mat's larger folds are there but softer than the real ones, and the sprayed deadener on the wheel housings is smoother than the real coating.

## The license plates

- The game draws the plates. The car has what holds them, as part of each bumper, and `PLATES` in `tools/starliner_to_glb.py` has where they go and how they face, for the car's file (`review/plates.png`, `measuring/plates/`).
- Front: in front of the bumper, resting on its crease, its middle 16.85 in up, leaning back 13 degrees, on two black bolts. This is the Hyman car's. The catalog's bracket (0622-15, plate 18-4) would hang it under the bumper instead.
- Rear: its middle 17.9 in up, under the guards' bar, top edge tipped out 7 degrees, on two plated bolts and two rubber buttons (0622-11).
- Between its guards the rear bumper's rolled face steps in to a flat upright panel for the plate. Plate 18-4 draws it, and the photos from either side put the plate about an inch further in than the bumper's face. The panel's two pairs of pressed slots are left off; the plate hides them.
- The view from behind also shows the fuel tank under the bumper. Its ends and lower edge were already within a few pixels. The member behind it came 0.75 in too low and is trimmed, and the tank's straps are silver and tight against it.
- Under the front bumper a strip an inch wide with a rounded foot is pressed out of the apron, down its middle (`photos/hyman-front.png`, `photos/hyman-front-left.png`).

## The rear guards

- They are blades standing along the car, 2 to 2.4 in wide, flat sided and round behind, from 1.7 in below the top of the bar down to 14.7 in off the ground. Their tails hook about an inch and a half forward under the bumper and are cut off square. `photos/hyman-rear-corner.png` has their sides and `photos/hyman-rear.png` their width; plate 18-4 draws the hook. They used to be drawn as a bent tube, over 3 in wide, with the bar 0.4 in too high.
- The plate's lamps are glass domes 1.5 in across in the guards' inner sides, their back halves hooded in chrome. The dark shape beside the lamp in the corner photo is the license plate's reflection, not a part.
- The sides are drawn flat; the real ones swell a little, here and on the front guards.

## Wheels and tires

`tools/make_wheels.py starliner` and `tools/make_tires.py 7.10-15` make them, and `review/wheel.png` has them beside the photos.

- The parts catalog gives the Commander a 15 x 5.00K steel wheel and the chrome disc AC-2314 (group 1409-1D). The Hyman car wears the wire covers, AC-2425, so the disc follows the square-on `photos/white-wheel.png` and the two red cars instead.
- Measured on photos as shares of the painted rim's radius, the disc is 0.896 and its gold center 0.238; the model is 0.907 and 0.237. The whitewall's outer edge is 1.406 on the Hyman car and 1.338 on the white-wheel car; the model follows the Hyman car at 1.405.
- The disc is a ring dished back to the foot of a tall cone, about 31 degrees, with a shallow gold dish set in its end. The reflections give the dish away: they are upside down in it. The cone's height is the least certain part. Nobody photographed it from the side up close, and two small rear quarter photos put the gold center about 2 in out past the rim. The catalog's drawing makes it nearer 3, but exaggerates.
- The rim is body color and has its own material, `body paint`, for the game to repaint.
- The tire is the Hyman car's Firestone: 128 gashes across the shoulder, counted from `photos/hyman-wheel.png`, a whitewall a little proud of the black, and ribs with sawtooth grooves. Firestone's lettering is left off. The tread's middle does not show in any photo, so its ribs are typical of the period and not copied.

## Decisions (2026-12-30)

- Commander V8, with the full wheel discs, wide whitewalls and hood ornament.
- The plain bumpers and standard guards, as on the Hyman car, instead of the accessory wing guards and round-faced front guards (plate 18-6) tried first. The round inserts of those (1807-35) are rubber, if they are ever wanted as an option.
- The roof is its own paint, so some cars can be one color and others two-tone.

## Paint

The factory colors for 1953 Commanders, from `paintcolors.pdf` ([Rock River Valley Chapter, Studebaker Drivers Club](https://rrvcsdc.org/1953-to-1955-Commander.php)). The list has names and supplier numbers, not color values. It marks some colors with footnotes 1 to 3, which the printout does not explain.

| Color | Supplier | Number |
| --- | --- | --- |
| Velvet Black | Jones-Dabney | 7696 |
| Tahoe Green | Dupont | 8494 |
| Chippewa Green | Cook | 8592 |
| Lombard Green | Jones-Dabney | 8595 |
| Tacoma Grey | Cook | 8607 |
| Olympic Grey | Cook | 8586 |
| Monterey Beige | Jones-Dabney | 8583 |
| Maui Blue | Dupont | 8452 |
| Nocturne Blue | Jones-Dabney | 8491 |
| Manchester Maroon | Cook | 8580 |
| Ivory Mist | Jones-Dabney | 8574 |
| Coral Red | Jones-Dabney | 8577 |
| Bombay Red | Cook | 8650 |
| Salem White (two-tone cars only) | Cook | 8653 |

The colors in the game (`assets/cars/studebaker-starliner-1953.car`) are the swatches of PaintRef.com's 1953 chart (`photos/paint-chart-paintref.png`), read from the flat middle of each. Velvet Black's swatch has no flat middle, so its is between the two sides of the X.

| Color | Chart code | Ditzler | RGB |
| --- | --- | --- | --- |
| Velvet Black |  | 9000 | 22, 22, 22 |
| Salem White | A | 80663 | 252, 231, 200 |
| Nocturne Blue | E | 10989 | 23, 34, 50 |
| Tahoe Green | F | 41381 | 101, 139, 133 |
| Ivory Mist | I | 80628 | 239, 234, 196 |
| Coral Red | J | 70431 | 142, 46, 40 |
| Manchester Maroon | K | 50351 | 63, 9, 10 |
| Monterey Beige | L | 20945 | 209, 197, 181 |
| Olympic Grey | M | 31098 | 188, 194, 200 |
| Chippewa Green | O | 41379 | 164, 193, 171 |
| Lombard Green | P | 41380 | 15, 35, 37 |
| Tacoma Grey | S | 31099 | 62, 72, 85 |
| Bombay Red | X | 70476 | 144, 21, 24 |
| Maui Blue | Z | 10988 | 106, 132, 151 |

The two-tone pairs:

| Upper | Lower | Sales no. | Production no. |
| --- | --- | --- | --- |
| Nocturne Blue | Maui Blue | 1105 | 2465 |
| Ivory Mist | Maui Blue | 1106 | 2466 |
| Olympic Grey | Tahoe Green | 1107 | 2467 |
| Chippewa Green | Lombard Green | 1108 | 2468 |
| Lombard Green | Chippewa Green | 1109 | 2469 |
| Coral Red | Ivory Mist | 1110 | 2470 |
| Nocturne Blue | Ivory Mist | 1111 | 2471 |
| Maui Blue | Ivory Mist | 1112 | 2472 |
| Manchester Maroon | Olympic Grey | 1113 | 2473 |
| Monterey Beige | Coral Red | 1114 | 2474 |
| Salem White | Bombay Red | 1115 | 2501 |

## The game's version

`assets/cars/studebaker-starliner-1953.glb` has 134,000 triangles to the full car's 2.1 million, which is kept in `full/`. `tools/starliner_light.py` makes both, in about four minutes (`review/game-version.png`, full on the left).

- Left out: the trunk's inside with the spare, and every piece no camera around, under, or in the closed car can see. The game has no open trunk, and on the hood screen the `hood` and `engine_bay` nodes make way for the finished bay (see "The engine bay").
- How far a surface may come from the full one: 0.8 mm for paint, roof, and small badges, 1.2 mm for the larger trim, 0.5 mm for the dash and steering wheel, 2.2 mm for the rest of the cabin, 5 mm underneath, and 6 mm in the engine bay.
- The seats' 418 stitches are flat dashes.
- `tools/starliner_paint.py`, which it ends with, puts the plain colors in one palette picture that marks the paint, the roof, and the upholstery, and sets the four turn signal lamps apart.
- The car file's `height` is 1.40044, not the model's 1.294 m, because the loader measures the gauge needles where their own points are. With it the car is drawn its real size; change it if the needles or the body change (`tests/factory_paint_test.gd` checks).
- Building it again does not give the same file to the byte: what the cameras can see is sampled, so about 1,300 of the triangles behind or under other pieces (the dots of the sill plates under the doors, mostly) may stay or go.
- `review/in-game.png` has it in the garage, at the drive-in, in a race, and under the hood. `review/paints.png` has all the two-tones.

The wheel and tire have light copies too, 25,054 triangles together instead of 118,454, turned from the same outlines in fewer steps by `tools/starliner_wheel_light.py` (`review/wheel-game-version.png`, full above). The full ones are in `full/`, where `tools/make_wheels.py starliner` and `tools/make_tires.py 7.10-15` write them.

| | Full | Game |
|---|---|---|
| Wheel, disc, center, and valve | 60,086 | 10,430 |
| Tire and whitewall | 58,368 | 14,624 |

- Left out: the steel's front under the disc, the lug holes, which the hub covers, and the rubber under the whitewall and inside the flanges. The rim under the tire is plainer, and shows only on a car with no tires.
- Seen from outside, half of the surface is within 0.12 mm of the full one and 95 percent within 0.9 mm. On the side toward the car it is 0.46 mm and 3.4 mm.

## The complete car

`full/studebaker-starliner-1953-complete.glb` is the full car on its four full wheels and tires, with the 232, its Stromberg, and the air cleaner below in place, 2.82 million triangles (`tools/starliner_complete.py`, `review/complete.png`). It has no transmission or exhaust yet.

The low air cleaner is `tools/make_starliner_cleaner.py`, in `assets/parts/air-cleaner-starliner.glb` and `resources/engines/air-cleaner-starliner.sc`. The 232's own is the tall one of 1951, which stands out through the closed hood.

- The drum and duct were solved from the three engine bay photos. The drum is 11.4 in across with an 11.9 in lip, its lid 15.2 in to the passenger's side and 36.3 in off the ground. The duct is 1.8 in wide and 2.8 in high.
- The Hyman car's carburetor has its air horn turned to the firewall. The game's Stromberg has it upright, so the duct ends in a round hat over the horn, and runs a little farther forward than in the photos.
- It clears the closed hood by 0.38 in and the nearest valve cover bolt by 0.2 in.
- The yellow label with the maker's name is left off.

## Under the car in the game

`tools/starliner_under_game.py` writes the underside for the screen under the car, `assets/cars/studebaker-starliner-1953-under.glb`: 23,000 triangles to 1 mm, where the car's own is coarser. The springs, shock absorbers, rear end, its cover, and the driveshaft are nodes of their own. At full detail it is `full/studebaker-starliner-1953-under.glb` and `resources/cars/studebaker-starliner-1953-under.sc`. See `review/under-car-screen.png`.

- The exhaust is the game's own: plain bent pipe, along a way through this frame. Plate 04-2 of the parts catalog has the factory's, clamped and not welded, with a crossover pipe to a single muffler 27 1/2 in long on the V8.
- The mufflers are four fifths of the usual height, to fit between the floor and the ground.
- The 426 Hemi's left outlet is tight against the steering gear, so its pipe touches there.

## The SolidCraft design

`resources/cars/studebaker-starliner-1953.sc` is the complete car at full detail, a mesh body for each part and material and named for them, written from the complete GLB by `tools/starliner_design.py`. The bodies whose names start with `engine_` and `wheel_` are the 232 and the wheels, to hide or show. Exported again, it has every point of the GLB. SolidCraft leaves out the faces that two parts share inside a joint, 19 sq in of the grille's chrome. The grille, wheel, and tire have designs of their own (`resources/cars/starliner-grille.sc`, `resources/wheels/wheel-starliner-15x5.sc`, `resources/tires/tire-710-15.sc`).

## Links

Photos on Wikimedia Commons, used to check the shape:

| Photo | By | License |
| --- | --- | --- |
| ['53 Studebaker Champion (Orange Julep)](https://commons.wikimedia.org/wiki/File:%2753_Studebaker_Champion_(Orange_Julep).JPG) | Bull-Doser | Public domain |
| [1953 Studebaker Champion Regal Starliner (7305170270)](https://commons.wikimedia.org/wiki/File:1953_Studebaker_Champion_Regal_Starliner_(7305170270).jpg) | Greg Gjerdingen from Willmar, USA | CC BY 2.0 |
| [1953 Studebaker Starliner 2-door Hardtop (14914074249)](https://commons.wikimedia.org/wiki/File:1953_Studebaker_Starliner_2-door_Hardtop_(14914074249).jpg) | artistmac | CC BY-SA 2.0 |
| [1953 Studebaker hardtop (5206437485)](https://commons.wikimedia.org/wiki/File:1953_Studebaker_hardtop_(5206437485).jpg) | JOHN LLOYD from Concrete, Washington, United States | CC BY 2.0 |
| [Flickr - DVS1mn - 53 Studebaker Commander (1)](https://commons.wikimedia.org/wiki/File:Flickr_-_DVS1mn_-_53_Studebaker_Commander_(1).jpg) | Greg Gjerdingen from Willmar, USA | CC BY 2.0 |
| [Flickr - DVS1mn - 53 Studebaker Commander](https://commons.wikimedia.org/wiki/File:Flickr_-_DVS1mn_-_53_Studebaker_Commander.jpg) | Greg Gjerdingen from Willmar, USA | CC BY 2.0 |
| [STUDEBAKER CHAMPION-3721](https://commons.wikimedia.org/wiki/File:STUDEBAKER_CHAMPION-3721.JPG) | Janee | CC BY-SA 3.0 |
| [STUDEBAKER CHAMPION-3722](https://commons.wikimedia.org/wiki/File:STUDEBAKER_CHAMPION-3722.JPG) | Janee | CC BY-SA 3.0 |
| [Studebaker Commander Coupé (1953) (52957007382)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52957007382).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker Commander Coupé (1953) (52957007477)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52957007477).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker Commander Coupé (1953) (52957602626)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52957602626).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker Commander Coupé (1953) (52957602676)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52957602676).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker Commander Coupé (1953) (52957750494)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52957750494).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker Commander Coupé (1953) (52958061218)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52958061218).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker Commander Coupé (1953) (52958061328)](https://commons.wikimedia.org/wiki/File:Studebaker_Commander_Coup%C3%A9_(1953)_(52958061328).jpg) | Charles from Port Chester, New York | CC BY 2.0 |
| [Studebaker National Museum May 2014 092 (1953 Studebaker Champion Starliner Hardtop)](https://commons.wikimedia.org/wiki/File:Studebaker_National_Museum_May_2014_092_(1953_Studebaker_Champion_Starliner_Hardtop).jpg) | Michael Barera | CC BY-SA 4.0 |
| [Studebaker National Museum May 2014 093 (1953 Studebaker Champion Starliner Hardtop)](https://commons.wikimedia.org/wiki/File:Studebaker_National_Museum_May_2014_093_(1953_Studebaker_Champion_Starliner_Hardtop).jpg) | Michael Barera | CC BY-SA 4.0 |
| [Studebaker-commander-starliner-1953](https://commons.wikimedia.org/wiki/File:Studebaker-commander-starliner-1953.jpg) | Tysto | Public domain |

- [1953 Studebaker Commander coupe at Hyman Ltd.](https://hymanltd.com/vehicles/6424-1953-studebaker-commander-coupe/): the best set, outside, inside, trunk and engine bay. The cameras of ten of its photos were worked out together from the points and lines they share, and the body was then fitted to those lines and to its outline in each photo. The seams, lid, grille and rear window are within about 0.2 in of them and most outlines within 0.4 in; the worst, on the hood's crest and the deck, are 0.5 to 0.6 in. Its wire wheel covers and antenna are left off. Used for measuring; only the hood emblem is kept here (`photos/`).
- Parts catalog, in sections: `shopmanual.md`
- Ads and diecast photos: joesherlock.com
- Level side view of a red and white Commander Starliner: thumbnail of Charles Phoenix's "Joyride" video, "1953 Commander Starliner" (used for measuring, not kept here)
