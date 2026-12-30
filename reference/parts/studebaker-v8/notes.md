# Studebaker V8 (232, 259, 289 and the R4's 304.5)

The first one to be built is the R4: the 289 bored out to 304.5 cubic inches, with two four-barrels and no supercharger. The links are in `source.md`. Everything here is used for shapes and dimensions only; nothing of it goes into the game.

## Dimensions

| What | Inches | From |
| --- | --- | --- |
| Crank to deck | 10.060 to 10.065 | `Studebaker-V8-blueprint.pdf` |
| Bore spacing | 4.500 | Blueprint sheet and `data/service-bulletin-sb-201-page-1.png` |
| Crank to camshaft | 4.6287 | Blueprint sheet |
| Bore and stroke, 232 | 3.375 by 3.250 | Blueprint sheet |
| Bore and stroke, 259 | 3.5625 by 3.250 | Blueprint sheet |
| Bore and stroke, 289 | 3.5625 by 3.625 | Blueprint sheet |
| Bore and stroke, R3 and R4 | 3 21/32 by 3.625 | Service bulletin |
| Connecting rod | 6.625 | Blueprint sheet and service bulletin |
| Valves, R3 and R4 | 1 7/8 intake, 1 5/8 exhaust, 5 5/32 long | `data/service-bulletin-sb-201-page-2.png` |
| R4's carburetors | Two Carter AFBs, 1 9/16 primaries and 1 11/16 secondaries | Service bulletin, page 2 |

Cylinders 1, 3, 5 and 7 are on the left bank and 2, 4, 6 and 8 on the right, front to rear, and they fire 1-8-4-3-6-5-7-2. All sizes share the deck height and bore spacing. No source gives the heads' outside dimensions; they are to be scaled from the photos by the bore spacing.

## Power

`data/1964-horsepower-letter.jpg` has Studebaker's figures for 1964: 259, 180 hp at 4,500 rpm; 289, 210 with a two-barrel and 225 with a four-barrel, at 4,500; R1, 240 at 5,000; R2, 289 at 4,800; R3, 335 at 5,350; R4, 280 at 5,000.

## How the R4 looked

- **Color.** The 1964 Avanti article gives the R3 and R4 a red block, heads and pan and a chrome valve lifter cover. The engine roster says R4s changed to blue at a date not known, and `engines/r4-blue-r3-red.jpg` shows a blue one. The model is red.
- **Air cleaner.** One round polished cleaner over both carburetors (`r4-intake/with-air-cleaner.jpg`, `engines/r3-r4-crated.jpg`). The two chrome ones in `Studebaker-1964-R4engines008m.jpg` are not the original.
- **Intake.** Aluminum, part number 1555811 as far as the casting can be read, the firing order cast on it. Each side has three flanges: a pair of ports at each end and the heat crossover in the middle.
- **Exhaust.** Cast manifolds with three flanges, the middle two cylinders sharing one, into a two-bolt outlet straight down (`801092.jpg`, `manifolds/r3-pair-and-pipes.jpg`). The middle port has its own square duct down the outside to the outlet, and on the head's side the two arms meet in a V under it. The silver in the photos is a restorer's Cerakote; the model is bare cast iron.

## The model

`python3 tools/make_stude.py` builds the R4, one block and pair of heads that also suit the 232, 259 and 289. The two carburetors are a part of their own, `carb-afb` (`python3 tools/afb.py`), the four-barrel the 383 and 440 wedges and the Ford FE already have, so any intake with a pad for it can take one; `carb_places()` in `make_stude.py` has where the two stand. The renders beside the photos are in `renders/`.

| Part | Where its numbers are from |
| --- | --- |
| Deck, head bolts, pushrod holes | `heads/r3-head-gasket.jpg`, scaled by the bore spacing. The 18 bolts are six round each bore, and the pushrods' holes fall on a 45 degree line from the camshaft, as the blueprint sheet's camshaft height says they should |
| Heads | The same gasket, `heads/r3-chambers.jpg` and `heads/r3-pair-end.jpg`. The cover's rail is 3.5625 in off the deck and the bolts' bosses 2.875 in, from a search excerpt of a Studebaker Drivers Club thread that could not be opened to check |
| Intake's ports, flanges and bolts | `heads/r3-intake-gasket.jpg` |
| Intake's runners, pads and bosses | By eye from the photos in `r4-intake/`. The lettering is left off, and the primaries' and secondaries' bores are the same size |
| Exhaust manifolds | Scaled from the three `rare-studebaker-avanti-...-glacier-silver` photos, the outlet's flange from `801092.jpg`; compared in `renders/manifolds-vs-photos.png`. Both castings in `801092.jpg` have their outlet lugs the same way around, so the model uses one casting on both sides. How far they stand out from the head is an estimate, and the flanges' bolt holes are left out |
| Water manifold, gear cover, pulleys, fan, fuel pump, oil filter and filler tube | By eye from `engines/` and the two photos of cars |
| Which bank is ahead | The left, by the numbering; how far, 0.98 in, is an estimate from the width of two rods |
| Fuel pump's boss on the gear cover | A guess: no photo shows how the pump is mounted |
| Pan, starter, bellhousing flange, valve covers' section, alternator's place | By eye. The covers' two bolts and two caps are placed from photos taken at an angle |

There is no ignition coil: none of the photos shows where the R4's was. The rocker gear under the covers is still to be made, as `tools/valve_gear.py` does for the other engines.
