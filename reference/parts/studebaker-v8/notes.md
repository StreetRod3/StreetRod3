# Studebaker V8 (232, 259, 289 and the R4's 304.5)

The first one to be built is the R4: the 289 bored out to 304.5 cubic inches, with two four-barrels and no supercharger. The second is a plain 289 with one four-barrel, the third the 232 of 1951. The links are in `source.md`. Everything here is used for shapes and dimensions only; nothing of it goes into the game.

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
| Valve covers | The section is off `rocker-gear/1956-manual-section.jpg`. The bands are over the four rocker stands, the nuts on the outer two and the caps midway between, as the photos of the R3 and R4 cars show |
| Rocker gear | Heights and places across the head off `rocker-gear/section-squared-inch-grid.png`, the manual's section turned square to the bank and scaled by the two rows of head bolts; the cover's rail comes out 3.50 in off the deck on it against the 3.56 in used. The rocker's widths and its 1.5 to 1 arms are off the 1550613 plan in `rocker-gear/rocker-plans.jpg`, the head's floor by eye from `heads/r3-intake-side.jpg` and `heads/r3-pair-above.jpg` |
| Pan, starter, bellhousing flange, alternator's place | By eye |

There is no ignition coil: none of the photos shows where the R4's was.

### The plain 289

`python3 tools/make_stude.py --engine 289` dresses the same block, heads, rocker gear and front as the four-barrel 289 of the 1963 and 1964 Lark and Hawk (225 hp): `engine-studebaker-289`. One Carter AFB, `carb-afb`, stands on it. The renders are `renders/289-vs-photos.png` and `renders/289-both-sides.png`.

| Part | Where it is from |
| --- | --- |
| Color | Black all over. No factory paint sheet was found. A search excerpt of an Avanti Owners Association post has the 1963 and 1964 259 and 289 painted black, gear cover and all, and another post says the gear covers were left bare; neither could be opened to check. The black covers, fan and air cleaner are in `Studebaker-V8-image.jpg`, whose block is a light color |
| Valve covers | The R4's stamping, painted. `289/service-letter-s-984-valve-covers.jpg` gives cars from 1960 on two studs a cover instead of the four in `Studebaker-V8-image.jpg` |
| Filler caps | One on each cover: a forum post in `289/iron-intake-and-late-valley-cover.jpg` says so of the late covers, and `289/1964-gt-hawk-engine-bay.jpg` shows the left one at the front. The right one at the back is an inference from one stamping doing for both sides. There is no separate filler tube |
| Intake | Plan off `289/iron-intakes-turning-wheels-1998-07-p24.jpg`, scaled by the end bolts, 12.6 in apart. The four-barrel pad stands 13.1 in over the crank: `a-283-crop-horz-crop.jpg` scales to that, and `289/1964-289-outside-dimensions.jpg` puts the filler tubes' tops 1.5 in higher. The slot for the choke's heat and the cast letters are left off |
| Exhaust manifolds | Worked out from `Studebaker-V8-image.jpg`, which looks at them about 53 degrees off square, so the arms' lines are good to a quarter inch or so |
| Air cleaner | Size and shape off the same photo; its label is left off |
| Fan | Four blades and no clutch, off the same photo. The GT Hawk's is orange |
| Crankcase vent | From the valley cover's back to the carburetor's base, routed as in `289/1963-crankcase-vent.jpg`. The fittings are simplified: the drawing has a canister on the valley cover, a steel valve partway up, an elbow over it and a clamp at the carburetor |
| Distributor | The R4's with a vacuum advance added, by eye |

The files in `289/` are from [Bob Johnstone's Studebaker site](https://studebaker-info.org/); the intakes are on page 24 of the July 1998 *Turning Wheels*.

### The 232

`python3 tools/make_stude.py --engine 232` dresses the same block, heads and rocker gear as the first of these engines, the 1951 Commander's (120 hp): `engine-studebaker-232`. One Stromberg WW two-barrel, `carb-stromberg-ww` (`../stromberg-ww/`), stands on it. The renders are `renders/232-vs-photos.png` and `renders/232-both-sides.png`.

| Part | Where it is from |
| --- | --- |
| Color | Olive drab, with the fan, pulleys, oil filler and water manifold: a search excerpt of a Studebaker Drivers Club post says so from paint left on an original 1951 block, and could not be opened to check. `a-Studebaker-V8-LF-315.webp` shows a lighter green. The covers are black, as they look in `a-st.webp`, a black and white photo |
| Valve covers | The section off the 1956 manual, smooth outside, with four nuts: `232/1951-valve-cover-bulletin-2.jpg` draws the 1951 cover from below, a brace and a stud hole over each of the four stands, and `a-st.webp` and `a-Studebaker-V8-LF-315.webp` show no bands outside |
| Intake | The 289's casting: the *Turning Wheels* page says two- and four-barrel intakes were one casting machined differently, and its top photo has the two-barrel pad's size and place |
| Exhaust manifolds | Arms nearly level, off `a-st.webp`. The heat valve and its weight under the right one are left off |
| Air cleaner | Oil bath, the can beside the carburetor on the right and a little behind it, with a ring of holes round its bottom, a neck up from the carburetor and the flat duct between them. Off `a-st.webp`, through a camera fitted to the head, cover and manifold bolts: the can comes out 7.5 in across and its lid 22 in over the crank. It is set about an inch farther out than it scales to, to clear the carburetor |
| Generator | Place and size off `a-st.webp` the same way; its cradle and strap by eye |
| Oil filler | At the front of the valley, from `232/parts-book-valley-cover-filler-and-draft-tube.jpg` and the same stand in `Studebaker-V8-image.jpg` |
| Road draft tube | Out of the back of the valley cover, as in the same parts book page, and down behind the right head, where `a-st.webp` shows its lower half. The way between, under the distributor's vacuum unit and round the back of the head, is a guess that clears both |
| Choke's heat tube | Left off. The right half of `a-283-crop-horz-crop.jpg` has one from the choke to the left exhaust manifold, but it does not show how it is fastened there, and the color picture of that side, `a-Studebaker-V8-LF-315.webp`, has none |
| Oil filter | None: the canister was an option, and the spin-on one came with the 1962 block |

`python3 tools/valve_gear.py studebaker --out assets/parts` builds the rocker gear under the covers. The manual is for the 1956 259 and 289; a post on the Avanti Owners Association forum says the R3 and R4 use the same rocker assembly. The head in `rocker-gear/assembled-roller-rockers.jpg` has Chrysler roller rockers fitted, so only its shaft, stands, springs and studs are the Studebaker's.

The files in `rocker-gear/` are from [Bob Johnstone's Studebaker site](https://studebaker-info.org/): four pages of the [1956 shop manual's V8 chapter](https://studebaker-info.org/Tech/MANUALS/StudemanV8/studemanv8.html) (pages 35, 48, 50 and 51), the [rocker plans](https://studebaker-info.org/Tech/Engine/rockers/sdcf1933783mvv.html) and the assembled head.
