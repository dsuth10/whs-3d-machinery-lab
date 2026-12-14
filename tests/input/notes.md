# Forklift calibration input

Original generic counterbalance forklift for a TRELLIS.2 pipeline test. The
front-left three-quarter view shows the orange body, black tyres, overhead
guard, mast and both forks against a transparent background.

## Files

| File | Contents | Size |
| --- | --- | ---: |
| [forklift.png](forklift.png) | 768 × 768 pixel RGBA render with transparent background | 403,226 bytes |
| [forklift.glb](forklift.glb) | Source geometry and materials, 64 named mesh objects and 19,620 triangles | 809,604 bytes |
| [build_forklift.py](build_forklift.py) | Rebuilds the geometry, CPU render and GLB | |

## Dimensions

| Measurement | Value |
| --- | ---: |
| Overall length, fork tips to rear | 3,830 mm |
| Overall width, outer hub faces | 1,330 mm |
| Overall height, ground to beacon | 2,290 mm |
| Fork blade length | 1,240 mm |
| Fork blade centre spacing | 680 mm |

## Timings

Run on 12 December 2026 in Blender 5.2.1 LTS. Times are AEST (UTC+10).

| Stage | AEST checkpoint | Elapsed |
| --- | --- | ---: |
| Started modelling | 15:20:27 | 0.172 s modelling |
| PNG saved | 15:20:30 | 2.240 s rendering and saving |
| GLB exported | 15:20:31 | 0.830 s exporting |

The elapsed times exclude Blender startup and the separate verification run.

## Reproduce and verify

From the workspace root in PowerShell, run:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec --threads 12 --python-exit-code 2 --python 'tests/input/build_forklift.py'
```

The script writes both assets beside itself and prints their sizes, model
dimensions and timings. Open the PNG and check that both forks and the guard
are visible. Check for 768 × 768 pixels and transparent background pixels.
Reimport the GLB into an empty scene and confirm the dimensions, mesh and
triangle counts, materials and named parts. These checks passed on the
delivered files, including separate names for the fork blades, mast, guard,
counterweight and tyres. The GLB contains mesh objects only.

## Limitations

The proportions are illustrative and the geometry is static. The render gives
one view, so the underside and some far-side features are occluded. This
asset is for pipeline calibration. It carries no manufacturer specification,
mechanical or clearance validation, WHS hotspot assessment or final comparison
results. The live Blender scene was untouched.
