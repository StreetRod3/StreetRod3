# 1960 FSO Syrena Sport

## Source

`Syrena_Sport.gltf` and `Syrena_Sport.bin` are a Sketchfab download of an unfinished model by Krzysztof Gorecki, of the Street Rod 3 team, who started it but didn't get to finish it. Its own annotation says "Work in progress". `background.jpeg` is only Sketchfab's viewer backdrop. The download has no license file, author name or page link.

Still to record: the Sketchfab link.

## State as received (2026-12-30)

| | |
| --- | --- |
| What is there | The outer body as one piece: 42,264 triangles, one flat orange material, no UVs or textures. Door, trunk and trim lines are modeled in; the hood has its scoop but no outline |
| What is missing | Roof, windshield and glass, door insides, floor, wheel tubs, engine bay, interior, dash, steering wheel, grille, lamps, bumpers, trim, badge, hubcaps |
| Symmetry | The two sides agree to 1.8 mm (median), 4 mm for 95% of points; the worst is 29 mm, along the doors |

`review/shell-as-received.png` shows it from seven sides.

## Dimensions

Real figures are from the Polish Wikipedia article, which marks all but the wheelbase as approximate.

| | Real | Model, scaled to the real length |
| --- | --- | --- |
| Length | 3,800 mm | 3,800 mm |
| Width | 1,450 mm | 1,488 mm |
| Height | 1,300 mm | no roof in the shell; 1,228 mm with the drawing's roof |
| Wheelbase | 2,300 mm | 2,279 mm between wheel arch centers |
| Track | about 1,210 mm, off the drawing | 1,200 mm, on the short axles |
| Tires | about 670 x 135 mm, off the drawing | 651 mm tall (the game's tire), 145 mm wide |
| Weight | 710 kg | |

The car is built to the drawing's scale, set by the 2,300 mm wheelbase, which makes it 3,894 mm long with the bumper and 1,518 mm wide.

## The 1961 drawing

Zdzislaw Grochowski, a model maker at FSO, drew the car on two sheets in August 1961: sheet 1 has the four views, two sections and the exterior colors, sheet 2 the interior, dash, seats, steering wheel and body sections. The shell follows its lines closely in all four views (checked by laying one over the other), so everything the shell lacks is taken from it. The scans and the archive photos beside them (the dash, the engine, the back, the car with its hood open) have no license, so they are linked below and not kept here.

Exterior colors on the drawing: coral body, black roof, polished chrome, clear headlights, orange over cherry red tail lamps, black rubber seals. Interior: dark brown carpet, black and light grey artificial suede, black plastic, ivory headliner, aluminum sill strips.

## Building it

`tools/syrena_to_glb.py` reads the shell and adds the rest. Exterior (`review/exterior.png`): roof with headliner, all glass with seals and bright trim, windshield wipers, grille, headlights, parking lamps, tail lamps, rear bumper (its own `bumper_rear` node), side trim, sills, door handles, hood and trunk badges, scoop lip, trunk hinges, filler cap. The crease that ran down across the sill in the shell is flattened there; the photos show it stopping at the sill's top.

- There is no front bumper: the real car had none.
- The parked wipers are placed from photos; the rest is from the drawing.

Interior (`tools/syrena_interior.py`, `review/interior.png`, shown with the roof off): carpeted floor, tunnel and shelf, door and rear panels, two seats, dash with a hooded gauge housing, heater controls, parcel shelf, column, gear lever, pedals and window cranks. The steering wheel is its own `driving_wheel` node, and the speedometer, tachometer and fuel gauge are set up for the game to turn.

The gauges: the speedometer is on the right and reads to 140 km/h, as on the prototype. On the left, where that had a clock, is a tachometer to 7,000 rpm with a small fuel gauge in it: a window shaped like the odometer's, in the outer ring's grey, with an upright pointer that slides from E on the left to F on the right (`review/gauges.png`). Their faces follow `photos/11-cockpit-wanted.png`, silver with white figures; the rest of the cabin stays as drawn.

What the drawing doesn't settle, and was chosen:

- The back seat's cushion. The drawing has only a carpeted ledge there, but its plan leaves out the front seats too and the car was a 2+2. It is flat on top, 953 mm wide and about 290 mm deep, trimmed like the front seats but with its light grey running back to the backrest, with 53 to 65 cm of headroom from back to front.
- The orange on the seats is drawn as piping around the light grey insert; the drawing's labels point at that edge.
- The turn signal stalk, the door pulls and the pedals' exact shapes.

Engine bay (`tools/syrena_bay.py`, `review/engine-bay.png`): the drawing has none of it, since the real car's engine was in front and this was its trunk. The trunk lid is cut out along the shell's own groove and opens.

| Part | |
| --- | --- |
| `engine_lid` node | The lid with a turned edge, an inner sheet, two stiffening channels, its hinges and the badge. It turns about its front edge, at y 0.795, z -1.198 |
| Firewall | Body color with a dark insulation board, arched over the transaxle's bell and its starter, 112 mm behind the back axle |
| Inner fenders | Body color, 485 mm either side of the middle |
| Wheel tubs | Undercoated, with an opening for the axle. The shelf behind the seats, its back panel and the side trim are cut away for them, all behind the drawing's own wheel housings |
| `bay_tin` node | The black tin between the engine's own tin and the body, with a rubber seal. It is separate so it can leave with the engine |

The back axle is at the drawing's wheel centers, z -1.049 (px 774) and the front one at z 1.254 (px 247); the car's origin is not the middle of its wheelbase. The axles are 325.5 mm up, the radius of the game's tire; the drawing has about 335.

The transaxle is the Beetle's with its axles 50 mm shorter a side (`tools/make_vw.py transaxle-short`), which puts the wheels 600 mm from the middle, 5 mm in from the drawing's. On the Beetle's own axles the tires would cut 4 cm into the fender lips. The top of its case comes 12 mm above the drawing's shelf behind the seats, so the shelf rises 33 mm over it, hidden under the back seat's hollow cushion.

Measured with the VW 1600, its flat cooling, dual Kadrons and the short-axle transaxle in place:

| Clearance | |
| --- | --- |
| Closed lid to the right air cleaner's wing nut | 11 mm |
| Firewall to the engine | 16 mm |
| Inner fenders to the heater hoses | 43 mm |
| Wheel tubs to the engine | 79 mm |
| Firewall to the clutch lever and the starter | 12 and 14 mm |
| Shelf to the transaxle | 20 mm; the back seat's cushion reaches down to 13 mm from it |
| Wheel tubs to the axle's bearing housings, at rest and with the wheels 5 cm up | 25 and 14 mm |
| Lid to the body, opened 62 degrees | 10 mm away from the hinges; its sheet metal touches nothing from 2 to 70 degrees |
| A 145 mm wide rear tire to the tub, behind the fender lip | 9 mm |
| Lowest part, the exhaust, to the ground | 170 mm |
| Tailpipe's end to the back of the bumper | 81 mm ahead of it |

The game's own tire is 225 mm wide and there are only about 196 mm between the tub and the fender lip, so the car has a narrower wheel and tire of its own (below). 
Front wheels (`review/wheels.png`, on the game's steel wheel and tire, narrowed): 600 mm from the middle like the back ones, in wells of their own (`front_wells()` in `tools/syrena_bay.py`). The game mounts the wheels and draws the front axle on its under-car screen, so neither is in the model. The game turns a wheel about its own middle. Turned up to 32 degrees either way, a 145 mm tire clears the car by 24 mm or more, and by 2 mm with the wheel also 5 cm up. The footwell's side trim and the parcel shelf's front end were cut back for it.

Underbody (`tools/syrena_under.py`, `review/underbody.png`): the drawing shows only the floor pan's bottom line, about 2 cm under the sills, so the rest follows the Beetle, whose engine and transaxle it carries. It has a floor pan with beads and a tunnel plate, the sills' undersides, the front trunk's floor, a cover over the transaxle, splash panels behind the back wheels, and the back of the frame: the torsion bars' tube and the two horns the transaxle hangs in. The lowest point of the floor is 130 mm off the ground. The transaxle's strap and mounts touch the frame, where they bolt on; nothing else does. The back tubs have a pocket each for the shock absorbers, with 21 mm to spare round a 56 mm shock on the Beetle's mounting points. The game draws the axles, springs and shocks itself.

Wheels (`review/hubcaps-plates.png`): a 15x4 steel wheel under the car's own cover (`tools/make_wheels.py syrena`, the cover in `tools/syrena_cover.py`) and a 145 mm tire, 651 mm across like the game's (`tools/make_tires.py 145/93R15 --rim-width 4 --chord 0.6`). The cover follows photos 09 and 10 and the closeups on syrenasport.eu: a bright outer ring, 23 webs (counted in two photos of the real car), a stepped dome, and a three-eared spinner round a black center with the FSO badge. The ring of small slots is from the 1961 drawing; the photos don't settle it. With this tire the front wheels clear the car by 23 mm or more up to 32 degrees of steering, and by 5 mm with the wheel also 5 cm up. The back tire has 16 mm at rest and 5 mm with the wheel 3 cm up, and just touches the top of its tub at 5 cm.

Plates (`PLATES` in `tools/syrena_to_glb.py`): US ones, 12 x 6 inches, where the real car wore its W-303 PR. The back one is on the panel between the trunk lid and the bumper. The front one hangs off the lower lip of the grille opening, and covers more of the grille than the real one because US plates are taller. The model has the metal backs and mounts, and the game's own plates go on them through the car file's `plates`: front at (0, 0.361, 1.946) facing (0, 0.1, 0.995), rear at (0, 0.478, -1.8655) facing (0, 0, -1).

Textures (`tools/syrena_cloth.py`, `review/textures.png`): carpet, artificial suede, the headliner and the undercoat are drawn from numbers, 17 to 24 cm to a repeat, in the colors of `MATERIALS`. They lie flat along the car's axes. Paint, chrome and plastic are plain. The drawing says only "ivory headliner"; the perforated vinyl was chosen, as in the Beetle. The game's import setting is `embedded_image_handling=2`, since 3 makes no mipmaps and the headliner's holes shimmer.

Two versions, both from `tools/syrena_to_glb.py`: the full one is in `full/`, out of the game's sight, and the game's is `assets/cars/syrena-sport-1960.glb` (`--game`). `tools/syrena_light.py` makes the game's: each piece is collapsed until some point of it would sit 0.8 mm off the full one, and keeps the full one's shading, with one vertex for corners that are shaded alike. The black suede also keeps its points where its shading would change (`KEPT`), or the seats' sides come out in facets. The wheel and tire are coarser exports of the same designs.

| Triangles | Full | Game |
|---|---|---|
| Car | 199,920 | 52,603 |
| Wheel with its cover, each | 87,896 | 24,300 |
| Tire, each | 73,602 | 12,524 |
| Engine, in `resources/engines/engine-vw-1600-pancake.sc` | 141,466 | 95,434 |
| Transaxle, in `resources/engines/vw-transaxle-short.sc` | 91,318 | 50,879 |

In the game it is the "Syrena Sport replica" and the newspaper calls it VW based (`review/in-game.png`).

## The real car

- One was built, at FSO in Warsaw, and shown on 1 May 1960. It was destroyed in the 1970s.
- Red with a gloss black roof. It was designed as a convertible, but the roof was fixed on because the floor was not stiff enough.
- S-16 engine: air-cooled four-stroke flat twin, 698 cc, about 35 hp, ahead of the front axle, with Junak motorcycle cylinders and heads and Panhard Dyna Z carburetor and ignition.
- Front-wheel drive, four-speed with a floor shift, 2+2 seats, about 110 km/h.

## Decisions (2026-12-30)

- It is a kit car, a rebuilt Syrena Sport, since the one prototype was destroyed, so some liberties can be taken.
- The real car's roof was fixed. Here it is a hardtop in gloss black that comes off, and the rear window goes with it. The windshield stays, with a chrome top rail and corner caps, a chrome molding runs round the edge the hardtop sits on, and the door windows roll down. `review/open.png` shows the model open and `review/open-in-game.png` the game, where the garage takes it off and puts it back on.
- It runs a VW 1600 in the back, as many kit cars did, on the Beetle's transaxle. A small-block Ford up front was tried first and its air cleaner stood 10 cm out of the hood. Only VW engines fit it. The prototype's flat twin and front-wheel drive are not going to be made.
- The engine has the Type 3's flat cooling, since the Beetle's shroud is 5 to 8 cm too tall for the trunk lid, and dual Kadrons (`reference/parts/vw-1600/notes.md`, "The flat cooling").

## Links

- https://en.wikipedia.org/wiki/FSO_Syrena_Sport
- https://pl.wikipedia.org/wiki/Syrena_Sport
- https://commons.wikimedia.org/wiki/Category:FSO_Syrena_Sport (see `photos/photos.md`)
- https://www.youtube.com/watch?v=lb_vicrMYI8 (TVP film of the original car)
- https://web.archive.org/web/20130920085835/http://www.syrenasport.eu/gallery_1.html (the 1961 drawing, dash, engine and rear photos; `gallery_2.html` has more photos, 3 to 5 have renders of a rebuilt model)
- http://www.powrotlegendy.pl/sladami-syreny-sport/sensacyjne-odkrycie-ujawniamy-zaginione-fotografie-syreny-sport,27/ (gone, 404)
