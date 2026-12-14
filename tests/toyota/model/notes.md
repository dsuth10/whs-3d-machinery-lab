# Original 8FG25-based forklift study

Built on 12 December 2026 in AEST (UTC+10). The study uses the 8FG25
dimensional baseline and the Australian 32-8FG25 petrol/LPG example
documented in the [reference brief](../references.md). The geometry and
materials were authored for this study. No logos, decals or source images
are included. [Toyota 8FG/8FD catalogue, p. 1](https://www.toyotamaterialhandling.com.au/media/ifjlxsxm/catalog-8fg_8fd10-35_e_2404.pdf#page=1) · [Australian dual-fuel example](https://www.toyotamaterialhandling.com.au/press-room/2024/clarksolutions-uses-toyota-material-handling-to-help-expand-business/)

## Measured dimensions

Measurements come from the finished GLB after reimport into an empty
Blender scene. Values are rounded to the nearest millimetre.

| Dimension | Catalogue target (mm) | Model (mm) | Difference (mm) |
| --- | ---: | ---: | ---: |
| Overall width, across the outer front tyres | 1,150 | 1,150 | 0 |
| Fork face to rearmost body surface | 2,620 | 2,620 | 0 |
| Ground to overhead guard top | 2,110 | 2,110 | 0 |
| Overall length including fork blades | | 3,690 | |
| Overall height including beacon | | 2,229 | |

The fork-face plane is at Blender X = −1,255 mm, the rear is at
X = +1,365 mm and the fork tips extend 1,070 mm ahead of the fork face.
The model uses the calibration asset's axis convention, with forks towards
−X, left side towards −Y and Blender Z up.

## Files

| File | Format or purpose | Size (bytes) |
| --- | --- | ---: |
| [toyota.glb](toyota.glb) | Self-contained glTF 2.0, 125 mesh nodes, 55,816 triangles, 20 PBR materials | 2,163,240 |
| [toyota.png](toyota.png) | 960 × 960 transparent front-left three-quarter view for TRELLIS | 683,786 |
| [toyota-side.png](toyota-side.png) | 768 × 768 transparent left orthographic view | 325,428 |
| [toyota-front.png](toyota-front.png) | 768 × 768 transparent front orthographic view | 430,537 |
| [toyota-rear.png](toyota-rear.png) | 768 × 768 transparent rear orthographic view | 414,014 |
| [anchors.json](anchors.json) | Eight named surface anchors and an illustrative eye point | |
| [build_toyota.py](build_toyota.py) | Geometry, export, reimport checks and reproduction of the views | |

## Label anchors and validation

The JSON values are world-space `[x, y, z]` arrays in metres in the
GLB's Y-up coordinate system. The Blender-to-glTF mapping is
`(x, y, z) → (x, z, −y)`. Each label starts on the named mesh surface.
The viewer can add its own offset or leader line. `eye` is an illustrative
seated viewpoint in the operator bay at `[0.154, 1.700, 0.025]`.

All eight label rays first hit their requested nodes after Blender
reimport. A separate check read the GLB triangle data directly, applied
each exported node transform in glTF coordinates and found all eight
points within 0.003 mm of a triangle on their respective nodes. The GLB
has no external buffers, images, cameras or required extensions. The
four PNGs were visually checked and sampled for transparent and opaque
pixels. Browser rendering was outside this verification pass.

## Assumptions and limits

The LPG cylinder, bracket and hose routing, mast and chains, fork
dimensions and spacing, wheelbase, tyre/tread geometry, guard bar layout,
seat and belt, controls, lamps and counterweight profile are editable
design assumptions. The two-tone finish uses an original stylised
palette. The turning radius was not simulated. The eye point is a label
and camera aid. It carries no visibility, ergonomic or sightline
validation. This static study is a visual reference for modelling and
pipeline comparison. Safety-critical geometry and training uses need
serial/build-specific manufacturer documentation and separate validation.

## Reproduce

From the workspace root in PowerShell, run the following command. Blender
5.2.1 LTS uses a factory-startup background process. Cycles uses the CPU
with 12 threads and 32 samples. The script rewrites the GLB, PNGs and
anchor JSON in this directory.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/toyota/model/build_toyota.py'
```

| Final run stage | Start AEST | End AEST | Duration (s) |
| --- | --- | --- | ---: |
| Total scripted run, excluding Blender startup | 16:10:27.503 | 16:10:37.935 | 10.432 |
| Build and dimensional checks | 16:10:27.503 | 16:10:28.136 | 0.633 |
| GLB export | 16:10:28.136 | 16:10:28.697 | 0.561 |
| Clean reimport, measurement and anchors | 16:10:28.746 | 16:10:29.014 | 0.268 |
| Three-quarter PNG | 16:10:29.042 | 16:10:32.307 | 3.264 |
| Side PNG | 16:10:32.307 | 16:10:33.930 | 1.623 |
| Front PNG | 16:10:33.931 | 16:10:35.959 | 2.028 |
| Rear PNG | 16:10:35.960 | 16:10:37.934 | 1.974 |

The live Blender scene was untouched. All deliverables are in
`tests/toyota/model/`.
