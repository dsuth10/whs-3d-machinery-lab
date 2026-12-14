# Hybrid forklift proof

[Hybrid GLB](hybrid.glb) · [Front preview](hybrid.png) · [Opposite rear preview](hybrid-back.png) · [Build script](build_hybrid.py)

The hybrid uses an in-memory copy of the
[textured TRELLIS.2 reseed](../trellis/forklift-texture-512-reseed-20261212052408/forklift-texture-512-reseed-20261212052408_00001_.glb)
and donor geometry from the [calibration reference GLB](../input/forklift.glb).
Both original file hashes matched before and after the run. Only
`tests/hybrid/` contains deliverables from this run.

## Work performed

- Baked the imported node transform into the copied geometry. Both models
  already had forks along Blender −X and Z up. Applied a uniform scale of
  3.829489, aligned the centreline and ground plane, and matched the
  reference length. Translation in Blender X, Y and Z was approximately
  −515.139 mm, +0.582 mm and +1,142.410 mm.
- Trimmed the generated fork blades at the heel and the generated beacon
  above the roof. Fitted the calibration model's left and right steel
  blades, beacon lens and mount. The beacon stack was shifted 15 mm towards
  the front and 31 mm to the side to seat it on the generated roof. Kept the
  generated fork heels and tyre geometry.
- Retained the generated textured surfaces and split inspection meshes into
  the body, upper mast and backrest, and overhead guard roof. Each retained
  face belongs to one group. Removed 19 coincident triangles after trimming.
  The two embedded texture payloads are byte-for-byte identical to the
  original GLB's payloads.

## Delivered files and verification

| File | Size | Check |
| --- | ---: | --- |
| [hybrid.glb](hybrid.glb) | 8,006,880 bytes | GLB 2.0 header and length valid. Imported into an empty scene. |
| [hybrid.png](hybrid.png) | 204,176 bytes | 512 × 512 RGBA, front three-quarter. |
| [hybrid-back.png](hybrid-back.png) | 203,592 bytes | 512 × 512 RGBA, opposite rear three-quarter. |
| [build_hybrid.py](build_hybrid.py) | | Rebuilds and verifies the GLB and renders both previews. |

After reimport, the GLB measured about **3,830 × 1,329 × 2,290 mm** in
length × width × height order. The reference measured
**3,830 × 1,330 × 2,290 mm**. Each blade retained its reference dimensions
of **1,240 × 120 × 62 mm**. The model sits at ground level. The GLB retained
all seven named mesh nodes, per-part triangle counts, the shared textured
material, UV layers and both packed 1,024 × 1,024 images.

| Named mesh node | Triangles after reimport |
| --- | ---: |
| `body_textured` | 49,705 |
| `mast_and_backrest_textured` | 5,334 |
| `overhead_guard_roof_textured` | 10,938 |
| `fork_left_blade` | 188 |
| `fork_right_blade` | 188 |
| `beacon` | 188 |
| `beacon_mount` | 188 |
| **Total** | **66,729** |

The working meshes had 62,655 vertices before export and 198,214 after
reimport. The hybrid exports per-corner normals in addition to UVs, which
splits vertices and increases transfer size compared with the 3,008,652-byte
reseed. That original had 66,934 triangles.

## Visual comparison and limits

The previews render the exported GLB after reimport. Compared with the
[reseed front](../review/reseed.png) and [reseed rear](../review/reseed-back.png)
views, the hybrid has straighter, regular steel blades with clean bevels
and a defined amber beacon. Both sides retain the textured orange panels,
tyres, cab and mast silhouette. The rear view still shows the reseed's two
dark counterweight slots, uneven vents and faceted paint edges.

The upper-mast and roof groups are selections from the generated skin.
Guard posts, tyres and lower fork heels stay with the body. The replacement
blades meet the retained generated heels as separate meshes. These
selection boundaries and joins have no watertightness or mechanical
validation. The reference is a generic calibration model. The dimensions
describe this proof and carry no manufacturer or WHS validation.

## Timings and reproduction

12 December 2026, AEST (UTC+10). Blender 5.2.1 LTS ran in a separate
factory-startup background process. Cycles used the CPU, 12 threads and
24 samples. Times exclude Blender startup.

| Stage | Start AEST | End AEST | Elapsed |
| --- | --- | --- | ---: |
| Complete scripted run | 16:02:57.465 | 16:03:02.311 | 4.846 s |
| Import, alignment and refinement | 16:02:57.465 | 16:02:59.052 | 1.588 s |
| GLB export | 16:02:59.101 | 16:02:59.412 | 0.311 s |
| Clean reimport and checks | 16:02:59.461 | 16:02:59.892 | 0.432 s |
| Front PNG | 16:02:59.893 | 16:03:01.161 | 1.268 s |
| Opposite rear PNG | 16:03:01.166 | 16:03:02.286 | 1.120 s |

Run from the workspace root in PowerShell. This replaces the three
generated outputs in this directory and prints the timing and mesh report.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/hybrid/build_hybrid.py'
```
