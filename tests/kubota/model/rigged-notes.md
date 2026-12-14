# KX080-4 native hydraulic rig

**Original study** · For the current browser model, revised rod and 221 sampled poses, use the [motion handover](../motion/notes.md).

[Rigged Blender project](Kubota-KX080-4-rigged.blend) · [Posed preview](Kubota-KX080-4-rigged.png) · [Rebuild and verification script](rig_native_excavator.py)

This copy starts in the folded reference pose. The existing
`upper → boom → arm → bucket` controls retain their local rotation axes
and locks. The original verified native file, hero render, builder
scripts, GLB and preview files retained their SHA-256 hashes.

## How it works

Each of the boom, arm and bucket cylinders has two hidden helper empties
in `Hydraulic constraints`. Copy Location anchors the barrel and rod
frames to their respective pin centres. Damped Track aims each frame at
the opposite pin. The barrel and gland hold their length as the shaft
slides in or out. The shaft extends farther inside the barrel to retain
overlap over the tested motions. The only new visible meshes are four
small mounting plates at the arm and bucket rod pins. The rig uses Blender
constraints and parenting. It requires no drivers, automatic script
execution or externally linked files.

The saved file is at rest. The 1,600 × 960 posed preview uses the
combined Blender-local rotations `upper Z +8°`, `boom Y +4°`,
`arm Y −5°` and `bucket Y +6°`.

## Reopened-file verification

Blender 5.2.1 LTS reopened the saved file with `--disable-autoexec` and
`use_scripts=False`. Seven poses were checked: rest, each control
individually, the combined preview pose and the combined reverse pose.
The measured gaps are centre-to-centre distances at the barrel base,
shaft tip and rod clevis. The values below are rounded up to the nearest
0.001 mm.

| Cylinder | Maximum gap at rest (mm) | Maximum gap across all poses (mm) | Minimum shaft overlap inside gland (mm) |
| --- | ---: | ---: | ---: |
| Boom | 0.001 | 0.001 | 293.264 |
| Arm | 0.001 | 0.001 | 389.288 |
| Bucket | 0.001 | 0.001 | 285.989 |

Rest measurements were 2,200 mm overall width, 2,540 mm cab height,
2,100 mm arm pin spacing and 6,450 mm folded length. The rigged project
is 495,881 bytes. The 1,509,790-byte posed preview was rendered on the CPU
and visually inspected.

## Timings

12 December 2026, AEST (UTC+10), excluding Blender startup.

| Stage | Start AEST | End AEST |
| --- | --- | --- |
| Build and save separate rig | 17:13:06.839 | 17:13:07.056 |
| Reopen and verify seven poses | 17:13:08.656 | 17:13:08.716 |
| Render and write posed preview | 17:13:08.716 | 17:13:30.331 |

## Remaining limits

The steel shaft follows the pin line. The hoses and simplified bucket
links retain their original shapes, and the dozer cylinder stays static.
There is no collision detection, physical stroke limit or calibrated
working envelope. Motion outside the tested angles can create
intersections or extend the shaft past the gland.

## Reproduce

Run these as separate processes from the workspace root. The build reads
the original native file and overwrites the rigged copy. Verification
reopens the rigged copy with scripts disabled and writes the posed PNG.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/model/rig_native_excavator.py' -- build
& $blender --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/kubota/model/rig_native_excavator.py' -- verify-render
```
