# Track maker

The track maker draws race courses and takes them for a test drive. It is a developer tool for now: open it by typing `trackmaker` at the main menu's ~ prompt. Players will get it later.

It reads and writes `.trk` files, described in [track-format.md](track-format.md). The 3D road, hills, rails, bridges, jumps and scenery are all built by the game from the file, so what you see on a test drive is what a race on that file would look like.

## The screen

| Part | What it does |
| --- | --- |
| Map | The course from above, as the driver sees it: ahead from the start (+Y) is up and the driver's right (-X) is on the right. Roads are drawn at their width and colored by type. The start is green with an arrow, the finish red, sharp nodes are squares, and heights and banks show beside the nodes ("L up 25°" is a bank with the left edge up). |
| Height strip | Each node's height along the course, start on the left. Drag a node up or down to set its height, in 0.1 m steps. The game rounds the grade through nodes that aren't sharp, so the real road is smoother than the strip's straight lines. |
| Side panel | The file, the track's name, style and jumps, the tool, the selected node and the road leaving it, the scenery kind, and what the game's loader says about the course. |

## Loops and laps

Tick "Loop (the finish is the start)" for a track you drive laps on, and set the laps below it. The road from the last node back to the start becomes part of the course: it is drawn as a road, clicking it splits it, and selecting the last node edits it as "Road to the next node". The start gets a red ring as the finish line too. The length shown is one lap, and the height strip ends on the start again.

The road back to the start can come in at any angle. The race rounds that corner off behind the line, so the road is already on the start straight when it crosses it. Unticking Loop takes the road back to the start away again.

## Banking

Bank, under Sharp in the selected node's fields, leans the road across at that node, up to 45° either way, on any style. Above 0 the left edge is up, for a bend to the right; below 0 the right edge is up. The line under it says which edge is up and whether that leans into the node's bend or out of it (off-camber). The bank holds all round the node's corner and eases to the next node's over the straight between, so give a straight's middle node a bank of 0 if the straight should be flat. Tick "Auto bank" under the track's style to bank every corner by how tight it is instead (up to 30°, for 108 km/h); the Bank fields then show what each corner gets and can't be edited, and unticking it brings back the banks they had. How the game builds and drives a banked road is in [track-format.md](track-format.md#banking).

## Aqueduct sides

