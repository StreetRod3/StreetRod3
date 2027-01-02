# The Commander's transmissions

The 1953 Commander (the catalog's 4H) came with a three-speed manual shifted on the steering column, the same with overdrive, or the Automatic Drive.

## The three-speed

`python3 tools/make_stude_trans.py` builds it with its clutch housing: `transmission-studebaker-3speed`. It is drawn in the frame of the engines from `tools/make_stude.py`, so the two files go together with nothing to move. Compared with the catalog's drawings from their own angles in `renders/vs-plates.png`, and on the 232 in `renders/on-the-232.png`.

No dimensions were found for it, so they come from the catalog:

| Part | Where its size is from |
| --- | --- |
| Case, length and width | Page 145 (`plates/plate-0700-case-top-view.png`) has the case from above, and the serial number's pad both on it and at actual size: one inch of the drawing is 6.7 of the case. The Commander's is 7.9 in long and 7.2 in wide, and its shift bosses stand out another inch |
| Case, heights and screws | Plate 07-1, solved as a parallel projection. It gives a front bearing of 2.85 in, and the real one is 2.83 in. The plate shows one case for all models, with the Champion's four-screw cover, so the Commander's is scaled up from it and given its own six-screw cover |
| Clutch housing | Plate 01-5, solved the same way from the bolts it shares with the block. 6.7 in deep; its back 7.5 in wide and 5.8 in high. The slot on top came out on the model's own surface at the drawn height |
| Shafts, screws | The catalog's list: 7/16 in screws to the housing, 3/8 in to the block and on the rear flange, a 3/4-16 nut on the output |
| Input shaft | 1 1/8 in with 10 splines, as all the cars' T-86s |

Estimates: the lengths of the levers, the rear flange and yoke beyond what plate 07-1 shows, the speedometer's take-off, and the plugs on the right side.

The flange is a little fuller at the left than on the plate. The game's starter stands 7 in from the crank, and the plate has its hole nearer 6.3 in.

The housing is painted with the engine, as the 1955 advertisements have it. The gearbox is left as bare iron; no color photo of one from 1953 was found.

## The mount, and the frame

The catalog bolts the rear mount, a rubber in a cage, to the clutch housing, and a frame member holds it. The factory photo of a V8 has its rear mounts where the housing meets the gearbox, about 15 in behind the front ones. The Starliner's frame was drawn off plate 15-2, which puts the member 27 in behind the front one, under the back of the gearbox, where the rear shift lever runs into it. The engine's place is from photos, so the plate's spacing must be the artist's, and the car's member is at z 41.8 now, under the housing's pad. The mount is catalog parts 0101-35 and 0101-47: the rubber is held up to the pad by two screws, and its cage, arched over the member with two square holes on top for them, is bolted to the member by its feet. No size is given for either. It is as tall as the room there is, 3.6 in, and it stands level though the engine leans 8.8 degrees.

The front length of the driveshaft was drawn to a slip joint 28 in behind the engine, before there was a gearbox. It ends at the gearbox's yoke now.

The ratios in the game, 2.80 and 1.69, are those of the T-86 that Jeep used. Studebaker's own were not found.

## The Automatic Drive

Borg-Warner's (Detroit Gear's) DG-200, built by `python3 tools/make_stude_auto.py` with its converter housing: `transmission-studebaker-automatic`. It is in the same frame as the three-speed. The left side is set beside the shop manual's picture in `renders/automatic-vs-manual.png`, all sides are in `renders/automatic.png`, and it is on the 232 in `renders/automatic-on-the-232.png`. In the game it is `gb_stude_auto`, in `renders/automatic-in-game.png`.

| Part | Where its size is from |
| --- | --- |
| Lengths, heights, the converter's shape | The section (`plates/automatic-1954-55-sectional.png`, and `service-manual/dg6.jpg`), scaled by the housing's flange, which is the engine's own. The housing is 7.8 in deep, the case 9.5 in, the extension 3.9 in, and the driveshaft's joint is 23 in behind the engine, against 19 in for the three-speed |
| Left side | The manual's picture of a DG-200 (`service-manual/dg7.jpg`): the reverse servo's cover, the filler, the maker's plate, the adjusters, the selector, the speedometer's drive |
| Right side, back, underneath | Photos of a DG-250, the model that followed (`photos/automatic/`). Plates 08-1 to 08-4 show the same castings on the Studebaker's |
| Converter housing and its cover | The catalog's page for it (`plates/plate-0230-converter.png`): housing 0230-1B and the 1953 V8's cover, 0230-5D. The cover has one chute; the louvers are on the earlier cars' covers |
| Front plate, mounts | The catalog, group 0101 |

Estimates: how far the covers stand out to the sides, which no source shows square on; the chute's depth; the lettering on the maker's plate, which is only bars; and the pedestals under the mounts. The catalog has two rubbers with this transmission, one each side of the housing, in place of the three-speed's one. It lists a left and a right cage for them but does not draw either, so they are plain steel hats, as tall as the room between the housing's flats and the raised ends of the frame member.

In the car it clears the floor and the frame by an inch or more, and the frame member by 1.2 in. It is longer than the three-speed, so the front driveshaft is 3.6 in shorter with it: the game draws the three-speed's drawn in by that much.

The ratios, 2.3 in low and 1.4 in intermediate, are the shop manual's (`service-manual/dg17.jpg` and `dg19.jpg`). The real one starts in intermediate unless low is picked by hand, and its converter adds up to about 2 to 1; the game's automatics go through all their gears and have no such gain, so it starts in low there.

The case is left as iron and the housing painted with the engine, like the three-speed's; the manual's pictures are black and white, and the DG-250 was repainted.
