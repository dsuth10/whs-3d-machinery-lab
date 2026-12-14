# Cat 950 standard-lift motion rig and verification

[Editable Blender rig](Cat-950-motion.blend) · [Browser GLB](Cat-950-motion.glb) · [Builder and verifier](build_cat950_motion.py) · [Measured motion data](motion.json)

This motion-ready study preserves the exact rest pose, exterior geometry and all 14 target dimensions of the original [Cat 950 first build](../model/notes.md) (`Cat-950/model/Cat-950.blend` and `Cat-950/model/Cat-950.glb` remain untouched). All five hydraulic cylinders are upgraded to rigid `barrel_frame` and `rod_frame` assemblies with lengthened chrome rods that never separate across full lift, full dump/rack-back, and ±35° articulated steering. All 13 tracking anchor empties are unhidden so they export directly into the GLB for browser-side kinematics in Three.js.

## Deliverables and integrity

| Artefact | Size (bytes) | Notes |
| --- | ---: | --- |
| `Cat-950-motion.glb` | 5,706,236 | Self-contained GLB, 401 nodes (366 meshes, 169,834 triangles, 24 materials), SHA-256 `c814a27316f825f4b768d5052a707e0d7392d08b192cac1500ff1e133f12f60b` |
| `Cat-950-motion.blend` | 1,298,523 | Compressed Blender 5.2.1 LTS scene with script-free `COPY_LOCATION` and `DAMPED_TRACK` cylinder constraints |
| `motion.json` | — | Verified glTF and Blender angles, anchor coordinates, cylinder stroke envelopes, and Z-bar kinematics |

All 14 target dimensions agreed to **0.000 mm** delta in native Blender, clean GLB reimport, and independent verification (`python tests/cat950_dimensions.py Cat-950/motion/Cat-950-motion.glb`):
- Overall envelope: **8,238 × 2,927 × 3,736 mm** (length × width × height including beacon).
- Wheelbase: **3,350 mm**; rear axle to hitch: **1,675 mm**; track: **2,140 mm**; axle height: **734 mm**; loaded width over tyres: **2,824 mm**.
- Silhouette: hood **2,695 mm**, exhaust **3,408 mm**, ROPS **3,456 mm**, belly guard clearance **354 mm**, bare length **6,797 mm**.

## Coordinate convention and glTF axes

Blender uses metric metres, front toward −X, right toward +Y, and +Z up. glTF maps Blender `(x, y, z)` to `(x, z, -y)` (+Y up). Consequently:
- **`front_frame` (articulated steering)**: Blender `+Z` → glTF **`+Y`** (`+35°` steers left, `−35°` steers right).
- **`rear_axle_oscillation`**: Blender `+X` → glTF **`+X`** (`±13°`).
- **`lift_arms`, `bucket`, `tilt_bellcrank`, `tilt_link`**: Blender `+Y` → glTF **`−Z`**, so the signed glTF local `rotation.z` angle is the **negation** of the Blender `+Y` angle:
  - Negative glTF `rotation.z` on `lift_arms` **raises** the boom; positive **lowers**.
  - Negative glTF `rotation.z` on `bucket` **racks back**; positive **dumps**.
- All ten `*_barrel_frame` and `*_rod_frame` empties are oriented with local **`+Z` in Blender / `+Y` in glTF** aimed from `base_pin` to `rod_pin`.

## Verified poses (glTF local degrees)

Each pose was evaluated in Blender 5.2.1 LTS (`--disable-autoexec`) after reopening `Cat-950-motion.blend`.