On an Aqueduct track, Left side and Right side, under Bank, set how high each side of the channel stands at the node, from Street Rod 2's 1.5 m up to 8 m. The floor stays flat and as wide. A higher side curves up from the floor into a wider bowl, about 6 m across for a 5 m side, and a car can ride up it round a corner as on a banked one. Raise the outside of a corner: the left for a bend to the right. The sides hold all round the node's corner and ease to the next node's over the straight between, as a bank does, and the map shows a node's sides once either is set. How they are built and driven is in [track-format.md](track-format.md#raised-aqueduct-sides).

The same fields are a Mulholland track's hillsides and drops, so changing the style carries the heights over: a hillside becomes a side as high (up to 8 m), and a drop leaves Street Rod 2's side.

## Sky

Sky, under Laps, picks the photographed sky over the course in races and test drives. A sky whose file isn't in the game yet says "file missing: day sky" and races under the day sky until it is added. The track keeps the choice either way, so adding the file later is enough. The skies, and how to add one, are in [ground-textures.md](ground-textures.md#skies).

## Ground

The Ground tool, beside Road and Scenery, paints the ground's height anywhere on the map, not only beside the road: a mountain for a hill climb, ridges either side of a holler, a hollow to cross on an embankment. Hold the left button and the brush works on the ground under it for as long as it is held, most in its middle and fading to nothing at its rim. Each stroke is one undo step.

| Brush | What it does |
| --- | --- |
| Raise, Lower | Lifts or sinks the ground, up to 8 m a second in the middle at full strength. |
| Smooth | Evens out painted ground. It leaves unpainted ground alone. |
| Flatten | Brings the ground to Height. Ctrl+click on the map picks the ground's height there and switches to Flatten. |
| Erase | Clears the paint, back to the style's own ground. |

Size is the brush's radius and Strength how fast it works. Ground that has never been painted starts from the road's height nearby (on the Aqueduct, the top of its sides), so new paint meets what the style already builds there. The painted ground shows on the map shaded as if lit from the top left, colored by height from green through tan and brown to grey and white, with a contour line every 5 m. Under the brush the map shows the ground's height, or says it isn't painted. The height strip shows the painted ground under the road's middle as a brown line.

"Road follows ground" sets every node that stands on painted ground to the ground's height there. Paint the land first, draw the road over it, and press it: the road then runs on the ground, and the game cuts and fills the ground beside it to meet the road wherever the two still differ. Raising or lowering a node afterwards is fine; the ground is cut down to it or built up under it.

Cars can drive off the road onto painted ground. Uphill slows them and downhill speeds them up, and ground steeper than about 37° can't be climbed: a car runs up it as far as its speed carries it, wheels spinning, and slides back. Ground steeper than about 50° is a cliff and stops a car like a wall. Where it is painted, Mulholland's hillside walls and the Aqueduct's walls are left out. Barriers to keep cars on the course where that matters aren't built yet. What the file holds and how the game builds and drives it is in [track-format.md](track-format.md#painted-ground).

## Scenery

The Scenery tool places the kind picked under Scenery wherever the map is clicked, and drags placed things about. A selected one shows its kind and place, and changing the kind changes it.

Kinds come in sets, picked under Set. Classic is the scenery the game draws itself (trees, signs, rocks, road marks, dumpsters, grass). The other sets are models from Leartes' Stylescape kit:

| Set | What's in it |
| --- | --- |
| Grassland | Oaks, bushes, bulrushes, flowers (pink, red, white), grass clumps, rocks, low cliffs, stumps, water lilies |
| Forest | Maples, forest bushes and plants, mossy rocks and scattered stones, fallen logs, branches, leaf litter, grass |
| Alpine | Pines, pine shrubs, dead pines, fallen pines, ferns, clover, mossy grass, needle piles, pine cones |
| Alpine, snowy | The alpine trees, rocks and logs with snow on them |
| Desert | Saguaro cacti, canyon rocks, cliffs, buttes, mesas and an arch, a dead tree, desert bushes and grass, animal skulls |
| Tropical | Palms, tropical trees, banana plants, palm plants, granite rocks, driftwood, dead palm fronds, coconuts, underbrush |
| Paths and fences | Cobblestone paths and broken pieces of them, loose cobbles, stone fence walls and posts |
| Backdrop | Hot air balloons, each with its basket hanging under it, a basket on its own, and the kit's islands, hundreds of meters across |

Every model kind works on every style of track, circuits included. Trees (2 m and taller), rocks, stumps, logs, cacti, cliffs, fences and the like are solid: a car stops against them, and a rival steers round any that reach the road. A tree snaps like the Classic ones when it's hit hard enough, leaving a stump and falling as a log that stops cars. The taller it is, the harder the hit it takes, on the Classic trees' scale: up to 3.5 m it snaps at 5 m/s (11 mph) like the bare tree, at 5.5 m at 9 m/s like the tree, and from 7.5 m at 16 m/s (36 mph) like the big tree. Dead trees snap at 5 m/s whatever their size. Plants, grass, flowers and things lying flat are driven through.

A hot air balloon hangs at its Elevation, in meters over the ground where it's put, from 0 (its basket on the ground) to 1000. With a balloon picked, Elevation sets how high the next one goes, and with one selected it lifts that one. Only the balloons have it. A balloon whose basket is more than 2.5 m up is no matter to rivals.

Grass and every model kind turn. With one picked, Rotation sets the turn the next one is placed with, in degrees counterclockwise seen from above, and with one selected it turns that one. Tick "Random rotation when placed" and each new one gets a turn of its own instead, so a patch of them doesn't look stamped out. The map draws each one's turn as a short line from its dot. The Classic kinds other than grass don't turn, and the Rotation field only shows for kinds that do.

## Mouse and keys

| Input | Road tool | Scenery tool | Ground tool |
| --- | --- | --- | --- |
| Left click on empty ground | Adds a node at the finish end | Places the chosen kind | Paints with the brush while held |
| Left click on a road | Splits it there with a new node | — | Paints with the brush while held |
| Left drag | Moves a node | Moves a placed thing | Paints along the way |
| Ctrl+left click | — | — | Picks the ground's height for Flatten |
| Right or middle drag | Moves the map | Moves the map | Moves the map |
| Wheel | Zooms at the pointer | Zooms at the pointer | Zooms at the pointer |
| Delete or Backspace | Deletes the selected node | Deletes the selected thing | — |

| Key | What it does |
| --- | --- |
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | Undo and redo, up to 200 steps |
| Ctrl+S, Ctrl+Shift+S | Save, save as |
| F | Fit the whole course on the map |
| F5 | Test drive |
| Esc | Back to the main menu (asks first if there are unsaved changes) |

"Snap to 5 m" puts new and dragged nodes and scenery on a 5 m grid.

## Rules it keeps

- The course is one chain of nodes from the start to the finish. The first node is the start and the last is the finish, or on a loop the start is both; their `type` is written on save.
- The start stays at 0, 0 and the second node stays on the +Y axis, because the race scene puts the cars at the origin facing +Y. The start can't be dragged or deleted, and node 2 only slides ahead.
- A new node at the finish end copies the last road's width, type and surface, and the last node's height and mountain sides. A node that splits a road copies that road and takes a height between its neighbors.
- Fields left at their defaults are left out of the file: height 0, not sharp, width 8, regular road, regular surface.
- Scenery only shows on `street`, `mountain` and `aqueduct` tracks, as in the game, apart from dumpsters and grass, which show on every style. The maker warns when a circuit has any other kind.

## Files

| Where | What |
| --- | --- |
| `user://tracks/` | Where Open and Save start. Under `~/.local/share/godot/app_userdata/Street Rod 3/tracks/` on Linux. |
| `assets/tracks/` | The game's own tracks. "Open game track..." starts here, and only shows when the game runs from the project rather than an exported build. Save writes straight back to the file, so the change shows in git. |
| `user://track_maker_test.trk` | The course as it was sent on the last test drive. |

Opening a file reads it along its race path. The painted ground comes back as it was saved, to the centimeter. Fields the maker doesn't edit are kept and written back in place: node ids, `pois`, `buildings`, `left_out`, a closing road from the finish back to the start, and extra scenery fields such as `to`. Nodes and roads off the race path are left out, with a warning.

Files are written in the layout the bake tools use (`tools/make_sr2_courses.py`, `tools/make_street_drag.py`): one line for each node, road, and piece of scenery. Measurements keep a decimal point (`8.0`), ids are whole numbers, and other numbers are written exactly as read. Saving a game track without editing it leaves the course the same. The Mulholland files come back byte for byte. The Aqueduct and street drag change only `0` to `0.0` in a few places, and `track1.trk` and `stunt.trk`, which are laid out one field to a line, change layout the first time they are saved. `tests/track_maker_test.gd` checks this for every track.

## Test drive

F5 or "Test drive" checks the course, writes it to `user://track_maker_test.trk`, and starts the real race scene on it, with your current car and driving settings. At the main menu that is the stock Corvette, since no game is loaded.

- There is no rival. It is moved out of the way and switched off.
- The lights count down as in a race.
- Nothing is kept: no fuel is burned, nothing wears, a blown engine stays in, a wreck doesn't total the car, and no tires blow.
- Crossing the finish shows the time; on a loop of more than one lap it shows the lap ("Lap 2 of 3") while driving and the best lap at the end. A wreck or a blown engine ends the drive. Either way a click goes back to the maker.
- The pause menu's "Back to track maker" leaves straight away.
- The maker comes back as it was, with its undo history, view and selection.

A course with errors can't be test-driven; the panel lists what to fix.

## Code

| File | What it holds |
| --- | --- |
| `scripts/track_maker.gd`, `scenes/track_maker.tscn` | The screen, files, undo, and the test drive |
| `scripts/track_maker_doc.gd` | The course: reading, writing, editing, and checking it |
| `scripts/track_maker_map.gd` | The top-down map |
| `scripts/track_maker_profile.gd` | The height strip |
| `scripts/track_terrain.gd` | The painted ground: its grid, the brushes, and its place in the file |
| `GameState.begin_test_drive()`, `end_test_drive()`, `RACE_TEST` | The test drive race type |
| `race.gd`, `_test_drive` | What a test drive does differently in the race |

Not built yet: rivals on made tracks (loops included), a menu entry for players, a 3D preview while editing, and drawing a curve that becomes nodes. See [todo.md](todo.md).
