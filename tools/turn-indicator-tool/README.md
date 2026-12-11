# Turn Indicator Detection & Mesh Marking for Car Models (.glb)

This tool automatically detects the 3D positions of turn indicators (front-left, front-right, rear-left, rear-right) on any car model in `.glb` format, marks the corresponding parts of the vehicle mesh with dedicated indicator materials and primitives, adds locator nodes, and stores indicator metadata.

## Features

- **Input flexibility**: Accepts a single `.glb` file, multiple `.glb` files, or an entire directory.
- **Universal scale & coordinate handling**: Works across any model scale (meters, feet, inches, centimeters) and origin offsets.
- **Dual detection**:
  1. Checks for existing light-related submeshes / materials (`light`, `lens`, `headlight`, `lamp`, etc.).
  2. Analyzes geometric extremities and surface corners of the exterior vehicle body.
- **Surface snapping**: Snaps each detected turn indicator directly to the nearest exterior surface vertex.
- **Mesh marking**: Isolates the indicator triangles into dedicated primitives with distinct PBR materials:
  - `indicator_fl_mat`: Front Left (Amber / Orange)
  - `indicator_fr_mat`: Front Right (Amber / Orange)
  - `indicator_rl_mat`: Rear Left (Amber / Red)
  - `indicator_rr_mat`: Rear Right (Amber / Red)
- **Locator nodes**: Inserts locator nodes at the exact indicator coordinates (`indicator_front_left`, `indicator_front_right`, `indicator_rear_left`, `indicator_rear_right`) for attaching point lights, spotlights, or particle effects.
- **Metadata**: Injects indicator specs into glTF top-level `extras` and exports sidecar `<model>.indicators.json` files.
- **Self-contained**: Pure standard-library Python 3. No external dependencies required.

---

## Usage

```bash
# Process a single model
python3 mark_turn_indicators.py input/buick-special-1950.glb -o output/

# Process an entire directory of models
python3 mark_turn_indicators.py input/ -o output/

# Process multiple specific models
python3 mark_turn_indicators.py input/vette-c1.glb input/dodge-challenger-1970.glb -o output/

# In-place update of files
python3 mark_turn_indicators.py input/ --in-place

# Custom marking radius and start with lights off (emissive 0.0)
python3 mark_turn_indicators.py input/ -o output/ --radius-ratio 0.10 --emissive-off
```

### CLI Arguments

| Option | Default | Description |
|---|---|---|
| `inputs` | *(Required)* | One or more `.glb` files or directories |
| `-o`, `--output-dir` | `output` | Directory where processed files will be saved |
| `--suffix` | `""` | Optional suffix added to output filenames (e.g. `_marked`) |
| `--in-place` | `False` | Overwrite original `.glb` files directly |
| `--radius-ratio` | `0.08` | Radius around indicator centroid relative to vehicle scale |
| `--min-triangles` | `8` | Minimum number of triangles guaranteed to be marked per indicator |
| `--emissive-off` | `False` | Initialize indicator materials with emissive factor 0.0 (default is glowing ON) |
| `--no-json` | `False` | Skip exporting `.indicators.json` metadata files |
| `-v`, `--verbose` | `False` | Enable verbose debug output |

---

## How to Enable Turn Indicators in Code

### In Three.js / WebGL

```javascript
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
loader.load('output/buick-special-1950.glb', (gltf) => {
  const car = gltf.scene;
  scene.add(car);

  // Method 1: Toggle indicator material emissive color
  function setBlinker(indicatorKey, isLit) {
    car.traverse((child) => {
      if (child.isMesh && child.material && child.material.name === `indicator_${indicatorKey}_mat`) {
        child.material.emissive.setRGB(
          isLit ? 1.0 : 0.0,
          isLit ? (indicatorKey.startsWith('f') ? 0.5 : 0.15) : 0.0,
          0.0
        );
      }
    });
  }

  // Blink Left Indicators (FL + RL)
  let state = false;
  setInterval(() => {
    state = !state;
    setBlinker('fl', state);
    setBlinker('rl', state);
  }, 500);

  // Method 2: Attach PointLight to locator node
  const flNode = car.getObjectByName('indicator_front_left');
  if (flNode) {
    const light = new THREE.PointLight(0xff8800, 2.0, 3.0);
    flNode.add(light);
  }

  // Method 3: Read indicator metadata from glTF extras
  const indicatorData = gltf.parser.json.extras.turn_indicators;
  console.log('Indicator positions:', indicatorData);
});
```

### In Godot 4

```gdscript
# Toggle left indicators
func set_left_blinker(enabled: bool):
    var fl_mat = find_material("indicator_fl_mat")
    var rl_mat = find_material("indicator_rl_mat")
    if fl_mat:
        fl_mat.emission_enabled = enabled
    if rl_mat:
        rl_mat.emission_enabled = enabled

# Or access locator node directly:
var fl_pos_node = get_node("indicator_front_left")
```
