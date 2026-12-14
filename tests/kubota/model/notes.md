# Articulated KX080-4-based teaching study

**Original study** · For the current browser model, revised rod and 221 sampled poses, use the [motion handover](../motion/notes.md).

Original, unbranded excavator constructed on 12 December 2026 in AEST
(UTC+10). The local operator’s manual was opened and checked visually.
Printed p. 101 (PDF p. 125) gives width (N), cab height (M), folded length
(Q) and the arm pin-spacing inset. Printed p. 3 (PDF p. 27) identifies the
major components and the relative placement of the cylinders, tracks and
dozer blade. The folded pose follows the dimension drawing, with the arm
folded back beneath the boom and the blade aft of the upper structure’s
forward direction. [Operator’s manual](https://cdn.bfldr.com/JXWPO0W5/as/jh2g9vvnrqm4vr43zg9h54/KX080-4-Operator-Manual-English)

The [CC0 profile photograph](../profile.jpg) informed the rounded orange
body, dark glazed cab, hydraulic hoses and rubber crawlers. The geometry,
colours and materials were authored for this study. No source photo or
branding is embedded in the GLB.

## Measured folded pose

| Dimension | Manual target (mm) | Reimported GLB (mm) | Difference (mm) |
| --- | ---: | ---: | ---: |
| Overall width (N) | 2,200 | 2,200 | 0 |
| Ground to highest point of cab roof (M) | 2,540 | 2,540 | 0 |
| Arm pin-centre spacing | 2,100 | 2,100 | 0 |
| Overall folded length (Q) | 6,450 | 6,450 | 0 |

Readings are rounded to the nearest millimetre. The model’s width is
set by the dozer blade extremities. Its folded length spans Blender X
−4,990 mm at the elbow boss to +1,460 mm at the blade cutting edge.
The manual dimensions describe the illustrated rubber-track machine
with its original bucket. This study matches the indicated envelope
using its own simplified geometry.

## Articulation in Three.js

The hierarchy is `upper → boom → arm → bucket`, with the unparented
`undercarriage` holding both tracks, the slew bearing and the blade. The
four pivot nodes are mesh-free, and their origins are at the slew axis
and pin centres. The mesh children include the neutral-pose rotation
within their placement, leaving each pivot node with an identity
quaternion and a unit scale at rest.

| Pivot name | Parent | Local translation in glTF metres (X, Y, Z) | Local rotation axis | Tested delta |
| --- | --- | --- | --- | ---: |
| `upper` | Scene root | (0, 0.675, 0) | +Y (vertical slew) | +8° |
| `boom` | `upper` | (−1.080, 0.364, −0.328) | +Z (pin axis) | −4° |
| `arm` | `boom` | (−3.755, −0.103, 0) | +Z (pin axis) | +5° |
| `bucket` | `arm` | (2.022567, −0.565, 0) | +Z (pin axis) | −6° |

The export uses glTF Y-up metres, with the bucket end of the boom pointing
towards −X at rest. Blender maps to glTF as `(x, y, z) → (x, z, −y)`.
Apply the table’s angles once to the local pivot axes, in radians. For
example, with a freshly loaded scene and `THREE` available:

```javascript
for (const [name, axis, degrees] of [
  ["upper", [0, 1, 0], 8],
  ["boom", [0, 0, 1], -4],
  ["arm", [0, 0, 1], 5],
  ["bucket", [0, 0, 1], -6],
]) {
  model.getObjectByName(name).rotateOnAxis(
    new THREE.Vector3(...axis),
    THREE.MathUtils.degToRad(degrees),
  );
}
```

These are illustrative teaching deltas. The reimport check moved each
downstream part about its pivot independently, checked the undercarriage
stayed fixed, and restored the folded pose before rendering.

## Geometry limits

The dozer blade and slew bearing stay with the undercarriage. The optional
boom swing bracket is modelled in its neutral position and has no separate
side-swing joint. The hydraulic cylinder meshes, bucket links and hose
sections are posed for the folded view. Their mesh ends may separate or
intersect as joints move. The example deltas move the far pins relative
to their static cylinders by approximately 102 mm at the boom cylinder,
33 mm at the arm cylinder and 28 mm at the bucket cylinder. The GLB
includes `*_cylinder_base_pin` and `*_cylinder_rod_pin` markers for
repositioning those components in a viewer.

The bucket, blade, cab, track rollers and tread blocks are separate visual
parts. The bucket is an original digging-bucket study, with simplified
linkage and without the photo’s attachment configuration. The geometry
has no collision, working-envelope or mechanical validation. The model
is a teaching asset comparison.

## Outputs and checks

| File | Contents | Size (bytes) |
| --- | --- | ---: |
| [excavator.glb](excavator.glb) | Self-contained glTF 2.0, 145 mesh nodes, 158 total nodes, 46,264 triangles, 15 materials | 1,702,116 |
| [excavator.png](excavator.png) | 960 × 960 transparent front three-quarter render | 515,373 |
| [excavator-side.png](excavator-side.png) | 960 × 560 transparent orthographic side render | 369,553 |
| [build_excavator.py](build_excavator.py) | Build, export, validation and rendering script | |

The raw GLB passed header, hierarchy, transform and self-containment
checks. It uses standard materials, including alpha-blended cab glazing,
with no external assets or required extensions. Blender reimport passed
the rig and dimensional checks. Both previews were rendered from the
reimported GLB and inspected for framing and transparency. Browser
rendering was outside this verification pass.

## AEST timings and reproduction

12 December 2026, AEST (UTC+10). Blender 5.2.1 LTS ran in an isolated
factory-startup background process. Cycles used the CPU with 12 threads
and 32 samples. The live Blender scene was untouched.

| Stage | Start AEST | End AEST |
| --- | --- | --- |
| Geometry build and dimensional check | 16:18:19.091 | 16:18:19.792 |
| GLB export | 16:18:19.792 | 16:18:20.340 |
| Clean import and articulation checks | 16:18:20.390 | 16:18:20.625 |
| Three-quarter PNG | 16:18:20.650 | 16:18:23.673 |
| Side PNG | 16:18:23.674 | 16:18:25.460 |

Total scripted time was 6.370 s excluding Blender startup. To reproduce
from the workspace root, run the following command in PowerShell. The
script rewrites the GLB and both previews here.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/model/build_excavator.py'
```