| Pose | `front_frame` (+Y) | `rear_axle` (+X) | `lift_arms` (+Z) | `bucket` (+Z) | `tilt_bellcrank` (+Z) | `tilt_link` (+Z) | Hinge pin Z (mm) | Bucket min Z (mm) | Cutting edge Z (mm) | 4-bar closed? |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `ground` (rest) | 0.00° | 0.00° | 0.00° | 0.00° | 0.00° | 0.00° | 624.0 | 0.4 | 0.4 | Yes (0.0 mm) |
| `ground_rack_back_41` | 0.00° | 0.00° | 0.00° | −41.00° | +44.13° | −49.41° | 624.0 | 458.8 | 1,066.8 | Yes (0.0 mm) |
| `carry` (49° rack-back) | 0.00° | 0.00° | 0.00° | −49.00° | +52.58° | −50.96° | 624.0 | 487.8 | 1,258.9 | Yes (0.0 mm) |
| `full_lift_carry_60` | 0.00° | 0.00° | −78.02° | +18.02° | −29.68° | +60.96° | 3,980.9 | 3,847.6 | 4,858.8 | No (34.9 mm gap) |
| `full_lift_4bar_limit` | 0.00° | 0.00° | −78.02° | +14.27° | −28.12° | +57.33° | 3,980.9 | 3,848.9 | 4,934.7 | Yes (0.0 mm) |
| `dump_45` (45° discharge) | 0.00° | 0.00° | −78.02° | +123.02° | −2.67° | +60.96° | 3,980.9 | 2,426.6 | 2,426.6 | No (652.9 mm gap) |
| `dump_53` (53° discharge) | 0.00° | 0.00° | −78.02° | +131.02° | −0.02° | +60.96° | 3,980.9 | 2,347.6 | 2,347.6 | No (656.2 mm gap) |
| `steer_left_35` | +35.00° | 0.00° | 0.00° | 0.00° | 0.00° | 0.00° | 624.0 | 0.4 | 0.4 | Yes (0.0 mm) |
| `steer_right_35` | −35.00° | 0.00° | 0.00° | 0.00° | 0.00° | 0.00° | 624.0 | 0.4 | 0.4 | Yes (0.0 mm) |
| `rear_axle_plus_13` | 0.00° | +13.00° | 0.00° | 0.00° | 0.00° | 0.00° | 624.0 | 0.4 | 0.4 | Yes (0.0 mm) |
| `rear_axle_minus_13` | 0.00° | −13.00° | 0.00° | 0.00° | 0.00° | 0.00° | 624.0 | 0.4 | 0.4 | Yes (0.0 mm) |

### 9.8 s hydraulic cycle timeline (AEXQ4424-00 p. 3)

| Phase | Time (s) | Duration (s) | 24 fps frames | Key pose transition |
| --- | ---: | ---: | ---: | --- |
| Raise | 0.0–5.3 | 5.3 | 1–128 | `carry` → `full_lift_carry_60` |
| Dump | 5.3–6.8 | 1.5 | 128–164 | `full_lift_carry_60` → `dump_53` (or `dump_45`) |
| Lower (empty) | 6.8–9.8 | 3.0 | 164–236 | `dump_53` → `ground` |

## Hydraulic cylinder verification

All five cylinders use rigid `*_barrel_frame` (at `base_pin`, parented to `root`, containing `barrel`, `gland`, `seal_ring`, `base_clevis`, `base_retainer`) and rigid `*_rod_frame` (at `rod_pin`, parented to `root`, containing `chrome_rod`, `rod_clevis`, `rod_retainer`). Across all 11 poses, every cylinder maintained **< 0.001 mm** pin tracking error, **< 0.01°** axis alignment error, and **zero rod-to-barrel separation**.

