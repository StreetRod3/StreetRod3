# Street Rod 3

A single-player garage and street-racing game built with Godot 4.6. Buy parts, paint the car, then race a rival on a quarter-mile drag strip, a road course, or Street Rod 2's street drag, Mulholland drive, and Aqueduct race.

**Play in the browser:** [https://streetrod3.github.io/StreetRod3/](https://streetrod3.github.io/StreetRod3/)

Pushes to `main` export a Web build and deploy it with GitHub Pages on [StreetRod3/StreetRod3](https://github.com/StreetRod3/StreetRod3).

## Play

| Action | Keyboard |
| --- | --- |
| Throttle | W or Up |
| Brake | S or Down |
| Steer | A/D or Left/Right |
| Shift | , / . |
| Neutral | , from first gear (or drive); the engine revs free on the gas |
| Reverse | , from neutral with the car stopped |
| Look left / right | Q / E, held, about 80° |
| Look far left / right | Z / C, held, about 165° |
| Hand brake | Space |
| Clutch | Shift, with Automatic clutch off in the settings |
| Camera | F1 far, F2 close, F3 inside, F4 bumper |
| Pause | Esc |
| Burnout | W and S with the car stopped in gear, steering to swing the back round |

These can be changed under Controls in the settings. On a phone or a narrow window, on-screen pedals and a steering wheel replace the keyboard hint.

Gamepads work with no setup, and steering wheels, pedals, and shifters can be set up in the settings. See [docs/controls.md](docs/controls.md) for all of it.

New Game asks for your name on a driver's license, then starts you in the garage with cash, a basic car, and an automatic 3-speed. 

You can click the newspaper to buy parts, and the garage doors to pick a go free roam the city. You can also click the map on the wall to fast travel to the different locations.

Parts wear as you race, and can impact your performance. For instance, tires worn right down blow out in the next race, pulling the car hard to that side until it leaves the road or crashes, which loses the race. 

The spare-parts list shows each one's condition and has a Sell button: a buyer makes an offer you can accept or turn down for another. 

Click low on the car between the wheels (or press T) to get under it and change the transmission: back both bellhousing bolts out to drop the gearbox, select a spare, and tighten the bolts before driving out.

Click the engine compartment (or press H) to work under the hood: back the bolts out of a part to lift it off, use Parts to put in a spare engine, camshaft (the heads have to be off to reach it), cylinder heads, intake, carburetor, distributor, or air cleaner, and tighten every bolt and put the plug wires on before the engine will run. Tune there brings up a timing light on the balancer; advance or retard the distributor until the mark lines up with the red pointer and the idle runs smooth.

Click the creeper on the floor beside the car (or press U) to roll under it and change the exhaust manifolds, the exhaust, the mufflers, and the rear end: click a part to swap in a spare, take a muffler off to leave its pipe open, or take the exhaust off for open headers. A dual exhaust has a muffler on each side, and the two can differ. A shorter rear end pulls harder in every gear but tops out lower. The springs and shocks are changed there too. Stiffer springs lean less and hold the road better, but they want better shocks to go with them, and worn ones make a car wallow. 

Buy tires in the newspaper. To change them, take the wheels off the car from the wheel list, click the tire machine against the front wall (or press T), pick the wheels, and pick the tires. The old tires go to spare parts, and the wheels stay in spare parts until you put them back on the car. Tires do most for how the car holds and pulls. Wheels (click the jack or press W) can be changed or taken off, tires and all.They change the look, and a lighter set like the magnesium wheels adds a little pull.

At the Drive In, rivals turn up one at a time: beat the newest and the next arrives in a faster car. 

In a race, crashes add up. Barriers and the other car both do damage by how suddenly they change your speed, so a heavy car takes less from a light one. Damage cuts your power and wears your parts, and enough of it totals the car, yours or your rival's. Total your rival and you win the race and the money, but not the pink slips.

## Run locally

Install [Git LFS](https://git-lfs.com) and run `git lfs install` before you clone, because most of the models and the music are stored in it. Then install [Godot 4.6.1](https://godotengine.org/download) (standard build, not .NET), open this folder, and press F5. The main scene is `scenes/main_menu.tscn`.

Setup, Web export, and save-file locations are in [docs/setup.md](docs/setup.md). Architecture and the track file format are in [docs/architecture.md](docs/architecture.md) and [docs/track-format.md](docs/track-format.md). The developers' track maker, opened with `trackmaker` at the main menu's ~ prompt, is in [docs/track-maker.md](docs/track-maker.md). The ground and road textures and the day sky, with the settings for tuning them such as the dirt's tint and darkness, are in [docs/ground-textures.md](docs/ground-textures.md). The tool that remakes a car's texture as pixel art, `tools/pixelize.py`, is in [docs/pixelize.md](docs/pixelize.md). Known bugs are in [docs/bugs.md](docs/bugs.md). The planned cars, every car from Street Rod, Street Rod SE, and Street Rod 2 with those already in the game checked off, are in [docs/planned-cars.md](docs/planned-cars.md). This project's own work is under the [MIT License](LICENSE). Credits for others' work in the game, with their licenses, are in [CREDITS.md](CREDITS.md).
