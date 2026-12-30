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
- **Exhaust.** Cast manifolds with three flanges, the middle two cylinders sharing one, into a two-bolt outlet straight down (`801092.jpg`, `manifolds/r3-pair-and-pipes.jpg`).