| Cylinder | Carrier → Follower | Rest span (mm) | Min–Max span (mm) | Stroke (mm) | Barrel length (mm) | Seal front (mm) | Chrome rod length (mm) | Min overlap inside seal (mm) | Exposed rod range (mm) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `steering_cylinder_left` | `rear_frame` → `front_frame` | 1,243.48 | 822.14–1,555.30 | 733.16 | 683.92 | 746.09 | 850.00 | +40.79 | 76.05–809.21 |
| `steering_cylinder_right` | `rear_frame` → `front_frame` | 1,243.48 | 822.14–1,555.30 | 733.16 | 683.92 | 746.09 | 850.00 | +40.79 | 76.05–809.21 |
| `lift_cylinder_left` | `front_frame` → `lift_arms` | 1,133.58 | 1,133.58–2,144.46 | 1,010.88 | 986.22 | 1,042.90 | 1,153.60 | +52.04 | 90.69–1,101.56 |
| `lift_cylinder_right` | `front_frame` → `lift_arms` | 1,133.58 | 1,133.58–2,144.46 | 1,010.88 | 986.22 | 1,042.90 | 1,153.60 | +52.04 | 90.69–1,101.56 |
| `zbar_tilt_cylinder` | `front_frame` → `tilt_bellcrank` | 1,814.56 | 1,528.69–2,201.26 | 672.57 | 1,197.61 | 1,288.34 | 1,300.00 | +387.07 | 240.35–912.93 |

## Z-bar linkage kinematics and provisional-pin note

Preserving the exact rest-pose pin coordinates from `Cat-950/model/build_cat950.py` fixes the 4-bar linkage dimensions in `lift_arms` local space:
- Bellcrank pivot to bucket pivot (`C–B`): **1,092.00 mm**
- Bellcrank lower arm (`C–L1`): **507.43 mm**
- Bellcrank upper arm (`C–U`): **578.37 mm**
- Pull link (`L1–L2`): **471.51 mm**
- Bucket lever arm (`B–L2`): **543.20 mm**
- Maximum rigid 4-bar reach (`C–L1 + L1–L2`): **978.94 mm**

Because `C–L1 + L1–L2 = 978.94 mm`, the rigid 4-bar linkage closes with **0.00 mm error** across local bucket angles from **−14.27° to +65.0°** (Blender `+Y`), covering `ground` (0°), `ground_rack_back_41` (+41°), `carry` (+49°), and `full_lift_4bar_limit` (+63.75° world pitch at full lift). For `full_lift_carry_60` (−18.02° local bucket, +60° world pitch), `d(C, L2)` reaches 1,013.86 mm (34.9 mm shortfall). For `dump_45` and `dump_53` (−123.02° and −131.02° local bucket at full lift), `d(C, L2)` reaches 1,631.8–1,635.2 mm (652.9–656.2 mm shortfall).

### Three.js browser integration (`site/whs/cat-950.html`)

1. **Joint rotations**: Apply local Euler offsets from `motion.json` (`front_frame.rotation.y`, `rear_axle_oscillation.rotation.x`, `lift_arms.rotation.z`, `bucket.rotation.z`, `tilt_bellcrank.rotation.z`, `tilt_link.rotation.z`), then call `updateMatrixWorld(true)`.
2. **Hydraulic cylinders**: For each of the 5 cylinders in `motion.json["cylinders"]`, read the world positions of `base_pin` and `rod_pin`, convert both into `carrier_node` local space, place `barrel_frame` at `base_pin` and `rod_frame` at `rod_pin`, and aim both frames' local `+Y` from `base_pin` to `rod_pin` using shortest-arc quaternion rotation from their rest direction. No mesh scaling is needed.
3. **Z-bar pull link**: All three Z-bar stations (`bucket_tilt_pin_station`, `zbar_lower_pull_pin_station`, `zbar_upper_rod_pin_station`) are exported in the GLB. In the 4-bar solvable range (`ground` through `carry`), `tilt_link` connects `zbar_lower_pull_pin_station` to `bucket_tilt_pin_station` rigidly. During full-height dump, either keep `tilt_link` rigid (reflecting the provisional rest-pose pin spacing) or aim and span it visually between those two exported stations until OEM pin coordinates are supplied.

## Reproduction and timing

Run from the workspace root in Blender 5.2.1 LTS:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 16 --python-exit-code 2 --python 'Cat-950/motion/build_cat950_motion.py'
python tests/cat950_dimensions.py Cat-950/motion/Cat-950-motion.glb
```

- **Build, export, 11-pose verification and clean GLB reimport**: **7.571 s** (14 December 2026, `09:16:32.267` to `09:16:39.838` AEST, excluding Blender startup).
