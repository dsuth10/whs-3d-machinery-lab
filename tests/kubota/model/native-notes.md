# Native Blender project for the KX080-4 study

**Original study** · For the current browser model, revised rod and 221 sampled poses, use the [motion handover](../motion/notes.md).

[Editable Blender project](Kubota-KX080-4.blend) · [Landscape hero preview](Kubota-KX080-4.png) · [Native build script](build_native_excavator.py)

The native project rebuilds the original study directly from
[build_excavator.py](build_excavator.py). The 145 model meshes and 15 model
materials are editable in Blender. The geometry collections separate the
undercarriage and blade, upper body and cab, boom, arm and bucket.
The inspection studio has separate hero and side orthographic cameras,
four area lights and a slate backdrop. Studio objects are hidden from the
modelling viewport and render normally. The saved Layout workspace opens
in a framed three-quarter view with material colours, the upper pivot
selected and transform orientation set to Local.

## Using the controls

The `Joint controls` collection contains the four pivot empties. Select
one and rotate its unlocked local axis using the gizmo or the Item panel.
The transform locks protect location, scale and the other rotation axes
during ordinary viewport editing. Use **Alt-R** on the selected control
to return it to the folded reference pose.

| Control | Parent | Unlocked local Blender axis | Test delta | Observed downstream movement (mm) |
| --- | --- | --- | ---: | ---: |
| `upper` | Scene root | Z | +8° | 41.19 |
| `boom` | `upper` | Y | +4° | 262.19 |
| `arm` | `boom` | Y | −5° | 183.20 |
| `bucket` | `arm` | Y | +6° | 58.91 |

The movement is the displacement of an example point on a downstream
object when each control is rotated independently. The pivot origins,
blade and tracks stayed fixed in each check. The native Blender axes
are distinct from the glTF axes described in [the GLB notes](notes.md).

## Reopen and render checks

A fresh Blender 5.2.1 LTS background process reopened the actual saved
project with its workspace. It checked the model collections, joint
hierarchy, pivot origins, transform locks, cameras, materials and model
dimensions. It then tested and restored each control before rendering
the folded pose.

| Dimension | Measured from reopened model (mm) |
| --- | ---: |
| Overall width | 2,200 |
| Ground to cab roof | 2,540 |
| Arm pin-centre spacing | 2,100 |
| Overall folded length | 6,450 |

The hero preview is a 1,600 × 960 RGB PNG with a studio backdrop. It was
rendered in Cycles on the CPU with denoising and up to 80 samples.
The original builder, GLB, transparent previews and GLB notes kept
matching SHA-256 hashes throughout the build and verification. The live
Blender scene was untouched.

## Files and timings

| File | Size (bytes) |
| --- | ---: |
| `Kubota-KX080-4.blend` | 490,117 |
| `Kubota-KX080-4.png` | 1,518,729 |

12 December 2026, AEST (UTC+10). Times exclude Blender startup.

| Stage | Start AEST | End AEST |
| --- | --- | --- |
| Native build and save | 17:09:33.871 | 17:09:34.736 |
| Fresh process opened the saved project | 17:09:36.397 | 17:09:36.427 |
| Reopened-scene checks | 17:09:36.427 | 17:09:36.448 |
| Hero render and write | 17:09:36.448 | 17:09:57.989 |

## Limits

The boom, arm and bucket are directly parented to the pivot empties.
The hydraulic cylinders, links and hoses are static meshes in the
folded pose. Their ends can separate as the joints rotate. The hidden
`Hydraulic pin markers` collection retains the attachment points for
future linkage work. The geometry includes the applied bevels from the
original builder. Controls have no collision or working-range
constraints. Verified dimensions apply to the folded teaching model.

## Reproduce

From the workspace root in PowerShell, run each line as a separate
process. The first rebuilds the native project and the second reopens,
checks and renders it. The commands overwrite the native project and
its hero PNG.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/model/build_native_excavator.py' -- build
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/model/build_native_excavator.py' -- verify-render
```
