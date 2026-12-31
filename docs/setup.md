# Setup

## Requirements

- [Godot 4.6.1](https://godotengine.org/download) standard build (GDScript). The .NET build is not required.
- Git and [Git LFS](https://git-lfs.com), to clone the repo. Most of the game's models and its music are stored in LFS. Without it they come down as small pointer files and the game will not run properly.
- A desktop OpenGL 3 / Vulkan / Metal capable machine for the editor. The game is exported for the Web, Windows, macOS, and Linux.

No language runtime, package install, or `.env` file is required.

## Environment variables

The project reads **no environment variables**.

Local data is created by the game under Godot’s `user://` directory (OS-specific app-data path for the project name `Street Rod 3`):

| File | Format | Contents |
| --- | --- | --- |
| `user://saves/slot_1.json` … `slot_8.json` | JSON, `version` 2 | One save slot each: car, cash, ownership, every car's parts and their condition, the condition of spares on no car (`spare_conditions`), paint, opponents, race type, scene to resume, concentration, and `saved_at` (Unix time) for the slot list |
| `user://settings.cfg` | Godot `ConfigFile` | `display/fullscreen`, `audio/master_db`, `audio/music_enabled`, `game/arcade_drive`, `game/imperial_units` |

Delete those files to reset a profile. They are not in the repository. A `user://savegame.json` from before save slots is moved into slot 1 the first time the slots are listed.

## Get the project

```bash
git lfs install
git clone <repo-url> "Street Rod 3"
cd "Street Rod 3"
```

`git lfs install` is only needed once per machine. Clone rather than downloading a ZIP from GitHub, which can contain the pointer files instead of the real ones.

Open the folder in Godot 4.6 (**Import** or **Open**). The editor imports GLB, PNG, MP3, and OBJ on first load and writes caches under `.godot/` (safe to delete; Godot regenerates them).

Main scene: `res://scenes/main_menu.tscn`.

### If you cloned without LFS

Godot reports `Error importing` and `Failed loading resource` for the models and music, and the game then stops on errors such as `Cannot call method 'instantiate' on a null value`. To confirm it, check the size of `assets/driver/driver_m.glb`: 132 bytes is a pointer file, and the real model is about 1.9 MB.

Getting the real files is not enough on its own, because the failed import wrote `valid=false` into the tracked `.import` files and Godot will not retry them, even with `.godot/` deleted. Close Godot, restore them as well, and reopen the project:

```bash
git lfs install
git lfs pull
git checkout -- "*.import"
```

This also discards any import settings you changed yourself and have not committed.

### If `git pull` refuses to overwrite models or music

Eleven models and music files were once committed as plain files, and moved into LFS later. In a checkout from before that, with LFS installed, they can show as modified when nobody has touched them, and Git then refuses to pull or switch to a branch that has the move. `git stash` does not help. Git does not count a missing file as a change, so delete them and run the command again:

```bash
git ls-files -m -- "*.glb" "*.mp3" | xargs rm
git pull
```

Commit any model or music file you really did change first, because this deletes it. Your other uncommitted work is left alone. You will meet this again each time you switch back from an older branch that does not have the move yet.

## Run

From the editor: press **F5** (Play), or the Play button. That runs the main scene.

From a shell, with `godot` on `PATH`:

```bash
# Editor import, then play the main scene
godot --import
godot
```

Headless import only (what CI does before export):

```bash
godot --headless --import
```

There is no separate dev server. Play happens inside the Godot process or a Web export.

## Web export

Preset name in `export_presets.cfg` is `Web`. Export templates for 4.6.1 must be installed (**Editor → Manage Export Templates**).

```bash
mkdir -p build/web
godot --headless --export-release "Web" build/web/index.html
```

A successful export writes `build/web/index.html`, `index.wasm`, and `index.pck`. Serve that directory with any static host. Godot’s Web export needs the [cross-origin isolation headers](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html) (`Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp`) if you enable thread support later. The current preset has `variant/thread_support=false`.

`.trk`, `.obj`, `.car`, `.register`, `.registry`, and `.json` files are included via `include_filter` in `export_presets.cfg`. If you add another non-imported extension, add it to the `include_filter` of every preset or the exported builds will not see the file.

## Desktop export

The presets `Windows Desktop`, `Linux`, and `macOS` export 64-bit release builds into `build/`, which is gitignored. All three can be made from Linux with the same export templates as the Web build.

```bash
mkdir -p build/windows build/linux build/macos
godot --headless --export-release "Windows Desktop" build/windows/StreetRod3.exe
godot --headless --export-release "Linux" build/linux/StreetRod3.x86_64
godot --headless --export-release "macOS" build/macos/StreetRod3.zip
```

The Windows and Linux builds are one file each, with the game data packed into the executable. The macOS build is a zipped `Street Rod 3.app`, a universal binary for Intel and Apple Silicon. It is ad-hoc signed and not notarized, so macOS blocks it on first launch: open it once, then choose **Open Anyway** in System Settings → Privacy & Security, or run `xattr -dr com.apple.quarantine "Street Rod 3.app"`. Apple Silicon needs ETC2/ASTC textures, so `rendering/textures/vram_compression/import_etc2_astc` is on in `project.godot`.

## Continuous integration

| Workflow | When | What it does |
| --- | --- | --- |
| `.github/workflows/export-web.yml` | Called by deploy | Godot 4.6.1, headless import, `--export-release "Web"`, uploads `web-build` |
| `.github/workflows/deploy.yml` | Push to `main`, or manual dispatch | Calls the export workflow, then deploys `build/web` with GitHub Pages. The site is [https://streetrod3.github.io/StreetRod3/](https://streetrod3.github.io/StreetRod3/). |

Local export and CI use the same preset name (`Web`) and the same output checks (`index.html`, `index.wasm`, `index.pck`).

## First session in game

1. **New Game** on the main menu. Starts with $2500, the Basic Car, and the automatic 3-speed.
2. In the garage, orbit with the right mouse button and zoom with the wheel. Click the newspaper to buy parts, click the doors to race.
3. Choose **Drag race** (quarter mile), **Street drag** (course in `assets/tracks/street_drag.trk`), **Road race** (course in `assets/tracks/track1.trk`), **Mulholland drive** (one of `assets/tracks/mulholland_0.trk` to `mulholland_9.trk`, picked when a game starts), or **Aqueduct race** (course in `assets/tracks/aqueduct.trk`), then a rival.
4. **Save** from the garage clock into one of eight slots. **Load** (main menu or garage clock) lists the slots with each one's car, cash, number of cars and save time, and returns to the saved scene.

Controls during a race: **W / Up** throttle, **S / Down** brake, **Space** hand brake, **Shift** clutch (only with Automatic clutch off in the settings, on a manual gearbox), **W + S** with the car stopped in gear for a burnout, **A / D** or arrows steer, **,** / **.** shift, with **,** from first gear or drive going into neutral, where the gas revs the engine, and again into reverse once the car has stopped, **Q** / **E** held to look about 80° left and right, **Z** / **C** held to look about 165°, all of which can be changed under Controls in the settings, **F1** far behind, **F2** close behind, **F3** inside, **F4** front bumper. Narrow or touch viewports replace the keyboard hint with on-screen controls.
